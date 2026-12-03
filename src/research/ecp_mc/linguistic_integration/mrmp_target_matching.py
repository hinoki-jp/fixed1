"""E4.1.1 deterministic MRMP target-expression matching.

The matcher performs exact, case-sensitive surface-substring matching over the
pinned source utterance text. It does not tokenize, normalize, infer lemmas, or
judge linguistic quality. Raw dialogue/utterance IDs and Japanese text remain
in memory only; exported audit records contain HMAC pseudonyms, offsets, hashes,
counts, and pinned source provenance.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Literal, Mapping

from ..linguistic_evaluation import EvidenceRef
from ..linguistic_research.mrmp_adapter import (
    MRMP_DIALOGUE_ROOT,
    MRMP_FIRST_TIME_DIALOGUE_ROOT,
    MRMP_SOURCE_REVISION,
    MRMPDialogueRecord,
    _git_blob_sha1,
)
from ..linguistic_research.mrmp_manifest import MRMP_PINNED_DIALOGUE_BLOBS

MRMPDialogueStratum = Literal["FIRST_TIME", "FAMILY"]
_STRATUM_ROOTS = {
    "FIRST_TIME": MRMP_FIRST_TIME_DIALOGUE_ROOT,
    "FAMILY": MRMP_DIALOGUE_ROOT,
}
MATCHER_METHOD_ID = "MRMP_EXACT_SURFACE_SUBSTRING"
MATCHER_METHOD_VERSION = "1.0.0"
MATCHER_METHOD = f"{MATCHER_METHOD_ID}@{MATCHER_METHOD_VERSION}"
MATCHER_CONTRACT = {
    "method_id": MATCHER_METHOD_ID,
    "method_version": MATCHER_METHOD_VERSION,
    "matching": "exact_surface_substring",
    "case_sensitive": True,
    "unicode_normalization": "NONE",
    "tokenization": "NONE",
    "overlap_policy": "COUNT_OVERLAPPING_OCCURRENCES",
    "offset_unit": "PYTHON_UNICODE_CODE_POINTS",
    "count_unit": "OCCURRENCE_PER_UTTERANCE",
}
MIN_FINGERPRINT_KEY_BYTES = 32
_PIPELINE_VERSION = "mrmp-target-expression-matching-e4.1.1"


def _canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _stratum_for_path(path: str) -> MRMPDialogueStratum | None:
    for stratum, root in _STRATUM_ROOTS.items():
        if path.startswith(root + "/") and path.endswith(".json"):
            return stratum  # type: ignore[return-value]
    return None


def _fingerprint(key: bytes, stratum: str, unit_type: str, raw_id: str) -> str:
    message = (
        f"ecp-mc|{_PIPELINE_VERSION}|MRMP|{stratum}|{unit_type}|{raw_id}"
    ).encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


@dataclass(frozen=True, slots=True)
class MRMPTargetExpression:
    """Runtime-only target surface form plus a content-addressed evidence ref."""

    surface_form: str = field(repr=False)
    evidence_ref: EvidenceRef

    def __post_init__(self) -> None:
        if not isinstance(self.surface_form, str) or not self.surface_form:
            raise ValueError("target surface_form must be a non-empty string")
        if self.surface_form != self.surface_form.strip():
            raise ValueError("target surface_form must not have leading/trailing whitespace")
        if any(char in self.surface_form for char in "\r\n"):
            raise ValueError("target surface_form must be a single line")
        if not isinstance(self.evidence_ref, EvidenceRef):
            raise ValueError("target evidence_ref must be EvidenceRef")
        if self.evidence_ref.content_sha256 != _sha256_text(self.surface_form):
            raise ValueError("target evidence_ref hash does not match the exact surface form")

    @classmethod
    def from_surface_form(cls, surface_form: str) -> "MRMPTargetExpression":
        digest = _sha256_text(surface_form)
        return cls(
            surface_form=surface_form,
            evidence_ref=EvidenceRef(
                evidence_id=f"MRMP:TARGET:{digest[:20]}",
                revision=1,
                content_sha256=digest,
            ),
        )


@dataclass(frozen=True, slots=True)
class MRMPMatcherProcess:
    """Immutable and content-addressed declaration of the exact matching method."""

    evidence_ref: EvidenceRef

    def __post_init__(self) -> None:
        if not isinstance(self.evidence_ref, EvidenceRef):
            raise ValueError("matcher process evidence_ref must be EvidenceRef")
        expected = _sha256_text(_canonical_json(MATCHER_CONTRACT))
        if self.evidence_ref.content_sha256 != expected:
            raise ValueError("matcher process evidence hash does not match matcher contract")

    @classmethod
    def current(cls) -> "MRMPMatcherProcess":
        digest = _sha256_text(_canonical_json(MATCHER_CONTRACT))
        return cls(EvidenceRef(
            evidence_id=f"MRMP:MATCHER:{MATCHER_METHOD_ID}:{MATCHER_METHOD_VERSION}",
            revision=1,
            content_sha256=digest,
        ))


@dataclass(frozen=True, slots=True)
class MRMPMatchTrace:
    """One source-verifiable match; deliberately contains no raw source IDs/text."""

    stratum: MRMPDialogueStratum
    dialogue_fingerprint: str
    utterance_fingerprint: str
    source_artifact_git_blob_sha1: str
    utterance_text_sha256: str
    start_offset: int
    end_offset: int
    matched_surface_sha256: str

    def __post_init__(self) -> None:
        if self.stratum not in _STRATUM_ROOTS:
            raise ValueError("unsupported match trace stratum")
        for name in ("dialogue_fingerprint", "utterance_fingerprint"):
            value = getattr(self, name)
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError(f"{name} must be a lowercase HMAC-SHA256 fingerprint")
        if len(self.source_artifact_git_blob_sha1) != 40:
            raise ValueError("source artifact identity must be a Git blob SHA-1")
        for name in ("utterance_text_sha256", "matched_surface_sha256"):
            value = getattr(self, name)
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if isinstance(self.start_offset, bool) or not isinstance(self.start_offset, int) or self.start_offset < 0:
            raise ValueError("start_offset must be a non-negative integer")
        if isinstance(self.end_offset, bool) or not isinstance(self.end_offset, int) or self.end_offset <= self.start_offset:
            raise ValueError("end_offset must be greater than start_offset")

    def to_dict(self) -> dict[str, object]:
        return {
            "stratum": self.stratum,
            "dialogue_fingerprint": self.dialogue_fingerprint,
            "utterance_fingerprint": self.utterance_fingerprint,
            "source_artifact_git_blob_sha1": self.source_artifact_git_blob_sha1,
            "utterance_text_sha256": self.utterance_text_sha256,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "matched_surface_sha256": self.matched_surface_sha256,
        }


@dataclass(frozen=True, slots=True)
class MRMPStratumMatchResult:
    """Complete per-stratum result; raw-ID count map is in-memory only."""

    stratum: MRMPDialogueStratum
    source_revision: str
    matcher_method: str
    target_expression_ref: EvidenceRef
    matcher_process_ref: EvidenceRef
    dialogue_count: int
    utterances_scanned: int
    total_hits: int
    dialogues_with_hits: int
    counts_by_fingerprint: tuple[tuple[str, int], ...]
    match_traces: tuple[MRMPMatchTrace, ...]
    _counts_by_dialogue: Mapping[str, int] = field(repr=False, compare=False)
    audit_sha256: str

    def __post_init__(self) -> None:
        if self.stratum not in _STRATUM_ROOTS:
            raise ValueError("unsupported MRMP result stratum")
        if self.source_revision != MRMP_SOURCE_REVISION:
            raise ValueError("result source revision is not pinned")
        if self.matcher_method != MATCHER_METHOD:
            raise ValueError("unsupported matcher method/version")
        if self.dialogue_count <= 0 or self.utterances_scanned <= 0:
            raise ValueError("dialogue_count and utterances_scanned must be positive")
        if self.total_hits < 0 or self.dialogues_with_hits < 0:
            raise ValueError("hit counts must be non-negative")
        if self.dialogues_with_hits > self.dialogue_count:
            raise ValueError("dialogues_with_hits cannot exceed dialogue_count")
        if len(self.counts_by_fingerprint) != self.dialogue_count:
            raise ValueError("fingerprint counts must cover the complete dialogue frame")
        if len(self._counts_by_dialogue) != self.dialogue_count:
            raise ValueError("internal count map must cover the complete dialogue frame")
        if sum(count for _, count in self.counts_by_fingerprint) != self.total_hits:
            raise ValueError("fingerprint counts do not sum to total_hits")
        if sum(self._counts_by_dialogue.values()) != self.total_hits:
            raise ValueError("internal counts do not sum to total_hits")
        if sum(1 for _, count in self.counts_by_fingerprint if count > 0) != self.dialogues_with_hits:
            raise ValueError("dialogues_with_hits does not match fingerprint counts")
        if not isinstance(self.target_expression_ref, EvidenceRef) or not isinstance(self.matcher_process_ref, EvidenceRef):
            raise ValueError("target and matcher evidence references are required")
        if len(self.audit_sha256) != 64 or any(c not in "0123456789abcdef" for c in self.audit_sha256):
            raise ValueError("audit_sha256 must be lowercase SHA-256")

    @property
    def counts_by_dialogue(self) -> Mapping[str, int]:
        """Raw IDs for in-memory handoff to E4.1 only; never serialize this mapping."""
        return self._counts_by_dialogue

    def to_audit_dict(self) -> dict[str, object]:
        """Privacy-safe export: no target text, dialogue IDs, utterance IDs, or source paths."""
        return {
            "schema": _PIPELINE_VERSION,
            "corpus": "MRMP",
            "source_revision": f"git:{self.source_revision}",
            "stratum": self.stratum,
            "matcher": {
                **MATCHER_CONTRACT,
                "method": self.matcher_method,
                "process_evidence_ref": {
                    "evidence_id": self.matcher_process_ref.evidence_id,
                    "revision": self.matcher_process_ref.revision,
                    "content_sha256": self.matcher_process_ref.content_sha256,
                },
            },
            "target_expression_evidence_ref": {
                "evidence_id": self.target_expression_ref.evidence_id,
                "revision": self.target_expression_ref.revision,
                "content_sha256": self.target_expression_ref.content_sha256,
            },
            "frame": {
                "unit": "dialogue",
                "dialogue_count": self.dialogue_count,
                "utterances_scanned": self.utterances_scanned,
                "complete_pinned_frame": True,
                "zero_hit_dialogues_included": True,
            },
            "counts_by_dialogue_fingerprint": [
                {"dialogue_fingerprint": fingerprint, "occurrence_count": count}
                for fingerprint, count in self.counts_by_fingerprint
            ],
            "total_occurrences": self.total_hits,
            "dialogues_with_occurrences": self.dialogues_with_hits,
            "match_traces": [trace.to_dict() for trace in self.match_traces],
            "privacy_policy": (
                "NO_TARGET_TEXT; NO_UTTERANCE_TEXT; NO_RAW_DIALOGUE_IDS; "
                "NO_RAW_UTTERANCE_IDS; HMAC_PSEUDONYMS_ONLY"
            ),
            "audit_sha256": self.audit_sha256,
        }

    def to_audit_json(self) -> str:
        return _canonical_json(self.to_audit_dict())


def load_pinned_mrmp_dialogues(corpus_root: str | Path) -> tuple[MRMPDialogueRecord, ...]:
    """Load and raw-byte verify every dialogue file from a local pinned MRMP checkout."""
    root = Path(corpus_root)
    if not root.is_dir():
        raise ValueError("corpus_root must be an existing MRMP checkout directory")
    records: list[MRMPDialogueRecord] = []
    for source_path in sorted(MRMP_PINNED_DIALOGUE_BLOBS):
        file_path = root / Path(source_path)
        raw_bytes = file_path.read_bytes()
        raw_content = raw_bytes.decode("utf-8", errors="strict")
        if _git_blob_sha1(raw_content) != MRMP_PINNED_DIALOGUE_BLOBS[source_path]:
            raise ValueError(f"pinned MRMP source artifact hash mismatch: {source_path}")
        records.append(MRMPDialogueRecord.from_raw_content(
            raw_content=raw_content,
            source_revision=MRMP_SOURCE_REVISION,
            source_path=source_path,
        ))
    if len(records) != len(MRMP_PINNED_DIALOGUE_BLOBS):
        raise ValueError("local MRMP checkout did not yield the complete pinned dialogue manifest")
    return tuple(records)


def _validate_complete_stratum(
    dialogue_records: tuple[MRMPDialogueRecord, ...],
    stratum: MRMPDialogueStratum,
) -> tuple[MRMPDialogueRecord, ...]:
    if stratum not in _STRATUM_ROOTS:
        raise ValueError("stratum must be FIRST_TIME or FAMILY")
    if not isinstance(dialogue_records, tuple) or not dialogue_records:
        raise ValueError("dialogue_records must be a non-empty tuple")
    if any(not isinstance(record, MRMPDialogueRecord) for record in dialogue_records):
        raise ValueError("dialogue_records must contain MRMPDialogueRecord values")
    if any(not record.raw_artifact_verified for record in dialogue_records):
        raise ValueError("every dialogue must be verified from pinned raw bytes")
    if any(record.source_revision != MRMP_SOURCE_REVISION for record in dialogue_records):
        raise ValueError("dialogue records must use the pinned MRMP source revision")
    if any(_stratum_for_path(record.source_path) != stratum for record in dialogue_records):
        raise ValueError("dialogue records must belong to exactly one requested stratum")
    if len({record.source_path for record in dialogue_records}) != len(dialogue_records):
        raise ValueError("duplicate dialogue source paths are not allowed")
    expected = {
        path: blob for path, blob in MRMP_PINNED_DIALOGUE_BLOBS.items()
        if path.startswith(_STRATUM_ROOTS[stratum] + "/") and path.endswith(".json")
    }
    actual = {record.source_path: record.source_git_blob_sha1 for record in dialogue_records}
    if actual != expected:
        raise ValueError("dialogue records do not cover the complete pinned stratum manifest")
    ids = [record.dialogue_id for record in dialogue_records]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate dialogue IDs are not allowed")
    return tuple(sorted(dialogue_records, key=lambda record: record.source_path))


def match_mrmp_stratum(
    *,
    dialogue_records: tuple[MRMPDialogueRecord, ...],
    stratum: MRMPDialogueStratum,
    target: MRMPTargetExpression,
    matcher: MRMPMatcherProcess,
    fingerprint_key: bytes,
) -> MRMPStratumMatchResult:
    """Scan every utterance in one complete pinned stratum and count exact matches."""
    if not isinstance(target, MRMPTargetExpression):
        raise ValueError("target must be MRMPTargetExpression")
    if not isinstance(matcher, MRMPMatcherProcess):
        raise ValueError("matcher must be MRMPMatcherProcess")
    if not isinstance(fingerprint_key, bytes) or len(fingerprint_key) < MIN_FINGERPRINT_KEY_BYTES:
        raise ValueError("fingerprint_key must be secret bytes of at least 32 bytes")

    ordered_records = _validate_complete_stratum(dialogue_records, stratum)
    counts: dict[str, int] = {}
    fingerprint_counts: list[tuple[str, int]] = []
    traces: list[MRMPMatchTrace] = []
    utterances_scanned = 0

    for record in ordered_records:
        payload = json.loads(record.payload_json)
        utterances = payload.get("utterances")
        if not isinstance(utterances, list) or not utterances:
            raise ValueError("every pinned MRMP dialogue must contain a non-empty utterances list")
        seen_utterance_ids: set[int] = set()
        dialogue_hits = 0
        dialogue_fp = _fingerprint(fingerprint_key, stratum, "dialogue", record.dialogue_id)

        for utterance in utterances:
            if not isinstance(utterance, dict):
                raise ValueError("MRMP utterance must be a JSON object")
            utterance_id = utterance.get("utterance_id")
            if isinstance(utterance_id, bool) or not isinstance(utterance_id, int) or utterance_id < 0:
                raise ValueError("MRMP utterance_id must be a non-negative integer")
            if utterance_id in seen_utterance_ids:
                raise ValueError("duplicate utterance_id in MRMP dialogue")
            seen_utterance_ids.add(utterance_id)
            text = utterance.get("text")
            if not isinstance(text, str) or not text:
                raise ValueError("MRMP utterance text must be a non-empty string")
            utterances_scanned += 1
            utterance_fp = _fingerprint(fingerprint_key, stratum, "utterance", f"{record.dialogue_id}:{utterance_id}")
            utterance_hash = _sha256_text(text)
            cursor = 0
            while True:
                start = text.find(target.surface_form, cursor)
                if start < 0:
                    break
                end = start + len(target.surface_form)
                # Verify the exact source slice before recording a trace.
                if text[start:end] != target.surface_form:
                    raise RuntimeError("internal exact-match verification failed")
                traces.append(MRMPMatchTrace(
                    stratum=stratum,
                    dialogue_fingerprint=dialogue_fp,
                    utterance_fingerprint=utterance_fp,
                    source_artifact_git_blob_sha1=record.source_git_blob_sha1,
                    utterance_text_sha256=utterance_hash,
                    start_offset=start,
                    end_offset=end,
                    matched_surface_sha256=target.evidence_ref.content_sha256,
                ))
                dialogue_hits += 1
                cursor = start + 1  # Explicitly count overlapping occurrences.

        counts[record.dialogue_id] = dialogue_hits
        fingerprint_counts.append((dialogue_fp, dialogue_hits))

    total_hits = sum(counts.values())
    audit_base = {
        "schema": _PIPELINE_VERSION,
        "corpus": "MRMP",
        "source_revision": f"git:{MRMP_SOURCE_REVISION}",
        "stratum": stratum,
        "matcher": {
            **MATCHER_CONTRACT,
            "method": MATCHER_METHOD,
            "process_evidence_ref": {
                "evidence_id": matcher.evidence_ref.evidence_id,
                "revision": matcher.evidence_ref.revision,
                "content_sha256": matcher.evidence_ref.content_sha256,
            },
        },
        "target_expression_evidence_ref": {
            "evidence_id": target.evidence_ref.evidence_id,
            "revision": target.evidence_ref.revision,
            "content_sha256": target.evidence_ref.content_sha256,
        },
        "frame": {
            "unit": "dialogue",
            "dialogue_count": len(ordered_records),
            "utterances_scanned": utterances_scanned,
            "complete_pinned_frame": True,
            "zero_hit_dialogues_included": True,
        },
        "counts_by_dialogue_fingerprint": [
            {"dialogue_fingerprint": fingerprint, "occurrence_count": count}
            for fingerprint, count in fingerprint_counts
        ],
        "total_occurrences": total_hits,
        "dialogues_with_occurrences": sum(1 for count in counts.values() if count > 0),
        "match_traces": [trace.to_dict() for trace in traces],
        "privacy_policy": (
            "NO_TARGET_TEXT; NO_UTTERANCE_TEXT; NO_RAW_DIALOGUE_IDS; "
            "NO_RAW_UTTERANCE_IDS; HMAC_PSEUDONYMS_ONLY"
        ),
    }
    audit_sha256 = _sha256_text(_canonical_json(audit_base))
    return MRMPStratumMatchResult(
        stratum=stratum,
        source_revision=MRMP_SOURCE_REVISION,
        matcher_method=MATCHER_METHOD,
        target_expression_ref=target.evidence_ref,
        matcher_process_ref=matcher.evidence_ref,
        dialogue_count=len(ordered_records),
        utterances_scanned=utterances_scanned,
        total_hits=total_hits,
        dialogues_with_hits=sum(1 for count in counts.values() if count > 0),
        counts_by_fingerprint=tuple(fingerprint_counts),
        match_traces=tuple(traces),
        _counts_by_dialogue=MappingProxyType(counts),
        audit_sha256=audit_sha256,
    )


def run_mrmp_corpus_matching(
    *,
    dialogue_records: tuple[MRMPDialogueRecord, ...],
    target: MRMPTargetExpression,
    matcher: MRMPMatcherProcess,
    fingerprint_key: bytes,
) -> tuple[MRMPStratumMatchResult, MRMPStratumMatchResult]:
    """Run both independent strata; requires all 960 pinned dialogue records."""
    if not isinstance(dialogue_records, tuple):
        raise ValueError("dialogue_records must be a tuple")
    expected_paths = set(MRMP_PINNED_DIALOGUE_BLOBS)
    actual_paths = {record.source_path for record in dialogue_records}
    if actual_paths != expected_paths or len(dialogue_records) != len(expected_paths):
        raise ValueError("full MRMP corpus run requires every unique pinned dialogue exactly once")
    first_time = tuple(record for record in dialogue_records if _stratum_for_path(record.source_path) == "FIRST_TIME")
    family = tuple(record for record in dialogue_records if _stratum_for_path(record.source_path) == "FAMILY")
    return (
        match_mrmp_stratum(
            dialogue_records=first_time, stratum="FIRST_TIME", target=target,
            matcher=matcher, fingerprint_key=fingerprint_key,
        ),
        match_mrmp_stratum(
            dialogue_records=family, stratum="FAMILY", target=target,
            matcher=matcher, fingerprint_key=fingerprint_key,
        ),
    )


def verify_mrmp_match_trace(
    *,
    trace: MRMPMatchTrace,
    dialogue_record: MRMPDialogueRecord,
    utterance_id: int,
    target: MRMPTargetExpression,
    fingerprint_key: bytes,
) -> bool:
    """Re-verify a trace against pinned source text without exporting source IDs."""
    if not isinstance(trace, MRMPMatchTrace) or not isinstance(dialogue_record, MRMPDialogueRecord):
        raise ValueError("trace and dialogue_record have invalid types")
    if not dialogue_record.raw_artifact_verified:
        raise ValueError("dialogue record must be verified from pinned raw bytes")
    if not isinstance(target, MRMPTargetExpression):
        raise ValueError("target must be MRMPTargetExpression")
    if not isinstance(fingerprint_key, bytes) or len(fingerprint_key) < MIN_FINGERPRINT_KEY_BYTES:
        raise ValueError("fingerprint_key must be secret bytes of at least 32 bytes")
    if _stratum_for_path(dialogue_record.source_path) != trace.stratum:
        return False
    if trace.source_artifact_git_blob_sha1 != dialogue_record.source_git_blob_sha1:
        return False
    expected_dialogue_fp = _fingerprint(
        fingerprint_key, trace.stratum, "dialogue", dialogue_record.dialogue_id
    )
    if not hmac.compare_digest(trace.dialogue_fingerprint, expected_dialogue_fp):
        return False
    payload = json.loads(dialogue_record.payload_json)
    utterance = next(
        (item for item in payload.get("utterances", [])
         if isinstance(item, dict) and item.get("utterance_id") == utterance_id),
        None,
    )
    if utterance is None:
        return False
    expected_utterance_fp = _fingerprint(
        fingerprint_key, trace.stratum, "utterance",
        f"{dialogue_record.dialogue_id}:{utterance_id}",
    )
    if not hmac.compare_digest(trace.utterance_fingerprint, expected_utterance_fp):
        return False
    text = utterance.get("text")
    if not isinstance(text, str):
        return False
    if _sha256_text(text) != trace.utterance_text_sha256:
        return False
    if target.evidence_ref.content_sha256 != trace.matched_surface_sha256:
        return False
    if trace.end_offset > len(text):
        return False
    return text[trace.start_offset:trace.end_offset] == target.surface_form


def build_mrmp_dispersion_from_match_result(
    *,
    dialogue_records: tuple[MRMPDialogueRecord, ...],
    match_result: MRMPStratumMatchResult,
    fingerprint_key: bytes,
):
    """Bridge a completed matcher result into the existing E4.1 DispersionEvidence."""
    from .mrmp_dialogue_dispersion import build_mrmp_dialogue_dispersion

    if not isinstance(match_result, MRMPStratumMatchResult):
        raise ValueError("match_result must be MRMPStratumMatchResult")
    return build_mrmp_dialogue_dispersion(
        dialogue_records=dialogue_records,
        stratum=match_result.stratum,
        match_counts_by_dialogue=match_result.counts_by_dialogue,
        target_expression_ref=match_result.target_expression_ref,
        matcher_process_ref=match_result.matcher_process_ref,
        matcher_method=match_result.matcher_method,
        fingerprint_key=fingerprint_key,
    )
