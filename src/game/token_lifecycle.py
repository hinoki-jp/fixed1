"""Configurable Token lifetime and spawn scheduling."""
from __future__ import annotations
import random
from dataclasses import dataclass
from enum import Enum
from src.game.world_core import Cell, GridSize, MoveResult, WorldState, WordToken, add_token, move_player, Direction, token_enters_stop_zone

class SpawnRuntimeError(ValueError):
    """Invalid Encounter spawn configuration or state."""

class SpawnSide(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"

_OPPOSITE_SIDE = {
    SpawnSide.TOP: SpawnSide.BOTTOM,
    SpawnSide.BOTTOM: SpawnSide.TOP,
    SpawnSide.LEFT: SpawnSide.RIGHT,
    SpawnSide.RIGHT: SpawnSide.LEFT,
}

@dataclass(frozen=True)
class EncounterConfig:
    """Explicit tuning values; no unapproved gameplay defaults."""
    spawn_interval_ticks: int
    token_lifetime_ticks: int
    max_position_attempts: int
    spawn_sides: tuple[SpawnSide, SpawnSide]

    def __post_init__(self) -> None:
        for name in ("spawn_interval_ticks", "token_lifetime_ticks", "max_position_attempts"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise SpawnRuntimeError(f"{name} must be a positive integer")
        if (
            not isinstance(self.spawn_sides, tuple)
            or len(self.spawn_sides) != 2
            or any(not isinstance(side, SpawnSide) for side in self.spawn_sides)
            or self.spawn_sides[1] is not _OPPOSITE_SIDE[self.spawn_sides[0]]
        ):
            raise SpawnRuntimeError("spawn_sides must be a pair of opposite SpawnSide values")

@dataclass(frozen=True)
class SpawnRuntimeState:
    """Immutable lifecycle state wrapped around the World snapshot."""
    world: WorldState
    ticks_since_spawn: int = 0
    pending_spawn: bool = False
    active_token_age_ticks: int = 0
    next_token_number: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.world, WorldState):
            raise SpawnRuntimeError("world must be a WorldState")
        if len(self.world.active_tokens) > 1:
            raise SpawnRuntimeError("Prototype runtime supports one active Token")
        for name in ("ticks_since_spawn", "active_token_age_ticks"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise SpawnRuntimeError(f"{name} must be a non-negative integer")
        if type(self.next_token_number) is not int or self.next_token_number < 1:
            raise SpawnRuntimeError("next_token_number must be a positive integer")
        if type(self.pending_spawn) is not bool:
            raise SpawnRuntimeError("pending_spawn must be a bool")
        if not self.world.active_tokens and self.active_token_age_ticks != 0:
            raise SpawnRuntimeError("Token age must be zero when no Token is active")

@dataclass(frozen=True)
class SpawnTickResult:
    state: SpawnRuntimeState
    spawned_token: WordToken | None = None
    expired_token_id: str | None = None
    attempted_sides: tuple[SpawnSide, ...] = ()
    spawn_deferred: bool = False

@dataclass(frozen=True)
class RuntimeMoveResult:
    state: SpawnRuntimeState
    move: MoveResult

def _edge_cells(grid: GridSize, side: SpawnSide) -> list[Cell]:
    if side is SpawnSide.TOP:
        return [Cell(x, 0) for x in range(grid.width)]
    if side is SpawnSide.BOTTOM:
        return [Cell(x, grid.height - 1) for x in range(grid.width)]
    if side is SpawnSide.LEFT:
        return [Cell(0, y) for y in range(grid.height)]
    return [Cell(grid.width - 1, y) for y in range(grid.height)]

def _remove_active_token(world: WorldState) -> WorldState:
    return WorldState(
        grid=world.grid, player_cell=world.player_cell,
        active_tokens=(), inventory=world.inventory,
    )

def _try_spawn(state: SpawnRuntimeState, config: EncounterConfig, token_text: str,
               rng: random.Random):
    if not isinstance(token_text, str) or not token_text.strip():
        raise SpawnRuntimeError("token_text must be a non-empty Scenario-provided string")
    if not isinstance(rng, random.Random):
        raise SpawnRuntimeError("rng must be an injected random.Random instance")
    first_side = rng.choice(config.spawn_sides)
    ordered_sides = (first_side, _OPPOSITE_SIDE[first_side])
    attempted = []
    for side in ordered_sides:
        attempted.append(side)
        candidates = _edge_cells(state.world.grid, side)
        rng.shuffle(candidates)
        attempts = 0
        for cell in candidates:
            if attempts >= config.max_position_attempts:
                break
            attempts += 1
            if cell == state.world.player_cell:
                continue
            if token_enters_stop_zone(cell, state.world.player_cell):
                continue
            if any(token.cell == cell for token in state.world.active_tokens):
                continue
            token = WordToken(
                token_id=f"token-{state.next_token_number:06d}",
                text=token_text, cell=cell,
            )
            world = add_token(state.world, token)
            next_state = SpawnRuntimeState(
                world=world, ticks_since_spawn=0, pending_spawn=False,
                active_token_age_ticks=0,
                next_token_number=state.next_token_number + 1,
            )
            return next_state, token, tuple(attempted)
    next_state = SpawnRuntimeState(
        world=state.world, ticks_since_spawn=state.ticks_since_spawn,
        pending_spawn=True, active_token_age_ticks=0,
        next_token_number=state.next_token_number,
    )
    return next_state, None, tuple(attempted)

def advance_spawn_runtime(state: SpawnRuntimeState, config: EncounterConfig,
                          token_text: str, rng: random.Random) -> SpawnTickResult:
    """Advance one logical lifecycle tick; Tokens never move in this function.

    Caller owns tick cadence and Scenario-provided word selection. This function
    handles spawn timing, safe placement, age, expiration, and pending replacement.
    """
    if not isinstance(state, SpawnRuntimeState):
        raise SpawnRuntimeError("state must be a SpawnRuntimeState")
    if not isinstance(config, EncounterConfig):
        raise SpawnRuntimeError("config must be an EncounterConfig")
    if not isinstance(rng, random.Random):
        raise SpawnRuntimeError("rng must be an injected random.Random instance")

    world = state.world
    expired_id = None
    age = state.active_token_age_ticks
    elapsed = state.ticks_since_spawn
    pending = state.pending_spawn

    if world.active_tokens:
        age += 1
        elapsed += 1
        if age >= config.token_lifetime_ticks:
            expired_id = world.active_tokens[0].token_id
            world = _remove_active_token(world)
            age = 0
            pending = True
        elif elapsed >= config.spawn_interval_ticks:
            waiting = SpawnRuntimeState(
                world=world, ticks_since_spawn=elapsed, pending_spawn=True,
                active_token_age_ticks=age,
                next_token_number=state.next_token_number,
            )
            return SpawnTickResult(state=waiting, spawn_deferred=True)
        else:
            waiting = SpawnRuntimeState(
                world=world, ticks_since_spawn=elapsed, pending_spawn=pending,
                active_token_age_ticks=age,
                next_token_number=state.next_token_number,
            )
            return SpawnTickResult(state=waiting)
    else:
        elapsed += 1
        if not pending and elapsed < config.spawn_interval_ticks:
            waiting = SpawnRuntimeState(
                world=world, ticks_since_spawn=elapsed, pending_spawn=False,
                active_token_age_ticks=0,
                next_token_number=state.next_token_number,
            )
            return SpawnTickResult(state=waiting)
        pending = True

    ready = SpawnRuntimeState(
        world=world, ticks_since_spawn=elapsed, pending_spawn=pending,
        active_token_age_ticks=0, next_token_number=state.next_token_number,
    )
    spawned_state, token, sides = _try_spawn(ready, config, token_text, rng)
    return SpawnTickResult(
        state=spawned_state, spawned_token=token, expired_token_id=expired_id,
        attempted_sides=sides, spawn_deferred=token is None,
    )

def move_player_in_runtime(state: SpawnRuntimeState,
                           direction: Direction) -> RuntimeMoveResult:
    """Delegate four-direction movement and walk-over collection to World Core."""
    if not isinstance(state, SpawnRuntimeState):
        raise SpawnRuntimeError("state must be a SpawnRuntimeState")
    move = move_player(state.world, direction)
    collected = bool(move.collected)
    next_state = SpawnRuntimeState(
        world=move.state,
        ticks_since_spawn=state.ticks_since_spawn,
        pending_spawn=state.pending_spawn,
        active_token_age_ticks=(
            0 if collected or not move.state.active_tokens
            else state.active_token_age_ticks
        ),
        next_token_number=state.next_token_number,
    )
    return RuntimeMoveResult(state=next_state, move=move)
