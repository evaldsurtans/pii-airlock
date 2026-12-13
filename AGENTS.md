# AGENTS.md

Instructions for AI coding agents working **on this repository**. Looking to use pii-airlock with your own agent or
AI app? See the [user guide](https://pii-airlock.matinfo.tech/use/pick-your-setup).

## What this project is

`pii-airlock` is a local privacy layer for AI tools. It replaces personal data with placeholders before a request
leaves the machine and restores the originals in the reply. Python package `src/pii_airlock/`, CLI `pii-airlock`.
Two distributions, one version: `pii-airlock-core` (the root `pyproject.toml`, the library) and `pii-airlock`
(`app/`, no code: the library with its `all` extra, and the command).

## Layout

| Path | Role |
|---|---|
| `src/pii_airlock/__init__.py`, `_api.py`, `errors.py` | Python API. Only the names in `__all__` are public (semver): keep that list small |
| `src/pii_airlock/engine.py`, `recognizers.py`, `gliner_backend.py`, `offline_email.py` | Detection (Presidio, spaCy, GLiNER, built-in checksum recognizers). Detection never uses the network |
| `src/pii_airlock/mapping*.py`, `token_key.py`, `surrogates.py` | Placeholders, mapping storage, encryption |
| `src/pii_airlock/payload.py`, `proxy.py` | Gateway and provider adapters (OpenAI, Anthropic, Gemini) |
| `src/pii_airlock/hooks/`, `hookinstall.py`, `daemon.py` | Claude Code and Copilot hooks, hook daemon |
| `src/pii_airlock/project.py`, `policy.py`, `trust.py`, `config*.py` | Project home `.pii-airlock/`, policy, trust, settings |
| `src/pii_airlock/cli/` | CLI: `common.py` (the Typer app, shared helpers), then one module per group of commands |
| `app/` | The `pii-airlock` distribution: `pyproject.toml`, and copies of `README.md` and `LICENSE` |
| `src/README.md` | The PyPI page of `pii-airlock-core` (the library); `README.md` is about the command |
| `plugins/pii-airlock/` | Claude Code plugin |
| `tests/` | Offline tests (Presidio and spaCy are stubbed); `tests/eval/` is the detection quality corpus |
| `docs/` | VitePress user guide (published at pii-airlock.matinfo.tech) |

## Commands

```bash
pip install -e ".[dev,all]" -e ./app
ruff check .                         # lint, must pass
mypy                                 # types, must pass
pytest -q                            # tests, offline, must pass
python -m tests.eval.run_eval -v     # detection quality (needs the small spaCy models)
python -m tests.eval.run_eval --gate --models en=en_core_web_md,fr=fr_core_news_md \
  --thresholds tests/eval/thresholds-md.json   # the default install, tighter floors
pytest -m eval tests/e2e             # gateway and hooks with the real models
cd docs && npm ci && npm run build   # build the docs site, must pass when docs change
```

## Rules

- **Privacy first.** Never log, print or commit real personal data, request bodies or mapping contents. Use fake data
  in tests and examples.
- **Fail closed.** If detection or a payload cannot be handled, deny or refuse. Do not silently forward.
- **Add a test** for every behaviour change. Detection changes also need a labeled case in `tests/eval/corpus.jsonl`.
- **Dependencies.** CI installs from the hash-pinned `requirements/*.txt`. After changing a dependency in
  `pyproject.toml`, run `scripts/lock.sh` and commit `requirements/` with it. A package only the command, gateway or
  file formats need goes in the `all` extra, imported where it is used, and raises `errors.MissingDependency` when
  missing: `pii-airlock-core` alone must import and anonymize without it (`scripts/library_check.py`).
- **Version bumps** touch `pyproject.toml`, `app/pyproject.toml` (its version and both `pii-airlock-core==` pins),
  `src/pii_airlock/__init__.py` and `plugins/pii-airlock/.claude-plugin/plugin.json` together (tests check all four).
- **Types.** `mypy` must pass. Prefer a precise type or a narrowing check to `# type: ignore`.
- **Docs.** User-facing change means updating `docs/` and the `[Unreleased]` section of `CHANGELOG.md`. Keep the
  README short: it points to the docs site for detail.
- Match the surrounding style: type hints, `from __future__ import annotations`, small focused modules.
- Conventional commit subjects (`feat:`, `fix:`, `docs:`), one logical change per commit.

## Tooling precedence

This file overrides any skill's tooling recommendations (including modern-python).
Do not migrate build backend, lockfile format, type checker, dependency layout,
or project layout unless explicitly asked. Planned migrations are tracked in issues.

## Adding a provider adapter

Implement a `PayloadAdapter` in `src/pii_airlock/payload.py`: `scrub_request` (where user text lives in the
request) and `restore_response` (where model text lives in the response). Register it and mirror the tests in
`tests/test_payload.py`.

See also [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
