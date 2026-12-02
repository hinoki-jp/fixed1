import unittest

from research.ecp_mc.models.pattern_evidence import (
    PatternEvidenceResult, PatternReviewEvidence,
)
from research.ecp_mc.pattern_evidence import evaluate_pattern_evidence


class PatternReviewEvidenceTests(unittest.TestCase):
    def _evidence(self, **overrides):
        values = {
            "pattern_id": "pattern-alt-1",
            "source_dialogue_id": "dialogue-a",
            "source_turn_id": "turn-3",
            "relation": "alternative_draft",
            "source_segment_ids": ("segment-3a", "segment-3b"),
            "review_status": "NEEDS_REVIEW",
        }
        values.update(overrides)
        return PatternReviewEvidence(**values)

    def _result(self, **overrides):
        values = {
            "status": "UNVERIFIED",
            "pattern_id": "pattern-alt-1",
            "dialogue_id": "dialogue-a",
            "turn_id": "turn-3",
            "source_segment_ids": ("segment-3a", "segment-3b"),
            "review_status": "NEEDS_REVIEW",
            "reviewer_id": None,
            "evidence_refs": (),
        }
        values.update(overrides)
        return PatternEvidenceResult(**values)

    def test_exact_human_reviewed_alternative_mapping_is_recognized_without_language_promotion(self):
        evidence = self._evidence(
            review_status="REVIEWED",
            reviewer_id="human-reviewer",
            evidence_refs=("review:turn-3-alternative",),
        )
        result = evaluate_pattern_evidence(
            evidence,
            submitted_pattern_id="pattern-alt-1",
            source_dialogue_id="dialogue-a",
            source_turn_id="turn-3",
            source_segment_ids=("segment-3a", "segment-3b"),
        )
        self.assertEqual(result.status, "RECOGNIZED_REVIEWED_ALTERNATIVE")
        self.assertEqual(result.review_status, "REVIEWED")
        self.assertEqual(dict(result.evaluation_status), {
            "Grammar": "Unverified",
            "Naturalness": "Unverified",
            "Context": "Unverified",
            "Meaning": "Unverified",
        })

    def test_ai_only_alternative_mapping_remains_unverified(self):
        evidence = self._evidence(review_status="AI_REVIEWED_RESEARCH_ONLY")
        result = evaluate_pattern_evidence(
            evidence,
            submitted_pattern_id="pattern-alt-1",
            source_dialogue_id="dialogue-a",
            source_turn_id="turn-3",
            source_segment_ids=("segment-3a", "segment-3b"),
        )
        self.assertEqual(result.status, "UNVERIFIED")
        self.assertEqual(result.review_status, "AI_REVIEWED_RESEARCH_ONLY")

    def test_pattern_evidence_requires_exact_pattern_dialogue_turn_and_segment_mapping(self):
        evidence = self._evidence(
            review_status="APPROVED",
            reviewer_id="human-reviewer",
            evidence_refs=("review:1",),
        )
        mismatches = (
            {"submitted_pattern_id": "different-pattern"},
            {"source_dialogue_id": "different-dialogue"},
            {"source_turn_id": "different-turn"},
            {"source_segment_ids": ("segment-3a",)},
        )
        for mismatch in mismatches:
            with self.subTest(mismatch=mismatch):
                args = {
                    "submitted_pattern_id": "pattern-alt-1",
                    "source_dialogue_id": "dialogue-a",
                    "source_turn_id": "turn-3",
                    "source_segment_ids": ("segment-3a", "segment-3b"),
                }
                args.update(mismatch)
                result = evaluate_pattern_evidence(evidence, **args)
                self.assertEqual(result.status, "MISMATCH")
                self.assertTrue(all(
                    status == "Unverified" for _, status in result.evaluation_status
                ))

    def test_primary_pattern_is_not_recognized_as_an_alternative(self):
        evidence = self._evidence(
            relation="primary_draft",
            review_status="APPROVED",
            reviewer_id="human-reviewer",
            evidence_refs=("review:primary",),
        )
        result = evaluate_pattern_evidence(
            evidence,
            submitted_pattern_id="pattern-alt-1",
            source_dialogue_id="dialogue-a",
            source_turn_id="turn-3",
            source_segment_ids=("segment-3a", "segment-3b"),
        )
        self.assertEqual(result.status, "MISMATCH")

    def test_pattern_evidence_defaults_all_four_dimensions_to_unverified(self):
        evidence = self._evidence()
        self.assertEqual(
            dict(evidence.evaluation_status),
            {
                "Grammar": "Unverified",
                "Naturalness": "Unverified",
                "Context": "Unverified",
                "Meaning": "Unverified",
            },
        )

    def test_human_review_requires_reviewer_and_evidence(self):
        with self.assertRaises(ValueError):
            self._evidence(review_status="REVIEWED")
        with self.assertRaises(ValueError):
            self._evidence(
                review_status="APPROVED", reviewer_id="human-reviewer",
            )
        reviewed = self._evidence(
            review_status="APPROVED",
            reviewer_id="human-reviewer",
            evidence_refs=("review:alternative-1",),
        )
        self.assertEqual(reviewed.review_status, "APPROVED")

    def test_ai_research_review_does_not_count_as_human_approval(self):
        evidence = self._evidence(review_status="AI_REVIEWED_RESEARCH_ONLY")
        self.assertEqual(evidence.review_status, "AI_REVIEWED_RESEARCH_ONLY")
        with self.assertRaises(ValueError):
            self._result(
                status="RECOGNIZED_REVIEWED_ALTERNATIVE",
                review_status="AI_REVIEWED_RESEARCH_ONLY",
                reviewer_id="ai-agent",
                evidence_refs=("ai-review:1",),
            )

    def test_recognized_alternative_requires_human_review_and_evidence(self):
        with self.assertRaises(ValueError):
            self._result(
                status="RECOGNIZED_REVIEWED_ALTERNATIVE",
                review_status="AI_REVIEWED_RESEARCH_ONLY",
                reviewer_id="ai-agent",
                evidence_refs=("ai-review:1",),
            )
        for review_status in ("REVIEWED", "APPROVED"):
            result = self._result(
                status="RECOGNIZED_REVIEWED_ALTERNATIVE",
                review_status=review_status,
                reviewer_id="human-reviewer",
                evidence_refs=("review:alternative",),
            )
            self.assertEqual(result.status, "RECOGNIZED_REVIEWED_ALTERNATIVE")
            self.assertTrue(all(status == "Unverified" for _, status in result.evaluation_status))

    def test_reviewed_alternative_never_promotes_linguistic_dimensions(self):
        promoted = (
            ("Grammar", "Good"),
            ("Naturalness", "Unverified"),
            ("Context", "Unverified"),
            ("Meaning", "Unverified"),
        )
        with self.assertRaises(ValueError):
            self._evidence(
                review_status="APPROVED", reviewer_id="human-reviewer",
                evidence_refs=("review:1",), evaluation_status=promoted,
            )
        with self.assertRaises(ValueError):
            self._result(evaluation_status=promoted)

    def test_evidence_requires_exact_unique_segment_ids_and_all_dimensions(self):
        with self.assertRaises(ValueError):
            self._evidence(source_segment_ids=())
        with self.assertRaises(ValueError):
            self._evidence(source_segment_ids=("segment-1", "segment-1"))
        with self.assertRaises(ValueError):
            self._evidence(evaluation_status=(("Grammar", "Unverified"),))

    def test_result_rejects_missing_review_evidence_and_duplicate_segments(self):
        with self.assertRaises(ValueError):
            self._result(evidence_refs=(" ",))
        with self.assertRaises(ValueError):
            self._result(source_segment_ids=("segment-1", "segment-1"))

    def test_whitespace_only_pattern_identity_and_segment_ids_are_rejected(self):
        for field in ("pattern_id", "source_dialogue_id", "source_turn_id", "relation"):
            with self.subTest(model="evidence", field=field):
                with self.assertRaises(ValueError):
                    self._evidence(**{field: "   "})
        with self.assertRaises(ValueError):
            self._evidence(source_segment_ids=("segment-1", "   "))
        for field in ("pattern_id", "dialogue_id", "turn_id"):
            with self.subTest(model="result", field=field):
                with self.assertRaises(ValueError):
                    self._result(**{field: "   "})
        with self.assertRaises(ValueError):
            self._result(source_segment_ids=("   ",))

    def test_whitespace_only_human_reviewer_and_evidence_refs_are_rejected(self):
        for overrides in (
            {"review_status": "APPROVED", "reviewer_id": "   ", "evidence_refs": ("review:1",)},
            {"review_status": "APPROVED", "reviewer_id": "human-reviewer", "evidence_refs": ("   ",)},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):
                    self._evidence(**overrides)
        for overrides in (
            {"review_status": "APPROVED", "reviewer_id": "   ", "evidence_refs": ("review:1",)},
            {"review_status": "APPROVED", "reviewer_id": "human-reviewer", "evidence_refs": ("   ",)},
        ):
            with self.subTest(result=overrides):
                with self.assertRaises(ValueError):
                    self._result(
                        status="RECOGNIZED_REVIEWED_ALTERNATIVE",
                        **overrides,
                    )


if __name__ == "__main__":
    unittest.main()
