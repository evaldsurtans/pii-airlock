"""The Python API (`from pii_airlock import ...`), offline: patterns only, or a stub model."""

from __future__ import annotations

import random
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

import pii_airlock
from pii_airlock import (
    Airlock,
    AirlockError,
    Mapping,
    ModelNotAvailable,
    PolicyBlocked,
    _api,
    anonymize,
    restore,
)
from pii_airlock import token_key as token_key_mod
from pii_airlock.daemon import DaemonError
from pii_airlock.errors import MissingDependency
from pii_airlock.formats.base import MissingExtra, Unreadable
from pii_airlock.mapping import AmbiguousRestore
from pii_airlock.mapping_crypto import MappingDecryptError
from pii_airlock.policy import PolicyError

ROOT = Path(__file__).resolve().parents[1]
KEY = bytes(range(32))
SRC = "Write to jean.dupont@example.com or call +33 6 12 34 56 78."


def _stub_model(monkeypatch, name: str) -> None:
    """The NER model finds `name`, and only it: no spaCy model is loaded."""
    def analyze(text, language, entities):
        i = text.find(name)
        return [] if i < 0 else [SimpleNamespace(entity_type="PERSON", start=i,
                                                 end=i + len(name), score=0.95)]

    monkeypatch.setattr("pii_airlock.engine.ScrubEngine._analyzer",
                        SimpleNamespace(analyze=analyze))


# --- anonymize and restore ---------------------------------------------------------


def test_anonymize_hides_the_values_and_restore_puts_them_back():
    result = Airlock(regex_only=True).anonymize(SRC)
    assert result.text == "Write to <EMAIL_ADDRESS_1> or call <PHONE_NUMBER_1>."
    assert restore(result.text, result.mapping) == SRC


def test_restore_reads_the_escaped_forms_models_write():
    result = Airlock(regex_only=True).anonymize("mail jean.dupont@example.com")
    reply = "I wrote to &lt;EMAIL_ADDRESS_1&gt; and to \\<EMAIL_ADDRESS_1\\>."
    assert restore(reply, result.mapping) == \
        "I wrote to jean.dupont@example.com and to jean.dupont@example.com."


def test_one_mapping_keeps_one_placeholder_per_value_across_calls():
    airlock = Airlock(regex_only=True)
    first = airlock.anonymize("mail jean.dupont@example.com")
    second = airlock.anonymize("cc jean.dupont@example.com and marie@example.com",
                               first.mapping)
    assert second.mapping is first.mapping
    assert second.text == "cc <EMAIL_ADDRESS_1> and <EMAIL_ADDRESS_2>"
    assert airlock.restore(second.text, first.mapping) == \
        "cc jean.dupont@example.com and marie@example.com"


def test_anonymize_many_replaces_a_name_found_in_one_text_in_all_of_them(monkeypatch):
    _stub_model(monkeypatch, "Jean Dupont")
    batch = Airlock(languages=["en"]).anonymize_many(["Dupont called back.",
                                                      "Signed, Jean Dupont"])
    assert all("Dupont" not in text for text in batch.texts)
    assert [restore(t, batch.mapping) for t in batch.texts] == \
        ["Dupont called back.", "Signed, Jean Dupont"]


def test_the_module_anonymize_uses_one_default_airlock(monkeypatch):
    _stub_model(monkeypatch, "Jean Dupont")
    monkeypatch.setattr(_api, "_shared", None)
    result = anonymize("Call Jean Dupont")
    assert result.text == "Call <PERSON_1>"
    assert _api._default_airlock() is _api._default_airlock()


def test_a_key_gives_a_value_the_same_placeholder_in_every_mapping():
    airlock = Airlock(regex_only=True, key=KEY)
    one = airlock.anonymize("a@example.com then b@example.com").text.split()[-1]
    other = airlock.anonymize("b@example.com").text
    assert one == other and one != "<EMAIL_ADDRESS_1>"


