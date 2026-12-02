"""Isolated ECP Multi-Sentence Composition research package.

This package is not imported by the production game or existing app entry points.
"""
from .grapheme_segmenter import EGC_POLICY_ID, segment_graphemes
from .pattern_evidence import evaluate_pattern_evidence

__all__ = ["EGC_POLICY_ID", "segment_graphemes", "evaluate_pattern_evidence"]
