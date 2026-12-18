"""The `pii-airlock` command.

A hook runs on every prompt and tool call, each time in a new process, so
`pii-airlock hook <event>` goes straight to its handler without importing Typer, Click
and the other commands. Everything else, `pii-airlock hook --help` included, goes to
the Typer app in :mod:`pii_airlock.cli`.
"""

from __future__ import annotations

import sys

HOOK_EVENTS = ("pre-tool-use", "user-prompt-submit", "session-start")


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 2 and args[0] == "hook" and args[1] in HOOK_EVENTS:
        from .hooks import _common

        handlers = {
            "pre-tool-use": _common.run_pre_tool_use,
            "user-prompt-submit": _common.run_user_prompt_submit,
            "session-start": _common.run_session_start,
        }
        handlers[args[1]]()
        return

    from .cli import app

    app(args=args)
