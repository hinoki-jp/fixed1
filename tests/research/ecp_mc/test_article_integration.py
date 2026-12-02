"""End-to-end 3E acceptance checks using the real approved Pilot Fixture."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.article_composer import ArticleCompositionError, build_article_candidate
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.proposition_validator import validate_propositions
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import UnsupportedTransformationError, transform_dialogue


def _brief(selection, *, target_language="ja"):
    return create_editorial_brief(
        brief_id="3e-integration-brief", revision="1",
        topic="三つの会話例",
        purpose="Internal deterministic Dialogue-to-Article transformation research",
        target_audience="Internal ECP-MC researchers",
        target_language=target_language,
        register="plain explanatory style",
        target_level="N5-compatible target; not verified",
        source_selection=selection,
        review_requirements=(
            "PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
            "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE", "LINGUISTIC_REVIEW_REQUIRED",
        ),
    )


class ArticleIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = _brief(self.selection)
        self.bundle = build_article_candidate(self.selection, self.brief)

    def test_real_pipeline_produces_sentence_paragraph_section_and_short_article(self):
        self.assertEqual(len(self.bundle.sentences), 10)
        self.assertEqual(len(self.bundle.transformations), 10)
        self.assertEqual(
            {row.transformation_type for row in self.bundle.sentences},
            {"DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"},
        )
        self.assertEqual(len(self.bundle.paragraphs), 3)
        self.assertEqual(len(self.bundle.sections), 3)
        self.assertEqual(self.bundle.article.source_dialogue_ids, self.selection.dialogue_ids)
        self.assertEqual(self.bundle.article.section_ids, tuple(row.section_id for row in self.bundle.sections))
        self.assertTrue(self.bundle.proposition_report.valid)
        self.assertTrue(self.bundle.traceability_report.valid, self.bundle.traceability_report.issues)
        self.assertEqual(self.bundle.review_report.structural_status, "PASS")
        self.assertEqual(self.bundle.review_report.editorial_status, "REVIEW_REQUIRED")
        self.assertLessEqual(self.bundle.article.measured_grapheme_clusters, 400)

    def test_mc26_and_mc27_claim_evidence_and_context_lineage_survive_full_composition(self):
        article = self.bundle.article
        self.assertEqual(set(article.claim_ids), {row.claim_id for row in self.bundle.claim_graph.claims})
        for claim_id in article.claim_ids:
            claim = next(row for row in self.bundle.claim_graph.claims if row.claim_id == claim_id)
            self.assertTrue(claim.evidence_ids)
            for evidence_id in claim.evidence_ids:
                self.bundle.ledger.get(evidence_id)
        self.assertTrue(article.outline_context_snapshot_refs)
        self.assertTrue(article.canonical_context_snapshot_refs)
        self.assertTrue(article.canonical_context_event_ids)
        self.assertTrue(article.participant_knowledge_refs)
        self.assertTrue(self.bundle.dependency_graph.source_node_ids)

    def test_mc28_no_unsupported_or_inferred_claim_is_emitted(self):
        self.assertTrue(all(not row.inference_used for row in self.bundle.transformations))
        self.assertTrue(all(not row.is_inference for row in self.bundle.claim_graph.claims))
        self.assertNotIn("INFERENCE", {row.transformation_type for row in self.bundle.transformations})
        self.assertTrue(self.bundle.proposition_report.valid)

        target = next(row for row in self.bundle.claim_graph.claims if row.context_item_id == "meeting-time-1")
        with self.assertRaises(ValueError):
            replace(target, is_inference=True)
        promoted = replace(target, status="CONFIRMED")
        bad_graph = replace(
            self.bundle.claim_graph,
            claims=tuple(promoted if row.claim_id == target.claim_id else row
                         for row in self.bundle.claim_graph.claims),
        )
        invalid = validate_propositions(self.selection, self.bundle.ledger, bad_graph)
        self.assertFalse(invalid.valid)
        self.assertTrue(any("status differs" in issue.lower() for issue in invalid.issues))

    def test_mc35_independent_dialogues_remain_separate_sections_without_bridge(self):
        self.assertEqual(
            tuple(row.dialogue_id for row in self.bundle.sections),
            self.selection.dialogue_ids,
        )
        self.assertEqual(self.bundle.article.context_bridge_refs, ())
        self.assertFalse(self.bundle.article.cross_dialogue_synthesis)
        self.assertEqual(len({row.dialogue_id for row in self.bundle.paragraphs}), 3)

    def test_mc36_proposed_time_is_not_written_as_confirmed(self):
        claim = next(row for row in self.bundle.claim_graph.claims
                     if row.context_item_id == "meeting-time-1")
        self.assertEqual(claim.status, "PROPOSED")
        self.assertIn("時間はまだ確定していません", self.bundle.article.body)
        self.assertNotIn("午前10時に決まりました", self.bundle.article.body)

    def test_mc37_blocking_claim_conflict_prevents_sentence_transformation(self):
        target = next(row for row in self.bundle.claim_graph.claims
                      if row.context_item_id == "meeting-time-1")
        changed = replace(target, status="CONFIRMED")
        bad_graph = replace(
            self.bundle.claim_graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row
                         for row in self.bundle.claim_graph.claims),
        )
        bad_conflicts = analyze_conflicts(self.selection, bad_graph)
        self.assertTrue(bad_conflicts.composition_blocked)
        mismatch = next(row for row in bad_conflicts.findings
                        if row.finding_type == "CLAIM_SOURCE_STATUS_MISMATCH")
        self.assertEqual(mismatch.status, "CONTESTED")
        self.assertTrue(mismatch.blocks_composition)
        with self.assertRaises(UnsupportedTransformationError):
            transform_dialogue(
                "MC-D01", self.selection, self.brief, self.bundle.ledger,
                bad_graph, bad_conflicts,
            )

    def test_mc39_language_target_and_linguistic_review_are_not_factual_approval(self):
        self.assertEqual(self.bundle.brief.target_language, "ja")
        self.assertEqual(self.bundle.brief.target_level, "N5-compatible target; not verified")
        self.assertEqual(self.bundle.brief.register, "plain explanatory style")
        self.assertEqual(self.bundle.article.article_status, "REVIEW_REQUIRED")
        self.assertEqual(self.bundle.article.human_review_status, "NOT_PERFORMED")
        self.assertEqual(
            self.bundle.article.linguistic_dimensions,
            (("Grammar", "Unverified"), ("Naturalness", "Unverified"),
             ("Context", "Unverified"), ("Meaning", "Unverified")),
        )
        with self.assertRaises(UnsupportedTransformationError):
            build_article_candidate(self.selection, _brief(self.selection, target_language="en"))

    def test_article_body_is_composed_from_templates_not_raw_transcript_concatenation(self):
        fixture = json.loads(self.selection.source_snapshot_json)
        raw_utterances = [
            pattern["utterance"]
            for dialogue in fixture["dialogues"]
            if dialogue["dialogue_id"] in self.selection.dialogue_ids
            for turn in dialogue["turns"]
            for pattern in turn["candidate_patterns"]
        ]
        raw_transcript = "".join(raw_utterances)
        self.assertNotEqual(self.bundle.article.body, raw_transcript)
        self.assertTrue(all(row.template_id for row in self.bundle.sentences))
        self.assertEqual(
            {row.transformation_type for row in self.bundle.sentences},
            {"DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"},
        )

    def test_no_scalar_confidence_and_no_source_or_review_status_promotion(self):
        article = self.bundle.article
        self.assertNotIn("confidence", article.provenance_json.lower())
        self.assertEqual(article.fixture_origin, "AI_GENERATED")
        self.assertEqual(article.original_references_status, "UNAVAILABLE_UNVERIFIED")
        self.assertEqual(article.eligibility_status, "ACCEPTED_BY_PROJECT_OWNER")
        self.assertEqual(article.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertEqual(article.fixture_review_status, "AI_REVIEWED_RESEARCH_ONLY")
        self.assertEqual(article.human_review_status, "NOT_PERFORMED")

    def test_complete_pipeline_is_deterministic_for_identical_inputs(self):
        self.assertEqual(self.bundle, build_article_candidate(self.selection, self.brief))

    def test_source_fixture_snapshot_is_unchanged_by_composition(self):
        before = self.selection.source_snapshot_json
        build_article_candidate(self.selection, self.brief)
        self.assertEqual(self.selection.source_snapshot_json, before)


if __name__ == "__main__":
    unittest.main()
