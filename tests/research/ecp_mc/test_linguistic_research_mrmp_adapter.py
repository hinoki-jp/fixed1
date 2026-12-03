"""Unit tests for raw-pinned MRMP-to-EvidenceReference conversion."""

import hashlib
import json
import unittest
from unittest.mock import patch

from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_DIALOGUE_ROOT,
    MRMP_INTERLOCUTORS_PATH,
    MRMP_LICENSE_IDENTIFIER,
    MRMP_LICENSE_PATH,
    MRMP_LICENSE_URL,
    MRMP_PINNED_BLOBS,
    MRMP_SOURCE_REVISION,
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
    build_mrmp_evidence_references,
)


def raw_json(payload):
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def git_blob_sha1(raw_content):
    raw = raw_content.encode("utf-8")
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def dialogue_payload(dialogue_id, utterances, participants, relationship):
    return {
        "dialogue_id": dialogue_id,
        "dialogue_type": "Family",
        "interlocutors": participants,
        "relationship": relationship,
        "utterances": utterances,
    }


def make_bundle(nonreciprocal=False):
    b10501_payload = dialogue_payload("B10501", [
        {"utterance_id": 9, "interlocutor_id": "えのき",
         "text": "ニュースで言ってました", "mention_to": []},
        {"utterance_id": 13, "interlocutor_id": "りんご",
         "text": "春一番なのに今日は寒くなってしまって", "mention_to": []},
    ], ["りんご", "えのき", "てばさき"], ["えのき", "てばさき"])
    b10901_payload = dialogue_payload("B10901", [
        {"utterance_id": 9, "interlocutor_id": "てばさき",
         "text": "父には叩きつける予定です", "mention_to": []},
        {"utterance_id": 13, "interlocutor_id": "えのき",
         "text": "お父さんかわいそう・・・", "mention_to": []},
    ], ["ポテト", "てばさき", "えのき"], ["てばさき", "えのき"])
    b10501_raw = raw_json(b10501_payload)
    b10901_raw = raw_json(b10901_payload)

    enoki_pair_id = "りんご" if nonreciprocal else "てばさき"
    interlocutors_payload = {
        "えのき": {
            "interlocutor_id": "えのき",
            "pair_information": {
                "pair_flag": True,
                "relationship": [
                    "Someone known for years", "Frequent acquaintance",
                    "Someone engaged in joint activities",
                ],
                "relationship_detail": "同居の母と娘",
                "pair_interlocutor_id": enoki_pair_id,
            },
        },
        "てばさき": {
            "interlocutor_id": "てばさき",
            "pair_information": {
                "pair_flag": True,
                "relationship": ["Someone known for years"],
                "relationship_detail": "産みと育ての母",
                "pair_interlocutor_id": "えのき",
            },
        },
    }
    interlocutors_raw = raw_json(interlocutors_payload)
    license_raw = (
        "Attribution-ShareAlike 4.0 International\n"
        "Creative Commons public license text fixture for adapter validation.\n"
    )

    pinned_overrides = {
        f"{MRMP_DIALOGUE_ROOT}/B10501.json": git_blob_sha1(b10501_raw),
        f"{MRMP_DIALOGUE_ROOT}/B10901.json": git_blob_sha1(b10901_raw),
        MRMP_INTERLOCUTORS_PATH: git_blob_sha1(interlocutors_raw),
        MRMP_LICENSE_PATH: git_blob_sha1(license_raw),
    }
    with patch.dict(MRMP_PINNED_BLOBS, pinned_overrides):
        b10501 = MRMPDialogueRecord.from_raw_content(
            raw_content=b10501_raw,
            source_revision=MRMP_SOURCE_REVISION,
            source_path=f"{MRMP_DIALOGUE_ROOT}/B10501.json",
        )
        b10901 = MRMPDialogueRecord.from_raw_content(
            raw_content=b10901_raw,
            source_revision=MRMP_SOURCE_REVISION,
            source_path=f"{MRMP_DIALOGUE_ROOT}/B10901.json",
        )
        enoki = MRMPInterlocutorRecord.from_raw_content(
            raw_content=interlocutors_raw,
            interlocutor_id="えのき",
            source_revision=MRMP_SOURCE_REVISION,
        )
        teb = MRMPInterlocutorRecord.from_raw_content(
            raw_content=interlocutors_raw,
            interlocutor_id="てばさき",
            source_revision=MRMP_SOURCE_REVISION,
        )
        license_evidence = MRMPLicenseEvidence.from_raw_content(
            raw_content=license_raw,
            source_revision=MRMP_SOURCE_REVISION,
        )
    return MRMPSourceBundle(
        dialogues=(b10501, b10901),
        interlocutors=(enoki, teb),
        license_evidence=license_evidence,
    )


