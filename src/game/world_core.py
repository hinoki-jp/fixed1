"""Engine-agnostic grid movement and word-token acquisition.

This module deliberately contains no rendering, timer, spawn scheduler, language
rules, or Scenario-schema changes. It models only the already-decided first
World interactions and is suitable for deterministic unit testing.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class WorldStateError(ValueError):
    """Raised when a World state or action violates its structural contract."""


@dataclass(frozen=True, order=True)
class Cell:
    x: int
    y: int

    def __post_init__(self) -> None:
        if type(self.x) is not int or type(self.y) is not int:
            raise WorldStateError("Cell coordinates must be integers")


@dataclass(frozen=True)
class GridSize:
    width: int = 5
    height: int = 5

    def __post_init__(self) -> None:
        if type(self.width) is not int or type(self.height) is not int:
            raise WorldStateError("Grid dimensions must be integers")
        if self.width < 1 or self.height < 1:
            raise WorldStateError("Grid dimensions must be positive")

    def contains(self, cell: Cell) -> bool:
        return 0 <= cell.x < self.width and 0 <= cell.y < self.height


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


_DELTAS = {
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}


@dataclass(frozen=True)
class WordToken:
    token_id: str
    text: str
    cell: Cell

    def __post_init__(self) -> None:
        if not isinstance(self.token_id, str) or not self.token_id.strip():
            raise WorldStateError("token_id must be a non-empty string")
        if not isinstance(self.text, str) or not self.text.strip():
            raise WorldStateError("Token text must be a non-empty string")
        if not isinstance(self.cell, Cell):
            raise WorldStateError("Token cell must be a Cell")


@dataclass(frozen=True)
class InventoryEntry:
    token_id: str
    text: str
    acquisition_order: int


@dataclass(frozen=True)
class WorldState:
    """Immutable World snapshot; acquisition order is not construction order."""

    grid: GridSize
    player_cell: Cell
    active_tokens: tuple[WordToken, ...] = ()
    inventory: tuple[InventoryEntry, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.grid, GridSize):
            raise WorldStateError("grid must be a GridSize")
        if not isinstance(self.player_cell, Cell) or not self.grid.contains(self.player_cell):
            raise WorldStateError("player_cell must be inside the World")
        if not isinstance(self.active_tokens, tuple) or not isinstance(self.inventory, tuple):
            raise WorldStateError("active_tokens and inventory must be tuples")

        token_ids = [token.token_id for token in self.active_tokens]
        token_ids.extend(item.token_id for item in self.inventory)
        if len(token_ids) != len(set(token_ids)):
            raise WorldStateError("Token IDs must be unique across World and Inventory")

        occupied: set[Cell] = set()
        for token in self.active_tokens:
            if not isinstance(token, WordToken):
                raise WorldStateError("active_tokens must contain WordToken records")
            if not self.grid.contains(token.cell):
                raise WorldStateError(f"Token {token.token_id!r} is outside the World")
            if token.cell == self.player_cell:
                raise WorldStateError("A live Token cannot occupy the player's Cell")
            if token.cell in occupied:
                raise WorldStateError("Only one live Token may occupy a Cell")
            occupied.add(token.cell)

        orders = [item.acquisition_order for item in self.inventory]
        if orders != list(range(1, len(orders) + 1)):
            raise WorldStateError("Inventory acquisition_order must be contiguous from 1")


@dataclass(frozen=True)
class MoveResult:
    state: WorldState
    moved: bool
    collected: tuple[InventoryEntry, ...] = ()


def token_enters_stop_zone(token_cell: Cell, player_cell: Cell) -> bool:
    """Return true for one of the eight neighboring Cells around the player.

    This is a Chebyshev-distance check. It does not collect the Token and does
    not make the Token an obstacle.
    """
    dx = abs(token_cell.x - player_cell.x)
    dy = abs(token_cell.y - player_cell.y)
    return max(dx, dy) == 1


def add_token(state: WorldState, token: WordToken) -> WorldState:
    """Place a Token without changing the player's position or Inventory."""
    if not isinstance(token, WordToken):
        raise TypeError("token must be a WordToken")
    if not state.grid.contains(token.cell):
        raise WorldStateError("Token position is outside the World")
    if token.cell == state.player_cell:
        raise WorldStateError("Token cannot spawn on the player's Cell")
    if any(existing.token_id == token.token_id for existing in state.active_tokens):
        raise WorldStateError(f"Duplicate active token_id: {token.token_id!r}")
    if any(item.token_id == token.token_id for item in state.inventory):
        raise WorldStateError(f"Token was already acquired: {token.token_id!r}")
    if any(existing.cell == token.cell for existing in state.active_tokens):
        raise WorldStateError("Another live Token already occupies that Cell")
    return WorldState(
        grid=state.grid,
        player_cell=state.player_cell,
        active_tokens=(*state.active_tokens, token),
        inventory=state.inventory,
    )


def move_player(state: WorldState, direction: Direction) -> MoveResult:
    """Move one Cell in a cardinal direction and collect by walk-over.

    Tokens do not block movement. A Token is acquired only when the player
    enters its exact Cell. Diagonal movement and out-of-bounds movement are
    not permitted.
    """
    if not isinstance(direction, Direction):
        raise WorldStateError("direction must be a Direction")

    dx, dy = _DELTAS[direction]
    destination = Cell(state.player_cell.x + dx, state.player_cell.y + dy)
    if not state.grid.contains(destination):
        return MoveResult(state=state, moved=False)

    found = tuple(token for token in state.active_tokens if token.cell == destination)
    remaining = tuple(token for token in state.active_tokens if token.cell != destination)
    acquired = tuple(
        InventoryEntry(
            token_id=token.token_id,
            text=token.text,
            acquisition_order=len(state.inventory) + index + 1,
        )
        for index, token in enumerate(found)
    )
    next_state = WorldState(
        grid=state.grid,
        player_cell=destination,
        active_tokens=remaining,
        inventory=(*state.inventory, *acquired),
    )
    return MoveResult(state=next_state, moved=True, collected=acquired)
