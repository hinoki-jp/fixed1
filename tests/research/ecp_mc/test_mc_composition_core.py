from __future__ import annotations
import unittest
from tests.research.ecp_mc.fixtures import sample_blueprint
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.composition_operations import create_workspace, place_instance, create_group, switch_mode
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance
from research.ecp_mc.validation import validate_workspace

class CompositionCoreIntegrationTests(unittest.TestCase):
    def test_real_fixture_to_shared_output_pipeline(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        workspace=create_workspace(inventory, "WORD_FIRST")
        ids=[token.character_instance_id for token in workspace.tokens]
        for item in ids:
            workspace=place_instance(workspace, item, len(workspace.word_order), workspace.revision)
        workspace=create_group(workspace, ids[:2], workspace.revision, group_id="group-aa")
        word_result=reconstruct_utterance(workspace)
        sentence=switch_mode(workspace, "SENTENCE_FIRST", workspace.revision)
        sentence_result=reconstruct_utterance(sentence)
        self.assertEqual(word_result.assembled_utterance, sentence_result.assembled_utterance)
        self.assertEqual(word_result.ordered_character_instance_ids,
                         sentence_result.ordered_character_instance_ids)
        self.assertEqual(validate_workspace(sentence), [])

    def test_failed_operation_leaves_last_valid_snapshot_unchanged(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        workspace=create_workspace(inventory, "WORD_FIRST")
        before=reconstruct_utterance(workspace).to_dict()
        with self.assertRaises(IndexError):
            place_instance(workspace, workspace.tokens[0].character_instance_id, 99, workspace.revision)
        self.assertEqual(reconstruct_utterance(workspace).to_dict(), before)

if __name__ == "__main__":
    unittest.main()
