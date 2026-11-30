from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import generate_variation_corpus as generator  # noqa: E402
from generate_variation_corpus import GenerationError, generate_corpus, render_separate  # noqa: E402

DATA_PATH = ROOT / "data/variation_corpus/pilot_v1_1.json"


class VariationCorpusS3GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    def test_generator_reproduces_complete_s2_fixture_exactly(self):
        self.assertEqual(generate_corpus(self.source), self.source)

    def test_generation_is_deterministic_across_repeated_runs(self):
        first = json.dumps(generate_corpus(self.source), ensure_ascii=False, sort_keys=True)
        second = json.dumps(generate_corpus(self.source), ensure_ascii=False, sort_keys=True)
        self.assertEqual(first, second)

    def test_all_fifty_variations_have_one_instance_per_mode(self):
        generated = generate_corpus(self.source)
        pairs = {}
        for row in generated["instances"]:
            pairs.setdefault(row["variation_id"], []).append(row["tile_mode"])
        self.assertEqual(len(pairs), 50)
        self.assertTrue(all(sorted(modes) == ["ATTACHED", "SEPARATE"] for modes in pairs.values()))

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

    def test_non_identifier_text_and_transformation_trace_are_not_rewritten(self):
        source = copy.deepcopy(next(row for row in self.source["instances"]
                                    if row["instance_id"] == "WO-01-A"))
        source["description"] = "keep -ATTACHED- in descriptive text"
        source["transformation_trace"][0]["note"] = "keep -ATTACHED- in trace prose"
        result = render_separate(source)
        self.assertEqual(result["description"], source["description"])
        self.assertEqual(result["transformation_trace"], source["transformation_trace"])
        self.assertIn("-SEPARATE-", result["token_occurrences"][0]["occurrence_id"])

    def test_supplemental_fixtures_keep_exact_trace_and_safe_metadata(self):
        source = copy.deepcopy(self.source)
        tf01 = next(x for x in source["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        attached = next(x for x in tf01["mode_instances"] if x["tile_mode"] == "ATTACHED")
        separate = next(x for x in tf01["mode_instances"] if x["tile_mode"] == "SEPARATE")
        attached["transformation_trace"] = [{"note": "literal -ATTACHED- must stay unchanged"}]
        separate["transformation_trace"] = copy.deepcopy(attached["transformation_trace"])
        attached["evidence_ids"] = []
        attached["player_facing_eligible"] = False
        attached["review_status"] = "needs_review"
        attached["linguistic_review_status"] = "unreviewed"
        separate.update({
            "evidence_ids": [],
            "player_facing_eligible": False,
            "review_status": "needs_review",
            "linguistic_review_status": "unreviewed",
        })
        generated = generate_corpus(source)
        result = next(x for x in generated["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        for row in result["mode_instances"]:
            self.assertEqual(row["transformation_trace"], [{"note": "literal -ATTACHED- must stay unchanged"}])
            self.assertEqual(row["evidence_ids"], [])
            self.assertFalse(row["player_facing_eligible"])
            self.assertEqual(row["review_status"], "needs_review")
            self.assertEqual(row["linguistic_review_status"], "unreviewed")

    def test_promoted_supplemental_evidence_is_rejected(self):
        broken = copy.deepcopy(self.source)
        tf01 = next(x for x in broken["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        tf01["mode_instances"][0]["evidence_ids"] = ["approved-answer-1"]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_duplicate_fixture_variant_is_rejected(self):
        broken = copy.deepcopy(self.source)
        tf01 = next(x for x in broken["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        duplicate = copy.deepcopy(tf01["mode_instances"][0])
        duplicate["fixture_instance_id"] = "TF-01-ATTACHED-SECOND"
        tf01["mode_instances"].append(duplicate)
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_missing_attached_fixture_pair_is_rejected(self):
        broken = copy.deepcopy(self.source)
        tf01 = next(x for x in broken["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        tf01["mode_instances"] = [x for x in tf01["mode_instances"] if x["tile_mode"] != "ATTACHED"]
        tf01["modes"] = ["SEPARATE"]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_partial_supplemental_transformation_trace_is_rejected(self):
        broken = copy.deepcopy(self.source)
        tf01 = next(x for x in broken["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        attached = next(x for x in tf01["mode_instances"] if x["tile_mode"] == "ATTACHED")
        attached["transformation_trace"] = [{"operation": "test"}]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_duplicate_fixture_instance_id_is_rejected(self):
        broken = copy.deepcopy(self.source)
        tf01 = next(x for x in broken["tile_integrity_fixtures"] if x["fixture_id"] == "TF-01")
        tf01["mode_instances"][1]["fixture_instance_id"] = tf01["mode_instances"][0]["fixture_instance_id"]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_logical_pairing_uses_variation_and_mode_not_suffix_guessing(self):
        broken = copy.deepcopy(self.source)
        separate = next(x for x in broken["instances"] if x["instance_id"] == "WO-01-S")
        separate["variation_id"] = "WO-02"
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_missing_logical_pair_is_rejected(self):
        broken = copy.deepcopy(self.source)
        broken["instances"] = [x for x in broken["instances"] if x["instance_id"] != "WO-01-A"]
        with self.assertRaises(GenerationError):
            generate_corpus(broken)

    def test_cli_writes_default_materialized_output_without_touching_source(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "generated.json"
            with patch.object(generator, "DEFAULT_OUTPUT", output), patch("sys.argv", ["generate_variation_corpus.py"]):
                self.assertEqual(generator.main(), 0)
            self.assertTrue(output.exists())
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), self.source)
            self.assertTrue(DATA_PATH.exists())

    def test_cli_rejects_output_overwriting_s2_source(self):
        with patch("sys.argv", ["generate_variation_corpus.py", "--output", str(DATA_PATH)]):
            with self.assertRaises(GenerationError):
                generator.main()


if __name__ == "__main__":
    unittest.main()
