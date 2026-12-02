"""Knowledge Candidate extraction/review/reuse without carrying event-local Context."""
from __future__ import annotations

from dataclasses import replace

from .models.context import ContextSnapshot
from .models.reusable_knowledge import (
    KnowledgeReuseReference, KnowledgeSourceRef, ReusableKnowledgeCandidate,
)


def create_reusable_knowledge_candidate(
    candidate_id: str,
    knowledge_type: str,
    generalized_content: str,
    generalization_scope: str,
    source_examples: tuple[tuple[ContextSnapshot, str], ...],
    *,
    limitations: tuple[str, ...] = (),
    counterexample_refs: tuple[str, ...] = (),
) -> ReusableKnowledgeCandidate:
    if not isinstance(source_examples, tuple) or not source_examples:
        raise ValueError("Knowledge Candidate requires immutable source Snapshot/Item pairs")
    source_refs: list[KnowledgeSourceRef] = []
    for snapshot, context_item_id in source_examples:
        item = next(
            (value for value in snapshot.items if value.context_item_id == context_item_id),
            None,
        )
        if item is None:
            raise ValueError("Knowledge source Item is not present in its exact supplied Snapshot")
        if item.staleness_status in {"STALE", "STALE_REVIEW_REQUIRED"}:
            raise ValueError("stale Context Items cannot support a Reusable Knowledge Candidate")
        source_refs.append(KnowledgeSourceRef(
            dialogue_id=snapshot.dialogue_id,
            dialogue_revision=snapshot.dialogue_revision,
            snapshot_id=snapshot.snapshot_id,
            snapshot_sha256=snapshot.content_sha256,
            context_item_id=item.context_item_id,
            source_status=item.status,
            source_review_status=item.review_status,
            evidence_refs=item.evidence_refs,
        ))
    return ReusableKnowledgeCandidate(
        candidate_id=candidate_id,
        knowledge_type=knowledge_type,
        generalized_content=generalized_content,
        generalization_scope=generalization_scope,
        source_examples=tuple(source_refs),
        limitations=limitations,
        counterexample_refs=counterexample_refs,
    )


def review_reusable_knowledge_candidate(
    candidate: ReusableKnowledgeCandidate,
    *,
    reviewer_id: str,
    evidence_refs: tuple[str, ...],
    approve: bool,
) -> ReusableKnowledgeCandidate:
    if not reviewer_id or not isinstance(evidence_refs, tuple) or not evidence_refs:
        raise ValueError("Knowledge Candidate review requires human reviewer and evidence")
    if type(approve) is not bool:
        raise ValueError("Knowledge Candidate approval must be an explicit boolean")
    return replace(
        candidate,
        review_status="APPROVED" if approve else "REVIEWED",
        reviewer_id=reviewer_id,
        review_evidence_refs=evidence_refs,
        revision=candidate.revision + 1,
    )


def reuse_knowledge_candidate(
    candidate: ReusableKnowledgeCandidate,
    *,
    reuse_id: str,
    target_snapshot: ContextSnapshot,
    reuse_scope: str,
) -> KnowledgeReuseReference:
    if candidate.review_status != "APPROVED" or not candidate.reviewer_id or not candidate.review_evidence_refs:
        raise PermissionError("only a human-approved Knowledge Candidate may be reused")
    source_dialogues = tuple(sorted({item.dialogue_id for item in candidate.source_examples}))
    if target_snapshot.dialogue_id in source_dialogues:
        raise ValueError("Knowledge Candidate reuse target must be a distinct Dialogue")
    return KnowledgeReuseReference(
        reuse_id=reuse_id,
        candidate_id=candidate.candidate_id,
        candidate_sha256=candidate.candidate_sha256,
        target_dialogue_id=target_snapshot.dialogue_id,
        target_dialogue_revision=target_snapshot.dialogue_revision,
        target_snapshot_id=target_snapshot.snapshot_id,
        target_snapshot_sha256=target_snapshot.content_sha256,
        reuse_scope=reuse_scope,
        knowledge_type=candidate.knowledge_type,
        generalized_content=candidate.generalized_content,
        source_dialogue_ids=source_dialogues,
    )



def validate_knowledge_reuse_target(
    reference: KnowledgeReuseReference,
    target_snapshot: ContextSnapshot,
) -> bool:
    if (
        reference.target_dialogue_id != target_snapshot.dialogue_id
        or reference.target_dialogue_revision != target_snapshot.dialogue_revision
        or reference.target_snapshot_id != target_snapshot.snapshot_id
        or reference.target_snapshot_sha256 != target_snapshot.content_sha256
    ):
        raise ValueError("Knowledge Reuse Reference target Snapshot identity/revision/hash does not match")
    return True


def validate_knowledge_reuse_candidate(
    reference: KnowledgeReuseReference,
    candidate: ReusableKnowledgeCandidate,
) -> bool:
    source_dialogues = tuple(sorted({item.dialogue_id for item in candidate.source_examples}))
    if (
        candidate.review_status != "APPROVED"
        or candidate.candidate_id != reference.candidate_id
        or candidate.candidate_sha256 != reference.candidate_sha256
        or source_dialogues != reference.source_dialogue_ids
    ):
        raise ValueError("Knowledge Reuse Reference does not match the current human-approved Candidate revision")
    return True
