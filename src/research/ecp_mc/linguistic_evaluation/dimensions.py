"""Four independent readiness contracts for linguistic evaluation (Phase E2).

This module assesses input sufficiency only. It never judges linguistic quality and
never creates DimensionEvaluation records.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .models import DimensionEligibility, EvaluationSubject, EvidenceRef
from .validation import require_non_empty_string
from .validation_bundle import subject_ref_for

DIMENSION_CONTRACT_VERSION: Final = "ecp-mc-four-dimension-contract-e2.0"
DECISION_METHOD_ID: Final = "dimension-component-readiness"
DECISION_METHOD_VERSION: Final = "1.0"

# Components are evidence-backed facts about available inputs, not quality labels.
COMPONENTS: Final = frozenset({
    "target_text", "language", "tokenization", "morphosyntactic_analysis",
    "syntactic_representation", "register", "genre_or_medium",
    "comparison_population", "comparable_reference_basis", "dialogue_context",
    "speaker_identity", "listener_identity", "participant_roles",
    "situation_or_topic", "audio_signal", "visual_signal", "participant_relationship", "cross_conversation_history",
    "semantic_task", "comparison_proposition_or_representation",
    "discourse_referent", "pragmatic_evidence",
})

FEATURES_BY_DIMENSION: Final = {
    "grammar": frozenset({"requires_tokenization", "requires_morphosyntax", "requires_syntax"}),
    "naturalness": frozenset({"requires_prosody", "requires_visual_behavior"}),
    "context": frozenset({
        "requires_prosody", "requires_visual_behavior", "requires_relationship_metadata",
        "requires_cross_conversation_speaker_history",
    }),
    "meaning": frozenset({
        "speaker_intent", "deictic_or_anaphoric", "ellipsis",
        "requires_prosody", "requires_visual_behavior", "requires_relationship_metadata",
    }),
}

BASE_REQUIREMENTS: Final = {
    "grammar": frozenset({"target_text", "language"}),
    "naturalness": frozenset({
        "target_text", "language", "register", "genre_or_medium",
        "comparison_population", "comparable_reference_basis",
    }),
    "context": frozenset({
        "target_text", "language", "dialogue_context", "speaker_identity",
        "participant_roles", "listener_identity", "situation_or_topic",
    }),
    "meaning": frozenset({
        "target_text", "language", "semantic_task",
        "comparison_proposition_or_representation",
    }),
}

CONDITIONAL_REQUIREMENTS: Final = {
    "grammar": {
        "requires_tokenization": frozenset({"tokenization"}),
        "requires_morphosyntax": frozenset({"morphosyntactic_analysis"}),
        "requires_syntax": frozenset({"syntactic_representation"}),
    },
    "naturalness": {
        "requires_prosody": frozenset({"audio_signal"}),
        "requires_visual_behavior": frozenset({"visual_signal"}),
    },
    "context": {
        "requires_prosody": frozenset({"audio_signal"}),
        "requires_visual_behavior": frozenset({"visual_signal"}),
        "requires_relationship_metadata": frozenset({"participant_relationship"}),
        "requires_cross_conversation_speaker_history": frozenset({
            "cross_conversation_history",
        }),
    },
    "meaning": {
        "speaker_intent": frozenset({
            "dialogue_context", "speaker_identity", "listener_identity",
            "participant_roles", "participant_relationship", "situation_or_topic", "pragmatic_evidence",
        }),
        "deictic_or_anaphoric": frozenset({
            "dialogue_context", "discourse_referent",
        }),
        "ellipsis": frozenset({"dialogue_context"}),
        "requires_prosody": frozenset({"audio_signal"}),
        "requires_visual_behavior": frozenset({"visual_signal"}),
        "requires_relationship_metadata": frozenset({"participant_relationship"}),
    },
}

PROFILE_IDS: Final = {
    "grammar": "grammar-minimum",
    "naturalness": "naturalness-minimum",
    "context": "context-minimum",
    "meaning": "meaning-minimum",
}


@dataclass(frozen=True, slots=True)
class ComponentEvidence:
    """One declared input component and the immutable evidence backing it."""

    component_id: str
    evidence_refs: tuple[EvidenceRef, ...]

    def __post_init__(self) -> None:
        require_non_empty_string(self.component_id, "component_id")
        if self.component_id not in COMPONENTS:
            raise ValueError(f"unknown component: {self.component_id}")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("component evidence_refs must be a non-empty tuple")
        if any(not isinstance(ref, EvidenceRef) for ref in self.evidence_refs):
            raise ValueError("component evidence_refs must contain EvidenceRef values")
        keys = [(x.evidence_id, x.revision, x.content_sha256) for x in self.evidence_refs]
        if len(keys) != len(set(keys)):
            raise ValueError("component evidence_refs must be unique")


@dataclass(frozen=True, slots=True)
class DimensionInputProfile:
    """Evidence-backed component inventory and explicit method feature flags."""

    components: tuple[ComponentEvidence, ...]
    method_features: tuple[str, ...] = ()
    out_of_scope_reason_code: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.components, tuple):
            raise ValueError("components must be an immutable tuple")
        if any(not isinstance(item, ComponentEvidence) for item in self.components):
            raise ValueError("components must contain ComponentEvidence values")
        ids = [item.component_id for item in self.components]
        if len(ids) != len(set(ids)):
            raise ValueError("component ids must be unique")
        if not isinstance(self.method_features, tuple):
            raise ValueError("method_features must be an immutable tuple")
        if any(not isinstance(feature, str) or not feature.strip() for feature in self.method_features):
            raise ValueError("method_features must contain non-empty strings")
        if len(self.method_features) != len(set(self.method_features)):
            raise ValueError("method_features must be unique")
        if self.out_of_scope_reason_code is not None:
            require_non_empty_string(self.out_of_scope_reason_code, "out_of_scope_reason_code")


def required_components(dimension_id: str, method_features: tuple[str, ...] = ()) -> frozenset[str]:
    """Return the exact requirements for a dimension and declared method features."""
    if dimension_id not in BASE_REQUIREMENTS:
        raise ValueError(f"unsupported dimension_id: {dimension_id}")
    allowed = FEATURES_BY_DIMENSION[dimension_id]
    unknown = set(method_features) - allowed
    if unknown:
        raise ValueError(f"unsupported method features for {dimension_id}: {sorted(unknown)}")
    required = set(BASE_REQUIREMENTS[dimension_id])
    for feature in method_features:
        required.update(CONDITIONAL_REQUIREMENTS[dimension_id][feature])
    return frozenset(required)


def assess_dimension_eligibility(
    *,
    subject: EvaluationSubject,
    dimension_id: str,
    profile: DimensionInputProfile,
    eligibility_id: str,
    revision: int = 1,
) -> DimensionEligibility:
    """Produce an E1 readiness record; no linguistic evaluation is performed."""
    if not isinstance(subject, EvaluationSubject):
        raise ValueError("subject must be an EvaluationSubject")
    if not isinstance(profile, DimensionInputProfile):
        raise ValueError("profile must be a DimensionInputProfile")
    require_non_empty_string(eligibility_id, "eligibility_id")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("revision must be a positive integer")

    required = required_components(dimension_id, profile.method_features)
    available = {item.component_id for item in profile.components}
    missing = tuple(sorted(required - available))
    component_map = {item.component_id: item for item in profile.components}
    if "target_text" in component_map:
        declared_target_keys = {
            (x.evidence_id, x.revision, x.content_sha256)
            for x in component_map["target_text"].evidence_refs
        }
        subject_target_keys = {
            (x.evidence_id, x.revision, x.content_sha256)
            for x in subject.target_evidence_refs
        }
        if not subject_target_keys.issubset(declared_target_keys):
            raise ValueError("target_text component must cite every EvaluationSubject target evidence reference")

    evidence_by_key = {}
    for item in profile.components:
        for ref in item.evidence_refs:
            evidence_by_key[(ref.evidence_id, ref.revision, ref.content_sha256)] = ref
    evidence_refs = tuple(evidence_by_key[key] for key in sorted(evidence_by_key))

    if profile.out_of_scope_reason_code is not None:
        decision = "OUT_OF_SCOPE"
        missing = ()
        reason_codes = (profile.out_of_scope_reason_code,)
    elif missing:
        decision = "NOT_ELIGIBLE"
        reason_codes = ("MISSING_REQUIRED_COMPONENTS",)
    else:
        decision = "ELIGIBLE"
        reason_codes = ()

    return DimensionEligibility(
        eligibility_id=eligibility_id,
        revision=revision,
        subject_ref=subject_ref_for(subject),
        dimension_id=dimension_id,
        decision=decision,
        requirement_profile_id=(PROFILE_IDS[dimension_id] + ("+" + ",".join(profile.method_features) if profile.method_features else "")),
        requirement_profile_version=DIMENSION_CONTRACT_VERSION,
        available_components=tuple(sorted(available)),
        missing_components=missing,
        evidence_refs=evidence_refs,
        decision_reason_codes=reason_codes,
        decision_method_id=DECISION_METHOD_ID,
        decision_method_version=DECISION_METHOD_VERSION,
    )


def require_eligible_for_evaluation(eligibility: DimensionEligibility) -> None:
    """Fail closed; E1 bundle validation remains the final cross-record execution gate."""
    if not isinstance(eligibility, DimensionEligibility):
        raise ValueError("eligibility must be a DimensionEligibility")
    if eligibility.decision != "ELIGIBLE":
        raise ValueError(
            f"{eligibility.dimension_id} evaluation is prohibited: "
            f"eligibility is {eligibility.decision}"
        )
    if eligibility.requirement_profile_version != DIMENSION_CONTRACT_VERSION:
        raise ValueError("unsupported E2 requirement profile version")
    profile_base = PROFILE_IDS.get(eligibility.dimension_id)
    if profile_base is None or not (
        eligibility.requirement_profile_id == profile_base
        or eligibility.requirement_profile_id.startswith(profile_base + "+")
    ):
        raise ValueError("eligibility requirement profile does not match its dimension")
    suffix = eligibility.requirement_profile_id[len(profile_base):]
    features = tuple(suffix[1:].split(",")) if suffix else ()
    expected = required_components(eligibility.dimension_id, features)
    missing = expected - set(eligibility.available_components)
    if missing:
        raise ValueError(f"eligibility record omits required components: {sorted(missing)}")
