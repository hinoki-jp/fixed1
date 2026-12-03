"""E4.1 MRMP dialogue-level dispersion adapter tests."""
from __future__ import annotations

import hashlib
import json
import unittest
from unittest.mock import patch

from research.ecp_mc.linguistic_evaluation import EvidenceRef
from research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion import (
    build_mrmp_dialogue_dispersion,
)
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_FIRST_TIME_DIALOGUE_ROOT,
    MRMP_SOURCE_REVISION,
    MRMPDialogueRecord,
    _git_blob_sha1,
)
from test_linguistic_research_mrmp_data_flow import make_real_mrmp_bundle


def ref(name: str) -> EvidenceRef:
    return EvidenceRef(name, 1, hashlib.sha256(name.encode("utf-8")).hexdigest())


def family_records():
    return make_real_mrmp_bundle().dialogues


def make_first_time_record():
    raw = json.dumps({
        "dialogue_id": "A00001",
        "dialogue_type": "First-time",
        "interlocutors": ["speaker-1", "speaker-2"],
        "relationship": [],
        "utterances": [
            {"utterance_id": 0, "interlocutor_id": "speaker-1", "text": "こんにちは", "mention_to": []}
        ],
    }, ensure_ascii=False, separators=(",", ":"))
    path = f"{MRMP_FIRST_TIME_DIALOGUE_ROOT}/A00001.json"
    blob = _git_blob_sha1(raw)
    with patch.dict(
        "research.ecp_mc.linguistic_research.mrmp_adapter.MRMP_PINNED_BLOBS",
        {path: blob},
    ):
        record = MRMPDialogueRecord.from_raw_content(
            raw_content=raw, source_revision=MRMP_SOURCE_REVISION, source_path=path
        )
    return record, blob


