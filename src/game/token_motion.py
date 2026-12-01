"""Deterministic cardinal movement for approaching word Tokens.

This module is independent of rendering, obstacles, timers, spawning, language
evaluation, and Scenario schema changes.
"""
from __future__ import annotations

from dataclasses import dataclass

from src.game.world_core import Cell, GridSize, WorldState, WordToken, token_enters_stop_zone


class TokenMotionError(ValueError):
    """Raised when a Token movement policy is invalid."""


@dataclass(frozen=True)
class TokenPathPolicy:
    """Shortest Manhattan path with an explicit deterministic axis tie-break."""

    axis_priority: tuple[str, str] = ("horizontal", "vertical")

    def __post_init__(self) -> None:
        if (
            not isinstance(self.axis_priority, tuple)
            or len(self.axis_priority) != 2
            or set(self.axis_priority) != {"horizontal", "vertical"}
        ):
            raise TokenMotionError(
                "axis_priority must contain horizontal and vertical exactly once"
            )


def next_token_cell(
    token_cell: Cell,
    player_cell: Cell,
    grid: GridSize,
    policy: TokenPathPolicy = TokenPathPolicy(),
) -> Cell | None:
    """Return one cardinal step toward the player, or None inside the stop zone.

    The route reduces Manhattan distance by exactly one. When both axes can
    reduce distance, axis_priority selects the first axis. The eight-neighbor
    stop zone is checked before moving, so a Token never occupies the player's
    Cell and never moves diagonally.
    """
    if not isinstance(token_cell, Cell) or not isinstance(player_cell, Cell):
        raise TokenMotionError("token_cell and player_cell must be Cells")
    if not isinstance(grid, GridSize):
        raise TokenMotionError("grid must be a GridSize")
    if not isinstance(policy, TokenPathPolicy):
        raise TokenMotionError("policy must be a TokenPathPolicy")
    if not grid.contains(token_cell) or not grid.contains(player_cell):
        raise TokenMotionError("Token and player must be inside the World")
    if token_cell == player_cell:
        raise TokenMotionError("Token cannot occupy the player's Cell")
    if token_enters_stop_zone(token_cell, player_cell):
        return None

    dx = player_cell.x - token_cell.x
    dy = player_cell.y - token_cell.y
    for axis in policy.axis_priority:
        if axis == "horizontal" and dx:
            candidate = Cell(token_cell.x + (1 if dx > 0 else -1), token_cell.y)
            if grid.contains(candidate):
                return candidate
        if axis == "vertical" and dy:
            candidate = Cell(token_cell.x, token_cell.y + (1 if dy > 0 else -1))
            if grid.contains(candidate):
                return candidate
    return None


def move_tokens_toward_player(
    state: WorldState,
    policy: TokenPathPolicy = TokenPathPolicy(),
) -> WorldState:
    """Advance each active Token by at most one cardinal Cell.

    Tokens remain non-blocking. Acquisition still occurs exclusively through
    move_player walk-over.
    """
    if not isinstance(state, WorldState):
        raise TokenMotionError("state must be a WorldState")

    moved: list[WordToken] = []
    occupied: set[Cell] = set()
    for token in state.active_tokens:
        destination = next_token_cell(token.cell, state.player_cell, state.grid, policy)
        cell = destination if destination is not None else token.cell
        if cell in occupied:
            raise TokenMotionError("Token movement would overlap another Token")
        occupied.add(cell)
        moved.append(WordToken(token.token_id, token.text, cell))

    return WorldState(
        grid=state.grid,
        player_cell=state.player_cell,
        active_tokens=tuple(moved),
        inventory=state.inventory,
    )
