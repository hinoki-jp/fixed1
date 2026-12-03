"""E3B benchmark-to-E1/E2 and MRMP-to-Context integration tests.

Benchmark test rows are synthetic schema fixtures, not copied benchmark records.
Every test patches only the expected file blob hash for that synthetic fixture;
production imports continue to enforce the immutable upstream pins.
"""
from __future__ import annotations

import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from research.ecp_mc.linguistic_integration.benchmark_adapters import (
    JBLIMP_FILE_SPEC,
    JCOLA_FILE_SPECS,
    JGLUE_FILE_SPECS,
    git_blob_sha1,
    import_jblimp_validated_jsonl,
    import_jcola_jsonl,
    import_jglue_jsonl,
)
from research.ecp_mc.linguistic_integration.mrmp_context_bridge import (
    CONTEXT_WINDOW_POLICY,
    iter_mrmp_context_readiness,
)
from test_linguistic_research_mrmp_data_flow import make_real_mrmp_bundle


def jsonl(*rows: dict) -> str:
    return "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in rows
    )


class JCoLAAdapterTests(unittest.TestCase):
    def test_imports_acceptability_sentence_and_preserves_source_annotation(self):
        content = jsonl({
            "uid": 3924,
            "source": "Kuroda_1965",
            "label": 1,
            "diacritic": "g",
            "sentence": "ジョンはビルに本を買われた。",
            "original": "ジョンはビルに本を買われた。",
            "phenomenon": True,
        })
        spec = replace(
            JCOLA_FILE_SPECS["in_domain_train-v1.0"],
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch.dict(JCOLA_FILE_SPECS, {"in_domain_train-v1.0": spec}):
            result = import_jcola_jsonl(content, "in_domain_train-v1.0")

        self.assertEqual(result.dimension_id, "grammar")
        self.assertEqual(result.sample_count, 1)
        sample = result.samples[0]
        self.assertEqual(sample.sample_id, "3924")
        self.assertEqual(sample.eligibility.decision, "ELIGIBLE")
        self.assertEqual(sample.eligibility.dimension_id, "grammar")
        self.assertEqual(
            json.loads(sample.annotations_json)["label_meaning"], "ACCEPTABLE"
        )
        evidence = sample.evidence_references[0]
        self.assertEqual(evidence.excerpt_text, "ジョンはビルに本を買われた。")
        extensions = json.loads(evidence.extensions_json)
        self.assertEqual(extensions["project_review_status"], "NOT_REVIEWED")
        self.assertFalse(extensions["human_review_claimed_by_project"])
        self.assertEqual(json.loads(evidence.provenance_json)["source_row_number"], 1)
        self.assertEqual(result.benchmark_ref.content_sha256,
                         __import__("hashlib").sha256(content.encode("utf-8")).hexdigest())

    def test_rejects_unpinned_content_before_parsing(self):
        content = jsonl({
            "uid": 1, "source": "x", "label": 1, "diacritic": "g",
            "sentence": "文です。", "original": "文です。",
        })
        with self.assertRaisesRegex(ValueError, "does not match pinned Git blob"):
            import_jcola_jsonl(content, "in_domain_train-v1.0")

    def test_rejects_non_binary_source_label(self):
        content = jsonl({
            "uid": 1, "source": "x", "label": 2, "diacritic": "g",
            "sentence": "文です。", "original": "文です。",
        })
        spec = replace(
            JCOLA_FILE_SPECS["in_domain_train-v1.0"],
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch.dict(JCOLA_FILE_SPECS, {"in_domain_train-v1.0": spec}):
            with self.assertRaisesRegex(ValueError, "must be 0 or 1"):
                import_jcola_jsonl(content, "in_domain_train-v1.0")


class JBLiMPAdapterTests(unittest.TestCase):
    def test_imports_validated_minimal_pair_as_one_grammar_subject(self):
        content = jsonl({
            "ID": 0,
            "good_sentence": "太郎が昨日花子に会った人を探しているのだ。",
            "bad_sentence": "太郎が昨日会った人を探しているのは花子にだ。",
            "type": "acceptability",
            "phenomenon": "island effects",
            "phenomenon-2": None,
            "paradigm": "complex NP island",
        })
        spec = replace(
            JBLIMP_FILE_SPEC,
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch(
            "research.ecp_mc.linguistic_integration.benchmark_adapters.JBLIMP_FILE_SPEC",
            spec,
        ):
            result = import_jblimp_validated_jsonl(content)

        self.assertEqual(result.sample_count, 1)
        sample = result.samples[0]
        self.assertEqual(sample.target_unit, "minimal_pair")
        self.assertEqual(len(sample.evidence_references), 2)
        self.assertEqual(sample.eligibility.decision, "ELIGIBLE")
        self.assertEqual(
            [item.evidence_kind for item in sample.evidence_references],
            ["MINIMAL_PAIR_GOOD_MEMBER", "MINIMAL_PAIR_BAD_MEMBER"],
        )
        annotation = json.loads(sample.annotations_json)
        self.assertEqual(annotation["good_bad_source_roles"]["good_sentence"], "GOOD")
        self.assertIn("majority votes", annotation["source_validation_claim"])
        for item in sample.evidence_references:
            self.assertEqual(
                json.loads(item.extensions_json)["project_review_status"],
                "NOT_REVIEWED",
            )


class JGLUEAdapterTests(unittest.TestCase):
    def test_jsts_similarity_pair_maps_to_meaning_readiness_without_scoring(self):
        content = jsonl({
            "sentence_pair_id": "1",
            "yjcaptions_id": "100124-104404-104405",
            "sentence1": "二人の男性がジャンボジェット機を見ています。",
            "sentence2": "2人の男性が、白い飛行機を眺めています。",
            "label": 3.8,
        })
        spec = replace(
            JGLUE_FILE_SPECS[("JSTS", "train")],
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch.dict(JGLUE_FILE_SPECS, {("JSTS", "train"): spec}):
            result = import_jglue_jsonl(content, "JSTS", "train")

        sample = result.samples[0]
        self.assertEqual(result.dimension_id, "meaning")
        self.assertEqual(sample.target_unit, "sentence_pair")
        self.assertEqual(sample.eligibility.decision, "ELIGIBLE")
        self.assertEqual(len(sample.subject.target_evidence_refs), 2)
        self.assertEqual(json.loads(sample.annotations_json)["label"], 3.8)
        self.assertEqual(len(sample.supporting_evidence_references), 1)
        task_spec = sample.supporting_evidence_references[0]
        self.assertEqual(task_spec.evidence_kind, "BENCHMARK_TASK_SPECIFICATION_SUMMARY")
        self.assertTrue(json.loads(task_spec.extensions_json)["not_verbatim_quote"])
        self.assertIn(
            task_spec.evidence_ref_id,
            {item.evidence_id for item in sample.eligibility.evidence_refs},
        )
        rights = json.loads(result.benchmark_ref.provenance_json)["license_layers"]
        self.assertEqual(
            [item["identifier"] for item in rights],
            ["CC BY-SA 4.0", "CC BY 4.0"],
        )
        self.assertEqual(
            json.loads(sample.evidence_references[0].extensions_json)["project_review_status"],
            "NOT_REVIEWED",
        )

    def test_jnli_preserves_premise_hypothesis_roles_and_label(self):
        content = jsonl({
            "sentence_pair_id": "0",
            "yjcaptions_id": "100124-104404-104405",
            "sentence1": "二人の男性がジャンボジェット機を見ています。",
            "sentence2": "2人の男性が、白い飛行機を眺めています。",
            "label": "neutral",
        })
        spec = replace(
            JGLUE_FILE_SPECS[("JNLI", "valid")],
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch.dict(JGLUE_FILE_SPECS, {("JNLI", "valid"): spec}):
            result = import_jglue_jsonl(content, "JNLI", "valid")

        sample = result.samples[0]
        self.assertEqual(sample.eligibility.decision, "ELIGIBLE")
        self.assertEqual(sample.evidence_references[0].evidence_kind, "NLI_PREMISE")
        self.assertEqual(sample.evidence_references[1].evidence_kind, "NLI_HYPOTHESIS")
        self.assertEqual(json.loads(sample.annotations_json)["label"], "neutral")
        self.assertEqual(
            sample.supporting_evidence_references[0].evidence_kind,
            "BENCHMARK_TASK_SPECIFICATION_SUMMARY",
        )

    def test_does_not_invent_jglue_test_split(self):
        with self.assertRaisesRegex(ValueError, "unsupported JGLUE task/split"):
            import_jglue_jsonl("{}", "JSTS", "test")

    def test_rejects_out_of_range_jsts_similarity(self):
        content = jsonl({
            "sentence_pair_id": "1",
            "yjcaptions_id": "x",
            "sentence1": "文です。",
            "sentence2": "別の文です。",
            "label": 5.1,
        })
        spec = replace(
            JGLUE_FILE_SPECS[("JSTS", "train")],
            expected_git_blob_sha1=git_blob_sha1(content),
        )
        with patch.dict(JGLUE_FILE_SPECS, {("JSTS", "train"): spec}):
            with self.assertRaisesRegex(ValueError, "within 0..5"):
                import_jglue_jsonl(content, "JSTS", "train")


class MRMPContextBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = make_real_mrmp_bundle()
        cls.readiness = tuple(iter_mrmp_context_readiness(cls.bundle))
        cls.by_key = {
            (item.dialogue_id, item.utterance_id): item
            for item in cls.readiness
        }

    def test_explicitly_addressed_utterance_with_prior_context_is_context_eligible(self):
        # B10501 utterance 22 explicitly addresses てばさき and has turns 0..21
        # before it. No later utterance is included in its context.
        item = self.by_key[("B10501", 22)]
        self.assertEqual(item.listener_ids, ("てばさき",))
        self.assertEqual(item.eligibility.decision, "ELIGIBLE")
        self.assertEqual(item.eligibility.dimension_id, "context")
        self.assertEqual(item.subject.target_unit, "utterance")
        self.assertEqual(item.subject.scope_json and
                         json.loads(item.subject.scope_json)["context_window_policy"],
                         CONTEXT_WINDOW_POLICY)
        self.assertEqual(len(item.context_evidence_ids), 22)
        for evidence_id in item.context_evidence_ids:
            utterance_id = int(evidence_id.rsplit(":", 1)[1])
            self.assertLess(utterance_id, item.utterance_id)
        self.assertFalse(json.loads(item.subject.scope_json)["future_turns_included"])

    def test_undirected_first_utterance_is_not_eligible_and_is_not_given_an_assumed_listener(self):
        item = self.by_key[("B10501", 0)]
        self.assertEqual(item.eligibility.decision, "NOT_ELIGIBLE")
        self.assertIn("dialogue_context", item.eligibility.missing_components)
        self.assertIn("listener_identity", item.eligibility.missing_components)
        self.assertEqual(item.listener_ids, ())

    def test_dialogue_metadata_is_explicitly_referenced(self):
        item = self.by_key[("B10501", 22)]
        self.assertTrue(any(
            ref.evidence_id == "MRMP:B10501:DIALOGUE_METADATA"
            for ref in item.subject.context_evidence_refs
        ))

    def test_context_bridge_does_not_create_dimension_evaluations(self):
        self.assertTrue(all(
            item.eligibility.decision in {"ELIGIBLE", "NOT_ELIGIBLE"}
            for item in self.readiness
        ))
        self.assertFalse(hasattr(self.readiness[0], "dimension_evaluation"))


if __name__ == "__main__":
    unittest.main()
