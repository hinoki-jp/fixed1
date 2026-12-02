"""Immutable contracts for ECP-MC-3E source selection and editorial scope."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceAttribution:
    """A source-origin statement reported by a Turn, not independently verified."""

    dialogue_id: str
    turn_id: str
    source_id: str
    reported_origin: str
    verification_status: str = "UNVERIFIED"

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value for value in (
            self.dialogue_id, self.turn_id, self.source_id, self.reported_origin
        )):
            raise ValueError("source attribution requires explicit source identities and origin")
        if self.verification_status != "UNVERIFIED":
            raise ValueError("legacy Turn-level source attribution must remain UNVERIFIED")


@dataclass(frozen=True, slots=True)
class SourceSelection:
    """Pinned, immutable snapshot of explicitly selected eligible source Dialogues."""

    selection_id: str
    source_path: str
    fixture_set_id: str
    fixture_schema_version: str
    fixture_git_blob_sha: str
    fixture_content_sha256: str
    source_revision: str
    dialogue_ids: tuple[str, ...]
    dialogue_revisions: tuple[tuple[str, str], ...]
    turn_ids: tuple[str, ...]
    turn_revisions: tuple[tuple[str, str], ...]
    segment_ids: tuple[str, ...]
    segment_revisions: tuple[tuple[str, str], ...]
    context_snapshot_refs: tuple[tuple[str, str, str, str, str], ...]
    participant_knowledge_refs: tuple[tuple[str, str, str], ...]
    status_event_refs: tuple[tuple[str, str, str], ...]
    source_attributions: tuple[SourceAttribution, ...]
    fixture_origin: str
    fixture_creator_agent: str
    original_references_status: str
    eligibility_status: str
    usage_scope: str
    fixture_review_status: str
    human_review_status: str
    linguistic_dimensions: tuple[tuple[str, str], ...]
    source_snapshot_json: str

    def __post_init__(self) -> None:
        required = (
            self.selection_id, self.source_path, self.fixture_set_id,
            self.fixture_schema_version, self.fixture_git_blob_sha,
            self.fixture_content_sha256, self.source_revision,
            self.fixture_origin, self.fixture_creator_agent,
            self.original_references_status, self.eligibility_status,
            self.usage_scope, self.fixture_review_status,
            self.human_review_status, self.source_snapshot_json,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("SourceSelection requires complete identity, provenance and scope")
        for digest in (self.fixture_git_blob_sha, self.fixture_content_sha256):
            if len(digest) != 40 and digest == self.fixture_git_blob_sha:
                raise ValueError("fixture Git blob SHA must be a 40-character SHA-1 digest")
            if len(digest) != 64 and digest == self.fixture_content_sha256:
                raise ValueError("fixture content SHA must be a 64-character SHA-256 digest")
            if any(char not in "0123456789abcdef" for char in digest):
                raise ValueError("fixture digests must be lowercase hexadecimal")
        if self.source_revision != f"git-blob:{self.fixture_git_blob_sha}":
            raise ValueError("source revision must pin the exact fixture Git blob")
        if not isinstance(self.dialogue_ids, tuple) or not self.dialogue_ids:
            raise ValueError("SourceSelection requires an explicit non-empty Dialogue ID tuple")
        if len(self.dialogue_ids) != len(set(self.dialogue_ids)):
            raise ValueError("selected Dialogue IDs must be unique")
        tuple_fields = (
            self.dialogue_revisions, self.turn_ids, self.turn_revisions,
            self.segment_ids, self.segment_revisions, self.context_snapshot_refs,
            self.participant_knowledge_refs, self.status_event_refs,
            self.source_attributions, self.linguistic_dimensions,
        )
        if any(not isinstance(value, tuple) for value in tuple_fields):
            raise ValueError("SourceSelection collections must be immutable tuples")
        if len(self.turn_ids) != len(set(self.turn_ids)):
            raise ValueError("selected Turn IDs must be unique")
        if len(self.segment_ids) != len(set(self.segment_ids)):
            raise ValueError("selected Segment IDs must be unique")
        if self.fixture_origin != "AI_GENERATED" or self.fixture_creator_agent != "ChatGPT":
            raise ValueError("fixture creator provenance must retain the Project Owner declaration")
        if self.original_references_status != "UNAVAILABLE_UNVERIFIED":
            raise ValueError("unavailable original references must remain explicitly disclosed")
        if self.eligibility_status != "ACCEPTED_BY_PROJECT_OWNER":
            raise ValueError("source eligibility must remain the Project Owner's internal research decision")
        if self.usage_scope != "INTERNAL_RESEARCH_ONLY":
            raise ValueError("source use is restricted to internal Research-only scope")
        if self.fixture_review_status != "AI_REVIEWED_RESEARCH_ONLY":
            raise ValueError("fixture review status cannot be promoted")
        if self.human_review_status != "NOT_PERFORMED":
            raise ValueError("fixture Human Review status cannot be promoted")
        if self.linguistic_dimensions != (
            ("Grammar", "Unverified"),
            ("Naturalness", "Unverified"),
            ("Context", "Unverified"),
            ("Meaning", "Unverified"),
        ):
            raise ValueError("all four linguistic dimensions must remain Unverified")
        try:
            snapshot = json.loads(self.source_snapshot_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("SourceSelection snapshot must be valid JSON") from exc
        canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != self.fixture_content_sha256:
            raise ValueError("SourceSelection snapshot content hash mismatch")


@dataclass(frozen=True, slots=True)
class EditorialBrief:
    """Explicit, versioned editorial constraints; no source scope is inferred."""

    brief_id: str
    revision: str
    topic: str
    purpose: str
    target_audience: str
    target_language: str
    register: str
    target_level: str | None
    source_selection_id: str
    source_dialogue_ids: tuple[str, ...]
    inference_policy: str
    quotation_policy: str
    review_requirements: tuple[str, ...]
    length_policy_id: str
    length_policy_version: str
    template_version: str

    def __post_init__(self) -> None:
        required = (
            self.brief_id, self.revision, self.topic, self.purpose,
            self.target_audience, self.target_language, self.register,
            self.source_selection_id, self.inference_policy,
            self.quotation_policy, self.length_policy_id,
            self.length_policy_version, self.template_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("EditorialBrief requires explicit identity, purpose, audience and policy values")
        if self.target_level is not None and (
            not isinstance(self.target_level, str) or not self.target_level
        ):
            raise ValueError("target_level must be absent or an explicit target label")
        if not isinstance(self.source_dialogue_ids, tuple) or not self.source_dialogue_ids:
            raise ValueError("EditorialBrief requires an explicit non-empty source Dialogue scope")
        if len(self.source_dialogue_ids) != len(set(self.source_dialogue_ids)):
            raise ValueError("EditorialBrief source Dialogue IDs must be unique")
        if not isinstance(self.review_requirements, tuple) or not self.review_requirements:
            raise ValueError("EditorialBrief requires explicit review requirements")
        if any(not isinstance(value, str) or not value for value in self.review_requirements):
            raise ValueError("EditorialBrief review requirements must be non-empty strings")
        if self.inference_policy != "DISABLED":
            raise ValueError("inference is disabled in the initial deterministic 3E baseline")
        if self.length_policy_id != "ECP-MC-SHORT-ARTICLE-LENGTH" or self.length_policy_version != "1.0":
            raise ValueError("Short Article must use the owner-approved 400-EGC policy v1.0")
