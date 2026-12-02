from __future__ import annotations

import unittest

from src.game.character_tokens.character_models import (
    CharacterCategory,
    CharacterDefinition,
    CharacterSourceRecord,
    TokenSourceType,
)
from src.game.character_tokens.inventory import CharacterInventory
from src.game.character_tokens.world_pickup import (
    CharacterPickupAdapter,
    WorldPickupEntity,
    WorldPickupError,
    WorldPickupStatus,
)


class WorldPickupEntityTests(unittest.TestCase):
    def setUp(self):
        self.definition = CharacterDefinition("def-ni", "に", CharacterCategory.HIRAGANA)
        self.source = CharacterSourceRecord(
            "source-ni", "scenario-world", "def-ni", TokenSourceType.ALTERNATIVE, "scenario-v1"
        )
        self.definitions = {"def-ni": self.definition}
        self.sources = {"source-ni": self.source}
        self.entity = WorldPickupEntity(
            "pickup-1", "def-ni", "source-ni", (2, 3), 1, 10, 40
        )
        self.adapter = CharacterPickupAdapter()

    def test_world_pickup_and_character_instance_are_distinct_lifecycle_objects(self):
        result = self.adapter.collect(
            self.entity, (2, 3), self.definitions, self.sources, "instance-1", 1
        )
        self.assertIs(result.entity.status, WorldPickupStatus.COLLECTED)
        self.assertEqual(result.entity.world_pickup_id, "pickup-1")
        self.assertEqual(result.instance.character_instance_id, "instance-1")
        self.assertEqual(result.instance.character_definition_id, "def-ni")
        self.assertEqual(result.instance.source_record_id, "source-ni")
        self.assertIs(self.entity.status, WorldPickupStatus.ACTIVE)

        inventory = CharacterInventory().acquire(result.instance)
        self.assertEqual(inventory.available_instances, (result.instance,))

    def test_collection_requires_exact_cell_not_proximity(self):
        with self.assertRaises(WorldPickupError) as error:
            self.adapter.collect(
                self.entity, (2, 2), self.definitions, self.sources, "instance-1", 1
            )
        self.assertEqual(str(error.exception), "PICKUP_NOT_ON_EXACT_CELL")

    def test_non_active_pickup_cannot_be_collected_again(self):
        expired = WorldPickupEntity(
            "pickup-expired", "def-ni", "source-ni", (2, 3), 2, 10, 40,
            WorldPickupStatus.EXPIRED,
        )
        with self.assertRaises(WorldPickupError):
            self.adapter.collect(
                expired, (2, 3), self.definitions, self.sources, "instance-2", 2
            )

    def test_source_definition_mismatch_is_rejected(self):
        wrong_source = CharacterSourceRecord(
            "wrong-source", "scenario-world", "other-definition", TokenSourceType.REQUIRED
        )
        with self.assertRaises(WorldPickupError):
            self.adapter.collect(
                self.entity, (2, 3), self.definitions,
                {"source-ni": wrong_source}, "instance-1", 1
            )

    def test_source_mapping_key_must_resolve_to_exact_source_record_id(self):
        mismatched = CharacterSourceRecord(
            "other-source-id", "scenario-world", "def-ni", TokenSourceType.ALTERNATIVE
        )
        with self.assertRaises(WorldPickupError):
            self.adapter.collect(
                self.entity, (2, 3), self.definitions,
                {"source-ni": mismatched}, "instance-1", 1
            )

    def test_cell_coordinates_are_discrete_and_dimensionally_fixed(self):
        for cell in ((2.0, 3), (2, 3, 4), (True, 2), (1,)):
            with self.subTest(cell=cell):
                with self.assertRaises(WorldPickupError):
                    WorldPickupEntity("bad", "def-ni", "source-ni", cell, 1, 0)

    def test_cell_has_no_hard_coded_board_bounds(self):
        entity = WorldPickupEntity(
            "pickup-outside-demo-board", "def-ni", "source-ni", (100, -20), 3, 0
        )
        self.assertEqual(entity.cell, (100, -20))

    def test_expiry_tick_must_follow_spawn_tick(self):
        with self.assertRaises(WorldPickupError):
            WorldPickupEntity("bad", "def-ni", "source-ni", (1, 1), 1, 5, 5)


if __name__ == "__main__":
    unittest.main()
