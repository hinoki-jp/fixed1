from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from research.ecp_mc.fixture_loader import load_blueprint, blueprint_from_dict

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
