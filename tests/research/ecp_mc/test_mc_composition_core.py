from __future__ import annotations
import unittest
from pathlib import Path
from fixtures import sample_blueprint
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.fixture_loader import load_character_token_blueprint
from research.ecp_mc.composition_operations import create_workspace, place_instance, create_group, switch_mode, place_punctuation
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

    def test_actual_blueprint_patterns_reconstruct_exactly_with_segment_provenance(self):
        repo_root=Path(__file__).resolve().parents[3]
        blueprints=load_character_token_blueprint(
            repo_root/"docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json",
            repo_root/"docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
        self.assertEqual(len(blueprints), 13)
        multi_segment_count=0
        for blueprint in blueprints:
            inventory=TokenInventory.from_blueprint(blueprint)
            workspace=create_workspace(inventory, "SENTENCE_FIRST")
            tokens=sorted(
                inventory.tokens,
                key=lambda token: int(dict(token.provenance)["source_sequence_index"]))
            for token in tokens:
                workspace=place_instance(
                    workspace, token.character_instance_id,
                    len(workspace.sentence_order), workspace.revision)
            for punctuation in sorted(
                inventory.punctuation,
                key=lambda item: int(dict(item.provenance)["source_sequence_index"])):
                workspace=place_punctuation(
                    workspace, punctuation.punctuation_instance_id,
                    punctuation.suggested_position, workspace.revision)
            result=reconstruct_utterance(workspace).to_dict()
            pattern=inventory.patterns[0]
            self.assertEqual(result["assembled_utterance"], pattern.source_utterance)
            self.assertEqual(result["ordered_character_instance_ids"],
                             [token.character_instance_id for token in tokens])
            self.assertEqual(result["patterns"][0]["pattern_id"], pattern.pattern_id)
            self.assertEqual(
                "".join(segment["source_text"] for segment in result["patterns"][0]["segment_records"]),
                pattern.source_utterance)
            self.assertEqual(
                [segment["segment_id"] for segment in result["patterns"][0]["segment_records"]],
                [segment.segment_id for segment in pattern.segment_records])
            self.assertTrue(all(
                dict(token.provenance).get("source_segment_id")
                for token in tokens))
            self.assertTrue(all(
                isinstance(dict(token.provenance).get("source_offset_start"), int)
                for token in tokens))
            self.assertEqual(pattern.source_turn_id, blueprint.turn_id)
            self.assertEqual(pattern.source_dialogue_id, blueprint.dialogue_id)
            self.assertTrue(all(
                isinstance(item["provenance"].get("source_offset_start"), int)
                for item in result["punctuation_instances"]))
            if len(pattern.segment_records) > 1:
                multi_segment_count += 1
                self.assertTrue(all(segment.communicative_function for segment in pattern.segment_records))
        self.assertEqual(multi_segment_count, 2)

    def test_failed_operation_leaves_last_valid_snapshot_unchanged(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        workspace=create_workspace(inventory, "WORD_FIRST")
        before=reconstruct_utterance(workspace).to_dict()
        with self.assertRaises(IndexError):
            place_instance(workspace, workspace.tokens[0].character_instance_id, 99, workspace.revision)
        self.assertEqual(reconstruct_utterance(workspace).to_dict(), before)

if __name__ == "__main__":
    unittest.main()
