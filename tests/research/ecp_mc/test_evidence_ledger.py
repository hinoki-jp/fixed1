"""Evidence Ledger tests: exact spans, provenance and Context lineage."""

import json
import unittest

from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.source_selection import load_source_selection


class EvidenceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.ledger = build_evidence_ledger(self.selection)

    def test_includes_all_source_segments_and_context_lineage(self):
        segments = [row for row in self.ledger.records if row.evidence_kind == "UTTERANCE_SEGMENT"]
        events = [row for row in self.ledger.records if row.evidence_kind == "CONTEXT_STATUS_EVENT"]
        snapshots = [row for row in self.ledger.records if row.evidence_kind == "CONTEXT_SNAPSHOT"]
        knowledge = [row for row in self.ledger.records if row.evidence_kind == "PARTICIPANT_KNOWLEDGE"]
        self.assertEqual(len(segments), 15)
        self.assertEqual(len(snapshots), 12)
        self.assertEqual(len(knowledge), 14)
        self.assertGreaterEqual(len(events), 12)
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

    def test_context_event_links_snapshots_and_participant_knowledge(self):
        event = next(row for row in self.ledger.records
                     if row.evidence_kind == "CONTEXT_STATUS_EVENT"
                     and row.source_entity_id == "meeting-time-1__D01-T03")
        self.assertIn(("MC-D01-S03", "0.1-draft"), event.context_snapshot_refs)
        self.assertIn("meeting-time-1__D01-T03__COMMUNICATED_TO__B",
                      event.participant_knowledge_refs)

    def test_source_and_review_status_are_never_promoted(self):
        for row in self.ledger.records:
            self.assertEqual(row.source_review_status, "AI_REVIEWED_RESEARCH_ONLY")
            self.assertEqual(row.review_status, "NEEDS_REVIEW")


if __name__ == "__main__":
    unittest.main()
