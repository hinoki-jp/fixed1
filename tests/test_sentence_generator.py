import random
import unittest

from src.chunking import Chunk, ChunkingResult
from src.sentence_generator import (
    InsufficientSentencesError,
    NoMatchingSentencesError,
    SentenceGenerator,
)
from src.sentence_model import SentenceData
from src.sentence_repository import CuratedSentenceSource


class StubChunker:
    def __init__(self):
        self.calls = []

    def chunk(self, sentence):
        self.calls.append(sentence)
        core = sentence.rstrip("。？！?!")
        punctuation = sentence[len(core):]
        return ChunkingResult(sentence, "stub", (Chunk(core, punctuation, 0, len(sentence)),))


class MemorySource:
    def __init__(self, records):
        self.records = records

    def load(self):
        return list(self.records)


def candidate(sentence, level="N5", grammar=("NはNです",), sentence_type="fixed"):
    return SentenceData(
        sentence=sentence,
        translation="translation",
        level=level,
        grammar_points=grammar,
        source="test_source",
        sentence_type=sentence_type,
        metadata={"origin": "unit_test"},
    )


class SentenceGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.chunker = StubChunker()
        self.source = CuratedSentenceSource()
        self.generator = SentenceGenerator(self.source, self.chunker, rng=random.Random(7))

    def test_generates_n5_sentence(self):
        result = self.generator.generate_one(level="N5")
        self.assertEqual(result.level, "N5")
        self.assertEqual(result.sentence_type, "fixed")
        self.assertEqual(result.source, "curated_n5_v1")

    def test_filters_by_grammar_points(self):
        result = self.generator.generate(level="N5", grammar_points=["NはNです"], count=2)
        self.assertEqual(len(result), 2)
        self.assertTrue(all("NはNです" in item.grammar_points for item in result))

    def test_filters_by_level(self):
        records = [candidate("私は学生です。", level="N5"), candidate("私は学生です。", level="N4")]
        generator = SentenceGenerator(MemorySource(records), self.chunker, rng=random.Random(1))
        result = generator.generate_one(level="N4")
        self.assertEqual(result.level, "N4")

    def test_filters_by_sentence_type(self):
        records = [candidate("私は学生です。", sentence_type="fixed"),
                   candidate("学生です。", sentence_type="hybrid")]
        generator = SentenceGenerator(MemorySource(records), self.chunker, rng=random.Random(1))
        result = generator.generate_one(level="N5", sentence_type="hybrid")
        self.assertEqual(result.sentence_type, "hybrid")

    def test_returns_sentence_data_with_chunks_and_preserves_source_metadata(self):
        result = self.generator.generate_one(level="N5", grammar_points=["NはNです"])
        self.assertIsInstance(result, SentenceData)
        self.assertTrue(result.chunks)
        self.assertEqual("".join(c.text + c.punctuation for c in result.chunks), result.sentence)
        self.assertEqual(result.chunk_strategy, "stub")
        self.assertEqual(result.metadata["dataset"], "n5_fixed_v1")
        self.assertEqual(self.chunker.calls, [result.sentence])

    def test_does_not_return_duplicate_sentences_within_one_call(self):
        records = [candidate("私は学生です。"), candidate("私は学生です。"), candidate("田中さんは先生です。")]
        generator = SentenceGenerator(MemorySource(records), self.chunker, rng=random.Random(2))
        results = generator.generate(level="N5", count=2)
        self.assertEqual(len({item.sentence for item in results}), 2)

    def test_no_matching_candidate_has_a_clear_error(self):
        with self.assertRaises(NoMatchingSentencesError):
            self.generator.generate(level="N5", grammar_points=["grammar-that-is-not-in-dataset"])

    def test_requested_count_above_available_has_a_clear_error(self):
        with self.assertRaises(InsufficientSentencesError) as raised:
            self.generator.generate(level="N5", grammar_points=["NはNです"], count=20)
        self.assertEqual(raised.exception.requested, 20)
        self.assertEqual(raised.exception.available, 3)

    def test_rejects_invalid_request_values(self):
        with self.assertRaises(ValueError):
            self.generator.generate(level="N5", count=0)
        with self.assertRaises(ValueError):
            self.generator.generate(level="N5", grammar_points="NはNです")


if __name__ == "__main__":
    unittest.main()
