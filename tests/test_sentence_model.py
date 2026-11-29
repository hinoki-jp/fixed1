import json
import unittest

from src.chunking import Chunk, ChunkingResult
from src.sentence_model import SentenceData, SentenceDataError


class SentenceDataTests(unittest.TestCase):
    def setUp(self):
        self.result = ChunkingResult(
            sentence="私は学生です。",
            strategy="ginza",
            chunks=(Chunk("私は", "", 0, 2), Chunk("学生です", "。", 2, 7)),
        )
        self.model = SentenceData.from_chunking_result(
            self.result,
            translation="ฉันเป็นนักเรียน",
            level="N5",
            grammar_points=["NはNです"],
            source="curated_example",
            metadata={"topic": "introductions", "reviewed": True},
        )

    def test_model_serializes_to_json_and_round_trips(self):
        encoded = self.model.to_json()
        decoded = json.loads(encoded)
        self.assertEqual(decoded["schema_version"], 2)
        self.assertNotIn("vocabulary", decoded)
        self.assertEqual(decoded["sentence"], "私は学生です。")
        self.assertEqual(decoded["chunks"][1]["punctuation"], "。")
        self.assertEqual(SentenceData.from_json(encoded), self.model)

    def test_can_load_plain_dict_and_future_sentence_types(self):
        value = self.model.to_dict()
        value["sentence_type"] = "hybrid"
        self.assertEqual(SentenceData.from_dict(value).sentence_type, "hybrid")

    def test_chunking_result_must_match_sentence(self):
        with self.assertRaises(SentenceDataError):
            SentenceData.from_chunking_result(
                self.result, sentence="別の文", level="N5", source="test"
            )

    def test_required_fields_and_enum_are_validated(self):
        for fields in (
            {"sentence": "", "level": "N5", "source": "test"},
            {"sentence": "文です。", "level": " ", "source": "test"},
            {"sentence": "文です。", "level": "N5", "source": " "},
        ):
            with self.subTest(fields=fields), self.assertRaises(SentenceDataError):
                SentenceData(**fields)
        with self.assertRaises(SentenceDataError):
            SentenceData(sentence="文です。", level="N5", source="test", sentence_type="other")

    def test_malformed_chunks_and_metadata_are_rejected(self):
        value = self.model.to_dict()
        value["chunks"][0]["start"] = 1
        with self.assertRaises(SentenceDataError):
            SentenceData.from_dict(value)
        with self.assertRaises(SentenceDataError):
            SentenceData(sentence="文です。", level="N5", source="test", metadata={"bad": object()})

    def test_schema_migrates_v1_and_rejects_unknown_v2_fields(self):
        value = self.model.to_dict()
        value["schema_version"] = 1
        value["vocabulary"] = [{"word": "学生", "reading": "がくせい"}]
        migrated = SentenceData.from_dict(value)
        self.assertNotIn("vocabulary", migrated.to_dict())
        self.assertEqual(migrated.to_dict()["schema_version"], 2)
        with self.assertRaises(SentenceDataError):
            SentenceData.from_dict({**self.model.to_dict(), "vocabulary": []})
        value["schema_version"] = 3
        with self.assertRaises(SentenceDataError):
            SentenceData.from_dict(value)
        with self.assertRaises(SentenceDataError):
            SentenceData.from_json("not json")


if __name__ == "__main__":
    unittest.main()
