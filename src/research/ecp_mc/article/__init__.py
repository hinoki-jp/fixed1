"""Deterministic, internal Research-only Dialogue-to-Article foundation (ECP-MC-3E)."""

from .editorial_brief import create_editorial_brief, validate_editorial_brief
from .models import EditorialBrief, SourceAttribution, SourceSelection
from .source_selection import load_source_selection

__all__ = [
    "EditorialBrief",
    "SourceAttribution",
    "SourceSelection",
    "create_editorial_brief",
    "load_source_selection",
    "validate_editorial_brief",
]
