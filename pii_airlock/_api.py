"""The Python API: replace personal data with placeholders, put it back in the reply.

    from pii_airlock import anonymize, restore

    result = anonymize("Call Jean Dupont on 06 12 34 56 78")
    reply = ask_the_model(result.text)
    print(restore(reply, result.mapping))

Your pii-airlock settings are not read, and pii-airlock's key file is not created, unless
you ask for both with `Airlock.from_user_settings`. Mappings stay in memory.
"""

from __future__ import annotations

import difflib
import threading
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Config, check_settings, default_config, load_config
from .engine import ScrubEngine
from .mapping import Mapping
from .policy import PolicyError
from .token_key import new_mapping

# The settings that change what is found and how it is replaced. The others drive the
# hooks, the gateway and the command's mapping files.
_DETECTION_SETTINGS = frozenset({
    "languages", "models", "score_threshold", "score_thresholds", "entities",
    "exclude_entities", "entity_actions", "allow_list", "deny_list", "custom_patterns",
    "builtin_recognizers", "code_aware", "path_usernames", "ner_backend", "gliner_model",
    "analysis_cache_size",
})


@dataclass(frozen=True)
class Anonymized:
    """An anonymized text, and the mapping that restores it."""

    text: str
    mapping: Mapping


@dataclass(frozen=True)
class AnonymizedBatch:
    """Texts anonymized together, in the order given, and the mapping that restores them."""

    texts: list[str]
    mapping: Mapping


class Airlock:
    """Finds personal data in text and replaces it with placeholders.

    Build one and keep it: the models load once (on the first call, or with `load`), and
    several threads can share it. The settings are those of config.default.yaml that
    change detection, as keyword arguments (`allow_list=[...]`, `entity_actions={...}`),
    added to the built-in ones. Your pii-airlock settings files are not read.

    Placeholders are numbered (`<PERSON_1>`). With a `key` (16 bytes or more, kept
    secret), the same value gets the same placeholder in every mapping. With
    `surrogates`, names, emails, phone numbers and a few more get realistic fake values.
    """

    _engine: ScrubEngine
    _mint: Callable[[], Mapping]

    def __init__(
        self,
        *,
        languages: str | Sequence[str] | None = None,
        regex_only: bool = False,
        key: bytes | None = None,
        surrogates: bool = False,
        **settings: Any,
    ) -> None:
        if key is not None:
            _check_key(key)
        if languages is not None:
            settings["languages"] = languages if isinstance(languages, str) else list(languages)
        config = _with_settings(default_config(), settings)
        if not regex_only and config.ner_backend == "spacy":
            missing = [lang for lang in config.languages if lang not in config.models]
            if missing:
                raise PolicyError(f"no spaCy model for {', '.join(missing)}: pass "
                                  f"models={{{missing[0]!r}: '<model name>'}}")
        self._engine = ScrubEngine(config, regex_only=regex_only)
        self._mint = lambda: Mapping(key, surrogates=surrogates)

    @classmethod
    def from_user_settings(
        cls, cwd: str | Path | None = None, *, regex_only: bool = False, **settings: Any
    ) -> Airlock:
        """An Airlock that works like the `pii-airlock` command run in `cwd`.

        It reads your user settings and those of the project in `cwd` or a parent, with
        the same trust rules. Placeholders follow your `token_style`: stable ones use the
        key in pii-airlock's state folder, which is created if missing. `settings` are
        applied last.
        """
        config = _with_settings(load_config(cwd=cwd), settings)
        airlock = cls.__new__(cls)
        airlock._engine = ScrubEngine(config, regex_only=regex_only)
        airlock._mint = lambda: new_mapping(config)  # the key of the day, at each call
        return airlock

    def load(self) -> None:
        """Load the models now rather than on the first call.

        Raises ModelNotAvailable when one is not installed.
        """
        self._engine.load()

    def new_mapping(self) -> Mapping:
        """An empty mapping. Pass one mapping to every call of a conversation: a value
        then keeps one placeholder, and one `restore` handles every reply."""
        return self._mint()

    def anonymize(
        self, text: str, mapping: Mapping | None = None, *, language: str | None = None
    ) -> Anonymized:
        """`text` with its personal data replaced, and the mapping that restores it.

        `mapping` holds the placeholders of earlier calls; a new one is made if omitted.
        `language` (such as "en") limits detection to that language; by default every
        configured language is used. Raises PolicyBlocked when a value's action is
        `block`, and ModelNotAvailable when a model is missing: on an error nothing is
        returned, never the text unchanged.
        """
        _check_text(text)
        mapping = self._mapping(mapping)
        with mapping._lock:  # the mapping changes only once the whole text is analyzed
            return Anonymized(self._engine.scrub(text, mapping, language), mapping)

    def anonymize_many(
        self, texts: Iterable[str], mapping: Mapping | None = None
    ) -> AnonymizedBatch:
        """Several texts at once, such as the messages of a conversation.

        A value found in one text is replaced in all of them: "Dupont" alone in the
        first message, when "Jean Dupont" is found only in the last.
        """
        batch = list(texts)
        for text in batch:
            _check_text(text)
        mapping = self._mapping(mapping)
        with mapping._lock:
            out = self._engine.scrub_all(lambda scrub: [scrub(t) for t in batch], mapping, batch)
        return AnonymizedBatch(out, mapping)

    @staticmethod
    def restore(text: str, mapping: Mapping) -> str:
        """Same as the module's `restore`."""
        return restore(text, mapping)

    def _mapping(self, mapping: Mapping | None) -> Mapping:
        if mapping is None:
            return self.new_mapping()
        _check_mapping(mapping)
        return mapping


