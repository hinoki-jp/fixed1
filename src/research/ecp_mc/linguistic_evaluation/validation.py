"""Validation primitives for the standalone linguistic evaluation contracts."""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from typing import Any

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def require_non_empty_string(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def require_optional_string(value: Any, field: str) -> None:
    if value is not None:
        require_non_empty_string(value, field)


def require_enum_string(value: Any, allowed: set[str] | frozenset[str], field: str) -> None:
    require_non_empty_string(value, field)
    if value not in allowed:
        raise ValueError(f"unsupported {field}: {value}")


def require_positive_int(value: Any, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field} must be a positive integer")


def require_non_negative_int(value: Any, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{field} must be a non-negative integer")


def require_sha256(value: Any, field: str) -> None:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")


def require_optional_sha256(value: Any, field: str) -> None:
    if value is not None:
        require_sha256(value, field)


def canonical_json_value(value: Any, field: str = "JSON value") -> str:
    """Serialize JSON-compatible values deterministically and reject NaN/Infinity."""
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain JSON-compatible values") from exc


def canonical_json_object(value: Any, field: str = "JSON object") -> str:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a JSON object")
    return canonical_json_value(value, field)


def require_canonical_json(value: Any, field: str = "JSON value") -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty canonical JSON string")
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{field} must contain valid JSON") from exc
    if canonical_json_value(parsed, field) != value:
        raise ValueError(f"{field} must use canonical JSON serialization")


def require_canonical_json_object(value: Any, field: str = "JSON object") -> None:
    require_canonical_json(value, field)
    if not isinstance(json.loads(value), dict):
        raise ValueError(f"{field} must encode a JSON object")


def require_tuple(value: Any, field: str) -> None:
    if not isinstance(value, tuple):
        raise ValueError(f"{field} must be an immutable tuple")


def require_string_tuple(
    value: Any, field: str, *, allow_empty: bool = True, unique: bool = False
) -> None:
    require_tuple(value, field)
    if not allow_empty and not value:
        raise ValueError(f"{field} must not be empty")
    for item in value:
        require_non_empty_string(item, f"{field} item")
    if unique and len(value) != len(set(value)):
        raise ValueError(f"{field} items must be unique")


def require_distinct(values: tuple[Any, ...], field: str, key) -> None:
    require_tuple(values, field)
    keys = [key(item) for item in values]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{field} must not contain duplicate identities")


def require_timezone_aware_iso8601(value: Any, field: str) -> None:
    require_non_empty_string(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone")


def require_ordered_timestamps(started_at: str, completed_at: str, field: str) -> None:
    require_timezone_aware_iso8601(started_at, "started_at")
    require_timezone_aware_iso8601(completed_at, "completed_at")
    start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    end = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))
    if end < start:
        raise ValueError(f"{field}: completed_at cannot precede started_at")


def require_non_negative_number(value: Any, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a non-negative number")
    if not math.isfinite(float(value)) or value < 0:
        raise ValueError(f"{field} must be a finite non-negative number")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
