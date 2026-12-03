"""End-to-end 3E acceptance checks using approved Pilot and MRMP sources."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.article_composer import ArticleCompositionError, build_article_candidate
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.proposition_validator import validate_propositions
from research.ecp_mc.article.source_selection import (
    SourceSelectionError,
    load_mrmp_source_selection,
    load_source_selection,
)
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

    def test_mrmp_is_an_approved_article_source_and_runs_through_real_3e_pipeline(self):
        selection = load_mrmp_source_selection(
            ("B10901",),
            {"B10901": (7, 8, 9, 10, 11, 12, 13, 14, 15)},
        )
        brief = create_editorial_brief(
            brief_id="mrmp-b10901-article-brief",
            revision="1",
            topic="B10901に記録された父親の呼称",
            purpose="Internal deterministic Article composition from pinned MRMP source utterances",
            target_audience="Internal ECP-MC researchers",
            target_language="ja",
            register="plain explanatory style",
            target_level=None,
            source_selection=selection,
            review_requirements=(
                "PROPOSITION_PRESERVATION",
                "TRACEABILITY_REQUIRED",
                "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE",
                "LINGUISTIC_REVIEW_REQUIRED",
            ),
        )
        bundle = build_article_candidate(selection, brief)

        self.assertEqual(selection.fixture_origin, "EXTERNAL_CORPUS")
        self.assertEqual(selection.fixture_creator_agent, "MRMP")
        self.assertEqual(selection.eligibility_status, "APPROVED_BY_PROJECT_OWNER_FOR_INTERNAL_ARTICLE_COMPOSITION")
        self.assertEqual(selection.usage_scope, "INTERNAL_ARTICLE_COMPOSITION")
        self.assertEqual(selection.fixture_review_status, "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION")
        self.assertTrue(all(
            row.verification_status == "PINNED_SOURCE_RECORD"
            for row in selection.source_attributions
        ))
        self.assertEqual(selection.human_review_status, "NOT_PERFORMED")
        self.assertTrue(all(
            revision.startswith("mrmp:e6e39cb896df88781c7a2e0451226a527c5f1e2e:")
            for _turn_id, revision in selection.turn_revisions
        ))
        self.assertEqual(dict(selection.linguistic_dimensions), {
            "Grammar": "Unverified",
            "Naturalness": "Unverified",
            "Context": "Unverified",
            "Meaning": "Unverified",
        })
        self.assertEqual(len(bundle.sentences), 9)
        self.assertEqual(len(bundle.transformations), 9)
        self.assertTrue(bundle.proposition_report.valid)
        self.assertTrue(bundle.traceability_report.valid, bundle.traceability_report.issues)
        self.assertEqual(bundle.review_report.structural_status, "PASS")
        self.assertEqual(bundle.review_report.editorial_status, "REVIEW_REQUIRED")
        self.assertEqual(bundle.article.article_status, "REVIEW_REQUIRED")
        self.assertLessEqual(bundle.article.measured_grapheme_clusters, 400)

        body = bundle.article.body
        self.assertIn("父には叩きつける予定です", body)
        self.assertIn("お父さんかわいそう・・・", body)
        self.assertIn("てばさきは", body)
        self.assertIn("えのきは", body)
        self.assertNotIn("同一人物", body)

        article_provenance = json.loads(bundle.article.provenance_json)
        self.assertEqual(article_provenance["source_corpus"]["abbreviation"], "MRMP")
        self.assertEqual(article_provenance["source_corpus"]["revision"]["git_commit"],
                         "e6e39cb896df88781c7a2e0451226a527c5f1e2e")
        self.assertEqual(article_provenance["source_corpus"]["license"]["identifier"], "CC BY-SA 4.0")
        self.assertIn("approved MRMP", article_provenance["source_approval"]["owner_authorization"])
        self.assertEqual(
            article_provenance["source_metadata_records"]["source_git_blob_sha"],
            "1f0e8e8425f995192e2150f8aa5686629c19fbb5",
        )
        self.assertEqual(
            article_provenance["source_metadata_records"]["records"]["えのき"]["pair_information"]["pair_interlocutor_id"],
            "てばさき",
        )
        self.assertEqual(bundle.article.human_review_status, "NOT_PERFORMED")
        self.assertEqual(bundle.article.linguistic_dimensions, selection.linguistic_dimensions)

        utterance_evidence = [
            row for row in bundle.ledger.records
            if row.evidence_kind == "UTTERANCE_SEGMENT"
        ]
        self.assertEqual(len(utterance_evidence), 9)
        for evidence in utterance_evidence:
            provenance = json.loads(evidence.provenance_json)
            locator = json.loads(evidence.source_locator_json)
            self.assertEqual(provenance["source_license"], "CC BY-SA 4.0")
            self.assertEqual(provenance["source_corpus_revision"],
                             "e6e39cb896df88781c7a2e0451226a527c5f1e2e")
            self.assertTrue(locator["upstream_source_path"].endswith("B10901.json"))
            self.assertEqual(locator["upstream_source_git_blob_sha"],
                             "dd5a3de07adc517202ed28eba7bf4ddf36ea01d1")
            self.assertTrue(locator["turn_revision"].startswith(
                "mrmp:e6e39cb896df88781c7a2e0451226a527c5f1e2e:"
            ))

    def test_mrmp_source_requires_explicit_dialogue_and_utterance_scope(self):
        with self.assertRaises(SourceSelectionError):
            load_mrmp_source_selection((), {})
        with self.assertRaises(SourceSelectionError):
            load_mrmp_source_selection(("B10901",), {})
        with self.assertRaises(SourceSelectionError):
            load_mrmp_source_selection(("B10901",), {"B10901": (13, 9)})
        with self.assertRaises(SourceSelectionError):
            load_mrmp_source_selection(("B10501",), {"B10501": ()})


if __name__ == "__main__":
    unittest.main()
