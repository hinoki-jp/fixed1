import random
import unittest

from src.chunking import Chunk
from src.game.tile_builder import GameTileBuilder
from src.sentence_model import SentenceData


def sample_sentence():
    return SentenceData(
        sentence="私、私。",
        level="N5",
        source="test",
        grammar_points=("NはNです",),
        chunks=(Chunk("私", "、", 0, 2), Chunk("私", "。", 2, 4)),
    )


class GameTileBuilderTests(unittest.TestCase):
    def test_projects_chunks_and_punctuation_into_exact_sentence_tiles(self):
        tiles = GameTileBuilder(rng=random.Random(1)).build(sample_sentence(), challenge_id="test")
        by_id = tiles.tiles_by_id
        answer = [by_id[tile_id] for tile_id in tiles.answer_tile_ids]
        self.assertEqual([tile.kind for tile in answer], ["chunk", "punctuation", "chunk", "punctuation"])
        self.assertEqual([tile.display_text for tile in answer], ["私", "、", "私", "。"])
        self.assertEqual(tiles.reconstruct_answer_key(), "私、私。")
        self.assertEqual([tile.correct_order_index for tile in answer], [0, 1, 2, 3])
        self.assertEqual([tile.source_chunk_index for tile in answer], [0, 0, 1, 1])

    def test_tile_ids_are_unique_even_when_display_text_repeats(self):
        tiles = GameTileBuilder(rng=random.Random(2)).build(sample_sentence(), challenge_id="repeat")
        repeated = [tile for tile in tiles.shuffled_tiles if tile.display_text == "私"]
        self.assertEqual(len(repeated), 2)
        self.assertNotEqual(repeated[0].tile_id, repeated[1].tile_id)
        self.assertEqual(len({tile.tile_id for tile in tiles.shuffled_tiles}), 4)

    def test_does_not_mutate_sentence_data_or_chunks(self):
        sentence = sample_sentence()
        original_dict = sentence.to_dict()
        original_chunks = sentence.chunks
        original_ids = tuple(id(chunk) for chunk in sentence.chunks)
        GameTileBuilder(rng=random.Random(3)).build(sentence, challenge_id="immutable")
        self.assertEqual(sentence.to_dict(), original_dict)
        self.assertEqual(sentence.chunks, original_chunks)
        self.assertEqual(tuple(id(chunk) for chunk in sentence.chunks), original_ids)

    def test_shuffle_is_deterministic_when_rng_is_injected(self):
        first = GameTileBuilder(rng=random.Random(42)).build(sample_sentence(), challenge_id="seeded")
        second = GameTileBuilder(rng=random.Random(42)).build(sample_sentence(), challenge_id="seeded")
        self.assertEqual(first.shuffled_tiles, second.shuffled_tiles)
        self.assertEqual(first.answer_tile_ids, second.answer_tile_ids)


if __name__ == "__main__":
    unittest.main()
