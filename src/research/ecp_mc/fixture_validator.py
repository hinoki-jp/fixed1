"""Fail-closed structural validation for research-only composition fixtures."""
from __future__ import annotations
from .grapheme_segmenter import segment_graphemes
from .models.turn import TurnBlueprint

ALLOWED_ROLES = {"REQUIRED", "ALTERNATIVE", "DECOY", "UNASSIGNED"}
ALLOWED_PUNCTUATION = {"、", "。"}
ALLOWED_PLACEMENT = {"REQUIRED", "OPTIONAL", "ALTERNATIVE", "POSITION_CONSTRAINED"}

def validate_blueprint(blueprint: TurnBlueprint) -> list[str]:
    issues: list[str] = []
    item_ids: set[str] = set()
    total_clusters = 0
    for item in blueprint.character_items:
        if not isinstance(item, dict):
            issues.append("character item must be an object")
            continue
        item_id, text = item.get("item_id"), item.get("text")
        if not item_id or item_id in item_ids:
            issues.append(f"character item ID missing or duplicated: {item_id!r}")
            continue
        item_ids.add(item_id)
        if not isinstance(text, str) or not text:
            issues.append(f"character item {item_id!r} has empty/non-string text")
            continue
        if not isinstance(item.get("provenance", {}), dict):
            issues.append(f"character item {item_id!r} provenance must be an object")
        if item.get("origin_ref") is not None and not isinstance(item.get("origin_ref"), str):
            issues.append(f"character item {item_id!r} origin_ref must be a string")
        try:
            clusters = segment_graphemes(text)
        except Exception as exc:
            issues.append(f"character item {item_id!r} cannot be segmented: {exc}")
            continue
        total_clusters += len(clusters)
        if any(cluster in ALLOWED_PUNCTUATION for cluster in clusters):
            issues.append(f"character item {item_id!r} embeds punctuation; declare punctuation separately")
        role = item.get("source_role", "UNASSIGNED")
        if role not in ALLOWED_ROLES:
            issues.append(f"character item {item_id!r} has invalid task-scoped role {role!r}")
        applicable = item.get("applicable_pattern_ids", [])
        if not isinstance(applicable, list):
            issues.append(f"character item {item_id!r} applicable_pattern_ids must be a list")
        elif role != "UNASSIGNED" and not applicable:
            issues.append(f"task-scoped role on {item_id!r} requires explicit applicable_pattern_ids")

    punctuation_ids: set[str] = set()
    for item in blueprint.punctuation_items:
        if not isinstance(item, dict):
            issues.append("punctuation item must be an object")
            continue
        item_id = item.get("item_id")
        if not item_id or item_id in punctuation_ids:
            issues.append(f"punctuation item ID missing or duplicated: {item_id!r}")
            continue
        punctuation_ids.add(item_id)
        if item.get("mark") not in ALLOWED_PUNCTUATION:
            issues.append(f"unsupported Pilot punctuation mark: {item.get('mark')!r}")
        if item.get("placement_rule", "POSITION_CONSTRAINED") not in ALLOWED_PLACEMENT:
            issues.append(f"punctuation item {item_id!r} has invalid placement_rule")
        position = item.get("position", 0)
        if not isinstance(position, int) or isinstance(position, bool) or not 0 <= position <= total_clusters:
            issues.append(f"punctuation item {item_id!r} has invalid position")
        if not isinstance(item.get("applicable_pattern_ids", []), list):
            issues.append(f"punctuation item {item_id!r} applicable_pattern_ids must be a list")
        if item.get("provenance_ref") is not None and not isinstance(item.get("provenance_ref"), str):
            issues.append(f"punctuation item {item_id!r} provenance_ref must be a string")

    pattern_ids: set[str] = set()
    for pattern in blueprint.patterns:
        if not isinstance(pattern, dict):
            issues.append("pattern must be an object")
            continue
        pattern_id = pattern.get("pattern_id")
        if not pattern_id or pattern_id in pattern_ids:
            issues.append(f"pattern ID missing or duplicated: {pattern_id!r}")
            continue
        pattern_ids.add(pattern_id)
        char_refs = pattern.get("character_item_ids", [])
        punct_refs = pattern.get("punctuation_item_ids", [])
        if not isinstance(char_refs, list) or not isinstance(punct_refs, list):
            issues.append(f"pattern {pattern_id!r} references must be lists")
            continue
        missing = set(char_refs) - item_ids
        if missing:
            issues.append(f"pattern {pattern_id!r} references unknown character items: {sorted(missing)}")
        missing_p = set(punct_refs) - punctuation_ids
        if missing_p:
            issues.append(f"pattern {pattern_id!r} references unknown punctuation items: {sorted(missing_p)}")

    for item in blueprint.character_items:
        if isinstance(item, dict) and isinstance(item.get("applicable_pattern_ids", []), list):
            for pattern_id in item.get("applicable_pattern_ids", []):
                if pattern_id not in pattern_ids:
                    issues.append(f"character item {item.get('item_id')!r} references unknown pattern {pattern_id!r}")
    for item in blueprint.punctuation_items:
        if isinstance(item, dict) and isinstance(item.get("applicable_pattern_ids", []), list):
            for pattern_id in item.get("applicable_pattern_ids", []):
                if pattern_id not in pattern_ids:
                    issues.append(f"punctuation item {item.get('item_id')!r} references unknown pattern {pattern_id!r}")
    if blueprint.selected_pattern_id and blueprint.selected_pattern_id not in pattern_ids:
        issues.append(f"selected pattern does not exist: {blueprint.selected_pattern_id!r}")
    return issues

def require_valid_blueprint(blueprint: TurnBlueprint) -> None:
    issues = validate_blueprint(blueprint)
    if issues:
        raise ValueError("invalid research fixture: " + "; ".join(issues))
