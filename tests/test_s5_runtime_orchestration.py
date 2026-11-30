import unittest
from dataclasses import replace
from unittest.mock import patch

from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment, ConstructionState, EvidenceBundle, SourceTrust, StructuralOutcome,
)
from src.game.language_evaluation.evidence_contracts import EvidenceCollection
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER
from src.game.language_evaluation.evaluation_policy import (
    DeterministicEvidencePolicy, PolicyContractError,
)
from src.game.language_evaluation.decision_validator import DecisionValidator
from src.game.language_evaluation.runtime_orchestrator import (
    CanonicalJSONResultSerializer,
    NO_EVIDENCE_BUNDLE_VERSION,
    PRODUCTION_EVIDENCE_SOURCE_TYPES,
    ProductionEvidenceConfig,
    RuntimeEvidencePath,
    RuntimeOrchestrationError,
    RuntimeOrchestrator,
    SERIALIZER_VERSION,
    VALIDATOR_VERSION,
)

from fixtures.synthetic_policy.builders import make_bundle, make_record, make_snapshot


class CountingEvidenceProvider:
    version = "counting-provider-v1"

    def __init__(self, bundle):
        self.bundle = bundle
        self.calls = []

    def load_bundle(self, snapshot):
        self.calls.append(snapshot.digest)
        return self.bundle


