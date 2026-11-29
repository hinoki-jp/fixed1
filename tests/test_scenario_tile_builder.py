import random
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from src.chunking import Chunk
from src.game.particle_composer import ParticleComposer, ParticleComposition
from src.game.game_tile import GameTile, GameTileSet
from src.game.scenario_repository import ScenarioRepository
from src.game.scenario_tile_builder import (
    ScenarioGameTile,
    ScenarioTileBank,
    ScenarioTileBuildError,
    ScenarioTileBuilder,
)
from src.game.tile_builder import GameTileBuilder
from src.sentence_model import SentenceData


DATASET = Path(__file__).resolve().parents[1] / "data" / "game_scenarios" / "n5_scenarios.json"


class ScenarioTileBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = ScenarioRepository(DATASET).load()
        cls.by_id = {scenario.scenario_id: scenario for scenario in cls.scenarios}
        cls.composer = ParticleComposer()

    def build(self, scenario_id, mode, *, shuffle=False, rng=None):
        composition = self.composer.compose(self.by_id[scenario_id], mode)
        return ScenarioTileBuilder(rng=rng).build(composition, shuffle=shuffle)

    def test_accepts_particle_composition_and_builds_bank(self):
        composition = self.composer.compose(self.by_id["n5_going_somewhere"], "challenge")
        bank = ScenarioTileBuilder(rng=random.Random(1)).build(composition)
        self.assertIsInstance(bank, ScenarioTileBank)
        self.assertEqual((bank.scenario_id, bank.mode), (composition.scenario_id, "challenge"))
        self.assertEqual(len(bank.tiles), len(composition.tiles))

    def test_challenge_bank_keeps_vocabulary_and_particle_tiles_separate(self):
        bank = self.build("n5_going_somewhere", "challenge")
        tiles = [(tile.kind, tile.display_text) for tile in bank.tiles]
        self.assertEqual(tiles, [
            ("vocabulary", "明日"), ("vocabulary", "学校"), ("particle", "に"),
            ("particle", "へ"), ("vocabulary", "行きます"),
        ])

    def test_guided_bank_contains_combined_tiles(self):
        bank = self.build("n5_going_somewhere", "guided")
        self.assertEqual([tile.display_text for tile in bank.tiles], ["明日", "学校に", "学校へ", "行きます"])
        self.assertTrue(all(tile.kind == "guided" for tile in bank.tiles))

    def test_tile_and_token_ids_are_preserved(self):
        composition = self.composer.compose(self.by_id["n5_with_a_friend"], "challenge")
        bank = ScenarioTileBuilder(rng=random.Random(2)).build(composition, shuffle=False)
        expected = {tile.tile_id: tile.token_id for tile in composition.tiles}
        self.assertEqual({tile.tile_id: tile.token_id for tile in bank.tiles}, expected)
        self.assertEqual(set(bank.tiles_by_id), set(expected))

    def test_particle_slot_references_are_preserved(self):
        composition = self.composer.compose(self.by_id["n5_with_a_friend"], "challenge")
        bank = ScenarioTileBuilder(rng=random.Random(2)).build(composition, shuffle=False)
        expected = {tile.tile_id: tile.slot_ids for tile in composition.tiles}
        self.assertEqual({tile.tile_id: tile.slot_ids for tile in bank.tiles}, expected)

    def test_particle_choices_are_preserved(self):
        composition = self.composer.compose(self.by_id["n5_with_a_friend"], "guided")
        bank = ScenarioTileBuilder(rng=random.Random(2)).build(composition, shuffle=False)
        expected = {tile.tile_id: tile.particle_choices for tile in composition.tiles}
        self.assertEqual({tile.tile_id: tile.particle_choices for tile in bank.tiles}, expected)

    def test_bank_rejects_duplicate_tile_ids(self):
        composition = self.composer.compose(self.by_id["n5_going_somewhere"], "challenge")
        duplicate = replace(composition.tiles[1], tile_id=composition.tiles[0].tile_id)
        malformed = ParticleComposition(composition.scenario_id, composition.mode, (composition.tiles[0], duplicate))
        with self.assertRaisesRegex(ScenarioTileBuildError, "duplicate tile IDs"):
            ScenarioTileBuilder().build(malformed)

    def test_shuffle_preserves_every_tile_and_reference(self):
        composition = self.composer.compose(self.by_id["n5_going_somewhere"], "challenge")
        ordered = ScenarioTileBuilder().build(composition, shuffle=False)
        shuffled = ScenarioTileBuilder(rng=random.Random(11)).build(composition, shuffle=True)
        self.assertNotEqual([tile.tile_id for tile in ordered.tiles], [tile.tile_id for tile in shuffled.tiles])
        self.assertEqual(ordered.tiles_by_id, shuffled.tiles_by_id)

    def test_injected_random_generator_makes_shuffle_reproducible(self):
        composition = self.composer.compose(self.by_id["n5_with_a_friend"], "challenge")
        first = ScenarioTileBuilder(rng=random.Random(42)).build(composition)
        second = ScenarioTileBuilder(rng=random.Random(42)).build(composition)
        self.assertEqual(first.tiles, second.tiles)

    def test_builder_does_not_mutate_particle_composition(self):
        composition = self.composer.compose(self.by_id["n5_with_a_friend"], "guided")
        original = deepcopy(composition)
        ScenarioTileBuilder(rng=random.Random(4)).build(composition)
        self.assertEqual(composition, original)

    def test_existing_punctuation_display_text_is_preserved(self):
        composition = self.composer.compose(self.by_id["n5_self_introduction"], "challenge")
        greeting = next(tile for tile in composition.tiles if tile.token_id == "greeting")
        bank = ScenarioTileBuilder(rng=random.Random(3)).build(composition, shuffle=False)
        bank_greeting = bank.tiles_by_id[greeting.tile_id]
        self.assertEqual(bank_greeting.display_text, "はじめまして。")

    def test_legacy_game_tile_builder_contract_still_works(self):
        sentence = SentenceData(
            sentence="私、私。", level="N5", source="test",
            chunks=(Chunk("私", "、", 0, 2), Chunk("私", "。", 2, 4)),
        )
        result = GameTileBuilder(rng=random.Random(1)).build(sentence, challenge_id="legacy")
        self.assertIsInstance(result, GameTileSet)
        self.assertEqual(result.reconstruct_answer_key(), "私、私。")
        self.assertTrue(all(isinstance(tile, GameTile) for tile in result.shuffled_tiles))
        self.assertEqual(sorted(tile.correct_order_index for tile in result.tiles_by_id.values()), [0, 1, 2, 3])

    def test_scenario_bank_has_no_fixed_answer_key(self):
        bank = self.build("n5_going_somewhere", "challenge")
        self.assertFalse(hasattr(bank, "answer_tile_ids"))
        self.assertFalse(hasattr(bank, "correct_order_index"))
        self.assertEqual(set(bank.tiles_by_id), {tile.tile_id for tile in bank.tiles})

    def test_all_six_scenarios_build_banks_for_both_modes(self):
        self.assertEqual(len(self.scenarios), 6)
        for scenario in self.scenarios:
            for mode in ("challenge", "guided"):
                with self.subTest(scenario=scenario.scenario_id, mode=mode):
                    composition = self.composer.compose(scenario, mode)
                    bank = ScenarioTileBuilder(rng=random.Random(7)).build(composition)
                    self.assertEqual(bank.scenario_id, scenario.scenario_id)
                    self.assertEqual(bank.mode, mode)
                    self.assertEqual(set(bank.tiles_by_id), {tile.tile_id for tile in composition.tiles})


if __name__ == "__main__":
    unittest.main()
