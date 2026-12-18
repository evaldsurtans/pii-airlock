# Troubleshooting

Start with the health check. It names the problem most of the time.

```bash
pii-airlock doctor
```

Add `--deep` when names are not caught or a hook reports an error: it also loads each model and runs it, which
takes a few seconds. It checks the settings, the models, the gateway, the hooks and two things that otherwise show up late:

- **Key**: the file behind placeholders and encrypted maps. A damaged key means `restore` cannot open the maps;
  a key other users can read is flagged with the `chmod` that fixes it.
- **Project**: whether the current project's settings are trusted. Until you run `pii-airlock trust`, only the
  settings that make protection stricter apply.

Find your symptom below.

## Installing

### `command not found: pii-airlock` (or `pipx`)

The folder holding pipx programs is not on your path yet.

```bash
pipx ensurepath
```

Close the terminal and open a new one.

### The install fails on an Intel Mac

The error comes from building `cryptography`: it mentions Rust, Cargo, or `openssl/aes.h`. Since version 49.0,
`cryptography` publishes files for Apple Silicon Macs only, so on an Intel Mac pip builds it from source. Install
the tools it needs, then run the install again:

```bash
xcode-select --install
brew install openssl@3 rust
pipx install --python python3.14 pii-airlock
```

### `pipx install --python 3.14` fails on Windows

pipx says it cannot find Python 3.14: only 3.15 is installed, and pipx does not download Python. Add 3.14 next to
3.15, open a new terminal, and install again:

```powershell
py install 3.14          # or: winget install --id Python.Python.3.14 -e
pipx uninstall pii-airlock
pipx install --python 3.14 pii-airlock
```

`pipx uninstall` only matters if an earlier attempt left something behind; it says so when there is nothing to
remove. `py list` (or `py -0p` with the older launcher) shows the Pythons installed. If pipx still does not find
3.14, give it the path: `pipx install --python (py -3.14 -c "import sys; print(sys.executable)") pii-airlock`.
`pii-airlock doctor` then shows `Python 3.14` on its first line.

### Names are no longer caught after an upgrade, or every tool call asks

Run `pii-airlock doctor --deep`. If a model under **Models** fails to load on Python 3.15, spaCy cannot run
there yet. Reinstall on Python 3.14 with the tool you used (the `doctor` line gives the command):

::: code-group
```bash [macOS / Linux]
pipx reinstall --python python3.14 pii-airlock          # pipx
uv tool install --reinstall --python 3.14 pii-airlock   # uv
```
```powershell [Windows]
py install 3.14                                         # if 3.14 is not installed yet
pipx reinstall --python 3.14 pii-airlock                # pipx
uv tool install --reinstall --python 3.14 pii-airlock   # uv
```
:::

If a model shows `missing`, run `pii-airlock download-models`.

### `No module named spacy`

You ran a Python command in the wrong environment. Run `pii-airlock download-models` instead, from the same terminal
you use for the rest.

### `OSError: [E050] Can't find model …` after downloading

The model went into a different environment than the one pii-airlock runs in. Run `pii-airlock download-models`: it
stores models where every pii-airlock install finds them.

### The gateway fails with `httpx`, `starlette` or `uvicorn` missing, or Word / PDF files are rejected

The installation is incomplete (these come with pii-airlock): `pipx reinstall pii-airlock`.

## Using the gateway

### My AI tool does not seem to use pii-airlock

- Is `pii-airlock proxy` still running in another terminal?
- Did you set the address **in the same terminal** you launched the tool from? Programs started from the Dock,
  Start menu or another window do not see it.
- Does the address end with the provider name (`/openai`, `/anthropic` or `/gemini`)?

### I get a 403 or 400 error

The gateway **refuses** requests it cannot clean safely: file uploads, audio, or a body that is not JSON.
Also, a type set to `block` triggers a 403 on purpose. The message names the type.

### The port is already in use

Another copy is probably running. Stop it, or choose another port: `pii-airlock proxy --port 8800`, and use that port in the address.

## Using hooks

### Everything is blocked after installing the Claude Code plugin

The plugin cannot find the `pii-airlock` command, and blocks everything by design. Install the program
([Install](/guide/install)), then restart Claude Code.

### It flags things that are not personal

