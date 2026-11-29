from dataclasses import FrozenInstanceError
from types import SimpleNamespace
import unittest

from src.game.language_evaluation import (
    DIMENSION_ORDER,
    DimensionResult,
    EvaluationContractError,
    EvaluationInput,
    EvaluationResult,
    EvaluationStatus,
    MatchType,
    NormalizedParticleAssignment,
)


class EvaluationContractTests(unittest.TestCase):
    def valid_input(self, **changes):
        values = dict(
            scenario_id="scenario_a", mode="challenge", surface_text="学校に行きます。",
            token_sequence=("school", "go"),
            particle_assignments=(NormalizedParticleAssignment("school", "destination", "に"),),
            is_empty=False, construction_status="COMPLETE",
        )
        values.update(changes)
        return EvaluationInput(**values)

    def valid_result(self):
        return EvaluationResult(
            scenario_id="scenario_a", submission_state="COMPLETE", match_type=MatchType.NO_MATCH,
            matched_answer_id=None,
            dimensions={name: DimensionResult(name, EvaluationStatus.UNVERIFIED) for name in DIMENSION_ORDER},
        )

    def test_challenge_and_guided_input_contracts_are_valid(self):
        self.assertEqual(self.valid_input().mode, "challenge")
        guided = self.valid_input(mode="guided")
        self.assertEqual(guided.mode, "guided")
        self.assertEqual(guided.particle_assignments[0].slot_id, "destination")

    def test_invalid_mode_and_construction_status_are_rejected_but_conflicting_particles_are_kept(self):
        with self.assertRaisesRegex(EvaluationContractError, "mode"):
            self.valid_input(mode="other")
        with self.assertRaisesRegex(EvaluationContractError, "construction_status"):
            self.valid_input(construction_status="DONE")
        conflicting = self.valid_input(particle_assignments=(
            NormalizedParticleAssignment("school", "destination", "に"),
            NormalizedParticleAssignment("school", "destination", "で"),
        ))
        self.assertEqual(tuple(x.particle for x in conflicting.particle_assignments), ("で", "に"))

    def test_empty_and_partial_construction_are_representable(self):
        empty = self.valid_input(surface_text="", token_sequence=(), particle_assignments=(),
                                 is_empty=True, construction_status="EMPTY")
        partial = self.valid_input(construction_status="PARTIAL", missing_token_ids=("go",))
        self.assertTrue(empty.is_empty)
        self.assertEqual(partial.missing_token_ids, ("go",))
        with self.assertRaisesRegex(EvaluationContractError, "is_empty"):
            self.valid_input(is_empty=True)

    def test_input_and_result_are_immutable_and_result_has_exact_four_dimensions(self):
        submission = self.valid_input()
        with self.assertRaises(FrozenInstanceError):
            submission.surface_text = "changed"
        result = self.valid_result()
        self.assertEqual(tuple(result.dimensions), DIMENSION_ORDER)
        with self.assertRaises(TypeError):
            result.dimensions["grammar"] = DimensionResult("grammar", EvaluationStatus.GOOD)
        with self.assertRaises(ValueError):
            DimensionResult("other", EvaluationStatus.GOOD)
        with self.assertRaisesRegex(ValueError, "invalid evaluation status"):
            DimensionResult("grammar", "incorrect")
        with self.assertRaisesRegex(ValueError, "exactly"):
            EvaluationResult("scenario_a", "COMPLETE", MatchType.NO_MATCH, None,
                             {"grammar": DimensionResult("grammar", EvaluationStatus.UNVERIFIED)})

    def test_serialization_is_stable_when_requested(self):
        result = self.valid_result()
        self.assertEqual(result.to_dict(), result.to_dict())
        self.assertEqual(tuple(result.to_dict()["dimensions"]), DIMENSION_ORDER)

    def test_reconstruction_adapter_discards_tile_ids_and_keeps_semantic_assignment(self):
        def reconstruction(tile_id):
            return SimpleNamespace(
                scenario_id="scenario_a", mode="challenge", surface_text="学校に行きます。",
                token_sequence=("school", "go"),
                particle_assignments=(SimpleNamespace(tile_id=tile_id, token_id="school",
                                                      slot_id="destination", particle="に"),),
                is_empty=False, warnings=(), selected_tile_ids=(tile_id,),
            )
        one = EvaluationInput.from_reconstruction(reconstruction("tile-instance-one"),
                                                  construction_status="COMPLETE")
        two = EvaluationInput.from_reconstruction(reconstruction("different-tile-instance"),
                                                  construction_status="COMPLETE")
        self.assertEqual(one, two)
        self.assertFalse(hasattr(one.particle_assignments[0], "tile_id"))


if __name__ == "__main__":
    unittest.main()
