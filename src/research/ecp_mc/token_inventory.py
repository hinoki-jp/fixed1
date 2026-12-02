"""Multiset inventory of uniquely identified Character Token Instances."""
from __future__ import annotations
from dataclasses import dataclass
from uuid import NAMESPACE_URL, uuid5
from .fixture_validator import require_valid_blueprint
from .grapheme_segmenter import EGC_POLICY_ID, segment_graphemes
from .models.character_token import CharacterTokenInstance
from .models.punctuation import PunctuationInstance
from .models.turn import TurnBlueprint

@dataclass(frozen=True, slots=True)
class TokenInventory:
    session_id: str
    fixture_revision: str
    blueprint_id: str
    tokens: tuple[CharacterTokenInstance, ...]
    punctuation: tuple[PunctuationInstance, ...]
    segmentation_policy_id: str = EGC_POLICY_ID

    @classmethod
    def from_blueprint(cls, blueprint: TurnBlueprint) -> "TokenInventory":
        require_valid_blueprint(blueprint)
        scope = f"{blueprint.session_id}@{blueprint.fixture_revision}"
        tokens = []
        for item in blueprint.character_items:
            item_id = item["item_id"]
            clusters = segment_graphemes(item["text"])
            for index, grapheme in enumerate(clusters):
                instance_id = str(uuid5(NAMESPACE_URL,
                    f"ecp-mc:{scope}:{blueprint.blueprint_id}:{item_id}:{index}"))
                provenance = tuple(sorted((str(k), str(v)) for k, v in item.get("provenance", {}).items()))
                tokens.append(CharacterTokenInstance(
                    character_instance_id=instance_id,
                    instance_scope=scope,
                    grapheme=grapheme,
                    source_blueprint_id=blueprint.blueprint_id,
                    source_item_id=item_id,
                    source_role=item.get("source_role", "UNASSIGNED"),
                    applicable_pattern_ids=tuple(item.get("applicable_pattern_ids", ())),
                    origin_ref=item.get("origin_ref"),
                    provenance=provenance,
                    review_status=blueprint.review_status,
                ))
        punctuation = []
        for item in blueprint.punctuation_items:
            item_id = item["item_id"]
            punctuation.append(PunctuationInstance(
                punctuation_instance_id=str(uuid5(NAMESPACE_URL,
                    f"ecp-mc:{scope}:{blueprint.blueprint_id}:punctuation:{item_id}")),
                mark=item["mark"],
                source_blueprint_id=blueprint.blueprint_id,
                applicable_pattern_ids=tuple(item.get("applicable_pattern_ids", ())),
                placement_rule=item.get("placement_rule", "POSITION_CONSTRAINED"),
                position=item.get("position", 0),
                review_status=blueprint.review_status,
                provenance_ref=item.get("provenance_ref"),
            ))
        return cls(blueprint.session_id, blueprint.fixture_revision,
                   blueprint.blueprint_id, tuple(tokens), tuple(punctuation))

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