_shared: Airlock | None = None
_shared_lock = threading.Lock()


def _default_airlock() -> Airlock:
    """The Airlock behind `anonymize`: built on first use, then shared."""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = Airlock()
        return _shared


def anonymize(
    text: str, mapping: Mapping | None = None, *, language: str | None = None
) -> Anonymized:
    """`text` with its personal data replaced, and the mapping that restores it.

    Uses one Airlock with the built-in settings (English and French), made on the first
    call and kept. See `Airlock.anonymize`; build your own Airlock for other settings.
    """
    return _default_airlock().anonymize(text, mapping, language=language)


def restore(text: str, mapping: Mapping) -> str:
    """`text` with the placeholders of `mapping` replaced by the original values.

    Also the escaped forms models write (`&lt;PERSON_1&gt;`, `\\<PERSON_1\\>`).
    Placeholders the mapping does not know are left as they are.
    """
    _check_text(text)
    _check_mapping(mapping)
    return mapping.restore(text)


def _with_settings(base: Config, settings: dict[str, Any]) -> Config:
    """`base` with a caller's keyword settings, checked like a settings file."""
    for name in settings:
        if name not in _DETECTION_SETTINGS:
            close = difflib.get_close_matches(name, sorted(_DETECTION_SETTINGS), n=1)
            hint = f" Did you mean {close[0]!r}?" if close else ""
            raise TypeError(f"{name!r} is not a detection setting.{hint}")
    checked = check_settings(settings)
    if "models" in checked:  # a model for one language keeps the others
        checked["models"] = {**base.models, **checked["models"]}
    return base.merged_with(checked)


def _check_text(text: object) -> None:
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, not {type(text).__name__}")


def _check_mapping(mapping: object) -> None:
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a pii_airlock.Mapping, not {type(mapping).__name__}")


def _check_key(key: object) -> None:
    if not isinstance(key, bytes):
        raise TypeError(f"key must be bytes, not {type(key).__name__}")
    if len(key) < 16:
        raise PolicyError("key must be 16 bytes or more, such as secrets.token_bytes(32)")
