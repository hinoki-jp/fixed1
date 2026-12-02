"""Finite-template transformation tests and fail-closed slot validation."""

import json
import unittest
from dataclasses import replace

from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import (
    TEMPLATE_VERSION, UnsupportedTransformationError, transform_dialogue,
)


class TransformationTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = create_editorial_brief(
            brief_id="3e-pilot-brief",
            revision="1",
            topic="三つの会話例",
            purpose="Internal deterministic Dialogue-to-Article transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja",
            register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=(
                "PROPOSITION_PRESERVATION",
                "TRACEABILITY_REQUIRED",
                "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE",
                "LINGUISTIC_REVIEW_REQUIRED",
            ),
        )
        self.ledger = build_evidence_ledger(self.selection)
        self.graph = build_claim_graph(self.selection, self.ledger)
        self.conflicts = analyze_conflicts(self.selection, self.graph)

    def transform(self, dialogue_id, **kwargs):
        return transform_dialogue(
            dialogue_id, self.selection, kwargs.get("brief", self.brief),
            self.ledger, kwargs.get("graph", self.graph),
            kwargs.get("conflicts", self.conflicts),
        )

    def test_template_version_is_explicit_and_finite(self):
        self.assertEqual(self.brief.template_version, TEMPLATE_VERSION)
        self.assertEqual(self.brief.inference_policy, "DISABLED")
        self.assertEqual(self.brief.quotation_policy, "EXACT_SOURCE_SEGMENTS_ONLY")

    def test_each_dialogue_transforms_to_expected_reviewable_sentences(self):
        expected_counts = {"MC-D01": 3, "MC-D02": 3, "MC-D03": 4}
        for dialogue_id in self.selection.dialogue_ids:
            sentences, records = self.transform(dialogue_id)
            self.assertEqual(len(sentences), expected_counts[dialogue_id])
            self.assertEqual(len(records), expected_counts[dialogue_id])
            for sentence, record in zip(sentences, records):
                self.assertEqual(sentence.editorial_status, "NEEDS_REVIEW")
                self.assertEqual(sentence.transformation_type, record.transformation_type)
                self.assertEqual(record.output_entity_ids, (sentence.sentence_id,))
                self.assertTrue(record.deterministic)
                self.assertFalse(record.inference_used)

    def test_d01_preserves_acceptance_question_and_unconfirmed_time(self):
        sentences, records = self.transform("MC-D01")
        self.assertEqual(
            [row.text for row in sentences],
            [
                "AはBに、明日図書館へ行かないかと誘いました。",
                "Bはその誘いを受け入れ、行く時間を尋ねました。",
                "Aは午前10時を提案しましたが、時間はまだ確定していません。",
            ],
        )
        third_slots = json.loads(records[2].slot_values_json)
        self.assertEqual(third_slots["final_status"], "PROPOSED")
        self.assertTrue(third_slots["limitation_finding"])

    def test_d02_reports_directions_without_claiming_route_accuracy(self):
        sentences, records = self.transform("MC-D02")
        self.assertEqual(
            [row.text for row in sentences],
            [
                "Aは駅の場所を尋ねました。",
                "Bはこの道をまっすぐ進むように案内しました。",
                "Aはその案内に礼を述べました。",
            ],
        )
        self.assertFalse(any(token in "".join(row.text for row in sentences)
                             for token in ("正しい道", "確実に駅へ着く", "駅に到着しました")))
        second_slots = json.loads(records[1].slot_values_json)
        self.assertEqual(second_slots["accuracy_status"], "UNVERIFIED")

    def test_d03_uses_only_the_exact_source_segment_for_quotation(self):
        sentences, records = self.transform("MC-D03")
        self.assertEqual(sentences[1].text, "Bは「すみません、土曜日はちょっと…。」と述べました。")
        self.assertEqual(sentences[2].text, "Bは「日曜日なら大丈夫です。」と代案を示しました。")
        self.assertEqual(sentences[3].text, "そして、Aは日曜日にすることに同意しました。")
        constraint = next(row for row in self.graph.claims if row.context_item_id == "saturday-unsuitable")
        alternative = next(row for row in self.graph.claims if row.context_item_id == "sunday-alternative"
                           and row.status == "PROPOSED")
        source_segment = self.ledger.get(
            f"EV:SEGMENT:{constraint.dialogue_id}:{constraint.source_segment_id}"
        ).source_text
        alternative_segment = self.ledger.get(
            f"EV:SEGMENT:{alternative.dialogue_id}:{alternative.source_segment_id}"
        ).source_text
        direct_slots = json.loads(records[1].slot_values_json)
        alternative_slots = json.loads(records[2].slot_values_json)
        connective_slots = json.loads(records[3].slot_values_json)
        self.assertEqual(direct_slots["exact_quote"], source_segment)
        self.assertEqual(alternative_slots["exact_quote"], alternative_segment)
        self.assertEqual(records[1].transformation_type, "DIRECT")
        self.assertEqual(records[2].transformation_type, "DIRECT")
        self.assertEqual(records[3].transformation_type, "EDITORIAL_CONNECTIVE")
        self.assertEqual(connective_slots["connector"], "そして")
        self.assertEqual(connective_slots["source_turn_order"], ["D03-T02", "D03-T03"])

    def test_pilot_exercises_all_four_approved_transformation_types(self):
        used = {
            sentence.transformation_type
            for dialogue_id in self.selection.dialogue_ids
            for sentence in self.transform(dialogue_id)[0]
        }
        self.assertEqual(
            used,
            {"DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"},
        )

    def test_every_source_claim_is_used_exactly_once(self):
        for dialogue_id in self.selection.dialogue_ids:
            sentences, _ = self.transform(dialogue_id)
            actual = [claim_id for sentence in sentences for claim_id in sentence.claim_ids]
            expected = [row.claim_id for row in self.graph.claims if row.dialogue_id == dialogue_id]
            self.assertCountEqual(actual, expected)
            self.assertEqual(len(actual), len(set(actual)))

    def test_sentence_lineage_contains_existing_evidence_and_3b_snapshots(self):
        sentences, records = self.transform("MC-D01")
        for sentence, record in zip(sentences, records):
            for evidence_id in sentence.evidence_ids:
                self.ledger.get(evidence_id)
            self.assertTrue(sentence.canonical_context_snapshot_refs)
            self.assertTrue(sentence.canonical_context_event_ids)
            self.assertTrue(sentence.source_turn_ids)
            expected_knowledge = tuple(dict.fromkeys(
                value for claim in self.graph.claims
                if claim.claim_id in sentence.claim_ids
                for value in claim.participant_knowledge_refs
            ))
            self.assertCountEqual(sentence.participant_knowledge_refs, expected_knowledge)
            sentence_provenance = json.loads(sentence.provenance_json)
            self.assertEqual(
                tuple(sentence_provenance["participant_knowledge_refs"]),
                sentence.participant_knowledge_refs,
            )
            self.assertTrue(sentence.source_segment_ids)
            revisions = json.loads(record.input_revisions_json)
            self.assertEqual(revisions["source_revision"], self.selection.source_revision)
            self.assertEqual(revisions["evidence_ledger_id"], self.ledger.ledger_id)
            self.assertEqual(revisions["claim_graph_id"], self.graph.graph_id)

    def test_output_is_deterministic_for_identical_inputs(self):
        first, first_records = self.transform("MC-D03")
        second, second_records = self.transform("MC-D03")
        self.assertEqual(first, second)
        self.assertEqual(first_records, second_records)

    def test_unknown_slot_value_fails_closed(self):
        target = next(row for row in self.graph.claims
                      if row.context_item_id == "plan-proposal-1" and row.source_turn_id == "D01-T01")
        changed = replace(
            target,
            attributes_json=json.dumps({"activity": "go to school", "day": "tomorrow"}),
        )
        bad_graph = replace(
            self.graph,
            claims=tuple(changed if row.claim_id == target.claim_id else row for row in self.graph.claims),
        )
        with self.assertRaises(UnsupportedTransformationError):
            self.transform("MC-D01", graph=bad_graph)

    def test_unknown_template_version_fails_closed(self):
        bad_brief = replace(self.brief, template_version="unapproved-template-v9")
        with self.assertRaises(UnsupportedTransformationError):
            self.transform("MC-D01", brief=bad_brief)

    def test_conflict_report_must_match_claim_graph_and_not_block_composition(self):
        bad_report = replace(self.conflicts, claim_graph_id="different-claim-graph")
        with self.assertRaises(UnsupportedTransformationError):
            self.transform("MC-D01", conflicts=bad_report)


if __name__ == "__main__":
    unittest.main()