def test_surrogates_give_fake_values_that_restore():
    result = Airlock(regex_only=True, surrogates=True).anonymize("mail jean.dupont@example.com")
    assert "jean.dupont" not in result.text and "<EMAIL_ADDRESS" not in result.text
    assert restore(result.text, result.mapping) == "mail jean.dupont@example.com"


def test_a_result_shows_no_original_value():
    result = Airlock(regex_only=True).anonymize(SRC)
    batch = Airlock(regex_only=True).anonymize_many([SRC])
    assert "jean.dupont" not in repr(result) and "jean.dupont" not in repr(batch)


def test_a_mapping_survives_to_dict_and_from_dict():
    result = Airlock(regex_only=True).anonymize(SRC)
    rebuilt = Mapping.from_dict(result.mapping.to_dict())
    assert restore(result.text, rebuilt) == SRC


# --- fail closed ---------------------------------------------------------------------


def test_a_blocked_value_raises_and_nothing_is_minted():
    airlock = Airlock(regex_only=True, entity_actions={"EMAIL_ADDRESS": "block"})
    mapping = airlock.new_mapping()
    with pytest.raises(PolicyBlocked):
        airlock.anonymize(SRC, mapping)
    assert len(mapping) == 0


def test_a_missing_model_raises_model_not_available():
    airlock = Airlock(languages=["en"], models={"en": "no_such_model_for_tests"})
    with pytest.raises(ModelNotAvailable, match="no_such_model_for_tests"):
        airlock.anonymize("Call Jean Dupont")


def test_a_model_needing_a_missing_package_raises_and_names_it(tmp_path):
    model = tmp_path / "en_core_web_trf"
    model.mkdir()
    (model / "meta.json").write_text(
        '{"lang": "en", "name": "core_web_trf", "version": "3.8.0",'
        ' "requirements": ["xx-not-a-real-package>=0.2.2"]}')
    airlock = Airlock(languages=["en"], models={"en": str(model)})
    with pytest.raises(ModelNotAvailable, match="xx-not-a-real-package"):
        airlock.anonymize("Call Jean Dupont")


def test_a_language_without_a_model_is_refused_up_front():
    with pytest.raises(PolicyError, match="no spaCy model for de"):
        Airlock(languages=["en", "de"])
    assert Airlock(languages=["de"], models={"de": "de_core_news_sm"})  # keeps en, fr models


@pytest.mark.parametrize("kwargs,error,message", [
    ({"alow_list": ["Acme"]}, TypeError, "Did you mean 'allow_list'"),
    ({"hook_decision": "deny"}, TypeError, "not a detection setting"),
    ({"token_style": "sequential"}, TypeError, "not a detection setting"),
    ({"score_threshold": 2}, PolicyError, "number from 0 to 1"),
    ({"key": "secret"}, TypeError, "key must be bytes"),
    ({"key": b"short"}, PolicyError, "16 bytes or more"),
])
def test_a_wrong_setting_is_refused(kwargs, error, message):
    with pytest.raises(error, match=message):
        Airlock(regex_only=True, **kwargs)


@pytest.mark.parametrize("call", [
    lambda: Airlock(regex_only=True).anonymize(b"bytes"),  # type: ignore[arg-type]
    lambda: Airlock(regex_only=True).anonymize_many(["ok", None]),  # type: ignore[list-item]
    lambda: Airlock(regex_only=True).anonymize("ok", {}),  # type: ignore[arg-type]
    lambda: restore("<PERSON_1>", {"<PERSON_1>": "Jean"}),  # type: ignore[arg-type]
])
def test_a_wrong_argument_type_raises_type_error(call):
    with pytest.raises(TypeError):
        call()


