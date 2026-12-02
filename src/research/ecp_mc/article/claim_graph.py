"""Extract source-declared Context propositions into an explicit Claim/Evidence graph."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import (
    ClaimEvidenceRelation,
    ClaimGraph,
    ClaimRecord,
    EvidenceLedger,
    SourceSelection,
)
from .evidence_ledger import _evidence_id


class ClaimGraphError(ValueError):
    """A source proposition cannot be traced to its declared evidence."""


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_claim_graph(selection: SourceSelection, ledger: EvidenceLedger) -> ClaimGraph:
    """Extract explicit state updates; do not infer propositions or run Context transitions."""
    if ledger.selection_id != selection.selection_id or ledger.source_revision != selection.source_revision:
        raise ClaimGraphError("Evidence Ledger does not match the selected source revision")
    fixture = json.loads(selection.source_snapshot_json)
    selected_ids = set(selection.dialogue_ids)
    claims: list[ClaimRecord] = []
    relations: list[ClaimEvidenceRelation] = []

    for dialogue in fixture["dialogues"]:
        dialogue_id = dialogue["dialogue_id"]
        if dialogue_id not in selected_ids:
            continue
        snapshots = dialogue["context_snapshots"]
        knowledge = dialogue["participant_knowledge_records"]
        snapshots_by_id = {row["context_snapshot_id"]: row for row in snapshots}
        after_by_turn = {row["after_turn_id"]: row for row in snapshots if row.get("after_turn_id")}
        knowledge_by_event: dict[str, list[dict[str, Any]]] = {}
        for row in knowledge:
            knowledge_by_event.setdefault(row["source_status_event_id"], []).append(row)

        for turn in dialogue["turns"]:
            before_id = turn["context_before_snapshot_id"]
            after = after_by_turn.get(turn["turn_id"])
            if after is None:
                raise ClaimGraphError(f"{turn['turn_id']}: after-Turn Context Snapshot is missing")
            before = snapshots_by_id[before_id]
            for update in turn["state_updates"]:
                status_evidence = update["status_evidence"]
                event_id = status_evidence["status_event_id"]
                segment_id = status_evidence["source_utterance_segment_id"]
                pattern_id = status_evidence["source_pattern_id"]
                item_id = update.get("context_item_id", update.get("fact_id"))
                if not item_id:
                    raise ClaimGraphError(f"{event_id}: Context Item identity is missing")
                event_evidence_id = _evidence_id("EVENT", dialogue_id, event_id)
                segment_evidence_id = _evidence_id("SEGMENT", dialogue_id, segment_id)
                before_evidence_id = _evidence_id("SNAPSHOT", dialogue_id, before_id)
                after_evidence_id = _evidence_id("SNAPSHOT", dialogue_id, after["context_snapshot_id"])
                related_knowledge = knowledge_by_event.get(event_id, [])
                knowledge_evidence_ids = tuple(
                    _evidence_id("KNOWLEDGE", dialogue_id, row["knowledge_ref_id"])
                    for row in related_knowledge
                )
                evidence_ids = (
                    event_evidence_id,
                    segment_evidence_id,
                    before_evidence_id,
                    after_evidence_id,
                    *knowledge_evidence_ids,
                )
                for evidence_id in evidence_ids:
                    try:
                        ledger.get(evidence_id)
                    except KeyError as exc:
                        raise ClaimGraphError(f"{event_id}: required Evidence is missing: {evidence_id}") from exc

                attributes = {
                    key: value for key, value in update.items()
                    if key not in {"status_evidence", "status", "context_item_id", "fact_id"}
                }
                claim_id = f"CL:{dialogue_id}:{event_id}"
                claim = ClaimRecord(
                    claim_id=claim_id,
                    selection_id=selection.selection_id,
                    source_revision=selection.source_revision,
                    dialogue_id=dialogue_id,
                    context_item_id=item_id,
                    claim_type=str(update.get("type", "UNSPECIFIED")),
                    status=str(update["status"]),
                    attributes_json=_json(attributes),
                    status_event_id=event_id,
                    source_turn_id=turn["turn_id"],
                    source_pattern_id=pattern_id,
                    source_segment_id=segment_id,
                    evidence_ids=tuple(evidence_ids),
                    context_snapshot_refs=(
                        (before["context_snapshot_id"], before["snapshot_revision"]),
                        (after["context_snapshot_id"], after["snapshot_revision"]),
                    ),
                    participant_knowledge_refs=tuple(
                        row["knowledge_ref_id"] for row in related_knowledge
                    ),
                )
                claims.append(claim)
                relations.extend((
                    ClaimEvidenceRelation(
                        claim_id, event_evidence_id, "SUPPORTS",
                        "The source Context Status Event declares this exact status transition.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, segment_evidence_id, "SUPPORTS",
                        "The exact source Segment is cited by the Context Status Event.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, before_evidence_id, "CONTEXTUALIZES",
                        "The pinned pre-Turn Context Snapshot establishes the prior state.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, after_evidence_id, "CONTEXTUALIZES",
                        "The pinned post-Turn Context Snapshot records the resulting state.",
                    ),
                ))
                for knowledge_evidence_id in knowledge_evidence_ids:
                    relations.append(ClaimEvidenceRelation(
                        claim_id, knowledge_evidence_id, "CONTEXTUALIZES",
                        "Participant-scoped knowledge is preserved as a separate lineage record.",
                    ))

    claims_tuple = tuple(sorted(claims, key=lambda row: row.claim_id))
    relations_tuple = tuple(sorted(relations, key=lambda row: (row.claim_id, row.evidence_id)))
    graph_id = "3e-claims-" + hashlib.sha256(
        (selection.selection_id + "\0" + "\0".join(row.claim_id for row in claims_tuple)).encode("utf-8")
    ).hexdigest()[:20]
    return ClaimGraph(
        graph_id=graph_id,
        selection_id=selection.selection_id,
        source_revision=selection.source_revision,
        evidence_ledger_id=ledger.ledger_id,
        evidence_ids=tuple(row.evidence_id for row in ledger.records),
        claims=claims_tuple,
        relations=relations_tuple,
    )
