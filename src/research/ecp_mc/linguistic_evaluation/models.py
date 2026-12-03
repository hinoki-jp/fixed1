"""Standalone immutable common contracts for reproducible linguistic evaluation.

These models intentionally contain no dimension-specific linguistic rules and do
not import or depend on Research Core models.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .serialization import JsonContractMixin
from .validation import (
    require_canonical_json_object,
    require_distinct,
    require_non_empty_string,
    require_non_negative_int,
    require_non_negative_number,
    require_optional_string,
    require_positive_int,
    require_sha256,
    require_string_tuple,
    require_timezone_aware_iso8601,
    require_ordered_timestamps,
    require_tuple,
)

EVALUATION_CONTRACT_VERSION = "ecp-mc-linguistic-evaluation-contract-e1.0"
ELIGIBILITY_DECISIONS = frozenset({"ELIGIBLE", "NOT_ELIGIBLE", "OUT_OF_SCOPE"})
EVALUATION_STATUSES = frozenset({"COMPLETED", "PARTIAL", "FAILED"})


@dataclass(frozen=True, slots=True)
class EvidenceRef(JsonContractMixin):
    """Source-neutral immutable reference; deliberately independent of Research Core."""

    evidence_id: str
    revision: int
    content_sha256: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.evidence_id, "evidence_id")
        require_positive_int(self.revision, "revision")
        require_sha256(self.content_sha256, "content_sha256")


@dataclass(frozen=True, slots=True)
class SubjectRef(JsonContractMixin):
    subject_id: str
    revision: int
    fingerprint_sha256: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.subject_id, "subject_id")
        require_positive_int(self.revision, "revision")
        require_sha256(self.fingerprint_sha256, "fingerprint_sha256")


@dataclass(frozen=True, slots=True)
class EligibilityRef(JsonContractMixin):
    eligibility_id: str
    revision: int
    content_sha256: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.eligibility_id, "eligibility_id")
        require_positive_int(self.revision, "revision")
        require_sha256(self.content_sha256, "content_sha256")


@dataclass(frozen=True, slots=True)
class BenchmarkRef(JsonContractMixin):
    benchmark_id: str
    version: str
    revision: str
    split: str
    content_sha256: str
    source_locator: str
    rights_basis: str
    provenance_json: str

    def __post_init__(self) -> None:
        for field in (
            "benchmark_id", "version", "revision", "split", "source_locator", "rights_basis",
        ):
            require_non_empty_string(getattr(self, field), field)
        require_sha256(self.content_sha256, "content_sha256")
        require_canonical_json_object(self.provenance_json, "provenance_json")


@dataclass(frozen=True, slots=True)
class ManifestRef(JsonContractMixin):
    manifest_id: str
    revision: int
    content_sha256: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.manifest_id, "manifest_id")
        require_positive_int(self.revision, "revision")
        require_sha256(self.content_sha256, "content_sha256")


@dataclass(frozen=True, slots=True)
class EvaluationSubject(JsonContractMixin):
    """Target and context references; content remains in its authoritative source."""

    subject_id: str
    revision: int
    language: str
    target_unit: str
    target_evidence_refs: tuple[EvidenceRef, ...]
    context_evidence_refs: tuple[EvidenceRef, ...] = ()
    scope_json: str = "{}"
    contract_version: str = EVALUATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for field in ("subject_id", "language", "target_unit", "contract_version"):
            require_non_empty_string(getattr(self, field), field)
        require_positive_int(self.revision, "revision")
        require_tuple(self.target_evidence_refs, "target_evidence_refs")
        if not self.target_evidence_refs or any(not isinstance(x, EvidenceRef) for x in self.target_evidence_refs):
            raise ValueError("target_evidence_refs must contain one or more EvidenceRef values")
        require_tuple(self.context_evidence_refs, "context_evidence_refs")
        if any(not isinstance(x, EvidenceRef) for x in self.context_evidence_refs):
            raise ValueError("context_evidence_refs must contain EvidenceRef values")
        require_distinct(self.target_evidence_refs, "target_evidence_refs", lambda x: (x.evidence_id, x.revision))
        require_distinct(self.context_evidence_refs, "context_evidence_refs", lambda x: (x.evidence_id, x.revision))
        if self.contract_version != EVALUATION_CONTRACT_VERSION:
            raise ValueError("unsupported Evaluation Contract version")
        require_canonical_json_object(self.scope_json, "scope_json")


@dataclass(frozen=True, slots=True)
class DimensionEligibility(JsonContractMixin):
    """A readiness decision, not a linguistic quality judgment."""

    eligibility_id: str
    revision: int
    subject_ref: SubjectRef
    dimension_id: str
    decision: Literal["ELIGIBLE", "NOT_ELIGIBLE", "OUT_OF_SCOPE"]
    requirement_profile_id: str
    requirement_profile_version: str
    available_components: tuple[str, ...]
    missing_components: tuple[str, ...]
    evidence_refs: tuple[EvidenceRef, ...]
    decision_reason_codes: tuple[str, ...]
    decision_method_id: str
    decision_method_version: str
    contract_version: str = EVALUATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for field in (
            "eligibility_id", "dimension_id", "requirement_profile_id",
            "requirement_profile_version", "decision_method_id",
            "decision_method_version", "contract_version",
        ):
            require_non_empty_string(getattr(self, field), field)
        require_positive_int(self.revision, "revision")
        if not isinstance(self.subject_ref, SubjectRef):
            raise ValueError("subject_ref must be a SubjectRef")
        if self.decision not in ELIGIBILITY_DECISIONS:
            raise ValueError(f"unsupported eligibility decision: {self.decision}")
        require_string_tuple(self.available_components, "available_components", unique=True)
        require_string_tuple(self.missing_components, "missing_components", unique=True)
        require_tuple(self.evidence_refs, "evidence_refs")
        if any(not isinstance(x, EvidenceRef) for x in self.evidence_refs):
            raise ValueError("evidence_refs must contain EvidenceRef values")
        require_distinct(self.evidence_refs, "evidence_refs", lambda x: (x.evidence_id, x.revision))
        require_string_tuple(self.decision_reason_codes, "decision_reason_codes", unique=True)
        overlap = set(self.available_components) & set(self.missing_components)
        if overlap:
            raise ValueError(f"components cannot be both available and missing: {sorted(overlap)}")
        if self.decision == "ELIGIBLE" and self.missing_components:
            raise ValueError("ELIGIBLE decision cannot contain missing_components")
        if self.decision == "ELIGIBLE" and not self.available_components:
            raise ValueError("ELIGIBLE decision requires declared available_components")
        if self.decision == "NOT_ELIGIBLE" and not self.missing_components:
            raise ValueError("NOT_ELIGIBLE decision requires missing_components")
        if self.decision == "OUT_OF_SCOPE" and not self.decision_reason_codes:
            raise ValueError("OUT_OF_SCOPE decision requires a reason code")
        if self.contract_version != EVALUATION_CONTRACT_VERSION:
            raise ValueError("unsupported Evaluation Contract version")


@dataclass(frozen=True, slots=True)
class MetricMeasurement(JsonContractMixin):
    """A metric result with its own definition version and explicit sample scope."""

    metric_id: str
    metric_version: str
    value_json: str
    sample_count: int
    scale: str | None = None
    unit: str | None = None
    denominator: float | None = None
    uncertainty_json: str | None = None
    comparison_group: str | None = None

    def __post_init__(self) -> None:
        require_non_empty_string(self.metric_id, "metric_id")
        require_non_empty_string(self.metric_version, "metric_version")
        require_positive_int(self.sample_count, "sample_count")
        require_optional_string(self.scale, "scale")
        require_optional_string(self.unit, "unit")
        require_optional_string(self.comparison_group, "comparison_group")
        if self.denominator is not None:
            require_non_negative_number(self.denominator, "denominator")
            if self.denominator == 0:
                raise ValueError("denominator must be greater than zero when provided")
        from .validation import require_canonical_json
        require_canonical_json(self.value_json, "value_json")
        if self.value_json == "null":
            raise ValueError("value_json cannot encode null")
        if self.uncertainty_json is not None:
            require_canonical_json_object(self.uncertainty_json, "uncertainty_json")


@dataclass(frozen=True, slots=True)
class DimensionEvaluation(JsonContractMixin):
    """A completed/partial/failed measurement record; no record for skipped evaluation."""

    evaluation_id: str
    revision: int
    subject_ref: SubjectRef
    dimension_id: str
    eligibility_ref: EligibilityRef
    benchmark_refs: tuple[BenchmarkRef, ...]
    method_id: str
    method_version: str
    status: Literal["COMPLETED", "PARTIAL", "FAILED"]
    measurements: tuple[MetricMeasurement, ...]
    evidence_refs: tuple[EvidenceRef, ...]
    manifest_ref: ManifestRef
    limitations: tuple[str, ...] = ()
    contract_version: str = EVALUATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for field in ("evaluation_id", "dimension_id", "method_id", "method_version", "contract_version"):
            require_non_empty_string(getattr(self, field), field)
        require_positive_int(self.revision, "revision")
        if not isinstance(self.subject_ref, SubjectRef):
            raise ValueError("subject_ref must be a SubjectRef")
        if not isinstance(self.eligibility_ref, EligibilityRef):
            raise ValueError("eligibility_ref must be an EligibilityRef")
        if not isinstance(self.manifest_ref, ManifestRef):
            raise ValueError("manifest_ref must be a ManifestRef")
        if self.status not in EVALUATION_STATUSES:
            raise ValueError(f"unsupported evaluation status: {self.status}")
        require_tuple(self.benchmark_refs, "benchmark_refs")
        if not self.benchmark_refs or any(not isinstance(x, BenchmarkRef) for x in self.benchmark_refs):
            raise ValueError("benchmark_refs must contain one or more BenchmarkRef values")
        require_distinct(self.benchmark_refs, "benchmark_refs", lambda x: (x.benchmark_id, x.version, x.revision, x.split))
        require_tuple(self.measurements, "measurements")
        if any(not isinstance(x, MetricMeasurement) for x in self.measurements):
            raise ValueError("measurements must contain MetricMeasurement values")
        if self.status in {"COMPLETED", "PARTIAL"} and not self.measurements:
            raise ValueError(f"{self.status} evaluation requires one or more measurements")
        if self.status == "FAILED" and self.measurements:
            raise ValueError("FAILED evaluation cannot contain accepted measurements")
        if self.status == "PARTIAL" and not self.limitations:
            raise ValueError("PARTIAL evaluation requires limitations")
        require_tuple(self.evidence_refs, "evidence_refs")
        if not self.evidence_refs or any(not isinstance(x, EvidenceRef) for x in self.evidence_refs):
            raise ValueError("evidence_refs must contain one or more EvidenceRef values")
        require_distinct(self.evidence_refs, "evidence_refs", lambda x: (x.evidence_id, x.revision))
        require_string_tuple(self.limitations, "limitations")
        if self.contract_version != EVALUATION_CONTRACT_VERSION:
            raise ValueError("unsupported Evaluation Contract version")


@dataclass(frozen=True, slots=True)
class ReproducibilityManifest(JsonContractMixin):
    """Immutable execution recipe sufficient to identify the declared run inputs."""

    manifest_id: str
    revision: int
    subject_ref: SubjectRef
    adapter_id: str
    adapter_version: str
    benchmark_refs: tuple[BenchmarkRef, ...]
    input_evidence_refs: tuple[EvidenceRef, ...]
    method_id: str
    method_version: str
    preprocessing_id: str
    preprocessing_version: str
    configuration_json: str
    environment_json: str
    software_commit: str
    dependency_lock_sha256: str
    started_at: str
    completed_at: str
    tokenizer_id: str | None = None
    tokenizer_version: str | None = None
    model_id: str | None = None
    model_version: str | None = None
    random_seed: int | None = None
    determinism_mode: Literal["DETERMINISTIC", "SEEDED", "NONDETERMINISTIC"] = "DETERMINISTIC"
    contract_version: str = EVALUATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        for field in (
            "manifest_id", "adapter_id", "adapter_version", "method_id", "method_version",
            "preprocessing_id", "preprocessing_version", "software_commit", "contract_version",
        ):
            require_non_empty_string(getattr(self, field), field)
        require_positive_int(self.revision, "revision")
        if not isinstance(self.subject_ref, SubjectRef):
            raise ValueError("subject_ref must be a SubjectRef")
        require_tuple(self.benchmark_refs, "benchmark_refs")
        if not self.benchmark_refs or any(not isinstance(x, BenchmarkRef) for x in self.benchmark_refs):
            raise ValueError("benchmark_refs must contain one or more BenchmarkRef values")
        require_distinct(self.benchmark_refs, "benchmark_refs", lambda x: (x.benchmark_id, x.version, x.revision, x.split))
        require_tuple(self.input_evidence_refs, "input_evidence_refs")
        if not self.input_evidence_refs or any(not isinstance(x, EvidenceRef) for x in self.input_evidence_refs):
            raise ValueError("input_evidence_refs must contain one or more EvidenceRef values")
        require_distinct(self.input_evidence_refs, "input_evidence_refs", lambda x: (x.evidence_id, x.revision))
        require_canonical_json_object(self.configuration_json, "configuration_json")
        require_canonical_json_object(self.environment_json, "environment_json")
        require_sha256(self.dependency_lock_sha256, "dependency_lock_sha256")
        require_timezone_aware_iso8601(self.started_at, "started_at")
        require_ordered_timestamps(self.started_at, self.completed_at, "manifest")
        for left, right, label in (
            (self.tokenizer_id, self.tokenizer_version, "tokenizer"),
            (self.model_id, self.model_version, "model"),
        ):
            if (left is None) != (right is None):
                raise ValueError(f"{label}_id and {label}_version must be provided together")
            require_optional_string(left, f"{label}_id")
            require_optional_string(right, f"{label}_version")
        if self.random_seed is not None:
            require_non_negative_int(self.random_seed, "random_seed")
        if self.determinism_mode not in {"DETERMINISTIC", "SEEDED", "NONDETERMINISTIC"}:
            raise ValueError(f"unsupported determinism_mode: {self.determinism_mode}")
        if self.determinism_mode == "SEEDED" and self.random_seed is None:
            raise ValueError("SEEDED determinism_mode requires random_seed")
        if self.contract_version != EVALUATION_CONTRACT_VERSION:
            raise ValueError("unsupported Evaluation Contract version")
