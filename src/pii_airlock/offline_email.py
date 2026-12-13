"""Presidio's email recognizer, without its request to the internet.

Presidio keeps an email address only if tldextract finds a known domain suffix in it.
tldextract's default downloads the public suffix list from publicsuffix.org on first use
and caches it under ~/.cache: a request leaving the machine. Here the copy of the list
bundled with tldextract is read instead, in memory: no request, no file.

Imported only where Presidio is (engine._build_registry).
"""

from __future__ import annotations

from functools import cache

import tldextract
from presidio_analyzer.predefined_recognizers import EmailRecognizer


@cache
def _extractor() -> tldextract.TLDExtract:
    return tldextract.TLDExtract(cache_dir=None, suffix_list_urls=(), fallback_to_snapshot=True)


class OfflineEmailRecognizer(EmailRecognizer):
    """EmailRecognizer that checks the domain against tldextract's bundled suffix list."""

    @classmethod
    def replacing(cls, recognizer: EmailRecognizer) -> OfflineEmailRecognizer:
        """The same recognizer (patterns, context, language, name), checked offline."""
        offline = cls.__new__(cls)
        offline.__dict__.update(vars(recognizer))
        return offline

    def validate_result(self, pattern_text: str) -> bool:
        return _extractor()(pattern_text).fqdn != ""
