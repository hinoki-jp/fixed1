"""Load explicit research fixture blueprints without inferring roles or boundaries."""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from .models.turn import TurnBlueprint

def load_blueprint(path: str | Path) -> TurnBlueprint:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("fixture root must be an object")
    return blueprint_from_dict(raw)

def blueprint_from_dict(raw: dict) -> TurnBlueprint:
    allowed = {
        "blueprint_id", "fixture_revision", "session_id", "dialogue_id", "turn_id",
        "speaker_id", "addressee_id", "character_items", "punctuation_items",
        "patterns", "source_status", "review_status", "scenario_id",
        "dialogue_revision", "turn_revision", "selected_pattern_id",
        "source_refs", "construction_history_ref",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown top-level fixture fields: {sorted(unknown)}")
    for field in ("character_items", "punctuation_items", "patterns", "source_refs"):
        if field in raw and not isinstance(raw[field], list):
            raise ValueError(f"{field} must be a list")
    return TurnBlueprint(
        blueprint_id=raw["blueprint_id"], fixture_revision=raw["fixture_revision"],
        session_id=raw["session_id"], dialogue_id=raw["dialogue_id"],
        turn_id=raw["turn_id"], speaker_id=raw["speaker_id"],
        addressee_id=raw.get("addressee_id"),
        character_items=tuple(raw.get("character_items", ())),
        punctuation_items=tuple(raw.get("punctuation_items", ())),
        patterns=tuple(raw.get("patterns", ())),
        source_status=raw.get("source_status", "APPROVED_FOR_RESEARCH_ONLY"),
        review_status=raw.get("review_status", "AI_REVIEWED_RESEARCH_ONLY"),
        scenario_id=raw.get("scenario_id"),
        dialogue_revision=raw.get("dialogue_revision", "r1"),
        turn_revision=raw.get("turn_revision", "r1"),
        selected_pattern_id=raw.get("selected_pattern_id"),
        source_refs=tuple(raw.get("source_refs", ())),
        construction_history_ref=raw.get("construction_history_ref"))


def load_character_token_blueprint(
    blueprint_path: str | Path,
    pilot_path: str | Path,
) -> tuple[TurnBlueprint, ...]:
    """Adapt the approved research Character Token Blueprint into one TurnBlueprint per Pattern.

    Joins only explicit Pattern/Turn/Dialogue IDs from the paired research Pilot.
    It never infers REQUIRED/ALTERNATIVE/DECOY from Pattern relation labels.
    Existing Character/Punctuation instance IDs and Segment provenance are retained.
    """
    from .grapheme_segmenter import segment_graphemes
    from .fixture_validator import require_valid_blueprint

    blueprint_path = Path(blueprint_path)
    pilot_path = Path(pilot_path)
    blueprint_bytes = blueprint_path.read_bytes()
    pilot_bytes = pilot_path.read_bytes()
    raw = json.loads(blueprint_bytes.decode("utf-8"))
    pilot = json.loads(pilot_bytes.decode("utf-8"))
    blueprint_sha256 = hashlib.sha256(blueprint_bytes).hexdigest()
    pilot_sha256 = hashlib.sha256(pilot_bytes).hexdigest()
    fixture_revision = "sha256:" + hashlib.sha256(
        blueprint_bytes + b"\\0" + pilot_bytes).hexdigest()
    if not isinstance(raw, dict) or not isinstance(pilot, dict):
        raise ValueError("blueprint and Pilot roots must be objects")
    if raw.get("blueprint_schema_version") != "ecp-mc-character-token-blueprint-0.1":
        raise ValueError("unsupported Character Token Blueprint schema")
    if raw.get("status") != "AI_REVIEWED_RESEARCH_ONLY":
        raise ValueError("Character Token Blueprint must remain AI_REVIEWED_RESEARCH_ONLY")
    if raw.get("approval_status") != "APPROVED_FOR_RESEARCH_ONLY":
        raise ValueError("Character Token Blueprint is not approved for research use")
    if raw.get("human_review_status") != "NOT_PERFORMED":
        raise ValueError("unexpected Human Review status; explicit review-state handling required")
    if pilot.get("release_status") != "AI_REVIEWED_RESEARCH_ONLY":
        raise ValueError("Pilot fixture must remain AI_REVIEWED_RESEARCH_ONLY")
    if pilot.get("fixture_set_id") != raw.get("fixture_set_id"):
        raise ValueError("Pilot and Character Token Blueprint fixture_set_id mismatch")

    dialogues = pilot.get("dialogues")
    if not isinstance(dialogues, list):
        raise ValueError("Pilot dialogues must be a list")
    dialogue_by_id = {}
    turn_by_id = {}
    for dialogue in dialogues:
        dialogue_id = dialogue.get("dialogue_id")
        if not dialogue_id or dialogue_id in dialogue_by_id:
            raise ValueError(f"missing or duplicate Pilot dialogue ID: {dialogue_id!r}")
        dialogue_by_id[dialogue_id] = dialogue
        for turn in dialogue.get("turns", []):
            turn_id = turn.get("turn_id")
            if not turn_id or turn_id in turn_by_id:
                raise ValueError(f"missing or duplicate Pilot turn ID: {turn_id!r}")
            turn_by_id[turn_id] = (dialogue, turn)

    results = []
    seen_pattern_ids = set()
    for source_pattern in raw.get("patterns", []):
        pattern_id = source_pattern.get("pattern_id")
        if not pattern_id or pattern_id in seen_pattern_ids:
            raise ValueError(f"missing or duplicate source Pattern ID: {pattern_id!r}")
        seen_pattern_ids.add(pattern_id)
        turn_id = source_pattern.get("source_turn_id")
        dialogue_id = source_pattern.get("source_dialogue_id")
        if turn_id not in turn_by_id:
            raise ValueError(f"Pattern {pattern_id!r} references unknown source Turn {turn_id!r}")
        dialogue, turn = turn_by_id[turn_id]
        if dialogue.get("dialogue_id") != dialogue_id:
            raise ValueError(f"Pattern {pattern_id!r} dialogue/turn references disagree")
        pilot_patterns = turn.get("candidate_patterns", [])
        matches = [p for p in pilot_patterns if p.get("pattern_id") == pattern_id]
        if len(matches) != 1:
            raise ValueError(f"Pattern {pattern_id!r} must match exactly one Pilot candidate Pattern")
        pilot_pattern = matches[0]
        source_utterance = source_pattern.get("source_utterance")
        if source_utterance != pilot_pattern.get("utterance"):
            raise ValueError(f"Pattern {pattern_id!r} utterance differs between Pilot and Blueprint")
        if source_pattern.get("relation") != pilot_pattern.get("relation"):
            raise ValueError(f"Pattern {pattern_id!r} relation differs between Pilot and Blueprint")

        source_segments = source_pattern.get("segment_records")
        pilot_segments = pilot_pattern.get("utterance_segments")
        if not isinstance(source_segments, list) or not isinstance(pilot_segments, list):
            raise ValueError(f"Pattern {pattern_id!r} must contain explicit source and Pilot Segment lists")
        if len(source_segments) != len(pilot_segments):
            raise ValueError(f"Pattern {pattern_id!r} Segment count differs between Pilot and Blueprint")
        enriched_segments = []
        for source_segment, pilot_segment in zip(source_segments, pilot_segments):
            if (source_segment.get("segment_id") != pilot_segment.get("segment_id") or
                    source_segment.get("source_text") != pilot_segment.get("text")):
                raise ValueError(f"Pattern {pattern_id!r} Segment identity/text mismatch")
            if source_segment.get("reconstructed_text") != source_segment.get("source_text"):
                raise ValueError(f"Pattern {pattern_id!r} Segment does not reconstruct exactly")
            enriched_segments.append({
                "segment_id": source_segment["segment_id"],
                "sequence_index": pilot_segment.get("sequence_index"),
                "source_text": source_segment["source_text"],
                "ordered_element_ids": list(source_segment.get("ordered_element_ids", [])),
                "reconstructed_text": source_segment["reconstructed_text"],
                "communicative_function": pilot_segment.get("communicative_function"),
                "review_status": pilot_segment.get("review_status"),
                "ai_review_status": pilot_segment.get("ai_review_status"),
                "human_review_status": pilot_segment.get("human_review_status"),
            })
        if "".join(segment["source_text"] for segment in enriched_segments) != source_utterance:
            raise ValueError(f"Pattern {pattern_id!r} ordered Segments do not reconstruct its utterance")

        ordered_elements = source_pattern.get("ordered_elements")
        character_tokens = source_pattern.get("character_token_instances")
        punctuation_instances = source_pattern.get("punctuation_instances")
        if not all(isinstance(v, list) for v in (ordered_elements, character_tokens, punctuation_instances)):
            raise ValueError(f"Pattern {pattern_id!r} ordered elements/token/punctuation lists are required")
        element_ids = [item.get("element_id") for item in ordered_elements]
        if not all(element_ids) or len(element_ids) != len(set(element_ids)):
            raise ValueError(f"Pattern {pattern_id!r} has missing or duplicate ordered element IDs")
        if [item.get("text") for item in ordered_elements] != segment_graphemes(source_utterance):
            raise ValueError(f"Pattern {pattern_id!r} elements do not match pinned EGC segmentation/source text")

        char_by_id = {item.get("character_instance_id"): item for item in character_tokens}
        punct_by_id = {item.get("punctuation_instance_id"): item for item in punctuation_instances}
        if len(char_by_id) != len(character_tokens) or None in char_by_id:
            raise ValueError(f"Pattern {pattern_id!r} has missing or duplicate Character Token IDs")
        if len(punct_by_id) != len(punctuation_instances) or None in punct_by_id:
            raise ValueError(f"Pattern {pattern_id!r} has missing or duplicate punctuation IDs")
        expected_char_ids = {item_id for item_id, item in zip(element_ids, ordered_elements)
                             if item.get("element_type") == "CHARACTER_TOKEN"}
        expected_punct_ids = {item_id for item_id, item in zip(element_ids, ordered_elements)
                              if item.get("element_type") == "PUNCTUATION"}
        if set(char_by_id) != expected_char_ids or set(punct_by_id) != expected_punct_ids:
            raise ValueError(f"Pattern {pattern_id!r} ordered elements do not match token inventories")
        if source_pattern.get("reconstruction_matches") is not True:
            raise ValueError(f"Pattern {pattern_id!r} source reconstruction is not explicitly verified")
        segment_by_element = {}
        for segment in enriched_segments:
            for element_id in segment["ordered_element_ids"]:
                if element_id in segment_by_element:
                    raise ValueError(f"Pattern {pattern_id!r} element {element_id!r} belongs to multiple Segments")
                segment_by_element[element_id] = segment["segment_id"]
        if set(segment_by_element) != set(element_ids):
            raise ValueError(f"Pattern {pattern_id!r} Segment records do not cover every ordered element")

        element_by_id = {element["element_id"]: element for element in ordered_elements}
        global_sequence_index = {element["element_id"]: index
                                 for index, element in enumerate(ordered_elements, start=1)}
        for segment in enriched_segments:
            utf16_offset = 0
            for element_id in segment["ordered_element_ids"]:
                element = element_by_id[element_id]
                text = element["text"]
                record = char_by_id.get(element_id) or punct_by_id.get(element_id)
                if record is None:
                    raise ValueError(f"Pattern {pattern_id!r} ordered element {element_id!r} has no source instance")
                if record.get("sequence_index") != global_sequence_index[element_id]:
                    raise ValueError(f"Pattern {pattern_id!r} element {element_id!r} sequence index mismatch")
                expected_end = utf16_offset + len(text.encode("utf-16-le")) // 2
                if record.get("utf16_start") != utf16_offset or record.get("utf16_end") != expected_end:
                    raise ValueError(f"Pattern {pattern_id!r} element {element_id!r} segment-local UTF-16 offsets mismatch")
                if record.get("source_segment_id") != segment_by_element.get(element_id):
                    raise ValueError(f"Pattern {pattern_id!r} element {element_id!r} source Segment provenance mismatch")
                expected_text = record.get("grapheme_cluster") if element.get("element_type") == "CHARACTER_TOKEN" else record.get("text")
                if expected_text != text:
                    raise ValueError(f"Pattern {pattern_id!r} element {element_id!r} text differs from source instance")
                utf16_offset = expected_end

        character_items = []
        for token in character_tokens:
            original_role = token.get("source_role")
            if original_role in {"UNASSIGNED_PENDING_ROLE_REVIEW", "UNASSIGNED"}:
                role = "UNASSIGNED"
            elif original_role in {"REQUIRED", "ALTERNATIVE", "DECOY"}:
                role = original_role
            else:
                raise ValueError(f"Pattern {pattern_id!r} has unsupported source role {original_role!r}")
            text = token.get("grapheme_cluster")
            if not isinstance(text, str) or segment_graphemes(text) != [text]:
                raise ValueError(f"Character Token {token.get('character_instance_id')!r} is not exactly one EGC")
            segment_id = token.get("source_segment_id")
            if segment_id not in {segment["segment_id"] for segment in enriched_segments}:
                raise ValueError(f"Character Token references unknown source Segment {segment_id!r}")
            character_items.append({
                "item_id": token["character_instance_id"],
                "character_instance_id": token["character_instance_id"],
                "source_item_id": token["character_instance_id"],
                "text": text,
                "source_role": role,
                "source_role_original": original_role,
                "source_pattern_id": pattern_id,
                "source_segment_id": segment_id,
                "source_sequence_index": token.get("sequence_index"),
                "source_offset_start": token.get("utf16_start"),
                "source_offset_end": token.get("utf16_end"),
                "applicable_pattern_ids": [pattern_id],
                "provenance": {
                    "source_dialogue_id": dialogue_id,
                    "source_turn_id": turn_id,
                    "source_pattern_relation": source_pattern.get("relation"),
                    "offset_coordinate_system": "UTF-16_CODE_UNITS",
                    "offset_scope": "SEGMENT_LOCAL",
                    "source_segmentation_generator": raw.get("segmentation", {}).get("draft_generator"),
                    "source_runtime_unicode_version": raw.get("segmentation", {}).get("runtime_unicode_version"),
                    "source_conformance_status": raw.get("segmentation", {}).get("conformance_status"),
                    "source_blueprint_sha256": blueprint_sha256,
                    "source_pilot_sha256": pilot_sha256,
                },
            })

        char_position_by_element = {}
        char_position = 0
        for element in ordered_elements:
            element_id = element["element_id"]
            if element.get("element_type") == "CHARACTER_TOKEN":
                char_position_by_element[element_id] = char_position
                char_position += 1
            elif element.get("element_type") == "PUNCTUATION":
                char_position_by_element[element_id] = char_position
            else:
                raise ValueError(f"Pattern {pattern_id!r} has unsupported element type")

        punctuation_items = []
        for punctuation in punctuation_instances:
            original_role = punctuation.get("source_role")
            if original_role in {"UNASSIGNED_PENDING_ROLE_REVIEW", "UNASSIGNED"}:
                role = "UNASSIGNED"
            elif original_role in {"REQUIRED", "ALTERNATIVE", "DECOY"}:
                role = original_role
            else:
                raise ValueError(f"Pattern {pattern_id!r} has unsupported punctuation source role {original_role!r}")
            punctuation_id = punctuation["punctuation_instance_id"]
            segment_id = punctuation.get("source_segment_id")
            if segment_id not in {segment["segment_id"] for segment in enriched_segments}:
                raise ValueError(f"Punctuation references unknown source Segment {segment_id!r}")
            punctuation_items.append({
                "item_id": punctuation_id,
                "punctuation_instance_id": punctuation_id,
                "mark": punctuation["text"],
                "position": char_position_by_element[punctuation_id],
                "suggested_position": char_position_by_element[punctuation_id],
                "source_role": role,
                "source_role_original": original_role,
                "source_pattern_id": pattern_id,
                "source_segment_id": segment_id,
                "source_sequence_index": punctuation.get("sequence_index"),
                "source_offset_start": punctuation.get("utf16_start"),
                "source_offset_end": punctuation.get("utf16_end"),
                "applicable_pattern_ids": [pattern_id],
                "provenance": {
                    "source_dialogue_id": dialogue_id,
                    "source_turn_id": turn_id,
                    "offset_coordinate_system": "UTF-16_CODE_UNITS",
                    "source_segmentation_generator": raw.get("segmentation", {}).get("draft_generator"),
                    "source_runtime_unicode_version": raw.get("segmentation", {}).get("runtime_unicode_version"),
                    "source_conformance_status": raw.get("segmentation", {}).get("conformance_status"),
                },
            })

        pattern_record = {
            "pattern_id": pattern_id,
            "label": source_pattern.get("relation", pattern_id),
            "relation": source_pattern.get("relation"),
            "source_dialogue_id": dialogue_id,
            "source_turn_id": turn_id,
            "source_utterance": source_utterance,
            "character_item_ids": [item["item_id"] for item in character_items],
            "punctuation_item_ids": [item["item_id"] for item in punctuation_items],
            "ordered_element_ids": element_ids,
            "ordered_elements": ordered_elements,
            "segment_records": enriched_segments,
            "source_blueprint_sha256": blueprint_sha256,
            "source_pilot_sha256": pilot_sha256,
        }
        turn_blueprint = TurnBlueprint(
            blueprint_id=raw["blueprint_id"],
            fixture_revision=fixture_revision,
            session_id=raw["fixture_set_id"],
            dialogue_id=dialogue_id,
            turn_id=turn_id,
            speaker_id=turn["speaker_id"],
            addressee_id=turn.get("addressee_id"),
            character_items=tuple(character_items),
            punctuation_items=tuple(punctuation_items),
            patterns=(pattern_record,),
            source_status="APPROVED_FOR_RESEARCH_ONLY",
            review_status="AI_REVIEWED_RESEARCH_ONLY",
            dialogue_revision=dialogue.get("dialogue_version", "source-dialogue-v0.1"),
            turn_revision=raw["blueprint_schema_version"],
            source_refs=(str(blueprint_path), str(pilot_path)),
        )
        require_valid_blueprint(turn_blueprint)
        results.append(turn_blueprint)
    if not results:
        raise ValueError("Character Token Blueprint contains no Patterns")
    return tuple(results)
