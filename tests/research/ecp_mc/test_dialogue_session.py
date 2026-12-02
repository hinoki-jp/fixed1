import json
import unittest
from types import SimpleNamespace

from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session,
    record_submission, submission_snapshot,
)
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn


class DialogueSessionTests(unittest.TestCase):
    def _turn(self, sequence=0):
        return DialogueTurn(
            turn_id=f"turn-{sequence}", sequence_index=sequence, speaker_id="speaker-a",
            addressee_id="speaker-b",
            segments=(
                DialogueSegment("seg-a", 0, "明日、", "topic"),
                DialogueSegment("seg-b", 1, "行きます。", "response"),
            ),
        )

    def _reconstruction(self):
        return SimpleNamespace(to_dict=lambda: {
            "session_id": "session-a", "dialogue_id": "dialogue-a",
            "turn_id": "turn-0", "speaker_id": "speaker-a",
            "dialogue_revision": "r1", "turn_revision": "r1",
            "submission_status": "SUBMITTED", "workspace_revision": 7,
            "assembled_utterance": "明日、行きます。",
            "source_refs": ["pilot:turn-0"], "construction_history_ref": "workspace-1",
            "ordered_character_instance_ids": ["c1", "c2"],
        })

    def test_turn_requires_explicit_segments_and_single_speaker(self):
        with self.assertRaises(ValueError):
            DialogueTurn("t", 0, "speaker-a", None, ())
        turn = self._turn()
        self.assertEqual(turn.speaker_id, "speaker-a")
        self.assertEqual([s.sequence_index for s in turn.segments], [0, 1])

    def test_turn_append_uses_revision_precondition_and_order(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        self.assertEqual(session.revision, 1)
        with self.assertRaises(ValueError):
            append_turn(session, self._turn(1), expected_revision=0)
        with self.assertRaises(ValueError):
            append_turn(session, self._turn(2), expected_revision=1)

    def test_submission_snapshot_is_immutable_and_revision_guarded(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        session = record_submission(
            session, self._reconstruction(), submission_id="sub-1", expected_revision=1
        )
        submission = session.submissions[0]
        snapshot = submission_snapshot(submission)
        snapshot["assembled_utterance"] = "MUTATED"
        self.assertEqual(submission_snapshot(submission)["assembled_utterance"], "明日、行きます。")
        self.assertEqual(submission.workspace_revision, 7)
        self.assertEqual(len(submission.snapshot_sha256), 64)
        with self.assertRaises(ValueError):
            record_submission(session, self._reconstruction(), submission_id="sub-2", expected_revision=1)

    def test_learner_confirmation_is_separate_from_submission_and_context(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        session = record_submission(session, self._reconstruction(), submission_id="sub-1", expected_revision=1)
        original_json = session.submissions[0].snapshot_json
        session = confirm_submission(
            session, event_id="learner-confirm-1", submission_id="sub-1",
            learner_id="speaker-a", expected_revision=2,
        )
        self.assertEqual(session.submissions[0].snapshot_json, original_json)
        self.assertEqual(session.learner_confirmation_events[0].submission_id, "sub-1")
        self.assertTrue(session.transient)

    def test_rejects_submission_from_wrong_turn_or_unsubmitted_state(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        wrong = SimpleNamespace(to_dict=lambda: {
            **self._reconstruction().to_dict(), "turn_id": "unknown"
        })
        with self.assertRaises(ValueError):
            record_submission(session, wrong, submission_id="sub-x", expected_revision=1)
        draft = SimpleNamespace(to_dict=lambda: {
            **self._reconstruction().to_dict(), "submission_status": "DRAFT"
        })
        with self.assertRaises(ValueError):
            record_submission(session, draft, submission_id="sub-y", expected_revision=1)


if __name__ == "__main__":
    unittest.main()
