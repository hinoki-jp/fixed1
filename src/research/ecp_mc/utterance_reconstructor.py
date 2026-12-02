"""Deterministic shared normalized output for both composition modes."""
from __future__ import annotations
from dataclasses import dataclass
from .composition_workspace import CompositionWorkspace
from .validation import require_valid_workspace

@dataclass(frozen=True, slots=True)
class ReconstructionResult:
    scenario_id: str | None
    session_id: str
    dialogue_id: str
    dialogue_revision: str
    turn_id: str
    turn_revision: str
    speaker_id: str
    addressee_id: str | None
    composition_mode: str
    ordered_character_instance_ids: tuple[str, ...]
    ordered_graphemes: tuple[str, ...]
    punctuation_instances: tuple[dict, ...]
    assembled_utterance: str
    construction_status: str
    submission_status: str
    selected_pattern_id: str | None
    patterns: tuple[dict, ...]
    source_refs: tuple[str, ...]
    source_provenance: tuple[dict, ...]
    workspace_revision: int
    construction_history_ref: str
    segmentation_policy_id: str = "UAX29-49-UNICODE-18.0.0-regex-2026.11.30"

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "session_id": self.session_id,
            "dialogue_id": self.dialogue_id,
            "dialogue_revision": self.dialogue_revision,
            "turn_id": self.turn_id,
            "turn_revision": self.turn_revision,
            "speaker_id": self.speaker_id,
            "addressee_id": self.addressee_id,
            "composition_mode": self.composition_mode,
            "ordered_character_instance_ids": list(self.ordered_character_instance_ids),
            "ordered_graphemes": list(self.ordered_graphemes),
            "punctuation_instances": list(self.punctuation_instances),
            "assembled_utterance": self.assembled_utterance,
            "construction_status": self.construction_status,
            "submission_status": self.submission_status,
            "selected_pattern_id": self.selected_pattern_id,
            "patterns": list(self.patterns),
            "source_refs": list(self.source_refs),
            "source_provenance": list(self.source_provenance),
            "workspace_revision": self.workspace_revision,
            "construction_history_ref": self.construction_history_ref,
            "segmentation_policy_id": self.segmentation_policy_id,
        }

def reconstruct_utterance(workspace: CompositionWorkspace) -> ReconstructionResult:
    require_valid_workspace(workspace)
    token_map = workspace.token_map()
    ids = workspace.ordered_instance_ids()
    graphemes = tuple(token_map[item_id].grapheme for item_id in ids)
    by_position: dict[int, list] = {}
    for punctuation in workspace.punctuation:
        if punctuation.current_location == "PUNCTUATION_SEQUENCE":
            by_position.setdefault(punctuation.position, []).append(punctuation)
    pieces: list[str] = []
    punctuation_output: list[dict] = []
    for position in range(len(graphemes) + 1):
        for punctuation in by_position.get(position, []):
            pieces.append(punctuation.mark)
            punctuation_output.append({
                "punctuation_instance_id": punctuation.punctuation_instance_id,
                "mark": punctuation.mark, "position": position,
                "placement_rule": punctuation.placement_rule,
                "review_status": punctuation.review_status,
                "provenance_ref": punctuation.provenance_ref,
                "provenance": dict(punctuation.provenance),
                "revision": punctuation.revision,
            })
        if position < len(graphemes):
            pieces.append(graphemes[position])
    provenance = tuple({
        "character_instance_id": token_map[item_id].character_instance_id,
        "source_blueprint_id": token_map[item_id].source_blueprint_id,
        "source_item_id": token_map[item_id].source_item_id,
        "source_role": token_map[item_id].source_role,
        "applicable_pattern_ids": list(token_map[item_id].applicable_pattern_ids),
        "origin_ref": token_map[item_id].origin_ref,
        "provenance": dict(token_map[item_id].provenance),
        "review_status": token_map[item_id].review_status,
    } for item_id in ids)
    refs = list(workspace.source_refs)
    refs.extend(token_map[item_id].origin_ref for item_id in ids if token_map[item_id].origin_ref)
    refs.extend(p.provenance_ref for p in workspace.punctuation if p.provenance_ref)
    return ReconstructionResult(
        scenario_id=workspace.scenario_id, session_id=workspace.session_id,
        dialogue_id=workspace.dialogue_id, dialogue_revision=workspace.dialogue_revision,
        turn_id=workspace.turn_id, turn_revision=workspace.turn_revision,
        speaker_id=workspace.speaker_id, addressee_id=workspace.addressee_id,
        composition_mode=workspace.mode, ordered_character_instance_ids=ids,
        ordered_graphemes=graphemes, punctuation_instances=tuple(punctuation_output),
        assembled_utterance="".join(pieces), construction_status=workspace.construction_status,
        submission_status=workspace.submission_status, selected_pattern_id=workspace.selected_pattern_id,
        patterns=tuple({
            "pattern_id": p.pattern_id, "label": p.label,
            "character_item_ids": list(p.character_item_ids),
            "punctuation_item_ids": list(p.punctuation_item_ids),
            "source_dialogue_id": p.source_dialogue_id,
            "source_turn_id": p.source_turn_id,
            "relation": p.relation,
            "source_utterance": p.source_utterance,
            "ordered_element_ids": list(p.ordered_element_ids),
            "segment_records": [{
                "segment_id": segment.segment_id,
                "sequence_index": segment.sequence_index,
                "source_text": segment.source_text,
                "ordered_element_ids": list(segment.ordered_element_ids),
                "reconstructed_text": segment.reconstructed_text,
                "communicative_function": segment.communicative_function,
                "review_status": segment.review_status,
                "ai_review_status": segment.ai_review_status,
                "human_review_status": segment.human_review_status,
            } for segment in p.segment_records],
            "review_status": p.review_status,
            "evaluation_status": dict(p.evaluation_status),
        } for p in workspace.patterns),
        source_refs=tuple(dict.fromkeys(refs)), source_provenance=provenance,
        workspace_revision=workspace.revision,
        construction_history_ref=workspace.construction_history_ref or workspace.workspace_id)
