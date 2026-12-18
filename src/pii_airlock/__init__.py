"""pii-airlock: local, reversible PII anonymization built on Microsoft Presidio.

    from pii_airlock import anonymize, restore

    result = anonymize("Call Jean Dupont on 06 12 34 56 78")
    reply = ask_the_model(result.text)
    print(restore(reply, result.mapping))

The names in `__all__` are the Python API, covered by semantic versioning. The modules
inside the package are internal and may change in any release.
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

__version__ = "1.2.0"

__all__ = [
    "Airlock",
    "AirlockError",
    "Anonymized",
    "AnonymizedBatch",
    "Mapping",
    "ModelNotAvailable",
    "PolicyBlocked",
    "anonymize",
    "restore",
]

# Loaded on first use: the hooks and the command import this package on every call, and
# must not pay for the engine they may not need.
_HOMES = {
    "Airlock": "_api",
    "Anonymized": "_api",
    "AnonymizedBatch": "_api",
    "anonymize": "_api",
    "restore": "_api",
    "Mapping": "mapping",
    "AirlockError": "errors",
    "ModelNotAvailable": "errors",
    "PolicyBlocked": "engine",
}

if TYPE_CHECKING:
    from ._api import Airlock, Anonymized, AnonymizedBatch, anonymize, restore
    from .engine import PolicyBlocked
    from .errors import AirlockError, ModelNotAvailable
    from .mapping import Mapping


def __getattr__(name: str) -> Any:
    home = _HOMES.get(name)
    if home is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f".{home}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
