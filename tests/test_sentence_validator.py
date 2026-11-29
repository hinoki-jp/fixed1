import unittest

from src.chunking import Chunk, ChunkingResult
from src.sentence_validator import SentenceValidator


class StubChunker:
    def __init__(self, strategy="ginza"):
        self.strategy = strategy
        self.calls = []

    def chunk(self, sentence):
        self.calls.append(sentence)
        core = sentence.rstrip("。？！?!")
        punctuation = sentence[len(core):]
        return ChunkingResult(sentence, self.strategy,
                              (Chunk(core, punctuation, 0, len(sentence)),))


class SentenceValidatorTests(unittest.TestCase):
    def setUp(self):
        self.chunker = StubChunker()
        self.validator = SentenceValidator(self.chunker)

    def test_processes_sentence_and_returns_sentence_data(self):
        result = self.validator.process(
            "私は学生です。", level="N5", translation="ฉันเป็นนักเรียน",
            grammar_points=["NはNです"], source="manual",
        )
        self.assertTrue(result.is_valid)
        self.assertEqual(result.sentence_data.sentence, "私は学生です。")
        self.assertEqual(result.sentence_data.chunk_strategy, "ginza")
        self.assertEqual(result.to_dict()["sentence_data"]["schema_version"], 2)
        self.assertEqual("".join(c.text + c.punctuation for c in result.sentence_data.chunks),
                         result.sentence_data.sentence)

    def test_reports_missing_and_malformed_input(self):
        missing = self.validator.process("", level="N5")
        missing_level = self.validator.process("文です。")
        wrong_type = self.validator.process("文です。", level="N5", grammar_points="NはNです")
        self.assertFalse(missing.is_valid)
        self.assertFalse(missing_level.is_valid)
        self.assertFalse(wrong_type.is_valid)
        self.assertEqual(self.chunker.calls, [])

    def test_rejects_unsupported_jlpt_level_before_chunking(self):
        result = self.validator.process("私は学生です。", level="N6")
        self.assertFalse(result.is_valid)
        self.assertIn("level", result.errors[0])
        self.assertEqual(self.chunker.calls, [])

    def test_structural_validation_catches_bad_chunks_and_strategy(self):
        result = self.validator.process("私は学生です。", level="N5")
        record = result.sentence_data.to_dict()
        record["chunks"][0]["start"] = 1
        invalid_offsets = self.validator.validate(record)
        self.assertFalse(invalid_offsets.is_valid)

        record = result.sentence_data.to_dict()
        record["chunk_strategy"] = "unknown"
        invalid_strategy = self.validator.validate(record)
        self.assertFalse(invalid_strategy.is_valid)
        self.assertIn("strategy", invalid_strategy.errors[0])

    def test_chunks_without_strategy_are_invalid(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        record["chunk_strategy"] = None
        result = self.validator.validate(record)
        self.assertFalse(result.is_valid)
        self.assertIn("chunk_strategy is required", result.errors[0])

    def test_chunks_with_unsupported_strategy_are_invalid(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        record["chunk_strategy"] = "unknown"
        result = self.validator.validate(record)
        self.assertFalse(result.is_valid)
        self.assertIn("unsupported chunking strategy", result.errors[0])

    def test_unprocessed_sentence_without_chunks_and_strategy_is_valid(self):
        result = self.validator.validate({
            "schema_version": 2,
            "sentence_type": "fixed",
            "sentence": "私は学生です。",
            "translation": "ฉันเป็นนักเรียน",
            "level": "N5",
            "grammar_points": ["NはNです"],
            "chunks": [],
            "chunk_strategy": None,
            "source": "curated_n5_v1",
            "metadata": {},
        })
        self.assertTrue(result.is_valid, result.errors)
        self.assertIsNone(result.sentence_data.chunk_strategy)
        self.assertEqual(result.sentence_data.chunks, ())

    def test_chunks_that_do_not_reconstruct_sentence_are_invalid(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        record["chunks"][0]["text"] = "私が"
        result = self.validator.validate(record)
        self.assertFalse(result.is_valid)
        self.assertIn("reconstruct", result.errors[0])

    def test_incorrect_chunk_offsets_are_invalid(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        record["chunks"][0]["start"] = 1
        result = self.validator.validate(record)
        self.assertFalse(result.is_valid)
        self.assertIn("offset", result.errors[0])

    def test_chunks_with_supported_strategy_are_valid(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        result = self.validator.validate(record)
        self.assertTrue(result.is_valid, result.errors)
        self.assertEqual(result.sentence_data.chunk_strategy, "ginza")

    def test_unregistered_grammar_point_is_a_warning_not_a_grammar_verdict(self):
        result = self.validator.process(
            "私は学生です。", level="N5", grammar_points=["new local label"]
        )
        self.assertTrue(result.is_valid)
        self.assertTrue(result.warnings)
        self.assertIn("does not determine grammatical correctness", result.warnings[0])

    def test_migrates_v1_and_ignores_legacy_dictionary_data(self):
        record = self.validator.process("私は学生です。", level="N5").sentence_data.to_dict()
        record["schema_version"] = 1
        record["vocabulary"] = [{"word": "学生", "reading": "がくせい"}]
        result = self.validator.validate(record)
        self.assertTrue(result.is_valid)
        self.assertTrue(any("migrated" in warning for warning in result.warnings))
        self.assertNotIn("vocabulary", result.to_dict()["sentence_data"])

    def test_reports_bad_record_shape(self):
        result = self.validator.validate({"sentence": "文です。"})
        self.assertFalse(result.is_valid)
        self.assertIsNone(result.sentence_data)


if __name__ == "__main__":
    unittest.main()
