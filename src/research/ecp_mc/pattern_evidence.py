"""Deterministic Pattern-to-Turn evidence matching; never assigns linguistic scores."""
from __future__ import annotations

from .models.pattern_evidence import (
    PatternEvidenceResult, PatternReviewEvidence, UNVERIFIED_DIMENSIONS,
)


def evaluate_pattern_evidence(
    evidence: PatternReviewEvidence,
    *,
    submitted_pattern_id: str,
    source_dialogue_id: str,
    source_turn_id: str,
    source_segment_ids: tuple[str, ...],
) -> PatternEvidenceResult:
    """Match exact reviewed alternative provenance; leave all language dimensions Unverified."""
    if not isinstance(evidence, PatternReviewEvidence):
        raise TypeError("Pattern evidence evaluation requires a PatternReviewEvidence record")
    if any(not isinstance(value, str) or not value.strip() for value in (
        submitted_pattern_id, source_dialogue_id, source_turn_id,
    )):
        raise ValueError("submitted Pattern, Dialogue and Turn identities must be non-empty")
    if (not isinstance(source_segment_ids, tuple)
            or not source_segment_ids
            or any(not isinstance(value, str) or not value.strip() for value in source_segment_ids)
            or len(source_segment_ids) != len(set(source_segment_ids))):
        raise ValueError("submitted Pattern evidence requires unique exact source Segment IDs")

    exact_mapping = (
        submitted_pattern_id == evidence.pattern_id
        and source_dialogue_id == evidence.source_dialogue_id
        and source_turn_id == evidence.source_turn_id
        and source_segment_ids == evidence.source_segment_ids
        and evidence.relation == "alternative_draft"
    )
    if not exact_mapping:
        status = "MISMATCH"
    elif evidence.review_status in {"REVIEWED", "APPROVED"} and (
        evidence.reviewer_id and evidence.evidence_refs
    ):
        status = "RECOGNIZED_REVIEWED_ALTERNATIVE"
    else:
        status = "UNVERIFIED"

    return PatternEvidenceResult(
        status=status,
        pattern_id=evidence.pattern_id,
        dialogue_id=evidence.source_dialogue_id,
        turn_id=evidence.source_turn_id,
        source_segment_ids=evidence.source_segment_ids,
        review_status=evidence.review_status,
        reviewer_id=evidence.reviewer_id,
        evidence_refs=evidence.evidence_refs,
        evaluation_status=UNVERIFIED_DIMENSIONS,
    )
