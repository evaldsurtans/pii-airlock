"""Checks a library-only install: pii-airlock-core alone, as `pip install pii-airlock-core`
gives it. CI runs it in a fresh environment; by hand, the same way:

    python -m venv /tmp/lib && /tmp/lib/bin/pip install dist/pii_airlock_core-*.whl
    /tmp/lib/bin/python -I scripts/library_check.py [--need-models]

What it checks:
- neither the `pii-airlock` command nor the packages only it needs are installed;
- patterns, and names when the default spaCy models are installed (`--need-models`: they
  must be), are replaced and restored, with no network connection and nothing written in
  the home folder;
- a feature that needs the command's packages says how to get them.

Exit code 1 when a check fails.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import socket
import sys
import sysconfig
import tempfile
from pathlib import Path

ONLY_THE_COMMAND = ("starlette", "uvicorn", "pdfminer", "docx", "cryptography")
DEFAULT_MODELS = ("en_core_web_md", "fr_core_news_md")
FAKE = "Write to Jean Dupont at jean.dupont@example.com or call +33 6 12 34 56 78."


def _no_network(*_args: object) -> None:
    raise AssertionError("the library opened a network connection")


def main() -> int:
    # No docstring under `python -OO`.
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--need-models", action="store_true",
                        help="fail when the default spaCy models are not installed")
    args = parser.parse_args()

    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}{f': {detail}' if detail and not ok else ''}")
        if not ok:
            failures.append(name)

    scripts = sysconfig.get_path("scripts")
    check("no pii-airlock command", shutil.which("pii-airlock", path=scripts) is None, scripts)
    present = [m for m in ONLY_THE_COMMAND if importlib.util.find_spec(m) is not None]
    check("none of the command's packages", not present, ", ".join(present))

    home = Path(tempfile.mkdtemp(prefix="pii-airlock-library-"))
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
    for name in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        os.environ.pop(name, None)
    socket.socket.connect = socket.socket.connect_ex = _no_network  # type: ignore[method-assign]

    from pii_airlock import Airlock, anonymize, restore

    result = Airlock(regex_only=True).anonymize(FAKE)
    check("patterns replaced", "jean.dupont" not in result.text and "56 78" not in result.text,
          result.text)
    check("patterns restored", restore(result.text, result.mapping) == FAKE)

    models = [m for m in DEFAULT_MODELS if importlib.util.find_spec(m) is not None]
    if len(models) == len(DEFAULT_MODELS):
        result = anonymize(FAKE)
        check("names replaced (default models)", "Dupont" not in result.text, result.text)
        check("names restored", restore(result.text, result.mapping) == FAKE)
    elif args.need_models:
        missing = sorted(set(DEFAULT_MODELS) - set(models))
        check("default models installed", False, ", ".join(missing))
    else:
        print("skip  names (the default models are not installed)")

    written = [str(p.relative_to(home)) for p in home.rglob("*") if p.is_file()]
    check("nothing written in the home folder", not written, ", ".join(written))

    from pii_airlock.errors import AirlockError
    from pii_airlock.formats.pdf import PdfHandler

    try:
        PdfHandler(b"%PDF-").scrub(lambda text: text)
        message = "no error"
    except AirlockError as exc:
        message = str(exc)
    check("a PDF says how to get its package", "pii-airlock-core[all]" in message, message)

    shutil.rmtree(home, ignore_errors=True)
    print(f"\n{'all checks passed' if not failures else f'{len(failures)} failed'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
