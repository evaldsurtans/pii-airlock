"""Format handler protocol.

A handler receives the raw file contents and a `scrub` callable (str -> str)
that anonymizes a single piece of text. It applies that callable to every
textual segment of the format and returns the reassembled output.

Reversibility comes for free: the same Mapping closed over by `scrub` is used
across all segments, and `Mapping.restore` runs on the textual output.
"""

from __future__ import annotations

from collections.abc import Callable

from ..errors import AirlockError, MissingDependency

Scrubber = Callable[[str], str]
#: (entity_type, value) -> token; replaces a whole value known to be PII
Tokenizer = Callable[[str, str], str]


class MissingExtra(MissingDependency):
    """A format's library (`package`) is missing."""

    def __init__(self, package: str) -> None:
        super().__init__(package, "This format")


class Unreadable(AirlockError, ValueError):
    """The file is not the format its handler reads (corrupt, or another format renamed).
    The message never quotes the file: a parser's error can hold its content."""


class Handler:
    """Base format handler."""

    #: read the source file as bytes (True) or decoded text (False)
    reads_binary: bool = False
    #: the output is binary (True) or text (False)
    binary_output: bool = False
    #: suffix for a default output file
    out_suffix: str = ".txt"
    #: scrub() passes many small strings (cells, runs) to the scrubber, worth
    #: analyzing as one batch first
    many_texts: bool = False

    def __init__(self, raw: str | bytes) -> None:
        self.raw = raw
        #: (part name, content type) of what scrub() could not read and left as it
        #: is: a picture, or a file of another type inside a document
        self.unchecked: list[tuple[str, str]] = []

    def scrub(
        self, scrub: Scrubber, tokenize: Tokenizer | None = None
    ) -> str | bytes:  # pragma: no cover - abstract
        raise NotImplementedError
