from pathlib import Path
from copy import deepcopy
import random
import unittest

from src.game.language_evaluation import LanguageEvaluationEngine, MatchType
from src.game.particle_composer import ParticleComposer
from src.game.play_flow import GamePlayFlow, PlayFlowError
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder
from src.game.sentence_reconstructor import SentenceReconstructor


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"
MODES = ("challenge", "guided")


class CountingEngine(LanguageEvaluationEngine):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def evaluate(self, submission, scenario):
        self.calls += 1
        return super().evaluate(submission, scenario)


class GamePlayFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repository = ScenarioRepository(DATASET)
        cls.scenarios = cls.repository.load()

    def make_flow(self, engine=None):
        return GamePlayFlow(
            self.repository,
            composer=ParticleComposer(),
            tile_builder=ScenarioTileBuilder(rng=random.Random(8)),
            reconstructor=SentenceReconstructor(),
            evaluation_engine=engine,
        )

    @staticmethod
    def select_answer(flow, play, answer):
        slots_by_token = {}
        for slot in play.scenario.data["particle_slots"]:
            slots_by_token.setdefault(slot["token_id"], []).append(slot["slot_id"])
        for token_id in answer["token_ids"]:
            particle = answer["particle_choices"].get(token_id)
            if play.session.mode == "guided":
                expected = ({(slot_id, particle) for slot_id in slots_by_token.get(token_id, ())}
                            if particle is not None else set())
                tile = next(t for t in play.session.tile_bank.tiles if t.kind == "guided"
                            and t.token_id == token_id
                            and {(c.slot_id, c.particle) for c in t.particle_choices} == expected)
                play = flow.select_tile(play, tile.tile_id)
            else:
                tile = next(t for t in play.session.tile_bank.tiles if t.kind == "vocabulary"
                            and t.token_id == token_id)
                play = flow.select_tile(play, tile.tile_id)
                if particle is not None:
                    for slot_id in slots_by_token.get(token_id, ()):
                        p_tile = next(t for t in play.session.tile_bank.tiles if t.kind == "particle"
                                      and t.token_id == token_id
                                      and any(c.slot_id == slot_id and c.particle == particle
                                              for c in t.particle_choices))
                        play = flow.select_tile(play, p_tile.tile_id, slot_id=slot_id)
        return play

    def test_full_repository_pipeline_starts_and_submits_all_scenarios_in_both_modes(self):
        self.assertEqual(len(self.scenarios), 6)
        cases = 0
        flow = self.make_flow()
        for scenario in self.scenarios:
            scenario_before = deepcopy(scenario.data)
            for mode in MODES:
                with self.subTest(scenario=scenario.scenario_id, mode=mode):
                    play = flow.start(scenario.scenario_id, mode)
                    self.assertEqual(play.session.scenario_id, scenario.scenario_id)
                    self.assertEqual(play.session.mode, mode)
                    self.assertTrue(play.session.tile_bank.tiles)
                    answer = scenario.data["accepted_answers"][0]
                    play = self.select_answer(flow, play, answer)
                    submitted = flow.submit(play)
                    self.assertEqual(submitted.evaluation.match_type, MatchType.ACCEPTED_MATCH)
                    self.assertEqual(submitted.reconstruction.surface_text, answer["text"])
                    self.assertEqual(submitted.session.selected_tile_ids, play.session.selected_tile_ids)
                    self.assertEqual(scenario.data, scenario_before)
                    cases += 1
        self.assertEqual(cases, 12)

    def test_check_and_tile_actions_never_evaluate_but_submit_does(self):
        engine = CountingEngine()
        flow = self.make_flow(engine)
        scenario = self.scenarios[1]
        play = flow.start(scenario.scenario_id, "challenge")
        tile = next(t for t in play.session.tile_bank.tiles if t.kind == "vocabulary")
        selected = flow.select_tile(play, tile.tile_id)
        self.assertEqual(engine.calls, 0)
        checked, _ = flow.check_completion(selected)
        self.assertEqual(engine.calls, 0)
        submitted = flow.submit(checked)
        self.assertEqual(engine.calls, 1)
        self.assertIsNotNone(submitted.evaluation)

    def test_state_is_immutable_and_actions_after_submit_keep_construction(self):
        flow = self.make_flow()
        scenario = self.scenarios[1]
        play = flow.start(scenario.scenario_id, "challenge")
        tile = next(t for t in play.session.tile_bank.tiles if t.kind == "vocabulary")
        selected = flow.select_tile(play, tile.tile_id)
        submitted = flow.submit(selected)
        continued = flow.select_tile(submitted, next(t.tile_id for t in submitted.session.tile_bank.tiles
                                                      if t.kind == "vocabulary" and t.tile_id not in submitted.session.selected_tile_ids))
        self.assertEqual(play.session.selected_tile_ids, ())
        self.assertEqual(selected.session.selected_tile_ids, (tile.tile_id,))
        self.assertEqual(len(continued.session.selected_tile_ids), 2)
        self.assertIsNone(continued.evaluation)
        self.assertEqual(submitted.session.selected_tile_ids, (tile.tile_id,))

    def test_edit_controls_remove_reorder_clear_and_start_errors(self):
        flow = self.make_flow()
        scenario = self.scenarios[1]
        play = flow.start(scenario.scenario_id, "challenge")
        vocabulary = [t for t in play.session.tile_bank.tiles if t.kind == "vocabulary"][:2]
        selected = flow.select_tile(play, vocabulary[0].tile_id)
        selected = flow.select_tile(selected, vocabulary[1].tile_id)
        reordered = flow.reorder_tile(selected, vocabulary[1].tile_id, 0)
        self.assertEqual(reordered.session.selected_tile_ids[0], vocabulary[1].tile_id)
        removed = flow.remove_tile(reordered, vocabulary[1].tile_id)
        self.assertEqual(removed.session.selected_tile_ids, (vocabulary[0].tile_id,))
        cleared = flow.clear(removed)
        self.assertEqual(cleared.session.selected_tile_ids, ())
        with self.assertRaisesRegex(PlayFlowError, "Unknown scenario_id"):
            flow.start("unknown_scenario", "challenge")


if __name__ == "__main__":
    unittest.main()
