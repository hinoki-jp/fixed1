"""Fail-closed structural validation for research-only composition fixtures."""
from __future__ import annotations
from .grapheme_segmenter import segment_graphemes
from .models.turn import TurnBlueprint

ALLOWED_ROLES = {"REQUIRED", "ALTERNATIVE", "DECOY", "UNASSIGNED"}
ALLOWED_PUNCTUATION = {"、", "。", "…"}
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

        ordered_elements = pattern.get("ordered_elements")
        segments = pattern.get("segment_records")
        source_utterance = pattern.get("source_utterance")
        if ordered_elements is not None:
            if not isinstance(ordered_elements, list):
                issues.append(f"pattern {pattern_id!r} ordered_elements must be a list")
                continue
            element_text = {}
            element_ids = []
            for element in ordered_elements:
                if not isinstance(element, dict):
                    issues.append(f"pattern {pattern_id!r} ordered element must be an object")
                    continue
                element_id, text = element.get("element_id"), element.get("text")
                if not element_id or element_id in element_text or not isinstance(text, str):
                    issues.append(f"pattern {pattern_id!r} has missing/duplicate element ID or invalid text")
                    continue
                element_ids.append(element_id)
                element_text[element_id] = text
            if set(element_ids) != set(char_refs) | set(punct_refs):
                issues.append(f"pattern {pattern_id!r} ordered elements do not match character/punctuation inventory")
            if len(element_ids) != len(set(element_ids)):
                issues.append(f"pattern {pattern_id!r} ordered element IDs are duplicated")
        else:
            element_text = {}

        if segments is not None:
            if not isinstance(segments, list) or not segments:
                issues.append(f"pattern {pattern_id!r} segment_records must be a non-empty list")
                continue
            segment_ids = []
            reconstructed_segments = []
            covered_elements = []
            for segment in segments:
                if not isinstance(segment, dict):
                    issues.append(f"pattern {pattern_id!r} segment record must be an object")
                    continue
                segment_id = segment.get("segment_id")
                source_text = segment.get("source_text")
                segment_elements = segment.get("ordered_element_ids")
                if not segment_id or segment_id in segment_ids:
                    issues.append(f"pattern {pattern_id!r} has missing/duplicate segment ID")
                    continue
                segment_ids.append(segment_id)
                if not isinstance(source_text, str) or not isinstance(segment_elements, list):
                    issues.append(f"segment {segment_id!r} has invalid source_text/ordered_element_ids")
                    continue
                if element_text:
                    missing_segment_elements = set(segment_elements) - set(element_text)
                    if missing_segment_elements:
                        issues.append(f"segment {segment_id!r} references unknown elements: {sorted(missing_segment_elements)}")
                        continue
                    rebuilt = "".join(element_text[item_id] for item_id in segment_elements)
                    if rebuilt != source_text:
                        issues.append(f"segment {segment_id!r} does not reconstruct exact source_text")
                else:
                    rebuilt = segment.get("reconstructed_text")
                    if rebuilt != source_text:
                        issues.append(f"segment {segment_id!r} reconstructed_text differs from source_text")
                reconstructed_segments.append(source_text)
                covered_elements.extend(segment_elements)
            if element_text and (len(covered_elements) != len(set(covered_elements)) or
                                 set(covered_elements) != set(element_text)):
                issues.append(f"pattern {pattern_id!r} segments do not cover ordered elements exactly once")
            if source_utterance is not None and "".join(reconstructed_segments) != source_utterance:
                issues.append(f"pattern {pattern_id!r} ordered segments do not reconstruct source_utterance")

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
