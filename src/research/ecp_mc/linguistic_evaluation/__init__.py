"""Standalone common contracts for reproducible linguistic evaluation (Phase E1)."""

from .models import (
    EVALUATION_CONTRACT_VERSION,
    ELIGIBILITY_DECISIONS,
    EVALUATION_STATUSES,
    BenchmarkRef,
    DimensionEligibility,
    DimensionEvaluation,
    EligibilityRef,
    EvaluationSubject,
    EvidenceRef,
    ManifestRef,
    MetricMeasurement,
    ReproducibilityManifest,
    SubjectRef,
)
from .validation import canonical_json_object, canonical_json_value, sha256_text
from .validation_bundle import (
    eligibility_ref_for,
    manifest_ref_for,
    subject_ref_for,
    validate_evaluation_bundle,
)

__all__ = [
    "EVALUATION_CONTRACT_VERSION",
    "ELIGIBILITY_DECISIONS",
    "EVALUATION_STATUSES",
    "EvidenceRef",
    "SubjectRef",
    "EligibilityRef",
    "BenchmarkRef",
    "ManifestRef",
    "EvaluationSubject",
    "DimensionEligibility",
    "MetricMeasurement",
    "DimensionEvaluation",
    "ReproducibilityManifest",
    "canonical_json_object",
    "canonical_json_value",
    "sha256_text",
    "subject_ref_for",
    "eligibility_ref_for",
    "manifest_ref_for",
    "validate_evaluation_bundle",
]

from .dimensions import (
    DIMENSION_CONTRACT_VERSION,
    ComponentEvidence,
    DimensionInputProfile,
    assess_dimension_eligibility,
    required_components,
    require_eligible_for_evaluation,
)

__all__ += [
    "DIMENSION_CONTRACT_VERSION",
    "ComponentEvidence",
    "DimensionInputProfile",
    "assess_dimension_eligibility",
    "required_components",
    "require_eligible_for_evaluation",
]
