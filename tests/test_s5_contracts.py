import unittest
from dataclasses import FrozenInstanceError, replace

from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment,
    ConstructionState,
    DecisionReasonCodeV2,
    DimensionDecisionV2,
    EvidenceBundle,
    EvidenceMatchSpec,
    EvaluationDecisionV2,
    FixtureOrigin,
    OccurrenceSignature,
    ParticleHostAssignment,
    ParticleSignature,
    ProfileCompleteness,
    PunctuationMark,
    SourceTrust,
    StructuralOutcome,
    SubmissionSignature,
    SubmissionSnapshot,
    S5ContractError,
    FixtureEnvelope,
    TileMode,
    TokenKind,
    TokenOccurrence,
    assert_mode_equivalent,
    map_legacy_construction_state,
)
from src.game.language_evaluation.evidence_contracts import (
    DecisionStatus,
    EvidenceCollection,
    EvidenceProvenance,
    EvidenceRecord,
    EvidenceStatus,
    EvidenceType,
    MatchMethod,
    ReviewStatus,
)
from src.game.language_evaluation.evaluation_models import DIMENSION_ORDER


class S5ContractTests(unittest.TestCase):
    def construction(self):
        return ConstructionAssessment(ConstructionState.COMPLETE, StructuralOutcome.VALID)

    def tokens(self, prefix="x"):
        return (
            TokenOccurrence(f"{prefix}-a", 0, "明日", "明日", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-b", 1, "学校", "学校", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-c", 2, "学校", "学校", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-p", 3, "に", "に", TokenKind.PARTICLE),
            TokenOccurrence(f"{prefix}-v", 4, "行きます", "行く", TokenKind.LEXICAL),
        )

    def snapshot(self, mode=TileMode.ATTACHED, prefix="x", punctuation=True, context_status=ProfileCompleteness.COMPLETE):
        tokens = self.tokens(prefix)
        marks = (PunctuationMark(f"{prefix}-comma", 1, 0, "、"),
                 PunctuationMark(f"{prefix}-period", 5, 0, "。")) if punctuation else ()
        return SubmissionSnapshot(
            scenario_id="scenario-a",
            tile_mode=mode,
            surface_text="明日、学校学校に行きます。",
            construction=self.construction(),
            token_occurrences=list(tokens),
            particle_assignments=[
                ParticleHostAssignment("slot-1", f"{prefix}-p", "に", f"{prefix}-c")
            ],
            punctuation=list(marks),
            context_id="ctx-1",
            intent_id="intent-1",
            context_profile_version="ctx-v1",
            intent_profile_version="intent-v1",
            context_completeness=context_status,
            intent_completeness=ProfileCompleteness.COMPLETE,
        )

    def evidence_record(self, evidence_id="ev-1", status="good", **changes):
        values = dict(
            evidence_id=evidence_id,
            scenario_id="scenario-a",
            evidence_type=EvidenceType.ACCEPTED_ANSWER,
            dimension_scope=("grammar",),
            review_status=ReviewStatus.APPROVED,
            provenance=EvidenceProvenance("synthetic_policy_test", "fixture-1", "v1"),
            record_version="record-v1",
            evidence_status=EvidenceStatus.VERIFIED,
            context_scope=("ctx-1",),
            intent_scope=("intent-1",),
            match_method=MatchMethod.EXACT_STRUCTURAL,
            matched_submission_facts=("exact-signature",),
            dimension_outcomes=(("grammar", status),),
        )
        values.update(changes)
        return EvidenceRecord(**values)

    def bundle(self, snapshot=None, records=None, specs=None, version="bundle-v1"):
        snapshot = snapshot or self.snapshot()
        records = records if records is not None else (self.evidence_record(),)
        collection = EvidenceCollection("scenario-a", version, tuple(records))
        if specs is None:
            specs = (
                EvidenceMatchSpec(
                    "spec-1", records[0].evidence_id, "scenario-a", version, "matcher-v1",
                    "ctx-1", "intent-1", "ctx-v1", "intent-v1",
                    MatchMethod.EXACT_STRUCTURAL, snapshot.logical_signature(True), True
                ),
            )
        return EvidenceBundle("bundle-1", version, "scenario-a", "matcher-v1", collection, tuple(specs))

    def unverified_decisions(self):
        return {
            name: DimensionDecisionV2(
                name, DecisionStatus.UNVERIFIED, (),
                DecisionReasonCodeV2.NO_APPLICABLE_EVIDENCE
            )
            for name in DIMENSION_ORDER
        }

    def not_evaluated_decisions(self, reason):
        return {
            name: DimensionDecisionV2(name, DecisionStatus.NOT_EVALUATED, (), reason)
            for name in DIMENSION_ORDER
        }

    def test_construction_assessment_separates_structure_from_language(self):
        complete_unvalidated = ConstructionAssessment(
            ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED
        )
        complete = self.construction()
        self.assertEqual(complete_unvalidated.state, ConstructionState.COMPLETE)
        self.assertEqual(complete_unvalidated.structural_outcome, StructuralOutcome.NOT_EVALUATED)
        self.assertEqual(complete.state, ConstructionState.COMPLETE)
        self.assertEqual(complete.structural_outcome, StructuralOutcome.VALID)
        with self.assertRaisesRegex(S5ContractError, "INVALID outcome and issue codes"):
            ConstructionAssessment(ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID)
        with self.assertRaisesRegex(S5ContractError, "requires NOT_EVALUATED"):
            ConstructionAssessment(ConstructionState.PARTIAL, StructuralOutcome.VALID)

    def test_legacy_s2_states_split_construction_and_source_trust(self):
        complete = map_legacy_construction_state("COMPLETE", "variation-pilot-v1.1-s2.0", "fixture_declared_not_runtime_validated")
        incomplete = map_legacy_construction_state("INCOMPLETE", "variation-pilot-v1.1-s2.0", "fixture_declared_not_runtime_validated")
        complete_unverified = map_legacy_construction_state("COMPLETE_UNVERIFIED", "variation-pilot-v1.1-s2.0", "fixture_declared_not_runtime_validated")
        self.assertEqual(complete.assessment.state, ConstructionState.COMPLETE)
        self.assertEqual(complete.assessment.structural_outcome, StructuralOutcome.NOT_EVALUATED)
        self.assertEqual(incomplete.assessment.state, ConstructionState.PARTIAL)
        self.assertEqual(complete_unverified.assessment.state, ConstructionState.COMPLETE)
        self.assertEqual(complete_unverified.assessment.structural_outcome, StructuralOutcome.NOT_EVALUATED)
        self.assertEqual(complete_unverified.source_state_code, "COMPLETE_UNVERIFIED")
        self.assertEqual(complete_unverified.source_dataset_version, "variation-pilot-v1.1-s2.0")
        self.assertEqual(
            complete_unverified.source_structural_validation_status,
            "fixture_declared_not_runtime_validated"
        )
        self.assertEqual(complete_unverified.source_trust, SourceTrust.TEST_ONLY_UNVERIFIED)
        with self.assertRaisesRegex(S5ContractError, "unsupported"):
            map_legacy_construction_state("INVALID_STRUCTURE", "variation-pilot-v1.1-s2.0", "fixture_declared_not_runtime_validated")
        with self.assertRaisesRegex(S5ContractError, "requires the declared-not-runtime-validated"):
            map_legacy_construction_state("COMPLETE", "variation-pilot-v1.1-s2.0", "VALID")

    def test_test_only_snapshot_requires_original_source_state_and_version(self):
        with self.assertRaisesRegex(S5ContractError, "source_state_code"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(), (),
                source_trust=SourceTrust.TEST_ONLY_UNVERIFIED
            )
        snapshot = SubmissionSnapshot(
            "scenario-a", TileMode.ATTACHED, "", self.construction(), (),
            source_trust=SourceTrust.TEST_ONLY_UNVERIFIED,
            source_state_code="COMPLETE_UNVERIFIED",
            source_dataset_version="pilot-v1",
            source_structural_validation_status="fixture_declared_not_runtime_validated"
        )
        self.assertEqual(snapshot.source_dataset_version, "pilot-v1")
        self.assertEqual(
            snapshot.source_structural_validation_status,
            "fixture_declared_not_runtime_validated"
        )

    def test_occurrence_ids_are_unique_and_sequence_indices_contiguous(self):
        with self.assertRaisesRegex(S5ContractError, "unique"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(),
                (TokenOccurrence("same", 0, "A", "A", TokenKind.LEXICAL),
                 TokenOccurrence("same", 1, "A", "A", TokenKind.LEXICAL))
            )
        with self.assertRaisesRegex(S5ContractError, "contiguous"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(),
                (TokenOccurrence("a", 0, "A", "A", TokenKind.LEXICAL),
                 TokenOccurrence("b", 2, "B", "B", TokenKind.LEXICAL))
            )

    def test_repeated_identical_tokens_remain_distinct_occurrences(self):
        snapshot = self.snapshot()
        signature = snapshot.logical_signature()
        self.assertEqual(signature.occurrences[1].text, signature.occurrences[2].text)
        self.assertEqual(signature.occurrences[1].sequence_index, 1)
        self.assertEqual(signature.occurrences[2].sequence_index, 2)
        self.assertEqual(signature.particles[0].host_index, 2)

    def test_particle_and_host_references_resolve_to_correct_occurrence_kinds(self):
        with self.assertRaisesRegex(S5ContractError, "host must reference a lexical"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(),
                (TokenOccurrence("p", 0, "に", "に", TokenKind.PARTICLE),
                 TokenOccurrence("p2", 1, "で", "で", TokenKind.PARTICLE)),
                (ParticleHostAssignment("slot", "p", "に", "p2"),)
            )
        with self.assertRaisesRegex(S5ContractError, "unknown occurrence"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(),
                (TokenOccurrence("p", 0, "に", "に", TokenKind.PARTICLE),),
                (ParticleHostAssignment("slot", "p", "に", "missing"),)
            )

    def test_mode_specific_raw_ids_produce_same_logical_signature(self):
        attached = self.snapshot(TileMode.ATTACHED, "attached")
        separate = self.snapshot(TileMode.SEPARATE, "separate")
        self.assertNotEqual(
            attached.token_occurrences[1].occurrence_id,
            separate.token_occurrences[1].occurrence_id
        )
        self.assertEqual(attached.logical_signature(True), separate.logical_signature(True))
        assert_mode_equivalent(attached, separate, punctuation_sensitive=True)
        self.assertNotEqual(attached.digest, separate.digest)

    def test_mode_equivalence_rejects_particle_host_or_scope_mismatch(self):
        attached = self.snapshot(TileMode.ATTACHED, "attached")
        wrong_host = SubmissionSnapshot(
            "scenario-a", TileMode.SEPARATE, "明日、学校学校に行きます。",
            self.construction(), self.tokens("separate"),
            (ParticleHostAssignment("slot-1", "separate-p", "に", "separate-b"),),
            (PunctuationMark("separate-comma", 1, 0, "、"),
             PunctuationMark("separate-period", 5, 0, "。")),
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            ProfileCompleteness.COMPLETE, ProfileCompleteness.COMPLETE
        )
        with self.assertRaisesRegex(S5ContractError, "signatures differ"):
            assert_mode_equivalent(attached, wrong_host, True)
        wrong_context = self.snapshot(TileMode.SEPARATE, "separate")
        object.__setattr__(wrong_context, "context_id", "ctx-other")
        with self.assertRaisesRegex(S5ContractError, "context/intent scope"):
            assert_mode_equivalent(attached, wrong_context, True)

    def test_punctuation_is_separate_and_sensitive_only_when_requested(self):
        with_marks = self.snapshot(punctuation=True)
        without_marks = self.snapshot(punctuation=False)
        self.assertEqual(with_marks.logical_signature(False), without_marks.logical_signature(False))
        self.assertNotEqual(with_marks.logical_signature(True), without_marks.logical_signature(True))

    def test_context_and_intent_completeness_requires_ids_and_versions(self):
        with self.assertRaisesRegex(S5ContractError, "complete context profile"):
            SubmissionSnapshot(
                "scenario-a", TileMode.ATTACHED, "", self.construction(), (),
                context_completeness=ProfileCompleteness.COMPLETE
            )
        incomplete = self.snapshot(context_status=ProfileCompleteness.INCOMPLETE)
        self.assertEqual(incomplete.context_completeness, ProfileCompleteness.INCOMPLETE)

    def test_snapshot_defensively_copies_input_sequences_and_is_immutable(self):
        token_list = list(self.tokens("stable"))
        snapshot = SubmissionSnapshot(
            "scenario-a", TileMode.ATTACHED, "text", self.construction(), token_list
        )
        token_list.clear()
        self.assertEqual(len(snapshot.token_occurrences), 5)
        with self.assertRaises(FrozenInstanceError):
            snapshot.surface_text = "changed"
        self.assertEqual(snapshot.digest, snapshot.digest)

    def test_signature_contract_rejects_invalid_particle_indices(self):
        with self.assertRaisesRegex(S5ContractError, "unknown occurrence index"):
            SubmissionSignature(
                (OccurrenceSignature(0, "LEXICAL", "A", "A"),),
                (ParticleSignature("slot", 1, "に", 0),),
                ()
            )

    def test_evidence_bundle_requires_same_scenario_and_dataset_version(self):
        record = self.evidence_record()
        collection = EvidenceCollection("scenario-a", "other-version", (record,))
        spec = EvidenceMatchSpec(
            "spec", "ev-1", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, self.snapshot().logical_signature()
        )
        with self.assertRaisesRegex(S5ContractError, "version differs"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, (spec,))

    def test_evidence_bundle_rejects_orphan_spec_and_wrong_scope(self):
        record = self.evidence_record()
        collection = EvidenceCollection("scenario-a", "bundle-v1", (record,))
        orphan = EvidenceMatchSpec(
            "orphan", "missing", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, self.snapshot().logical_signature()
        )
        with self.assertRaisesRegex(S5ContractError, "missing Evidence ID"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, (orphan,))
        bad_scope = EvidenceMatchSpec(
            "wrong-scope", "ev-1", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-other", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, self.snapshot().logical_signature()
        )
        with self.assertRaisesRegex(S5ContractError, "not explicitly in Evidence scope"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, (bad_scope,))

    def test_evidence_bundle_rejects_method_mismatch_and_missing_spec(self):
        record = self.evidence_record()
        collection = EvidenceCollection("scenario-a", "bundle-v1", (record,))
        reviewed_spec = EvidenceMatchSpec(
            "spec", "ev-1", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.REVIEWED_ALTERNATIVE, self.snapshot().logical_signature()
        )
        with self.assertRaisesRegex(S5ContractError, "method differs"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, (reviewed_spec,))
        with self.assertRaisesRegex(S5ContractError, "no Match Specification"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, ())

    def test_evidence_bundle_rejects_mixed_matcher_versions(self):
        record = self.evidence_record()
        collection = EvidenceCollection("scenario-a", "bundle-v1", (record,))
        spec = EvidenceMatchSpec(
            "spec", "ev-1", "scenario-a", "bundle-v1", "matcher-old",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, self.snapshot().logical_signature()
        )
        with self.assertRaisesRegex(S5ContractError, "matcher version mismatch"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, (spec,))

    def test_match_spec_requires_exact_complete_context_and_intent_versions(self):
        snapshot = self.snapshot()
        spec = self.bundle(snapshot).match_specs[0]
        spec.validate_scope(snapshot)

        wrong_context = replace(snapshot, context_id="ctx-other")
        with self.assertRaisesRegex(S5ContractError, "scope or version differs"):
            spec.validate_scope(wrong_context)

        wrong_profile_version = replace(snapshot, intent_profile_version="intent-v2")
        with self.assertRaisesRegex(S5ContractError, "scope or version differs"):
            spec.validate_scope(wrong_profile_version)

        incomplete_context = replace(snapshot, context_completeness=ProfileCompleteness.INCOMPLETE)
        with self.assertRaisesRegex(S5ContractError, "incomplete or undefined"):
            spec.validate_scope(incomplete_context)

        undefined_intent = replace(snapshot, intent_completeness=ProfileCompleteness.NOT_DEFINED)
        with self.assertRaisesRegex(S5ContractError, "incomplete or undefined"):
            spec.validate_scope(undefined_intent)

    def test_decision_is_bound_to_exact_snapshot_digest(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot)
        decision = EvaluationDecisionV2(
            "scenario-a", self.construction(), self.unverified_decisions(), snapshot.digest,
            bundle.bundle_id, bundle.digest, bundle.bundle_version,
            "policy-v1", bundle.matcher_version
        )
        decision.validate_snapshot(snapshot)
        changed = replace(snapshot, surface_text="different submitted text")
        with self.assertRaisesRegex(S5ContractError, "Snapshot provenance differ"):
            decision.validate_snapshot(changed)

    def test_reviewed_case_matching_is_explicitly_deferred(self):
        record = self.evidence_record(
            match_method=MatchMethod.REVIEWED_CASE,
            matched_submission_facts=("case-signature",),
        )
        collection = EvidenceCollection("scenario-a", "bundle-v1", (record,))
        with self.assertRaisesRegex(S5ContractError, "REVIEWED_CASE is deferred"):
            EvidenceBundle("bundle", "bundle-v1", "scenario-a", "matcher-v1", collection, ())

    def test_bundle_digest_is_stable_and_changes_with_content(self):
        snapshot = self.snapshot()
        record_a = self.evidence_record("ev-a")
        record_b = self.evidence_record("ev-b")
        spec_a = EvidenceMatchSpec(
            "spec-a", "ev-a", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, snapshot.logical_signature()
        )
        spec_b = EvidenceMatchSpec(
            "spec-b", "ev-b", "scenario-a", "bundle-v1", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, snapshot.logical_signature()
        )
        first = self.bundle(snapshot, (record_a, record_b), (spec_b, spec_a))
        second = self.bundle(snapshot, (record_b, record_a), (spec_a, spec_b))
        self.assertEqual(first.digest, second.digest)
        changed_spec = EvidenceMatchSpec(
            "spec-a", "ev-a", "scenario-a", "bundle-v2", "matcher-v1",
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            MatchMethod.EXACT_STRUCTURAL, snapshot.logical_signature()
        )
        changed = self.bundle(snapshot, (record_a,), (changed_spec,), "bundle-v2")
        self.assertNotEqual(first.digest, changed.digest)

    def test_dimension_decision_sorts_multiple_evidence_ids(self):
        decision = DimensionDecisionV2(
            "grammar", DecisionStatus.GOOD, ("ev-z", "ev-a"),
            DecisionReasonCodeV2.EVIDENCE_SUPPORTED
        )
        self.assertEqual(decision.evidence_ids, ("ev-a", "ev-z"))

    def test_invalid_structure_has_four_non_language_decisions(self):
        invalid = ConstructionAssessment(
            ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID, ("UNKNOWN_HOST",)
        )
        result = EvaluationDecisionV2(
            "scenario-a", invalid, self.not_evaluated_decisions(DecisionReasonCodeV2.STRUCTURE_INVALID),
            "snapshot-digest", None, None, None, "not_run", "not_run"
        )
        self.assertEqual(result.construction.structural_outcome, StructuralOutcome.INVALID)
        self.assertEqual(
            {item.reason_code for item in result.dimensions.values()},
            {DecisionReasonCodeV2.STRUCTURE_INVALID}
        )
        with self.assertRaisesRegex(S5ContractError, "STRUCTURE_INVALID"):
            EvaluationDecisionV2(
                "scenario-a", invalid, self.not_evaluated_decisions(DecisionReasonCodeV2.SUBMISSION_INCOMPLETE),
                "snapshot-digest", None, None, None, "not_run", "not_run"
            )
        bundle = self.bundle()
        with self.assertRaisesRegex(S5ContractError, "invalid structure cannot carry"):
            EvaluationDecisionV2(
                "scenario-a", invalid, self.not_evaluated_decisions(DecisionReasonCodeV2.STRUCTURE_INVALID),
                "snapshot-digest", bundle.bundle_id, bundle.digest, bundle.bundle_version,
                "policy-v1", bundle.matcher_version
            )

    def test_complete_but_unvalidated_structure_is_not_language_evaluated(self):
        unvalidated = ConstructionAssessment(
            ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED
        )
        decisions = self.not_evaluated_decisions(DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED)
        result = EvaluationDecisionV2(
            "scenario-a", unvalidated, decisions, "snapshot-digest",
            None, None, None, "not_run", "not_run"
        )
        self.assertEqual(result.construction.state, ConstructionState.COMPLETE)
        self.assertTrue(all(
            item.reason_code is DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED
            for item in result.dimensions.values()
        ))
        with self.assertRaisesRegex(S5ContractError, "cannot carry an Evidence Bundle"):
            bundle = self.bundle()
            EvaluationDecisionV2(
                "scenario-a", unvalidated, decisions, "snapshot-digest",
                bundle.bundle_id, bundle.digest, bundle.bundle_version,
                "policy-v1", bundle.matcher_version
            )

    def test_incomplete_submission_has_four_not_evaluated_dimensions(self):
        partial = ConstructionAssessment(ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED)
        result = EvaluationDecisionV2(
            "scenario-a", partial, self.not_evaluated_decisions(DecisionReasonCodeV2.SUBMISSION_INCOMPLETE),
            "snapshot-digest", None, None, None, "not_run", "not_run"
        )
        self.assertTrue(all(x.status is DecisionStatus.NOT_EVALUATED for x in result.dimensions.values()))
        bundle = self.bundle()
        with self.assertRaisesRegex(S5ContractError, "incomplete construction cannot carry"):
            EvaluationDecisionV2(
                "scenario-a", partial, self.not_evaluated_decisions(DecisionReasonCodeV2.SUBMISSION_INCOMPLETE),
                "snapshot-digest", bundle.bundle_id, bundle.digest, bundle.bundle_version,
                "not_run", "not_run"
            )

    def test_complete_unverified_submission_remains_complete_and_unverified(self):
        bundle = self.bundle()
        result = EvaluationDecisionV2(
            "scenario-a", self.construction(), self.unverified_decisions(),
            "snapshot-digest", bundle.bundle_id, bundle.digest, bundle.bundle_version,
            "policy-v1", bundle.matcher_version
        )
        self.assertEqual(result.construction.state, ConstructionState.COMPLETE)
        self.assertTrue(all(x.status is DecisionStatus.UNVERIFIED for x in result.dimensions.values()))

    def test_complete_submission_requires_bundle_and_not_evaluated_is_forbidden(self):
        with self.assertRaisesRegex(S5ContractError, "require an Evidence Bundle"):
            EvaluationDecisionV2(
                "scenario-a", self.construction(), self.unverified_decisions(),
                "snapshot-digest", None, None, None, "policy-v1", "matcher-v1"
            )
        invalid_dimensions = self.not_evaluated_decisions(DecisionReasonCodeV2.SUBMISSION_INCOMPLETE)
        bundle = self.bundle()
        with self.assertRaisesRegex(S5ContractError, "cannot use NOT_EVALUATED"):
            EvaluationDecisionV2(
                "scenario-a", self.construction(), invalid_dimensions,
                "snapshot-digest", bundle.bundle_id, bundle.digest, bundle.bundle_version,
                "policy-v1", "matcher-v1"
            )

    def test_decision_evidence_validation_requires_approved_verified_dimension_match(self):
        snapshot = self.snapshot()
        record = self.evidence_record()
        bundle = self.bundle(snapshot, (record,))
        dims = self.unverified_decisions()
        dims["grammar"] = DimensionDecisionV2(
            "grammar", DecisionStatus.GOOD, ("ev-1",),
            DecisionReasonCodeV2.EVIDENCE_SUPPORTED
        )
        decision = EvaluationDecisionV2(
            "scenario-a", self.construction(), dims, snapshot.digest,
            bundle.bundle_id, bundle.digest, bundle.bundle_version, "policy-v1", bundle.matcher_version
        )
        decision.validate_evidence(bundle)

        unapproved = self.evidence_record(review_status=ReviewStatus.NEEDS_REVIEW)
        bad_bundle = self.bundle(snapshot, (unapproved,))
        bad_decision = EvaluationDecisionV2(
            "scenario-a", self.construction(), dims, snapshot.digest,
            bad_bundle.bundle_id, bad_bundle.digest, bad_bundle.bundle_version, "policy-v1", bad_bundle.matcher_version
        )
        with self.assertRaisesRegex(S5ContractError, "approved, verified"):
            bad_decision.validate_evidence(bad_bundle)

    def test_decision_rejects_bundle_digest_mismatch(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot)
        decision = EvaluationDecisionV2(
            "scenario-a", self.construction(), self.unverified_decisions(), snapshot.digest,
            bundle.bundle_id, "wrong-digest", bundle.bundle_version, "policy-v1", bundle.matcher_version
        )
        with self.assertRaisesRegex(S5ContractError, "provenance or matcher version differ"):
            decision.validate_evidence(bundle)

    def test_test_fixture_envelope_is_not_an_evidence_collection(self):
        fixture = FixtureEnvelope(
            "pilot-001", FixtureOrigin.S4_PILOT_TEST_ONLY, "pilot-v1", "digest"
        )
        self.assertEqual(fixture.origin, FixtureOrigin.S4_PILOT_TEST_ONLY)
        with self.assertRaisesRegex(S5ContractError, "C2.1 EvidenceCollection"):
            EvidenceBundle("bundle", "pilot-v1", "scenario-a", "matcher-v1", fixture, ())


    def test_decision_rejects_matcher_version_mismatch(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot)
        decision = EvaluationDecisionV2(
            "scenario-a", self.construction(), self.unverified_decisions(),
            snapshot.digest, bundle.bundle_id, bundle.digest, bundle.bundle_version,
            "policy-v1", "matcher-v2"
        )
        with self.assertRaisesRegex(S5ContractError, "matcher version differ"):
            decision.validate_evidence(bundle)


if __name__ == "__main__":
    unittest.main()
