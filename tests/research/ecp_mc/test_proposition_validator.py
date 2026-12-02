"""Proposition preservation tests for the structured Claim layer."""

import dataclasses
import json
import unittest

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.proposition_validator import validate_propositions
from research.ecp_mc.article.source_selection import load_source_selection


class PropositionValidatorTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.ledger = build_evidence_ledger(self.selection)
        self.graph = build_claim_graph(self.selection, self.ledger)

    def test_all_source_propositions_are_preserved(self):
        report = validate_propositions(self.selection, self.ledger, self.graph)
        self.assertTrue(report.valid, report.issues)
        self.assertEqual(len(report.checked_claim_ids), len(self.graph.claims))
        self.assertEqual(report.issues, ())

    def test_detects_claim_status_promotion(self):
        target = next(row for row in self.graph.claims
                      if row.status_event_id == "meeting-time-1__D01-T03")
        changed = dataclasses.replace(target, status="CONFIRMED")
        graph = dataclasses.replace(
            self.graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row
                         for row in self.graph.claims),
        )
        report = validate_propositions(self.selection, self.ledger, graph)
        self.assertFalse(report.valid)
        self.assertTrue(any("status differs" in issue for issue in report.issues))

    def test_detects_dropped_proposition_attribute(self):
        target = next(row for row in self.graph.claims
                      if row.status_event_id == "meeting-time-1__D01-T03")
        attributes = json.loads(target.attributes_json)
        self.assertIn("time", attributes)
        attributes.pop("time")
        changed = dataclasses.replace(
            target,
            attributes_json=json.dumps(attributes, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        )
        graph = dataclasses.replace(
            self.graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row
                         for row in self.graph.claims),
        )
        report = validate_propositions(self.selection, self.ledger, graph)
        self.assertFalse(report.valid)
        self.assertTrue(any("attributes differs" in issue for issue in report.issues))

    def test_detects_missing_evidence_reference(self):
        target = next(row for row in self.graph.claims
                      if row.status_event_id == "meeting-time-1__D01-T03")
        changed = dataclasses.replace(target, evidence_ids=target.evidence_ids[:-1])
        graph = dataclasses.replace(
            self.graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row
                         for row in self.graph.claims),
        )
        report = validate_propositions(self.selection, self.ledger, graph)
        self.assertFalse(report.valid)
        self.assertTrue(any("Evidence references are incomplete" in issue for issue in report.issues))

    def test_report_is_deterministic(self):
        first = validate_propositions(self.selection, self.ledger, self.graph)
        second = validate_propositions(self.selection, self.ledger, self.graph)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
