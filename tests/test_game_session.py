import random
import unittest
from copy import deepcopy
from pathlib import Path

from src.game.construction_state import ConstructionStatus
from src.game.game_session import GameSession, GameSessionError, ParticleSlotAssignmentRequired
from src.game.particle_composer import ParticleComposer
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class GameSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {scenario.scenario_id: scenario for scenario in cls.scenarios}
        cls.composer = ParticleComposer()

    def new_session(self, scenario, mode="challenge"):
        composition = self.composer.compose(scenario, mode)
        bank = ScenarioTileBuilder(rng=random.Random(5)).build(composition, shuffle=False)
        return GameSession.start(scenario, bank)

    def tile(self, session, *, token_id=None, kind=None, display_text=None):
        return next(
            tile for tile in session.tile_bank.tiles
            if (token_id is None or tile.token_id == token_id)
            and (kind is None or tile.kind == kind)
            and (display_text is None or tile.display_text == display_text)
        )

    def test_session_starts_empty(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        self.assertEqual(session.construction_status, ConstructionStatus.EMPTY)
        self.assertEqual(session.selected_tile_ids, ())
        self.assertFalse(session.is_submitted)

    def test_first_selection_changes_state_to_building(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        selected = session.select_tile(self.tile(session, token_id="tomorrow").tile_id)
        self.assertEqual(selected.construction_status, ConstructionStatus.BUILDING)
        self.assertEqual(len(selected.selected_tile_ids), 1)

    def test_tiles_can_be_selected_in_wrong_order_and_are_preserved(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        go = self.tile(session, token_id="go")
        tomorrow = self.tile(session, token_id="tomorrow")
        selected = session.select_tile(go.tile_id).select_tile(tomorrow.tile_id)
        self.assertEqual(selected.selected_tile_ids, (go.tile_id, tomorrow.tile_id))

    def test_particle_not_in_accepted_answers_can_be_selected(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        slot = scenario_data["particle_slots"][0]
        slot["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario)
        wrong_choice = self.tile(session, token_id="school", kind="particle", display_text="で")
        accepted_particles = {
            answer["particle_choices"].get("school")
            for answer in scenario.data["accepted_answers"]
        }
        self.assertNotIn("で", accepted_particles)
        selected = session.select_tile(wrong_choice.tile_id)
        self.assertIn(wrong_choice.tile_id, selected.selected_tile_ids)
        self.assertEqual(selected.construction_status, ConstructionStatus.BUILDING)

    def test_selecting_particle_does_not_remove_other_tiles(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        school = self.tile(session, token_id="school", kind="vocabulary")
        ni = self.tile(session, token_id="school", kind="particle", display_text="に")
        selected = session.select_tile(school.tile_id).select_tile(ni.tile_id)
        self.assertEqual(selected.selected_tile_ids, (school.tile_id, ni.tile_id))

    def test_check_incomplete_sets_partial_and_reports_missing_elements(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        session = session.select_tile(self.tile(session, token_id="tomorrow").tile_id)
        checked, progress = session.check_completion()
        self.assertEqual(checked.construction_status, ConstructionStatus.PARTIAL)
        self.assertEqual(progress.missing_token_ids, ("school", "go"))
        self.assertEqual(progress.missing_particle_slot_ids, ("destination_particle",))
        self.assertEqual((progress.completed_count, progress.required_count), (1, 4))

    def test_check_completion_keeps_every_selected_tile(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        school = self.tile(session, token_id="school", kind="vocabulary")
        selected = session.select_tile(school.tile_id)
        checked, _ = selected.check_completion()
        self.assertEqual(checked.selected_tile_ids, selected.selected_tile_ids)

    def test_rechecking_incomplete_construction_keeps_partial(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        session = session.select_tile(self.tile(session, token_id="tomorrow").tile_id)
        partial, _ = session.check_completion()
        still_partial, progress = partial.check_completion()
        self.assertEqual(still_partial.construction_status, ConstructionStatus.PARTIAL)
        self.assertEqual(still_partial.selected_tile_ids, partial.selected_tile_ids)
        self.assertEqual(progress.missing_token_ids, ("school", "go"))

    def test_select_after_partial_returns_to_building(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        session = session.select_tile(self.tile(session, token_id="tomorrow").tile_id)
        partial, _ = session.check_completion()
        school = self.tile(partial, token_id="school", kind="vocabulary")
        continued = partial.select_tile(school.tile_id)
        self.assertEqual(continued.construction_status, ConstructionStatus.BUILDING)
        self.assertIn(school.tile_id, continued.selected_tile_ids)

    def test_repeated_check_can_reach_complete_without_language_verdict(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario)
        for tile in (
            self.tile(session, token_id="go"),
            self.tile(session, token_id="tomorrow"),
            self.tile(session, token_id="school", kind="vocabulary"),
            self.tile(session, token_id="school", kind="particle", display_text="で"),
        ):
            session = session.select_tile(tile.tile_id)
        partial, progress = session.check_completion()
        self.assertTrue(progress.is_complete)
        self.assertEqual(partial.construction_status, ConstructionStatus.COMPLETE)
        self.assertFalse(partial.is_submitted)
        self.assertFalse(hasattr(partial, "evaluation"))
        self.assertFalse(hasattr(partial, "accepted_answers"))

    def test_complete_attempt_stays_complete_for_extra_or_reordered_tiles(self):
        scenario_data = self.by_id["n5_going_somewhere"].to_dict()
        scenario_data["particle_slots"][0]["allowed_particles"].append("で")
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario)
        required_tiles = [
            self.tile(session, token_id="tomorrow"),
            self.tile(session, token_id="school", kind="vocabulary"),
            self.tile(session, token_id="go"),
            self.tile(session, token_id="school", kind="particle", display_text="に"),
        ]
        for tile in required_tiles:
            session = session.select_tile(tile.tile_id)
        session, progress = session.check_completion()
        self.assertTrue(progress.is_complete)
        extra = self.tile(session, token_id="school", kind="particle", display_text="で")
        extended = session.select_tile(extra.tile_id)
        self.assertEqual(extended.construction_status, ConstructionStatus.COMPLETE)
        reordered = extended.reorder_tile(extra.tile_id, 0)
        self.assertEqual(reordered.construction_status, ConstructionStatus.COMPLETE)
        removed_required = reordered.remove_tile(required_tiles[0].tile_id)
        self.assertEqual(removed_required.construction_status, ConstructionStatus.BUILDING)
        self.assertIn(extra.tile_id, removed_required.selected_tile_ids)

    def test_remove_tile_works_and_invalidates_partial_check(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        tile = self.tile(session, token_id="tomorrow")
        selected = session.select_tile(tile.tile_id)
        partial, _ = selected.check_completion()
        building = partial.remove_tile(tile.tile_id)
        self.assertEqual(building.selected_tile_ids, ())
        self.assertEqual(building.construction_status, ConstructionStatus.EMPTY)
        self.assertIsNone(building.last_progress)

    def test_reorder_tile_changes_only_selection_order(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        tomorrow = self.tile(session, token_id="tomorrow")
        go = self.tile(session, token_id="go")
        selected = session.select_tile(tomorrow.tile_id).select_tile(go.tile_id)
        reordered = selected.reorder_tile(go.tile_id, 0)
        self.assertEqual(reordered.selected_tile_ids, (go.tile_id, tomorrow.tile_id))
        self.assertEqual(reordered.construction_status, ConstructionStatus.BUILDING)

    def test_clear_construction_returns_to_empty(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        selected = session.select_tile(self.tile(session, token_id="tomorrow").tile_id)
        cleared = selected.clear_construction()
        self.assertEqual(cleared.construction_status, ConstructionStatus.EMPTY)
        self.assertEqual(cleared.selected_tile_ids, ())

    def test_optional_vocabulary_is_not_required_for_completion(self):
        session = self.new_session(self.by_id["n5_food_preference"])
        for tile in (
            self.tile(session, token_id="sushi", kind="vocabulary"),
            self.tile(session, token_id="like"),
            self.tile(session, token_id="sushi", kind="particle", display_text="が"),
        ):
            session = session.select_tile(tile.tile_id)
        checked, progress = session.check_completion()
        self.assertTrue(progress.is_complete)
        self.assertEqual(checked.construction_status, ConstructionStatus.COMPLETE)
        self.assertNotIn("topic", checked.completion_requirements.required_token_ids)

    def test_optional_particle_slot_is_not_required_for_completion(self):
        session = self.new_session(self.by_id["n5_yesterdays_activities"])
        for tile in (
            self.tile(session, token_id="yesterday"),
            self.tile(session, token_id="book", kind="vocabulary"),
            self.tile(session, token_id="read"),
            self.tile(session, token_id="book", kind="particle", display_text="を"),
        ):
            session = session.select_tile(tile.tile_id)
        checked, progress = session.check_completion()
        self.assertTrue(progress.is_complete)
        self.assertNotIn("place_particle", checked.completion_requirements.required_particle_slot_ids)

    def test_required_challenge_particle_slot_must_be_filled(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        for token_id in ("tomorrow", "school", "go"):
            session = session.select_tile(self.tile(session, token_id=token_id, kind="vocabulary").tile_id)
        checked, progress = session.check_completion()
        self.assertEqual(checked.construction_status, ConstructionStatus.PARTIAL)
        self.assertEqual(progress.missing_particle_slot_ids, ("destination_particle",))
        ni = self.tile(session, token_id="school", kind="particle", display_text="に")
        completed, _ = session.select_tile(ni.tile_id).check_completion()
        self.assertEqual(completed.construction_status, ConstructionStatus.COMPLETE)

    def test_guided_tile_fills_its_token_and_selected_particle_slot(self):
        session = self.new_session(self.by_id["n5_going_somewhere"], "guided")
        school_ni = self.tile(session, token_id="school", display_text="学校に")
        selected = session.select_tile(school_ni.tile_id)
        self.assertEqual(selected.construction.selected_tiles[0].token_id, "school")
        self.assertEqual(selected.construction.selected_tiles[0].assigned_slot_ids, ("destination_particle",))
        checked, progress = selected.check_completion()
        self.assertNotIn("school", progress.missing_token_ids)
        self.assertNotIn("destination_particle", progress.missing_particle_slot_ids)
        self.assertEqual(checked.construction_status, ConstructionStatus.PARTIAL)

    def test_unknown_tile_id_is_rejected(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        with self.assertRaisesRegex(GameSessionError, "Unknown tile_id"):
            session.select_tile("not-in-bank")

    def test_same_tile_cannot_be_selected_twice(self):
        session = self.new_session(self.by_id["n5_going_somewhere"])
        tile_id = self.tile(session, token_id="tomorrow").tile_id
        selected = session.select_tile(tile_id)
        with self.assertRaisesRegex(GameSessionError, "already selected"):
            selected.select_tile(tile_id)

    def test_particle_linked_to_multiple_slots_requires_explicit_target(self):
        scenario_data = self.by_id["n5_with_a_friend"].to_dict()
        extra_slot_id = "friend_extra_particle"
        scenario_data["particle_slots"].append({
            "slot_id": extra_slot_id, "token_id": "friend",
            "allowed_particles": ["と", "も"], "required": True,
        })
        for mode in ("challenge", "guided"):
            scenario_data[f"{mode}_blueprint"]["particle_slot_ids"].append(extra_slot_id)
        scenario = GameScenario.from_dict(scenario_data)
        session = self.new_session(scenario)
        shared_particle = self.tile(session, token_id="friend", kind="particle", display_text="と")
        self.assertEqual(set(shared_particle.slot_ids), {"companion_particle", extra_slot_id})
        with self.assertRaises(ParticleSlotAssignmentRequired):
            session.select_tile(shared_particle.tile_id)

        friend_word = self.tile(session, token_id="friend", kind="vocabulary")
        selected = session.select_tile(friend_word.tile_id).select_tile(
            shared_particle.tile_id, slot_id="companion_particle"
        )
        selection = selected.construction.selected_tiles[-1]
        self.assertEqual(selection.assigned_slot_ids, ("companion_particle",))
        self.assertEqual(selection.slot_ids, shared_particle.slot_ids)
        self.assertEqual([x.slot_id for x in selection.particle_choices], ["companion_particle"])
        _, progress = selected.check_completion()
        self.assertIn(extra_slot_id, progress.missing_particle_slot_ids)

    def test_bank_with_one_shared_tile_for_two_required_slots_is_rejected(self):
        scenario_data = self.by_id["n5_with_a_friend"].to_dict()
        extra_slot_id = "friend_same_particle_slot"
        scenario_data["particle_slots"].append({
            "slot_id": extra_slot_id, "token_id": "friend",
            "allowed_particles": ["と"], "required": True,
        })
        for mode in ("challenge", "guided"):
            scenario_data[f"{mode}_blueprint"]["particle_slot_ids"].append(extra_slot_id)
        scenario = GameScenario.from_dict(scenario_data)
        composition = self.composer.compose(scenario, "challenge")
        shared_particle = next(
            tile for tile in composition.tiles
            if tile.kind == "particle" and tile.display_text == "と"
        )
        self.assertEqual(set(shared_particle.slot_ids), {"companion_particle", extra_slot_id})
        bank = ScenarioTileBuilder(rng=random.Random(5)).build(composition, shuffle=False)
        with self.assertRaisesRegex(GameSessionError, "cannot fill required particle slot"):
            GameSession.start(scenario, bank)

    def test_sessions_are_isolated_immutable_values(self):
        original = self.new_session(self.by_id["n5_going_somewhere"])
        selected = original.select_tile(self.tile(original, token_id="tomorrow").tile_id)
        self.assertEqual(original.construction_status, ConstructionStatus.EMPTY)
        self.assertEqual(original.selected_tile_ids, ())
        self.assertEqual(selected.construction_status, ConstructionStatus.BUILDING)

    def test_session_actions_do_not_mutate_scenario_or_tile_bank(self):
        scenario = self.by_id["n5_going_somewhere"]
        scenario_before = deepcopy(scenario.data)
        session = self.new_session(scenario)
        bank_before = deepcopy(session.tile_bank)
        tile = self.tile(session, token_id="tomorrow")
        changed, _ = session.select_tile(tile.tile_id).check_completion()
        changed.reorder_tile(tile.tile_id, 0).clear_construction()
        self.assertEqual(scenario.data, scenario_before)
        self.assertEqual(session.tile_bank, bank_before)

    def test_all_scenarios_start_in_both_modes(self):
        self.assertEqual(len(self.scenarios), 6)
        for scenario in self.scenarios:
            for mode in ("challenge", "guided"):
                with self.subTest(scenario=scenario.scenario_id, mode=mode):
                    session = self.new_session(scenario, mode)
                    self.assertEqual(session.construction_status, ConstructionStatus.EMPTY)


if __name__ == "__main__":
    unittest.main()
