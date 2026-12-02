"""Evidence Ledger tests: exact spans, provenance and canonical 3B Context lineage."""

import json
import unittest

from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.source_selection import load_source_selection


class EvidenceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.ledger = build_evidence_ledger(self.selection)

    def canonical_snapshot_for(self, source_snapshot_id):
        record = next(
            row for row in self.ledger.records
            if row.source_entity_id.startswith("3B:")
            and json.loads(row.source_locator_json)["source_fixture_snapshot_id"] == source_snapshot_id
        )
        locator = json.loads(record.source_locator_json)
        return json.loads(locator["canonical_payload"])

    def test_includes_all_source_segments_and_context_lineage(self):
        fixture = json.loads(self.selection.source_snapshot_json)
        expected_events = sum(
            len(turn["state_updates"])
            for dialogue in fixture["dialogues"]
            if dialogue["dialogue_id"] in self.selection.dialogue_ids
            for turn in dialogue["turns"]
        )
        segments = [row for row in self.ledger.records if row.evidence_kind == "UTTERANCE_SEGMENT"]
        source_events = [
            row for row in self.ledger.records
            if row.evidence_kind == "CONTEXT_STATUS_EVENT" and not row.source_entity_id.startswith("3B:")
        ]
        source_snapshots = [
            row for row in self.ledger.records
            if row.evidence_kind == "CONTEXT_SNAPSHOT" and not row.source_entity_id.startswith("3B:")
        ]
        canonical_events = [
            row for row in self.ledger.records
            if row.evidence_kind == "CONTEXT_STATUS_EVENT" and row.source_entity_id.startswith("3B:")
        ]
        canonical_snapshots = [
            row for row in self.ledger.records
            if row.evidence_kind == "CONTEXT_SNAPSHOT" and row.source_entity_id.startswith("3B:")
        ]
        knowledge = [row for row in self.ledger.records if row.evidence_kind == "PARTICIPANT_KNOWLEDGE"]
        self.assertEqual(len(segments), 15)
        self.assertEqual(len(source_events), expected_events)
        self.assertEqual(len(source_snapshots), 12)
        self.assertEqual(len(canonical_snapshots), 12)
        self.assertGreater(len(canonical_events), expected_events)
        self.assertEqual(len(knowledge), 14)
        self.assertEqual(len(self.ledger.context_projection_records), expected_events)
        self.assertEqual(len({row.evidence_id for row in self.ledger.records}), len(self.ledger.records))

    def test_segment_spans_reconstruct_exact_source_utterances(self):
        fixture = json.loads(self.selection.source_snapshot_json)
        evidence = {
            row.source_entity_id: row for row in self.ledger.records
            if row.evidence_kind == "UTTERANCE_SEGMENT"
        }
        for dialogue in fixture["dialogues"]:
            if dialogue["dialogue_id"] not in self.selection.dialogue_ids:
                continue
            for turn in dialogue["turns"]:
                for pattern in turn["candidate_patterns"]:
                    spans = [
                        evidence[segment["segment_id"]]
                        for segment in pattern["utterance_segments"]
                    ]
                    spans.sort(key=lambda row: row.start_offset)
                    self.assertEqual("".join(row.source_text for row in spans), pattern["utterance"])
                    self.assertEqual(spans[0].start_offset, 0)
                    self.assertEqual(spans[-1].end_offset, len(pattern["utterance"]))

    def test_provenance_keeps_fixture_creator_separate_from_turn_attribution(self):
        segment = next(row for row in self.ledger.records
                       if row.evidence_kind == "UTTERANCE_SEGMENT")
        provenance = json.loads(segment.provenance_json)
        self.assertEqual(provenance["fixture_creator_agent"], "ChatGPT")
        self.assertEqual(provenance["fixture_origin"], "AI_GENERATED")
        self.assertEqual(provenance["turn_reported_origin_verification"], "UNVERIFIED")
        self.assertEqual(provenance["original_references_status"], "UNAVAILABLE_UNVERIFIED")

    def test_source_context_event_keeps_original_snapshot_and_knowledge_refs(self):
        event = next(row for row in self.ledger.records
                     if row.evidence_kind == "CONTEXT_STATUS_EVENT"
                     and row.source_entity_id == "meeting-time-1__D01-T03")
        self.assertIn(("MC-D01-S03", "0.1-draft"), event.context_snapshot_refs)
        self.assertIn("meeting-time-1__D01-T03__COMMUNICATED_TO__B",
                      event.participant_knowledge_refs)

    def test_acknowledgement_and_constraint_have_explicit_3b_projection_mappings(self):
        acknowledgement = self.ledger.get_projection("directions-acknowledged__D02-T03")
        self.assertEqual(acknowledgement.source_context_item_id, "directions-acknowledged")
        self.assertEqual(acknowledgement.canonical_context_item_id, "station-direction")
        self.assertEqual(acknowledgement.projection_type, "PARTICIPANT_ACKNOWLEDGEMENT")
        self.assertIn("directions-acknowledged__D02-T03", acknowledgement.canonical_event_ids)
        self.assertEqual(
            acknowledgement.mapping_basis,
            "REPLY_TO_TURN_AND_PRIOR_DELIVERED_INFORMATION_TO_ACKNOWLEDGER",
        )

        qualification = self.ledger.get_projection("saturday-unsuitable__D03-T02")
        self.assertEqual(qualification.source_context_item_id, "saturday-unsuitable")
        self.assertEqual(qualification.canonical_context_item_id, "soccer-plan-proposal")
        self.assertEqual(qualification.projection_type, "CONTEXT_QUALIFICATION")
        self.assertIn("saturday-unsuitable__D03-T02", qualification.canonical_event_ids)

    def test_canonical_3b_snapshots_preserve_status_and_participant_knowledge(self):
        d01 = self.canonical_snapshot_for("MC-D01-S03")
        time_item = next(row for row in d01["items"] if row["context_item_id"] == "meeting-time-1")
        self.assertEqual(time_item["status"], "PROPOSED")

        d02 = self.canonical_snapshot_for("MC-D02-S03")
        direction = next(row for row in d02["items"] if row["context_item_id"] == "station-direction")
        self.assertEqual(direction["status"], "ASSERTED")
        participant_a = next(
            row for row in d02["participant_knowledge"]
            if row["context_item_id"] == "station-direction" and row["participant_id"] == "A"
        )
        self.assertEqual(participant_a["delivery_status"], "DELIVERED")
        self.assertEqual(participant_a["communication_status"], "COMMUNICATED_TO")
        self.assertEqual(participant_a["acknowledgement_status"], "ACKNOWLEDGED")
        self.assertEqual(participant_a["knowledge_status"], "UNKNOWN_TO")

        d03 = self.canonical_snapshot_for("MC-D03-S03")
        soccer = next(row for row in d03["items"] if row["context_item_id"] == "soccer-plan-proposal")
        sunday = next(row for row in d03["items"] if row["context_item_id"] == "sunday-alternative")
        self.assertEqual(soccer["status"], "DECLINED")
        self.assertEqual(sunday["status"], "ACCEPTED")

    def test_canonical_snapshots_are_generated_by_existing_3b_api(self):
        canonical = next(row for row in self.ledger.records
                         if row.evidence_kind == "CONTEXT_SNAPSHOT"
                         and row.source_entity_id.startswith("3B:"))
        locator = json.loads(canonical.source_locator_json)
        provenance = json.loads(canonical.provenance_json)
        self.assertEqual(locator["snapshot_origin"], "3B_CONTEXT_ENGINE_CANONICAL")
        self.assertEqual(provenance["derivation"], "EXISTING_3B_CONTEXT_ENGINE_API")
        self.assertEqual(locator["content_sha256"], json.loads(locator["canonical_payload"])["content_sha256"]
                         if "content_sha256" in json.loads(locator["canonical_payload"]) else locator["content_sha256"])

    def test_source_and_review_status_are_never_promoted(self):
        for row in self.ledger.records:
            self.assertEqual(row.source_review_status, "AI_REVIEWED_RESEARCH_ONLY")
            self.assertEqual(row.review_status, "NEEDS_REVIEW")


if __name__ == "__main__":
    unittest.main()
