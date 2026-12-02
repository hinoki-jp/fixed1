from __future__ import annotations
import unittest
from fixtures import sample_inventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance
from research.ecp_mc.composition_operations import (
    create_workspace, place_instance, remove_instance, create_group, ungroup,
    reorder, switch_mode, place_punctuation, move_punctuation, remove_punctuation, mark_incomplete, submit, learner_confirm,
    StaleWorkspaceRevision
)

class CompositionOperationTests(unittest.TestCase):
    def test_place_and_remove_preserve_instance_identity(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        token=ws.tokens[0]
        placed=place_instance(ws, token.character_instance_id, 0, 0)
        self.assertEqual(placed.tokens[0].character_instance_id, token.character_instance_id)
        self.assertEqual(placed.tokens[0].current_location, "SENTENCE_SEQUENCE")
        removed=remove_instance(placed, token.character_instance_id, 1)
        self.assertEqual(removed.tokens[0].character_instance_id, token.character_instance_id)
        self.assertEqual(removed.tokens[0].current_location, "SOURCE_POOL")

    def test_word_first_group_and_ungroup_preserve_ids_and_order(self):
        ws=create_workspace(sample_inventory(), "WORD_FIRST")
        ids=[t.character_instance_id for t in ws.tokens[:2]]
        ws=place_instance(ws, ids[0], 0, ws.revision)
        ws=place_instance(ws, ids[1], 1, ws.revision)
        grouped=create_group(ws, ids, ws.revision, group_id="g1")
        self.assertEqual(grouped.ordered_instance_ids(), tuple(ids))
        self.assertEqual(grouped.tokens[0].current_location, "WORD_GROUP:g1")
        ungrouped=ungroup(grouped, "g1", grouped.revision)
        self.assertEqual(ungrouped.ordered_instance_ids(), tuple(ids))
        self.assertEqual(ungrouped.tokens[0].current_location, "WORD_SEQUENCE")

    def test_reorder_is_permutation_only(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        ids=[t.character_instance_id for t in ws.tokens]
        for item in ids:
            ws=place_instance(ws, item, len(ws.sentence_order), ws.revision)
        before_tokens=ws.tokens
        moved=reorder(ws, tuple(reversed(ws.sentence_order)), ws.revision)
        self.assertEqual(moved.ordered_instance_ids(), tuple(reversed(ids)))
        self.assertEqual(moved.tokens, before_tokens)
        with self.assertRaises(ValueError):
            reorder(moved, ids[:-1], moved.revision)

    def test_failed_stale_operation_is_atomic(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        token=ws.tokens[0]
        updated=place_instance(ws, token.character_instance_id, 0, ws.revision)
        with self.assertRaises(StaleWorkspaceRevision):
            remove_instance(updated, token.character_instance_id, expected_revision=0)
        self.assertEqual(updated.revision, 1)
        self.assertEqual(updated.sentence_order, (token.character_instance_id,))

    def test_mode_switch_does_not_infer_groups(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        for token in ws.tokens:
            ws=place_instance(ws, token.character_instance_id, len(ws.sentence_order), ws.revision)
        before=ws.ordered_instance_ids()
        word=switch_mode(ws, "WORD_FIRST", ws.revision)
        self.assertEqual(word.ordered_instance_ids(), before)
        self.assertEqual(word.groups, ())
        self.assertTrue(all(atom.startswith("token:") for atom in word.word_order))
        sentence=switch_mode(word, "SENTENCE_FIRST", word.revision)
        self.assertEqual(sentence.ordered_instance_ids(), before)

    def test_removing_group_member_dissolves_singleton_without_losing_remaining_id(self):
        ws=create_workspace(sample_inventory(), "WORD_FIRST")
        ids=[t.character_instance_id for t in ws.tokens[:2]]
        for item in ids:
            ws=place_instance(ws, item, len(ws.word_order), ws.revision)
        ws=create_group(ws, ids, ws.revision, group_id="g-single")
        updated=remove_instance(ws, ids[0], ws.revision)
        self.assertEqual(updated.groups, ())
        self.assertEqual(updated.ordered_instance_ids(), (ids[1],))
        self.assertEqual(updated.token_map()[ids[1]].current_location, "WORD_SEQUENCE")
        self.assertEqual(updated.token_map()[ids[0]].current_location, "SOURCE_POOL")

    def test_punctuation_position_is_explicit_and_reversible(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        for token in ws.tokens:
            ws=place_instance(ws, token.character_instance_id, len(ws.sentence_order), ws.revision)
        punctuation=ws.punctuation[0]
        self.assertEqual(punctuation.current_location, "PUNCTUATION_POOL")
        placed=place_punctuation(ws, punctuation.punctuation_instance_id, 3, ws.revision)
        moved=move_punctuation(placed, punctuation.punctuation_instance_id, 1, placed.revision)
        self.assertEqual(moved.punctuation[0].position, 1)
        self.assertEqual(ws.punctuation[0].suggested_position, 3)
        removed=remove_punctuation(moved, punctuation.punctuation_instance_id, moved.revision)
        self.assertEqual(removed.punctuation[0].current_location, "PUNCTUATION_POOL")

    def test_incomplete_submission_is_not_marked_wrong(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        incomplete=mark_incomplete(ws, ws.revision)
        self.assertEqual(incomplete.construction_status, "INCOMPLETE")
        self.assertEqual(incomplete.submission_status, "DRAFT")

    def test_learner_confirmation_requires_submission(self):
        ws=create_workspace(sample_inventory(), "SENTENCE_FIRST")
        with self.assertRaises(ValueError):
            learner_confirm(ws, ws.revision)
        token=ws.tokens[0]
        ws=place_instance(ws, token.character_instance_id, 0, ws.revision)
        submitted=submit(ws, ws.revision, structural_policy_passed=True)
        submitted_output=reconstruct_utterance(submitted).to_dict()
        submitted_revision=submitted.revision
        with self.assertRaises(StaleWorkspaceRevision):
            learner_confirm(submitted, submitted_revision - 1)
        confirmed=learner_confirm(submitted, submitted.revision)
        self.assertEqual(confirmed.submission_status, "LEARNER_CONFIRMED")
        self.assertEqual(submitted.submission_status, "SUBMITTED")
        self.assertEqual(submitted.revision, submitted_revision)
        self.assertEqual(reconstruct_utterance(submitted).to_dict(), submitted_output)
        self.assertEqual(confirmed.workspace_id, submitted.workspace_id)
        self.assertEqual(confirmed.revision, submitted_revision + 1)

if __name__ == "__main__":
    unittest.main()
