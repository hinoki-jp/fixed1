import json
import unittest
from pathlib import Path

from src.sentence_repository import CuratedSentenceSource
from src.sentence_validator import SentenceValidator


class SentenceRepositoryTests(unittest.TestCase):
    def test_loads_all_twelve_v2_candidates_without_vocabulary(self):
        dataset_path = Path(__file__).resolve().parents[1] / "data" / "sentences" / "n5_fixed.json"
        raw = json.loads(dataset_path.read_text(encoding="utf-8"))
        records = CuratedSentenceSource(dataset_path).load()

        self.assertEqual(len(records), 12)
        self.assertTrue(all(item["schema_version"] == 2 for item in raw))
        self.assertTrue(all("vocabulary" not in item for item in raw))
        self.assertTrue(all(not hasattr(record, "vocabulary") for record in records))
        self.assertTrue(all(record.chunks == () for record in records))
        self.assertTrue(all(record.chunk_strategy is None for record in records))

        validator = SentenceValidator()
        for record in records:
            with self.subTest(sentence=record.sentence):
                checked = validator.validate(record)
                self.assertTrue(checked.is_valid, checked.errors)


if __name__ == "__main__":
    unittest.main()
