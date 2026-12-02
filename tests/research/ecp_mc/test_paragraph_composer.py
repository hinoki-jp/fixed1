"""Tests for provenance-preserving deterministic Paragraph composition."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.paragraph_composer import ParagraphCompositionError, compose_paragraph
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


if __name__ == "__main__":
    unittest.main()
