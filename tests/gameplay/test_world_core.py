"""Focused tests for stationary Tokens and Player-driven acquisition."""
import unittest

from src.game.world_core import (
    Cell, Direction, GridSize, WorldState, WorldStateError, WordToken,
    add_token, move_player, token_enters_stop_zone,
)


class WorldCoreTests(unittest.TestCase):
    def setUp(self):
        self.state = WorldState(grid=GridSize(5, 5), player_cell=Cell(2, 2))

    def test_player_moves_in_four_cardinal_directions(self):
        expected = {
            Direction.UP: Cell(2, 1), Direction.DOWN: Cell(2, 3),
            Direction.LEFT: Cell(1, 2), Direction.RIGHT: Cell(3, 2),
        }
        for direction, cell in expected.items():
            with self.subTest(direction=direction):
                result = move_player(self.state, direction)
                self.assertTrue(result.moved)
                self.assertEqual(result.state.player_cell, cell)

    def test_diagonal_movement_is_not_a_supported_action(self):
        with self.assertRaises(WorldStateError):
            move_player(self.state, "up-left")

    def test_world_boundary_prevents_movement_outside_grid(self):
        edge = WorldState(grid=GridSize(5, 5), player_cell=Cell(0, 0))
        result = move_player(edge, Direction.LEFT)
        self.assertFalse(result.moved)
        self.assertEqual(result.state, edge)

    def test_player_walks_to_stationary_token_and_collects_on_exact_cell(self):
        state = add_token(self.state, WordToken("tok-1", "学校", Cell(4, 2)))
        first_step = move_player(state, Direction.RIGHT)
        self.assertTrue(first_step.moved)
        self.assertEqual(first_step.state.player_cell, Cell(3, 2))
        self.assertEqual(first_step.collected, ())
        self.assertEqual(first_step.state.active_tokens[0].cell, Cell(4, 2))

        second_step = move_player(first_step.state, Direction.RIGHT)
        self.assertEqual(second_step.state.player_cell, Cell(4, 2))
        self.assertEqual(second_step.state.active_tokens, ())
        self.assertEqual(len(second_step.collected), 1)
        self.assertEqual(second_step.collected[0].text, "学校")
        self.assertEqual(second_step.collected[0].acquisition_order, 1)

    def test_passing_near_token_does_not_collect_it(self):
        state = add_token(self.state, WordToken("tok-1", "学校", Cell(4, 2)))
        result = move_player(state, Direction.UP)
        self.assertEqual(result.collected, ())
        self.assertEqual(len(result.state.active_tokens), 1)
        self.assertEqual(result.state.active_tokens[0].cell, Cell(4, 2))

    def test_acquisition_order_is_independent_and_monotonic(self):
        state = add_token(self.state, WordToken("tok-1", "学校", Cell(4, 2)))
        state = add_token(state, WordToken("tok-2", "明日", Cell(4, 4)))
        first = move_player(state, Direction.RIGHT)
        first = move_player(first.state, Direction.RIGHT)
        second = move_player(first.state, Direction.DOWN)
        second = move_player(second.state, Direction.DOWN)
        self.assertEqual([entry.acquisition_order for entry in second.state.inventory], [1, 2])
        self.assertEqual([entry.text for entry in second.state.inventory], ["学校", "明日"])

    def test_spawn_is_rejected_in_each_of_eight_neighbor_cells(self):
        neighbors = (
            Cell(1, 1), Cell(2, 1), Cell(3, 1),
            Cell(1, 2),             Cell(3, 2),
            Cell(1, 3), Cell(2, 3), Cell(3, 3),
        )
        for index, cell in enumerate(neighbors):
            with self.subTest(cell=cell):
                with self.assertRaises(WorldStateError):
                    add_token(self.state, WordToken(f"near-{index}", "語", cell))

    def test_spawn_is_rejected_on_player_cell(self):
        with self.assertRaises(WorldStateError):
            add_token(self.state, WordToken("same-cell", "語", Cell(2, 2)))

    def test_existing_token_can_become_adjacent_as_player_approaches(self):
        state = add_token(self.state, WordToken("tok-1", "学校", Cell(4, 2)))
        result = move_player(state, Direction.RIGHT)
        self.assertTrue(token_enters_stop_zone(result.state.active_tokens[0].cell, result.state.player_cell))
        self.assertEqual(result.collected, ())

    def test_stop_zone_predicate_is_exactly_the_eight_neighbor_cells(self):
        player = Cell(2, 2)
        neighbors = (
            Cell(1, 1), Cell(2, 1), Cell(3, 1),
            Cell(1, 2),             Cell(3, 2),
            Cell(1, 3), Cell(2, 3), Cell(3, 3),
        )
        for cell in neighbors:
            with self.subTest(cell=cell):
                self.assertTrue(token_enters_stop_zone(cell, player))
        self.assertFalse(token_enters_stop_zone(Cell(2, 2), player))
        self.assertFalse(token_enters_stop_zone(Cell(4, 2), player))
        self.assertFalse(token_enters_stop_zone(Cell(2, 4), player))

    def test_world_core_supports_larger_grid_without_changing_rules(self):
        large = WorldState(grid=GridSize(15, 15), player_cell=Cell(7, 7))
        result = move_player(large, Direction.RIGHT)
        self.assertEqual(result.state.player_cell, Cell(8, 7))

    def test_invalid_grid_and_duplicate_token_identity_are_rejected(self):
        with self.assertRaises(WorldStateError):
            GridSize(0, 5)
        state = add_token(self.state, WordToken("tok-1", "学校", Cell(4, 2)))
        with self.assertRaises(WorldStateError):
            add_token(state, WordToken("tok-1", "明日", Cell(2, 4)))


if __name__ == "__main__":
    unittest.main()
