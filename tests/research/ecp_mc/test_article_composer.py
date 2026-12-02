"""Short Article assembly, provenance, and 400/401 EGC policy tests."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.article_composer import (
    ArticleCompositionError, ArticleLengthLimitExceeded, compose_short_article,
)
from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.models import ArticleSection
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.paragraph_composer import compose_paragraph
from research.ecp_mc.article.section_composer import compose_section
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import transform_dialogue


def build_pipeline(dialogue_ids):
    selection = load_source_selection(dialogue_ids)
    brief = create_editorial_brief(
        brief_id="3e-article-brief", revision="1",
        topic="三つの会話例",
        purpose="Internal deterministic Dialogue-to-Article transformation research",
        target_audience="Internal ECP-MC researchers",
        target_language="ja", register="plain explanatory style",
        target_level="N5-compatible target; not verified",
        source_selection=selection,
        review_requirements=("PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                             "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE",
                             "LINGUISTIC_REVIEW_REQUIRED"),
    )
    ledger = build_evidence_ledger(selection)
    graph = build_claim_graph(selection, ledger)
    conflicts = analyze_conflicts(selection, graph)
    outline = build_outline(selection, brief, graph, conflicts)
    sections = []
    for outline_section in outline.sections:
        paragraphs = []
        for outline_paragraph in outline_section.paragraphs:
            sentences, records = transform_dialogue(
                outline_section.dialogue_id, selection, brief, ledger, graph, conflicts
            )
            paragraphs.append(compose_paragraph(
                outline_paragraph, sentences, records, selection, brief
            ))
        sections.append(compose_section(outline_section, tuple(paragraphs), selection, brief))
    return selection, brief, outline, tuple(sections)


class ShortArticleComposerTests(unittest.TestCase):
    def setUp(self):
        self.selection, self.brief, self.outline, self.sections = build_pipeline(
            ("MC-D01", "MC-D02", "MC-D03")
        )

    def compose(self, **overrides):
        return compose_short_article(
            overrides.get("outline", self.outline),
            overrides.get("sections", self.sections),
            overrides.get("selection", self.selection),
            overrides.get("brief", self.brief),
        )

    def test_builds_short_article_from_ordered_sections(self):
        article = self.compose()
        self.assertEqual(article.source_dialogue_ids, self.selection.dialogue_ids)
        self.assertEqual(article.section_ids, tuple(row.section_id for row in self.sections))
        self.assertEqual(article.title, self.brief.topic)
        self.assertEqual(article.article_status, "REVIEW_REQUIRED")
        self.assertEqual(article.length_status, "PASS")
        self.assertLessEqual(article.measured_grapheme_clusters, 400)

    def test_body_is_exact_section_title_and_text_assembly(self):
        article = self.compose()
        expected = "\n\n".join(f"{row.title}\n{row.text}" for row in self.sections)
        self.assertEqual(article.body, expected)
        self.assertNotIn(self.article_title_metadata(), article.body)

    def article_title_metadata(self):
        return self.brief.topic

    def test_preserves_complete_hierarchy_and_claim_evidence_lineage(self):
        article = self.compose()
        self.assertTrue(article.paragraph_ids)
        self.assertTrue(article.sentence_ids)
        self.assertTrue(article.transformation_ids)
        self.assertEqual(len(article.claim_ids), len(set(article.claim_ids)))
        self.assertTrue(article.evidence_ids)
        self.assertTrue(article.source_turn_ids)
        self.assertTrue(article.source_segment_ids)
        self.assertTrue(article.participant_knowledge_refs)
        self.assertTrue(article.outline_context_snapshot_refs)
        self.assertTrue(article.canonical_context_snapshot_refs)
        self.assertTrue(article.canonical_context_event_ids)
        provenance = json.loads(article.provenance_json)
        self.assertEqual(tuple(provenance["claim_ids"]), article.claim_ids)
        self.assertEqual(tuple(provenance["participant_knowledge_refs"]), article.participant_knowledge_refs)

    def test_source_and_review_status_are_never_promoted(self):
        article = self.compose()
        self.assertEqual(article.fixture_origin, "AI_GENERATED")
        self.assertEqual(article.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertEqual(article.original_references_status, "UNAVAILABLE_UNVERIFIED")
        self.assertEqual(article.human_review_status, "NOT_PERFORMED")
        self.assertEqual(
            article.linguistic_dimensions,
            (("Grammar", "Unverified"), ("Naturalness", "Unverified"),
             ("Context", "Unverified"), ("Meaning", "Unverified")),
        )

    def test_identical_inputs_produce_identical_article(self):
        self.assertEqual(self.compose(), self.compose())

    def test_wrong_section_order_or_outline_slot_fails_closed(self):
        with self.assertRaises(ArticleCompositionError):
            self.compose(sections=tuple(reversed(self.sections)))
        changed = replace(self.sections[0], outline_section_id="unknown-section")
        with self.assertRaises(ArticleCompositionError):
            self.compose(sections=(changed,) + self.sections[1:])

    def test_editorial_brief_rejects_wrong_length_policy_version(self):
        with self.assertRaises(ValueError):
            replace(self.brief, length_policy_version="2.0")

    def test_exact_400_graphemes_passes(self):
        selection, brief, outline, sections = build_pipeline(("MC-D01",))
        section = replace(sections[0], title="見出し", text="あ" * 396)
        outline = replace(outline, sections=(replace(outline.sections[0], title="見出し"),))
        article = compose_short_article(outline, (section,), selection, brief)
        self.assertEqual(article.measured_grapheme_clusters, 400)
        self.assertEqual(article.length_status, "PASS")

    def test_401_graphemes_fails_and_preserves_unmodified_candidate(self):
        selection, brief, outline, sections = build_pipeline(("MC-D01",))
        section = replace(sections[0], title="見出し", text="あ" * 397)
        outline = replace(outline, sections=(replace(outline.sections[0], title="見出し"),))
        with self.assertRaises(ArticleLengthLimitExceeded) as raised:
            compose_short_article(outline, (section,), selection, brief)
        error = raised.exception
        self.assertEqual(error.error_code, "LENGTH_LIMIT_EXCEEDED")
        self.assertEqual(error.measured_length, 401)
        self.assertEqual(error.maximum_length, 400)
        self.assertEqual(error.counting_unit, "UNICODE_EXTENDED_GRAPHEME_CLUSTER")
        self.assertEqual(error.policy_version, "1.0")
        self.assertEqual(error.candidate.body, "見出し\n" + "あ" * 397)
        self.assertEqual(len(error.candidate.body), 401)
        self.assertEqual(error.candidate.length_status, "LENGTH_LIMIT_EXCEEDED")

    def test_combining_sequence_counts_as_one_grapheme_cluster(self):
        selection, brief, outline, sections = build_pipeline(("MC-D01",))
        section = replace(sections[0], title="見出し", text="か\u3099" + "あ" * 395)
        outline = replace(outline, sections=(replace(outline.sections[0], title="見出し"),))
        article = compose_short_article(outline, (section,), selection, brief)
        self.assertEqual(article.measured_grapheme_clusters, 400)


if __name__ == "__main__":
    unittest.main()
