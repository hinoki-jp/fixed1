"""MRMP adapter for converting pinned corpus records into EvidenceReference values.

The adapter consumes parsed records selected by an upstream loader. It does not
perform network access or mutate the source-neutral Linguistic Research models.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from .models import EvidenceReference
from .mrmp_manifest import MRMP_PINNED_DIALOGUE_BLOBS
from .validation import canonical_json_object, require_non_empty_string

MRMP_REPOSITORY = "https://github.com/nu-dialogue/multi-relational-multi-party-chat-corpus"
MRMP_SOURCE_REVISION = "e6e39cb896df88781c7a2e0451226a527c5f1e2e"
MRMP_CORPUS_VERSION = "1.0.0"
MRMP_LICENSE_IDENTIFIER = "CC BY-SA 4.0"
MRMP_LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
MRMP_LICENSE_PATH = "LICENSE"
MRMP_DIALOGUE_BASE = "multi_relational_multi_party_chat_corpus/dialogues"
# Keep the original Family root as a compatibility constant for existing callers.
MRMP_DIALOGUE_ROOT = f"{MRMP_DIALOGUE_BASE}/B_family"
MRMP_FIRST_TIME_DIALOGUE_ROOT = f"{MRMP_DIALOGUE_BASE}/A_first_time"
MRMP_INTERLOCUTORS_PATH = "multi_relational_multi_party_chat_corpus/interlocutors.json"

# All 960 dialogue blobs are pinned to the exact upstream Git tree. Shared
# corpus artifacts are pinned alongside the generated dialogue manifest.
MRMP_PINNED_BLOBS = {
    **MRMP_PINNED_DIALOGUE_BLOBS,
    "README.md": "e198a2938bab1276b43c60add71c1c09a70c00e5",
    "VERSION": "3eefcb9dd5b38e2c1dc061052455dd97bcd51e6c",
    MRMP_INTERLOCUTORS_PATH: "1f0e8e8425f995192e2150f8aa5686629c19fbb5",
    MRMP_LICENSE_PATH: "7d4f96c54aa155a17387e64501c50b6a0469932c",
}
if len(MRMP_PINNED_DIALOGUE_BLOBS) != 960:
    raise RuntimeError("MRMP pinned dialogue manifest must contain exactly 960 source files.")


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _git_blob_sha1(raw_content: str) -> str:
    raw = raw_content.encode("utf-8")
    framed = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    return hashlib.sha1(framed).hexdigest()


def _require_pinned_source(
    source_revision: str, source_path: str, source_git_blob_sha1: str
) -> None:
    if source_revision != MRMP_SOURCE_REVISION:
        raise ValueError("MRMP source revision does not match the pinned upstream commit")
    expected = MRMP_PINNED_BLOBS.get(source_path)
    if expected is None:
        raise ValueError(f"MRMP source path is not in the approved pinned manifest: {source_path}")
    if source_git_blob_sha1 != expected:
        raise ValueError(f"MRMP Git blob identity does not match the pinned manifest: {source_path}")


@dataclass(frozen=True, slots=True)
class MRMPDialogueRecord:
    dialogue_id: str
    source_revision: str
    source_path: str
    source_git_blob_sha1: str
    payload_json: str
    raw_artifact_verified: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        for field in ("dialogue_id", "source_revision", "source_path", "source_git_blob_sha1"):
            require_non_empty_string(getattr(self, field), field)
        payload = json.loads(self.payload_json)
        if not isinstance(payload, dict) or canonical_json_object(payload) != self.payload_json:
            raise ValueError("MRMP dialogue payload must be a canonical JSON object")
        if payload.get("dialogue_id") != self.dialogue_id:
            raise ValueError("MRMP dialogue payload ID does not match its record identity")
        if self.dialogue_id.startswith("A"):
            expected_path = f"{MRMP_FIRST_TIME_DIALOGUE_ROOT}/{self.dialogue_id}.json"
        elif self.dialogue_id.startswith("B"):
            expected_path = f"{MRMP_DIALOGUE_ROOT}/{self.dialogue_id}.json"
        else:
            raise ValueError("MRMP dialogue_id must identify a supported corpus group")
        if self.source_path != expected_path:
            raise ValueError("MRMP dialogue locator path does not match dialogue_id and corpus group")
        _require_pinned_source(self.source_revision, self.source_path, self.source_git_blob_sha1)

    @classmethod
    def from_raw_content(
        cls, *, raw_content: str, source_revision: str, source_path: str,
    ) -> "MRMPDialogueRecord":
        if not isinstance(raw_content, str) or not raw_content:
            raise ValueError("MRMP dialogue raw_content must be non-empty UTF-8 text")
        source_git_blob_sha1 = _git_blob_sha1(raw_content)
        _require_pinned_source(source_revision, source_path, source_git_blob_sha1)
        try:
            payload = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            raise ValueError("MRMP dialogue raw_content must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("MRMP dialogue raw_content must contain a JSON object")
        record = cls(
            dialogue_id=payload.get("dialogue_id", ""),
            source_revision=source_revision,
            source_path=source_path,
            source_git_blob_sha1=source_git_blob_sha1,
            payload_json=canonical_json_object(payload),
        )
        object.__setattr__(record, "raw_artifact_verified", True)
        return record

    @classmethod
    def from_payload(
        cls, *, payload: dict[str, Any], source_revision: str,
        source_path: str, source_git_blob_sha1: str,
    ) -> "MRMPDialogueRecord":
        if not isinstance(payload, dict):
            raise ValueError("MRMP dialogue payload must be a JSON object")
        return cls(
            dialogue_id=payload.get("dialogue_id", ""),
            source_revision=source_revision,
            source_path=source_path,
            source_git_blob_sha1=source_git_blob_sha1,
            payload_json=canonical_json_object(payload),
        )


@dataclass(frozen=True, slots=True)
class MRMPInterlocutorRecord:
    interlocutor_id: str
    source_revision: str
    source_path: str
    source_git_blob_sha1: str
    payload_json: str
    raw_artifact_verified: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        for field in ("interlocutor_id", "source_revision", "source_path", "source_git_blob_sha1"):
            require_non_empty_string(getattr(self, field), field)
        payload = json.loads(self.payload_json)
        if not isinstance(payload, dict) or canonical_json_object(payload) != self.payload_json:
            raise ValueError("MRMP interlocutor payload must be a canonical JSON object")
        if payload.get("interlocutor_id") != self.interlocutor_id:
            raise ValueError("MRMP interlocutor payload ID does not match its record identity")
        if self.source_path != MRMP_INTERLOCUTORS_PATH:
            raise ValueError("MRMP interlocutor locator must point to interlocutors.json")
        _require_pinned_source(self.source_revision, self.source_path, self.source_git_blob_sha1)

    @classmethod
    def from_raw_content(
        cls, *, raw_content: str, interlocutor_id: str,
        source_revision: str, source_path: str = MRMP_INTERLOCUTORS_PATH,
    ) -> "MRMPInterlocutorRecord":
        if not isinstance(raw_content, str) or not raw_content:
            raise ValueError("MRMP interlocutors raw_content must be non-empty UTF-8 text")
        source_git_blob_sha1 = _git_blob_sha1(raw_content)
        _require_pinned_source(source_revision, source_path, source_git_blob_sha1)
        try:
            source_data = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            raise ValueError("MRMP interlocutors raw_content must be valid JSON") from exc
        if not isinstance(source_data, dict) or interlocutor_id not in source_data:
            raise ValueError(f"MRMP interlocutor record is missing: {interlocutor_id}")
        payload = source_data[interlocutor_id]
        if not isinstance(payload, dict):
            raise ValueError("MRMP interlocutor record must be a JSON object")
        record = cls(
            interlocutor_id=interlocutor_id,
            source_revision=source_revision,
            source_path=source_path,
            source_git_blob_sha1=source_git_blob_sha1,
            payload_json=canonical_json_object(payload),
        )
        object.__setattr__(record, "raw_artifact_verified", True)
        return record

    @classmethod
    def from_payload(
        cls, *, interlocutor_id: str, payload: dict[str, Any],
        source_revision: str, source_path: str, source_git_blob_sha1: str,
    ) -> "MRMPInterlocutorRecord":
        if not isinstance(payload, dict):
            raise ValueError("MRMP interlocutor payload must be a JSON object")
        return cls(
            interlocutor_id=interlocutor_id,
            source_revision=source_revision,
            source_path=source_path,
            source_git_blob_sha1=source_git_blob_sha1,
            payload_json=canonical_json_object(payload),
        )


@dataclass(frozen=True, slots=True)
class MRMPLicenseEvidence:
    identifier: str
    url: str
    source_revision: str
    source_path: str
    source_git_blob_sha1: str
    raw_artifact_verified: bool = field(default=False, init=False)

    @classmethod
    def from_raw_content(
        cls, *, raw_content: str, source_revision: str,
        source_path: str = MRMP_LICENSE_PATH,
    ) -> "MRMPLicenseEvidence":
        if not isinstance(raw_content, str) or not raw_content:
            raise ValueError("MRMP LICENSE raw_content must be non-empty UTF-8 text")
        source_git_blob_sha1 = _git_blob_sha1(raw_content)
        _require_pinned_source(source_revision, source_path, source_git_blob_sha1)
        if "Attribution-ShareAlike 4.0 International" not in raw_content:
            raise ValueError("MRMP LICENSE artifact does not contain the expected CC BY-SA 4.0 license marker")
        evidence = cls(
            identifier=MRMP_LICENSE_IDENTIFIER,
            url=MRMP_LICENSE_URL,
            source_revision=source_revision,
            source_path=source_path,
            source_git_blob_sha1=source_git_blob_sha1,
        )
        object.__setattr__(evidence, "raw_artifact_verified", True)
        return evidence

    def __post_init__(self) -> None:
        for field in ("identifier", "url", "source_revision", "source_path", "source_git_blob_sha1"):
            require_non_empty_string(getattr(self, field), field)
        if self.identifier != MRMP_LICENSE_IDENTIFIER:
            raise ValueError("MRMP license identifier must be CC BY-SA 4.0")
        if self.url != MRMP_LICENSE_URL:
            raise ValueError("MRMP license URL does not match the official CC BY-SA 4.0 URL")
        if self.source_path != MRMP_LICENSE_PATH:
            raise ValueError("MRMP license evidence must point to the upstream LICENSE file")
        _require_pinned_source(self.source_revision, self.source_path, self.source_git_blob_sha1)


@dataclass(frozen=True, slots=True)
class MRMPSourceBundle:
    dialogues: tuple[MRMPDialogueRecord, ...]
    interlocutors: tuple[MRMPInterlocutorRecord, ...]
    license_evidence: MRMPLicenseEvidence
    source_revision: str = MRMP_SOURCE_REVISION
    corpus_version: str = MRMP_CORPUS_VERSION

    def __post_init__(self) -> None:
        if not isinstance(self.dialogues, tuple) or not self.dialogues:
            raise ValueError("MRMPSourceBundle requires a non-empty dialogue tuple")
        if not isinstance(self.interlocutors, tuple):
            raise ValueError("MRMPSourceBundle interlocutors must be a tuple")
        if any(not isinstance(item, MRMPDialogueRecord) for item in self.dialogues):
            raise ValueError("MRMPSourceBundle dialogues contain an invalid record")
        if any(not isinstance(item, MRMPInterlocutorRecord) for item in self.interlocutors):
            raise ValueError("MRMPSourceBundle interlocutors contain an invalid record")
        if not isinstance(self.license_evidence, MRMPLicenseEvidence):
            raise ValueError("MRMPSourceBundle requires validated license evidence")
        if not self.license_evidence.raw_artifact_verified:
            raise ValueError("MRMP LICENSE must be verified from its raw upstream artifact bytes")
        if any(not item.raw_artifact_verified for item in self.dialogues):
            raise ValueError("MRMP dialogues must be verified from raw upstream artifact bytes")
        if any(not item.raw_artifact_verified for item in self.interlocutors):
            raise ValueError("MRMP interlocutor metadata must be verified from raw upstream artifact bytes")
        if self.source_revision != MRMP_SOURCE_REVISION:
            raise ValueError("MRMPSourceBundle source revision is not pinned")
        if self.corpus_version != MRMP_CORPUS_VERSION:
            raise ValueError("MRMPSourceBundle corpus version is not the pinned version")
        dialogue_ids = [item.dialogue_id for item in self.dialogues]
        speaker_ids = [item.interlocutor_id for item in self.interlocutors]
        if len(dialogue_ids) != len(set(dialogue_ids)):
            raise ValueError("MRMPSourceBundle contains duplicate dialogue records")
        if len(speaker_ids) != len(set(speaker_ids)):
            raise ValueError("MRMPSourceBundle contains duplicate interlocutor records")
        speakers_by_id = {item.interlocutor_id: item for item in self.interlocutors}
        for item in self.interlocutors:
            pair = json.loads(item.payload_json).get("pair_information", {})
            pair_id = pair.get("pair_interlocutor_id") if isinstance(pair, dict) else None
            if pair_id in speakers_by_id:
                reciprocal = json.loads(speakers_by_id[pair_id].payload_json).get("pair_information", {})
                if not isinstance(reciprocal, dict) or reciprocal.get("pair_interlocutor_id") != item.interlocutor_id:
                    raise ValueError("MRMP pair_information is not reciprocal across supplied records")


def _provenance(
    *, source_path: str, source_git_blob_sha1: str, source_record: str,
    locator: dict[str, Any],
) -> str:
    return canonical_json_object({
        "corpus": "Multi-Relational Multi-Party Chat Corpus",
        "corpus_abbreviation": "MRMP",
        "corpus_version": MRMP_CORPUS_VERSION,
        "repository": MRMP_REPOSITORY,
        "source_revision": f"git:{MRMP_SOURCE_REVISION}",
        "source_artifact_path": source_path,
        "source_artifact_git_blob_sha1": source_git_blob_sha1,
        "source_record": source_record,
        "source_locator": locator,
        "license": {
            "identifier": MRMP_LICENSE_IDENTIFIER,
            "url": MRMP_LICENSE_URL,
            "evidence_path": MRMP_LICENSE_PATH,
            "evidence_git_blob_sha1": MRMP_PINNED_BLOBS[MRMP_LICENSE_PATH],
        },
        "attribution": (
            "Tsuda, Taro; Yamashita, Sanae; Inoue, Koji; Kawahara, Tatsuya; "
            "Higashinaka, Ryuichiro (2025). Constructing a Multi-Party "
            "Conversational Corpus Focusing on Interlocutor Relationships. "
            "Proceedings of the 29th Workshop on the Semantics and Pragmatics of Dialogue, 193-202."
        ),
        "usage_scope": "INTERNAL_RESEARCH_ONLY",
        "source_identity_check": "PINNED_COMMIT_AND_GIT_BLOB_SHA1_RECOMPUTED_FROM_RAW_BYTES",
        "source_artifact_raw_bytes_verified": True,
    })


def build_mrmp_evidence_references(
    bundle: MRMPSourceBundle,
    *,
    utterance_ids_by_dialogue: dict[str, tuple[int, ...]] | None = None,
    include_interlocutor_relationships: bool = True,
) -> tuple[EvidenceReference, ...]:
    """Convert pinned MRMP utterances and pair metadata into immutable evidence.

    Dialogue records may contain the complete upstream utterance list or a
    selected subset. Every selected utterance retains its original utterance_id
    in the locator. No speaker identity or utterance referent is inferred.
    """
    if not isinstance(bundle, MRMPSourceBundle):
        raise ValueError("bundle must be an MRMPSourceBundle")
    if utterance_ids_by_dialogue is not None and not isinstance(utterance_ids_by_dialogue, dict):
        raise ValueError("utterance_ids_by_dialogue must be a mapping")
    known_dialogue_ids = {item.dialogue_id for item in bundle.dialogues}
    if utterance_ids_by_dialogue is not None:
        unknown_dialogues = set(utterance_ids_by_dialogue) - known_dialogue_ids
        if unknown_dialogues:
            raise ValueError(f"utterance selection references unknown dialogues: {sorted(unknown_dialogues)}")
        for dialogue_id, selected in utterance_ids_by_dialogue.items():
            if not isinstance(selected, tuple) or any(
                isinstance(value, bool) or not isinstance(value, int) or value < 0
                for value in selected
            ):
                raise ValueError(f"utterance selection for {dialogue_id} must be a tuple of non-negative integers")
            if len(selected) != len(set(selected)):
                raise ValueError(f"utterance selection for {dialogue_id} contains duplicates")

    results: list[EvidenceReference] = []
    for dialogue in bundle.dialogues:
        payload = json.loads(dialogue.payload_json)
        participants = payload.get("interlocutors")
        utterances = payload.get("utterances")
        if not isinstance(participants, list) or not participants:
            raise ValueError(f"{dialogue.dialogue_id} must declare its participants")
        if not isinstance(utterances, list) or not utterances:
            raise ValueError(f"{dialogue.dialogue_id} must contain utterances")
        if any(not isinstance(item, str) or not item.strip() for item in participants):
            raise ValueError(f"{dialogue.dialogue_id} contains an invalid participant ID")
        if len(participants) != len(set(participants)):
            raise ValueError(f"{dialogue.dialogue_id} contains duplicate participants")
        selected_ids = (
            set(utterance_ids_by_dialogue[dialogue.dialogue_id])
            if utterance_ids_by_dialogue and dialogue.dialogue_id in utterance_ids_by_dialogue
            else None
        )
        seen_ids: set[int] = set()
        for utterance in utterances:
            if not isinstance(utterance, dict):
                raise ValueError("MRMP utterances must be JSON objects")
            utterance_id = utterance.get("utterance_id")
            if isinstance(utterance_id, bool) or not isinstance(utterance_id, int) or utterance_id < 0:
                raise ValueError("MRMP utterance_id must be a non-negative integer")
            if utterance_id in seen_ids:
                raise ValueError("MRMP dialogue contains duplicate utterance_id values")
            seen_ids.add(utterance_id)
            speaker_id = utterance.get("interlocutor_id")
            text = utterance.get("text")
            mention_to = utterance.get("mention_to", [])
            if speaker_id not in participants:
                raise ValueError("MRMP utterance speaker is not a dialogue participant")
            require_non_empty_string(text, "utterance.text")
            if not isinstance(mention_to, list) or any(item not in participants for item in mention_to):
                raise ValueError("MRMP mention_to must contain only dialogue participant IDs")
            if selected_ids is not None and utterance_id not in selected_ids:
                continue
            locator = {
                "repository_path": dialogue.source_path,
                "dialogue_id": dialogue.dialogue_id,
                "utterance_id": utterance_id,
                "speaker_id": speaker_id,
                "mention_to": mention_to,
            }
            results.append(EvidenceReference(
                evidence_ref_id=f"MRMP:{dialogue.dialogue_id}:UTT:{utterance_id:04d}",
                revision=1,
                source_id=f"MRMP:{dialogue.dialogue_id}",
                source_type="CORPUS_DIALOGUE",
                source_revision=f"git:{MRMP_SOURCE_REVISION}",
                evidence_kind="UTTERANCE",
                locator_scheme="MRMP_DIALOGUE_UTTERANCE",
                locator_json=canonical_json_object(locator),
                content_sha256=_sha256_text(text),
                provenance_json=_provenance(
                    source_path=dialogue.source_path,
                    source_git_blob_sha1=dialogue.source_git_blob_sha1,
                    source_record=f"dialogue:{dialogue.dialogue_id}",
                    locator=locator,
                ),
                excerpt_text=text,
                language="ja",
                media_type="text/plain",
                rights_basis=MRMP_LICENSE_IDENTIFIER,
                usage_scope="INTERNAL_RESEARCH_ONLY",
                extensions_json=canonical_json_object({
                    "corpus_dialogue_type": payload.get("dialogue_type"),
                    "relationship_participants": payload.get("relationship", []),
                    "attribution_required_if_shared": True,
                    "share_alike_required_if_adapted_material_is_shared": True,
                }),
            ))
        if selected_ids is not None and not selected_ids.issubset(seen_ids):
            missing = sorted(selected_ids - seen_ids)
            raise ValueError(f"{dialogue.dialogue_id} does not contain requested utterance IDs: {missing}")

    if include_interlocutor_relationships:
        for speaker in bundle.interlocutors:
            payload = json.loads(speaker.payload_json)
            pair = payload.get("pair_information")
            if not isinstance(pair, dict):
                raise ValueError(f"{speaker.interlocutor_id} has no valid pair_information object")
            if pair.get("pair_flag") is False:
                # First-time speakers and non-paired participants are valid corpus
                # records; they simply contribute no pair-relationship evidence.
                continue
            if pair.get("pair_flag") is not True:
                raise ValueError(f"{speaker.interlocutor_id} has an invalid pair_flag")
            pair_id = pair.get("pair_interlocutor_id")
            detail = pair.get("relationship_detail")
            require_non_empty_string(pair_id, "pair_information.pair_interlocutor_id")
            require_non_empty_string(detail, "pair_information.relationship_detail")
            locator = {
                "repository_path": speaker.source_path,
                "record_key": speaker.interlocutor_id,
                "field_path": "pair_information.relationship_detail",
                "pair_interlocutor_id": pair_id,
            }
            results.append(EvidenceReference(
                evidence_ref_id=f"MRMP:INTERLOCUTOR:{speaker.interlocutor_id}:PAIR",
                revision=1,
                source_id=f"MRMP:INTERLOCUTOR:{speaker.interlocutor_id}",
                source_type="CORPUS_SPEAKER_METADATA",
                source_revision=f"git:{MRMP_SOURCE_REVISION}",
                evidence_kind="SPEAKER_RELATIONSHIP_METADATA",
                locator_scheme="MRMP_INTERLOCUTOR_PAIR",
                locator_json=canonical_json_object(locator),
                content_sha256=_sha256_text(detail),
                provenance_json=_provenance(
                    source_path=speaker.source_path,
                    source_git_blob_sha1=speaker.source_git_blob_sha1,
                    source_record=f"interlocutor:{speaker.interlocutor_id}",
                    locator=locator,
                ),
                excerpt_text=detail,
                language="ja",
                media_type="text/plain",
                rights_basis=MRMP_LICENSE_IDENTIFIER,
                usage_scope="INTERNAL_RESEARCH_ONLY",
                extensions_json=canonical_json_object({
                    "pair_interlocutor_id": pair_id,
                    "relationship_labels": pair.get("relationship", []),
                    "interpretation_limit": (
                        "This is corpus relationship metadata; it does not by itself "
                        "identify the referent of any utterance."
                    ),
                    "attribution_required_if_shared": True,
                    "share_alike_required_if_adapted_material_is_shared": True,
                }),
            ))
    return tuple(results)
