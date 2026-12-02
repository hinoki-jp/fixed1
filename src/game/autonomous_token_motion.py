"""Independent, weighted, cardinal Token movement for the bounded Grid prototype.

Tokens never pursue or react to Player position. The movement engine samples a
fixed Encounter direction distribution, advances one Cell per cadence event,
blocks a move into the Player's exact Cell, and despawns a Token that exits the
bounded World. Spawn/replacement and Player movement remain separate systems.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import random

from src.game.world_core import Cell, Direction, WorldState, WordToken
from src.game.token_lifecycle import SpawnRuntimeState


class TokenMotionError(ValueError):
    """Invalid autonomous Token movement state or configuration."""


class PreferredAxis(str, Enum):
    VERTICAL = "VERTICAL"
    HORIZONTAL = "HORIZONTAL"


class MotionOutcome(str, Enum):
    WAITING = "WAITING"
    NO_ACTIVE_TOKEN = "NO_ACTIVE_TOKEN"
    MOVED = "MOVED"
    BLOCKED_BY_PLAYER = "BLOCKED_BY_PLAYER"
    EXITED_WORLD = "EXITED_WORLD"


DIRECTION_ORDER = (
    Direction.UP,
    Direction.DOWN,
    Direction.LEFT,
    Direction.RIGHT,
)
VERTICAL_DIRECTION_WEIGHTS = (30, 30, 20, 20)
HORIZONTAL_DIRECTION_WEIGHTS = (20, 20, 30, 30)


@dataclass(frozen=True)
class TokenMotionConfig:
    """Initial 5x5 Test Lab cadence; not a production or larger-World speed."""

    movement_interval_ticks: int = 2

    def __post_init__(self) -> None:
        if type(self.movement_interval_ticks) is not int or self.movement_interval_ticks < 1:
            raise TokenMotionError("movement_interval_ticks must be a positive integer")


@dataclass(frozen=True)
class TokenMotionState:
    preferred_axis: PreferredAxis
    tracked_token_id: str | None = None
    ticks_since_last_move: int = 0
    movement_events: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.preferred_axis, PreferredAxis):
            raise TokenMotionError("preferred_axis must be PreferredAxis")
        if self.tracked_token_id is not None and (
            not isinstance(self.tracked_token_id, str) or not self.tracked_token_id.strip()
        ):
            raise TokenMotionError("tracked_token_id must be non-empty when supplied")
        for name in ("ticks_since_last_move", "movement_events"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise TokenMotionError(f"{name} must be a non-negative integer")


@dataclass(frozen=True)
class TokenMotionResult:
    runtime: SpawnRuntimeState
    state: TokenMotionState
    outcome: MotionOutcome
    direction: Direction | None = None
    token_id: str | None = None
    from_cell: Cell | None = None
    to_cell: Cell | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.runtime, SpawnRuntimeState):
            raise TokenMotionError("runtime must be SpawnRuntimeState")
        if not isinstance(self.state, TokenMotionState):
            raise TokenMotionError("state must be TokenMotionState")
        if not isinstance(self.outcome, MotionOutcome):
            raise TokenMotionError("outcome must be MotionOutcome")
        if self.direction is not None and not isinstance(self.direction, Direction):
            raise TokenMotionError("direction must be Direction when supplied")


def start_token_motion(
    rng: random.Random,
    active_token_id: str | None = None,
) -> TokenMotionState:
    """Choose one preferred axis uniformly and keep it fixed for the Encounter."""
    if not isinstance(rng, random.Random):
        raise TokenMotionError("rng must be an injected random.Random instance")
    return TokenMotionState(
        preferred_axis=rng.choice((PreferredAxis.VERTICAL, PreferredAxis.HORIZONTAL)),
        tracked_token_id=active_token_id,
    )


def direction_weights(axis: PreferredAxis) -> tuple[int, int, int, int]:
    if axis is PreferredAxis.VERTICAL:
        return VERTICAL_DIRECTION_WEIGHTS
    if axis is PreferredAxis.HORIZONTAL:
        return HORIZONTAL_DIRECTION_WEIGHTS
    raise TokenMotionError("axis must be PreferredAxis")


def _candidate(cell: Cell, direction: Direction) -> Cell:
    deltas = {
        Direction.UP: (0, -1),
        Direction.DOWN: (0, 1),
        Direction.LEFT: (-1, 0),
        Direction.RIGHT: (1, 0),
    }
    dx, dy = deltas[direction]
    return Cell(cell.x + dx, cell.y + dy)


def advance_token_motion(
    runtime: SpawnRuntimeState,
    state: TokenMotionState,
    config: TokenMotionConfig,
    rng: random.Random,
) -> TokenMotionResult:
    """Advance one logical second; move only when the configured cadence is due.

    The direction is selected from the full axis-weighted distribution before
    boundary and Player-cell rules are applied. No boundary filtering,
    renormalization, pathfinding, homing, or Player-aware direction weighting occurs.
    """
    if not isinstance(runtime, SpawnRuntimeState):
        raise TokenMotionError("runtime must be SpawnRuntimeState")
    if not isinstance(state, TokenMotionState):
        raise TokenMotionError("state must be TokenMotionState")
    if not isinstance(config, TokenMotionConfig):
        raise TokenMotionError("config must be TokenMotionConfig")
    if not isinstance(rng, random.Random):
        raise TokenMotionError("rng must be an injected random.Random instance")

    active = runtime.world.active_tokens
    if not active:
        idle = TokenMotionState(state.preferred_axis, None, 0, state.movement_events)
        return TokenMotionResult(runtime, idle, MotionOutcome.NO_ACTIVE_TOKEN)

    token = active[0]
    if state.tracked_token_id != token.token_id:
        fresh = TokenMotionState(
            state.preferred_axis, token.token_id, 0, state.movement_events
        )
        return TokenMotionResult(runtime, fresh, MotionOutcome.WAITING, token_id=token.token_id)

    elapsed = state.ticks_since_last_move + 1
    if elapsed < config.movement_interval_ticks:
        waiting = TokenMotionState(
            state.preferred_axis, token.token_id, elapsed, state.movement_events
        )
        return TokenMotionResult(runtime, waiting, MotionOutcome.WAITING, token_id=token.token_id)

    direction = rng.choices(
        DIRECTION_ORDER,
        weights=direction_weights(state.preferred_axis),
        k=1,
    )[0]
    destination = _candidate(token.cell, direction)
    next_state = TokenMotionState(
        state.preferred_axis,
        token.token_id,
        0,
        state.movement_events + 1,
    )

    if not runtime.world.grid.contains(destination):
        world = WorldState(
            grid=runtime.world.grid,
            player_cell=runtime.world.player_cell,
            active_tokens=(),
            inventory=runtime.world.inventory,
        )
        exited_runtime = SpawnRuntimeState(
            world=world,
            ticks_since_spawn=runtime.ticks_since_spawn,
            pending_spawn=True,
            active_token_age_ticks=0,
            next_token_number=runtime.next_token_number,
        )
        idle = TokenMotionState(
            state.preferred_axis, None, 0, state.movement_events + 1
        )
        return TokenMotionResult(
            exited_runtime, idle, MotionOutcome.EXITED_WORLD,
            direction, token.token_id, token.cell, destination,
        )

    if destination == runtime.world.player_cell:
        return TokenMotionResult(
            runtime, next_state, MotionOutcome.BLOCKED_BY_PLAYER,
            direction, token.token_id, token.cell, destination,
        )

    moved_token = WordToken(token.token_id, token.text, destination)
    world = WorldState(
        grid=runtime.world.grid,
        player_cell=runtime.world.player_cell,
        active_tokens=(moved_token,),
        inventory=runtime.world.inventory,
    )
    moved_runtime = SpawnRuntimeState(
        world=world,
        ticks_since_spawn=runtime.ticks_since_spawn,
        pending_spawn=runtime.pending_spawn,
        active_token_age_ticks=runtime.active_token_age_ticks,
        next_token_number=runtime.next_token_number,
    )
    return TokenMotionResult(
        moved_runtime, next_state, MotionOutcome.MOVED,
        direction, token.token_id, token.cell, destination,
    )
