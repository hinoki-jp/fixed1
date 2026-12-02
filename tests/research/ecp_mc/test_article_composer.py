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



# Paragraph composition acceptance tests (same allowlisted test module).

"""Tests for provenance-preserving deterministic Paragraph composition."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.article_composer import ParagraphCompositionError, compose_paragraph
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import transform_dialogue


class ParagraphComposerTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = create_editorial_brief(
            brief_id="3e-paragraph-brief", revision="1",
            topic="三つの会話例",
            purpose="Internal deterministic Dialogue-to-Article transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja", register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=("PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                                 "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE"),
        )
        self.ledger = build_evidence_ledger(self.selection)
        self.graph = build_claim_graph(self.selection, self.ledger)
        self.conflicts = analyze_conflicts(self.selection, self.graph)
        self.outline = build_outline(self.selection, self.brief, self.graph, self.conflicts)

    def compose(self, dialogue_id, **overrides):
        section = next(row for row in self.outline.sections if row.dialogue_id == dialogue_id)
        slot = section.paragraphs[0]
        sentences, records = transform_dialogue(
            dialogue_id, self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        return compose_paragraph(
            overrides.get("slot", slot),
            overrides.get("sentences", sentences),
            overrides.get("records", records),
            overrides.get("selection", self.selection),
            overrides.get("brief", self.brief),
        )

    def test_builds_one_paragraph_per_dialogue_without_cross_dialogue_merging(self):
        paragraphs = [self.compose(dialogue_id) for dialogue_id in self.selection.dialogue_ids]
        self.assertEqual([row.dialogue_id for row in paragraphs], list(self.selection.dialogue_ids))
        self.assertEqual(len({row.paragraph_id for row in paragraphs}), 3)
        self.assertEqual([row.editorial_status for row in paragraphs], ["NEEDS_REVIEW"] * 3)

    def test_paragraph_text_is_exact_ordered_sentence_concatenation(self):
        paragraph = self.compose("MC-D01")
        sentences, _ = transform_dialogue(
            "MC-D01", self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        self.assertEqual(paragraph.text, "".join(row.text for row in sentences))
        self.assertEqual(paragraph.sentence_ids, tuple(row.sentence_id for row in sentences))

    def test_every_outline_claim_is_preserved_once_and_in_order(self):
        paragraph = self.compose("MC-D02")
        slot = self.outline.sections[1].paragraphs[0]
        self.assertEqual(paragraph.claim_ids, slot.claim_ids)
        self.assertEqual(len(paragraph.claim_ids), len(set(paragraph.claim_ids)))

    def test_paragraph_retains_both_outline_and_canonical_context_lineage(self):
        paragraph = self.compose("MC-D03")
        self.assertTrue(paragraph.outline_context_snapshot_refs)
        self.assertTrue(paragraph.canonical_context_snapshot_refs)
        self.assertTrue(paragraph.canonical_context_event_ids)
        self.assertTrue(paragraph.participant_knowledge_refs)
        self.assertTrue(paragraph.source_turn_ids)
        self.assertTrue(paragraph.source_segment_ids)
        provenance = json.loads(paragraph.provenance_json)
        self.assertEqual(provenance["source_revision"], self.selection.source_revision)
        self.assertEqual(tuple(provenance["claim_ids"]), paragraph.claim_ids)
        self.assertEqual(provenance["editorial_status"], "NEEDS_REVIEW")

    def test_independent_dialogue_sentences_cannot_be_mixed(self):
        section1 = self.outline.sections[0].paragraphs[0]
        sentences2, records2 = transform_dialogue(
            "MC-D02", self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        with self.assertRaises(ParagraphCompositionError):
            compose_paragraph(section1, sentences2, records2, self.selection, self.brief)

    def test_missing_or_reordered_claim_slots_fail_closed(self):
        section = self.outline.sections[0].paragraphs[0]
        sentences, records = transform_dialogue(
            "MC-D01", self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        with self.assertRaises(ParagraphCompositionError):
            compose_paragraph(section, sentences[:-1], records[:-1], self.selection, self.brief)
        reversed_sentences = tuple(reversed(sentences))
        reversed_records = tuple(reversed(records))
        with self.assertRaises(ParagraphCompositionError):
            compose_paragraph(section, reversed_sentences, reversed_records, self.selection, self.brief)

    def test_source_revision_mismatch_fails_closed(self):
        section = self.outline.sections[0].paragraphs[0]
        sentences, records = transform_dialogue(
            "MC-D01", self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        changed = replace(sentences[0], source_revision="git-blob:" + "0" * 40)
        with self.assertRaises(ParagraphCompositionError):
            compose_paragraph(section, (changed,) + sentences[1:], records, self.selection, self.brief)

    def test_transformation_lineage_mismatch_fails_closed(self):
        section = self.outline.sections[0].paragraphs[0]
        sentences, records = transform_dialogue(
            "MC-D01", self.selection, self.brief, self.ledger, self.graph, self.conflicts
        )
        changed = replace(records[0], brief_revision="different-revision")
        with self.assertRaises(ParagraphCompositionError):
            compose_paragraph(section, sentences, (changed,) + records[1:], self.selection, self.brief)

    def test_identical_inputs_produce_identical_paragraph(self):
        self.assertEqual(self.compose("MC-D03"), self.compose("MC-D03"))



# Section composition acceptance tests (same allowlisted test module).

"""Tests for ordered Section composition and independent-Dialogue boundaries."""

import unittest
from dataclasses import replace

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.article_composer import compose_paragraph
from research.ecp_mc.article.article_composer import SectionCompositionError, compose_section
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import transform_dialogue


class SectionComposerTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = create_editorial_brief(
            brief_id="3e-section-brief", revision="1",
            topic="三つの会話例",
            purpose="Internal deterministic Dialogue-to-Article transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja", register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=("PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                                 "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE"),
        )
        self.ledger = build_evidence_ledger(self.selection)
        self.graph = build_claim_graph(self.selection, self.ledger)
        self.conflicts = analyze_conflicts(self.selection, self.graph)
        self.outline = build_outline(self.selection, self.brief, self.graph, self.conflicts)

    def paragraphs_for(self, dialogue_id):
        outline_section = next(row for row in self.outline.sections if row.dialogue_id == dialogue_id)
        result = []
        for outline_paragraph in outline_section.paragraphs:
            sentences, records = transform_dialogue(
                dialogue_id, self.selection, self.brief, self.ledger, self.graph, self.conflicts
            )
            result.append(compose_paragraph(
                outline_paragraph, sentences, records, self.selection, self.brief
            ))
        return tuple(result)

    def compose(self, dialogue_id, **overrides):
        outline_section = next(row for row in self.outline.sections if row.dialogue_id == dialogue_id)
        return compose_section(
            overrides.get("outline", outline_section),
            overrides.get("paragraphs", self.paragraphs_for(dialogue_id)),
            overrides.get("selection", self.selection),
            overrides.get("brief", self.brief),
        )

    def test_builds_one_ordered_section_per_selected_dialogue(self):
        sections = [self.compose(dialogue_id) for dialogue_id in self.selection.dialogue_ids]
        self.assertEqual([row.dialogue_id for row in sections], list(self.selection.dialogue_ids))
        self.assertEqual([row.order_index for row in sections], [0, 1, 2])
        self.assertEqual(len({row.section_id for row in sections}), 3)

    def test_section_preserves_outline_title_and_paragraph_text(self):
        section = self.compose("MC-D01")
        outline = self.outline.sections[0]
        paragraph = self.paragraphs_for("MC-D01")[0]
        self.assertEqual(section.title, outline.title)
        self.assertEqual(section.text, paragraph.text)
        self.assertEqual(section.paragraph_ids, (paragraph.paragraph_id,))

    def test_section_keeps_claim_evidence_and_context_lineage(self):
        section = self.compose("MC-D02")
        self.assertTrue(section.sentence_ids)
        self.assertTrue(section.transformation_ids)
        self.assertTrue(section.claim_ids)
        self.assertTrue(section.evidence_ids)
        self.assertTrue(section.source_turn_ids)
        self.assertTrue(section.source_segment_ids)
        self.assertTrue(section.outline_context_snapshot_refs)
        self.assertTrue(section.canonical_context_snapshot_refs)
        self.assertTrue(section.canonical_context_event_ids)
        self.assertTrue(section.participant_knowledge_refs)
        self.assertEqual(section.editorial_status, "NEEDS_REVIEW")

    def test_independent_dialogues_cannot_be_combined(self):
        paragraph = self.paragraphs_for("MC-D02")[0]
        outline = self.outline.sections[0]
        with self.assertRaises(SectionCompositionError):
            compose_section(outline, (paragraph,), self.selection, self.brief)

    def test_wrong_paragraph_count_or_slot_fails_closed(self):
        outline = self.outline.sections[0]
        paragraphs = self.paragraphs_for("MC-D01")
        with self.assertRaises(SectionCompositionError):
            compose_section(outline, paragraphs + paragraphs, self.selection, self.brief)
        changed = replace(paragraphs[0], outline_paragraph_id="unknown-outline-slot")
        with self.assertRaises(SectionCompositionError):
            compose_section(outline, (changed,), self.selection, self.brief)

    def test_paragraph_from_different_source_revision_fails_closed(self):
        outline = self.outline.sections[0]
        paragraphs = self.paragraphs_for("MC-D01")
        changed = replace(paragraphs[0], source_revision="different-revision")
        with self.assertRaises(SectionCompositionError):
            compose_section(outline, (changed,), self.selection, self.brief)

    def test_section_output_is_deterministic(self):
        self.assertEqual(self.compose("MC-D03"), self.compose("MC-D03"))



if __name__ == "__main__":
    unittest.main()
