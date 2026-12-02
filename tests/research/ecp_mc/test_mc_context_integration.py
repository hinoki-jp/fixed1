import unittest
from pathlib import Path

from research.ecp_mc.composition_operations import (
    create_workspace, place_instance, place_punctuation, submit,
)
from research.ecp_mc.context_engine import (
    build_context_snapshot, create_context_state, register_context_item,
)
from research.ecp_mc.context_bridge import (
    context_bridge_participant_knowledge, create_context_bridge, get_context_bridge_items,
    record_context_bridge_acknowledgement, record_context_bridge_delivery,
    review_context_bridge,
)
from research.ecp_mc.dialogue_thread import (
    create_dialogue_branch, create_dialogue_thread,
)
from research.ecp_mc.knowledge_reuse import (
    create_reusable_knowledge_candidate, review_reusable_knowledge_candidate,
    reuse_knowledge_candidate,
)
from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session, record_submission,
    submission_snapshot,
)
from research.ecp_mc.evaluation_contract import create_unverified_evaluation
from research.ecp_mc.fixture_loader import load_character_token_blueprint
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.models.pattern_evidence import PatternReviewEvidence
from research.ecp_mc.pattern_evidence import evaluate_pattern_evidence
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance


class ContextIntegrationTests(unittest.TestCase):
    def test_actual_pilot_alternative_pattern_remains_unverified_without_human_review(self):
        repo_root = Path(__file__).resolve().parents[3]
        blueprints = load_character_token_blueprint(
            repo_root / "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json",
            repo_root / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json",
        )
        blueprint = next(
            item for item in blueprints
            if any(pattern["relation"] == "alternative_draft" for pattern in item.patterns)
        )
        pattern = next(
            value for value in blueprint.patterns
            if value["relation"] == "alternative_draft"
        )
        segment_ids = tuple(
            segment["segment_id"] for segment in pattern["segment_records"]
        )
        evidence = PatternReviewEvidence(
            pattern_id=pattern["pattern_id"],
            source_dialogue_id=blueprint.dialogue_id,
            source_turn_id=blueprint.turn_id,
            relation=pattern["relation"],
            source_segment_ids=segment_ids,
            review_status="AI_REVIEWED_RESEARCH_ONLY",
        )
        result = evaluate_pattern_evidence(
            evidence,
            submitted_pattern_id=pattern["pattern_id"],
            source_dialogue_id=blueprint.dialogue_id,
            source_turn_id=blueprint.turn_id,
            source_segment_ids=segment_ids,
        )
        self.assertEqual(result.status, "UNVERIFIED")
        self.assertEqual(result.review_status, "AI_REVIEWED_RESEARCH_ONLY")
        self.assertIsNone(result.reviewer_id)
        self.assertEqual(result.evidence_refs, ())
        self.assertTrue(all(
            status == "Unverified" for _, status in result.evaluation_status
        ))

    def test_actual_pilot_composition_submission_dialogue_history_and_context_remain_separate(self):
        repo_root = Path(__file__).resolve().parents[3]
        blueprints = load_character_token_blueprint(
            repo_root / "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json",
            repo_root / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json",
        )
        blueprint = next(
            item for item in blueprints
            if len(item.patterns[0]["segment_records"]) > 1
        )
        pattern = blueprint.patterns[0]
        segment_records = pattern["segment_records"]
        self.assertGreater(len(segment_records), 1)

        inventory = TokenInventory.from_blueprint(blueprint)
        self.assertTrue(all(token.source_role == "UNASSIGNED" for token in inventory.tokens))
        workspace = create_workspace(inventory, "SENTENCE_FIRST")
        tokens = sorted(
            inventory.tokens,
            key=lambda token: int(dict(token.provenance)["source_sequence_index"]),
        )
        for token in tokens:
            workspace = place_instance(
                workspace, token.character_instance_id, len(workspace.sentence_order),
                expected_revision=workspace.revision,
            )
        punctuation = sorted(
            inventory.punctuation,
            key=lambda item: int(dict(item.provenance)["source_sequence_index"]),
        )
        for item in punctuation:
            workspace = place_punctuation(
                workspace, item.punctuation_instance_id, item.suggested_position,
                expected_revision=workspace.revision,
            )
        workspace = submit(
            workspace, expected_revision=workspace.revision,
            structural_policy_passed=True,
        )
        reconstruction = reconstruct_utterance(workspace)
        self.assertEqual(reconstruction.assembled_utterance, pattern["source_utterance"])
        self.assertEqual(
            reconstruction.ordered_character_instance_ids,
            tuple(token.character_instance_id for token in tokens),
        )

        session = create_dialogue_session(
            blueprint.session_id, blueprint.dialogue_id, blueprint.dialogue_revision,
        )
        turn_segments = tuple(
            DialogueSegment(
                segment_id=segment["segment_id"],
                sequence_index=segment["sequence_index"],
                text=segment["source_text"],
                communicative_function=segment["communicative_function"],
                source_refs=(pattern["pattern_id"],),
                review_status="AI_REVIEWED_RESEARCH_ONLY",
            )
            for segment in segment_records
        )
        turn = DialogueTurn(
            turn_id=blueprint.turn_id, sequence_index=0,
            speaker_id=blueprint.speaker_id, addressee_id=blueprint.addressee_id,
            segments=turn_segments, turn_revision=blueprint.turn_revision,
            source_refs=blueprint.source_refs,
            provenance=(
                ("pattern_id", pattern["pattern_id"]),
                ("source_dialogue_id", blueprint.dialogue_id),
                ("source_turn_id", blueprint.turn_id),
                ("fixture_revision", blueprint.fixture_revision),
            ),
        )
        self.assertEqual("".join(segment.text for segment in turn.segments), reconstruction.assembled_utterance)
        session = append_turn(session, turn, expected_revision=0)
        session = record_submission(
            session, reconstruction, submission_id="pilot-submission-1",
            expected_revision=1,
        )
        stored_before = session.submissions[0].snapshot_json
        self.assertEqual(
            submission_snapshot(session.submissions[0])["ordered_character_instance_ids"],
            list(reconstruction.ordered_character_instance_ids),
        )
        self.assertEqual(len(session.submissions[0].snapshot_sha256), 64)

        session = confirm_submission(
            session, event_id="learner-confirm-1",
            submission_id="pilot-submission-1",
            learner_id=blueprint.speaker_id, expected_revision=2,
        )
        self.assertEqual(session.submissions[0].snapshot_json, stored_before)
        self.assertEqual(session.learner_confirmation_events[0].learner_id, blueprint.speaker_id)

        context = create_context_state(blueprint.dialogue_id, blueprint.dialogue_revision)
        segment_ids = tuple(segment["segment_id"] for segment in segment_records)
        context_item = ContextItem(
            context_item_id="pilot-context-proposal-1",
            dialogue_id=blueprint.dialogue_id,
            proposition_type="utterance_record",
            actor_id=blueprint.speaker_id, action="utter",
            target=pattern["source_utterance"],
            recipient_id=blueprint.addressee_id,
            scope=blueprint.dialogue_id,
            evidence_refs=blueprint.source_refs,
            source_turn_id=blueprint.turn_id,
            source_pattern_id=pattern["pattern_id"],
            source_segment_ids=segment_ids,
            speech_act="INFORMATION",
        )
        proposal = ContextStatusEvent(
            event_id="pilot-context-event-1",
            dialogue_id=blueprint.dialogue_id, sequence_index=0,
            context_item_id="pilot-context-proposal-1",
            actor_id=blueprint.speaker_id, action="PROPOSE",
            target_id=pattern["source_utterance"],
            recipient_id=blueprint.addressee_id,
            scope=blueprint.dialogue_id,
            evidence_refs=blueprint.source_refs,
            source_turn_id=blueprint.turn_id,
            source_pattern_id=pattern["pattern_id"],
            source_segment_ids=(segment_ids[0],),
            source_segment_id=segment_ids[0],
            previous_status=None,
            new_status="PROPOSED",
            status_scope="PARTICIPANT_SPECIFIC",
        )
        context = register_context_item(context, context_item, proposal, expected_revision=0)
        snapshot = build_context_snapshot(context, ContextPolicy())
        self.assertEqual(snapshot.items[0].status, "PROPOSED")
        self.assertEqual(snapshot.items[0].source_pattern_id, pattern["pattern_id"])
        self.assertEqual(snapshot.items[0].source_segment_ids, segment_ids)
        self.assertEqual(snapshot.items[0].source_turn_id, blueprint.turn_id)
        self.assertEqual(context.events[0].source_turn_id, blueprint.turn_id)
        self.assertEqual(context.events[0].source_pattern_id, pattern["pattern_id"])
        self.assertEqual(context.events[0].source_segment_id, segment_ids[0])
        self.assertEqual(context.events[0].source_segment_ids, (segment_ids[0],))

        followup_dialogue_id = "pilot-follow-up-dialogue"
        followup_snapshot = build_context_snapshot(
            create_context_state(followup_dialogue_id, "r1"), ContextPolicy(),
        )
        bridge = create_context_bridge(
            snapshot, followup_snapshot,
            context_bridge_id="pilot-context-bridge-1",
            bridge_type="HANDOFF",
            selected_context_item_ids=("pilot-context-proposal-1",),
            excluded_context_item_ids=(),
            transformation="EXACT_CARRY",
            recipient_scope=(blueprint.addressee_id,),
            reason="Explicitly hand off the selected Pilot utterance record",
        )
        bridge = review_context_bridge(
            bridge, reviewer_id="research-human-reviewer",
            evidence_refs=("pilot-bridge-review:1",),
        )
        selected_bridge_items = get_context_bridge_items(
            bridge, target_snapshot=followup_snapshot,
            recipient_id=blueprint.addressee_id,
        )
        self.assertEqual(selected_bridge_items[0].status, "PROPOSED")
        self.assertEqual(selected_bridge_items[0].source_pattern_id, pattern["pattern_id"])
        bridge = record_context_bridge_delivery(
            bridge, actor_id=blueprint.speaker_id,
            recipient_id=blueprint.addressee_id,
            evidence_refs=("pilot-bridge-delivery:1",),
        )
        bridge = record_context_bridge_acknowledgement(
            bridge, recipient_id=blueprint.addressee_id,
            evidence_refs=("pilot-bridge-ack:1",),
        )
        self.assertEqual(bridge.knowledge_transfer_status, "ACKNOWLEDGED")
        bridge_knowledge = context_bridge_participant_knowledge(bridge)
        self.assertEqual(len(bridge_knowledge), 1)
        self.assertEqual(bridge_knowledge[0].delivery_status, "DELIVERED")
        self.assertEqual(bridge_knowledge[0].acknowledgement_status, "ACKNOWLEDGED")
        self.assertEqual(bridge_knowledge[0].knowledge_status, "UNKNOWN_TO")
        self.assertEqual(bridge_knowledge[0].acceptance_status, "UNKNOWN")
        self.assertEqual(followup_snapshot.items, ())
        self.assertEqual(followup_snapshot.participant_knowledge, ())

        thread = create_dialogue_thread(
            "pilot-dialogue-thread", blueprint.dialogue_id,
            blueprint.dialogue_revision,
        )
        thread = create_dialogue_branch(
            thread,
            dialogue_id=followup_dialogue_id,
            dialogue_revision="r1",
            branch_id="pilot-follow-up-branch",
            parent_dialogue_id=blueprint.dialogue_id,
            parent_revision=blueprint.dialogue_revision,
            expected_revision=1,
            context_bridge=bridge,
        )
        followup_branch = next(
            node for node in thread.nodes if node.dialogue_id == followup_dialogue_id
        )
        self.assertEqual(followup_branch.context_bridge_id, bridge.context_bridge_id)
        self.assertEqual(followup_branch.inherited_local_context_ids, ())

        knowledge_source_state = create_context_state("pilot-knowledge-example", "r4")
        knowledge_item = ContextItem(
            context_item_id="pilot-knowledge-source-item",
            dialogue_id="pilot-knowledge-example",
            proposition_type="communication_pattern_example",
            actor_id="example-speaker", action="propose",
            target="a separate proposed option",
            recipient_id="example-recipient",
            scope="pilot-knowledge-example",
            evidence_refs=("knowledge-source:example-1",),
            source_turn_id="knowledge-turn-1",
            status="PROPOSED",
        )
        knowledge_event = ContextStatusEvent(
            event_id="knowledge-source:event-1",
            dialogue_id="pilot-knowledge-example", sequence_index=0,
            context_item_id="pilot-knowledge-source-item",
            actor_id="example-speaker", action="PROPOSE",
            target_id="a separate proposed option",
            recipient_id="example-recipient",
            scope="pilot-knowledge-example",
            evidence_refs=("knowledge-source:example-1",),
            source_turn_id="knowledge-turn-1",
            new_status="PROPOSED",
            status_scope="PARTICIPANT_SPECIFIC",
        )
        knowledge_source_state = register_context_item(
            knowledge_source_state, knowledge_item, knowledge_event,
            expected_revision=0,
        )
        knowledge_source_snapshot = build_context_snapshot(
            knowledge_source_state, ContextPolicy(),
        )
        candidate = create_reusable_knowledge_candidate(
            "pilot-reusable-knowledge-1",
            "COMMUNICATION_STRUCTURE",
            "A proposal remains a proposal until a separate explicit acceptance or confirmation event.",
            "Context lifecycle interpretation; not a factual claim about either Pilot event",
            (
                (snapshot, "pilot-context-proposal-1"),
                (knowledge_source_snapshot, "pilot-knowledge-source-item"),
            ),
            limitations=("Does not infer acceptance from delivery or repetition.",),
        )
        approved_candidate = review_reusable_knowledge_candidate(
            candidate, reviewer_id="research-human-reviewer",
            evidence_refs=("pilot-knowledge-review:1",),
            approve=True,
        )
        reuse_reference = reuse_knowledge_candidate(
            approved_candidate,
            reuse_id="pilot-knowledge-reuse-1",
            target_snapshot=followup_snapshot,
            reuse_scope="context-status interpretation",
        )
        self.assertEqual(reuse_reference.source_review_status, "APPROVED")
        self.assertEqual(reuse_reference.target_dialogue_id, followup_dialogue_id)
        self.assertEqual(reuse_reference.source_dialogue_ids, (
            blueprint.dialogue_id, "pilot-knowledge-example",
        ))
        self.assertEqual(followup_snapshot.items, ())
        self.assertEqual(followup_snapshot.participant_knowledge, ())

        evaluation = create_unverified_evaluation("pilot-evaluation-1", "pilot-submission-1")
        self.assertEqual(
            {item.dimension: item.status for item in evaluation.assessments},
            {"Grammar": "Unverified", "Naturalness": "Unverified",
             "Context": "Unverified", "Meaning": "Unverified"},
        )
        self.assertEqual(len(session.learner_confirmation_events), 1)
        self.assertEqual(snapshot.items[0].status, "PROPOSED")
        self.assertTrue(session.transient)
        self.assertTrue(context.transient)


if __name__ == "__main__":
    unittest.main()
