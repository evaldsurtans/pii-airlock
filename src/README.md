# pii-airlock-core

**The pii-airlock library: replace personal data with placeholders before a text goes to an AI model, and put it
back in the answer. From your own Python code, on your own machine.**

[![PyPI](https://img.shields.io/pypi/v/pii-airlock-core.svg)](https://pypi.org/project/pii-airlock-core/)
![Python](https://img.shields.io/badge/python-3.11%E2%80%933.14-blue.svg)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](https://github.com/matinfo-tech/pii-airlock/blob/main/LICENSE)

Names, emails, phone numbers, IBANs, card numbers and secrets are found locally (Microsoft Presidio and spaCy),
with no network request. Placeholders are reversible: `restore` gives the real values back.

> **Looking for the command?** Hooks for Claude Code and GitHub Copilot, the local gateway for AI apps, cleaning
> files by hand: that is [`pii-airlock`](https://pypi.org/project/pii-airlock/) (`pipx install pii-airlock`).
> It includes this library. This package is the library alone, for your code.

## Install

```bash
pip install pii-airlock-core
python -m spacy download en_core_web_md      # the default models: English and French
python -m spacy download fr_core_news_md
```

## Use

```python
from pii_airlock import anonymize, restore

result = anonymize("Call Jean Dupont on 06 12 34 56 78, or write to jean.dupont@example.com.")
print(result.text)
# Call <PERSON_1> on <PHONE_NUMBER_1>, or write to <EMAIL_ADDRESS_1>.

reply = ask_the_model(result.text)           # your code
print(restore(reply, result.mapping))        # the real values are back
```

Your own settings, models loaded once, a conversation that keeps its placeholders:

```python
from pii_airlock import Airlock

airlock = Airlock(allow_list=["Acme"], entity_actions={"IBAN_CODE": "block"})
mapping = airlock.new_mapping()
for message in conversation:
    sent = airlock.anonymize(message, mapping)
    print(airlock.restore(ask_the_model(sent.text), mapping))
```

- The mapping stays in your program's memory; nothing is written to disk.
- It reads no settings file and creates no key file.
- On a failure it raises (`AirlockError`); it never returns the text unchanged.

## Learn more

- [Use it from Python](https://pii-airlock.matinfo.tech/use/python-library): settings, placeholders, threads,
  errors, the API reference
- [Safety and limits](https://pii-airlock.matinfo.tech/guide/safety): detection is good, not perfect
- [What it detects](https://pii-airlock.matinfo.tech/reference/detected-types)
- [Changelog](https://github.com/matinfo-tech/pii-airlock/blob/main/CHANGELOG.md) ·
  [Source](https://github.com/matinfo-tech/pii-airlock) ·
  [Issues](https://github.com/matinfo-tech/pii-airlock/issues)
