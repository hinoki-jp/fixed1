import json
import unittest
from copy import deepcopy
from pathlib import Path

from src.game.particle_composer import ParticleComposer, ParticleCompositionError
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_validator import ScenarioValidator


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class ParticleComposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {scenario.scenario_id: scenario for scenario in cls.scenarios}
        cls.composer = ParticleComposer()

    def test_challenge_mode_keeps_vocabulary_and_particles_separate(self):
        result = self.composer.compose(self.by_id["n5_going_somewhere"], "challenge")
        school_tiles = [tile for tile in result.tiles if tile.token_id == "school"]
        self.assertEqual([(tile.kind, tile.display_text) for tile in school_tiles], [
            ("vocabulary", "学校"), ("particle", "に"), ("particle", "へ"),
        ])
        self.assertEqual(result.mode, "challenge")

    def test_guided_mode_combines_token_with_each_particle_option(self):
        result = self.composer.compose(self.by_id["n5_going_somewhere"], "guided")
        school_tiles = [tile for tile in result.tiles if tile.token_id == "school"]
        self.assertEqual([tile.display_text for tile in school_tiles], ["学校に", "学校へ"])
        self.assertTrue(all(tile.kind == "guided" for tile in school_tiles))

    def test_token_without_particle_slot_is_emitted_as_a_plain_tile(self):
        result = self.composer.compose(self.by_id["n5_self_introduction"], "challenge")
        student = next(tile for tile in result.tiles if tile.token_id == "student")
        self.assertEqual((student.kind, student.display_text), ("vocabulary", "学生です"))

    def test_required_particle_slot_exposes_choices_but_no_bare_guided_token(self):
        scenario = self.by_id["n5_studying_at_school"]
        result = self.composer.compose(scenario, "guided")
        school_tiles = [tile.display_text for tile in result.tiles if tile.token_id == "school"]
        self.assertEqual(school_tiles, ["学校で"])
        challenge = self.composer.compose(scenario, "challenge")
        self.assertIn("で", [tile.display_text for tile in challenge.tiles if tile.kind == "particle"])

    def test_optional_particle_slot_includes_a_guided_bare_token(self):
        result = self.composer.compose(self.by_id["n5_yesterdays_activities"], "guided")
        home_tiles = [tile for tile in result.tiles if tile.token_id == "home"]
        self.assertEqual([tile.display_text for tile in home_tiles], ["家", "家で"])
        self.assertEqual(home_tiles[0].particle_choices, ())
        self.assertEqual(home_tiles[1].particle_choices[0].particle, "で")

    def test_particle_choices_keep_their_token_and_slot_links(self):
        result = self.composer.compose(self.by_id["n5_going_somewhere"], "challenge")
        ni_tile = next(tile for tile in result.tiles if tile.display_text == "に")
        self.assertEqual(ni_tile.token_id, "school")
        self.assertEqual(ni_tile.slot_ids, ("destination_particle",))
        self.assertEqual(ni_tile.particle_choices[0].slot_id, "destination_particle")

    def test_scenario_with_multiple_particle_slots_composes_each_target(self):
        result = self.composer.compose(self.by_id["n5_with_a_friend"], "guided")
        displays = {(tile.token_id, tile.display_text) for tile in result.tiles}
        self.assertIn(("friend", "友達と"), displays)
        self.assertIn(("movie", "映画を"), displays)
        self.assertIn(("watch", "見ます"), displays)

    def test_particle_slot_with_multiple_options_produces_each_option(self):
        result = self.composer.compose(self.by_id["n5_going_somewhere"], "guided")
        displays = [tile.display_text for tile in result.tiles if tile.token_id == "school"]
        self.assertEqual(displays, ["学校に", "学校へ"])

    def test_tile_ids_are_unique_in_both_modes(self):
        for scenario in self.scenarios:
            for mode in ("challenge", "guided"):
                result = self.composer.compose(scenario, mode)
                ids = [tile.tile_id for tile in result.tiles]
                self.assertEqual(len(ids), len(set(ids)), (scenario.scenario_id, mode))

    def test_composing_does_not_mutate_scenario(self):
        raw = self.by_id["n5_with_a_friend"].to_dict()
        before = deepcopy(raw)
        self.composer.compose(raw, "challenge")
        self.composer.compose(raw, "guided")
        self.assertEqual(raw, before)

    def test_all_six_scenarios_still_pass_scenario_validator(self):
        validator = ScenarioValidator()
        self.assertEqual(len(self.scenarios), 6)
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario.scenario_id):
                result = validator.validate(scenario)
                self.assertTrue(result.is_valid, result.errors)
                self.assertTrue(result.is_ready, result.warnings)

    def test_split_watashi_and_wa_composes_back_for_existing_answers(self):
        expected_answers = {
            "n5_self_introduction": {
                "a1": "私は学生です。", "a2": "はじめまして。私は学生です。",
            },
            "n5_going_somewhere": {
                "a1": "明日、学校に行きます。", "a2": "明日、学校へ行きます。",
            },
            "n5_studying_at_school": {
                "a1": "学校で勉強します。", "a2": "今日、学校で勉強します。",
            },
            "n5_with_a_friend": {
                "a1": "友達と映画を見ます。", "a2": "週末、友達と映画を見ます。",
            },
            "n5_food_preference": {
                "a1": "すしが好きです。", "a2": "私はすしが好きです。",
            },
            "n5_yesterdays_activities": {
                "a1": "昨日、本を読みました。", "a2": "昨日、家で本を読みました。",
            },
        }
        for scenario_id, scenario in self.by_id.items():
            vocabulary = {item["token_id"]: item["text"] for item in scenario.data["vocabulary"]}
            answers = scenario.data["accepted_answers"]
            self.assertEqual({a["answer_id"]: a["text"] for a in answers}, expected_answers[scenario_id])
            for answer in answers:
                with self.subTest(scenario=scenario_id, answer=answer["answer_id"]):
                    assembled = "".join(
                        vocabulary[token_id] + answer["particle_choices"].get(token_id, "")
                        for token_id in answer["token_ids"]
                    )
                    normalized_answer = answer["text"].replace("、", "").replace("。", "")
                    normalized_assembled = assembled.replace("、", "").replace("。", "")
                    self.assertEqual(normalized_assembled, normalized_answer)

    def test_watashi_is_separate_from_wa_in_both_scenarios(self):
        for scenario_id, token_id, slot_id in (
            ("n5_self_introduction", "pronoun", "pronoun_topic_particle"),
            ("n5_food_preference", "topic", "topic_topic_particle"),
        ):
            scenario = self.by_id[scenario_id]
            token = next(x for x in scenario.data["vocabulary"] if x["token_id"] == token_id)
            slot = next(x for x in scenario.data["particle_slots"] if x["slot_id"] == slot_id)
            self.assertEqual(token["text"], "私")
            self.assertEqual((slot["token_id"], slot["allowed_particles"]), (token_id, ["は"]))
        intro = self.composer.compose(self.by_id["n5_self_introduction"], "guided")
        self.assertIn("私は", [tile.display_text for tile in intro.tiles if tile.token_id == "pronoun"])

    def test_rejects_invalid_mode_and_duplicate_blueprint_entries(self):
        scenario = self.by_id["n5_going_somewhere"].to_dict()
        with self.assertRaises(ParticleCompositionError):
            self.composer.compose(scenario, "invalid")
        scenario["challenge_blueprint"]["token_ids"].append("school")
        with self.assertRaisesRegex(ParticleCompositionError, "duplicate"):
            self.composer.compose(scenario, "challenge")


if __name__ == "__main__":
    unittest.main()
