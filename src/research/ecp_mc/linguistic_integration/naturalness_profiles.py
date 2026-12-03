"""Naturalness reference profiles and source-neutral E2 readiness adapters.

This layer records comparison-population suitability and input readiness only.
It never assigns Naturalness quality and never creates DimensionEvaluation records.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Final

from ..linguistic_evaluation import (
    ComponentEvidence,
    DimensionEligibility,
    DimensionInputProfile,
    EvaluationSubject,
    EvidenceRef,
    assess_dimension_eligibility,
)

RIGHTS_CLEAR: Final = "CLEAR_FOR_DECLARED_RESEARCH_SCOPE"
RIGHTS_REVIEW: Final = "REVIEW_REQUIRED"
RIGHTS_RESTRICTED: Final = "RESTRICTED_ACCESS"
PROFILE_REGISTRY_VERSION: Final = "naturalness-reference-profiles-1.0"


@dataclass(frozen=True, slots=True)
class NaturalnessReferenceProfile:
    profile_id: str
    language: str
    register: str
    genre_or_medium: str
    comparison_population: str
    comparable_reference_basis: str
    source_locator: str
    rights_status: str
    usage_scope: str
    capability: str
    full_sentence_comparison: bool
    evidence_ref: EvidenceRef

    def __post_init__(self) -> None:
        for name in ("profile_id", "language", "register", "genre_or_medium",
                     "comparison_population", "comparable_reference_basis",
                     "source_locator", "rights_status", "usage_scope", "capability"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.full_sentence_comparison, bool):
            raise ValueError("full_sentence_comparison must be boolean")
        if not isinstance(self.evidence_ref, EvidenceRef):
            raise ValueError("evidence_ref must be EvidenceRef")


def _profile_ref(profile_id: str, payload: dict) -> EvidenceRef:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return EvidenceRef(
        evidence_id=f"NAT-PROFILE:{profile_id}",
        revision=1,
        content_sha256=hashlib.sha256(encoded.encode("utf-8")).hexdigest(),
    )


def _make_profile(profile_id: str, **fields) -> NaturalnessReferenceProfile:
    evidence_payload = {"registry_version": PROFILE_REGISTRY_VERSION, **fields}
    return NaturalnessReferenceProfile(
        profile_id=profile_id,
        evidence_ref=_profile_ref(profile_id, evidence_payload),
        **fields,
    )


NATURALNESS_REFERENCE_PROFILES: Final = {
    "NAT-CHAT-MRMP": _make_profile(
        "NAT-CHAT-MRMP", language="ja",
        register="casual conversational chat",
        genre_or_medium="multi-party text chat",
        comparison_population=("66 MRMP corpus participants; native-speaker status not asserted; "
                               "First-time and Family strata remain separate"),
        comparable_reference_basis=("Pinned MRMP revision e6e39cb896df88781c7a2e0451226a527c5f1e2e; "
                                    "960 dialogues and 100,680 utterances; 477 First-time / 483 Family"),
        source_locator="https://github.com/nu-dialogue/multi-relational-multi-party-chat-corpus",
        rights_status=RIGHTS_REVIEW,
        usage_scope="INTERNAL_RESEARCH_ONLY_PENDING_RIGHTS_METADATA_CLARIFICATION",
        capability="FULL_TEXT_CHAT_REFERENCE_CANDIDATE",
        full_sentence_comparison=True,
    ),
    "NAT-WRITTEN-BCCWJ1": _make_profile(
        "NAT-WRITTEN-BCCWJ1", language="ja",
        register="published written Japanese; genre must be declared per observation",
        genre_or_medium="genre-stratified published text",
        comparison_population="BCCWJ1 stratified publication sample; not a rater panel",
        comparable_reference_basis="104.3 million words; approximately 1976-2006 (main body 1986-2006); genre-matched query observations required",
        source_locator="https://clrd.ninjal.ac.jp/bccwj/en/",
        rights_status=RIGHTS_REVIEW,
        usage_scope="PERMITTED_QUERY_ACCESS_ONLY; NO_CORPUS_TEXT_REPRODUCTION_OR_BULK_IMPORT",
        capability="AGGREGATE_QUERY_OBSERVATIONS",
        full_sentence_comparison=False,
    ),
    "NAT-WRITTEN-BCCWJ2": _make_profile(
        "NAT-WRITTEN-BCCWJ2", language="ja",
        register="published written Japanese; book genre and period must be declared",
        genre_or_medium="published books, 2006-2010 released sample",
        comparison_population="BCCWJ2 released book sample; not a rater panel",
        comparable_reference_basis="Approximately 23 million words released as of 2026-03-24; partial book sample only",
        source_locator="https://www2.ninjal.ac.jp/BCCWJ2/",
        rights_status=RIGHTS_REVIEW,
        usage_scope="PERMITTED_QUERY_ACCESS_ONLY; NO_CORPUS_TEXT_REPRODUCTION_OR_BULK_IMPORT",
        capability="AGGREGATE_QUERY_OBSERVATIONS",
        full_sentence_comparison=False,
    ),
    "NAT-SPOKEN-CEJC": _make_profile(
        "NAT-SPOKEN-CEJC", language="ja",
        register="everyday spontaneous spoken Japanese",
        genre_or_medium="face-to-face spoken conversation",
        comparison_population="862 distinct speakers; 1,675 speaker instances; 40 core informants are a separate subset",
        comparable_reference_basis="200 hours / 577 conversations; Chūnagon supports morphological query observations, not full transcript matching",
        source_locator="https://www2.ninjal.ac.jp/conversation/cejc/design.html",
        rights_status=RIGHTS_RESTRICTED,
        usage_scope="RESEARCH_EDUCATION_QUERY_ONLY_UNDER_ACCESS_TERMS; LICENSED_EDITION_REQUIRED_FOR_FULL_TRANSCRIPT_WORK",
        capability="MORPHOLOGICAL_QUERY_ONLY",
        full_sentence_comparison=False,
    ),
}


@dataclass(frozen=True, slots=True)
class BCCWJQueryObservation:
    """Aggregate-only query observation. No query string, KWIC, or corpus excerpt."""

    profile_id: str
    query_fingerprint_sha256: str
    query_method: str
    corpus_edition: str
    genre_stratum: str
    period_stratum: str
    hit_count: int
    denominator: int
    denominator_unit: str
    queried_at: str
    interface_name: str
    source_locator: str

    def __post_init__(self) -> None:
        if self.profile_id not in {"NAT-WRITTEN-BCCWJ1", "NAT-WRITTEN-BCCWJ2"}:
            raise ValueError("BCCWJ observation requires a BCCWJ1 or BCCWJ2 profile")
        if len(self.query_fingerprint_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.query_fingerprint_sha256):
            raise ValueError("query_fingerprint_sha256 must be lowercase SHA-256")
        for name in ("query_method", "corpus_edition", "genre_stratum", "period_stratum",
                     "denominator_unit", "queried_at", "interface_name", "source_locator"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be non-empty")
        for name in ("hit_count", "denominator"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.denominator == 0 or self.hit_count > self.denominator:
            raise ValueError("require 0 <= hit_count <= denominator and denominator > 0")
        if self.profile_id.endswith("BCCWJ1") != (self.corpus_edition == "BCCWJ1"):
            raise ValueError("corpus_edition does not match profile_id")
        if self.profile_id.endswith("BCCWJ2") != (self.corpus_edition == "BCCWJ2"):
            raise ValueError("corpus_edition does not match profile_id")


@dataclass(frozen=True, slots=True)
class BCCWJQueryEvidence:
    observation: BCCWJQueryObservation
    evidence_ref: EvidenceRef
    aggregate_json: str


def adapt_bccwj_query_observation(observation: BCCWJQueryObservation) -> BCCWJQueryEvidence:
    """Convert permitted aggregate query metadata into one E1 evidence reference."""
    if not isinstance(observation, BCCWJQueryObservation):
        raise ValueError("observation must be a BCCWJQueryObservation")
    payload = {
        "profile_id": observation.profile_id,
        "query_fingerprint_sha256": observation.query_fingerprint_sha256,
        "query_method": observation.query_method,
        "corpus_edition": observation.corpus_edition,
        "genre_stratum": observation.genre_stratum,
        "period_stratum": observation.period_stratum,
        "hit_count": observation.hit_count,
        "denominator": observation.denominator,
        "denominator_unit": observation.denominator_unit,
        "queried_at": observation.queried_at,
        "interface_name": observation.interface_name,
        "source_locator": observation.source_locator,
        "data_policy": "AGGREGATE_COUNTS_ONLY_NO_QUERY_TEXT_NO_KWIC_NO_CORPUS_EXCERPTS",
    }
    aggregate_json = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(aggregate_json.encode("utf-8")).hexdigest()
    ref = EvidenceRef(
        evidence_id=f"BCCWJ:{observation.profile_id}:QUERY:{digest[:20]}",
        revision=1,
        content_sha256=digest,
    )
    return BCCWJQueryEvidence(observation, ref, aggregate_json)


def build_naturalness_readiness(
    *,
    subject: EvaluationSubject,
    profile_id: str,
    eligibility_id: str,
    observation_evidence: tuple[EvidenceRef, ...] = (),
) -> DimensionEligibility:
    """Build E2 Naturalness readiness from a registered profile and evidence.

    Profile rights status is intentionally not folded into E2 eligibility.
    CEJC is query-limited: it cannot establish full-sentence comparable basis
    from Chūnagon observations, so this adapter fails closed for CEJC.
    """
    if not isinstance(subject, EvaluationSubject):
        raise ValueError("subject must be an EvaluationSubject")
    profile = NATURALNESS_REFERENCE_PROFILES.get(profile_id)
    if profile is None:
        raise ValueError(f"unknown Naturalness profile: {profile_id}")
    if profile_id == "NAT-SPOKEN-CEJC":
        raise ValueError("CEJC Chūnagon profile is query-limited; full-sentence Naturalness readiness is unsupported")
    if subject.language != profile.language:
        raise ValueError("subject language does not match Naturalness profile")
    if any(not isinstance(ref, EvidenceRef) for ref in observation_evidence):
        raise ValueError("observation_evidence must contain EvidenceRef values")
    if profile_id.startswith("NAT-WRITTEN-BCCWJ"):
        expected_prefix = f"BCCWJ:{profile_id}:QUERY:"
        if not observation_evidence:
            raise ValueError("BCCWJ readiness requires at least one aggregate query observation")
        if any(not ref.evidence_id.startswith(expected_prefix) for ref in observation_evidence):
            raise ValueError("BCCWJ query observation profile does not match selected profile")
    elif observation_evidence:
        raise ValueError("query observations are only accepted for BCCWJ profiles")
    target_refs = subject.target_evidence_refs
    components = [
        ComponentEvidence("target_text", target_refs),
        ComponentEvidence("language", (profile.evidence_ref,)),
        ComponentEvidence("register", (profile.evidence_ref,)),
        ComponentEvidence("genre_or_medium", (profile.evidence_ref,)),
        ComponentEvidence("comparison_population", (profile.evidence_ref,)),
    ]
    basis_refs = (profile.evidence_ref,) + tuple(observation_evidence)
    components.append(ComponentEvidence("comparable_reference_basis", basis_refs))
    return assess_dimension_eligibility(
        subject=subject,
        dimension_id="naturalness",
        profile=DimensionInputProfile(tuple(components)),
        eligibility_id=eligibility_id,
    )


def get_naturalness_profile(profile_id: str) -> NaturalnessReferenceProfile:
    try:
        return NATURALNESS_REFERENCE_PROFILES[profile_id]
    except KeyError as exc:
        raise ValueError(f"unknown Naturalness profile: {profile_id}") from exc
