"""Tests for proposal, uncertainty and Context status-chain preservation."""

import dataclasses
import unittest
from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.source_selection import load_source_selection


class ConflictAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.graph = build_claim_graph(self.selection, build_evidence_ledger(self.selection))

    def test_preserves_unconfirmed_time_proposal(self):
        report = analyze_conflicts(self.selection, self.graph)
        finding = next(row for row in report.findings if row.finding_type == "UNCONFIRMED_PROPOSAL")
        self.assertEqual(finding.context_item_id, "meeting-time-1")
        self.assertEqual(finding.status, "UNRESOLVED")
        self.assertFalse(finding.blocks_composition)

    def test_preserves_unverified_route_accuracy(self):
        report = analyze_conflicts(self.selection, self.graph)
        finding = next(row for row in report.findings if row.finding_type == "FACTUAL_ACCURACY_UNVERIFIED")
        self.assertEqual(finding.dialogue_id, "MC-D02")
        self.assertEqual(finding.status, "UNVERIFIED")
        self.assertFalse(finding.blocks_composition)
        self.assertIn("no independent route evidence", finding.details)

    def test_independent_dialogues_are_not_assumed_continuous(self):
        report = analyze_conflicts(self.selection, self.graph)
        finding = next(row for row in report.findings if row.finding_type == "INDEPENDENT_DIALOGUES_NO_BRIDGE")
        self.assertEqual(finding.dialogue_id, "MULTIPLE")
        self.assertFalse(report.composition_blocked)

    def test_claim_status_mismatch_blocks_composition(self):
        target = next(row for row in self.graph.claims if row.status_event_id == "meeting-time-1__D01-T03")
        changed = dataclasses.replace(target, status="CONFIRMED")
        bad_graph = dataclasses.replace(
            self.graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row for row in self.graph.claims),
        )
        report = analyze_conflicts(self.selection, bad_graph)
        self.assertTrue(report.composition_blocked)
        self.assertTrue(any(row.finding_type == "CLAIM_SOURCE_STATUS_MISMATCH" for row in report.findings))

    def test_current_fixture_has_no_blocking_status_chain_errors(self):
        report = analyze_conflicts(self.selection, self.graph)
        self.assertEqual([row for row in report.findings if row.blocks_composition], [])


if __name__ == "__main__":
    unittest.main()
