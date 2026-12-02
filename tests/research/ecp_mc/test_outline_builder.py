"""Tests for deterministic outlines and independent-Dialogue boundaries."""

import dataclasses
import unittest
from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.models import ConflictFinding
from research.ecp_mc.article.outline_builder import OutlineBuildError, build_outline
from research.ecp_mc.article.source_selection import load_source_selection


class OutlineBuilderTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.graph = build_claim_graph(self.selection, build_evidence_ledger(self.selection))
        self.conflicts = analyze_conflicts(self.selection, self.graph)
        self.brief = create_editorial_brief(
            brief_id="ECP-3E-OUTLINE-BRIEF", revision="r1",
            topic="Three independent dialogue examples",
            purpose="Internal deterministic transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja", register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=("TRACEABILITY", "PROPOSITION_PRESERVATION",
                                 "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE"),
        )

    def test_builds_one_section_per_explicit_dialogue(self):
        outline = build_outline(self.selection, self.brief, self.graph, self.conflicts)
        self.assertEqual(tuple(row.dialogue_id for row in outline.sections),
                         ("MC-D01", "MC-D02", "MC-D03"))
        self.assertEqual(outline.source_dialogue_ids, self.selection.dialogue_ids)
        self.assertFalse(outline.cross_dialogue_synthesis)
        self.assertEqual(outline.context_bridge_refs, ())

    def test_each_section_contains_only_its_own_dialogue_claims(self):
        outline = build_outline(self.selection, self.brief, self.graph, self.conflicts)
        claims = {row.claim_id: row for row in self.graph.claims}
        for section in outline.sections:
            paragraph = section.paragraphs[0]
            self.assertEqual(paragraph.dialogue_id, section.dialogue_id)
            self.assertTrue(paragraph.turn_ids)
            self.assertTrue(paragraph.claim_ids)
            self.assertTrue(all(claims[value].dialogue_id == section.dialogue_id
                                for value in paragraph.claim_ids))

    def test_outline_is_deterministic_and_ordered(self):
        first = build_outline(self.selection, self.brief, self.graph, self.conflicts)
        second = build_outline(self.selection, self.brief, self.graph, self.conflicts)
        self.assertEqual(first, second)
        self.assertEqual([row.order_index for row in first.sections], [0, 1, 2])

    def test_outline_rejects_blocking_conflict(self):
        blocked = dataclasses.replace(
            self.conflicts,
            findings=self.conflicts.findings + (
                ConflictFinding(
                    finding_id="BLOCK-01", finding_type="TEST_CONFLICT",
                    dialogue_id="MC-D01", status="CONTESTED",
                    details="test-only blocking conflict", blocks_composition=True,
                ),
            ),
            composition_blocked=True,
        )
        with self.assertRaises(OutlineBuildError):
            build_outline(self.selection, self.brief, self.graph, blocked)


if __name__ == "__main__":
    unittest.main()
