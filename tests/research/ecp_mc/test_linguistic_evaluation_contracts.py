"""Standalone tests for the ECP-MC Phase E1 common evaluation contracts."""

from __future__ import annotations

import unittest

from research.ecp_mc.linguistic_evaluation import (
    BenchmarkRef,
    DimensionEligibility,
    DimensionEvaluation,
    EvaluationSubject,
    EvidenceRef,
    MetricMeasurement,
    ReproducibilityManifest,
    canonical_json_object,
    eligibility_ref_for,
    manifest_ref_for,
    sha256_text,
    subject_ref_for,
    validate_evaluation_bundle,
)


HASH_A = sha256_text("target text")
HASH_B = sha256_text("context text")
HASH_BENCH = sha256_text("benchmark snapshot")
HASH_LOCK = sha256_text("dependency lock")


def build_bundle(decision="ELIGIBLE"):
    target = EvidenceRef("evidence:target", 1, HASH_A)
    context = EvidenceRef("evidence:context", 2, HASH_B)
    subject = EvaluationSubject(
        subject_id="subject-001", revision=1, language="ja", target_unit="utterance",
        target_evidence_refs=(target,), context_evidence_refs=(context,),
        scope_json=canonical_json_object({"register": "text_chat", "domain": "daily"}),
    )
    missing = () if decision == "ELIGIBLE" else ("dialogue_context",)
    reasons = () if decision != "OUT_OF_SCOPE" else ("TARGET_OUTSIDE_SCOPE",)
    eligibility = DimensionEligibility(
        eligibility_id="elig-001", revision=1, subject_ref=subject_ref_for(subject),
        dimension_id="context", decision=decision,
        requirement_profile_id="context-base", requirement_profile_version="1.0",
        available_components=("target_text",), missing_components=missing,
        evidence_refs=(target,), decision_reason_codes=reasons,
        decision_method_id="component-check", decision_method_version="1.0",
    )
    benchmark = BenchmarkRef(
        benchmark_id="benchmark:test", version="1.0", revision="git:abc123",
        split="test", content_sha256=HASH_BENCH,
        source_locator="dataset://example/test", rights_basis="TEST_FIXTURE_ONLY",
        provenance_json=canonical_json_object({"source": "synthetic fixture"}),
    )
    manifest = ReproducibilityManifest(
        manifest_id="manifest-001", revision=1, subject_ref=subject_ref_for(subject),
        adapter_id="test-adapter", adapter_version="1.0",
        benchmark_refs=(benchmark,), input_evidence_refs=(target, context),
        method_id="deterministic-test", method_version="1.0",
        preprocessing_id="identity", preprocessing_version="1.0",
        configuration_json=canonical_json_object({"threshold": 0.5}),
        environment_json=canonical_json_object({"python": "3.x", "platform": "test"}),
        software_commit="abc123", dependency_lock_sha256=HASH_LOCK,
        started_at="2026-12-04T00:00:00+07:00", completed_at="2026-12-04T00:00:01+07:00",
        random_seed=7, determinism_mode="SEEDED",
    )
    evaluation = DimensionEvaluation(
        evaluation_id="eval-001", revision=1, subject_ref=subject_ref_for(subject),
        dimension_id="context", eligibility_ref=eligibility_ref_for(eligibility),
        benchmark_refs=(benchmark,), method_id="deterministic-test", method_version="1.0",
        status="COMPLETED", measurements=(MetricMeasurement(
            metric_id="accuracy", metric_version="1.0", value_json="0.9", sample_count=10,
            scale="0..1", denominator=10,
        ),), evidence_refs=(target, context), manifest_ref=manifest_ref_for(manifest),
    )
    return subject, eligibility, benchmark, manifest, evaluation