class MRMPDialogueDispersionTests(unittest.TestCase):
    def test_family_dispersion_uses_complete_frame_and_keeps_zero_hit_dialogues(self):
        records = family_records()
        frame = {record.source_path: record.source_git_blob_sha1 for record in records}
        counts = {record.dialogue_id: (3 if record.dialogue_id == "B10501" else 0)
                  for record in records}
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            result = build_mrmp_dialogue_dispersion(
                dialogue_records=records, stratum="FAMILY",
                match_counts_by_dialogue=counts,
                target_expression_ref=ref("target-expression:family"),
                matcher_process_ref=ref("matcher:exact-token-v1"),
                matcher_method="exact_token_sequence_v1",
                fingerprint_key=b"test-only-secret-key-material-32-bytes",
            )

        self.assertEqual(result.stratum, "FAMILY")
        self.assertEqual(result.dialogue_count, 2)
        self.assertEqual(result.dialogues_with_hits, 1)
        self.assertEqual(result.total_hits, 3)
        self.assertEqual(result.evidence.unit_type, "dialogue")
        self.assertEqual(result.evidence.hit_counts_by_unit, (3, 0))
        self.assertEqual(result.evidence.unit_coverage_rate, 0.5)
        self.assertEqual(result.evidence.normalized_entropy, 0.0)
        self.assertEqual(result.rights_status, "REVIEW_REQUIRED")
        rendered = repr(result)
        self.assertNotIn("B10501", rendered)
        self.assertNotIn("B10901", rendered)
        self.assertNotIn("こんにちは", rendered)
        self.assertEqual(len(result.evidence.unit_fingerprints[0]), 64)

    def test_first_time_and_family_are_distinct_and_not_combined(self):
        family = family_records()
        first_record, first_blob = make_first_time_record()
        first_frame = {first_record.source_path: first_blob}
        family_frame = {item.source_path: item.source_git_blob_sha1 for item in family}
        key = b"test-only-secret-key-material-32-bytes"

        with patch(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            {**family_frame, **first_frame},
        ):
            first = build_mrmp_dialogue_dispersion(
                dialogue_records=(first_record,), stratum="FIRST_TIME",
                match_counts_by_dialogue={"A00001": 2},
                target_expression_ref=ref("target-expression:first"),
                matcher_process_ref=ref("matcher:first"),
                matcher_method="exact_token_sequence_v1",
                fingerprint_key=key,
            )
            family_result = build_mrmp_dialogue_dispersion(
                dialogue_records=family, stratum="FAMILY",
                match_counts_by_dialogue={"B10501": 2, "B10901": 0},
                target_expression_ref=ref("target-expression:family"),
                matcher_process_ref=ref("matcher:family"),
                matcher_method="exact_token_sequence_v1",
                fingerprint_key=key,
            )

        self.assertEqual(first.stratum, "FIRST_TIME")
        self.assertEqual(family_result.stratum, "FAMILY")
        self.assertNotEqual(
            first.evidence.unit_fingerprints[0], family_result.evidence.unit_fingerprints[0]
        )
        self.assertNotEqual(
            first.evidence.observation_refs[-1].evidence_id,
            family_result.evidence.observation_refs[-1].evidence_id,
        )

    def test_rejects_incomplete_dialogue_frame(self):
        records = family_records()
        frame = {item.source_path: item.source_git_blob_sha1 for item in records}
        frame["multi_relational_multi_party_chat_corpus/dialogues/B_family/B00000.json"] = "0" * 40
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "complete pinned stratum"):
                build_mrmp_dialogue_dispersion(
                    dialogue_records=records, stratum="FAMILY",
                    match_counts_by_dialogue={"B10501": 1, "B10901": 0},
                    target_expression_ref=ref("target-expression"),
                    matcher_process_ref=ref("matcher"), matcher_method="exact",
                    fingerprint_key=b"test-only-secret-key-material-32-bytes",
                )

    def test_rejects_missing_zero_hit_entry(self):
        records = family_records()
        frame = {item.source_path: item.source_git_blob_sha1 for item in records}
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "exactly one count"):
                build_mrmp_dialogue_dispersion(
                    dialogue_records=records, stratum="FAMILY",
                    match_counts_by_dialogue={"B10501": 1},
                    target_expression_ref=ref("target-expression"),
                    matcher_process_ref=ref("matcher"), matcher_method="exact",
                    fingerprint_key=b"test-only-secret-key-material-32-bytes",
                )

    def test_rejects_cross_stratum_records(self):
        records = family_records()
        frame = {item.source_path: item.source_git_blob_sha1 for item in records}
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "mix or do not match"):
                build_mrmp_dialogue_dispersion(
                    dialogue_records=records, stratum="FIRST_TIME",
                    match_counts_by_dialogue={"B10501": 1, "B10901": 0},
                    target_expression_ref=ref("target-expression"),
                    matcher_process_ref=ref("matcher"), matcher_method="exact",
                    fingerprint_key=b"test-only-secret-key-material-32-bytes",
                )

    def test_rejects_invalid_counts_and_weak_fingerprint_key(self):
        records = family_records()
        frame = {item.source_path: item.source_git_blob_sha1 for item in records}
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            kwargs = dict(
                dialogue_records=records, stratum="FAMILY",
                target_expression_ref=ref("target-expression"),
                matcher_process_ref=ref("matcher"), matcher_method="exact",
            )
            with self.assertRaisesRegex(ValueError, "non-negative integers"):
                build_mrmp_dialogue_dispersion(
                    **kwargs, match_counts_by_dialogue={"B10501": True, "B10901": 0},
                    fingerprint_key=b"test-only-secret-key-material-32-bytes",
                )
            with self.assertRaisesRegex(ValueError, "at least 32 bytes"):
                build_mrmp_dialogue_dispersion(
                    **kwargs, match_counts_by_dialogue={"B10501": 1, "B10901": 0},
                    fingerprint_key=b"too-short",
                )

    def test_rejects_zero_hits_because_dispersion_is_undefined(self):
        records = family_records()
        frame = {item.source_path: item.source_git_blob_sha1 for item in records}
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_dialogue_dispersion.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "dispersion is undefined"):
                build_mrmp_dialogue_dispersion(
                    dialogue_records=records, stratum="FAMILY",
                    match_counts_by_dialogue={"B10501": 0, "B10901": 0},
                    target_expression_ref=ref("target-expression"),
                    matcher_process_ref=ref("matcher"), matcher_method="exact",
                    fingerprint_key=b"test-only-secret-key-material-32-bytes",
                )


if __name__ == "__main__":
    unittest.main()
