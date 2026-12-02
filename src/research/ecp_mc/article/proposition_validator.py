"""Deterministic O-08 proposition and source-lineage validation."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import (
    ClaimGraph,
    EvidenceLedger,
    PropositionValidationReport,
    SourceSelection,
)


class PropositionValidationError(ValueError):
    pass


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def validate_propositions(
    selection: SourceSelection,
    ledger: EvidenceLedger,
    graph: ClaimGraph,
) -> PropositionValidationReport:
    """Verify each Claim preserves its exact source update and required evidence.

    This checks structured proposition preservation. It does not certify Japanese
    linguistic quality, factual truth beyond the source, or Human Review.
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
                evidence = update["status_evidence"]
                event_id = evidence["status_event_id"]
                source_attributes = {
                    key: value for key, value in update.items()
                    if key not in {"status_evidence", "status", "context_item_id", "fact_id"}
                }
                source_events[event_id] = {
                    "dialogue_id": dialogue["dialogue_id"],
                    "context_item_id": update.get("context_item_id", update.get("fact_id")),
                    "claim_type": update.get("type", "UNSPECIFIED"),
                    "status": update["status"],
                    "attributes_json": _canonical(source_attributes),
                    "source_turn_id": turn["turn_id"],
                    "source_pattern_id": evidence["source_pattern_id"],
                    "source_segment_id": evidence["source_utterance_segment_id"],
                    "evidence_ids": {
                        f"EV:EVENT:{dialogue['dialogue_id']}:{event_id}",
                        f"EV:SEGMENT:{dialogue['dialogue_id']}:{evidence['source_utterance_segment_id']}",
                        f"EV:SNAPSHOT:{dialogue['dialogue_id']}:{before['context_snapshot_id']}",
                        f"EV:SNAPSHOT:{dialogue['dialogue_id']}:{after['context_snapshot_id']}",
                        *(
                            f"EV:KNOWLEDGE:{dialogue['dialogue_id']}:{row['knowledge_ref_id']}"
                            for row in knowledge_by_event.get(event_id, [])
                        ),
                    },
                    "snapshot_refs": (
                        (before["context_snapshot_id"], before["snapshot_revision"]),
                        (after["context_snapshot_id"], after["snapshot_revision"]),
                    ),
                    "knowledge_refs": tuple(
                        row["knowledge_ref_id"] for row in knowledge_by_event.get(event_id, [])
                    ),
                    "source_status": "AI_REVIEWED_RESEARCH_ONLY",
                    "human_review_status": "NOT_PERFORMED",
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
        )
        for label, actual, expected in checks:
            if actual != expected:
                issues.append(f"{claim.claim_id}: {label} differs from pinned source record")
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
        report_id=report_id,
        selection_id=selection.selection_id,
        evidence_ledger_id=ledger.ledger_id,
        claim_graph_id=graph.graph_id,
        checked_claim_ids=checked,
        issues=report_issues,
        valid=not report_issues,
    )
