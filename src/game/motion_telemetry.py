"""Encounter-level telemetry derived from the player-visible gameplay event log.

This module is an adapter-side reporting layer. It does not mutate World,
Token Motion, Spawn/Lifetime state, Scenario data, or evaluation evidence.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence


class MotionTelemetryError(ValueError):
    """Malformed gameplay event data cannot be summarized safely."""


DIRECTIONS = ("up", "down", "left", "right")
MOTION_OUTCOMES = {"MOVED", "BLOCKED_BY_PLAYER", "EXITED_WORLD"}


def build_motion_telemetry(events: Sequence[Mapping]) -> dict:
    """Build a deterministic, JSON-compatible Encounter summary.

    Movement selections are counted for all outcomes, including Q29 blocks and
    Q5 exits. Active duration is taken only from recorded lifecycle snapshots
    or explicit terminal-event metadata; this function never estimates time.
    """
    if isinstance(events, (str, bytes)) or not isinstance(events, Sequence):
        raise MotionTelemetryError("events must be a sequence of event mappings")

    direction_counts = {direction: 0 for direction in DIRECTIONS}
    tokens: dict[str, dict] = {}
    q5_exits: list[dict] = []
    in_bounds_moves = 0
    q29_blocks = 0
    walk_over_collections = 0
    preferred_axis = None

    def token_record(token_id: str, text: str | None = None) -> dict:
        if not isinstance(token_id, str) or not token_id.strip():
            raise MotionTelemetryError("token identifiers must be non-empty strings")
        record = tokens.setdefault(token_id, {
            "token_id": token_id,
            "text": None,
            "terminal_outcome": "ACTIVE",
            "active_duration_seconds": 0,
            "movement_events": 0,
        })
        if text is not None:
            if not isinstance(text, str):
                raise MotionTelemetryError("token text must be a string")
            record["text"] = text
        return record

    def update_duration(record: dict, value) -> None:
        if value is None:
            return
        if type(value) is not int or value < 0:
            raise MotionTelemetryError("active duration must be a non-negative integer")
        record["active_duration_seconds"] = max(record["active_duration_seconds"], value)

    for event in events:
        if not isinstance(event, Mapping):
            raise MotionTelemetryError("each event must be a mapping")
        state = event.get("state", {})
        details = event.get("details", {})
        if not isinstance(state, Mapping) or not isinstance(details, Mapping):
            raise MotionTelemetryError("event state and details must be mappings")

        active = state.get("active_token")
        if active is not None:
            if not isinstance(active, Mapping) or not active.get("token_id"):
                raise MotionTelemetryError("active_token must include token_id")
            active_record = token_record(active["token_id"], active.get("text"))
            update_duration(active_record, state.get("active_token_age_seconds"))

        action = event.get("action")
        spawned_id = details.get("spawned_token_id")
        spawned_text = details.get("spawned_text")
        if action == "game_started":
            spawned_id = details.get("initial_token_id")
            spawned_text = details.get("initial_token")
        if spawned_id is not None:
            token_record(spawned_id, spawned_text)

        expired_id = details.get("expired_token_id")
        if expired_id is not None:
            record = token_record(expired_id)
            update_duration(record, details.get("expired_token_age_seconds"))
            record["terminal_outcome"] = "EXPIRED"

        axis = details.get("preferred_axis")
        if axis is not None:
            if not isinstance(axis, str) or axis not in {"VERTICAL", "HORIZONTAL"}:
                raise MotionTelemetryError("preferred_axis is invalid")
            preferred_axis = axis

        outcome = details.get("motion_outcome")
        if outcome is not None and not isinstance(outcome, str):
            raise MotionTelemetryError("motion_outcome must be a string")
        motion_token_id = details.get("motion_token_id")
        direction = details.get("motion_direction")
        if outcome in MOTION_OUTCOMES:
            if motion_token_id is None:
                raise MotionTelemetryError("movement outcome requires motion_token_id")
            record = token_record(motion_token_id)
            record["movement_events"] += 1
            if direction not in DIRECTIONS:
                raise MotionTelemetryError("movement outcome requires a cardinal direction")
            direction_counts[direction] += 1

            if outcome == "MOVED":
                in_bounds_moves += 1
            elif outcome == "BLOCKED_BY_PLAYER":
                q29_blocks += 1
            elif outcome == "EXITED_WORLD":
                q5_exits.append({
                    "token_id": motion_token_id,
                    "direction": direction,
                    "prior_cell": details.get("motion_from_cell"),
                })
                update_duration(record, details.get("motion_active_duration_seconds"))
                record["terminal_outcome"] = "WORLD_EXIT"

        collected_ids = details.get("collected_token_ids", ())
        collected_texts = details.get("collected_texts", ())
        if not isinstance(collected_ids, (list, tuple)):
            raise MotionTelemetryError("collected_token_ids must be a sequence")
        if not isinstance(collected_texts, (list, tuple)):
            raise MotionTelemetryError("collected_texts must be a sequence")
        for index, token_id in enumerate(collected_ids):
            text = collected_texts[index] if index < len(collected_texts) else None
            record = token_record(token_id, text)
            update_duration(record, details.get("collected_active_duration_seconds"))
            record["terminal_outcome"] = "COLLECTED"
            walk_over_collections += 1

    return {
        "preferred_axis": preferred_axis,
        "direction_selection_counts": direction_counts,
        "in_bounds_moves": in_bounds_moves,
        "q29_blocked_moves": q29_blocks,
        "q5_world_exits": q5_exits,
        "player_walk_over_collections": walk_over_collections,
        "tokens": list(tokens.values()),
    }
