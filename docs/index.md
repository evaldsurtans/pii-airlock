---
layout: home
hero:
  name: pii-airlock
  text: Use AI without sharing real personal data
  tagline: Names, emails, phone numbers and passwords are swapped for placeholders before your text leaves your computer, then put back in the answer.
  image:
    src: /logo.png
    alt: pii-airlock
    width: 270
  actions:
    - theme: brand
      text: I use Claude Code or Copilot
      link: /guide/quick-start
    - theme: brand
      text: I use another AI app or SDK
      link: /guide/quick-start-gateway
    - theme: alt
      text: I want to clean a file
      link: /use/files-and-text
    - theme: alt
      text: I write Python code
      link: /use/python-library
    - theme: alt
      text: What is it?
      link: /guide/what-is-it
features:
  - icon:
      src: /icons/laptop.svg
      alt: ''
      width: 28
      height: 28
    title: Stays on your computer
    details: Detection runs locally. The AI provider only ever sees placeholders such as <code>&lt;PERSON_482913&gt;</code>.
  - icon:
      src: /icons/restore.svg
      alt: ''
      width: 28
      height: 28
    title: Reversible
    details: The answer comes back with your real names and emails in place, so you read it as usual.
  - icon:
      src: /icons/plug.svg
      alt: ''
      width: 28
      height: 28
    title: Works with your tools
    details: Claude Code, GitHub Copilot, Cursor, Codex, Aider, Continue and anything that lets you set a base URL.
  - icon:
      src: /icons/sliders.svg
      alt: ''
      width: 28
      height: 28
    title: You decide what counts
    details: Tell it which words are never sensitive (your company) or always sensitive (a code name), in one command.
---

## See it in one picture

```text
You write:            Email John Smith (john@acme.com) about the invoice.
The AI receives:      Email <PERSON_482913> (<EMAIL_ADDRESS_093117>) about the invoice.
The AI answers:       Dear <PERSON_482913>, regarding the invoice…
You read:             Dear John Smith, regarding the invoice…
```

<p align="center">
  <img src="/demo.gif"
       alt="Terminal demo: pii-airlock scrubs a name and an email from a prompt, then restores them in the reply"
       width="760" loading="lazy">
</p>

## Which tool do you use?

<SetupPicker />

::: tip New here?
Read [What is pii-airlock?](/guide/what-is-it), then [pick your setup](/use/pick-your-setup) and follow its
quick start. You do not need to know Python. You do need to be comfortable pasting a few commands into a terminal.
:::

## In ChatGPT, claude.ai and other chat websites

<ExtensionCard />

## For you, or for your code

pii-airlock comes as two packages. Both find personal data the same way; they differ in who uses them.

| | **pii-airlock**: the command | **pii-airlock-core**: the library |
|---|---|---|
| **For** | You, with your AI tools | Your own Python code |
| **Gives** | The `pii-airlock` command: hooks for Claude Code and Copilot, the gateway, files and text by hand | `from pii_airlock import anonymize, restore`, nothing else |
| **Install** | `pipx install pii-airlock` or `brew install matinfo-tech/tap/pii-airlock` | `pip install pii-airlock-core`, in your project's environment |
| **Start with** | [Pick your setup](/use/pick-your-setup) | [Use it from Python](/use/python-library) |

```python
from pii_airlock import anonymize, restore

result = anonymize("Call Jean Dupont on 06 12 34 56 78")
print(result.text)                           # Call <PERSON_1> on <PHONE_NUMBER_1>
print(restore(reply, result.mapping))        # reply: your model's answer, with the real values back
```

You can have both: the command for yourself, installed with pipx or Homebrew, and the library in each project
that imports it. pipx and Homebrew keep the command in its own environment, which your code cannot import from.
The two share the language models the command downloads.
