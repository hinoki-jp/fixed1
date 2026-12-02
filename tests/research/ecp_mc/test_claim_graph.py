"""Claim graph tests for status, evidence relations and canonical 3B projection."""

import json
import unittest

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.source_selection import load_source_selection


class ClaimGraphTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.ledger = build_evidence_ledger(self.selection)
        self.graph = build_claim_graph(self.selection, self.ledger)

    def by_event(self, event_id):
        return next(row for row in self.graph.claims if row.status_event_id == event_id)

    def test_extracts_all_explicit_context_state_updates(self):
        fixture = json.loads(self.selection.source_snapshot_json)
        expected = sum(
            len(turn["state_updates"])
            for dialogue in fixture["dialogues"]
            if dialogue["dialogue_id"] in self.selection.dialogue_ids
            for turn in dialogue["turns"]
        )
        self.assertEqual(len(self.graph.claims), expected)

    def test_proposal_remains_proposed_not_confirmed(self):
        claim = self.by_event("meeting-time-1__D01-T03")
        self.assertEqual(claim.status, "PROPOSED")
        self.assertFalse(claim.is_inference)
        self.assertEqual(claim.editorial_status, "NEEDS_REVIEW")
        self.assertIn("MC-D01-S03", {row[0] for row in claim.context_snapshot_refs})
        self.assertEqual(claim.canonical_context_item_id, "meeting-time-1")

    def test_acceptance_and_decline_are_separate_status_events(self):
        accepted = self.by_event("plan-proposal-1__D01-T02")
        declined = self.by_event("soccer-plan-proposal__D03-T02")
        sunday = self.by_event("sunday-alternative__D03-T03")
        self.assertEqual(accepted.status, "ACCEPTED")
        self.assertEqual(declined.status, "DECLINED")
        self.assertEqual(sunday.status, "ACCEPTED")

    def test_acknowledgement_maps_to_prior_information_item(self):
        claim = self.by_event("directions-acknowledged__D02-T03")
        self.assertEqual(claim.context_item_id, "directions-acknowledged")
        self.assertEqual(claim.canonical_context_item_id, "station-direction")
        self.assertEqual(claim.context_projection_type, "PARTICIPANT_ACKNOWLEDGEMENT")
        self.assertIn("directions-acknowledged__D02-T03", claim.canonical_context_event_ids)

    def test_constraint_maps_to_proposal_qualification(self):
        claim = self.by_event("saturday-unsuitable__D03-T02")
        self.assertEqual(claim.context_item_id, "saturday-unsuitable")
        self.assertEqual(claim.canonical_context_item_id, "soccer-plan-proposal")
        self.assertEqual(claim.context_projection_type, "CONTEXT_QUALIFICATION")
        self.assertIn("saturday-unsuitable__D03-T02", claim.canonical_context_event_ids)

    def test_claims_keep_participant_knowledge_refs(self):
        claim = self.by_event("meeting-time-1__D01-T03")
        self.assertIn("meeting-time-1__D01-T03__COMMUNICATED_TO__B",
                      claim.participant_knowledge_refs)

    def test_every_claim_has_source_and_canonical_evidence_relations(self):
        relation_pairs = {(row.claim_id, row.evidence_id) for row in self.graph.relations}
        for claim in self.graph.claims:
            self.assertTrue(claim.evidence_ids)
            self.assertEqual(len(claim.canonical_context_snapshot_refs), 2)
            self.assertTrue(claim.canonical_context_event_ids)
            for evidence_id in claim.evidence_ids:
                self.assertIn((claim.claim_id, evidence_id), relation_pairs)
        self.assertTrue(any(row.relation == "QUALIFIES" for row in self.graph.relations))
        self.assertTrue(any(row.relation == "SUPPORTS" for row in self.graph.relations))
        self.assertTrue(any(row.relation == "CONTEXTUALIZES" for row in self.graph.relations))

    def test_no_claim_or_linguistic_status_is_promoted(self):
        for claim in self.graph.claims:
            self.assertEqual(claim.editorial_status, "NEEDS_REVIEW")
            self.assertFalse(claim.is_inference)
            self.assertNotEqual(claim.transformation_type, "INFERENCE")


if __name__ == "__main__":
    unittest.main()
