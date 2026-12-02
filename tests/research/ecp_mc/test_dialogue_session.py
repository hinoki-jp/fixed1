import hashlib
import unittest
from dataclasses import replace

from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session,
    dialogue_turn_dependency_status, record_submission,
    resolve_dialogue_turn_dependency_review, revise_dialogue_turn,
    submission_snapshot,
)
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.utterance_reconstructor import ReconstructionResult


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
        return ReconstructionResult(
            scenario_id=None, session_id="session-a", dialogue_id="dialogue-a",
            dialogue_revision="r1", turn_id="turn-0", turn_revision="r1",
            speaker_id="speaker-a", addressee_id="speaker-b",
            composition_mode="SENTENCE_FIRST",
            ordered_character_instance_ids=("c1", "c2", "c3", "c4", "c5", "c6"),
            ordered_graphemes=("明", "日", "行", "き", "ま", "す"),
            punctuation_instances=(
                {"punctuation_instance_id": "p1", "mark": "、", "position": 2},
                {"punctuation_instance_id": "p2", "mark": "。", "position": 6},
            ),
            assembled_utterance="明日、行きます。", construction_status="STRUCTURALLY_COMPLETE",
            submission_status="SUBMITTED", selected_pattern_id=None, patterns=(),
            source_refs=("pilot:turn-0",), source_provenance=(),
            workspace_revision=7, construction_history_ref="workspace-1",
        )

    def test_turn_requires_explicit_segments_and_single_speaker(self):
        with self.assertRaises(ValueError):
            DialogueTurn("t", 0, "speaker-a", None, ())
        turn = self._turn()
        self.assertEqual(turn.speaker_id, "speaker-a")
        self.assertEqual([s.sequence_index for s in turn.segments], [0, 1])

    def test_turn_segments_preserve_explicit_sparse_indexes_and_reject_duplicates(self):
        turn = DialogueTurn(
            turn_id="turn-sparse", sequence_index=0, speaker_id="speaker-a",
            addressee_id="speaker-b",
            segments=(
                DialogueSegment("seg-a", 2, "明日"),
                DialogueSegment("seg-b", 4, "行きます"),
            ),
        )
        self.assertEqual([segment.sequence_index for segment in turn.segments], [2, 4])
        with self.assertRaises(ValueError):
            DialogueTurn(
                turn_id="turn-duplicate", sequence_index=0, speaker_id="speaker-a",
                addressee_id="speaker-b",
                segments=(
                    DialogueSegment("seg-a", 2, "明日"),
                    DialogueSegment("seg-b", 2, "行きます"),
                ),
            )

    def test_turn_provenance_rejects_mutable_nested_values(self):
        with self.assertRaises(ValueError):
            DialogueTurn(
                turn_id="turn-mutable", sequence_index=0, speaker_id="speaker-a",
                addressee_id="speaker-b",
                segments=(DialogueSegment("seg-a", 0, "明日"),),
                provenance=(("mutable", ["nested"]),),
            )

    def test_turn_append_uses_revision_precondition_and_order(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        self.assertEqual(session.revision, 1)
        with self.assertRaises(ValueError):
            append_turn(session, self._turn(1), expected_revision=0)
        with self.assertRaises(ValueError):
            append_turn(session, self._turn(2), expected_revision=1)

    def test_turn_reply_and_dependency_references_must_point_to_prior_turns(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        first = self._turn(0)
        session = append_turn(session, first, expected_revision=0)
        second = replace(
            self._turn(1),
            reply_to_turn_ids=("turn-0",),
            depends_on_turn_ids=("turn-0",),
        )
        session = append_turn(session, second, expected_revision=1)
        self.assertEqual(session.turns[1].reply_to_turn_ids, ("turn-0",))
        self.assertEqual(session.turns[1].depends_on_turn_ids, ("turn-0",))

        forward_reference = replace(
            self._turn(2), reply_to_turn_ids=("turn-not-yet-appended",),
        )
        with self.assertRaisesRegex(ValueError, "earlier Turns"):
            append_turn(session, forward_reference, expected_revision=2)

    def test_three_confirmed_turns_remain_visible_in_dialogue_history_order(self):
        session = create_dialogue_session("session-three-turns", "dialogue-three-turns")
        confirmed_submission_ids = []
        for index in range(3):
            turn = self._turn(index)
            session = append_turn(session, turn, expected_revision=session.revision)
            reconstruction = replace(
                self._reconstruction(),
                session_id="session-three-turns",
                dialogue_id="dialogue-three-turns",
                turn_id=turn.turn_id,
                ordered_character_instance_ids=tuple(
                    f"{turn.turn_id}-c{item}" for item in range(6)
                ),
                source_refs=(f"pilot:{turn.turn_id}",),
                workspace_revision=7 + index,
                construction_history_ref=f"workspace-{turn.turn_id}",
            )
            submission_id = f"submission-{turn.turn_id}"
            session = record_submission(
                session, reconstruction, submission_id=submission_id,
                expected_revision=session.revision,
            )
            session = confirm_submission(
                session, event_id=f"confirmation-{turn.turn_id}",
                submission_id=submission_id, learner_id="speaker-a",
                expected_revision=session.revision,
            )
            confirmed_submission_ids.append(submission_id)

        self.assertEqual(
            tuple(turn.turn_id for turn in session.turns),
            ("turn-0", "turn-1", "turn-2"),
        )
        self.assertEqual(
            tuple(submission.submission_id for submission in session.submissions),
            tuple(confirmed_submission_ids),
        )
        self.assertEqual(
            tuple(event.submission_id for event in session.learner_confirmation_events),
            tuple(confirmed_submission_ids),
        )
        self.assertEqual(session.revision, 9)
        self.assertTrue(session.transient)

    def test_revising_prior_turn_invalidates_only_explicit_dependency_descendants(self):
        session = create_dialogue_session("session-revision", "dialogue-revision")
        turn0 = self._turn(0)
        turn1 = replace(
            self._turn(1),
            reply_to_turn_ids=("turn-0",),
            depends_on_turn_ids=("turn-0",),
        )
        turn2 = replace(
            self._turn(2),
            reply_to_turn_ids=("turn-1",),
            depends_on_turn_ids=("turn-1",),
        )
        turn3 = replace(
            self._turn(3),
            reply_to_turn_ids=("turn-0",),
            depends_on_turn_ids=(),
        )
        for turn in (turn0, turn1, turn2, turn3):
            session = append_turn(session, turn, expected_revision=session.revision)

        def submit_turn(current_session, turn, submission_id, utterance=None):
            text = utterance or "".join(segment.text for segment in turn.segments)
            reconstruction = replace(
                self._reconstruction(),
                session_id=current_session.session_id,
                dialogue_id=current_session.dialogue_id,
                turn_id=turn.turn_id,
                turn_revision=turn.turn_revision,
                assembled_utterance=text,
                source_refs=(f"source:{turn.turn_id}:{turn.turn_revision}",),
                construction_history_ref=f"workspace:{turn.turn_id}:{turn.turn_revision}",
            )
            return record_submission(
                current_session, reconstruction, submission_id=submission_id,
                expected_revision=current_session.revision,
            )

        session = submit_turn(session, turn0, "old-submission-turn-0")
        session = submit_turn(session, turn1, "old-submission-turn-1")
        original_turn0 = next(turn for turn in session.turns if turn.turn_id == "turn-0")
        revised_turn0 = replace(
            original_turn0,
            turn_revision="r2",
            segments=(
                DialogueSegment("turn-0-revised-a", 0, "明後日、"),
                DialogueSegment("turn-0-revised-b", 1, "行きます。"),
            ),
        )
        session = revise_dialogue_turn(
            session, revised_turn0, expected_revision=session.revision,
            impact_known=True,
        )

        self.assertEqual(session.turn_revision_history, (original_turn0,))
        self.assertEqual(session.submissions[0].turn_revision, "r1")
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-0"), "FRESH")
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-1"), "STALE")
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-2"), "STALE")
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-3"), "FRESH")
        with self.assertRaises(ValueError):
            submit_turn(session, turn1, "stale-submission-turn-1")
        with self.assertRaisesRegex(ValueError, "superseded Turn revision"):
            confirm_submission(
                session, event_id="confirm-superseded-turn-0",
                submission_id="old-submission-turn-0", learner_id="speaker-a",
                expected_revision=session.revision,
            )
        with self.assertRaisesRegex(ValueError, "stale Turn"):
            confirm_submission(
                session, event_id="confirm-stale-turn-1",
                submission_id="old-submission-turn-1", learner_id="speaker-a",
                expected_revision=session.revision,
            )
        session = submit_turn(session, turn3, "independent-submission-turn-3")

        with self.assertRaises(ValueError):
            resolve_dialogue_turn_dependency_review(
                session, "turn-2", expected_revision=session.revision,
                reviewer_id="reviewer", evidence_refs=("review:turn-2",),
            )
        session = resolve_dialogue_turn_dependency_review(
            session, "turn-1", expected_revision=session.revision,
            reviewer_id="reviewer", evidence_refs=("review:turn-1",),
        )
        session = resolve_dialogue_turn_dependency_review(
            session, "turn-2", expected_revision=session.revision,
            reviewer_id="reviewer", evidence_refs=("review:turn-2",),
        )
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-1"), "FRESH")
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-2"), "FRESH")
        session = submit_turn(session, turn1, "reviewed-submission-turn-1")
        self.assertEqual(
            tuple(item.submission_id for item in session.submissions),
            (
                "old-submission-turn-0",
                "old-submission-turn-1",
                "independent-submission-turn-3",
                "reviewed-submission-turn-1",
            ),
        )
        next_turn = replace(
            self._turn(4),
            reply_to_turn_ids=("turn-3",),
            depends_on_turn_ids=("turn-3",),
        )
        session = append_turn(
            session, next_turn, expected_revision=session.revision,
        )
        self.assertEqual(dialogue_turn_dependency_status(session, "turn-4"), "FRESH")

    def test_turn_revision_rejects_dependency_topology_changes(self):
        session = create_dialogue_session("session-topology", "dialogue-topology")
        turn0 = self._turn(0)
        turn1 = replace(self._turn(1), depends_on_turn_ids=("turn-0",))
        session = append_turn(session, turn0, expected_revision=0)
        session = append_turn(session, turn1, expected_revision=1)
        changed_dependencies = replace(
            turn1, turn_revision="r2", depends_on_turn_ids=(),
        )
        with self.assertRaises(ValueError):
            revise_dialogue_turn(
                session, changed_dependencies, expected_revision=session.revision,
            )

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

    def test_submission_history_rejects_noncanonical_json_even_with_matching_hash(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        session = record_submission(
            session, self._reconstruction(), submission_id="sub-1", expected_revision=1
        )
        original = session.submissions[0]
        noncanonical = original.snapshot_json + " "
        digest = hashlib.sha256(noncanonical.encode("utf-8")).hexdigest()
        tampered = replace(
            original, snapshot_json=noncanonical, snapshot_sha256=digest,
        )
        with self.assertRaises(ValueError):
            replace(session, submissions=(tampered,))

    def test_transient_session_restart_starts_empty_and_preserves_old_session_snapshot(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        session = record_submission(
            session, self._reconstruction(), submission_id="sub-1", expected_revision=1,
        )
        session = confirm_submission(
            session, event_id="learner-confirm-1", submission_id="sub-1",
            learner_id="speaker-a", expected_revision=2,
        )
        prior_snapshot = session.submissions[0].snapshot_json

        restarted = create_dialogue_session(
            "session-a-restart-1", "dialogue-a", dialogue_revision="r2",
        )

        self.assertEqual(restarted.turns, ())
        self.assertEqual(restarted.submissions, ())
        self.assertEqual(restarted.learner_confirmation_events, ())
        self.assertEqual(restarted.revision, 0)
        self.assertTrue(restarted.transient)
        self.assertEqual(session.submissions[0].snapshot_json, prior_snapshot)
        self.assertEqual(len(session.turns), 1)
        self.assertEqual(len(session.learner_confirmation_events), 1)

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

    def test_rejects_incomplete_or_preconfirmed_composition_revisions(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        incomplete = replace(self._reconstruction(), construction_status="INCOMPLETE")
        with self.assertRaises(ValueError):
            record_submission(session, incomplete, submission_id="sub-incomplete", expected_revision=1)
        preconfirmed = replace(self._reconstruction(), submission_status="LEARNER_CONFIRMED")
        with self.assertRaises(ValueError):
            record_submission(session, preconfirmed, submission_id="sub-confirmed", expected_revision=1)

    def test_rejects_submission_when_explicit_segments_do_not_reconstruct_it(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        mismatched_turn = DialogueTurn(
            turn_id="turn-0", sequence_index=0, speaker_id="speaker-a",
            addressee_id="speaker-b",
            segments=(DialogueSegment("seg-x", 0, "ข้อความคนละชุด"),),
        )
        session = append_turn(session, mismatched_turn, expected_revision=0)
        with self.assertRaises(ValueError):
            record_submission(
                session, self._reconstruction(), submission_id="sub-mismatch",
                expected_revision=1,
            )

    def test_rejects_submission_from_wrong_turn_or_unsubmitted_state(self):
        session = create_dialogue_session("session-a", "dialogue-a")
        session = append_turn(session, self._turn(), expected_revision=0)
        wrong = replace(self._reconstruction(), turn_id="unknown")
        with self.assertRaises(ValueError):
            record_submission(session, wrong, submission_id="sub-x", expected_revision=1)
        draft = replace(self._reconstruction(), submission_status="DRAFT")
        with self.assertRaises(ValueError):
            record_submission(session, draft, submission_id="sub-y", expected_revision=1)


if __name__ == "__main__":
    unittest.main()
