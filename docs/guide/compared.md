# How it compares

pii-airlock is not a new detection engine. It is built on [Microsoft Presidio](https://microsoft.github.io/presidio/),
the open-source standard for finding personal data, and adds what Presidio leaves to you when the data is going to
an AI: placeholders the AI can work with, the originals put back in its answer, and a place in your AI tools to
do it.

## In one sentence each

- **Presidio** finds personal data in text, and can mask or replace it. It is a toolkit: you write the program
  around it.
- **pii-airlock** is that program for AI use, on your own computer: it cleans what you send to an AI and restores
  the answer, inside the tools you already use.

## What Presidio gives you, and what it leaves to you

Presidio has two parts:

- **Presidio Analyzer** finds the data. pii-airlock uses it (see
  [How detection works](/reference/detected-types#how-detection-works)).
- **Presidio Anonymizer** changes what was found: replace it with a label, redact it, mask it, hash it or
  encrypt it. pii-airlock does not use it.

Presidio Anonymizer is built for one-way cleaning, such as removing names from logs or a dataset. For a
conversation with an AI, you need more:

| Need | Presidio alone | pii-airlock |
|---|---|---|
| Undo the replacement in the AI's answer | Only for encrypted values: the AI sees a block of ciphertext, which it may change or drop | Every placeholder is restored, also in an answer streamed word by word |
| The same person gets the same placeholder in every message | No: one text at a time, you keep track yourself | Yes, from a secret key: the same placeholder all day (or week), in every request |
| Text the AI can read naturally | `<PERSON>` labels, `*****` masks or hashes | Placeholders, or realistic fake values that keep a phone or IBAN valid ([Placeholders explained](/customize/placeholders)) |
| Keep the originals safe until they are restored | Your job | Encrypted map, kept out of Git ([Data handling](/reference/data-handling)) |
| Plug into Claude Code, Copilot or an AI SDK | Your job | Hooks (`pii-airlock init`) and a local gateway (`pii-airlock proxy`) |
| Code, logs and file paths | Many false names (`Run`, `Traceback`, `/usr/bin`) | Filtered ([Developer content](/reference/detected-types#developer-content)) |
| API keys and passwords | Not detected | Detected as `SECRET` |
| Offline | Its email check downloads a list on first use | No network request |

## Other tools that use Presidio for AI

Two well-known tools also put Presidio in front of an AI. Both are good choices in their own setting.

- **LangChain's reversible anonymizer** (`PresidioReversibleAnonymizer`, in the `langchain_experimental`
  package) replaces values with fakes, keeps a map and restores the answer. It works inside a LangChain
  program, and the package is marked as experimental. Pick it if your application is already built on
  LangChain.
- **LiteLLM's Presidio guardrail** masks requests in the LiteLLM proxy and can restore the values in answers
  (`output_parse_pii`). It calls Presidio running as separate services, which its docs set up as Docker
  containers. Pick it if your
  team already runs LiteLLM as a shared gateway on a server.

pii-airlock is for a different place: one person's computer, and the AI tools a developer uses every day.
Nothing to deploy, and it also covers what those two do not: hooks that check prompts and tool calls in
Claude Code and Copilot before they are sent, and files (text, CSV, JSON, Word, PDF) cleaned before you
share them.

## Cloud privacy services and provider promises

- **Cloud detection services** (Google Cloud Sensitive Data Protection, Amazon Comprehend, Azure AI Language)
  detect personal data well, but the text is sent to that cloud to be checked. They are cloud APIs, used to
  scan data stores and pipelines, not a step between you and your AI tools.
- **An AI provider's privacy terms** (no training on your data, limited retention) are a promise about what
  happens after the data arrives. The data still leaves your computer. pii-airlock works before that: the
  provider never receives the values it replaced.

The two add up: keep the provider's terms, and send it less.

## What pii-airlock is not

- **Not a guarantee.** Detection can miss a value or flag a word that is not personal
  ([Safety and limits](/guide/safety), [Detection quality](/reference/detection-quality)).
- **Not a compliance program.** It reduces what leaves your computer; it does not replace your data
  protection rules, contracts or audits.
- **Not a team server.** It is designed for one person's computer. For a shared gateway, look at LiteLLM above.
- **Not for chat websites.** claude.ai or ChatGPT.com in a browser do not go through it. For those, use the
  [PII Airlock browser extension](/use/browser-extension), a separate project with lighter detection, or clean
  the text with [`pii-airlock scrub`](/use/files-and-text) before pasting it.

## Summary

| You want to | Use |
|---|---|
| Find personal data in your own program, and build the rest | Presidio |
| Remove personal data for good (logs, datasets) | Presidio Anonymizer |
| Protect an application built on LangChain | LangChain's reversible anonymizer |
| Run a shared AI gateway for a team | LiteLLM with its Presidio guardrail |
| Scan cloud storage for personal data | A cloud detection service |
| Use AI tools on your computer without sending personal data, and get readable answers back | pii-airlock |
| Do the same in ChatGPT, claude.ai and other chat websites | The [PII Airlock browser extension](/use/browser-extension) |

The descriptions of other tools reflect their public documentation in December 2026. Check it for the
current state.
