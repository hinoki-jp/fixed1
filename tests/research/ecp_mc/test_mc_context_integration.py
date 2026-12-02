import unittest
from pathlib import Path

from research.ecp_mc.composition_operations import (
    create_workspace, place_instance, place_punctuation, submit,
)
from research.ecp_mc.context_engine import (
    build_context_snapshot, create_context_state, register_context_item,
)
from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session, record_submission,
    submission_snapshot,
)
from research.ecp_mc.evaluation_contract import create_unverified_evaluation
from research.ecp_mc.fixture_loader import load_character_token_blueprint
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance


class ContextIntegrationTests(unittest.TestCase):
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

        context = create_context_state(blueprint.dialogue_id)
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
