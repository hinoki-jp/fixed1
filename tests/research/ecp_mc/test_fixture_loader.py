from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from research.ecp_mc.fixture_loader import load_blueprint, blueprint_from_dict, load_character_token_blueprint

class FixtureLoaderTests(unittest.TestCase):
    def test_loads_explicit_research_blueprint(self):
        raw = {
            "blueprint_id":"bp", "fixture_revision":"r1", "session_id":"s",
            "dialogue_id":"d", "turn_id":"t", "speaker_id":"learner",
            "character_items":[{"item_id":"a","text":"あ"}],
            "punctuation_items":[], "patterns":[],
            "source_status":"APPROVED_FOR_RESEARCH_ONLY"
        }
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            blueprint=load_blueprint(path)
        self.assertEqual(blueprint.blueprint_id, "bp")
        self.assertEqual(blueprint.character_items[0]["text"], "あ")

    def test_loads_actual_approved_character_blueprint_with_pilot_turn_and_segment_joins(self):
        repo_root=Path(__file__).resolve().parents[3]
        blueprint_path=repo_root/"docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json"
        pilot_path=repo_root/"docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json"
        blueprints=load_character_token_blueprint(blueprint_path, pilot_path)
        self.assertEqual(len(blueprints), 13)
        self.assertTrue(all(bp.fixture_revision.startswith("sha256:") for bp in blueprints))
        self.assertEqual(len({bp.fixture_revision for bp in blueprints}), 1)
        self.assertEqual(sum(len(bp.patterns[0]["segment_records"]) for bp in blueprints), 15)
        self.assertEqual(sum(len(bp.character_items) for bp in blueprints), 177)
        self.assertEqual(sum(len(bp.punctuation_items) for bp in blueprints), 24)
        multi_segment=[bp for bp in blueprints if len(bp.patterns[0]["segment_records"]) > 1]
        self.assertEqual({bp.turn_id for bp in multi_segment}, {"D01-T02", "D03-T02"})
        for bp in blueprints:
            self.assertEqual(bp.source_status, "APPROVED_FOR_RESEARCH_ONLY")
            self.assertEqual(bp.review_status, "AI_REVIEWED_RESEARCH_ONLY")
            self.assertEqual({item["source_role"] for item in bp.character_items}, {"UNASSIGNED"})

    def test_rejects_unknown_top_level_fields(self):
        raw={"blueprint_id":"bp","unexpected":"must-not-be-silently-dropped"}
        with self.assertRaisesRegex(ValueError, "unknown top-level"):
            blueprint_from_dict(raw)

    def test_rejects_non_research_source_status(self):
        raw={"blueprint_id":"bp","fixture_revision":"r1","session_id":"s",
             "dialogue_id":"d","turn_id":"t","speaker_id":"x",
             "character_items":[],"source_status":"UNREVIEWED_EXTERNAL"}
        with self.assertRaisesRegex(ValueError, "only research-approved"):
            blueprint_from_dict(raw)

if __name__ == "__main__":
    unittest.main()
