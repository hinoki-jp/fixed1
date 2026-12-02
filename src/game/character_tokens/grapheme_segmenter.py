"""Unicode Extended Grapheme Cluster segmentation for Character Tokens.

Raw text is never normalized or rewritten by this module.
"""
from __future__ import annotations

import regex


UNICODE_EGC_POLICY_VERSION = "UAX29-EGC-Unicode18.0.0-regex2026.11.30"
_GRAPHEME_PATTERN = regex.compile(r"\X")


class GraphemeSegmentationError(ValueError):
    """Raised when input cannot be represented as supported grapheme text."""


def split_graphemes(text: str) -> tuple[str, ...]:
    """Return the original text split into Unicode Extended Grapheme Clusters."""
    if not isinstance(text, str):
        raise GraphemeSegmentationError("text must be a string")
    if not text:
        return ()
    return tuple(_GRAPHEME_PATTERN.findall(text))


def require_single_grapheme(surface: str) -> str:
    """Validate and return exactly one non-whitespace EGC without normalization."""
    if not isinstance(surface, str) or not surface:
        raise GraphemeSegmentationError("surface must be a non-empty string")
    clusters = split_graphemes(surface)
    if len(clusters) != 1 or clusters[0] != surface:
        raise GraphemeSegmentationError("surface must contain exactly one Unicode grapheme cluster")
    if surface.isspace():
        raise GraphemeSegmentationError("whitespace is not a Character Token")
    return surface
