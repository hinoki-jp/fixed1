"""Extract source-declared Context propositions into an explicit Claim/Evidence graph."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import (
    ClaimEvidenceRelation, ClaimGraph, ClaimRecord, EvidenceLedger, SourceSelection,
)
from .evidence_ledger import _evidence_id


class ClaimGraphError(ValueError):
    """A source proposition cannot be traced to its declared evidence."""


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_claim_graph(selection: SourceSelection, ledger: EvidenceLedger) -> ClaimGraph:
    """Extract source updates and link them to source plus canonical 3B Context evidence."""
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
                try:
                    projection = ledger.get_projection(event_id)
                except KeyError as exc:
                    raise ClaimGraphError(f"{event_id}: canonical 3B Context projection is missing") from exc

                event_evidence_id = _evidence_id("EVENT", dialogue_id, event_id)
                segment_evidence_id = _evidence_id("SEGMENT", dialogue_id, segment_id)
                before_evidence_id = _evidence_id("SNAPSHOT", dialogue_id, before_id)
                after_evidence_id = _evidence_id("SNAPSHOT", dialogue_id, after["context_snapshot_id"])
                canonical_event_evidence_ids = tuple(
                    _evidence_id("3B_EVENT", dialogue_id, canonical_event_id)
                    for canonical_event_id in projection.canonical_event_ids
                )
                canonical_snapshot_evidence_ids = tuple(
                    _evidence_id("3B_SNAPSHOT", dialogue_id, snapshot_id)
                    for snapshot_id, _ in projection.canonical_snapshot_refs
                )
                related_knowledge = knowledge_by_event.get(event_id, [])
                knowledge_evidence_ids = tuple(
                    _evidence_id("KNOWLEDGE", dialogue_id, row["knowledge_ref_id"])
                    for row in related_knowledge
                )
                evidence_ids = (
                    event_evidence_id, segment_evidence_id,
                    before_evidence_id, after_evidence_id,
                    *canonical_event_evidence_ids,
                    *canonical_snapshot_evidence_ids,
                    *knowledge_evidence_ids,
                )
                if len(evidence_ids) != len(set(evidence_ids)):
                    raise ClaimGraphError(f"{event_id}: duplicate Evidence references")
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
                    context_snapshot_refs=projection.source_snapshot_refs,
                    participant_knowledge_refs=tuple(
                        row["knowledge_ref_id"] for row in related_knowledge
                    ),
                    canonical_context_item_id=projection.canonical_context_item_id,
                    canonical_context_snapshot_refs=projection.canonical_snapshot_refs,
                    canonical_context_event_ids=projection.canonical_event_ids,
                    context_projection_type=projection.projection_type,
                )
                claims.append(claim)
                relations.extend((
                    ClaimEvidenceRelation(
                        claim_id, event_evidence_id, "SUPPORTS",
                        "The source Context Status Event declares this exact source status.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, segment_evidence_id, "SUPPORTS",
                        "The exact source Segment is cited by the source Context event.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, before_evidence_id, "CONTEXTUALIZES",
                        "The source pre-Turn Snapshot records the fixture's prior state.",
                    ),
                    ClaimEvidenceRelation(
                        claim_id, after_evidence_id, "CONTEXTUALIZES",
                        "The source post-Turn Snapshot records the fixture's resulting state.",
                    ),
                ))
                for canonical_event_id, canonical_evidence_id in zip(
                    projection.canonical_event_ids, canonical_event_evidence_ids
                ):
                    if canonical_event_id.endswith(tuple(
                        f"__DELIVERY__{participant}" for participant in ()
                    )):
                        relation, rationale = "CONTEXTUALIZES", "Canonical delivery event records participant communication."
                    elif projection.projection_type == "LIFECYCLE_STATUS_EVENT":
                        relation, rationale = "SUPPORTS", "The existing 3B Context Engine validates this source lifecycle transition."
                    elif projection.projection_type == "CONTEXT_QUALIFICATION":
                        relation, rationale = "QUALIFIES", "The existing 3B Context Engine records this source constraint as a qualification of the linked proposal."
                    else:
                        relation, rationale = "CONTEXTUALIZES", "The existing 3B Context Engine records this participant acknowledgement against the linked information item."
                    if "__DELIVERY__" in canonical_event_id:
                        relation, rationale = "CONTEXTUALIZES", "The canonical 3B delivery event records participant communication, not knowledge."
                    relations.append(ClaimEvidenceRelation(
                        claim_id, canonical_evidence_id, relation, rationale,
                    ))
                for canonical_evidence_id in canonical_snapshot_evidence_ids:
                    relations.append(ClaimEvidenceRelation(
                        claim_id, canonical_evidence_id, "CONTEXTUALIZES",
                        "The canonical 3B Context Snapshot preserves validated lifecycle and participant-knowledge state.",
                    ))
                for knowledge_evidence_id in knowledge_evidence_ids:
                    relations.append(ClaimEvidenceRelation(
                        claim_id, knowledge_evidence_id, "CONTEXTUALIZES",
                        "Source Participant Knowledge is preserved as a separate lineage record.",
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
