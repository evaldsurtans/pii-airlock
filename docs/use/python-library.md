# Use it from Python

Call pii-airlock from your own Python code: a batch job, a data pipeline, a notebook, an app that talks to a
model. Replace the personal data before the text leaves, and put it back in the answer.

If your program only calls OpenAI, Anthropic or Gemini through their SDK, the [gateway](/use/gateway) needs no
code change at all. Use the Python API when you want to choose what is cleaned and when.

::: info Two packages
This page is about **pii-airlock-core**, the library: `import pii_airlock` in your code, nothing else. The
**pii-airlock** command (hooks, gateway, files by hand) is a separate install, for you rather than your code:
see [For you, or for your code](/#for-you-or-for-your-code).
:::

## Install

Install the library in your project's environment, with the two language models it uses by default (English and
French):

```bash
pip install pii-airlock-core
python -m spacy download en_core_web_md
python -m spacy download fr_core_news_md
```

- **The library alone.** No `pii-airlock` command, no gateway, no Word or PDF reading, so fewer packages to
  install, and no compiler needed on an Intel Mac. Python 3.11 to 3.14.
- **Models you already have.** If you also use the command, `pii-airlock download-models` stored the models in
  `~/.local/share/pii-airlock/models`, and the library finds them there: no need to download them twice.
