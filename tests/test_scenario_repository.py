import json
import tempfile
import unittest
from pathlib import Path

from src.game.scenario_model import GameScenario, ScenarioDataError
from src.game.scenario_repository import ScenarioRepository, ScenarioRepositoryError
from src.game.scenario_validator import ScenarioValidator


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.root = json.loads(DATASET.read_text(encoding="utf-8"))
        self.valid = self.root["scenarios"][1]

    def test_six_scenarios_are_valid_and_round_trip(self):
        scenarios = ScenarioRepository(DATASET).load()
        self.assertEqual(len(scenarios), 6)
        for scenario in scenarios:
            self.assertTrue(ScenarioValidator().validate(scenario).is_ready)
            self.assertEqual(GameScenario.from_json(scenario.to_json()), scenario)

    def test_missing_required_field(self):
        value = json.loads(json.dumps(self.valid))
        del value["context"]
        with self.assertRaisesRegex(ScenarioDataError, "missing required"):
            GameScenario.from_dict(value)

    def test_duplicate_token_ids(self):
        value = json.loads(json.dumps(self.valid))
        value["vocabulary"][1]["token_id"] = value["vocabulary"][0]["token_id"]
        self.assertIn("duplicate token_id", ";".join(ScenarioValidator().validate(value).errors))

    def test_invalid_particle_token_reference(self):
        value = json.loads(json.dumps(self.valid))
        value["particle_slots"][0]["token_id"] = "absent"
        self.assertTrue(any("unknown token" in e for e in ScenarioValidator().validate(value).errors))

    def test_invalid_blueprint_reference(self):
        value = json.loads(json.dumps(self.valid))
        value["challenge_blueprint"]["token_ids"].append("absent")
        self.assertTrue(any("unknown id" in e for e in ScenarioValidator().validate(value).errors))

    def test_invalid_answer_reference(self):
        value = json.loads(json.dumps(self.valid))
        value["accepted_answers"][0]["token_ids"].append("absent")
        self.assertTrue(any("unknown id" in e for e in ScenarioValidator().validate(value).errors))

    def test_missing_evaluation_dimension(self):
        value = json.loads(json.dumps(self.valid))
        del value["evaluation"]["meaning"]
        with self.assertRaisesRegex(ScenarioDataError, "meaning"):
            GameScenario.from_dict(value)

    def test_invalid_review_status(self):
        value = json.loads(json.dumps(self.valid))
        value["review"]["status"] = "maybe"
        with self.assertRaisesRegex(ScenarioDataError, "review.status"):
            GameScenario.from_dict(value)

    def test_unsupported_schema_version(self):
        with self.assertRaisesRegex(ScenarioDataError, "Unsupported"):
            GameScenario.from_dict({**self.valid, "schema_version": 99})

    def test_progressive_construction_accepts_incomplete_attempts(self):
        self.assertFalse(self.valid["progressive_construction"]["incomplete_is_incorrect"])
        value = json.loads(json.dumps(self.valid))
        value["progressive_construction"]["incomplete_is_incorrect"] = True
        with self.assertRaisesRegex(ScenarioDataError, "must be false"):
            GameScenario.from_dict(value)

    def test_unverified_is_supported_but_not_ready(self):
        value = json.loads(json.dumps(self.valid))
        value["unverified_answers"].append({"answer_id": "new", "text": "別の答え", "token_ids": ["tomorrow"], "particle_choices": {}, "evaluation_status": "unverified", "review_status": "needs_review"})
        result = ScenarioValidator().validate(value)
        self.assertTrue(result.is_valid)
        self.assertFalse(result.is_ready)
        self.assertTrue(any("unverified" in w for w in result.warnings))

    def test_repository_lookup_and_filtering(self):
        repo = ScenarioRepository(DATASET)
        self.assertEqual(repo.get("n5_going_somewhere").data["identity"]["title"], "Going Somewhere")
        self.assertIsNone(repo.get("missing"))
        self.assertEqual(len(repo.filter(jlpt_level="N5")), 6)
        self.assertEqual(len(repo.filter(category="food")), 1)
        self.assertEqual(repo.filter(category="unknown"), [])

    def test_repository_duplicate_scenario_ids(self):
        root = json.loads(json.dumps(self.root))
        root["scenarios"][1]["identity"]["scenario_id"] = root["scenarios"][0]["identity"]["scenario_id"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenarios.json"
            path.write_text(json.dumps(root), encoding="utf-8")
            with self.assertRaisesRegex(ScenarioRepositoryError, "Duplicate scenario_id"):
                ScenarioRepository(path).load()

    def test_repository_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{bad", encoding="utf-8")
            with self.assertRaisesRegex(ScenarioRepositoryError, "Invalid JSON"):
                ScenarioRepository(path).load()


if __name__ == "__main__":
    unittest.main()
