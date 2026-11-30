from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_variation_corpus import GenerationError, generate_corpus, render_separate  # noqa: E402

DATA_PATH = ROOT / "data/variation_corpus/pilot_v1_1.json"


class VariationCorpusS3GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    def test_generator_reproduces_complete_s2_fixture_exactly(self):
        generated = generate_corpus(self.source)
        self.assertEqual(generated, self.source)

    def test_generation_is_deterministic_across_repeated_runs(self):
        first = json.dumps(generate_corpus(self.source), ensure_ascii=False, sort_keys=True)
        second = json.dumps(generate_corpus(self.source), ensure_ascii=False, sort_keys=True)
        self.assertEqual(first, second)

    def test_all_fifty_cases_have_both_tile_modes(self):
        generated = generate_corpus(self.source)
        pairs = {}
        for row in generated["instances"]:
            pairs.setdefault(row["variation_id"], set()).add(row["tile_mode"])
        self.assertEqual(len(pairs), 50)
        self.assertTrue(all(modes == {"ATTACHED", "SEPARATE"} for modes in pairs.values()))

    def test_separate_mode_splits_each_occurrence_without_repair(self):
        source = next(row for row in self.source["instances"] if row["instance_id"] == "IM-05-A")
        result = render_separate(source)
        self.assertEqual(result["particle_assignments"], [
            {
                "particle_occurrence_id": "IM-05-SEPARATE-T2",
                "particle": "に",
                "host_occurrence_id": None,
                "host_text": None,
                "assignment_status": "unresolved",
            }
        ])
        self.assertEqual([tile["occurrence_ids"] for tile in result["tile_groups"]],
                         [[f"IM-05-SEPARATE-T{i}"] for i in range(1, 5)])

    def test_duplicate_occurrences_remain_distinct(self):
        source = next(row for row in self.source["tile_integrity_fixtures"]
                      if row["fixture_id"] == "TF-03")["mode_instances"][0]
        result = render_separate(source)
        self.assertEqual(len({x["occurrence_id"] for x in result["token_occurrences"]}), 3)
        self.assertEqual([x["text"] for x in result["token_occurrences"]], ["学校", "に", "に"])
        self.assertEqual([x["tile_kind"] for x in result["tile_groups"]],
                         ["lexical", "particle", "particle"])

    def test_transformation_trace_and_four_dimension_safety_are_preserved(self):
        generated = generate_corpus(self.source)
        for source, result in zip(self.source["instances"], generated["instances"]):
            self.assertEqual(result["transformation_trace"], source["transformation_trace"])
            self.assertEqual(tuple(result["expected_dimensions"]), ("grammar", "naturalness", "context", "meaning"))
            self.assertEqual(result["evidence_ids"], [])
            self.assertFalse(result["player_facing_eligible"])
            for dimension in result["expected_dimensions"].values():
                self.assertIn(dimension["runtime_safe_status"], ("UNVERIFIED", "NOT_EVALUATED"))
                self.assertEqual(dimension["evidence_ids"], [])

    def test_missing_paired_attached_source_is_rejected(self):
        broken = copy.deepcopy(self.source)
        broken["instances"] = [row for row in broken["instances"] if row["instance_id"] != "WO-01-A"]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)


if __name__ == "__main__":
    unittest.main()
