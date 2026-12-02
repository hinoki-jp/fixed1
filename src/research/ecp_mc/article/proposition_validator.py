"""Deterministic O-08 proposition and source-lineage validation."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import ClaimGraph, EvidenceLedger, PropositionValidationReport, SourceSelection
from .evidence_ledger import _evidence_id


class PropositionValidationError(ValueError):
    pass


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def validate_propositions(
    selection: SourceSelection,
    ledger: EvidenceLedger,
    graph: ClaimGraph,
) -> PropositionValidationReport:
    """Verify source propositions and both source/canonical Context lineage.

    This does not certify Japanese linguistic quality, factual truth beyond the
    supplied source, or Human Review.
    """
    if ledger.selection_id != selection.selection_id or graph.selection_id != selection.selection_id:
        raise PropositionValidationError("selection, Evidence Ledger and ClaimGraph identities differ")
    if ledger.source_revision != selection.source_revision or graph.source_revision != selection.source_revision:
        raise PropositionValidationError("source revisions differ across validation inputs")
    if graph.evidence_ledger_id != ledger.ledger_id:
        raise PropositionValidationError("ClaimGraph references a different Evidence Ledger")

    fixture = json.loads(selection.source_snapshot_json)
    source_events = {}
    for dialogue in fixture["dialogues"]:
        if dialogue["dialogue_id"] not in selection.dialogue_ids:
            continue
        snapshots = {row["context_snapshot_id"]: row for row in dialogue["context_snapshots"]}
        after_by_turn = {row["after_turn_id"]: row for row in dialogue["context_snapshots"]
                         if row.get("after_turn_id")}
        knowledge_by_event = {}
        for row in dialogue["participant_knowledge_records"]:
            knowledge_by_event.setdefault(row["source_status_event_id"], []).append(row)
        for turn in dialogue["turns"]:
            before = snapshots[turn["context_before_snapshot_id"]]
            after = after_by_turn.get(turn["turn_id"])
            if after is None:
                raise PropositionValidationError(f"{turn['turn_id']}: post-Turn Snapshot is missing")
            for update in turn["state_updates"]:
                source_evidence = update["status_evidence"]
                event_id = source_evidence["status_event_id"]
                source_attributes = {
                    key: value for key, value in update.items()
                    if key not in {"status_evidence", "status", "context_item_id", "fact_id"}
                }
                try:
                    projection = ledger.get_projection(event_id)
                except KeyError as exc:
                    raise PropositionValidationError(f"{event_id}: canonical 3B projection is missing") from exc
                canonical_event_evidence_ids = {
                    _evidence_id("3B_EVENT", dialogue["dialogue_id"], value)
                    for value in projection.canonical_event_ids
                }
                canonical_snapshot_evidence_ids = {
                    _evidence_id("3B_SNAPSHOT", dialogue["dialogue_id"], value)
                    for value, _ in projection.canonical_snapshot_refs
                }
                source_events[event_id] = {
                    "dialogue_id": dialogue["dialogue_id"],
                    "context_item_id": update.get("context_item_id", update.get("fact_id")),
                    "claim_type": update.get("type", "UNSPECIFIED"),
                    "status": update["status"],
                    "attributes_json": _canonical(source_attributes),
                    "source_turn_id": turn["turn_id"],
                    "source_pattern_id": source_evidence["source_pattern_id"],
                    "source_segment_id": source_evidence["source_utterance_segment_id"],
                    "evidence_ids": {
                        _evidence_id("EVENT", dialogue["dialogue_id"], event_id),
                        _evidence_id("SEGMENT", dialogue["dialogue_id"], source_evidence["source_utterance_segment_id"]),
                        _evidence_id("SNAPSHOT", dialogue["dialogue_id"], before["context_snapshot_id"]),
                        _evidence_id("SNAPSHOT", dialogue["dialogue_id"], after["context_snapshot_id"]),
                        *canonical_event_evidence_ids,
                        *canonical_snapshot_evidence_ids,
                        *(
                            _evidence_id("KNOWLEDGE", dialogue["dialogue_id"], row["knowledge_ref_id"])
                            for row in knowledge_by_event.get(event_id, [])
                        ),
                    },
                    "snapshot_refs": projection.source_snapshot_refs,
                    "canonical_context_item_id": projection.canonical_context_item_id,
                    "canonical_snapshot_refs": projection.canonical_snapshot_refs,
                    "canonical_event_ids": projection.canonical_event_ids,
                    "projection_type": projection.projection_type,
                    "knowledge_refs": tuple(
                        row["knowledge_ref_id"] for row in knowledge_by_event.get(event_id, [])
                    ),
                }

    issues: list[str] = []
    claim_events = [row.status_event_id for row in graph.claims]
    if len(claim_events) != len(set(claim_events)):
        issues.append("duplicate source Status Event represented by multiple Claims")
    if set(claim_events) != set(source_events):
        missing = sorted(set(source_events) - set(claim_events))
        extra = sorted(set(claim_events) - set(source_events))
        if missing:
            issues.append("missing Claims for source events: " + ", ".join(missing))
        if extra:
            issues.append("Claims reference unknown source events: " + ", ".join(extra))

    for claim in graph.claims:
        source = source_events.get(claim.status_event_id)
        if source is None:
            continue
        checks = (
            ("dialogue_id", claim.dialogue_id, source["dialogue_id"]),
            ("context_item_id", claim.context_item_id, source["context_item_id"]),
            ("claim_type", claim.claim_type, source["claim_type"]),
            ("status", claim.status, source["status"]),
            ("attributes", claim.attributes_json, source["attributes_json"]),
            ("source_turn_id", claim.source_turn_id, source["source_turn_id"]),
            ("source_pattern_id", claim.source_pattern_id, source["source_pattern_id"]),
            ("source_segment_id", claim.source_segment_id, source["source_segment_id"]),
            ("context_snapshot_refs", claim.context_snapshot_refs, source["snapshot_refs"]),
            ("participant_knowledge_refs", claim.participant_knowledge_refs, source["knowledge_refs"]),
            ("canonical_context_item_id", claim.canonical_context_item_id, source["canonical_context_item_id"]),
            ("canonical_context_snapshot_refs", claim.canonical_context_snapshot_refs, source["canonical_snapshot_refs"]),
            ("canonical_context_event_ids", claim.canonical_context_event_ids, source["canonical_event_ids"]),
            ("context_projection_type", claim.context_projection_type, source["projection_type"]),
        )
        for label, actual, expected in checks:
            if actual != expected:
                issues.append(f"{claim.claim_id}: {label} differs from pinned source/projection record")
        if set(claim.evidence_ids) != source["evidence_ids"]:
            issues.append(f"{claim.claim_id}: Evidence references are incomplete or contain extras")
        if claim.editorial_status != "NEEDS_REVIEW" or claim.is_inference:
            issues.append(f"{claim.claim_id}: Claim review/inference status was improperly promoted")
        if claim.transformation_type == "INFERENCE":
            issues.append(f"{claim.claim_id}: inference is disabled in the initial 3E baseline")

    report_issues = tuple(sorted(set(issues)))
    checked = tuple(sorted(claim.claim_id for claim in graph.claims))
    report_id = "3e-proposition-check-" + hashlib.sha256(
        (selection.selection_id + "\0" + graph.graph_id + "\0" + "\0".join(report_issues)).encode("utf-8")
    ).hexdigest()[:20]
    return PropositionValidationReport(
        report_id=report_id, selection_id=selection.selection_id,
        evidence_ledger_id=ledger.ledger_id, claim_graph_id=graph.graph_id,
        checked_claim_ids=checked, issues=report_issues, valid=not report_issues,
    )
