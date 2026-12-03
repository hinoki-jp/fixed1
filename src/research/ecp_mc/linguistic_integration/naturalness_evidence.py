"""E4 Naturalness evidence decomposition.

The module keeps frequency, dispersion, register compatibility, and human norming
as independent evidence channels. It deliberately computes no composite score,
quality label, or DimensionEvaluation.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Final, Literal

from ..linguistic_evaluation import EvidenceRef, EvaluationSubject
from .naturalness_profiles import (
    BCCWJQueryEvidence,
    NATURALNESS_REFERENCE_PROFILES,
    NaturalnessReferenceProfile,
)

E4_CONTRACT_VERSION: Final = "ecp-mc-naturalness-evidence-e4.0"
EvidenceState = Literal["OBSERVED", "INSUFFICIENT", "UNAVAILABLE", "NOT_APPLICABLE"]
RegisterFitState = Literal["MATCH", "PARTIAL_MATCH", "MISMATCH", "UNVERIFIED"]
NormingReviewState = Literal["REVIEWED", "NOT_REVIEWED", "INSUFFICIENT"]
_ALLOWED_EVIDENCE_STATES = {"OBSERVED", "INSUFFICIENT", "UNAVAILABLE", "NOT_APPLICABLE"}
_ALLOWED_REGISTER_STATES = {"MATCH", "PARTIAL_MATCH", "MISMATCH", "UNVERIFIED"}
_ALLOWED_NORMING_STATES = {"REVIEWED", "NOT_REVIEWED", "INSUFFICIENT"}


def _nonempty(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _positive_int(value: int, field: str, *, allow_zero: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if allow_zero else 1):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{field} must be a {qualifier} integer")


def _distinct_refs(refs: tuple[EvidenceRef, ...], field: str, *, allow_empty: bool = False) -> None:
    if not isinstance(refs, tuple) or (not refs and not allow_empty):
        raise ValueError(f"{field} must be a non-empty tuple of EvidenceRef")
    if any(not isinstance(ref, EvidenceRef) for ref in refs):
        raise ValueError(f"{field} must contain EvidenceRef values")
    keys = [(x.evidence_id, x.revision, x.content_sha256) for x in refs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{field} must not contain duplicate references")


@dataclass(frozen=True, slots=True)
class FrequencyEvidence:
    """Observed hits relative to an explicitly stated corpus denominator."""

    profile_id: str
    observation_ref: EvidenceRef
    hit_count: int
    denominator: int
    denominator_unit: str
    query_method: str
    corpus_edition: str
    genre_stratum: str
    period_stratum: str
    observed_at: str

    def __post_init__(self) -> None:
        _nonempty(self.profile_id, "profile_id")
        if not isinstance(self.observation_ref, EvidenceRef):
            raise ValueError("observation_ref must be EvidenceRef")
        _positive_int(self.hit_count, "hit_count", allow_zero=True)
        _positive_int(self.denominator, "denominator")
        if self.hit_count > self.denominator:
            raise ValueError("hit_count cannot exceed denominator")
        for field in ("denominator_unit", "query_method", "corpus_edition",
                      "genre_stratum", "period_stratum", "observed_at"):
            _nonempty(getattr(self, field), field)

    @property
    def normalized_rate(self) -> float:
        return self.hit_count / self.denominator

    @property
    def rate_per_million(self) -> float:
        return self.normalized_rate * 1_000_000


@dataclass(frozen=True, slots=True)
class DispersionEvidence:
    """Distribution of aggregate hits across hashed documents/dialogues/speakers.

    unit_fingerprints are irreversible identifiers; no source text or document title
    is accepted. Counts must cover the declared unit frame, including zero-hit units.
    """

    profile_id: str
    observation_refs: tuple[EvidenceRef, ...]
    unit_type: str
    unit_fingerprints: tuple[str, ...]
    hit_counts_by_unit: tuple[int, ...]
    frame_description: str

    def __post_init__(self) -> None:
        _nonempty(self.profile_id, "profile_id")
        _distinct_refs(self.observation_refs, "observation_refs")
        _nonempty(self.unit_type, "unit_type")
        _nonempty(self.frame_description, "frame_description")
        if not isinstance(self.unit_fingerprints, tuple) or not self.unit_fingerprints:
            raise ValueError("unit_fingerprints must be a non-empty tuple")
        if not isinstance(self.hit_counts_by_unit, tuple) or len(self.hit_counts_by_unit) != len(self.unit_fingerprints):
            raise ValueError("hit_counts_by_unit must align with unit_fingerprints")
        if len(set(self.unit_fingerprints)) != len(self.unit_fingerprints):
            raise ValueError("unit_fingerprints must be unique")
        for fingerprint in self.unit_fingerprints:
            if len(fingerprint) != 64 or any(c not in "0123456789abcdef" for c in fingerprint):
                raise ValueError("unit_fingerprints must be lowercase SHA-256 values")
        for count in self.hit_counts_by_unit:
            _positive_int(count, "hit count by unit", allow_zero=True)
        if sum(self.hit_counts_by_unit) <= 0:
            raise ValueError("dispersion evidence requires at least one observed hit")

    @property
    def total_units(self) -> int:
        return len(self.unit_fingerprints)

    @property
    def units_with_hits(self) -> int:
        return sum(1 for count in self.hit_counts_by_unit if count > 0)

    @property
    def unit_coverage_rate(self) -> float:
        return self.units_with_hits / self.total_units

    @property
    def normalized_entropy(self) -> float:
        """Shannon entropy normalized to [0, 1]; 1 means even spread over hit units."""
        positive = [count for count in self.hit_counts_by_unit if count > 0]
        if len(positive) <= 1:
            return 0.0
        total = sum(positive)
        entropy = -sum((count / total) * math.log(count / total) for count in positive)
        return entropy / math.log(len(positive))


@dataclass(frozen=True, slots=True)
class RegisterFitEvidence:
    """Compatibility of the declared target register/medium with a reference profile.

    This is profile matching only. It is not a judgment that the target is natural.
    """

    profile_id: str
    target_register: str
    target_genre_or_medium: str
    state: RegisterFitState
    evidence_refs: tuple[EvidenceRef, ...]
    rationale: str

    def __post_init__(self) -> None:
        _nonempty(self.profile_id, "profile_id")
        _nonempty(self.target_register, "target_register")
        _nonempty(self.target_genre_or_medium, "target_genre_or_medium")
        _nonempty(self.rationale, "rationale")
        if self.state not in _ALLOWED_REGISTER_STATES:
            raise ValueError("unsupported register-fit state")
        _distinct_refs(self.evidence_refs, "evidence_refs")


@dataclass(frozen=True, slots=True)
class NormingEvidence:
    """Aggregate human-rating evidence with explicit population and scale metadata."""

    profile_id: str
    evidence_refs: tuple[EvidenceRef, ...]
    rater_population: str
    rater_count: int
    rated_item_count: int
    rating_count: int
    scale_min: float
    scale_max: float
    rating_histogram: tuple[int, ...]
    psychometric_review_state: NormingReviewState
    limitations: tuple[str, ...]
    rights_status: str

    def __post_init__(self) -> None:
        _nonempty(self.profile_id, "profile_id")
        _distinct_refs(self.evidence_refs, "evidence_refs")
        _nonempty(self.rater_population, "rater_population")
        _positive_int(self.rater_count, "rater_count")
        _positive_int(self.rated_item_count, "rated_item_count")
        _positive_int(self.rating_count, "rating_count")
        if not isinstance(self.scale_min, (int, float)) or not isinstance(self.scale_max, (int, float)):
            raise ValueError("scale bounds must be numeric")
        if not math.isfinite(self.scale_min) or not math.isfinite(self.scale_max) or self.scale_min >= self.scale_max:
            raise ValueError("scale bounds must be finite and scale_min < scale_max")
        if not isinstance(self.rating_histogram, tuple) or len(self.rating_histogram) < 2:
            raise ValueError("rating_histogram must contain at least two bins")
        for count in self.rating_histogram:
            _positive_int(count, "rating histogram count", allow_zero=True)
        if sum(self.rating_histogram) != self.rating_count:
            raise ValueError("rating histogram total must equal rating_count")
        if self.psychometric_review_state not in _ALLOWED_NORMING_STATES:
            raise ValueError("unsupported psychometric_review_state")
        if not isinstance(self.limitations, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.limitations):
            raise ValueError("limitations must be a tuple of non-empty strings")
        _nonempty(self.rights_status, "rights_status")
        if self.psychometric_review_state == "INSUFFICIENT" and not self.limitations:
            raise ValueError("INSUFFICIENT norming evidence requires limitations")


@dataclass(frozen=True, slots=True)
class NaturalnessEvidenceReport:
    """Four-channel report. No overall score or collapsed quality label exists."""

    report_id: str
    subject_id: str
    subject_revision: int
    profile_id: str
    profile_evidence_ref: EvidenceRef
    target_evidence_refs: tuple[EvidenceRef, ...]
    frequency: FrequencyEvidence | None
    dispersion: DispersionEvidence | None
    register_fit: RegisterFitEvidence | None
    norming: NormingEvidence | None
    limitations: tuple[str, ...]
    contract_version: str = E4_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for field in ("report_id", "subject_id", "profile_id", "contract_version"):
            _nonempty(getattr(self, field), field)
        _positive_int(self.subject_revision, "subject_revision")
        if self.profile_id not in NATURALNESS_REFERENCE_PROFILES:
            raise ValueError("unknown Naturalness profile")
        if not isinstance(self.profile_evidence_ref, EvidenceRef):
            raise ValueError("profile_evidence_ref must be EvidenceRef")
        _distinct_refs(self.target_evidence_refs, "target_evidence_refs")
        for field, expected in (
            ("frequency", FrequencyEvidence),
            ("dispersion", DispersionEvidence),
            ("register_fit", RegisterFitEvidence),
            ("norming", NormingEvidence),
        ):
            value = getattr(self, field)
            if value is not None and not isinstance(value, expected):
                raise ValueError(f"{field} has an invalid evidence type")
            if value is not None and value.profile_id != self.profile_id:
                raise ValueError(f"{field} profile_id does not match report profile_id")
        if not isinstance(self.limitations, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.limitations):
            raise ValueError("limitations must be a tuple of non-empty strings")

    @property
    def available_channels(self) -> tuple[str, ...]:
        return tuple(name for name in ("frequency", "dispersion", "register_fit", "norming")
                     if getattr(self, name) is not None)

    @property
    def missing_channels(self) -> tuple[str, ...]:
        return tuple(name for name in ("frequency", "dispersion", "register_fit", "norming")
                     if getattr(self, name) is None)


def frequency_from_bccwj_query(evidence: BCCWJQueryEvidence) -> FrequencyEvidence:
    """Project an aggregate-only BCCWJ observation into a frequency evidence channel."""
    if not isinstance(evidence, BCCWJQueryEvidence):
        raise ValueError("evidence must be BCCWJQueryEvidence")
    payload = json.loads(evidence.aggregate_json)
    return FrequencyEvidence(
        profile_id=payload["profile_id"],
        observation_ref=evidence.evidence_ref,
        hit_count=payload["hit_count"],
        denominator=payload["denominator"],
        denominator_unit=payload["denominator_unit"],
        query_method=payload["query_method"],
        corpus_edition=payload["corpus_edition"],
        genre_stratum=payload["genre_stratum"],
        period_stratum=payload["period_stratum"],
        observed_at=payload["queried_at"],
    )


def assess_register_fit(
    *,
    profile: NaturalnessReferenceProfile,
    target_register: str | None,
    target_genre_or_medium: str | None,
    evidence_refs: tuple[EvidenceRef, ...],
    reference_genre_stratum: str | None = None,
) -> RegisterFitEvidence:
    """Compare declared target metadata with the registered reference profile."""
    if not isinstance(profile, NaturalnessReferenceProfile):
        raise ValueError("profile must be NaturalnessReferenceProfile")
    _distinct_refs(evidence_refs, "evidence_refs")
    if not target_register or not target_genre_or_medium:
        return RegisterFitEvidence(
            profile.profile_id, target_register or "UNDECLARED",
            target_genre_or_medium or "UNDECLARED", "UNVERIFIED",
            evidence_refs, "Target register or genre/medium is not declared.",
        )
    register_match = target_register.strip().casefold() == profile.register.casefold()
    if profile.profile_id.startswith("NAT-WRITTEN-BCCWJ"):
        # BCCWJ's profile is deliberately genre-general; a specific query stratum
        # must be supplied before a written-genre match can be asserted.
        medium_match = (
            reference_genre_stratum is not None
            and reference_genre_stratum.strip().casefold() == target_genre_or_medium.strip().casefold()
        )
        if reference_genre_stratum is None:
            return RegisterFitEvidence(
                profile.profile_id, target_register, target_genre_or_medium,
                "UNVERIFIED", evidence_refs,
                "BCCWJ requires a query stratum matching the target genre; no stratum was supplied.",
            )
    else:
        medium_match = target_genre_or_medium.strip().casefold() == profile.genre_or_medium.casefold()
    if register_match and medium_match:
        state: RegisterFitState = "MATCH"
        rationale = "Declared target register and medium match the selected profile metadata."
    elif register_match or medium_match:
        state = "PARTIAL_MATCH"
        rationale = "Only one of register or genre/medium matches the selected profile metadata."
    else:
        state = "MISMATCH"
        rationale = "Declared target register and medium do not match the selected profile metadata."
    return RegisterFitEvidence(profile.profile_id, target_register, target_genre_or_medium,
                               state, evidence_refs, rationale)


def build_naturalness_evidence_report(
    *,
    subject: EvaluationSubject,
    report_id: str,
    profile_id: str,
    frequency: FrequencyEvidence | None = None,
    dispersion: DispersionEvidence | None = None,
    register_fit: RegisterFitEvidence | None = None,
    norming: NormingEvidence | None = None,
    limitations: tuple[str, ...] = (),
) -> NaturalnessEvidenceReport:
    """Assemble independent evidence channels without computing an aggregate judgment."""
    if not isinstance(subject, EvaluationSubject):
        raise ValueError("subject must be EvaluationSubject")
    if profile_id not in NATURALNESS_REFERENCE_PROFILES:
        raise ValueError(f"unknown Naturalness profile: {profile_id}")
    profile = NATURALNESS_REFERENCE_PROFILES[profile_id]
    if subject.language != profile.language:
        raise ValueError("subject language does not match Naturalness profile")
    for item in (frequency, dispersion, register_fit, norming):
        if item is not None and item.profile_id != profile_id:
            raise ValueError("evidence channel profile_id does not match selected profile")
    if frequency is not None and frequency.observation_ref.evidence_id.startswith("BCCWJ:"):
        if profile_id not in {"NAT-WRITTEN-BCCWJ1", "NAT-WRITTEN-BCCWJ2"}:
            raise ValueError("BCCWJ frequency evidence cannot be attached to a non-BCCWJ profile")
    if profile_id == "NAT-SPOKEN-CEJC" and (frequency is not None or dispersion is not None):
        raise ValueError("CEJC query-limited profile cannot accept unsupported text-frequency or dispersion evidence")
    if not limitations and profile.rights_status != "CLEAR_FOR_DECLARED_RESEARCH_SCOPE":
        limitations = (f"Rights status remains {profile.rights_status}; evidence availability is not reuse permission.",)
    return NaturalnessEvidenceReport(
        report_id=report_id,
        subject_id=subject.subject_id,
        subject_revision=subject.revision,
        profile_id=profile_id,
        profile_evidence_ref=profile.evidence_ref,
        target_evidence_refs=subject.target_evidence_refs,
        frequency=frequency,
        dispersion=dispersion,
        register_fit=register_fit,
        norming=norming,
        limitations=limitations,
    )
