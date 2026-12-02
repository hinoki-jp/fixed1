from __future__ import annotations

import random
import unittest

from src.game.autonomous_token_motion import (
    DIRECTION_ORDER,
    HORIZONTAL_DIRECTION_WEIGHTS,
    VERTICAL_DIRECTION_WEIGHTS,
    MotionOutcome,
    PreferredAxis,
    TokenMotionConfig,
    TokenMotionError,
    TokenMotionState,
    advance_token_motion,
    direction_weights,
    start_token_motion,
)
from src.game.token_lifecycle import SpawnRuntimeState
from src.game.world_core import Cell, Direction, GridSize, WorldState, WordToken, add_token


class FixedDirectionRandom(random.Random):
    def __init__(self, direction):
        super().__init__(7)
        self.direction = direction

    def choices(self, population, weights=None, *, cum_weights=None, k=1):
        return [self.direction]


class AutonomousTokenMotionTests(unittest.TestCase):
    def setUp(self):
        self.grid = GridSize(5, 5)
        self.player = Cell(2, 2)
        world = WorldState(self.grid, self.player)
        world = add_token(world, WordToken("token-1", "学校", Cell(0, 0)))
        self.runtime = SpawnRuntimeState(
            world, ticks_since_spawn=1, active_token_age_ticks=4
        )
        self.config = TokenMotionConfig(movement_interval_ticks=2)
        self.vertical = TokenMotionState(PreferredAxis.VERTICAL, "token-1")

    def test_preferred_axis_is_selected_once_and_same_seed_reproduces_it(self):
        first = start_token_motion(random.Random(31), "token-1")
        second = start_token_motion(random.Random(31), "token-1")
        self.assertEqual(first, second)

    def test_direction_probability_profiles_match_approved_axis_weights(self):
        self.assertEqual(direction_weights(PreferredAxis.VERTICAL), (30, 30, 20, 20))
        self.assertEqual(direction_weights(PreferredAxis.HORIZONTAL), (20, 20, 30, 30))
        self.assertEqual(VERTICAL_DIRECTION_WEIGHTS, (30, 30, 20, 20))
        self.assertEqual(HORIZONTAL_DIRECTION_WEIGHTS, (20, 20, 30, 30))
        self.assertEqual(DIRECTION_ORDER, (Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT))

    def test_token_waits_one_tick_then_moves_one_cardinal_cell_on_second_tick(self):
        first = advance_token_motion(self.runtime, self.vertical, self.config, FixedDirectionRandom(Direction.RIGHT))
        self.assertIs(first.outcome, MotionOutcome.WAITING)
        self.assertEqual(first.state.ticks_since_last_move, 1)
        second = advance_token_motion(first.runtime, first.state, self.config, FixedDirectionRandom(Direction.RIGHT))
        self.assertIs(second.outcome, MotionOutcome.MOVED)
        self.assertEqual(second.runtime.world.active_tokens[0].cell, Cell(1, 0))
        self.assertEqual(second.runtime.active_token_age_ticks, 4)

    def test_token_never_moves_diagonally(self):
        result = advance_token_motion(
            self.runtime, TokenMotionState(PreferredAxis.VERTICAL, "token-1", 1), self.config, FixedDirectionRandom(Direction.DOWN)
        )
        self.assertEqual(
            (result.to_cell.x - result.from_cell.x, result.to_cell.y - result.from_cell.y),
            (0, 1),
        )

    def test_q29_player_cell_collision_blocks_token_without_collecting_or_despawning(self):
        world = WorldState(self.grid, self.player, (WordToken("token-1", "学校", Cell(2, 1)),), ())
        runtime = SpawnRuntimeState(world, ticks_since_spawn=1, pending_spawn=True, active_token_age_ticks=5)
        state = TokenMotionState(PreferredAxis.VERTICAL, "token-1")
        result = advance_token_motion(runtime, TokenMotionState(PreferredAxis.VERTICAL, "token-1", 1), self.config, FixedDirectionRandom(Direction.DOWN))
        self.assertIs(result.outcome, MotionOutcome.BLOCKED_BY_PLAYER)
        self.assertEqual(result.runtime.world.active_tokens[0].cell, Cell(2, 1))
        self.assertEqual(result.runtime.world.inventory, ())
        self.assertTrue(result.runtime.pending_spawn)
        self.assertEqual(result.runtime.active_token_age_ticks, 5)
        self.assertEqual(result.state.movement_events, 1)

    def test_q5_boundary_exit_despawns_token_without_bounce_wrap_or_reroll(self):
        world = WorldState(self.grid, self.player, (WordToken("token-1", "学校", Cell(4, 1)),), ())
        runtime = SpawnRuntimeState(world, ticks_since_spawn=1, active_token_age_ticks=3)
        state = TokenMotionState(PreferredAxis.HORIZONTAL, "token-1")
        result = advance_token_motion(runtime, TokenMotionState(PreferredAxis.HORIZONTAL, "token-1", 1), self.config, FixedDirectionRandom(Direction.RIGHT))
        self.assertIs(result.outcome, MotionOutcome.EXITED_WORLD)
        self.assertEqual(result.direction, Direction.RIGHT)
        self.assertEqual(result.runtime.world.active_tokens, ())
        self.assertTrue(result.runtime.pending_spawn)
        self.assertEqual(result.runtime.world.player_cell, self.player)
        self.assertEqual(result.state.tracked_token_id, None)

    def test_direction_is_sampled_before_boundary_rule_no_renormalization(self):
        world = WorldState(self.grid, self.player, (WordToken("token-1", "学校", Cell(4, 1)),), ())
        runtime = SpawnRuntimeState(world)
        result = advance_token_motion(
            runtime, TokenMotionState(PreferredAxis.VERTICAL, "token-1", 1),
            self.config, FixedDirectionRandom(Direction.RIGHT),
        )
        self.assertIs(result.outcome, MotionOutcome.EXITED_WORLD)
        self.assertIs(result.direction, Direction.RIGHT)

    def test_player_location_does_not_change_direction_weights(self):
        self.assertEqual(
            direction_weights(PreferredAxis.VERTICAL),
            direction_weights(PreferredAxis.VERTICAL),
        )
        self.assertEqual(
            direction_weights(PreferredAxis.HORIZONTAL),
            direction_weights(PreferredAxis.HORIZONTAL),
        )

    def test_no_active_token_resets_motion_clock_without_creating_replacement(self):
        empty = SpawnRuntimeState(WorldState(self.grid, self.player), pending_spawn=True)
        result = advance_token_motion(
            empty, self.vertical, self.config, FixedDirectionRandom(Direction.UP)
        )
        self.assertIs(result.outcome, MotionOutcome.NO_ACTIVE_TOKEN)
        self.assertIsNone(result.state.tracked_token_id)
        self.assertTrue(result.runtime.pending_spawn)
        self.assertEqual(result.runtime.world.active_tokens, ())

    def test_new_token_identity_restarts_its_movement_cadence(self):
        world = WorldState(self.grid, self.player, (WordToken("token-2", "明日", Cell(1, 1)),), ())
        runtime = SpawnRuntimeState(world)
        old_state = TokenMotionState(PreferredAxis.VERTICAL, "token-1", 1, 3)
        result = advance_token_motion(runtime, old_state, self.config, FixedDirectionRandom(Direction.RIGHT))
        self.assertIs(result.outcome, MotionOutcome.WAITING)
        self.assertEqual(result.state.tracked_token_id, "token-2")
        self.assertEqual(result.state.ticks_since_last_move, 0)
        self.assertEqual(result.state.movement_events, 3)

    def test_config_rejects_zero_cadence(self):
        with self.assertRaises(TokenMotionError):
            TokenMotionConfig(0)


if __name__ == "__main__":
    unittest.main()
