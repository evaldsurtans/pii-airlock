"""The errors pii-airlock raises on purpose.

Every one is an AirlockError, so a caller can catch them all at once. Each also keeps
the built-in base it had before (ValueError, RuntimeError), so existing handlers still
catch it.
"""

from __future__ import annotations


class AirlockError(Exception):
    """Base class of the errors pii-airlock raises on purpose."""


class ModelNotAvailable(AirlockError, RuntimeError):
    """A detection model is not configured, not installed, or will not load."""


class MissingDependency(AirlockError, RuntimeError):
    """A feature needs a package this installation lacks: the library alone
    (pii-airlock-core without its `all` extra), or a broken install."""

    def __init__(self, package: str, needed_for: str) -> None:
        from .install_info import missing_dependency

        super().__init__(missing_dependency(package, needed_for))
