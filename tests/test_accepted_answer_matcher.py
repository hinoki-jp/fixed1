from dataclasses import replace
from pathlib import Path
import random
import unittest

from src.game.game_session import GameSession
from src.game.language_evaluation import (
    AcceptedAnswerMatcher,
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


class AcceptedAnswerMatcherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.composer = ParticleComposer()
        cls.reconstructor = SentenceReconstructor()
        cls.engine = LanguageEvaluationEngine()

    def session_for_answer(self, scenario, answer, mode):
        composition = self.composer.compose(scenario, mode)
        bank = ScenarioTileBuilder(rng=random.Random(11)).build(composition, shuffle=False)
        session = GameSession.start(scenario, bank)
        slots_by_token = {}
        for slot in scenario.data["particle_slots"]:
            slots_by_token.setdefault(slot["token_id"], []).append(slot["slot_id"])
        for token_id in answer["token_ids"]:
            particle = answer["particle_choices"].get(token_id)
            if mode == "guided":
                expected = {(slot_id, particle) for slot_id in slots_by_token.get(token_id, ())}
                expected = expected if particle is not None else set()
                tile = next(t for t in bank.tiles if t.kind == "guided" and t.token_id == token_id
                            and {(c.slot_id, c.particle) for c in t.particle_choices} == expected)
                session = session.select_tile(tile.tile_id)
            else:
                tile = next(t for t in bank.tiles if t.kind == "vocabulary" and t.token_id == token_id)
                session = session.select_tile(tile.tile_id)
                if particle is not None:
                    for slot_id in slots_by_token.get(token_id, ()):
                        p_tile = next(t for t in bank.tiles if t.kind == "particle" and t.token_id == token_id
                                      and any(c.slot_id == slot_id and c.particle == particle
                                              for c in t.particle_choices))
                        session = session.select_tile(p_tile.tile_id, slot_id=slot_id)
        checked, progress = session.check_completion()
        reconstruction = self.reconstructor.reconstruct(checked, scenario)
        return EvaluationInput.from_reconstruction(
            reconstruction,
            construction_status=checked.construction_status.value,
            missing_token_ids=progress.missing_token_ids,
            missing_particle_slot_ids=progress.missing_particle_slot_ids,
        )

    def test_all_12_production_answers_match_in_both_modes_and_hybrid_dimensions(self):
        count = 0
        for scenario in self.scenarios:
            for answer in scenario.data["accepted_answers"]:
                for mode in ("challenge", "guided"):
                    with self.subTest(scenario=scenario.scenario_id, answer=answer["answer_id"], mode=mode):
                        submission = self.session_for_answer(scenario, answer, mode)
                        result = self.engine.evaluate(submission, scenario)
                        self.assertEqual(result.match_type, MatchType.ACCEPTED_MATCH)
                        self.assertEqual(result.matched_answer_id, answer["answer_id"])
                        self.assertTrue(all(d.status.value == "good" for d in result.dimensions.values()))
                        self.assertEqual(tuple(result.dimensions), ("grammar", "naturalness", "context", "meaning"))
                        count += 1
        self.assertEqual(count, 24)

    def test_token_order_and_particle_slot_choice_must_match_exactly(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        submission = self.session_for_answer(scenario, answer, "challenge")
        reordered = replace(submission, token_sequence=tuple(reversed(submission.token_sequence)))
        self.assertEqual(self.engine.evaluate(reordered, scenario).match_type, MatchType.NO_MATCH)
        data = scenario.to_dict()
        data["particle_slots"][0]["allowed_particles"].append("で")
        with_extra_choice = GameScenario.from_dict(data)
        wrong_particle = replace(submission, particle_assignments=(
            NormalizedParticleAssignment("school", "destination_particle", "で"),
        ))
        self.assertEqual(self.engine.evaluate(wrong_particle, with_extra_choice).match_type, MatchType.NO_MATCH)
        wrong_slot = replace(submission, particle_assignments=(
            NormalizedParticleAssignment("school", "unknown_slot", "に"),
        ))
        self.assertEqual(self.engine.evaluate(wrong_slot, scenario).match_type, MatchType.NO_MATCH)

    def test_scenario_scope_and_duplicate_token_occurrences_never_guess(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        submission = self.session_for_answer(scenario, answer, "guided")
        other_id = next(x.scenario_id for x in self.scenarios if x.scenario_id != scenario.scenario_id)
        with self.assertRaisesRegex(ValueError, "scenario_id"):
            AcceptedAnswerMatcher().match(replace(submission, scenario_id=other_id), scenario)
        duplicated = replace(submission, token_sequence=submission.token_sequence + (submission.token_sequence[0],))
        self.assertIsNone(AcceptedAnswerMatcher().match(duplicated, scenario))
        self.assertEqual(self.engine.evaluate(duplicated, scenario).match_type, MatchType.NO_MATCH)

    def test_tile_identity_surface_punctuation_and_shuffle_are_not_match_keys(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        submission = self.session_for_answer(scenario, answer, "challenge")
        changed_display = replace(submission, surface_text="different punctuation; ignored", reconstruction_warnings=("warning",))
        match = AcceptedAnswerMatcher().match(changed_display, scenario)
        self.assertIsNotNone(match)
        self.assertEqual(match.answer_id, answer["answer_id"])

    def test_unverified_dimension_metadata_stays_unverified_for_an_accepted_match(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        submission = self.session_for_answer(scenario, answer, "guided")
        data = scenario.to_dict()
        data["evaluation"]["meaning"]["status"] = "unverified"
        changed = GameScenario.from_dict(data)
        result = self.engine.evaluate(submission, changed)
        self.assertEqual(result.match_type, MatchType.ACCEPTED_MATCH)
        self.assertEqual(result.dimensions["meaning"].status.value, "unverified")
        self.assertTrue(all(result.dimensions[x].status.value == "good" for x in ("grammar", "naturalness", "context")))

    def test_unapproved_scenario_never_provides_good(self):
        scenario = next(x for x in self.scenarios if x.scenario_id == "n5_going_somewhere")
        answer = scenario.data["accepted_answers"][0]
        submission = self.session_for_answer(scenario, answer, "guided")
        data = scenario.to_dict()
        data["review"]["status"] = "needs_review"
        result = self.engine.evaluate(submission, GameScenario.from_dict(data))
        self.assertTrue(all(d.status.value == "unverified" for d in result.dimensions.values()))


if __name__ == "__main__":
    unittest.main()
