"""How pii-airlock was installed, so `update` and `uninstall` can give the right command.

Detected from the running environment, without calling any package manager:

- Homebrew: the environment lives under a ``Cellar`` folder;
- pipx: the venv holds ``pipx_metadata.json``;
- uv: the tool environment holds ``uv-receipt.toml``;
- development checkout: the package is installed in editable mode;
- anything else is a plain ``pip`` install into ``sys.prefix``.

Two distributions: ``pii-airlock-core`` holds the code (the library), and ``pii-airlock``
adds the command and everything it needs. A library-only install has the first alone.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

PACKAGE = "pii-airlock"
CORE = "pii-airlock-core"
_PYPI_URL = f"https://pypi.org/pypi/{PACKAGE}/json"


@dataclass(frozen=True)
class Install:
    method: str  # homebrew | pipx | uv | pip | dev
    label: str  # shown to the user
    location: Path
    upgrade: tuple[str, ...] | None  # None: no command (a development checkout)
    remove: tuple[str, ...]


def _editable() -> bool:
    """The code is installed with `pip install -e`, or run straight from a source tree."""
    from importlib.metadata import PackageNotFoundError, distribution

    try:
        direct_url = distribution(CORE).read_text("direct_url.json")
    except PackageNotFoundError:
        return True
    if not direct_url:
        return False
    try:
        return bool(json.loads(direct_url).get("dir_info", {}).get("editable"))
    except ValueError:
        return False


def detect(prefix: Path | None = None, editable: bool | None = None) -> Install:
    prefix = Path(prefix or sys.prefix)
    editable = _editable() if editable is None else editable
    pip = (sys.executable, "-m", "pip")
    if editable:
        return Install("dev", "development checkout", prefix, None,
                       (*pip, "uninstall", PACKAGE, CORE))
    if "Cellar" in prefix.parts:
        return Install("homebrew", "Homebrew", prefix,
                       ("brew", "upgrade", PACKAGE), ("brew", "uninstall", PACKAGE))
    if (prefix / "pipx_metadata.json").is_file():
        return Install("pipx", "pipx", prefix,
                       ("pipx", "upgrade", PACKAGE), ("pipx", "uninstall", PACKAGE))
    if (prefix / "uv-receipt.toml").is_file():
        return Install("uv", "uv tool", prefix,
                       ("uv", "tool", "upgrade", PACKAGE), ("uv", "tool", "uninstall", PACKAGE))
    # pip leaves dependencies behind: name the library too, it is ours.
    return Install("pip", "pip", prefix,
                   (*pip, "install", "--upgrade", PACKAGE), (*pip, "uninstall", PACKAGE, CORE))


def has_command() -> bool:
    """Whether the `pii-airlock` distribution is installed, not only the library."""
    from importlib.metadata import PackageNotFoundError, distribution

    try:
        distribution(PACKAGE)
    except PackageNotFoundError:
        return False
    return True


def missing_dependency(package: str, needed_for: str) -> str:
    """What to say when `needed_for` cannot run because `package` is not installed."""
    if has_command():  # the full install, broken
        how = "Reinstall pii-airlock (e.g. `pipx reinstall pii-airlock`)."
    else:
        how = (f"The library alone ({CORE}) does not include it: install the full "
               f"pii-airlock (`pip install pii-airlock`), or `pip install '{CORE}[all]'`.")
    return f"{needed_for} needs {package}, which is missing from this installation.\n{how}"


def reinstall(install: Install, python: str | None = None) -> tuple[str, ...] | None:
    """The command that reinstalls pii-airlock with the tool that installed it, on Python
    `python` ("3.14") when given. None when there is no such command: a Homebrew formula
    chooses its own Python, and a development checkout is reinstalled by hand."""
    windows = os.name == "nt"
    if install.method == "pipx":
        on = ("--python", python if windows else f"python{python}") if python else ()
        return ("pipx", "reinstall", *on, PACKAGE)
    if install.method == "uv":
        on = ("--python", python) if python else ()
        return ("uv", "tool", "install", "--reinstall", *on, PACKAGE)
    if install.method == "homebrew":
        return None if python else ("brew", "reinstall", PACKAGE)
    if install.method == "pip":
        if not python:
            return (sys.executable, "-m", "pip", "install", "--force-reinstall", PACKAGE)
        interpreter = ("py", f"-{python}") if windows else (f"python{python}",)
        return (*interpreter, "-m", "pip", "install", PACKAGE)
    return None


def command_text(command: tuple[str, ...]) -> str:
    import shlex

    return shlex.join(command)


def latest_version(timeout: float = 5.0) -> str | None:
    """The newest release on PyPI, or None when it cannot be reached.

    Sends nothing but the request for the package's public metadata."""
    from urllib.error import URLError
    from urllib.request import Request, urlopen

    request = Request(_PYPI_URL, headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            return str(json.load(response)["info"]["version"])
    except (URLError, OSError, ValueError, KeyError, TypeError):
        return None


def is_newer(latest: str, current: str) -> bool:
    from packaging.version import InvalidVersion, Version

    try:
        return Version(latest) > Version(current)
    except InvalidVersion:
        return False
