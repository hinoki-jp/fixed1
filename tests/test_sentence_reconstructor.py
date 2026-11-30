import random
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from src.game.construction_state import ConstructionStatus
from src.game.game_session import GameSession
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder
from src.game.sentence_reconstructor import SentenceReconstructor


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class SentenceReconstructorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {scenario.scenario_id: scenario for scenario in cls.scenarios}
        cls.composer = ParticleComposer()
        cls.reconstructor = SentenceReconstructor()

    def new_session(self, scenario, mode):
        composition = self.composer.compose(scenario, mode)
        bank = ScenarioTileBuilder(rng=random.Random(12)).build(composition, shuffle=False)
        return GameSession.start(scenario, bank)

    def select_answer(self, scenario, answer, mode):
        session = self.new_session(scenario, mode)
        slots_by_token = {}
        for slot in scenario.data["particle_slots"]:
            slots_by_token.setdefault(slot["token_id"], []).append(slot)
        if mode == "challenge":
            tokens = {tile.token_id: tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary"}
            particles = [tile for tile in session.tile_bank.tiles if tile.kind == "particle"]
            for token_id in answer["token_ids"]:
                session = session.select_tile(tokens[token_id].tile_id)
                particle = answer["particle_choices"].get(token_id)
                if particle is not None:
                    slot = next(
                        slot for slot in slots_by_token[token_id]
                        if particle in slot["allowed_particles"]
                    )
                    choice_tile = next(
                        tile for tile in particles
                        if tile.token_id == token_id and tile.display_text == particle
                        and slot["slot_id"] in tile.slot_ids
                    )
                    session = session.select_tile(choice_tile.tile_id, slot_id=slot["slot_id"])
            return session

        guided_tiles = [tile for tile in session.tile_bank.tiles if tile.kind == "guided"]
        for token_id in answer["token_ids"]:
            wanted_particle = answer["particle_choices"].get(token_id)
            wanted_slots = {}
            if wanted_particle is not None:
                slot = next(
                    slot for slot in slots_by_token[token_id]
                    if wanted_particle in slot["allowed_particles"]
                )
                wanted_slots[slot["slot_id"]] = wanted_particle
            tile = next(
                tile for tile in guided_tiles
                if tile.token_id == token_id
                and {choice.slot_id: choice.particle for choice in tile.particle_choices} == wanted_slots
            )
            session = session.select_tile(tile.tile_id)
        return session

    def test_challenge_reconstruction_attaches_particles_by_slot_reference(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        for tile in session.tile_bank.tiles:
            if tile.display_text in ("明日", "学校", "に", "行きます"):
                session = session.select_tile(tile.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "明日、学校に行きます。")
        self.assertEqual(result.mode, "challenge")
        self.assertEqual(result.token_sequence, ("tomorrow", "school", "go"))
        self.assertEqual(result.particle_assignments[0].slot_id, "destination_particle")

    def test_guided_reconstruction_does_not_append_particle_twice(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "guided")
        for display in ("明日", "学校に", "行きます"):
            tile = next(tile for tile in session.tile_bank.tiles if tile.display_text == display)
            session = session.select_tile(tile.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "明日、学校に行きます。")
        self.assertEqual([x.particle for x in result.particle_assignments], ["に"])

    def test_vocabulary_order_follows_the_selected_tiles(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        for token_id in ("go", "tomorrow", "school"):
            tile = next(tile for tile in session.tile_bank.tiles if tile.token_id == token_id and tile.kind == "vocabulary")
            session = session.select_tile(tile.tile_id)
        particle = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "へ")
        session = session.select_tile(particle.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "行きます。明日、学校へ")
        self.assertEqual(result.token_sequence, ("go", "tomorrow", "school"))

    def test_particle_uses_the_selected_slot_assignment_not_tile_position(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        ni = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "に")
        school = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == "school")
        session = session.select_tile(ni.tile_id, slot_id="destination_particle").select_tile(school.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "学校に")
        self.assertTrue(any("explicit reference" in warning for warning in result.warnings))

    def test_particle_without_selected_token_is_kept_with_warning(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        ni = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "に")
        result = self.reconstructor.reconstruct(
            session.select_tile(ni.tile_id, slot_id="destination_particle"), scenario
        )
        self.assertEqual(result.surface_text, "に")
        self.assertTrue(any("has no selected Token" in warning for warning in result.warnings))

    def test_punctuation_rules_are_explicit_and_applied_after_tokens(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        for token_id in ("tomorrow", "school", "go"):
            tile = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == token_id)
            session = session.select_tile(tile.tile_id)
            if token_id == "school":
                particle = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "に")
                session = session.select_tile(particle.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "明日、学校に行きます。")
        self.assertEqual(result.applied_punctuation_rule_ids, (
            "n5_going_somewhere_comma_1", "n5_going_somewhere_period_2",
        ))

    def test_existing_punctuation_in_display_text_is_preserved(self):
        scenario = self.by_id["n5_self_introduction"]
        session = self.new_session(scenario, "challenge")
        greeting = next(tile for tile in session.tile_bank.tiles if tile.token_id == "greeting")
        result = self.reconstructor.reconstruct(session.select_tile(greeting.tile_id), scenario)
        self.assertEqual(result.surface_text, "はじめまして。")

    def test_punctuation_already_in_display_text_is_not_duplicated(self):
        scenario_data = self.by_id["n5_self_introduction"].to_dict()
        scenario_data["punctuation_rules"].append({
            "rule_id": "greeting_period", "after_token_id": "greeting", "text": "。",
        })
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario, "challenge")
        greeting = next(tile for tile in session.tile_bank.tiles if tile.token_id == "greeting")
        result = self.reconstructor.reconstruct(session.select_tile(greeting.tile_id), scenario)
        self.assertEqual(result.surface_text, "はじめまして。")
        self.assertNotIn("greeting_period", result.applied_punctuation_rule_ids)

    def test_missing_punctuation_metadata_warns_without_guessing(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["punctuation_rules"] = []
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario, "challenge")
        tile = next(tile for tile in session.tile_bank.tiles if tile.token_id == "tomorrow")
        result = self.reconstructor.reconstruct(session.select_tile(tile.tile_id), scenario)
        self.assertEqual(result.surface_text, "明日")
        self.assertTrue(any("no punctuation rules" in warning for warning in result.warnings))

    def test_older_scenario_without_punctuation_field_is_supported_with_warning(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        del scenario_data["punctuation_rules"]
        scenario = GameScenario.from_dict(scenario_data)
        self.assertEqual(scenario.data["punctuation_rules"], [])
        session = self.new_session(scenario, "challenge")
        school = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == "school")
        result = self.reconstructor.reconstruct(session.select_tile(school.tile_id), scenario)
        self.assertEqual(result.surface_text, "学校")
        self.assertTrue(any("no punctuation rules" in warning for warning in result.warnings))

    def test_empty_construction_returns_empty_result(self):
        scenario = self.by_id["n5_going_somewhere"]
        result = self.reconstructor.reconstruct(self.new_session(scenario, "challenge"), scenario)
        self.assertTrue(result.is_empty)
        self.assertEqual(result.surface_text, "")
        self.assertEqual(result.selected_tile_ids, ())

    def test_partial_construction_is_reconstructed_normally(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        tile = next(tile for tile in session.tile_bank.tiles if tile.token_id == "school" and tile.kind == "vocabulary")
        partial, _ = session.select_tile(tile.tile_id).check_completion()
        result = self.reconstructor.reconstruct(partial, scenario)
        self.assertEqual(partial.construction_status, ConstructionStatus.PARTIAL)
        self.assertEqual(result.surface_text, "学校")

    def test_complete_construction_reconstructs_normally(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.select_answer(scenario, scenario.data["accepted_answers"][0], "challenge")
        complete, progress = session.check_completion()
        self.assertTrue(progress.is_complete)
        result = self.reconstructor.reconstruct(complete, scenario)
        self.assertEqual(complete.construction_status, ConstructionStatus.COMPLETE)
        self.assertEqual(result.surface_text, "明日、学校に行きます。")

    def test_wrong_particle_is_preserved_and_reconstructed(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario, "challenge")
        school = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == "school")
        wrong_particle = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "で")
        session = session.select_tile(school.tile_id).select_tile(wrong_particle.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "学校で")
        self.assertEqual(result.particle_assignments[0].particle, "で")

    def test_wrong_order_still_reconstructs_without_reordering(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        for token_id in ("go", "school", "tomorrow"):
            tile = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == token_id)
            session = session.select_tile(tile.tile_id)
            if token_id == "school":
                particle = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "に")
                session = session.select_tile(particle.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "行きます。学校に明日、")

    def test_duplicate_particles_in_same_slot_are_kept(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario, "challenge")
        school = next(tile for tile in session.tile_bank.tiles if tile.kind == "vocabulary" and tile.token_id == "school")
        ni = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "に")
        de = next(tile for tile in session.tile_bank.tiles if tile.kind == "particle" and tile.display_text == "で")
        session = session.select_tile(school.tile_id).select_tile(ni.tile_id).select_tile(de.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.surface_text, "学校にで")
        self.assertEqual([item.particle for item in result.particle_assignments], ["に", "で"])
        self.assertEqual([item.slot_id for item in result.particle_assignments], ["destination_particle"] * 2)

    def test_reconstruction_preserves_tile_references(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.new_session(scenario, "challenge")
        school = next(tile for tile in session.tile_bank.tiles if tile.token_id == "school" and tile.kind == "vocabulary")
        particle = next(tile for tile in session.tile_bank.tiles if tile.token_id == "school" and tile.kind == "particle" and tile.display_text == "へ")
        session = session.select_tile(school.tile_id).select_tile(particle.tile_id)
        result = self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(result.selected_tile_ids, session.selected_tile_ids)
        self.assertEqual(result.particle_assignments[0].tile_id, particle.tile_id)
        self.assertEqual(result.particle_assignments[0].token_id, "school")
        self.assertEqual(result.particle_assignments[0].slot_id, "destination_particle")

    def test_reconstruction_does_not_mutate_session_or_scenario(self):
        scenario = self.by_id["n5_going_somewhere"]
        scenario_before = deepcopy(scenario.data)
        session = self.select_answer(scenario, scenario.data["accepted_answers"][0], "challenge")
        session_before = deepcopy(session)
        self.reconstructor.reconstruct(session, scenario)
        self.assertEqual(session, session_before)
        self.assertEqual(scenario.data, scenario_before)

    def test_all_twelve_existing_accepted_answers_reconstruct_in_both_modes(self):
        expected = {
            "n5_self_introduction": {"a1": "私は学生です。", "a2": "はじめまして。私は学生です。"},
            "n5_going_somewhere": {"a1": "明日、学校に行きます。", "a2": "明日、学校へ行きます。"},
            "n5_studying_at_school": {"a1": "学校で勉強します。", "a2": "今日、学校で勉強します。"},
            "n5_with_a_friend": {"a1": "友達と映画を見ます。", "a2": "週末、友達と映画を見ます。"},
            "n5_food_preference": {"a1": "すしが好きです。", "a2": "私はすしが好きです。"},
            "n5_yesterdays_activities": {"a1": "昨日、本を読みました。", "a2": "昨日、家で本を読みました。"},
        }
        checked = 0
        for scenario in self.scenarios:
            actual = {answer["answer_id"]: answer["text"] for answer in scenario.data["accepted_answers"]}
            self.assertEqual(actual, expected[scenario.scenario_id])
            for answer in scenario.data["accepted_answers"]:
                for mode in ("challenge", "guided"):
                    with self.subTest(scenario=scenario.scenario_id, answer=answer["answer_id"], mode=mode):
                        session = self.select_answer(scenario, answer, mode)
                        result = self.reconstructor.reconstruct(session, scenario)
                        self.assertEqual(result.surface_text, answer["text"])
                        self.assertEqual(result.token_sequence, tuple(answer["token_ids"]))
                        self.assertEqual(result.selected_tile_ids, session.selected_tile_ids)
                        self.assertFalse(result.is_empty)
                        self.assertFalse(result.warnings, result.warnings)
                        checked += 1
        self.assertEqual(checked, 24)

    def test_all_scenarios_reconstruct_nonempty_banks_in_both_modes(self):
        for scenario in self.scenarios:
            for mode in ("challenge", "guided"):
                with self.subTest(scenario=scenario.scenario_id, mode=mode):
                    session = self.new_session(scenario, mode)
                    for tile in session.tile_bank.tiles:
                        if tile.kind == "particle" and len(tile.slot_ids) > 1:
                            slot_id = tile.slot_ids[0]
                            session = session.select_tile(tile.tile_id, slot_id=slot_id)
                        else:
                            session = session.select_tile(tile.tile_id)
                    result = self.reconstructor.reconstruct(session, scenario)
                    self.assertFalse(result.is_empty)
                    self.assertTrue(result.surface_text)


    def test_duplicate_token_occurrence_keeps_particle_unresolved_instead_of_reusing_first_host(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["punctuation_rules"].append({
            "rule_id": "ambiguous_school_period",
            "after_token_id": "school",
            "text": "。",
        })
        scenario = GameScenario.from_dict(scenario_data)
        bank = self.new_session(scenario, "challenge").tile_bank
        school = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == "school")
        duplicate = replace(school, tile_id=school.tile_id + "::duplicate-occurrence")
        bank = replace(bank, tiles=bank.tiles + (duplicate,))
        session = GameSession.start(scenario, bank)
        particle = next(t for t in bank.tiles if t.kind == "particle" and t.token_id == "school"
                        and any(c.slot_id == "destination_particle" and c.particle == "に"
                                for c in t.particle_choices))
        session = (session.select_tile(school.tile_id)
                   .select_tile(duplicate.tile_id)
                   .select_tile(particle.tile_id, slot_id="destination_particle"))

        result = self.reconstructor.reconstruct(session, scenario)

        self.assertEqual(result.surface_text, "学校学校に")
        self.assertTrue(any("ambiguous" in warning.lower() for warning in result.warnings), result.warnings)
        self.assertNotIn("ambiguous_school_period", result.applied_punctuation_rule_ids)
        self.assertTrue(any("ambiguous Token occurrence" in warning for warning in result.warnings),
                        result.warnings)
        self.assertNotEqual(result.surface_text, "学校に学校に")


if __name__ == "__main__":
    unittest.main()
