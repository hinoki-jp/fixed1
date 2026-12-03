"""Cross-record validation for standalone evaluation contract bundles."""

from __future__ import annotations

from .models import (
    DimensionEligibility,
    DimensionEvaluation,
    EligibilityRef,
    EvaluationSubject,
    ManifestRef,
    ReproducibilityManifest,
    SubjectRef,
)
from .validation import sha256_text


def subject_ref_for(subject: EvaluationSubject) -> SubjectRef:
    return SubjectRef(subject.subject_id, subject.revision, sha256_text(subject.to_json()))


def eligibility_ref_for(eligibility: DimensionEligibility) -> EligibilityRef:
    return EligibilityRef(eligibility.eligibility_id, eligibility.revision, sha256_text(eligibility.to_json()))


def manifest_ref_for(manifest: ReproducibilityManifest) -> ManifestRef:
    return ManifestRef(manifest.manifest_id, manifest.revision, sha256_text(manifest.to_json()))


def validate_evaluation_bundle(
    *,
    subject: EvaluationSubject,
    eligibility: DimensionEligibility,
    manifest: ReproducibilityManifest,
    evaluation: DimensionEvaluation,
) -> None:
    """Validate exact links and prevent execution when eligibility is not ELIGIBLE."""
    if not isinstance(subject, EvaluationSubject):
        raise ValueError("subject must be an EvaluationSubject")
    if not isinstance(eligibility, DimensionEligibility):
        raise ValueError("eligibility must be a DimensionEligibility")
    if not isinstance(manifest, ReproducibilityManifest):
        raise ValueError("manifest must be a ReproducibilityManifest")
    if not isinstance(evaluation, DimensionEvaluation):
        raise ValueError("evaluation must be a DimensionEvaluation")

    expected_subject_ref = subject_ref_for(subject)
    if eligibility.subject_ref != expected_subject_ref:
        raise ValueError("Eligibility references a different or changed EvaluationSubject")
    if manifest.subject_ref != expected_subject_ref:
        raise ValueError("Manifest references a different or changed EvaluationSubject")
    if evaluation.subject_ref != expected_subject_ref:
        raise ValueError("Evaluation references a different or changed EvaluationSubject")
    if eligibility.decision != "ELIGIBLE":
        raise ValueError("Evaluation cannot be created unless eligibility decision is ELIGIBLE")
    if evaluation.dimension_id != eligibility.dimension_id:
        raise ValueError("Evaluation and Eligibility dimensions do not match")
    if evaluation.eligibility_ref != eligibility_ref_for(eligibility):
        raise ValueError("Evaluation references a different or changed Eligibility record")
    if evaluation.manifest_ref != manifest_ref_for(manifest):
        raise ValueError("Evaluation references a different or changed ReproducibilityManifest")
    if evaluation.benchmark_refs != manifest.benchmark_refs:
        raise ValueError("Evaluation and Manifest benchmark references do not match")

    manifest_input_keys = {
        (x.evidence_id, x.revision, x.content_sha256)
        for x in manifest.input_evidence_refs
    }
    target_evidence_keys = {
        (x.evidence_id, x.revision, x.content_sha256)
        for x in subject.target_evidence_refs
    }
    if not target_evidence_keys.issubset(manifest_input_keys):
        raise ValueError("Manifest does not include every target Evidence reference")

    evaluation_evidence_keys = {
        (x.evidence_id, x.revision, x.content_sha256)
        for x in evaluation.evidence_refs
    }
    if not target_evidence_keys.issubset(evaluation_evidence_keys):
        raise ValueError("Evaluation must cite every target Evidence reference")
    if not evaluation_evidence_keys.issubset(manifest_input_keys):
        raise ValueError("Evaluation cites Evidence not declared as a Manifest input")
    if evaluation.method_id != manifest.method_id or evaluation.method_version != manifest.method_version:
        raise ValueError("Evaluation method does not match the Manifest method")
