import random
import unittest

from src.chunking import ChunkingError, JapaneseChunker
from src.sentence_generator import SentenceGenerator


class GiNZAIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunker = JapaneseChunker("ginza")
        try:
            cls.chunker.chunk("動作確認です。")
        except ChunkingError as exc:
            raise unittest.SkipTest(f"GiNZA and ja_ginza model are unavailable: {exc}") from exc

    def assert_offsets_reconstruct(self, sentence, chunks):
        cursor = 0
        for chunk in chunks:
            self.assertEqual(chunk.start, cursor)
            self.assertLessEqual(chunk.end, len(sentence))
            self.assertEqual(sentence[chunk.start:chunk.end], chunk.text + chunk.punctuation)
            cursor = chunk.end
        self.assertEqual(cursor, len(sentence))
        self.assertEqual("".join(c.text + c.punctuation for c in chunks), sentence)

    def test_real_ginza_reconstructs_varied_sentences_and_punctuation(self):
        sentences = (
            "私は学生です。",
            "あなたは何を食べますか。",
            "私は肉を食べません。",
            "この本は難しくないです。",
            "昨日、友達と映画を見ました！",
            "駅はどこにありますか？",
        )
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                result = self.chunker.chunk(sentence)
                self.assertEqual(result.strategy, "ginza")
                self.assert_offsets_reconstruct(sentence, result.chunks)
                self.assertTrue(any(chunk.punctuation for chunk in result.chunks))

        punctuated = self.chunker.chunk("昨日、友達と映画を見ました！")
        self.assertIn(("昨日", "、"), [(chunk.text, chunk.punctuation) for chunk in punctuated.chunks])
        self.assertEqual(punctuated.chunks[-1].punctuation, "！")

    def test_real_generator_uses_curated_dataset_and_ginza_chunks(self):
        generator = SentenceGenerator(chunker=self.chunker, rng=random.Random(4))
        results = generator.generate(
            level="N5", grammar_points=["NはNです"], sentence_type="fixed", count=3
        )
        self.assertEqual(len({result.sentence for result in results}), 3)
        for result in results:
            self.assertEqual(result.level, "N5")
            self.assertEqual(result.sentence_type, "fixed")
            self.assertIn("NはNです", result.grammar_points)
            self.assertEqual(result.chunk_strategy, "ginza")
            self.assertEqual(result.to_dict()["schema_version"], 2)
            self.assertNotIn("vocabulary", result.to_dict())
            self.assert_offsets_reconstruct(result.sentence, result.chunks)


if __name__ == "__main__":
    unittest.main()
