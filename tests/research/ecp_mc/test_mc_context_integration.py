import unittest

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
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance
from fixtures import sample_blueprint


class ContextIntegrationTests(unittest.TestCase):
    def test_composition_submission_dialogue_history_and_context_remain_separate(self):
        inventory = TokenInventory.from_blueprint(sample_blueprint())
        workspace = create_workspace(inventory)
        for index, token in enumerate(inventory.tokens):
            workspace = place_instance(
                workspace, token.character_instance_id, index,
                expected_revision=workspace.revision,
            )
        workspace = place_punctuation(
            workspace, inventory.punctuation[0].punctuation_instance_id,
            len(inventory.tokens), expected_revision=workspace.revision,
        )
        workspace = submit(workspace, expected_revision=workspace.revision, structural_policy_passed=True)
        reconstruction = reconstruct_utterance(workspace)

        session = create_dialogue_session("session-01", "dialogue-01")
        turn = DialogueTurn(
            turn_id="turn-01", sequence_index=0, speaker_id="learner",
            addressee_id="partner",
            segments=(DialogueSegment("segment-1", 0, reconstruction.assembled_utterance),),
        )
        session = append_turn(session, turn, expected_revision=0)
        session = record_submission(
            session, reconstruction, submission_id="submission-1", expected_revision=1,
        )
        stored_before = session.submissions[0].snapshot_json
        self.assertEqual(
            submission_snapshot(session.submissions[0])["ordered_character_instance_ids"],
            list(reconstruction.ordered_character_instance_ids),
        )

        session = confirm_submission(
            session, event_id="learner-confirm-1", submission_id="submission-1",
            learner_id="learner", expected_revision=2,
        )
        self.assertEqual(session.submissions[0].snapshot_json, stored_before)

        context = create_context_state("dialogue-01")
        context_item = ContextItem(
            context_item_id="context-proposal-1", dialogue_id="dialogue-01",
            proposition_type="learner_intent", actor_id="learner", action="intend",
            target="practice Japanese", recipient_id="partner", scope="dialogue-01",
            source_turn_id="turn-01", source_segment_ids=("segment-1",),
        )
        proposal = ContextStatusEvent(
            event_id="context-event-1", dialogue_id="dialogue-01", sequence_index=0,
            context_item_id="context-proposal-1", actor_id="learner", action="PROPOSE",
            target_id="practice Japanese", recipient_id="partner", scope="dialogue-01",
            source_turn_id="turn-01", source_segment_ids=("segment-1",),
        )
        context = register_context_item(context, context_item, proposal, expected_revision=0)
        snapshot = build_context_snapshot(context, ContextPolicy())
        self.assertEqual(snapshot.items[0].status, "PROPOSED")

        evaluation = create_unverified_evaluation("evaluation-1", "submission-1")
        self.assertTrue(all(item.status == "Unverified" for item in evaluation.assessments))
        self.assertEqual(len(session.learner_confirmation_events), 1)
        self.assertEqual(snapshot.items[0].status, "PROPOSED")


if __name__ == "__main__":
    unittest.main()
