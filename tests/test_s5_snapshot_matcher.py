import unittest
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
from src.game.language_evaluation.submission_matcher import (
    ExactStructuralMatcher, MatchOutcome, SnapshotSerializationError,
    snapshot_from_dict,
)


class S5SnapshotMatcherTests(unittest.TestCase):
    def construction(self, state=ConstructionState.COMPLETE, outcome=StructuralOutcome.VALID):
        return ConstructionAssessment(state, outcome)

    def snapshot(self, mode=TileMode.ATTACHED, prefix="a", *, punctuation=True,
                 construction=None, source_trust=SourceTrust.LIVE_SUBMISSION):
        tokens = (
            TokenOccurrence(f"{prefix}-t0", 0, "明日", "明日", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-t1", 1, "学校", "学校", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-t2", 2, "学校", "学校", TokenKind.LEXICAL),
            TokenOccurrence(f"{prefix}-p0", 3, "に", "に", TokenKind.PARTICLE),
            TokenOccurrence(f"{prefix}-v0", 4, "行きます", "行く", TokenKind.LEXICAL),
        )
        marks = (
            PunctuationMark(f"{prefix}-comma", 1, 0, "、"),
            PunctuationMark(f"{prefix}-period", 5, 0, "。"),
        ) if punctuation else ()
        kwargs = {}
        if source_trust is SourceTrust.TEST_ONLY_UNVERIFIED:
            kwargs = {
                "source_state_code": "COMPLETE",
                "source_dataset_version": "pilot-v1.1-s2.0",
                "source_structural_validation_status": "fixture_declared_not_runtime_validated",
            }
        return SubmissionSnapshot(
            scenario_id="scenario-a",
            tile_mode=mode,
            surface_text="明日、学校学校に行きます。",
            construction=construction or self.construction(),
            token_occurrences=tokens,
            particle_assignments=(
                ParticleHostAssignment("slot-1", f"{prefix}-p0", "に", f"{prefix}-t2"),
            ),
            punctuation=marks,
            context_id="ctx-1",
            intent_id="intent-1",
            context_profile_version="ctx-v1",
            intent_profile_version="intent-v1",
            context_completeness=ProfileCompleteness.COMPLETE,
            intent_completeness=ProfileCompleteness.COMPLETE,
            source_trust=source_trust,
            **kwargs,
        )

    def bundle(self, snapshot=None, *, punctuation_sensitive=True,
               method=MatchMethod.EXACT_STRUCTURAL, matcher_version="exact-structural-v1"):
        snapshot = snapshot or self.snapshot()
        signature = snapshot.logical_signature(punctuation_sensitive)
        record = EvidenceRecord(
            evidence_id="ev-1",
            scenario_id="scenario-a",
            evidence_type=(EvidenceType.REVIEWED_ALTERNATIVE
                           if method is MatchMethod.REVIEWED_ALTERNATIVE
                           else EvidenceType.ACCEPTED_ANSWER),
            dimension_scope=("grammar",),
            review_status=ReviewStatus.NEEDS_REVIEW,
            provenance=EvidenceProvenance("synthetic_policy_test", "matcher-fixture-1", "v1"),
            record_version="record-v1",
            evidence_status=EvidenceStatus.UNVERIFIED,
            context_scope=("ctx-1",),
            intent_scope=("intent-1",),
            match_method=method,
            matched_submission_facts=("explicit-signature",),
        )
        spec = EvidenceMatchSpec(
            "spec-1", "ev-1", "scenario-a", "dataset-v1", matcher_version,
            "ctx-1", "intent-1", "ctx-v1", "intent-v1",
            method, signature, punctuation_sensitive,
        )
        collection = EvidenceCollection("scenario-a", "dataset-v1", (record,))
        return EvidenceBundle("bundle-1", "dataset-v1", "scenario-a",
                              matcher_version, collection, (spec,))

    def test_exact_signature_returns_candidate_only_without_quality_grade(self):
        snapshot = self.snapshot()
        result = ExactStructuralMatcher().match(snapshot, self.bundle(snapshot))
        self.assertEqual(result.matched_evidence_ids, ("ev-1",))
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.MATCHED)
        self.assertNotIn("status", result.to_dict())
        self.assertEqual(result.source_trust, SourceTrust.LIVE_SUBMISSION)

    def test_reordered_tokens_do_not_use_fuzzy_or_similarity_fallback(self):
        snapshot = self.snapshot()
        changed_tokens = list(snapshot.token_occurrences)
        changed_tokens[0] = TokenOccurrence("a-t0", 0, "学校", "学校", TokenKind.LEXICAL)
        changed_tokens[1] = TokenOccurrence("a-t1", 1, "明日", "明日", TokenKind.LEXICAL)
        changed = replace(snapshot, token_occurrences=tuple(changed_tokens))
        result = ExactStructuralMatcher().match(changed, self.bundle(snapshot))
        self.assertEqual(result.matched_evidence_ids, ())
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.SIGNATURE_MISMATCH)

    def test_repeated_identical_occurrences_and_host_index_are_preserved(self):
        snapshot = self.snapshot()
        changed = replace(
            snapshot,
            particle_assignments=(
                ParticleHostAssignment("slot-1", "a-p0", "に", "a-t1"),
            ),
        )
        result = ExactStructuralMatcher().match(changed, self.bundle(snapshot))
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.SIGNATURE_MISMATCH)

    def test_punctuation_is_matched_only_when_spec_declares_sensitivity(self):
        snapshot = self.snapshot()
        insensitive_bundle = self.bundle(snapshot, punctuation_sensitive=False)
        changed_marks = replace(snapshot, punctuation=())
        insensitive = ExactStructuralMatcher().match(changed_marks, insensitive_bundle)
        self.assertEqual(insensitive.matched_evidence_ids, ("ev-1",))
        sensitive = ExactStructuralMatcher().match(changed_marks, self.bundle(snapshot, punctuation_sensitive=True))
        self.assertEqual(sensitive.attempts[0].outcome, MatchOutcome.SIGNATURE_MISMATCH)

    def test_attached_and_separate_raw_ids_have_same_logical_match(self):
        attached = self.snapshot(TileMode.ATTACHED, "attached")
        separate = self.snapshot(TileMode.SEPARATE, "separate")
        self.assertNotEqual(attached.digest, separate.digest)
        self.assertEqual(attached.logical_signature(True), separate.logical_signature(True))
        result = ExactStructuralMatcher().match(separate, self.bundle(attached))
        self.assertEqual(result.matched_evidence_ids, ("ev-1",))

    def test_context_or_intent_scope_mismatch_never_matches(self):
        snapshot = self.snapshot()
        changed = replace(snapshot, intent_id="intent-other")
        result = ExactStructuralMatcher().match(changed, self.bundle(snapshot))
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.SCOPE_MISMATCH)

    def test_incomplete_context_or_intent_is_not_a_wildcard(self):
        snapshot = self.snapshot()
        changed = replace(snapshot, context_completeness=ProfileCompleteness.INCOMPLETE)
        result = ExactStructuralMatcher().match(changed, self.bundle(snapshot))
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.CONTEXT_SCOPE_INCOMPLETE)
        self.assertEqual(result.matched_evidence_ids, ())

    def test_incomplete_or_unvalidated_structure_cannot_be_matched(self):
        complete_unvalidated = self.snapshot(construction=self.construction(
            ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED))
        partial = self.snapshot(construction=self.construction(
            ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED))
        for candidate in (complete_unvalidated, partial):
            result = ExactStructuralMatcher().match(candidate, self.bundle(self.snapshot()))
            self.assertEqual(result.attempts[0].outcome, MatchOutcome.SUBMISSION_NOT_EVALUABLE)
            self.assertEqual(result.matched_evidence_ids, ())

    def test_invalid_structure_cannot_be_matched(self):
        invalid = self.snapshot(construction=ConstructionAssessment(
            ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID, ("UNKNOWN_HOST",)))
        result = ExactStructuralMatcher().match(invalid, self.bundle(self.snapshot()))
        self.assertEqual(result.attempts[0].outcome, MatchOutcome.SUBMISSION_NOT_EVALUABLE)

    def test_bundle_and_matcher_versions_are_pinned(self):
        snapshot = self.snapshot()
        with self.assertRaisesRegex(ValueError, "version differs"):
            ExactStructuralMatcher().match(snapshot, self.bundle(snapshot, matcher_version="matcher-v2"))
        with self.assertRaises(TypeError):
            ExactStructuralMatcher("matcher-v2")
        with self.assertRaisesRegex(ValueError, "scenario_id differ"):
            other = replace(snapshot, scenario_id="scenario-b")
            ExactStructuralMatcher().match(other, self.bundle(snapshot))

    def test_reviewed_alternative_requires_explicit_exact_spec(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot, method=MatchMethod.REVIEWED_ALTERNATIVE)
        result = ExactStructuralMatcher().match(snapshot, bundle)
        self.assertEqual(result.attempts[0].match_method, MatchMethod.REVIEWED_ALTERNATIVE.value)
        self.assertEqual(result.matched_evidence_ids, ("ev-1",))

    def test_test_only_pilot_trust_is_preserved_and_matcher_emits_no_grade(self):
        snapshot = self.snapshot(source_trust=SourceTrust.TEST_ONLY_UNVERIFIED)
        result = ExactStructuralMatcher().match(snapshot, self.bundle(snapshot))
        self.assertEqual(result.source_trust, SourceTrust.TEST_ONLY_UNVERIFIED)
        self.assertEqual(result.matched_evidence_ids, ("ev-1",))
        self.assertNotIn("quality_status", result.to_dict())
        # Matching is candidate discovery only; the unverified test record cannot
        # be promoted by this component into an approved quality decision.

    def test_snapshot_serialization_round_trip_is_stable(self):
        snapshot = self.snapshot()
        restored = snapshot_from_dict(snapshot.to_dict())
        self.assertEqual(restored.to_dict(), snapshot.to_dict())
        self.assertEqual(restored.digest, snapshot.digest)

    def test_snapshot_serialization_rejects_unknown_or_missing_fields(self):
        data = self.snapshot().to_dict()
        data["unexpected"] = True
        with self.assertRaisesRegex(SnapshotSerializationError, "fields differ"):
            snapshot_from_dict(data)
        data.pop("unexpected")
        data.pop("intent_id")
        with self.assertRaisesRegex(SnapshotSerializationError, "fields differ"):
            snapshot_from_dict(data)

    def test_snapshot_serialization_rejects_unsupported_contract_version(self):
        data = self.snapshot().to_dict()
        data["contract_version"] = "submission-snapshot-v2"
        with self.assertRaisesRegex(SnapshotSerializationError, "unsupported snapshot contract_version"):
            snapshot_from_dict(data)

    def test_matcher_rejects_unsupported_snapshot_contract_version(self):
        snapshot = replace(self.snapshot(), contract_version="submission-snapshot-v2")
        with self.assertRaisesRegex(ValueError, "unsupported snapshot contract_version"):
            ExactStructuralMatcher().match(snapshot, self.bundle())

    def test_snapshot_serialization_rejects_non_array_collection_fields(self):
        valid = self.snapshot().to_dict()
        malformed_values = ("not-an-array", {"not": "an array"}, None, 7)
        for field in ("token_occurrences", "particle_assignments", "punctuation"):
            for malformed in malformed_values:
                with self.subTest(field=field, malformed=malformed):
                    data = dict(valid)
                    data[field] = malformed
                    with self.assertRaisesRegex(SnapshotSerializationError, "JSON array"):
                        snapshot_from_dict(data)

    def test_snapshot_serialization_rejects_non_array_issue_codes(self):
        valid = self.snapshot(construction=ConstructionAssessment(
            ConstructionState.INVALID_STRUCTURE,
            StructuralOutcome.INVALID,
            ("UNKNOWN_HOST",),
        )).to_dict()
        for malformed in ("UNKNOWN_HOST", {"code": "UNKNOWN_HOST"}, None, 7):
            with self.subTest(malformed=malformed):
                data = dict(valid)
                data["construction"] = dict(valid["construction"])
                data["construction"]["issue_codes"] = malformed
                with self.assertRaisesRegex(SnapshotSerializationError, "issue_codes must be a JSON array"):
                    snapshot_from_dict(data)

    def test_match_trace_is_deterministic_and_replay_bound(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot)
        matcher = ExactStructuralMatcher()
        first = matcher.match(snapshot, bundle)
        second = matcher.match(snapshot_from_dict(snapshot.to_dict()), bundle)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.snapshot_digest, snapshot.digest)
        self.assertEqual(first.evidence_bundle_digest, bundle.digest)
        self.assertEqual(first.matcher_version, "exact-structural-v1")

    def test_match_trace_attempt_order_is_stable(self):
        snapshot = self.snapshot()
        bundle = self.bundle(snapshot)
        result = ExactStructuralMatcher().match(snapshot, bundle)
        self.assertEqual(
            [(x.evidence_id, x.spec_id) for x in result.attempts],
            sorted((x.evidence_id, x.spec_id) for x in result.attempts),
        )


if __name__ == "__main__":
    unittest.main()
