"""Deterministic JSON serialization for immutable evaluation contract models."""

from __future__ import annotations

import json
import types
from dataclasses import asdict, is_dataclass
from typing import Any, Literal, Union, get_args, get_origin, get_type_hints

from .validation import canonical_json_value


def model_to_dict(model: Any) -> dict[str, Any]:
    if not is_dataclass(model):
        raise TypeError("model_to_dict expects a dataclass instance")
    return asdict(model)


def model_to_json(model: Any) -> str:
    return canonical_json_value(model_to_dict(model), type(model).__name__)


def _decode(value: Any, annotation: Any, field: str) -> Any:
    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Literal:
        if value not in args:
            raise ValueError(f"{field} must be one of {args}")
        return value
    if origin is tuple:
        if not isinstance(value, (list, tuple)):
            raise ValueError(f"{field} must be an immutable tuple or JSON array")
        item_type = args[0] if args else Any
        return tuple(_decode(item, item_type, f"{field} item") for item in value)
    if origin in (Union, types.UnionType):
        if value is None and type(None) in args:
            return None
        errors = []
        for option in args:
            if option is type(None):
                continue
            try:
                return _decode(value, option, field)
            except (TypeError, ValueError) as exc:
                errors.append(str(exc))
        raise ValueError(f"{field} does not match any allowed type: {'; '.join(errors)}")
    if isinstance(annotation, type) and is_dataclass(annotation):
        if not isinstance(value, dict):
            raise ValueError(f"{field} must be a JSON object")
        return model_from_dict(annotation, value)
    if annotation is Any:
        return value
    if annotation is float and isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if annotation is int and isinstance(value, int) and not isinstance(value, bool):
        return value
    if annotation is str and isinstance(value, str):
        return value
    if annotation is bool and isinstance(value, bool):
        return value
    if annotation is dict and isinstance(value, dict):
        return value
    if annotation is None or annotation is type(None):
        if value is None:
            return None
    if annotation is type(value):
        return value
    raise ValueError(f"{field} has an incompatible JSON value")


def model_from_dict(model_type: type, payload: dict[str, Any]) -> Any:
    if not isinstance(payload, dict):
        raise ValueError(f"{model_type.__name__} payload must be a JSON object")
    hints = get_type_hints(model_type)
    known = set(hints)
    unknown = set(payload) - known
    if unknown:
        raise ValueError(f"{model_type.__name__} contains unknown fields: {sorted(unknown)}")
    decoded = {
        name: _decode(value, hints[name], f"{model_type.__name__}.{name}")
        for name, value in payload.items()
    }
    try:
        return model_type(**decoded)
    except TypeError as exc:
        raise ValueError(f"{model_type.__name__} payload is missing or has invalid constructor fields") from exc


def model_from_json(model_type: type, raw: str) -> Any:
    if not isinstance(raw, str) or not raw:
        raise ValueError("serialized model must be a non-empty string")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("serialized model must contain valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("serialized model must encode a JSON object")
    if canonical_json_value(payload, model_type.__name__) != raw:
        raise ValueError("serialized model must use canonical JSON serialization")
    return model_from_dict(model_type, payload)


class JsonContractMixin:
    """Mixin adding canonical JSON round-trip helpers to frozen dataclasses."""

    def to_dict(self) -> dict[str, Any]:
        return model_to_dict(self)

    def to_json(self) -> str:
        return model_to_json(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]):
        return model_from_dict(cls, payload)

    @classmethod
    def from_json(cls, raw: str):
        return model_from_json(cls, raw)