class S5RuntimeOrchestrationTests(unittest.TestCase):
    def test_production_configuration_is_empty_fail_closed_and_rejects_test_sources(self):
        config = ProductionEvidenceConfig()
        self.assertEqual(config.allowed_source_types, ())
        self.assertEqual(config.policy_version, DeterministicEvidencePolicy().version)
        self.assertEqual(PRODUCTION_EVIDENCE_SOURCE_TYPES, frozenset())
        with self.assertRaisesRegex(RuntimeOrchestrationError, "not approved"):
            ProductionEvidenceConfig(("synthetic_policy_test",))
        with self.assertRaisesRegex(RuntimeOrchestrationError, "not approved"):
            ProductionEvidenceConfig(("future_unreviewed_source",))

    def test_every_non_evaluable_construction_state_never_calls_provider_or_matcher(self):
        cases = (
            (ConstructionState.EMPTY, StructuralOutcome.NOT_EVALUATED, ()),
            (ConstructionState.BUILDING, StructuralOutcome.NOT_EVALUATED, ()),
            (ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED, ()),
            (ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID, ("INVALID_HOST",)),
            (ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED, ()),
        )
        for state, structural, issue_codes in cases:
            with self.subTest(state=state):
                snapshot = make_snapshot(construction=ConstructionAssessment(
                    state, structural, issue_codes
                ))
                provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
                execution = RuntimeOrchestrator(provider).evaluate(snapshot)

                self.assertEqual(provider.calls, [])
                self.assertEqual(execution.evidence_path, RuntimeEvidencePath.NOT_EVALUABLE)
                self.assertIsNone(execution.matcher_result)
                self.assertIsNone(execution.evidence_bundle_id)
                self.assertEqual(execution.evaluation.decision.snapshot_digest, snapshot.digest)
                for dimension in DIMENSION_ORDER:
                    self.assertEqual(
                        execution.evaluation.decision.dimensions[dimension].status.value,
                        "not_evaluated",
                    )

    def test_incomplete_context_and_intent_never_act_as_wildcards(self):
        from src.game.language_evaluation.c2_contracts import ProfileCompleteness

        for field in ("context_completeness", "intent_completeness"):
            with self.subTest(field=field):
                snapshot = make_snapshot(**{field: ProfileCompleteness.INCOMPLETE})
                bundle = make_bundle(snapshot, (make_record("ev-scope", {"grammar": "good"}),))
                provider = CountingEvidenceProvider(bundle)
                execution = RuntimeOrchestrator(provider).evaluate(snapshot)

                self.assertEqual(provider.calls, [snapshot.digest])
                self.assertEqual(execution.matcher_result.matched_evidence_ids, ())
                self.assertEqual(
                    execution.evaluation.decision.dimensions["grammar"].reason_code.value,
                    "CONTEXT_SCOPE_INCOMPLETE",
                )
                self.assertEqual(
                    execution.evaluation.decision.dimensions["grammar"].status.value,
                    "unverified",
                )

    def test_complete_live_submission_uses_atomic_provider_bundle_and_default_fail_closed_policy(self):
        snapshot = make_snapshot()
        record = make_record("ev-live-candidate", {"grammar": "good"})
        bundle = make_bundle(snapshot, (record,))
        provider = CountingEvidenceProvider(bundle)
        runtime = RuntimeOrchestrator(provider)

        execution = runtime.evaluate(snapshot)

        self.assertEqual(provider.calls, [snapshot.digest])
        self.assertEqual(execution.evidence_path, RuntimeEvidencePath.PROVIDER)
        self.assertEqual(execution.provider_version, provider.version)
        self.assertEqual(execution.evidence_bundle_id, bundle.bundle_id)
        self.assertEqual(execution.evidence_bundle_digest, bundle.digest)
        self.assertEqual(execution.evidence_dataset_version, bundle.bundle_version)
        grammar = execution.evaluation.decision.dimensions["grammar"]
        self.assertEqual(grammar.status.value, "unverified")
        self.assertEqual(grammar.reason_code.value, "EVIDENCE_UNVERIFIED")
        self.assertEqual(grammar.evidence_ids, ())
        trace = execution.evaluation.trace.dimensions[0]
        self.assertEqual(trace.matched_candidate_ids, ("ev-live-candidate",))
        self.assertEqual(trace.eligible_evidence_ids, ())

    def test_live_submission_with_empty_bundle_is_unverified_not_negative(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        execution = RuntimeOrchestrator(provider).evaluate(snapshot)

        for dimension in DIMENSION_ORDER:
            decision = execution.evaluation.decision.dimensions[dimension]
            self.assertEqual(decision.status.value, "unverified")
            self.assertEqual(decision.reason_code.value, "NO_APPLICABLE_EVIDENCE")
        self.assertEqual(execution.matcher_result.matched_evidence_ids, ())

    def test_test_only_snapshot_short_circuits_provider_and_uses_empty_bundle(self):
        snapshot = make_snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        # Even a provider prepared with approved-looking fixture evidence is never called.
        provider = CountingEvidenceProvider(make_bundle(
            snapshot, (make_record("ev-pilot", {"grammar": "good"}),)
        ))
        runtime = RuntimeOrchestrator(provider)

        execution = runtime.evaluate(snapshot)

        self.assertEqual(provider.calls, [])
        self.assertEqual(execution.evidence_path, RuntimeEvidencePath.TEST_ONLY_ISOLATED)
        self.assertIsNone(execution.provider_version)
        self.assertEqual(execution.evidence_dataset_version, NO_EVIDENCE_BUNDLE_VERSION)
        self.assertEqual(execution.matcher_result.matched_evidence_ids, ())
        for dimension in DIMENSION_ORDER:
            decision = execution.evaluation.decision.dimensions[dimension]
            self.assertEqual(decision.status.value, "unverified")
            self.assertEqual(decision.reason_code.value, "EVIDENCE_UNVERIFIED")
            self.assertEqual(decision.evidence_ids, ())

    def test_provider_wrong_scenario_is_rejected_without_fallback(self):
        snapshot = make_snapshot()
        bundle = EvidenceBundle(
            bundle_id="wrong-scenario-bundle",
            bundle_version="wrong-scenario-v1",
            scenario_id="another-scenario",
            matcher_version="exact-structural-v1",
            evidence_collection=EvidenceCollection("another-scenario", "wrong-scenario-v1", ()),
            match_specs=(),
        )
        provider = CountingEvidenceProvider(bundle)
        runtime = RuntimeOrchestrator(provider)

        with self.assertRaisesRegex(RuntimeOrchestrationError, "another scenario"):
            runtime.evaluate(snapshot)
        self.assertEqual(provider.calls, [snapshot.digest])

    def test_provider_contract_error_is_not_silently_replaced_by_empty_evidence(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(object())
        runtime = RuntimeOrchestrator(provider)

        with self.assertRaisesRegex(RuntimeOrchestrationError, "validated EvidenceBundle"):
            runtime.evaluate(snapshot)
        self.assertEqual(provider.calls, [snapshot.digest])

    def test_policy_and_validator_must_match_production_allowlist_version(self):
        provider = CountingEvidenceProvider(make_bundle(make_snapshot(), ()))
        test_policy = DeterministicEvidencePolicy(allowed_source_types=("synthetic_policy_test",))
        with self.assertRaisesRegex(RuntimeOrchestrationError, "policy version differs"):
            RuntimeOrchestrator(provider, policy=test_policy)
        test_validator = DecisionValidator(allowed_source_types=("synthetic_policy_test",))
        with self.assertRaisesRegex(RuntimeOrchestrationError, "DecisionValidator source allowlist"):
            RuntimeOrchestrator(provider, validator=test_validator)

    def test_serialization_is_deterministic_and_carries_all_replay_versions(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        runtime = RuntimeOrchestrator(provider)
        first = runtime.evaluate(snapshot)
        second = runtime.evaluate(snapshot)
        serializer = CanonicalJSONResultSerializer()

        first_json = serializer.serialize(first)
        second_json = serializer.serialize(second)

        self.assertEqual(first_json, second_json)
        self.assertEqual(first.digest, second.digest)
        self.assertIn('"runtime_contract_version":"language-evaluation-runtime-v1"', first_json)
        self.assertIn('"validator_version":"' + VALIDATOR_VERSION + '"', first_json)
        self.assertIn('"serializer_version":"' + SERIALIZER_VERSION + '"', first_json)
        self.assertIn('"matcher_version":"exact-structural-v1"', first_json)
        self.assertIn('"policy_version":"deterministic-evidence-policy-v1+source-allowlist-', first_json)
        self.assertIn('"bundle_digest":"', first_json)
        self.assertEqual(first.evaluation.digest, second.evaluation.digest)

    def test_injected_serializer_version_is_bound_even_for_non_evaluable_results(self):
        class VersionedSerializer:
            version = "test-serializer-v2"

            def serialize(self, execution):
                return "{}"

        snapshot = make_snapshot(construction=ConstructionAssessment(
            ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED
        ))
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        runtime = RuntimeOrchestrator(provider, serializer=VersionedSerializer())
        execution = runtime.evaluate(snapshot)
        self.assertEqual(execution.serializer_version, "test-serializer-v2")
        self.assertEqual(runtime.serialize(execution), "{}")
        self.assertEqual(provider.calls, [])

    def test_evaluate_and_serialize_uses_injected_serializer(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        runtime = RuntimeOrchestrator(provider)
        payload = runtime.evaluate_and_serialize(snapshot)
        self.assertEqual(payload, runtime.serialize(runtime.evaluate(snapshot)))
        self.assertTrue(payload.startswith("{") and payload.endswith("}"))

    def test_decision_validator_is_run_after_policy_evaluation(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        runtime = RuntimeOrchestrator(provider)
        original_validate = runtime.validator.validate
        with patch.object(runtime.validator, "validate", wraps=original_validate) as validate_spy:
            runtime.evaluate(snapshot)
        self.assertEqual(validate_spy.call_count, 1)

    def test_runtime_execution_rejects_partial_bundle_metadata(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        execution = RuntimeOrchestrator(provider).evaluate(snapshot)
        with self.assertRaisesRegex(RuntimeOrchestrationError, "present together"):
            replace(execution, evidence_bundle_digest=None)

    def test_runtime_execution_cannot_claim_provider_path_without_bundle_and_match(self):
        snapshot = make_snapshot()
        provider = CountingEvidenceProvider(make_bundle(snapshot, ()))
        execution = RuntimeOrchestrator(provider).evaluate(snapshot)
        with self.assertRaisesRegex(RuntimeOrchestrationError, "evaluable execution requires"):
            replace(
                execution,
                matcher_result=None,
                evidence_bundle_id=None,
                evidence_bundle_digest=None,
                evidence_dataset_version=None,
            )

    def test_test_only_execution_cannot_be_forged_as_production_provider_execution(self):
        snapshot = make_snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        execution = RuntimeOrchestrator(
            CountingEvidenceProvider(make_bundle(snapshot, ()))
        ).evaluate(snapshot)
        with self.assertRaisesRegex(RuntimeOrchestrationError, "test-only trust"):
            replace(
                execution,
                evidence_path=RuntimeEvidencePath.PROVIDER,
                provider_version="forged-provider-v1",
            )


if __name__ == "__main__":
    unittest.main()