@pytest.mark.parametrize("error,base", [
    (PolicyBlocked, Exception), (ModelNotAvailable, RuntimeError), (PolicyError, ValueError),
    (MappingDecryptError, ValueError), (AmbiguousRestore, ValueError), (Unreadable, ValueError),
    (MissingExtra, RuntimeError), (MissingDependency, RuntimeError), (DaemonError, RuntimeError),
])
def test_every_error_is_an_airlock_error_and_keeps_its_base(error, base):
    assert issubclass(error, AirlockError) and issubclass(error, base)


# --- what it reads and writes ------------------------------------------------------


def test_your_settings_files_are_not_read(monkeypatch):
    pii_airlock.config.USER_FILE.write_text("entity_actions: {EMAIL_ADDRESS: allow}\n",
                                            encoding="utf-8")

    def no_settings_files(*_a, **_k):
        raise AssertionError("the Python API read the settings files")

    monkeypatch.setattr(_api, "load_config", no_settings_files)
    assert "jean.dupont" not in Airlock(regex_only=True).anonymize(SRC).text


def test_from_user_settings_uses_your_settings_files():
    pii_airlock.config.USER_FILE.write_text("entity_actions: {EMAIL_ADDRESS: allow}\n",
                                            encoding="utf-8")
    assert "jean.dupont" in Airlock.from_user_settings(regex_only=True).anonymize(SRC).text


def test_the_key_file_is_created_only_with_your_settings():
    Airlock(regex_only=True).anonymize(SRC)
    Airlock(regex_only=True, key=KEY).anonymize(SRC)
    assert not token_key_mod.key_path().exists()
    Airlock.from_user_settings(regex_only=True).anonymize(SRC)  # token_style: stable
    assert token_key_mod.key_path().exists()


def test_importing_loads_nothing_and_patterns_need_no_model_or_app_code():
    code = (
        "import sys\nimport pii_airlock\n"
        "early = [m for m in ('yaml', 'pii_airlock.engine') if m in sys.modules]\n"
        "from pii_airlock import Airlock, restore\n"
        "r = Airlock(regex_only=True).anonymize('mail jean@example.com')\n"
        "assert restore(r.text, r.mapping) == 'mail jean@example.com'\n"
        "late = [m for m in ('typer', 'starlette', 'httpx', 'uvicorn', 'spacy',\n"
        "                    'presidio_analyzer', 'cryptography') if m in sys.modules]\n"
        "print(early, late)"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout
    assert out.split() == ["[]", "[]"]


# --- threads -------------------------------------------------------------------------


def test_threads_share_one_default_airlock(monkeypatch):
    built = []

    class Counted(Airlock):
        def __init__(self) -> None:
            built.append(self)
            super().__init__(regex_only=True)

    monkeypatch.setattr(_api, "_shared", None)
    monkeypatch.setattr(_api, "Airlock", Counted)
    start = threading.Barrier(8)
    results = []

    def work() -> None:
        start.wait()
        results.append(anonymize("mail jean@example.com").text)

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(built) == 1 and results == ["mail <EMAIL_ADDRESS_1>"] * 8


def test_threads_can_share_one_mapping():
    airlock = Airlock(regex_only=True)
    mapping = airlock.new_mapping()
    texts = [f"write to user{i}@example.com" for i in range(20)]
    start = threading.Barrier(8)
    outputs: list[dict[str, str]] = []

    def work(seed: int) -> None:
        order = random.Random(seed).sample(texts, len(texts))
        start.wait()
        outputs.append({t: airlock.anonymize(t, mapping).text for t in order})

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(mapping) == 20
    assert all(out == outputs[0] for out in outputs)  # one placeholder per value
    assert all(restore(out, mapping) == src for src, out in outputs[0].items())


# --- the public names ------------------------------------------------------------------


def test_every_public_name_resolves_and_others_do_not():
    for name in pii_airlock.__all__:
        assert getattr(pii_airlock, name) is not None
    with pytest.raises(AttributeError):
        pii_airlock.not_a_public_name  # noqa: B018
    assert (Path(pii_airlock.__file__).parent / "py.typed").is_file()
