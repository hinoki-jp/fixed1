from pathlib import Path
import random
import unittest

from prototype_app_v2 import (
    EXPLANATION_TRANSLATIONS,
    NEUTRAL_ACTION_ERROR,
    challenge_missing_count,
    guided_hint_data,
    hint_has_content,
    guided_missing_display_names,
    perform_action,
    translated_explanation,
    visible_dialogue_lines,
)
from src.game.game_session import GameSessionError
from src.game.play_flow import GamePlayFlow
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import ScenarioTileBuilder


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class PrototypeAppV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repository = ScenarioRepository(DATASET)
        cls.scenarios = cls.repository.load()
        cls.flow = GamePlayFlow(
            cls.repository,
            tile_builder=ScenarioTileBuilder(rng=random.Random(3)),
        )

    def test_challenge_dialogue_hides_player_turn_and_accepted_answer_text_until_submit(self):
        for scenario in self.scenarios:
            visible = visible_dialogue_lines(scenario.data["dialogue"], mode="challenge")
            shown_text = " ".join(line["text"] for line in visible)
            with self.subTest(scenario=scenario.scenario_id):
                self.assertTrue(all(line["speaker"] != "You" for line in visible))
                player_turn = next((i for i, line in enumerate(scenario.data["dialogue"])
                                    if line["speaker"] == "You"), len(scenario.data["dialogue"]))
                self.assertEqual(visible, tuple(scenario.data["dialogue"][:player_turn]))
                for answer in scenario.data["accepted_answers"]:
                    self.assertNotIn(answer["text"], shown_text)

    def test_guided_dialogue_reveals_player_turn_only_when_hint_is_requested(self):
        scenario = self.scenarios[0]
        hidden = visible_dialogue_lines(scenario.data["dialogue"], mode="guided", show_hint=False)
        hinted = visible_dialogue_lines(scenario.data["dialogue"], mode="guided", show_hint=True)
        self.assertEqual(hidden, ())
        self.assertEqual(hinted, tuple(scenario.data["dialogue"]))

    def test_three_guided_hints_use_only_existing_scenario_content_for_all_scenarios(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario.scenario_id):
                hint1 = guided_hint_data(scenario, 1)
                self.assertEqual(hint1["dialogue"], tuple(scenario.data["dialogue"]))
                self.assertEqual(hint1["goal"], scenario.data["communicative_intent"]["goal"])

                hint2 = guided_hint_data(scenario, 2)
                self.assertEqual(hint2["grammar_notes"],
                                 tuple(scenario.data["evaluation"]["grammar"]["notes"]))
                self.assertEqual(hint2["scenario_guidance"],
                                 tuple(x["message"] for x in scenario.data["feedback"]))
                self.assertTrue(hint2["particle_slots"])
                self.assertEqual(len(hint2["particle_slots"]), len(scenario.data["particle_slots"]))

                hint3 = guided_hint_data(scenario, 3)
                self.assertEqual(hint3["examples"],
                                 tuple(x["text"] for x in scenario.data["accepted_answers"]))
                self.assertTrue(hint_has_content(hint1))
                self.assertTrue(hint_has_content(hint2))
                self.assertTrue(hint_has_content(hint3))

    def test_missing_hint_data_is_omitted_without_fabricating_content(self):
        scenario_data = self.scenarios[0].to_dict()
        scenario_data["evaluation"]["grammar"]["notes"] = []
        scenario_data["feedback"] = []
        scenario_data["particle_slots"] = []
        scenario_data["accepted_answers"] = []
        hint2 = guided_hint_data(scenario_data, 2)
        hint3 = guided_hint_data(scenario_data, 3)
        self.assertFalse(hint_has_content(hint2))
        self.assertEqual(hint2["grammar_notes"], ())
        self.assertEqual(hint2["scenario_guidance"], ())
        self.assertEqual(hint2["particle_slots"], ())
        self.assertFalse(hint_has_content(hint3))
        self.assertEqual(hint3["examples"], ())

    def test_diagnostics_use_counts_in_challenge_and_tile_display_text_in_guided(self):
        scenario = next(s for s in self.scenarios if s.data["particle_slots"])
        challenge = self.flow.start(scenario.scenario_id, "challenge")
        checked_challenge, challenge_progress = self.flow.check_completion(challenge)
        expected_count = (len(challenge_progress.missing_token_ids)
                          + len(challenge_progress.missing_particle_slot_ids))
        self.assertEqual(challenge_missing_count(challenge_progress), expected_count)

        guided = self.flow.start(scenario.scenario_id, "guided")
        _, guided_progress = self.flow.check_completion(guided)
        labels = guided_missing_display_names(guided, guided_progress)
        all_display_text = {tile.display_text for tile in guided.session.tile_bank.tiles}
        self.assertTrue(labels)
        self.assertTrue(set(labels).issubset(all_display_text))
        self.assertFalse(any(token_id in labels for token_id in guided_progress.missing_token_ids))
        self.assertFalse(any(slot_id in labels for slot_id in guided_progress.missing_particle_slot_ids))

    def test_dimension_explanations_have_thai_ui_mappings(self):
        self.assertTrue(EXPLANATION_TRANSLATIONS)
        for explanation in EXPLANATION_TRANSLATIONS:
            self.assertEqual(translated_explanation(explanation), EXPLANATION_TRANSLATIONS[explanation])
        self.assertEqual(translated_explanation("unmapped internal explanation"),
                         "ยังไม่มีหลักฐานพอที่จะประเมินมิตินี้")

    def test_game_session_errors_show_only_neutral_thai_text(self):
        scenario = self.scenarios[0]
        play = self.flow.start(scenario.scenario_id, "challenge")
        messages = []
        success, result = perform_action(lambda: self.flow.select_tile(play, "unknown-tile-secret"), messages.append)
        self.assertFalse(success)
        self.assertIsNone(result)
        self.assertEqual(messages, [NEUTRAL_ACTION_ERROR])
        self.assertNotIn("unknown-tile-secret", messages[0])
        self.assertTrue(any("ก" <= character <= "๛" for character in messages[0]))

    def test_prototype_app_does_not_render_raw_reconstruction_warnings(self):
        source = Path(__file__).resolve().parents[1] / "prototype_app_v2.py"
        text = source.read_text(encoding="utf-8")
        self.assertNotIn("current_reconstruction.warnings", text)
        self.assertNotIn("warning for warning", text)

    def test_challenge_ui_does_not_disclose_goal_but_guided_hint_1_does(self):
        source = Path(__file__).resolve().parents[1] / "prototype_app_v2.py"
        text = source.read_text(encoding="utf-8")
        challenge_ui = text.split('if mode == "challenge":', 1)[1].split("    else:", 1)[0]
        self.assertNotIn("communicative_intent", challenge_ui)
        self.assertNotIn('["goal"]', challenge_ui)
        self.assertIn('if content["goal"]:', text)
        self.assertIn('st.info(f"สิ่งที่ต้องการสื่อ: {content[\'goal\']}")', text)

    def test_flow_and_repository_are_reused_from_streamlit_session_state(self):
        source = Path(__file__).resolve().parents[1] / "prototype_app_v2.py"
        text = source.read_text(encoding="utf-8")
        self.assertIn('"game_v2_flow" not in st.session_state', text)
        self.assertIn("flow.scenario_repository.load()", text)
        self.assertNotIn("ScenarioRepository()", text)

    def test_gitignore_contains_python_cache_rules(self):
        ignore = Path(__file__).resolve().parents[1] / ".gitignore"
        lines = ignore.read_text(encoding="utf-8").splitlines()
        self.assertIn("__pycache__/", lines)
        self.assertIn("*.pyc", lines)


if __name__ == "__main__":
    unittest.main()
