# The browser extension

The `pii-airlock` command cannot protect a chat website such as ChatGPT.com or claude.ai: the website sends your
messages itself, and gives you no setting to route them through pii-airlock. For those, there is a separate
project by the same author: **PII Airlock**, a free, open-source browser extension.

<p>
  <a href="https://chromewebstore.google.com/detail/pii-airlock/idpeabdpdnjmkdichciggghcggoblbjg" target="_blank" rel="noopener">Add to Chrome</a>
  ·
  <a href="https://addons.mozilla.org/en-US/firefox/addon/pii-airlock/" target="_blank" rel="noopener">Add to Firefox</a>
  ·
  <a href="https://github.com/matinfo-tech/pii-airlock-extension" target="_blank" rel="noopener">Source on GitHub</a>
</p>

## What it does

1. You type or paste a message in an AI chat. A small tab on the message box counts what will be replaced.
2. When you press Enter or the send button, it replaces personal data with placeholders such as
   `<EMAIL_ADDRESS_1>`, then sends the message.
3. The answer is shown with your real values put back, on your screen only.

If the check fails for any reason, the message is not sent. Everything runs in your browser: no account, no
server, no analytics.

**Sites:** ChatGPT, Claude, Gemini, Copilot (including Microsoft 365), Perplexity, Poe, Le Chat (Mistral) and
Euria (Infomaniak). It does not run on any other site.

**Modes:** Auto (the default, replaces silently), Review (shows what will be replaced, you can untick items) and
Off, plus a per-site switch, a one-hour pause, and allow and deny lists.

## How it differs from the command

Both replace personal data with placeholders before it leaves your computer. They are separate programs, with
separate detection.

| | The extension | The `pii-airlock` command |
|---|---|---|
| **Protects** | Chat websites in your browser | AI coding tools, apps and SDKs, files, your Python code |
| **Install** | From the browser's store, one click | `pipx`, Homebrew or `pip` |
| **Emails, cards, IBANs, IDs, secrets** | Patterns, in the browser | Patterns and [Presidio](/reference/detected-types#how-detection-works) |
| **Names** | A list of common first names, or an optional on-device model (a 181 MB download, once) | A spaCy language model for each language, tuned for code and logs |
| **Places, organizations** | Flagged, not replaced by default | Replaced |
| **Placeholders** | Numbered per tab (`<PERSON_1>`), kept in memory | Stable from a secret key (`<PERSON_482913>`), or [realistic fakes](/customize/placeholders) |
| **The answer** | Real values shown on screen; the site's Copy button copies placeholders | Real values restored in the answer itself |

In short: the extension is lighter. Without the optional model it misses more names, especially rare surnames and
names that are not in its list. Turn on **Better name detection** in its settings if names matter in your chats.

## Its limits

- File attachments, voice input and screenshots are not checked.
- A redesign of a chat website can break it until it is updated. Its toolbar popup then says that it found no
  message box, rather than claiming protection.
- The real values are shown in the page, where the site's own scripts could read them. What is **sent** only
  ever contains placeholders.

The extension's [README](https://github.com/matinfo-tech/pii-airlock-extension#readme) and
[privacy policy](https://github.com/matinfo-tech/pii-airlock-extension/blob/main/PRIVACY.md) have the details.
