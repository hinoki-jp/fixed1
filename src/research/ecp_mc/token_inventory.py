"""Multiset inventory of uniquely identified Character Token Instances."""
from __future__ import annotations
from dataclasses import dataclass
from uuid import NAMESPACE_URL, uuid5
from .fixture_validator import require_valid_blueprint
from .grapheme_segmenter import EGC_POLICY_ID, segment_graphemes
from .models.character_token import CharacterTokenInstance
from .models.punctuation import PunctuationInstance
from .models.pattern import CompositionPattern
from .models.turn import TurnBlueprint

@dataclass(frozen=True, slots=True)
class TokenInventory:
    session_id: str
    fixture_revision: str
    blueprint_id: str
    tokens: tuple[CharacterTokenInstance, ...]
    punctuation: tuple[PunctuationInstance, ...]
    patterns: tuple[CompositionPattern, ...] = ()
    dialogue_id: str = ""
    dialogue_revision: str = "r1"
    turn_id: str = ""
    turn_revision: str = "r1"
    speaker_id: str = ""
    addressee_id: str | None = None
    scenario_id: str | None = None
    selected_pattern_id: str | None = None
    source_refs: tuple[str, ...] = ()
    construction_history_ref: str | None = None
    segmentation_policy_id: str = EGC_POLICY_ID

    @classmethod
    def from_blueprint(cls, blueprint: TurnBlueprint) -> "TokenInventory":
        require_valid_blueprint(blueprint)
        scope = f"{blueprint.session_id}@{blueprint.fixture_revision}"
        tokens = []
        for item in blueprint.character_items:
            item_id = item["item_id"]
            for index, grapheme in enumerate(segment_graphemes(item["text"])):
                instance_id = str(uuid5(NAMESPACE_URL,
                    f"ecp-mc:{scope}:{blueprint.blueprint_id}:{item_id}:{index}"))
                provenance = tuple(sorted((str(k), str(v)) for k, v in item.get("provenance", {}).items()))
                tokens.append(CharacterTokenInstance(
                    character_instance_id=instance_id, instance_scope=scope, grapheme=grapheme,
                    source_blueprint_id=blueprint.blueprint_id, source_item_id=item_id,
                    source_role=item.get("source_role", "UNASSIGNED"),
                    applicable_pattern_ids=tuple(item.get("applicable_pattern_ids", ())),
                    origin_ref=item.get("origin_ref"), provenance=provenance,
                    review_status=blueprint.review_status))
        punctuation = []
        for item in blueprint.punctuation_items:
            item_id = item["item_id"]
            punctuation.append(PunctuationInstance(
                punctuation_instance_id=str(uuid5(NAMESPACE_URL,
                    f"ecp-mc:{scope}:{blueprint.blueprint_id}:punctuation:{item_id}")),
                mark=item["mark"], source_blueprint_id=blueprint.blueprint_id,
                applicable_pattern_ids=tuple(item.get("applicable_pattern_ids", ())),
                placement_rule=item.get("placement_rule", "POSITION_CONSTRAINED"),
                position=0, suggested_position=item.get("position", 0),\n                current_location="PUNCTUATION_POOL", review_status=blueprint.review_status,
                provenance_ref=item.get("provenance_ref")))
        patterns = tuple(CompositionPattern(
            pattern_id=item["pattern_id"], label=item.get("label", item["pattern_id"]),
            character_item_ids=tuple(item.get("character_item_ids", ())),
            punctuation_item_ids=tuple(item.get("punctuation_item_ids", ())),
            review_status=blueprint.review_status)
            for item in blueprint.patterns)
        return cls(
            session_id=blueprint.session_id, fixture_revision=blueprint.fixture_revision,
            blueprint_id=blueprint.blueprint_id, tokens=tuple(tokens), punctuation=tuple(punctuation),
            patterns=patterns, dialogue_id=blueprint.dialogue_id,
            dialogue_revision=blueprint.dialogue_revision, turn_id=blueprint.turn_id,
            turn_revision=blueprint.turn_revision, speaker_id=blueprint.speaker_id,
            addressee_id=blueprint.addressee_id, scenario_id=blueprint.scenario_id,
            selected_pattern_id=blueprint.selected_pattern_id, source_refs=blueprint.source_refs,
            construction_history_ref=blueprint.construction_history_ref)

    def by_id(self, instance_id: str) -> CharacterTokenInstance:
        for token in self.tokens:
            if token.character_instance_id == instance_id:
                return token
        raise KeyError(instance_id)

    def multiplicity(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for token in self.tokens:
            counts[token.grapheme] = counts.get(token.grapheme, 0) + 1
        return counts
