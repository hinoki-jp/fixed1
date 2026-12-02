"""Synthetic technical fixtures; no external corpus or linguistic gold answers."""
from research.ecp_mc.models.turn import TurnBlueprint
from research.ecp_mc.token_inventory import TokenInventory

def sample_blueprint():
    return TurnBlueprint(
        blueprint_id="bp-synthetic-01",
        fixture_revision="r1",
        session_id="session-01",
        dialogue_id="dialogue-01",
        turn_id="turn-01",
        speaker_id="learner",
        addressee_id="partner",
        character_items=(
            {"item_id": "char-a1", "text": "あ"},
            {"item_id": "char-a2", "text": "あ"},
            {"item_id": "char-kana", "text": "か\u3099"},
        ),
        punctuation_items=(
            {"item_id": "punct-period", "mark": "。", "position": 3,
             "placement_rule": "POSITION_CONSTRAINED"},
        ),
        patterns=(
            {"pattern_id": "pattern-synthetic", "label": "synthetic-only",
             "character_item_ids": ["char-a1", "char-a2", "char-kana"],
             "punctuation_item_ids": ["punct-period"]},
        ),
    )

def sample_inventory():
    return TokenInventory.from_blueprint(sample_blueprint())
