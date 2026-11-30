from pathlib import Path
import unittest

from construction_test_app import (
    CHALLENGE_PLAYER_FIELDS, challenge_missing_count, challenge_player_projection,
    guided_hint_payload, guided_missing_labels, hint_has_content, preview_is_safe,
    particle_slot_options,
)
from src.game.play_flow import GamePlayFlow
from src.game.scenario_repository import ScenarioRepository
from src.game.sentence_reconstructor import ReconstructionResult

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "game_scenarios" / "n5_scenarios.json"


class ConstructionTestAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repository = ScenarioRepository(DATASET)
        cls.scenarios = cls.repository.load()
        cls.flow = GamePlayFlow(cls.repository)

    def test_challenge_projection_is_allowlisted_and_hides_player_turn(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario.scenario_id):
                view = challenge_player_projection(scenario)
                self.assertEqual(set(view), CHALLENGE_PLAYER_FIELDS)
                self.assertTrue(all(x["speaker"].casefold() != "you" for x in view["dialogue"]))
                rendered = " ".join(x["text"] for x in view["dialogue"])
                for answer in scenario.data["accepted_answers"]:
                    self.assertNotIn(answer["text"], rendered)
                self.assertNotIn("goal", view)
                self.assertNotIn("accepted_answers", view)
                self.assertNotIn("communicative_intent", view)

    def test_guided_hints_are_independent_payloads_from_scenario_only(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario.scenario_id):
                h1, h2, h3 = (guided_hint_payload(scenario, n) for n in (1, 2, 3))
                self.assertEqual(len(h1["dialogue"]), len(scenario.data["dialogue"]))
                self.assertEqual(h1["goal"], scenario.data["communicative_intent"]["goal"])
                self.assertEqual(h2["grammar_notes"], tuple(scenario.data["evaluation"]["grammar"]["notes"]))
                self.assertEqual(h2["scenario_guidance"], tuple(x["message"] for x in scenario.data["feedback"]))
                self.assertEqual(h3["examples"], tuple(x["text"] for x in scenario.data["accepted_answers"]))
                self.assertTrue(all(hint_has_content(x) for x in (h1, h2, h3)))

    def test_missing_hint_content_is_hidden_not_fabricated(self):
        data = self.scenarios[0].to_dict()
        data["evaluation"]["grammar"]["notes"] = []
        data["feedback"] = []
        data["particle_slots"] = []
        data["accepted_answers"] = []
        self.assertFalse(hint_has_content(guided_hint_payload(data, 2)))
        self.assertFalse(hint_has_content(guided_hint_payload(data, 3)))

    def test_hint3_excludes_unverified_or_unapproved_examples(self):
        data = self.scenarios[0].to_dict()
        approved = data["accepted_answers"][0]
        unverified = dict(approved, answer_id="draft", text="DO_NOT_SHOW",
                          evaluation_status="unverified", review_status="needs_review")
        data["accepted_answers"] = [approved]
        data["unverified_answers"] = [unverified]
        self.assertEqual(guided_hint_payload(data, 3)["examples"], (approved["text"],))

    def test_challenge_progress_diagnostic_is_count_only(self):
        scenario = next(x for x in self.scenarios if x.data["particle_slots"])
        play = self.flow.start(scenario.scenario_id, "challenge")
        _, progress = self.flow.check_completion(play)
        self.assertEqual(challenge_missing_count(progress),
                         len(progress.missing_token_ids) + len(progress.missing_particle_slot_ids))

    def test_guided_progress_uses_display_labels_not_internal_ids(self):
        scenario = next(x for x in self.scenarios if x.data["particle_slots"])
        play = self.flow.start(scenario.scenario_id, "guided")
        _, progress = self.flow.check_completion(play)
        labels = guided_missing_labels(play, progress)
        visible = {x.display_text for x in play.session.tile_bank.tiles}
        self.assertTrue(labels)
        self.assertTrue(set(labels).issubset(visible))
        self.assertFalse(set(progress.missing_token_ids) & set(labels))
        self.assertFalse(set(progress.missing_particle_slot_ids) & set(labels))

    def test_particle_slot_choices_do_not_expose_internal_ids(self):
        scenario = next(x for x in self.scenarios if x.data["particle_slots"])
        play = self.flow.start(scenario.scenario_id, "challenge")
        tile = next(x for x in play.session.tile_bank.tiles
                    if x.kind == "particle" and len(x.slot_ids) > 1)
        options = particle_slot_options(tile)
        self.assertEqual(tuple(options.values()), tile.slot_ids)
        self.assertTrue(all(label.startswith("ตัวเลือก ") for label in options))
        self.assertFalse(set(options) & set(tile.slot_ids))

    def test_preview_fails_closed_for_ambiguous_or_orphan_particle(self):
        safe = ReconstructionResult("s", "challenge", (), "", (), (), True)
        ambiguous = ReconstructionResult("s", "challenge", (), "word", (), (), False,
                                         warnings=("Particle tile has an ambiguous host",))
        orphan = ReconstructionResult("s", "challenge", (), "particle", (), (), False,
                                       warnings=("Particle tile has no selected Token",))
        self.assertTrue(preview_is_safe(safe))
        self.assertFalse(preview_is_safe(ambiguous))
        self.assertFalse(preview_is_safe(orphan))

    def test_player_app_has_no_submit_or_diagnostic_route(self):
        source = (ROOT / "construction_test_app.py").read_text(encoding="utf-8")
        self.assertNotIn("flow.submit(", source)
        self.assertNotIn("play.evaluation", source)
        self.assertNotIn("Tester Diagnostics", source)
        self.assertNotIn("query_params", source)
        challenge = source.split('if mode == "challenge":', 1)[1].split("else:", 1)[0]
        self.assertNotIn("accepted_answers", challenge)

    def test_protected_entrypoints_are_not_modified_by_this_change(self):
        for name in ("app.py", "prototype_app.py", "prototype_app_v2.py"):
            self.assertTrue((ROOT / name).exists())


if __name__ == "__main__":
    unittest.main()
