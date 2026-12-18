<script setup lang="ts">
// The PII Airlock browser extension: a separate project, for AI chat websites.
// Store links only, no store badges or scripts: the docs load nothing from anyone else.
const sites = ['ChatGPT', 'Claude', 'Gemini', 'Copilot', 'Perplexity', 'Poe', 'Le Chat', 'Euria']
</script>

<template>
  <section class="extension-card" aria-labelledby="extension-card-title">
    <div class="extension-head">
      <span class="extension-icon">
        <img src="/icons/browser.svg" alt="" width="28" height="28">
      </span>
      <div>
        <p class="extension-kicker">Browser extension · free, open source</p>
        <h3 id="extension-card-title">PII Airlock for AI chat websites</h3>
      </div>
    </div>
    <p class="extension-text">
      The command cannot reach a chat website. The extension can: it replaces personal data in your message
      before you press send, and shows the answer with your real values back. Everything stays in your browser.
    </p>
    <ul class="extension-sites" aria-label="Supported sites">
      <li v-for="site in sites" :key="site">{{ site }}</li>
    </ul>
    <p class="extension-note">
      Lighter detection than the command: it finds emails, cards, IBANs, IDs and secrets with patterns, and
      names from a list of common first names, or with an optional on-device model.
    </p>
    <div class="extension-actions">
      <a class="extension-button brand"
         href="https://chromewebstore.google.com/detail/pii-airlock/idpeabdpdnjmkdichciggghcggoblbjg"
         target="_blank" rel="noopener">Add to Chrome</a>
      <a class="extension-button brand"
         href="https://addons.mozilla.org/en-US/firefox/addon/pii-airlock/"
         target="_blank" rel="noopener">Add to Firefox</a>
      <a class="extension-button alt" href="/use/browser-extension">How it differs →</a>
    </div>
  </section>
</template>

<style scoped>
.extension-card {
  margin: 24px 0;
  padding: 22px 24px;
  border: 1px solid var(--vp-c-divider);
  border-radius: var(--airlock-radius);
  background: var(--vp-c-bg-soft);
}
.extension-head {
  display: flex;
  align-items: center;
  gap: 14px;
}
.extension-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border: 1px solid var(--vp-c-divider);
  border-radius: var(--airlock-radius);
  background-color: var(--vp-c-bg);
}
.extension-kicker {
  margin: 0;
  font-size: 0.8em;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--vp-c-brand-1);
}
.extension-card h3 {
  margin: 2px 0 0;
  padding: 0;
  border: 0;
  font-size: 1.25em;
  letter-spacing: -0.01em;
}
.extension-text {
  margin: 14px 0 12px;
}
.extension-sites {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 12px;
  padding: 0;
  list-style: none;
}
.extension-sites li {
  margin: 0;
  padding: 3px 11px;
  border: 1px solid var(--vp-c-divider);
  border-radius: var(--airlock-radius-sm);
  background: var(--vp-c-bg);
  font-size: 0.85em;
  color: var(--vp-c-text-2);
}
.extension-note {
  margin: 0 0 16px;
  font-size: 0.9em;
  color: var(--vp-c-text-2);
}
.extension-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.extension-button {
  display: inline-block;
  padding: 0 18px;
  border: 1px solid transparent;
  border-radius: var(--airlock-radius);
  font-size: 0.9em;
  font-weight: 600;
  line-height: 38px;
  text-decoration: none !important;
  transition: background-color 0.25s, border-color 0.25s, color 0.25s;
}
.extension-button:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
.extension-button.brand {
  background-color: var(--vp-button-brand-bg);
  color: var(--vp-button-brand-text);
}
.extension-button.brand:hover {
  background-color: var(--vp-button-brand-hover-bg);
}
.extension-button.alt {
  border-color: var(--vp-c-divider);
  background-color: var(--vp-c-bg);
  color: var(--vp-c-text-1);
}
.extension-button.alt:hover {
  border-color: var(--vp-c-brand-2);
  color: var(--vp-c-brand-1);
}
</style>
