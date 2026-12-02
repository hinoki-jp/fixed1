"""Reusable Knowledge Candidates are separate from event-specific Context Items."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

KnowledgeReviewStatus = Literal[
    "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
    "AI_REVIEWED_RESEARCH_ONLY",
]


@dataclass(frozen=True, slots=True)
class KnowledgeSourceRef:
    dialogue_id: str
    dialogue_revision: str
    snapshot_id: str
    snapshot_sha256: str
    context_item_id: str
    source_status: str
    source_review_status: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        if not all((
            self.dialogue_id, self.dialogue_revision, self.snapshot_id,
            self.snapshot_sha256, self.context_item_id, self.source_status,
            self.source_review_status,
        )):
            raise ValueError("Knowledge source provenance requires exact Dialogue, Snapshot and Item identities")
        if (len(self.snapshot_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.snapshot_sha256)):
            raise ValueError("Knowledge source Snapshot hash must be a lowercase SHA-256 digest")
        if self.source_status not in {
            "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
            "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
        }:
            raise ValueError("Knowledge source must preserve a valid Context Item lifecycle status")
        if self.source_review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("Knowledge source must preserve a valid review status")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("Knowledge source provenance requires immutable evidence references")
        if any(not isinstance(value, str) or not value for value in self.evidence_refs):
            raise ValueError("Knowledge source evidence references must be non-empty strings")


@dataclass(frozen=True, slots=True)
class ReusableKnowledgeCandidate:
    candidate_id: str
    knowledge_type: str
    generalized_content: str
    generalization_scope: str
    source_examples: tuple[KnowledgeSourceRef, ...]
    limitations: tuple[str, ...] = ()
    counterexample_refs: tuple[str, ...] = ()
    review_status: KnowledgeReviewStatus = "NEEDS_REVIEW"
    reviewer_id: str | None = None
    review_evidence_refs: tuple[str, ...] = ()
    revision: int = 1

    def __post_init__(self) -> None:
        if not all((
            self.candidate_id, self.knowledge_type,
            self.generalized_content, self.generalization_scope,
        )):
            raise ValueError("Knowledge Candidate requires identity, content type and generalization scope")
        if not isinstance(self.source_examples, tuple) or not isinstance(self.limitations, tuple):
            raise ValueError("Knowledge Candidate source examples and limitations must be immutable tuples")
        if not isinstance(self.counterexample_refs, tuple) or not isinstance(self.review_evidence_refs, tuple):
            raise ValueError("Knowledge Candidate counterexamples and review evidence must be immutable tuples")
        if len(self.source_examples) < 2:
            raise ValueError("Reusable Knowledge Candidate requires at least two source examples")
        if len({item.dialogue_id for item in self.source_examples}) < 2:
            raise ValueError("Reusable Knowledge Candidate requires evidence from at least two distinct Dialogues")
        source_keys = tuple((item.dialogue_id, item.context_item_id) for item in self.source_examples)
        if len(source_keys) != len(set(source_keys)):
            raise ValueError("Knowledge Candidate source examples must be unique")
        if any(not isinstance(value, str) or not value for value in self.limitations + self.counterexample_refs + self.review_evidence_refs):
            raise ValueError("Knowledge Candidate limitations and evidence references must be non-empty strings")
        if self.review_status not in {
            "NEEDS_REVIEW", "REVIEWED", "APPROVED", "UNVERIFIED",
            "AI_REVIEWED_RESEARCH_ONLY",
        }:
            raise ValueError("unsupported Knowledge Candidate review status")
        if self.review_status in {"REVIEWED", "APPROVED"}:
            if not self.reviewer_id or not self.review_evidence_refs:
                raise ValueError("human-reviewed Knowledge Candidate requires reviewer and evidence")
        if self.review_status == "APPROVED" and len({item.dialogue_id for item in self.source_examples}) < 2:
            raise ValueError("Approved Reusable Knowledge requires independent Dialogue examples")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Knowledge Candidate revision must be a positive integer")

    @property
    def candidate_sha256(self) -> str:
        payload = json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class KnowledgeReuseReference:
    reuse_id: str
    candidate_id: str
    candidate_sha256: str
    target_dialogue_id: str
    target_dialogue_revision: str
    target_snapshot_id: str
    target_snapshot_sha256: str
    reuse_scope: str
    knowledge_type: str
    generalized_content: str
    source_dialogue_ids: tuple[str, ...]
    source_review_status: str = "APPROVED"

    def __post_init__(self) -> None:
        if not all((
            self.reuse_id, self.candidate_id, self.candidate_sha256,
            self.target_dialogue_id, self.target_dialogue_revision,
            self.target_snapshot_id, self.target_snapshot_sha256,
            self.reuse_scope, self.knowledge_type, self.generalized_content,
        )):
            raise ValueError("Knowledge Reuse Reference requires explicit target and candidate identities")
        if (len(self.candidate_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.candidate_sha256)):
            raise ValueError("Knowledge Candidate hash must be a lowercase SHA-256 digest")
        if (len(self.target_snapshot_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.target_snapshot_sha256)):
            raise ValueError("Knowledge Reuse target Snapshot hash must be a lowercase SHA-256 digest")
        if not isinstance(self.source_dialogue_ids, tuple) or len(self.source_dialogue_ids) < 2:
            raise ValueError("Knowledge Reuse Reference must preserve at least two source Dialogue IDs")
        if len(self.source_dialogue_ids) != len(set(self.source_dialogue_ids)):
            raise ValueError("Knowledge Reuse Reference source Dialogue IDs must be unique")
        if self.source_review_status != "APPROVED":
            raise ValueError("only human-approved Reusable Knowledge may be reused")
