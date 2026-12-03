"""Tests for the E4.1.1 MRMP exact surface matching pipeline."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_DIALOGUE_ROOT,
    MRMP_FIRST_TIME_DIALOGUE_ROOT,
    MRMP_SOURCE_REVISION,
    MRMPDialogueRecord,
    _git_blob_sha1,
)
from research.ecp_mc.linguistic_integration.mrmp_target_matching import (
    MATCHER_METHOD,
    MRMPMatcherProcess,
    MRMPTargetExpression,
    load_pinned_mrmp_dialogues,
    match_mrmp_stratum,
    run_mrmp_corpus_matching,
    verify_mrmp_match_trace,
)


KEY = b"test-only-mrmp-matching-secret-key-32-bytes"


def make_record(dialogue_id: str, text: str, *, stratum: str = "FAMILY"):
    root = MRMP_FIRST_TIME_DIALOGUE_ROOT if stratum == "FIRST_TIME" else MRMP_DIALOGUE_ROOT
    path = f"{root}/{dialogue_id}.json"
    payload = {
        "dialogue_id": dialogue_id,
        "dialogue_type": "First-time" if stratum == "FIRST_TIME" else "Family",
        "interlocutors": ["speaker-1"],
        "relationship": [],
        "utterances": [
            {"utterance_id": 0, "interlocutor_id": "speaker-1", "text": text, "mention_to": []},
            {"utterance_id": 1, "interlocutor_id": "speaker-1", "text": "unrelated", "mention_to": []},
        ],
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    blob = _git_blob_sha1(raw)
    return path, blob, raw


def make_verified_record(dialogue_id: str, text: str, *, stratum: str = "FAMILY"):
    path, blob, raw = make_record(dialogue_id, text, stratum=stratum)
    with patch.dict(
        "research.ecp_mc.linguistic_research.mrmp_adapter.MRMP_PINNED_BLOBS",
        {path: blob},
        clear=True,
    ):
        record = MRMPDialogueRecord.from_raw_content(
            raw_content=raw, source_revision=MRMP_SOURCE_REVISION, source_path=path
        )
    return record, path, blob, raw


class MRMPExactSurfaceMatchingTests(unittest.TestCase):
    def test_counts_overlapping_occurrences_and_preserves_zero_hit_dialogue(self):
        first, p1, b1, _ = make_verified_record("B00001", "猫猫猫")
        second, p2, b2, _ = make_verified_record("B00002", "犬")
        frame = {p1: b1, p2: b2}
        target = MRMPTargetExpression.from_surface_form("猫猫")
        matcher = MRMPMatcherProcess.current()
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            frame, clear=True,
        ):
            result = match_mrmp_stratum(
                dialogue_records=(first, second), stratum="FAMILY",
                target=target, matcher=matcher, fingerprint_key=KEY,
            )

        self.assertEqual(result.matcher_method, MATCHER_METHOD)
        self.assertEqual(result.dialogue_count, 2)
        self.assertEqual(result.utterances_scanned, 4)
        self.assertEqual(result.total_hits, 2)
        self.assertEqual(result.dialogues_with_hits, 1)
        self.assertEqual(tuple(result.counts_by_dialogue.values()), (2, 0))
        self.assertEqual(len(result.match_traces), 2)
        self.assertEqual(
            [(trace.start_offset, trace.end_offset) for trace in result.match_traces],
            [(0, 2), (1, 3)],
        )

    def test_trace_can_be_reverified_against_exact_source_text(self):
        record, path, blob, _ = make_verified_record("B00003", "今日は猫猫です")
        target = MRMPTargetExpression.from_surface_form("猫")
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {path: blob}, clear=True,
        ):
            result = match_mrmp_stratum(
                dialogue_records=(record,), stratum="FAMILY", target=target,
                matcher=MRMPMatcherProcess.current(), fingerprint_key=KEY,
            )
        self.assertTrue(verify_mrmp_match_trace(
            trace=result.match_traces[0], dialogue_record=record, utterance_id=0,
            target=target, fingerprint_key=KEY,
        ))
        self.assertFalse(verify_mrmp_match_trace(
            trace=result.match_traces[0], dialogue_record=record, utterance_id=1,
            target=target, fingerprint_key=KEY,
        ))

    def test_export_contains_no_raw_ids_or_japanese_text(self):
        record, path, blob, _ = make_verified_record("B00004", "秘密の猫です")
        target = MRMPTargetExpression.from_surface_form("猫")
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {path: blob}, clear=True,
        ):
            result = match_mrmp_stratum(
                dialogue_records=(record,), stratum="FAMILY", target=target,
                matcher=MRMPMatcherProcess.current(), fingerprint_key=KEY,
            )
        exported = result.to_audit_json()
        self.assertNotIn("B00004", exported)
        self.assertNotIn('"utterance_id"', exported)
        self.assertNotIn("秘密", exported)
        self.assertNotIn("猫", exported)
        self.assertNotIn(path, exported)
        self.assertIn("dialogue_fingerprint", exported)
        self.assertIn("start_offset", exported)
        self.assertIn("source_artifact_git_blob_sha1", exported)

    def test_target_and_matcher_evidence_are_content_addressed(self):
        target = MRMPTargetExpression.from_surface_form("猫")
        self.assertEqual(
            target.evidence_ref.content_sha256,
            hashlib.sha256("猫".encode("utf-8")).hexdigest(),
        )
        self.assertEqual(
            MRMPMatcherProcess.current().evidence_ref.content_sha256,
            hashlib.sha256(json.dumps(
                __import__("research.ecp_mc.linguistic_integration.mrmp_target_matching",
                           fromlist=["MATCHER_CONTRACT"]).MATCHER_CONTRACT,
                ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")).hexdigest(),
        )

    def test_rejects_incomplete_frame_and_unverified_records(self):
        record, path, blob, _ = make_verified_record("B00005", "猫")
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {path: blob, f"{MRMP_DIALOGUE_ROOT}/B00006.json": "0" * 40}, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "complete pinned stratum"):
                match_mrmp_stratum(
                    dialogue_records=(record,), stratum="FAMILY",
                    target=MRMPTargetExpression.from_surface_form("猫"),
                    matcher=MRMPMatcherProcess.current(), fingerprint_key=KEY,
                )
        with patch.dict(
            "research.ecp_mc.linguistic_research.mrmp_adapter.MRMP_PINNED_BLOBS",
            {path: blob}, clear=True,
        ):
            unverified = MRMPDialogueRecord.from_payload(
                payload={"dialogue_id": "B00005", "utterances": []},
                source_revision=MRMP_SOURCE_REVISION, source_path=path,
                source_git_blob_sha1=blob,
            )
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {path: blob}, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "verified from pinned raw bytes"):
                match_mrmp_stratum(
                    dialogue_records=(unverified,), stratum="FAMILY",
                    target=MRMPTargetExpression.from_surface_form("猫"),
                    matcher=MRMPMatcherProcess.current(), fingerprint_key=KEY,
                )

    def test_target_hash_mismatch_and_weak_key_are_rejected(self):
        from research.ecp_mc.linguistic_evaluation import EvidenceRef
        with self.assertRaisesRegex(ValueError, "hash does not match"):
            MRMPTargetExpression("猫", EvidenceRef("target", 1, "0" * 64))
        record, path, blob, _ = make_verified_record("B00007", "猫")
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {path: blob}, clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "at least 32 bytes"):
                match_mrmp_stratum(
                    dialogue_records=(record,), stratum="FAMILY",
                    target=MRMPTargetExpression.from_surface_form("猫"),
                    matcher=MRMPMatcherProcess.current(), fingerprint_key=b"short",
                )

    def test_full_corpus_runner_keeps_strata_separate(self):
        first, p1, b1, _ = make_verified_record("A00001", "猫", stratum="FIRST_TIME")
        family, p2, b2, _ = make_verified_record("B00001", "猫", stratum="FAMILY")
        with patch.dict(
            "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
            {p1: b1, p2: b2}, clear=True,
        ):
            results = run_mrmp_corpus_matching(
                dialogue_records=(first, family),
                target=MRMPTargetExpression.from_surface_form("猫"),
                matcher=MRMPMatcherProcess.current(), fingerprint_key=KEY,
            )
        self.assertEqual([item.stratum for item in results], ["FIRST_TIME", "FAMILY"])
        self.assertEqual([item.dialogue_count for item in results], [1, 1])

    def test_local_loader_verifies_every_manifest_file(self):
        record, path, blob, raw = make_verified_record("B00008", "猫")
        with tempfile.TemporaryDirectory() as directory:
            file_path = Path(directory) / path
            file_path.parent.mkdir(parents=True)
            file_path.write_text(raw, encoding="utf-8")
            with patch.dict(
                "research.ecp_mc.linguistic_integration.mrmp_target_matching.MRMP_PINNED_DIALOGUE_BLOBS",
                {path: blob}, clear=True,
            ), patch.dict(
                "research.ecp_mc.linguistic_research.mrmp_adapter.MRMP_PINNED_BLOBS",
                {path: blob}, clear=True,
            ):
                loaded = load_pinned_mrmp_dialogues(directory)
        self.assertEqual(len(loaded), 1)
        self.assertTrue(loaded[0].raw_artifact_verified)


if __name__ == "__main__":
    unittest.main()
