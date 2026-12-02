from __future__ import annotations

import unittest

from src.game.character_tokens.character_models import (
    CharacterCategory,
    CharacterDefinition,
    CharacterSourceRecord,
    TokenSourceType,
)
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

    def test_position_supports_generic_2d_and_3d_coordinates(self):
        three_d = WorldPickupEntity(
            "pickup-3d", "def-ni", "source-ni", (2.0, 3.5, -1.0), 3, 0
        )
        result = self.adapter.collect(
            three_d, (2.0, 3.5, -1.0), self.definitions, self.sources, "instance-3d", 1
        )
        self.assertEqual(result.instance.character_instance_id, "instance-3d")

    def test_position_rejects_non_finite_and_boolean_coordinates(self):
        for position in ((1, float("nan")), (True, 2), (1, 2, float("inf"))):
            with self.subTest(position=position):
                with self.assertRaises(WorldPickupError):
                    WorldPickupEntity("bad", "def-ni", "source-ni", position, 1, 0)

    def test_expiry_tick_must_follow_spawn_tick(self):
        with self.assertRaises(WorldPickupError):
            WorldPickupEntity("bad", "def-ni", "source-ni", (1, 1), 1, 5, 5)


if __name__ == "__main__":
    unittest.main()
