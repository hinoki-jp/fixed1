from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import random
import unittest

from src.game.game_session import GameSession
from src.game.language_evaluation import (
    EvaluationInput,
    LanguageEvaluationEngine,
    MatchType,
    NormalizedParticleAssignment,
)
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder
from src.game.sentence_reconstructor import SentenceReconstructor


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class UnverifiedHandlingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.engine = LanguageEvaluationEngine()
        cls.composer = ParticleComposer()
        cls.reconstructor = SentenceReconstructor()

    def test_no_match_and_allowed_unaccepted_particle_stay_unverified(self):
        original = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        data = original.to_dict()
        data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(data)
        bank = ScenarioTileBuilder(rng=random.Random(7)).build(self.composer.compose(scenario, "challenge"), shuffle=False)
        session = GameSession.start(scenario, bank)
        for token_id in ("tomorrow", "school", "go"):
            tile = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == token_id)
            session = session.select_tile(tile.tile_id)
            if token_id == "school":
                particle = next(t for t in bank.tiles if t.kind == "particle" and t.display_text == "で")
                session = session.select_tile(particle.tile_id)
        checked, progress = session.check_completion()
        reconstruction = self.reconstructor.reconstruct(checked, scenario)
        submission = EvaluationInput.from_reconstruction(
            reconstruction, construction_status=checked.construction_status.value,
            missing_token_ids=progress.missing_token_ids,
            missing_particle_slot_ids=progress.missing_particle_slot_ids,
        )
        result = self.engine.evaluate(submission, scenario)
        self.assertEqual(result.match_type, MatchType.NO_MATCH)
        self.assertTrue(all(d.status.value == "unverified" for d in result.dimensions.values()))
        self.assertFalse(any(d.status.value == "needs_improvement" for d in result.dimensions.values()))

    def test_conflicting_particles_in_one_slot_are_preserved_and_evaluate_no_match(self):
        original = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        data = original.to_dict()
        data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(data)
        bank = ScenarioTileBuilder(rng=random.Random(9)).build(self.composer.compose(scenario, "challenge"), shuffle=False)
        session = GameSession.start(scenario, bank)
        for token_id in ("tomorrow", "school"):
            tile = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == token_id)
            session = session.select_tile(tile.tile_id)
            if token_id == "school":
                for particle_text in ("に", "で"):
                    particle = next(t for t in bank.tiles if t.kind == "particle" and t.display_text == particle_text)
                    session = session.select_tile(particle.tile_id, slot_id="destination_particle")
        go = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == "go")
        session = session.select_tile(go.tile_id)
        checked, progress = session.check_completion()
        reconstruction = self.reconstructor.reconstruct(checked, scenario)
        submission = EvaluationInput.from_reconstruction(
            reconstruction, construction_status=checked.construction_status.value,
            missing_token_ids=progress.missing_token_ids,
            missing_particle_slot_ids=progress.missing_particle_slot_ids,
        )
        self.assertEqual([a.particle for a in submission.particle_assignments], ["で", "に"])
        result = self.engine.evaluate(submission, scenario)
        self.assertEqual(result.match_type, MatchType.NO_MATCH)
        self.assertEqual(tuple(d.status.value for d in result.dimensions.values()), ("unverified",) * 4)

    def test_unverified_answer_fixture_is_diagnostic_only_and_never_promoted(self):
        source = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        data = source.to_dict()
        candidate = deepcopy(data["accepted_answers"][0])
        candidate.update(answer_id="unverified_fixture", evaluation_status="unverified", review_status="needs_review",
                         token_ids=["school", "tomorrow", "go"])
        data["unverified_answers"] = [candidate]
        scenario = GameScenario.from_dict(data)
        answer = candidate
        bank = ScenarioTileBuilder(rng=random.Random(5)).build(self.composer.compose(scenario, "guided"), shuffle=False)
        session = GameSession.start(scenario, bank)
        for token_id in answer["token_ids"]:
            particle = answer["particle_choices"].get(token_id)
            slots = [s for s in scenario.data["particle_slots"] if s["token_id"] == token_id]
            expected = {(s["slot_id"], particle) for s in slots} if particle is not None else set()
            tile = next(t for t in bank.tiles if t.kind == "guided" and t.token_id == token_id
                        and {(c.slot_id, c.particle) for c in t.particle_choices} == expected)
            session = session.select_tile(tile.tile_id)
        checked, progress = session.check_completion()
        reconstruction = self.reconstructor.reconstruct(checked, scenario)
        submission = EvaluationInput.from_reconstruction(
            reconstruction, construction_status=checked.construction_status.value,
            missing_token_ids=progress.missing_token_ids,
            missing_particle_slot_ids=progress.missing_particle_slot_ids,
        )
        result = self.engine.evaluate(submission, scenario)
        self.assertEqual(result.match_type, MatchType.UNVERIFIED_MATCH)
        self.assertIsNone(result.matched_answer_id)
        self.assertTrue(all(d.status.value == "unverified" for d in result.dimensions.values()))

    def test_empty_and_partial_are_not_compared_to_accepted_answers(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        base = EvaluationInput("n5_going_somewhere", "challenge", "", (), (), True, "EMPTY")
        result = self.engine.evaluate(base, scenario)
        self.assertEqual(result.match_type, MatchType.NOT_EVALUATED_INCOMPLETE)
        partial = replace(base, surface_text="明日", token_sequence=("tomorrow",), is_empty=False,
                          construction_status="PARTIAL", missing_token_ids=("school", "go"))
        result = self.engine.evaluate(partial, scenario)
        self.assertEqual(result.match_type, MatchType.NOT_EVALUATED_INCOMPLETE)
        self.assertTrue(all(d.status.value == "unverified" for d in result.dimensions.values()))

    def test_scenario_mismatch_is_contract_error_and_engine_is_read_only(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        # Structural input uses semantic references only; no source record is mutated.
        submission = EvaluationInput(
            scenario.scenario_id, "challenge", answer["text"], tuple(answer["token_ids"]),
            (NormalizedParticleAssignment("school", "destination_particle", "に"),),
            False, "COMPLETE",
        )
        before_scenario = deepcopy(scenario.data)
        before_input = deepcopy(submission)
        with self.assertRaisesRegex(ValueError, "scenario_id"):
            self.engine.evaluate(replace(submission, scenario_id="another"), scenario)
        self.engine.evaluate(submission, scenario)
        self.assertEqual(scenario.data, before_scenario)
        self.assertEqual(submission, before_input)


if __name__ == "__main__":
    unittest.main()
