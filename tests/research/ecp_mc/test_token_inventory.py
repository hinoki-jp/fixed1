from __future__ import annotations
import unittest
from fixtures import sample_blueprint
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.models.character_token import CharacterTokenInstance

class TokenInventoryTests(unittest.TestCase):
    def test_duplicate_graphemes_are_distinct_instances(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        same=[t for t in inventory.tokens if t.grapheme=="あ"]
        self.assertEqual(len(same), 2)
        self.assertNotEqual(same[0].character_instance_id, same[1].character_instance_id)

    def test_instance_ids_are_stable_within_fixture_revision(self):
        first=TokenInventory.from_blueprint(sample_blueprint())
        second=TokenInventory.from_blueprint(sample_blueprint())
        self.assertEqual([t.character_instance_id for t in first.tokens],
                         [t.character_instance_id for t in second.tokens])

    def test_combining_sequence_is_single_egc(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        self.assertEqual([t.grapheme for t in inventory.tokens], ["あ","あ","か\u3099"])

    def test_punctuation_is_separate_entity(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        self.assertEqual(len(inventory.punctuation), 1)
        self.assertEqual(inventory.punctuation[0].mark, "。")
        self.assertEqual(inventory.punctuation[0].current_location, "PUNCTUATION_POOL")
        self.assertEqual(inventory.punctuation[0].suggested_position, 3)
        self.assertNotIn("。", [t.grapheme for t in inventory.tokens])

    def test_character_token_model_rejects_multiple_egcs(self):
        with self.assertRaises(ValueError):
            CharacterTokenInstance(
                character_instance_id="bad", instance_scope="fixture@r1",
                grapheme="かな", source_blueprint_id="bp", source_item_id="item")

    def test_character_token_model_accepts_combining_japanese_egc_without_normalizing(self):
        value="か\\u3099"
        token=CharacterTokenInstance(
            character_instance_id="ok", instance_scope="fixture@r1",
            grapheme=value, source_blueprint_id="bp", source_item_id="item")
        self.assertEqual(token.grapheme, value)

    def test_explicit_task_scoped_roles_and_pattern_scope_are_preserved(self):
        from dataclasses import replace
        bp=sample_blueprint()
        items=(
            {"item_id":"required","text":"あ","source_role":"REQUIRED","applicable_pattern_ids":["p"]},
            {"item_id":"alternative","text":"い","source_role":"ALTERNATIVE","applicable_pattern_ids":["p"]},
            {"item_id":"decoy","text":"う","source_role":"DECOY","applicable_pattern_ids":["p"]},
        )
        patterns=({"pattern_id":"p","label":"test","character_item_ids":["required","alternative","decoy"]},)
        candidate=replace(bp, character_items=items, patterns=patterns)
        inventory=TokenInventory.from_blueprint(candidate)
        self.assertEqual([t.source_role for t in inventory.tokens], ["REQUIRED","ALTERNATIVE","DECOY"])
        self.assertTrue(all(t.applicable_pattern_ids == ("p",) for t in inventory.tokens))

    def test_roles_are_not_inferred_from_pattern_membership(self):
        inventory=TokenInventory.from_blueprint(sample_blueprint())
        self.assertEqual({t.source_role for t in inventory.tokens}, {"UNASSIGNED"})

if __name__ == "__main__":
    unittest.main()
