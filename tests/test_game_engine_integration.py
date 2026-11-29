"""Phase B5 end-to-end checks across the real v0.2 game engine modules."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import random
import unittest

from src.game.construction_state import ConstructionStatus
from src.game.game_session import GameSession, GameSessionError
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBank, ScenarioTileBuilder
from src.game.sentence_reconstructor import SentenceReconstructor, SentenceReconstructionError


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"
MODES = ("challenge", "guided")


class GameEngineIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {scenario.scenario_id: scenario for scenario in cls.scenarios}
        cls.composer = ParticleComposer()
        cls.reconstructor = SentenceReconstructor()

    def make_session(self, scenario, mode):
        """Use every production construction stage; never synthesize a main-path bank."""
        composition = self.composer.compose(scenario, mode)
        bank = ScenarioTileBuilder(rng=random.Random(19)).build(composition, shuffle=False)
        return GameSession.start(scenario, bank)

    def test_all_scenarios_build_real_sessions_and_reconstruct_selections_in_both_modes(self):
        self.assertEqual(len(self.scenarios), 6)
        for scenario in self.scenarios:
            original_scenario = deepcopy(scenario.data)
            for mode in MODES:
                with self.subTest(scenario=scenario.scenario_id, mode=mode):
                    composition = self.composer.compose(scenario, mode)
                    original_composition = deepcopy(composition)
                    bank = ScenarioTileBuilder(rng=random.Random(19)).build(composition, shuffle=False)
                    original_bank = deepcopy(bank)
                    session = GameSession.start(scenario, bank)
                    self.assertTrue(composition.tiles)
                    self.assertTrue(bank.tiles)
                    self.assertEqual(len({t.tile_id for t in composition.tiles}), len(composition.tiles))
                    self.assertEqual(len({t.tile_id for t in bank.tiles}), len(bank.tiles))
                    self.assertEqual({t.token_id for t in composition.tiles},
                                     {t.token_id for t in bank.tiles})
                    selected = session
                    for tile in bank.tiles:
                        if tile.kind == "particle" and len(tile.slot_ids) > 1:
                            selected = selected.select_tile(tile.tile_id, slot_id=tile.slot_ids[0])
                        else:
                            selected = selected.select_tile(tile.tile_id)
                    result = self.reconstructor.reconstruct(selected, scenario)
                    self.assertTrue(result.surface_text)
                    self.assertEqual(result.selected_tile_ids, selected.selected_tile_ids)
                    self.assertEqual(result.token_sequence,
                                     tuple(t.token_id for t in selected.construction.selected_tiles if t.kind != "particle"))
                    self.assertEqual(composition, original_composition)
                    self.assertEqual(bank, original_bank)
                    self.assertEqual(scenario.data, original_scenario)

    def test_all_accepted_answers_reconstruct_in_both_modes(self):
        count = 0
        for scenario in self.scenarios:
            for answer in scenario.data["accepted_answers"]:
                for mode in MODES:
                    with self.subTest(scenario=scenario.scenario_id, answer=answer["answer_id"], mode=mode):
                        session = self.make_session(scenario, mode)
                        session = self._select_answer_by_fixture(session, scenario, answer)
                        result = self.reconstructor.reconstruct(session, scenario)
                        self.assertEqual(result.surface_text, answer["text"])
                        self.assertEqual(result.token_sequence, tuple(answer["token_ids"]))
                        expected = {(slot["slot_id"], answer["particle_choices"][slot["token_id"]])
                                    for slot in scenario.data["particle_slots"]
                                    if slot["token_id"] in answer["particle_choices"]}
                        self.assertEqual({(a.slot_id, a.particle) for a in result.particle_assignments}, expected)
                        self.assertEqual(len(result.particle_assignments), len(expected))
                        self.assertFalse(result.warnings, result.warnings)
                        self.assertEqual(result.selected_tile_ids, session.selected_tile_ids)
                        count += 1
        self.assertEqual(count, 24)

    def _select_answer_by_fixture(self, session, scenario, answer):
        """Interpret the dataset fixture as test input, never expose it to engine APIs."""
        bank = session.tile_bank
        slots_by_token = {}
        for slot in scenario.data["particle_slots"]:
            slots_by_token.setdefault(slot["token_id"], []).append(slot["slot_id"])
        for token_id in answer["token_ids"]:
            particle = answer["particle_choices"].get(token_id)
            if session.mode == "guided":
                expected_slots = {slot_id for slot_id in slots_by_token.get(token_id, ()) if particle is not None}
                tile = next(t for t in bank.tiles if t.kind == "guided" and t.token_id == token_id
                            and {(c.slot_id, c.particle) for c in t.particle_choices}
                            == {(slot_id, particle) for slot_id in expected_slots})
                session = session.select_tile(tile.tile_id)
            else:
                tile = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == token_id)
                session = session.select_tile(tile.tile_id)
                if particle is not None:
                    for slot_id in slots_by_token.get(token_id, ()):
                        particle_tile = next(t for t in bank.tiles if t.kind == "particle" and t.token_id == token_id
                                             and any(c.slot_id == slot_id and c.particle == particle
                                                     for c in t.particle_choices))
                        session = session.select_tile(particle_tile.tile_id, slot_id=slot_id)
        return session

    def test_progressive_check_preserves_state_and_completion_is_not_language_evaluation(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.make_session(scenario, "challenge")
        tomorrow = next(t for t in session.tile_bank.tiles if t.token_id == "tomorrow")
        session = session.select_tile(tomorrow.tile_id)
        partial, progress = session.check_completion()
        self.assertEqual(partial.construction_status, ConstructionStatus.PARTIAL)
        self.assertEqual(partial.selected_tile_ids, (tomorrow.tile_id,))
        self.assertEqual(progress.missing_token_ids, ("school", "go"))
        school = next(t for t in partial.tile_bank.tiles if t.kind == "vocabulary" and t.token_id == "school")
        particle = next(t for t in partial.tile_bank.tiles if t.kind == "particle" and t.display_text == "へ")
        go = next(t for t in partial.tile_bank.tiles if t.kind == "vocabulary" and t.token_id == "go")
        continued = partial.select_tile(school.tile_id).select_tile(particle.tile_id).select_tile(go.tile_id)
        complete, progress = continued.check_completion()
        self.assertEqual(complete.construction_status, ConstructionStatus.COMPLETE)
        self.assertTrue(progress.is_complete)
        self.assertEqual(complete.selected_tile_ids, (tomorrow.tile_id, school.tile_id, particle.tile_id, go.tile_id))
        self.assertFalse(hasattr(complete, "evaluation"))
        self.assertEqual(self.reconstructor.reconstruct(complete, scenario).surface_text, "明日、学校へ行きます。")

    def test_wrong_attempts_remain_selectable_and_reconstruct_without_correction(self):
        data = self.by_id["n5_going_somewhere"].to_dict()
        data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(data)
        session = self.make_session(scenario, "challenge")
        bank = session.tile_bank
        go = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == "go")
        school = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == "school")
        de = next(t for t in bank.tiles if t.kind == "particle" and t.display_text == "で")
        ni = next(t for t in bank.tiles if t.kind == "particle" and t.display_text == "に")
        attempt = session.select_tile(go.tile_id).select_tile(school.tile_id)
        attempt = attempt.select_tile(de.tile_id).select_tile(ni.tile_id)
        self.assertEqual(attempt.selected_tile_ids, (go.tile_id, school.tile_id, de.tile_id, ni.tile_id))
        checked, _ = attempt.check_completion()
        self.assertEqual(checked.selected_tile_ids, attempt.selected_tile_ids)
        result = self.reconstructor.reconstruct(checked, scenario)
        self.assertEqual(result.surface_text, "行きます。学校でに")
        self.assertEqual([x.particle for x in result.particle_assignments], ["で", "に"])

    def test_guided_required_and_optional_particle_selections(self):
        scenario = self.by_id["n5_yesterdays_activities"]
        session = self.make_session(scenario, "guided")
        plain_home = next(t for t in session.tile_bank.tiles if t.token_id == "home" and not t.particle_choices)
        with_particle = next(t for t in session.tile_bank.tiles if t.token_id == "home" and t.particle_choices)
        self.assertEqual(plain_home.display_text, "家")
        self.assertEqual(with_particle.display_text, "家で")
        required_book = next(t for t in session.tile_bank.tiles if t.token_id == "book" and t.particle_choices)
        self.assertEqual(required_book.display_text, "本を")
        chosen = session.select_tile(required_book.tile_id).select_tile(plain_home.tile_id)
        result = self.reconstructor.reconstruct(chosen, scenario)
        self.assertEqual(result.surface_text, "本を家")

    def test_empty_or_wrong_order_reconstruction_and_punctuation_binding(self):
        scenario = self.by_id["n5_going_somewhere"]
        session = self.make_session(scenario, "challenge")
        go = next(t for t in session.tile_bank.tiles if t.kind == "vocabulary" and t.token_id == "go")
        tomorrow = next(t for t in session.tile_bank.tiles if t.kind == "vocabulary" and t.token_id == "tomorrow")
        wrong_order = session.select_tile(go.tile_id).select_tile(tomorrow.tile_id)
        result = self.reconstructor.reconstruct(wrong_order, scenario)
        self.assertEqual(result.surface_text, "行きます。明日、")
        self.assertEqual(result.applied_punctuation_rule_ids,
                         ("n5_going_somewhere_period_2", "n5_going_somewhere_comma_1"))
        no_punctuation = scenario.to_dict()
        no_punctuation["punctuation_rules"] = []
        no_punctuation_scenario = GameScenario.from_dict(no_punctuation)
        self.assertTrue(self.reconstructor.reconstruct(self.make_session(no_punctuation_scenario, "guided"),
                                                       no_punctuation_scenario).warnings)

    def test_isolation_reconstructor_immutability_and_scenario_mismatch(self):
        scenario = self.by_id["n5_going_somewhere"]
        first = self.make_session(scenario, "challenge")
        second = self.make_session(scenario, "challenge")
        tile = first.tile_bank.tiles[0]
        first = first.select_tile(tile.tile_id)
        self.assertEqual(second.selected_tile_ids, ())
        before = (deepcopy(first), deepcopy(scenario.data))
        self.reconstructor.reconstruct(first, scenario)
        self.assertEqual(first, before[0])
        self.assertEqual(scenario.data, before[1])
        other = self.by_id["n5_self_introduction"]
        with self.assertRaisesRegex(SentenceReconstructionError, "scenario_id"):
            self.reconstructor.reconstruct(first, other)

    def test_start_rejects_invalid_mode_duplicate_ids_and_missing_required_elements(self):
        scenario = self.by_id["n5_going_somewhere"]
        bank = self.make_session(scenario, "challenge").tile_bank
        bad_mode = replace(bank, mode="invalid")
        with self.assertRaisesRegex(GameSessionError, "mode"):
            GameSession.start(scenario, bad_mode)
        duplicate = replace(bank, tiles=bank.tiles + (bank.tiles[0],))
        with self.assertRaisesRegex(GameSessionError, "duplicate tile IDs"):
            GameSession.start(scenario, duplicate)
        missing_token = replace(bank, tiles=tuple(t for t in bank.tiles if t.token_id != "go"))
        with self.assertRaisesRegex(GameSessionError, "required token"):
            GameSession.start(scenario, missing_token)
        missing_particle = replace(bank, tiles=tuple(t for t in bank.tiles if t.kind != "particle"))
        with self.assertRaisesRegex(GameSessionError, "required particle slot"):
            GameSession.start(scenario, missing_particle)

    def test_select_rejects_unknown_tile_and_unknown_slot_with_clear_errors(self):
        session = self.make_session(self.by_id["n5_going_somewhere"], "challenge")
        with self.assertRaisesRegex(GameSessionError, "Unknown tile_id"):
            session.select_tile("missing")
        particle = next(t for t in session.tile_bank.tiles if t.kind == "particle")
        with self.assertRaisesRegex(GameSessionError, "Unknown particle slot_id"):
            session.select_tile(particle.tile_id, slot_id="missing")

    def test_start_reports_unknown_token_slot_and_unassigned_particle_references(self):
        scenario = self.by_id["n5_going_somewhere"]
        bank = self.make_session(scenario, "challenge").tile_bank
        vocab_index = next(i for i, tile in enumerate(bank.tiles) if tile.kind == "vocabulary")
        tiles = list(bank.tiles)
        tiles[vocab_index] = replace(tiles[vocab_index], token_id="missing_token")
        with self.assertRaisesRegex(GameSessionError, "unknown token"):
            GameSession.start(scenario, replace(bank, tiles=tuple(tiles)))

        particle_index = next(i for i, tile in enumerate(bank.tiles) if tile.kind == "particle")
        tiles = list(bank.tiles)
        tiles[particle_index] = replace(tiles[particle_index], slot_ids=("missing_slot",))
        with self.assertRaisesRegex(GameSessionError, "unknown slot"):
            GameSession.start(scenario, replace(bank, tiles=tuple(tiles)))

        tiles = [replace(tile, particle_choices=()) if tile.kind == "particle" else tile
                 for tile in bank.tiles]
        with self.assertRaisesRegex(GameSessionError, "required particle slot"):
            GameSession.start(scenario, replace(bank, tiles=tuple(tiles)))


if __name__ == "__main__":
    unittest.main()