class MRMPAdapterTests(unittest.TestCase):
    def test_git_blob_sha1_uses_git_object_framing(self):
        from research.ecp_mc.linguistic_research.mrmp_adapter import _git_blob_sha1
        self.assertEqual(_git_blob_sha1("hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_converts_real_mrmp_selected_records_into_evidence_references(self):
        bundle = make_bundle()
        evidence = build_mrmp_evidence_references(bundle)
        self.assertEqual(len(evidence), 6)
        by_id = {item.evidence_ref_id: item for item in evidence}
        father = by_id["MRMP:B10901:UTT:0009"]
        dad = by_id["MRMP:B10901:UTT:0013"]
        self.assertEqual(father.excerpt_text, "父には叩きつける予定です")
        self.assertEqual(dad.excerpt_text, "お父さんかわいそう・・・")
        self.assertEqual(father.source_revision, f"git:{MRMP_SOURCE_REVISION}")
        self.assertEqual(father.rights_basis, "CC BY-SA 4.0")
        self.assertEqual(father.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertEqual(json.loads(father.locator_json)["utterance_id"], 9)
        provenance = json.loads(father.provenance_json)
        self.assertEqual(
            provenance["source_artifact_git_blob_sha1"],
            bundle.dialogues[1].source_git_blob_sha1,
        )
        self.assertTrue(provenance["source_artifact_raw_bytes_verified"])

    def test_preserves_b10501_control_dialogue_without_claiming_continuity(self):
        evidence = build_mrmp_evidence_references(make_bundle())
        by_id = {item.evidence_ref_id: item for item in evidence}
        self.assertEqual(by_id["MRMP:B10501:UTT:0009"].excerpt_text, "ニュースで言ってました")
        self.assertEqual(
            by_id["MRMP:B10501:UTT:0013"].excerpt_text,
            "春一番なのに今日は寒くなってしまって",
        )

    def test_converts_reciprocal_pair_metadata_as_separate_evidence(self):
        evidence = build_mrmp_evidence_references(make_bundle())
        by_id = {item.evidence_ref_id: item for item in evidence}
        mother = by_id["MRMP:INTERLOCUTOR:えのき:PAIR"]
        daughter = by_id["MRMP:INTERLOCUTOR:てばさき:PAIR"]
        self.assertEqual(mother.excerpt_text, "同居の母と娘")
        self.assertEqual(daughter.excerpt_text, "産みと育ての母")
        self.assertEqual(mother.evidence_kind, "SPEAKER_RELATIONSHIP_METADATA")
        self.assertIn("does not by itself", json.loads(mother.extensions_json)["interpretation_limit"])

    def test_content_hash_is_sha256_of_exact_utf8_excerpt(self):
        evidence = build_mrmp_evidence_references(make_bundle())
        item = next(value for value in evidence if value.evidence_ref_id == "MRMP:B10901:UTT:0009")
        expected = hashlib.sha256("父には叩きつける予定です".encode("utf-8")).hexdigest()
        self.assertEqual(item.content_sha256, expected)

    def test_rejects_source_revision_drift(self):
        source = make_bundle().dialogues[0]
        with self.assertRaises(ValueError):
            MRMPDialogueRecord(
                dialogue_id=source.dialogue_id,
                source_revision="git:other",
                source_path=source.source_path,
                source_git_blob_sha1=source.source_git_blob_sha1,
                payload_json=source.payload_json,
            )

    def test_rejects_git_blob_identity_drift(self):
        source = make_bundle().dialogues[0]
        with self.assertRaises(ValueError):
            MRMPDialogueRecord(
                dialogue_id=source.dialogue_id,
                source_revision=source.source_revision,
                source_path=source.source_path,
                source_git_blob_sha1="0" * 40,
                payload_json=source.payload_json,
            )

    def test_rejects_raw_artifact_bytes_that_do_not_match_pinned_git_blob(self):
        source = make_bundle().dialogues[0]
        payload = json.loads(source.payload_json)
        payload["utterances"][0]["text"] = "改変されたテキスト"
        tampered_raw = raw_json(payload)
        with self.assertRaises(ValueError):
            MRMPDialogueRecord.from_raw_content(
                raw_content=tampered_raw,
                source_revision=source.source_revision,
                source_path=source.source_path,
            )

    def test_rejects_payload_only_records_without_raw_artifact_verification(self):
        source = make_bundle().dialogues[0]
        with patch.dict(MRMP_PINNED_BLOBS, {
            source.source_path: source.source_git_blob_sha1,
        }):
            payload_only = MRMPDialogueRecord.from_payload(
                payload=json.loads(source.payload_json),
                source_revision=source.source_revision,
                source_path=source.source_path,
                source_git_blob_sha1=source.source_git_blob_sha1,
            )
        bundle = make_bundle()
        with self.assertRaises(ValueError):
            MRMPSourceBundle(
                dialogues=(payload_only, bundle.dialogues[1]),
                interlocutors=bundle.interlocutors,
                license_evidence=bundle.license_evidence,
            )

    def test_rejects_locator_path_mismatch(self):
        source = make_bundle().dialogues[0]
        with self.assertRaises(ValueError):
            MRMPDialogueRecord(
                dialogue_id=source.dialogue_id,
                source_revision=source.source_revision,
                source_path=f"{MRMP_DIALOGUE_ROOT}/B10901.json",
                source_git_blob_sha1=source.source_git_blob_sha1,
                payload_json=source.payload_json,
            )

    def test_rejects_license_mismatch(self):
        with self.assertRaises(ValueError):
            MRMPLicenseEvidence(
                identifier="CC BY-ND 4.0",
                url=MRMP_LICENSE_URL,
                source_revision=MRMP_SOURCE_REVISION,
                source_path=MRMP_LICENSE_PATH,
                source_git_blob_sha1=MRMP_PINNED_BLOBS[MRMP_LICENSE_PATH],
            )
        with self.assertRaises(ValueError):
            MRMPLicenseEvidence(
                identifier=MRMP_LICENSE_IDENTIFIER,
                url="https://example.com/license",
                source_revision=MRMP_SOURCE_REVISION,
                source_path=MRMP_LICENSE_PATH,
                source_git_blob_sha1=MRMP_PINNED_BLOBS[MRMP_LICENSE_PATH],
            )

    def test_rejects_license_artifact_without_expected_marker(self):
        raw_license = "not a Creative Commons license"
        with patch.dict(MRMP_PINNED_BLOBS, {
            MRMP_LICENSE_PATH: git_blob_sha1(raw_license),
        }):
            with self.assertRaises(ValueError):
                MRMPLicenseEvidence.from_raw_content(
                    raw_content=raw_license,
                    source_revision=MRMP_SOURCE_REVISION,
                )

    def test_rejects_nonparticipant_speaker_and_missing_utterance(self):
        bundle = make_bundle()
        source = bundle.dialogues[1]
        payload = json.loads(source.payload_json)
        payload["utterances"][0]["interlocutor_id"] = "not-a-participant"
        raw = raw_json(payload)
        path = source.source_path
        with patch.dict(MRMP_PINNED_BLOBS, {path: git_blob_sha1(raw)}):
            changed = MRMPDialogueRecord.from_raw_content(
                raw_content=raw,
                source_revision=source.source_revision,
                source_path=path,
            )
        changed_bundle = MRMPSourceBundle(
            dialogues=(bundle.dialogues[0], changed),
            interlocutors=bundle.interlocutors,
            license_evidence=bundle.license_evidence,
        )
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(changed_bundle)
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(
                bundle,
                utterance_ids_by_dialogue={"B10901": (9, 99)},
            )

    def test_rejects_unknown_dialogue_and_duplicate_selection_ids(self):
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(
                make_bundle(),
                utterance_ids_by_dialogue={"B99999": (1,)},
            )
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(
                make_bundle(),
                utterance_ids_by_dialogue={"B10901": (9, 9)},
            )

    def test_rejects_nonreciprocal_speaker_pair_metadata(self):
        with self.assertRaises(ValueError):
            make_bundle(nonreciprocal=True)


if __name__ == "__main__":
    unittest.main()
