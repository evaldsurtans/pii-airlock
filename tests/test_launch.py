"""The `pii-airlock` command: hooks go straight to their handler, the rest to Typer."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import pii_airlock.hooks._common as common
from pii_airlock import __version__
from pii_airlock._launch import HOOK_EVENTS, main

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("event,handler", [
    ("pre-tool-use", "run_pre_tool_use"),
    ("user-prompt-submit", "run_user_prompt_submit"),
    ("session-start", "run_session_start"),
])
def test_a_hook_event_runs_its_handler(event, handler, monkeypatch):
    ran = []
    for name in ("run_pre_tool_use", "run_user_prompt_submit", "run_session_start"):
        monkeypatch.setattr(common, name, lambda name=name: ran.append(name))

    main(["hook", event])

    assert ran == [handler]


def test_the_hook_events_are_the_cli_hook_commands():
    from pii_airlock.cli.common import hook_app

    assert sorted(HOOK_EVENTS) == sorted(c.name for c in hook_app.registered_commands)


@pytest.mark.parametrize("args,code,shown", [
    (["--version"], 0, __version__),
    (["hook", "--help"], 0, "pre-tool-use"),
    (["hook", "no-such-event"], 2, "No such command"),
    (["hook", "pre-tool-use", "extra"], 2, "unexpected extra argument"),
])
def test_everything_else_goes_to_the_cli(args, code, shown, monkeypatch, capsys):
    monkeypatch.setattr(common, "run_pre_tool_use",
                        lambda: pytest.fail("a hook ran outside the CLI"))
    with pytest.raises(SystemExit) as exc:
        main(args)

    out = capsys.readouterr()
    assert exc.value.code == code
    assert shown in out.out + out.err


def test_a_hook_process_does_not_load_the_cli(tmp_path):
    """Typer, Click and the other commands cost every hook call their import time."""
    code = ("import io, sys\n"
            "sys.stdin = io.StringIO('{}')\n"
            "from pii_airlock._launch import main\n"
            "main(['hook', 'user-prompt-submit'])\n"
            "print(' '.join(m for m in ('typer', 'click', 'rich', 'pii_airlock.cli')"
            " if m in sys.modules), file=sys.stderr)")
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"),
           "XDG_STATE_HOME": str(tmp_path / "state"),
           "XDG_RUNTIME_DIR": str(tmp_path / "run")}
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env,
                            capture_output=True, text=True, check=True)
    assert result.stderr.strip() == ""
    assert result.stdout.strip() == ""
