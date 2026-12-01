"""Tests for configurable Token lifecycle and spawn scheduling."""
import random
import unittest
from src.game.token_lifecycle import (
    EncounterConfig, SpawnRuntimeError, SpawnRuntimeState, SpawnSide,
    advance_spawn_runtime, move_player_in_runtime,
)
from src.game.world_core import Cell, Direction, GridSize, WorldState, WordToken, add_token

def make_config(**overrides):
    values = dict(
        spawn_interval_ticks=2, token_lifetime_ticks=4,
        max_position_attempts=5,
        spawn_sides=(SpawnSide.TOP, SpawnSide.BOTTOM),
    )
    values.update(overrides)
    return EncounterConfig(**values)

class TokenLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.world = WorldState(grid=GridSize(5, 5), player_cell=Cell(2, 2))
        self.rng = random.Random(17)

    def test_first_token_spawns_when_interval_is_reached(self):
        first = advance_spawn_runtime(SpawnRuntimeState(self.world), make_config(), "学校", self.rng)
        self.assertIsNone(first.spawned_token)
        self.assertEqual(first.state.ticks_since_spawn, 1)
        second = advance_spawn_runtime(first.state, make_config(), "学校", self.rng)
        self.assertIsNotNone(second.spawned_token)
        self.assertEqual(len(second.state.world.active_tokens), 1)

    def test_due_interval_creates_only_one_pending_spawn(self):
        world = add_token(self.world, WordToken("old", "学校", Cell(0, 0)))
        state = SpawnRuntimeState(world, ticks_since_spawn=1)
        due = advance_spawn_runtime(state, make_config(), "明日", self.rng)
        self.assertTrue(due.spawn_deferred)
        self.assertTrue(due.state.pending_spawn)
        self.assertEqual(len(due.state.world.active_tokens), 1)
        again = advance_spawn_runtime(due.state, make_config(), "明日", self.rng)
        self.assertTrue(again.state.pending_spawn)
        self.assertEqual(len(again.state.world.active_tokens), 1)

    def test_expiry_immediately_attempts_replacement(self):
        world = add_token(self.world, WordToken("old", "学校", Cell(0, 0)))
        state = SpawnRuntimeState(world, ticks_since_spawn=1, active_token_age_ticks=3)
        result = advance_spawn_runtime(state, make_config(), "図書館", self.rng)
        self.assertEqual(result.expired_token_id, "old")
        self.assertIsNotNone(result.spawned_token)
        self.assertEqual(result.spawned_token.text, "図書館")
        self.assertEqual(len(result.state.world.active_tokens), 1)

    def test_no_valid_cell_keeps_single_pending_request(self):
        tiny = WorldState(grid=GridSize(1, 1), player_cell=Cell(0, 0))
        state = SpawnRuntimeState(tiny, ticks_since_spawn=1, pending_spawn=True)
        result = advance_spawn_runtime(state, make_config(), "明日", self.rng)
        self.assertIsNone(result.spawned_token)
        self.assertTrue(result.state.pending_spawn)

    def test_collection_preserves_pending_and_acquisition_order(self):
        world = add_token(self.world, WordToken("old", "学校", Cell(3, 2)))
        state = SpawnRuntimeState(
            world, ticks_since_spawn=2, pending_spawn=True,
            active_token_age_ticks=1,
        )
        moved = move_player_in_runtime(state, Direction.RIGHT)
        self.assertEqual(len(moved.move.collected), 1)
        self.assertEqual(moved.state.world.inventory[0].acquisition_order, 1)
        self.assertTrue(moved.state.pending_spawn)
        self.assertEqual(moved.state.active_token_age_ticks, 0)
        spawned = advance_spawn_runtime(moved.state, make_config(), "明日", self.rng)
        self.assertIsNotNone(spawned.spawned_token)

    def test_spawn_sides_must_be_opposite(self):
        with self.assertRaises(SpawnRuntimeError):
            make_config(spawn_sides=(SpawnSide.TOP, SpawnSide.LEFT))

    def test_prototype_rejects_more_than_one_active_token(self):
        world = add_token(self.world, WordToken("a", "A", Cell(0, 0)))
        world = add_token(world, WordToken("b", "B", Cell(4, 4)))
        with self.assertRaises(SpawnRuntimeError):
            SpawnRuntimeState(world)

    def test_spawn_uses_configured_edges(self):
        result = advance_spawn_runtime(
            SpawnRuntimeState(self.world, ticks_since_spawn=1),
            make_config(), "学校", random.Random(4),
        )
        self.assertIsNotNone(result.spawned_token)
        self.assertIn(result.spawned_token.cell.y, (0, 4))

if __name__ == "__main__":
    unittest.main()
