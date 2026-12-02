"""Tests for ordered Section composition and independent-Dialogue boundaries."""

import unittest
from dataclasses import replace

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.paragraph_composer import compose_paragraph
from research.ecp_mc.article.section_composer import SectionCompositionError, compose_section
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
