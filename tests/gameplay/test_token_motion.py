"""Tests for cardinal Manhattan Token movement."""
import unittest

from src.game.token_motion import (
    TokenMotionError,
    TokenPathPolicy,
    move_tokens_toward_player,
    next_token_cell,
)
from src.game.world_core import Cell, GridSize, WorldState, WordToken, add_token


class TokenMotionTests(unittest.TestCase):
    def setUp(self):
        self.grid = GridSize(5, 5)
        self.player = Cell(2, 2)

    def test_token_moves_one_cardinal_cell_toward_player(self):
        self.assertEqual(next_token_cell(Cell(4, 2), self.player, self.grid), Cell(3, 2))
        self.assertEqual(next_token_cell(Cell(2, 4), self.player, self.grid), Cell(2, 3))

    def test_diagonal_route_uses_configured_axis_priority(self):
        token = Cell(4, 4)
        horizontal_first = TokenPathPolicy(("horizontal", "vertical"))
        vertical_first = TokenPathPolicy(("vertical", "horizontal"))
        self.assertEqual(
            next_token_cell(token, self.player, self.grid, horizontal_first),
            Cell(3, 4),
        )
        self.assertEqual(
            next_token_cell(token, self.player, self.grid, vertical_first),
            Cell(4, 3),
        )

    def test_each_step_reduces_manhattan_distance_by_one(self):
        current = Cell(4, 4)
        for _ in range(3):
            following = next_token_cell(current, self.player, self.grid)
            self.assertIsNotNone(following)
            before = abs(current.x - self.player.x) + abs(current.y - self.player.y)
            after = abs(following.x - self.player.x) + abs(following.y - self.player.y)
            self.assertEqual(after, before - 1)
            current = following
        self.assertEqual(current, Cell(2, 3))

    def test_token_stops_in_any_of_eight_neighbor_cells(self):
        neighbors = (
            Cell(1, 1), Cell(2, 1), Cell(3, 1),
            Cell(1, 2),             Cell(3, 2),
            Cell(1, 3), Cell(2, 3), Cell(3, 3),
        )
        for cell in neighbors:
            with self.subTest(cell=cell):
                self.assertIsNone(next_token_cell(cell, self.player, self.grid))

    def test_token_never_steps_onto_player_cell(self):
        self.assertIsNone(next_token_cell(Cell(3, 2), self.player, self.grid))

    def test_world_motion_preserves_player_and_inventory(self):
        state = WorldState(grid=self.grid, player_cell=self.player)
        state = add_token(state, WordToken("tok-1", "学校", Cell(4, 2)))
        result = move_tokens_toward_player(state)
        self.assertEqual(result.player_cell, self.player)
        self.assertEqual(result.inventory, ())
        self.assertEqual(result.active_tokens[0].cell, Cell(3, 2))

    def test_token_motion_does_not_collect(self):
        state = WorldState(grid=self.grid, player_cell=self.player)
        state = add_token(state, WordToken("tok-1", "学校", Cell(3, 3)))
        result = move_tokens_toward_player(state)
        self.assertEqual(len(result.active_tokens), 1)
        self.assertEqual(result.inventory, ())

    def test_invalid_axis_priority_is_rejected(self):
        with self.assertRaises(TokenMotionError):
            TokenPathPolicy(("horizontal", "horizontal"))


if __name__ == "__main__":
    unittest.main()