class TestCanonicalSerialization(unittest.TestCase):
    def test_canonical_json_object_sorts_keys_and_preserves_unicode(self):
        self.assertEqual(canonical_json_object({"z": 1, "あ": "語", "a": 2}), '{"a":2,"z":1,"あ":"語"}')

    def test_subject_round_trip_is_immutable_and_deterministic(self):
        subject, *_ = build_bundle()
        raw = subject.to_json()
        restored = EvaluationSubject.from_json(raw)
        self.assertEqual(restored, subject)
        self.assertEqual(restored.to_json(), raw)
        self.assertIsInstance(restored.target_evidence_refs, tuple)

    def test_rejects_noncanonical_json(self):
        with self.assertRaisesRegex(ValueError, "canonical"):
            EvaluationSubject.from_json('{ "subject_id": "x" }')

    def test_rejects_unknown_serialized_fields(self):
        subject, *_ = build_bundle()
        payload = subject.to_dict()
        payload["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            EvaluationSubject.from_dict(payload)

    def test_all_contract_records_round_trip(self):
        _, eligibility, benchmark, manifest, evaluation = build_bundle()
        for item in (eligibility, benchmark, manifest, evaluation):
            self.assertEqual(type(item).from_json(item.to_json()), item)


class TestModelValidation(unittest.TestCase):
    def test_target_evidence_is_required(self):
        with self.assertRaisesRegex(ValueError, "one or more"):
            EvaluationSubject("s", 1, "ja", "sentence", ())

    def test_evidence_hash_must_be_sha256(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            EvidenceRef("e", 1, "not-a-hash")

    def test_mutable_lists_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "immutable tuple"):
            EvaluationSubject("s", 1, "ja", "sentence", [EvidenceRef("e", 1, HASH_A)])

    def test_eligible_cannot_have_missing_components(self):
        subject, *_ = build_bundle()
        with self.assertRaisesRegex(ValueError, "cannot contain missing"):
            DimensionEligibility(
                "el", 1, subject_ref_for(subject), "grammar", "ELIGIBLE", "p", "1",
                (), ("tokenization",), (), (), "check", "1",
            )

    def test_not_eligible_requires_missing_components(self):
        subject, *_ = build_bundle()
        with self.assertRaisesRegex(ValueError, "requires missing_components"):
            DimensionEligibility(
                "el", 1, subject_ref_for(subject), "grammar", "NOT_ELIGIBLE", "p", "1",
                ("text",), (), (), ("MISSING_REQUIRED_INPUT",), "check", "1",
            )

    def test_out_of_scope_requires_reason_code(self):
        subject, *_ = build_bundle()
        with self.assertRaisesRegex(ValueError, "requires a reason code"):
            DimensionEligibility(
                "el", 1, subject_ref_for(subject), "grammar", "OUT_OF_SCOPE", "p", "1",
                (), (), (), (), "check", "1",
            )

    def test_measurement_rejects_nan_and_null(self):
        with self.assertRaises(ValueError):
            MetricMeasurement("m", "1", "NaN", 1)
        with self.assertRaisesRegex(ValueError, "cannot encode null"):
            MetricMeasurement("m", "1", "null", 1)

    def test_measurement_rejects_zero_sample_count(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            MetricMeasurement("m", "1", "0", 0)

    def test_partial_evaluation_requires_limitations(self):
        subject, eligibility, benchmark, manifest, _ = build_bundle()
        with self.assertRaisesRegex(ValueError, "requires limitations"):
            DimensionEvaluation(
                "e", 1, subject_ref_for(subject), "context", eligibility_ref_for(eligibility),
                (benchmark,), "method", "1", "PARTIAL",
                (MetricMeasurement("m", "1", "0.5", 1),),
                subject.target_evidence_refs, manifest_ref_for(manifest),
            )

    def test_manifest_requires_model_and_version_together(self):
        _, _, _, manifest, _ = build_bundle()
        payload = manifest.to_dict()
        payload["model_id"] = "model-x"
        with self.assertRaisesRegex(ValueError, "provided together"):
            ReproducibilityManifest.from_dict(payload)

    def test_manifest_requires_timezone_aware_timestamps(self):
        _, _, _, manifest, _ = build_bundle()
        payload = manifest.to_dict()
        payload["started_at"] = "2026-12-04T00:00:00"
        with self.assertRaisesRegex(ValueError, "explicit timezone"):
            ReproducibilityManifest.from_dict(payload)

    def test_manifest_rejects_completed_before_started(self):
        _, _, _, manifest, _ = build_bundle()
        payload = manifest.to_dict()
        payload["completed_at"] = "2026-12-03T23:59:59+07:00"
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            ReproducibilityManifest.from_dict(payload)

    def test_available_and_missing_components_cannot_overlap(self):
        subject, *_ = build_bundle()
        with self.assertRaisesRegex(ValueError, "both available and missing"):
            DimensionEligibility(
                "el", 1, subject_ref_for(subject), "grammar", "NOT_ELIGIBLE", "p", "1",
                ("text",), ("text",), (), ("MISSING_REQUIRED_INPUT",), "check", "1",
            )

    def test_failed_evaluation_cannot_contain_measurements(self):
        subject, eligibility, benchmark, manifest, evaluation = build_bundle()
        with self.assertRaisesRegex(ValueError, "FAILED evaluation cannot contain"):
            DimensionEvaluation(
                "failed", 1, subject_ref_for(subject), "context", eligibility_ref_for(eligibility),
                (benchmark,), "deterministic-test", "1.0", "FAILED",
                evaluation.measurements, evaluation.evidence_refs, manifest_ref_for(manifest),
            )

    def test_seeded_manifest_requires_random_seed(self):
        _, _, _, manifest, _ = build_bundle()
        payload = manifest.to_dict()
        payload["random_seed"] = None
        with self.assertRaisesRegex(ValueError, "requires random_seed"):
            ReproducibilityManifest.from_dict(payload)

    def test_benchmark_requires_rights_and_provenance(self):
        with self.assertRaisesRegex(ValueError, "rights_basis"):
            BenchmarkRef("b", "1", "rev", "test", HASH_BENCH, "dataset://x", "", "{}")


class TestCrossRecordValidation(unittest.TestCase):
    def test_valid_bundle_passes(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        validate_evaluation_bundle(
            subject=subject, eligibility=eligibility, manifest=manifest, evaluation=evaluation,
        )

    def test_not_eligible_bundle_cannot_be_evaluated(self):
        subject, eligibility, benchmark, manifest, evaluation = build_bundle("NOT_ELIGIBLE")
        blocked = DimensionEvaluation(
            "eval-blocked", 1, subject_ref_for(subject), "context", eligibility_ref_for(eligibility),
            (benchmark,), "deterministic-test", "1.0", "COMPLETED",
            (MetricMeasurement("accuracy", "1.0", "0.9", 10),),
            evaluation.evidence_refs, manifest_ref_for(manifest),
        )
        with self.assertRaisesRegex(ValueError, "unless eligibility decision is ELIGIBLE"):
            validate_evaluation_bundle(subject=subject, eligibility=eligibility, manifest=manifest, evaluation=blocked)

    def test_manifest_must_include_target_inputs(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        altered_manifest = ReproducibilityManifest.from_dict({
            **manifest.to_dict(),
            "input_evidence_refs": [subject.context_evidence_refs[0].to_dict()],
        })
        altered_evaluation = DimensionEvaluation.from_dict({
            **evaluation.to_dict(), "evidence_refs": [subject.target_evidence_refs[0].to_dict()],
            "manifest_ref": manifest_ref_for(altered_manifest).to_dict(),
        })
        with self.assertRaisesRegex(ValueError, "every target Evidence"):
            validate_evaluation_bundle(subject=subject, eligibility=eligibility, manifest=altered_manifest, evaluation=altered_evaluation)

    def test_unused_available_context_need_not_be_a_manifest_input(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        target = subject.target_evidence_refs[0]
        reduced_manifest = ReproducibilityManifest.from_dict({
            **manifest.to_dict(), "input_evidence_refs": [target.to_dict()],
        })
        reduced_evaluation = DimensionEvaluation.from_dict({
            **evaluation.to_dict(), "evidence_refs": [target.to_dict()],
            "manifest_ref": manifest_ref_for(reduced_manifest).to_dict(),
        })
        validate_evaluation_bundle(
            subject=subject, eligibility=eligibility, manifest=reduced_manifest,
            evaluation=reduced_evaluation,
        )

    def test_evaluation_must_cite_target_evidence(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        context = subject.context_evidence_refs[0]
        altered_evaluation = DimensionEvaluation.from_dict({
            **evaluation.to_dict(), "evidence_refs": [context.to_dict()],
        })
        with self.assertRaisesRegex(ValueError, "must cite every target"):
            validate_evaluation_bundle(subject=subject, eligibility=eligibility, manifest=manifest, evaluation=altered_evaluation)

    def test_evaluation_cannot_cite_evidence_outside_manifest(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        extra = EvidenceRef("evidence:extra", 1, sha256_text("extra"))
        altered_evaluation = DimensionEvaluation.from_dict({
            **evaluation.to_dict(), "evidence_refs": [x.to_dict() for x in (*evaluation.evidence_refs, extra)],
        })
        with self.assertRaisesRegex(ValueError, "not declared as a Manifest input"):
            validate_evaluation_bundle(subject=subject, eligibility=eligibility, manifest=manifest, evaluation=altered_evaluation)

    def test_dimension_mismatch_is_rejected(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        altered = DimensionEvaluation.from_dict({**evaluation.to_dict(), "dimension_id": "grammar"})
        with self.assertRaisesRegex(ValueError, "dimensions do not match"):
            validate_evaluation_bundle(subject=subject, eligibility=eligibility, manifest=manifest, evaluation=altered)

    def test_changed_subject_is_rejected_by_fingerprint(self):
        subject, eligibility, _, manifest, evaluation = build_bundle()
        changed = EvaluationSubject.from_dict({**subject.to_dict(), "scope_json": '{"register":"spoken"}'})
        with self.assertRaisesRegex(ValueError, "different or changed EvaluationSubject"):
            validate_evaluation_bundle(subject=changed, eligibility=eligibility, manifest=manifest, evaluation=evaluation)


if __name__ == "__main__":
    unittest.main()
