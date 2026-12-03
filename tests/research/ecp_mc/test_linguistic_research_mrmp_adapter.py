"""Unit tests for pinned MRMP-to-EvidenceReference conversion."""

import hashlib
import json
import unittest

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


def dialogue(dialogue_id, utterances, participants, relationship):
    payload = {
        "dialogue_id": dialogue_id,
        "dialogue_type": "Family",
        "interlocutors": participants,
        "relationship": relationship,
        "utterances": utterances,
    }
    return MRMPDialogueRecord.from_payload(
        payload=payload,
        source_revision=MRMP_SOURCE_REVISION,
        source_path=f"{MRMP_DIALOGUE_ROOT}/{dialogue_id}.json",
        source_git_blob_sha1=MRMP_PINNED_BLOBS[
            f"{MRMP_DIALOGUE_ROOT}/{dialogue_id}.json"
        ],
    )


def speaker(interlocutor_id, pair_id, detail, labels):
    payload = {
        "interlocutor_id": interlocutor_id,
        "pair_information": {
            "pair_flag": True,
            "relationship": labels,
            "relationship_detail": detail,
            "pair_interlocutor_id": pair_id,
        },
    }
    return MRMPInterlocutorRecord.from_payload(
        interlocutor_id=interlocutor_id,
        payload=payload,
        source_revision=MRMP_SOURCE_REVISION,
        source_path=MRMP_INTERLOCUTORS_PATH,
        source_git_blob_sha1=MRMP_PINNED_BLOBS[MRMP_INTERLOCUTORS_PATH],
    )


def make_bundle():
    b10501 = dialogue("B10501", [
        {"utterance_id": 9, "interlocutor_id": "えのき",
         "text": "ニュースで言ってました", "mention_to": []},
        {"utterance_id": 13, "interlocutor_id": "りんご",
         "text": "春一番なのに今日は寒くなってしまって", "mention_to": []},
    ], ["りんご", "えのき", "てばさき"], ["えのき", "てばさき"])
    b10901 = dialogue("B10901", [
        {"utterance_id": 9, "interlocutor_id": "てばさき",
         "text": "父には叩きつける予定です", "mention_to": []},
        {"utterance_id": 13, "interlocutor_id": "えのき",
         "text": "お父さんかわいそう・・・", "mention_to": []},
    ], ["ポテト", "てばさき", "えのき"], ["てばさき", "えのき"])
    license_evidence = MRMPLicenseEvidence(
        identifier=MRMP_LICENSE_IDENTIFIER,
        url=MRMP_LICENSE_URL,
        source_revision=MRMP_SOURCE_REVISION,
        source_path=MRMP_LICENSE_PATH,
        source_git_blob_sha1=MRMP_PINNED_BLOBS[MRMP_LICENSE_PATH],
    )
    return MRMPSourceBundle(
        dialogues=(b10501, b10901),
        interlocutors=(
            speaker("えのき", "てばさき", "同居の母と娘",
                   ["Someone known for years", "Frequent acquaintance",
                    "Someone engaged in joint activities"]),
            speaker("てばさき", "えのき", "産みと育ての母",
                   ["Someone known for years"]),
        ),
        license_evidence=license_evidence,
    )


class MRMPAdapterTests(unittest.TestCase):
    def test_converts_real_mrmp_selected_records_into_evidence_references(self):
        evidence = build_mrmp_evidence_references(make_bundle())
        self.assertEqual(len(evidence), 6)
        by_id = {item.evidence_ref_id: item for item in evidence}
        father = by_id["MRMP:B10901:UTT:0009"]
        dad = by_id["MRMP:B10901:UTT:0013"]
        self.assertEqual(father.excerpt_text, "父には叩きつける予定です")
        self.assertEqual(dad.excerpt_text, "お父さんかわいそう・・・")
        self.assertEqual(father.source_revision, f"git:{MRMP_SOURCE_REVISION}")
        self.assertEqual(father.rights_basis, "CC BY-SA 4.0")
        self.assertEqual(father.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertEqual(
            json.loads(father.locator_json)["utterance_id"], 9,
        )
        self.assertEqual(
            json.loads(father.provenance_json)["source_artifact_git_blob_sha1"],
            MRMP_PINNED_BLOBS[f"{MRMP_DIALOGUE_ROOT}/B10901.json"],
        )

    def test_preserves_b10501_control_dialogue_without_claiming_continuity(self):
        evidence = build_mrmp_evidence_references(make_bundle())
        by_id = {item.evidence_ref_id: item for item in evidence}
        self.assertEqual(
            by_id["MRMP:B10501:UTT:0009"].excerpt_text,
            "ニュースで言ってました",
        )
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

    def test_rejects_unknown_utterance_and_nonparticipant_speaker(self):
        source = make_bundle().dialogues[1]
        payload = json.loads(source.payload_json)
        payload["utterances"][0]["interlocutor_id"] = "not-a-participant"
        changed = MRMPDialogueRecord.from_payload(
            payload=payload,
            source_revision=source.source_revision,
            source_path=source.source_path,
            source_git_blob_sha1=source.source_git_blob_sha1,
        )
        bundle = make_bundle()
        changed_bundle = MRMPSourceBundle(
            dialogues=(bundle.dialogues[0], changed),
            interlocutors=bundle.interlocutors,
            license_evidence=bundle.license_evidence,
        )
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(changed_bundle)

    def test_rejects_requested_utterance_missing_from_source_record(self):
        with self.assertRaises(ValueError):
            build_mrmp_evidence_references(
                make_bundle(),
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
        bundle = make_bundle()
        bad_pair = speaker("えのき", "りんご", "同居の母と娘", ["Someone known for years"])
        with self.assertRaises(ValueError):
            MRMPSourceBundle(
                dialogues=bundle.dialogues,
                interlocutors=(
                    bad_pair,
                    speaker("てばさき", "えのき", "産みと育ての母", ["Someone known for years"]),
                ),
                license_evidence=bundle.license_evidence,
            )


if __name__ == "__main__":
    unittest.main()
