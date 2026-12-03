"""E4.1 MRMP dialogue-level dispersion adapter.

Only complete, pinned MRMP dialogue strata are accepted. Matching counts are
provided by an upstream, versioned matcher; this module does not inspect,
store, or export Japanese utterance text. Dialogue identifiers are transformed
with a caller-held HMAC key before they enter E4 DispersionEvidence.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Literal, Mapping

from ..linguistic_evaluation import EvidenceRef
from ..linguistic_research.mrmp_adapter import (
    MRMP_DIALOGUE_ROOT,
    MRMP_FIRST_TIME_DIALOGUE_ROOT,
    MRMP_SOURCE_REVISION,
    MRMPDialogueRecord,
)
from ..linguistic_research.mrmp_manifest import MRMP_PINNED_DIALOGUE_BLOBS
from .naturalness_evidence import DispersionEvidence
from .naturalness_profiles import get_naturalness_profile

MRMPDialogueStratum = Literal["FIRST_TIME", "FAMILY"]
_STRATUM_ROOTS = {
    "FIRST_TIME": MRMP_FIRST_TIME_DIALOGUE_ROOT,
    "FAMILY": MRMP_DIALOGUE_ROOT,
}
_MIN_FINGERPRINT_KEY_BYTES = 32
_ADAPTER_VERSION = "mrmp-dialogue-dispersion-e4.1"


@dataclass(frozen=True, slots=True)
class MRMPDialogueDispersionResult:
    """Dispersion evidence plus its explicit corpus frame and rights metadata."""

    stratum: MRMPDialogueStratum
    source_revision: str
    matcher_method: str
    dialogue_count: int
    dialogues_with_hits: int
    total_hits: int
    evidence: DispersionEvidence
    rights_status: str

    def __post_init__(self) -> None:
        if self.stratum not in _STRATUM_ROOTS:
            raise ValueError("unsupported MRMP dialogue stratum")
        if self.source_revision != MRMP_SOURCE_REVISION:
            raise ValueError("result source revision is not the pinned MRMP revision")
        if not isinstance(self.matcher_method, str) or not self.matcher_method.strip():
            raise ValueError("matcher_method must be non-empty")
        if self.dialogue_count <= 0 or self.dialogues_with_hits <= 0 or self.total_hits <= 0:
            raise ValueError("dispersion result counts must be positive")
        if self.dialogues_with_hits > self.dialogue_count:
            raise ValueError("dialogues_with_hits cannot exceed dialogue_count")
        if not isinstance(self.evidence, DispersionEvidence):
            raise ValueError("evidence must be DispersionEvidence")
        if self.evidence.total_units != self.dialogue_count:
            raise ValueError("evidence frame size does not match dialogue_count")
        if self.evidence.units_with_hits != self.dialogues_with_hits:
            raise ValueError("evidence coverage does not match dialogues_with_hits")
        if sum(self.evidence.hit_counts_by_unit) != self.total_hits:
            raise ValueError("evidence hit total does not match total_hits")
        if not isinstance(self.rights_status, str) or not self.rights_status.strip():
            raise ValueError("rights_status must be non-empty")


def _canonical_json(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _stratum_for_path(path: str) -> MRMPDialogueStratum | None:
    for stratum, root in _STRATUM_ROOTS.items():
        if path.startswith(root + "/") and path.endswith(".json"):
            return stratum  # type: ignore[return-value]
    return None


def _hmac_dialogue_fingerprint(key: bytes, stratum: str, dialogue_id: str) -> str:
    message = f"ecp-mc|{_ADAPTER_VERSION}|MRMP|{stratum}|{dialogue_id}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def build_mrmp_dialogue_dispersion(
    *,
    dialogue_records: tuple[MRMPDialogueRecord, ...],
    stratum: MRMPDialogueStratum,
    match_counts_by_dialogue: Mapping[str, int],
    target_expression_ref: EvidenceRef,
    matcher_process_ref: EvidenceRef,
    matcher_method: str,
    fingerprint_key: bytes,
) -> MRMPDialogueDispersionResult:
    """Build dispersion evidence over the complete pinned frame of one stratum.

    Counts come from a documented upstream matcher. Every dialogue, including
    zero-hit dialogues, must be represented. The HMAC key is runtime-only.
    """
    if stratum not in _STRATUM_ROOTS:
        raise ValueError("stratum must be FIRST_TIME or FAMILY")
    if not isinstance(dialogue_records, tuple) or not dialogue_records:
        raise ValueError("dialogue_records must be a non-empty tuple")
    if any(not isinstance(item, MRMPDialogueRecord) for item in dialogue_records):
        raise ValueError("dialogue_records must contain MRMPDialogueRecord values")
    if any(not item.raw_artifact_verified for item in dialogue_records):
        raise ValueError("all dialogue records must be verified from pinned raw artifacts")
    if any(item.source_revision != MRMP_SOURCE_REVISION for item in dialogue_records):
        raise ValueError("dialogue records must use the pinned MRMP source revision")
    if not isinstance(fingerprint_key, bytes) or len(fingerprint_key) < _MIN_FINGERPRINT_KEY_BYTES:
        raise ValueError("fingerprint_key must be secret bytes of at least 32 bytes")
    if not isinstance(matcher_method, str) or not matcher_method.strip():
        raise ValueError("matcher_method must be non-empty")
    if not isinstance(target_expression_ref, EvidenceRef):
        raise ValueError("target_expression_ref must be EvidenceRef")
    if not isinstance(matcher_process_ref, EvidenceRef):
        raise ValueError("matcher_process_ref must be EvidenceRef")
    if not isinstance(match_counts_by_dialogue, Mapping):
        raise ValueError("match_counts_by_dialogue must be a mapping")

    for record in dialogue_records:
        if _stratum_for_path(record.source_path) != stratum:
            raise ValueError("dialogue_records mix or do not match the requested MRMP stratum")
    record_paths = [item.source_path for item in dialogue_records]
    if len(record_paths) != len(set(record_paths)):
        raise ValueError("dialogue_records contain duplicate source paths")

    root = _STRATUM_ROOTS[stratum]
    expected_manifest = {
        path: blob_sha for path, blob_sha in MRMP_PINNED_DIALOGUE_BLOBS.items()
        if path.startswith(root + "/") and path.endswith(".json")
    }
    supplied_manifest = {item.source_path: item.source_git_blob_sha1 for item in dialogue_records}
    if supplied_manifest != expected_manifest:
        missing = len(set(expected_manifest) - set(supplied_manifest))
        unexpected = len(set(supplied_manifest) - set(expected_manifest))
        mismatched = sum(
            supplied_manifest[path] != expected_manifest[path]
            for path in set(supplied_manifest) & set(expected_manifest)
        )
        raise ValueError(
            "dialogue_records must cover the complete pinned stratum "
            f"(missing={missing}, unexpected={unexpected}, blob_mismatch={mismatched})"
        )

    dialogue_ids = {item.dialogue_id for item in dialogue_records}
    supplied_ids = set(match_counts_by_dialogue)
    if supplied_ids != dialogue_ids:
        missing = len(dialogue_ids - supplied_ids)
        unexpected = len(supplied_ids - dialogue_ids)
        raise ValueError(
            "match_counts_by_dialogue must contain exactly one count for every "
            f"dialogue in the selected stratum (missing={missing}, unexpected={unexpected})"
        )

    ordered_records = sorted(dialogue_records, key=lambda item: item.source_path)
    fingerprints: list[str] = []
    counts: list[int] = []
    for record in ordered_records:
        count = match_counts_by_dialogue[record.dialogue_id]
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("dialogue match counts must be non-negative integers")
        fingerprints.append(_hmac_dialogue_fingerprint(fingerprint_key, stratum, record.dialogue_id))
        counts.append(count)

    total_hits = sum(counts)
    if total_hits == 0:
        raise ValueError("no target-expression hits in this stratum; dispersion is undefined")

    profile = get_naturalness_profile("NAT-CHAT-MRMP")
    frame_manifest_payload = [[path, expected_manifest[path]] for path in sorted(expected_manifest)]
    frame_manifest_sha256 = hashlib.sha256(
        _canonical_json(frame_manifest_payload).encode("utf-8")
    ).hexdigest()
    observation_payload = {
        "adapter_version": _ADAPTER_VERSION,
        "corpus": "MRMP",
        "source_revision": MRMP_SOURCE_REVISION,
        "stratum": stratum,
        "unit_type": "dialogue",
        "frame_size": len(ordered_records),
        "frame_manifest_sha256": frame_manifest_sha256,
        "matcher_method": matcher_method.strip(),
        "target_expression_ref": {
            "evidence_id": target_expression_ref.evidence_id,
            "revision": target_expression_ref.revision,
            "content_sha256": target_expression_ref.content_sha256,
        },
        "matcher_process_ref": {
            "evidence_id": matcher_process_ref.evidence_id,
            "revision": matcher_process_ref.revision,
            "content_sha256": matcher_process_ref.content_sha256,
        },
        "dialogue_fingerprints_and_counts": list(zip(fingerprints, counts)),
        "data_policy": "HMAC_DIALOGUE_IDS; COUNTS_ONLY; NO_SOURCE_TEXT_OR_RAW_DIALOGUE_IDS",
    }
    observation_json = _canonical_json(observation_payload)
    observation_sha256 = hashlib.sha256(observation_json.encode("utf-8")).hexdigest()
    observation_ref = EvidenceRef(
        evidence_id=f"MRMP:DISPERSION:{stratum}:{observation_sha256[:20]}",
        revision=1,
        content_sha256=observation_sha256,
    )

    dispersion = DispersionEvidence(
        profile_id=profile.profile_id,
        observation_refs=(
            profile.evidence_ref, target_expression_ref, matcher_process_ref, observation_ref,
        ),
        unit_type="dialogue",
        unit_fingerprints=tuple(fingerprints),
        hit_counts_by_unit=tuple(counts),
        frame_description=(
            f"All {len(ordered_records)} pinned MRMP {stratum.replace('_', '-').title()} "
            f"dialogues at {MRMP_SOURCE_REVISION}; zero-hit dialogues are included."
        ),
    )
    return MRMPDialogueDispersionResult(
        stratum=stratum,
        source_revision=MRMP_SOURCE_REVISION,
        matcher_method=matcher_method.strip(),
        dialogue_count=len(ordered_records),
        dialogues_with_hits=dispersion.units_with_hits,
        total_hits=total_hits,
        evidence=dispersion,
        rights_status=profile.rights_status,
    )
