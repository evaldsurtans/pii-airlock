"""The two distributions: pii-airlock-core (the library, the root pyproject.toml) and
pii-airlock (app/: the command, everything it needs, no code of its own)."""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

import pytest

from pii_airlock import __version__, install_info, mapping_crypto, proxy
from pii_airlock.errors import AirlockError
from pii_airlock.formats.docx import DocxHandler
from pii_airlock.formats.pdf import PdfHandler

ROOT = Path(__file__).resolve().parents[1]
CORE = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
APP = tomllib.loads((ROOT / "app" / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def test_the_command_pins_the_library_at_its_own_version():
    assert CORE["name"] == "pii-airlock-core" and APP["name"] == "pii-airlock"
    assert CORE["version"] == APP["version"] == __version__
    assert APP["dependencies"] == [f"pii-airlock-core[all]=={__version__}"]
    assert APP["optional-dependencies"]["gliner"] == [f"pii-airlock-core[gliner]=={__version__}"]


def test_only_the_command_distribution_installs_the_command():
    assert "scripts" not in CORE
    assert APP["scripts"] == {"pii-airlock": "pii_airlock._launch:main"}


def test_old_install_commands_still_resolve():
    # `pip install 'pii-airlock[proxy]'` from older docs: empty, everything is included.
    for extra in ("all", "docx", "pdf", "proxy"):
        assert APP["optional-dependencies"][extra] == []


@pytest.mark.parametrize("name", ["README.md", "LICENSE"])
def test_the_command_ships_the_same_readme_and_license(name):
    # A copy, not a symlink: an sdist would hold the link, not the file.
    assert (ROOT / "app" / name).read_bytes() == (ROOT / name).read_bytes()


def test_the_library_has_its_own_pypi_page():
    # README.md is about the command; the library's PyPI page is about the library.
    assert CORE["readme"] == "src/README.md"
    page = (ROOT / CORE["readme"]).read_text(encoding="utf-8")
    assert "pip install pii-airlock-core" in page and "from pii_airlock import" in page
    # PyPI shows the page outside the repo: a relative link leads nowhere.
    relative = re.findall(r"\]\((?!https://)([^)]*)\)", page)
    assert not relative


# --- a library-only install: a clear message, not a traceback ------------------------


def _uninstalled(monkeypatch, *packages: str) -> None:
    """Make `packages` impossible to import, as when pii-airlock-core is installed alone."""
    for name in list(sys.modules):
        if name.split(".")[0] in packages:
            monkeypatch.setitem(sys.modules, name, None)
    for name in packages:
        monkeypatch.setitem(sys.modules, name, None)


@pytest.fixture(params=[False, True], ids=["library-only", "full-but-broken"])
def command_installed(request, monkeypatch):
    monkeypatch.setattr(install_info, "has_command", lambda: request.param)
    return request.param


def _says_how_to_fix(message: str, package: str, command_installed: bool) -> None:
    assert package in message
    if command_installed:
        assert "Reinstall pii-airlock" in message
    else:
        assert "pip install pii-airlock" in message
        assert "pip install 'pii-airlock-core[all]'" in message


def test_the_gateway_without_its_packages(monkeypatch, command_installed):
    _uninstalled(monkeypatch, "starlette")
    with pytest.raises(SystemExit) as caught:
        proxy._require_deps()
    _says_how_to_fix(str(caught.value), "starlette", command_installed)


@pytest.mark.parametrize("handler,package,module", [
    (PdfHandler, "pdfminer.six", "pdfminer"), (DocxHandler, "python-docx", "docx"),
])
def test_a_file_format_without_its_package(monkeypatch, command_installed, handler, package,
                                           module):
    _uninstalled(monkeypatch, module)
    with pytest.raises(AirlockError) as caught:
        handler(b"not read").scrub(lambda text: text)
    _says_how_to_fix(str(caught.value), package, command_installed)


@pytest.mark.parametrize("step", [
    lambda: mapping_crypto.seal(b"{}", bytes(32)),
    lambda: mapping_crypto.unseal(mapping_crypto.MAGIC + bytes(40), bytes(32)),
])
def test_an_encrypted_mapping_file_without_cryptography(monkeypatch, command_installed, step):
    _uninstalled(monkeypatch, "cryptography")
    with pytest.raises(AirlockError) as caught:
        step()
    _says_how_to_fix(str(caught.value), "cryptography", command_installed)


def test_a_library_only_install_is_recognised(monkeypatch):
    import importlib.metadata

    def only_the_library(name):
        if name != install_info.CORE:
            raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "distribution", only_the_library)
    assert not install_info.has_command()
