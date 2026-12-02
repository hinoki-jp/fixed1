from __future__ import annotations
import unittest
from dataclasses import replace
from fixtures import sample_blueprint
from research.ecp_mc.fixture_validator import validate_blueprint, require_valid_blueprint

class FixtureValidatorTests(unittest.TestCase):
    def test_accepts_synthetic_fixture_with_roles_unassigned(self):
        self.assertEqual(validate_blueprint(sample_blueprint()), [])
        require_valid_blueprint(sample_blueprint())

    def test_rejects_duplicate_item_ids(self):
        bp=sample_blueprint()
        items=bp.character_items + ({"item_id":"char-a1","text":"い"},)
        self.assertTrue(any("duplicated" in issue for issue in validate_blueprint(replace(bp, character_items=items))))

    def test_rejects_embedded_punctuation(self):
        bp=sample_blueprint()
        items=({"item_id":"bad","text":"あ。"},)
        self.assertTrue(any("embeds punctuation" in issue for issue in validate_blueprint(replace(bp, character_items=items))))

    def test_accepts_explicit_task_scoped_required_alternative_and_decoy_roles(self):
        bp=sample_blueprint()
        items=(
            {"item_id":"required","text":"あ","source_role":"REQUIRED","applicable_pattern_ids":["pattern-synthetic"]},
            {"item_id":"alternative","text":"い","source_role":"ALTERNATIVE","applicable_pattern_ids":["pattern-synthetic"]},
            {"item_id":"decoy","text":"う","source_role":"DECOY","applicable_pattern_ids":["pattern-synthetic"]},
        )
        patterns=({"pattern_id":"pattern-synthetic","label":"synthetic-only",
                  "character_item_ids":["required","alternative","decoy"],
                  "punctuation_item_ids":["punct-period"]},)
        candidate=replace(bp, character_items=items, patterns=patterns)
        self.assertEqual(validate_blueprint(candidate), [])

    def test_rejects_role_without_pattern_scope(self):
        bp=sample_blueprint()
        items=({"item_id":"required","text":"あ","source_role":"REQUIRED"},)
        self.assertTrue(any("requires explicit applicable_pattern_ids" in issue for issue in validate_blueprint(replace(bp, character_items=items))))

    def test_rejects_unknown_pattern_reference(self):
        bp=sample_blueprint()
        items=({"item_id":"a","text":"あ","applicable_pattern_ids":["missing"]},)
        self.assertTrue(any("unknown pattern" in issue for issue in validate_blueprint(replace(bp, character_items=items))))

if __name__ == "__main__":
    unittest.main()
