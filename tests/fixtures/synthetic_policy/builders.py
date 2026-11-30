"""Builders for isolated S5.2 synthetic policy tests; not production evidence data."""
from __future__ import annotations

from dataclasses import replace

from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment, ConstructionState, EvidenceBundle, EvidenceMatchSpec,
    ParticleHostAssignment, ProfileCompleteness, PunctuationMark, SourceTrust,
    StructuralOutcome, SubmissionSnapshot, TileMode, TokenKind, TokenOccurrence,
)
from src.game.language_evaluation.evidence_contracts import (
    EvidenceCollection, EvidenceProvenance, EvidenceRecord, EvidenceStatus,
    EvidenceType, MatchMethod, ReviewStatus,
)
from src.game.language_evaluation.submission_matcher import ExactStructuralMatcher


DATASET_VERSION = "synthetic-policy-s5-2-v1"
MATCHER_VERSION = "exact-structural-v1"


def make_snapshot(*, tile_mode=TileMode.ATTACHED, source_trust=SourceTrust.LIVE_SUBMISSION,
                  construction=None, context_completeness=ProfileCompleteness.COMPLETE,
                  intent_completeness=ProfileCompleteness.COMPLETE):
    prefix = "synthetic"
    kwargs = {}
    if source_trust is SourceTrust.TEST_ONLY_UNVERIFIED:
        kwargs = {
            "source_state_code": "COMPLETE_UNVERIFIED",
            "source_dataset_version": "variation-pilot-v1.1-s2.0",
            "source_structural_validation_status": "fixture_declared_not_runtime_validated",
        }
    tokens = (
        TokenOccurrence(f"{prefix}-t0", 0, "明日", "明日", TokenKind.LEXICAL),
        TokenOccurrence(f"{prefix}-t1", 1, "学校", "学校", TokenKind.LEXICAL),
        TokenOccurrence(f"{prefix}-t2", 2, "学校", "学校", TokenKind.LEXICAL),
        TokenOccurrence(f"{prefix}-p0", 3, "に", "に", TokenKind.PARTICLE),
        TokenOccurrence(f"{prefix}-v0", 4, "行きます", "行く", TokenKind.LEXICAL),
    )
    return SubmissionSnapshot(
        scenario_id="scenario-s5-2",
        tile_mode=tile_mode,
        surface_text="明日、学校学校に行きます。",
        construction=construction or ConstructionAssessment(
            ConstructionState.COMPLETE, StructuralOutcome.VALID
        ),
        token_occurrences=tokens,
        particle_assignments=(
            ParticleHostAssignment("slot-1", f"{prefix}-p0", "に", f"{prefix}-t2"),
        ),
        punctuation=(
            PunctuationMark(f"{prefix}-comma", 1, 0, "、"),
            PunctuationMark(f"{prefix}-period", 5, 0, "。"),
        ),
        context_id="context-s5-2",
        intent_id="intent-s5-2",
        context_profile_version="context-profile-v1",
        intent_profile_version="intent-profile-v1",
        context_completeness=context_completeness,
        intent_completeness=intent_completeness,
        source_trust=source_trust,
        **kwargs,
    )


def make_record(
    evidence_id,
    outcomes,
    *,
    dimensions=None,
    review_status=ReviewStatus.APPROVED,
    evidence_status=EvidenceStatus.VERIFIED,
    evidence_type=EvidenceType.ACCEPTED_ANSWER,
    context_scope=("context-s5-2",),
    intent_scope=("intent-s5-2",),
    feedback_refs=(),
    provenance_source_type="synthetic_policy_test",
):
    dimensions = tuple(dimensions or outcomes.keys())
    return EvidenceRecord(
        evidence_id=evidence_id,
        scenario_id="scenario-s5-2",
        evidence_type=evidence_type,
        dimension_scope=dimensions,
        review_status=review_status,
        provenance=EvidenceProvenance(
            provenance_source_type, "s5-2-fixture-pack", "v1",
            locator=f"tests/fixtures/synthetic_policy/{evidence_id}",
        ),
        record_version="synthetic-record-v1",
        evidence_status=evidence_status,
        context_scope=context_scope,
        intent_scope=intent_scope,
        match_method=MatchMethod.EXACT_STRUCTURAL,
        matched_submission_facts=("explicit-occurrence-aware-signature",),
        rationale="Synthetic test fixture only; not Japanese linguistic evidence.",
        feedback_refs=tuple(feedback_refs),
        dimension_outcomes=tuple((dimension, status) for dimension, status in outcomes.items()),
    )


def make_bundle(snapshot, records=()):
    records = tuple(records)
    collection = EvidenceCollection("scenario-s5-2", DATASET_VERSION, records)
    specs = tuple(
        EvidenceMatchSpec(
            spec_id=f"spec-{record.evidence_id}",
            evidence_id=record.evidence_id,
            scenario_id="scenario-s5-2",
            bundle_version=DATASET_VERSION,
            matcher_version=MATCHER_VERSION,
            context_id=(record.context_scope[0] if record.context_scope else "context-s5-2"),
            intent_id=(record.intent_scope[0] if record.intent_scope else "intent-s5-2"),
            context_profile_version="context-profile-v1",
            intent_profile_version="intent-profile-v1",
            match_method=MatchMethod.EXACT_STRUCTURAL,
            signature=snapshot.logical_signature(True),
            punctuation_sensitive=True,
        )
        for record in records
    )
    return EvidenceBundle(
        bundle_id="synthetic-bundle-s5-2",
        bundle_version=DATASET_VERSION,
        scenario_id="scenario-s5-2",
        matcher_version=MATCHER_VERSION,
        evidence_collection=collection,
        match_specs=specs,
    )


def run_match(snapshot, bundle):
    return ExactStructuralMatcher().match(snapshot, bundle)


def with_source_trust(snapshot, trust):
    if trust is SourceTrust.TEST_ONLY_UNVERIFIED:
        return replace(
            snapshot,
            source_trust=trust,
            source_state_code="COMPLETE_UNVERIFIED",
            source_dataset_version="variation-pilot-v1.1-s2.0",
            source_structural_validation_status="fixture_declared_not_runtime_validated",
        )
    return replace(
        snapshot,
        source_trust=trust,
        source_state_code=None,
        source_dataset_version=None,
        source_structural_validation_status=None,
    )