- **Pin both in your project.** The models are Python packages too. In a `requirements.txt` or `pyproject.toml`,
  list them by URL next to the library, so a container or a CI job installs everything in one step, with no
  download at run time:

  ```text
  pii-airlock-core==1.1.*
  en_core_web_md @ https://github.com/explosion/spacy-models/releases/download/en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl
  fr_core_news_md @ https://github.com/explosion/spacy-models/releases/download/fr_core_news_md-3.8.0/fr_core_news_md-3.8.0-py3-none-any.whl
  ```

  A model works with the spaCy release it was made for (3.8 here). After a spaCy upgrade, check the
  [spaCy models list](https://spacy.io/models) for the matching version.
- **Other languages.** Download the model (`python -m spacy download de_core_news_md`) and name it in
  [your settings](#your-own-settings).
- **GLiNER**, one model for many languages: `pip install 'pii-airlock-core[gliner]'`, then
  `Airlock(ner_backend="gliner")`. It pulls PyTorch, and downloads its model (about 1.1 GB) from Hugging Face on
  first use. See [Add a language](/customize/languages#many-languages-with-one-model-gliner).

## Anonymize, then restore

```python
from pii_airlock import anonymize, restore

result = anonymize("Call Jean Dupont on 06 12 34 56 78, or write to jean.dupont@example.com.")
print(result.text)
# Call <PERSON_1> on <PHONE_NUMBER_1>, or write to <EMAIL_ADDRESS_1>.

reply = ask_the_model(result.text)           # your code
print(restore(reply, result.mapping))        # the real values are back
```

`result.mapping` pairs each placeholder with the original value. It stays in your program's memory. `restore`
also reads the escaped forms models sometimes write (`&lt;PERSON_1&gt;`, `\<PERSON_1\>`), and leaves
placeholders it does not know as they are.

The first call loads the models, which takes a few seconds. The next calls reuse them. In a service, load them at
start-up instead, so a missing model stops it there rather than on the first request:

```python
from pii_airlock import Airlock

airlock = Airlock()
airlock.load()      # raises ModelNotAvailable if a model is not installed
```

Every configured language is checked on every text. When you know the language, `language="fr"` limits detection
to it: `airlock.anonymize(text, language="fr")`.

## With a model's SDK

The same pattern around any client. Here with the OpenAI SDK (`MODEL` is the model you use):

```python
from openai import OpenAI
from pii_airlock import Airlock

airlock = Airlock()
client = OpenAI()

def ask(question: str) -> str:
    sent = airlock.anonymize(question)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": sent.text}],
    )
    return airlock.restore(response.choices[0].message.content, sent.mapping)
```

The model sees `<PERSON_1>` where your text had a name, and usually keeps it in its answer, which `restore` then
replaces. To clean every request of an SDK without changing your code, use the [gateway](/use/gateway).

## A conversation: keep one mapping

Pass the mapping of the first call to the next ones. A value then keeps the same placeholder in every message,
and one `restore` handles every reply:

```python
from pii_airlock import Airlock

airlock = Airlock()
mapping = airlock.new_mapping()

for message in conversation:
    sent = airlock.anonymize(message, mapping)
    reply = ask_the_model(sent.text)
    print(airlock.restore(reply, mapping))
```

## Many texts at once

`anonymize_many` reads all the texts before it replaces anything. A name found in one text is then replaced in
all of them, even where the model alone would have missed it ("Dupont" in the first message, when "Jean Dupont"
is only recognized in the last):

```python
batch = airlock.anonymize_many(["Dupont called back.", "Signed, Jean Dupont"])
batch.texts      # the texts, in the order given
batch.mapping    # one mapping for all of them
```

## Your own settings

`Airlock` takes the [detection settings](/reference/settings#detection) as keyword arguments, with the same
names and values as in `config.yaml`:

```python
airlock = Airlock(
    languages=["en", "de"],
    models={"de": "de_core_news_md"},          # added to the English and French ones
    allow_list=["Acme"],                        # added to the built-in list
    deny_list={"PROJECT": ["Falcon"]},
    entity_actions={"IBAN_CODE": "block"},
    score_threshold=0.6,
)
```

- A misspelled setting, or one that is not about detection (hooks, gateway), raises `TypeError` and suggests
  the right name. A wrong value raises an error naming it.
- A language with no model is refused when the `Airlock` is made, not skipped.
- `regex_only=True` uses the pattern recognizers only: no model to load, instant start, but names are not found.

### Placeholders

Placeholders are numbered by default (`<PERSON_1>`), per mapping. Two other kinds, as in
[Placeholders explained](/customize/placeholders):

```python
import secrets

key = secrets.token_bytes(32)              # keep it secret, and keep it to reuse it
Airlock(key=key)                           # stable: the same value gets the same placeholder in every mapping
Airlock(surrogates=True)                   # realistic fakes: names, emails, phone numbers and a few more
```

### The same settings as the command

`Airlock.from_user_settings()` works like the `pii-airlock` command run in the current folder (or the one you
pass): it reads your user settings and those of the project, with the same [trust](/customize/policy-file)
rules, and makes placeholders as your `token_style` says.

## Keep a mapping for later

```python
data = result.mapping.to_dict()            # JSON-ready
...
mapping = Mapping.from_dict(data)          # from pii_airlock import Mapping
```

::: danger The mapping holds the real values
`to_dict()` contains every original value in clear. Store it as you would store the data itself: encrypted,
never in a repository or a log. The key you passed to `Airlock` is not in it: give the same `key` (and
`surrogates`) to `from_dict` if you keep anonymizing with the mapping.
:::

## When something goes wrong

pii-airlock never returns the text unchanged because something failed: it raises.

| Error | When |
|---|---|
| `PolicyBlocked` | The text holds a type whose action is `block`. `error.found` counts them by type. Nothing is added to the mapping. |
| `ModelNotAvailable` | A model is not installed, or will not load. |
| An error that is also a `ValueError` | A wrong setting value, or a `key` shorter than 16 bytes. |
| `TypeError` | An unknown setting, or an argument of the wrong type (text that is not a `str`). |

All but `TypeError` are `AirlockError`, so `except AirlockError` catches them. The messages name types and
settings, never a value from your text.

## Threads and async

Make one `Airlock` and share it: it can serve several threads, and the models load once. Analysis runs one text
at a time per `Airlock`. A mapping can be shared between threads too.

The calls are synchronous. In async code, run them in a thread:

```python
sent = await asyncio.to_thread(airlock.anonymize, message, mapping)
```

## What it reads and writes

- It reads the models and the built-in settings shipped with pii-airlock.
- It does not read your user or project settings, and does not create pii-airlock's key file. Only
  `Airlock.from_user_settings()` does both.
- Mappings stay in memory: no personal data is written to disk unless you store `to_dict()` yourself.

## API reference

The names you can import from `pii_airlock` are the API. They follow [semantic versioning](https://semver.org).
The modules inside the package (`pii_airlock.engine` and the others) are internal and can change in any release.

### Functions

| Name | Returns |
|---|---|
| `anonymize(text, mapping=None, *, language=None)` | `Anonymized`. Uses one shared `Airlock` with the built-in settings, made on the first call. |
| `restore(text, mapping)` | `str`: `text` with the placeholders of `mapping` replaced by the original values. |

### `Airlock`

| Member | Does |
|---|---|
| `Airlock(*, languages=None, regex_only=False, key=None, surrogates=False, **settings)` | A reusable anonymizer. `settings`: the [detection settings](/reference/settings#detection). |
| `Airlock.from_user_settings(cwd=None, *, regex_only=False, **settings)` | One that works like the command run in `cwd`: your settings files, trust rules and key. |
| `.load()` | Loads the models now. Raises `ModelNotAvailable`. |
| `.new_mapping()` | An empty `Mapping`, with this `Airlock`'s placeholder style. |
| `.anonymize(text, mapping=None, *, language=None)` | `Anonymized`. A new mapping when none is given. |
| `.anonymize_many(texts, mapping=None)` | `AnonymizedBatch`: the texts read together, one mapping. |
| `.restore(text, mapping)` | Same as `restore`. |

### Results and mappings

| Name | Holds |
|---|---|
| `Anonymized` | `.text`, `.mapping` |
| `AnonymizedBatch` | `.texts` (in the order given), `.mapping` |
| `Mapping` | The placeholders and their original values. `len(mapping)`, `.to_dict()`, `Mapping.from_dict(data, *, key=None, surrogates=False)`. Its `repr` never shows a value. |

### Errors

`AirlockError` (the base of all of them), `ModelNotAvailable`, `PolicyBlocked`: see
[When something goes wrong](#when-something-goes-wrong).