Teach it: `pii-airlock allow "the word"`. See [Tell it what is sensitive](/customize/allow-and-deny).
Paths, identifiers and versions are already left alone
(see [Developer content](/reference/detected-types#developer-content)); check that `code_aware` is not set
to `false`.

With the default `spacy` backend, a confidence threshold does not help: every name the model finds scores
the same (0.85). `score_thresholds: {PERSON: 0.9}` turns names off entirely. With `ner_backend: gliner`,
scores vary and a threshold such as `{PERSON: 0.7}` works (see [Settings](/reference/settings#detection)).

### Hooks are slow

Loading the models takes about 2 seconds on a recent Mac or Linux computer, and more on Windows. The background
helper loads them when a session starts and keeps them loaded, so a short prompt is then checked in about 0.1
second. Check the helper with `pii-airlock daemon status`. A large file takes longer (about 1 second for 20 KB);
lower `hook_max_file_bytes` if Reads of very large files are too slow.

If every prompt still takes several seconds, the helper is not serving the hooks. `pii-airlock daemon status` says
"the last one started did not answer" when a hook gave up on it; hooks then check in their own process for 5
minutes. The helper's log (`daemon status` shows where it is) tells why, one line per event:

| Line | Meaning |
|---|---|
| `models loaded in 3.8 s` | The helper is ready |
| `stopping: idle for 30 min`, `stopping: asked to stop` | A normal stop |
| `stopping: a client runs newer code` | pii-airlock was upgraded: the next hook starts a new helper |
| `hook: no daemon answered (…); starting one` | The reason in brackets: `ConnectionRefusedError` or `no daemon.json` means it was not running |
| `Windows fatal exception` or `Fatal Python error`, then a stack | The helper crashed. Please [open an issue](https://github.com/matinfo-tech/pii-airlock/issues) with these lines |
| A start line with no `models loaded` or `stopping` line after it | The helper was killed, for example by an antivirus |

To watch it live, stop it and run it in a terminal of its own: `pii-airlock daemon stop`, then
`pii-airlock daemon run`, and use Claude Code or `pii-airlock detect` in another terminal.

### Every command takes several seconds

Each command that looks for personal data (`scrub`, `detect`, a hook without the helper) starts Python and loads
the language models. On some computers, mostly Windows ones with an antivirus that scans every file a program opens,
this takes 10 seconds or more instead of 2. To see where the time goes:

1. Run `pii-airlock doctor`. Its first line under the version shows the Python of your install, for example
   `Python 3.14.2 (C:\Users\you\pipx\venvs\pii-airlock\Scripts\python.exe)`.
2. Download the timing script and run it with that Python. It works in a temporary folder with its own settings,
   on fake data, and takes a minute or two:

::: code-group
```bash [macOS / Linux]
curl -fsSLO https://raw.githubusercontent.com/matinfo-tech/pii-airlock/main/scripts/bench.py
/path/to/that/python bench.py --startup
```
```powershell [Windows]
iwr https://raw.githubusercontent.com/matinfo-tech/pii-airlock/main/scripts/bench.py -OutFile bench.py
& "C:\path\to\that\python.exe" bench.py --startup
```
:::

It prints a short report: how long Python takes to start, to import pii-airlock and its libraries, to load the
models, and a hook with and without the helper. What it usually shows:

- **Python start or imports are slow** (hundreds of milliseconds for `python -c pass`, or seconds for the
  imports): an antivirus is scanning each file. Your IT team can exclude the pii-airlock environment folder from
  real-time scanning; that is a security choice for them to make, not a step to take on your own.
- **PyTorch is installed and imported with spaCy**: it is only needed for `ner_backend: gliner`. A clean install
  without the `gliner` extra loads faster.
- **Loading the models is the slow part**: keep the helper running (`hook_daemon: auto`, the default) and use one
  language if you need only one (`languages: [en]`, see [Settings](/reference/settings)).

[Open an issue](https://github.com/matinfo-tech/pii-airlock/issues) with the report if the numbers look wrong: it
holds only timings and the fake data of the test.

### Every tool call is checked twice

You installed the hooks twice, for example the plugin and `install-hook --scope user`, or a project-level
`install-hook` for Claude Code and one for Copilot in the same repository. `pii-airlock status` lists the hooks
it finds. Keep one.

### A project's settings seem ignored

If the project came from someone else, only settings that tighten protection apply until you run `pii-airlock trust`
after reviewing the files. `pii-airlock status` lists what is being ignored.

## Still stuck?

[Open a bug report](https://github.com/matinfo-tech/pii-airlock/issues/new/choose) with:

- the output of `pii-airlock --version`
- how you installed it (pipx, Homebrew or pip)
- the exact command and the full error message

Never paste real personal data into a bug report.
