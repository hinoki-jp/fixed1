"""Presentation-only interpolation metadata for autonomous Token movement.

The authoritative World remains Cell-based. This module only turns the latest
movement event into a short-lived animation descriptor for the Test Lab UI.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime


class TokenMotionPresentationError(ValueError):
    """Invalid event data cannot be used to build a safe animation."""


ANIMATABLE_OUTCOMES = {"MOVED", "EXITED_WORLD"}
KNOWN_MOTION_OUTCOMES = ANIMATABLE_OUTCOMES | {"BLOCKED_BY_PLAYER"}


def _cell(value, field_name: str) -> tuple[int, int]:
    if (
        not isinstance(value, (list, tuple))
        or len(value) != 2
        or any(type(part) is not int for part in value)
    ):
        raise TokenMotionPresentationError(f"{field_name} must be a pair of integer coordinates")
    return value[0], value[1]


def _epoch_milliseconds(value) -> int:
    if not isinstance(value, str) or not value.strip():
        raise TokenMotionPresentationError("event timestamp must be a non-empty ISO timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TokenMotionPresentationError("event timestamp must be valid ISO format") from exc
    if parsed.tzinfo is None:
        raise TokenMotionPresentationError("event timestamp must include a timezone")
    return int(parsed.timestamp() * 1000)


def build_token_motion_frame(
    events: Sequence[Mapping],
    active_token_id: str | None,
    now_epoch_ms: int,
    duration_ms: int = 450,
) -> dict | None:
    """Return a current, presentation-only movement frame or None.

    MOVED animates only while the same Token remains active. EXITED_WORLD may
    animate only when no replacement Token is currently active. Q29 blocks
    never animate. Expired animations are omitted so the UI snaps to the
    authoritative World state.
    """
    if isinstance(events, (str, bytes)) or not isinstance(events, Sequence):
        raise TokenMotionPresentationError("events must be a sequence")
    if active_token_id is not None and (
        not isinstance(active_token_id, str) or not active_token_id.strip()
    ):
        raise TokenMotionPresentationError("active_token_id must be non-empty when supplied")
    if type(now_epoch_ms) is not int or now_epoch_ms < 0:
        raise TokenMotionPresentationError("now_epoch_ms must be a non-negative integer")
    if type(duration_ms) is not int or duration_ms < 1:
        raise TokenMotionPresentationError("duration_ms must be a positive integer")

    latest = None
    for event in reversed(events):
        if not isinstance(event, Mapping):
            raise TokenMotionPresentationError("each event must be a mapping")
        details = event.get("details", {})
        if not isinstance(details, Mapping):
            raise TokenMotionPresentationError("event details must be a mapping")
        outcome = details.get("motion_outcome")
        if outcome is not None and not isinstance(outcome, str):
            raise TokenMotionPresentationError("motion_outcome must be a string")
        if outcome in KNOWN_MOTION_OUTCOMES:
            latest = (event, details, outcome)
            break

    if latest is None:
        return None

    event, details, outcome = latest
    if outcome == "BLOCKED_BY_PLAYER":
        return None

    token_id = details.get("motion_token_id")
    if not isinstance(token_id, str) or not token_id.strip():
        raise TokenMotionPresentationError("animatable movement requires motion_token_id")

    if outcome == "MOVED" and active_token_id != token_id:
        return None
    if outcome == "EXITED_WORLD" and active_token_id is not None:
        return None

    from_cell = _cell(details.get("motion_from_cell"), "motion_from_cell")
    to_cell = _cell(details.get("motion_to_cell"), "motion_to_cell")
    started_at = _epoch_milliseconds(event.get("at"))
    elapsed = max(0, now_epoch_ms - started_at)
    if elapsed >= duration_ms:
        return None

    token_text = details.get("motion_token_text")
    if token_text is not None and not isinstance(token_text, str):
        raise TokenMotionPresentationError("motion_token_text must be a string")

    return {
        "token_id": token_id,
        "text": token_text,
        "from_cell": list(from_cell),
        "to_cell": list(to_cell),
        "started_at_epoch_ms": started_at,
        "duration_ms": duration_ms,
        "outcome": outcome,
    }
