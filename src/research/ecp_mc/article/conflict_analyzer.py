"""Fail-closed Context/status consistency and unresolved-finding analysis."""

from __future__ import annotations
import hashlib
import json
from .models import ClaimGraph, ConflictFinding, ConflictReport, SourceSelection


class ConflictAnalysisError(ValueError):
    pass


def analyze_conflicts(selection: SourceSelection, graph: ClaimGraph) -> ConflictReport:
    if graph.selection_id != selection.selection_id or graph.source_revision != selection.source_revision:
        raise ConflictAnalysisError("ClaimGraph does not match the selected source revision")
    fixture = json.loads(selection.source_snapshot_json)
    selected = set(selection.dialogue_ids)
    claims_by_event = {claim.status_event_id: claim for claim in graph.claims}
    findings = []

    for dialogue in fixture["dialogues"]:
        dialogue_id = dialogue["dialogue_id"]
        if dialogue_id not in selected:
            continue
        snapshots = {row["context_snapshot_id"]: row for row in dialogue["context_snapshots"]}
        after_by_turn = {row["after_turn_id"]: row for row in dialogue["context_snapshots"]
                         if row.get("after_turn_id")}
        prior_status = {}
        for turn in dialogue["turns"]:
            before = snapshots[turn["context_before_snapshot_id"]]
            after = after_by_turn.get(turn["turn_id"])
            if after is None:
                raise ConflictAnalysisError(f"{turn['turn_id']}: post-Turn Snapshot is missing")
            for update in turn["state_updates"]:
                event = update["status_evidence"]
                event_id = event["status_event_id"]
                item_id = update.get("context_item_id", update.get("fact_id"))
                claim = claims_by_event.get(event_id)
                if claim is None:
                    raise ConflictAnalysisError(f"{event_id}: Claim is missing")
                if claim.status != event["new_status"]:
                    findings.append(ConflictFinding(
                        finding_id=f"CF:{dialogue_id}:{event_id}:SOURCE_STATUS_MISMATCH",
                        finding_type="CLAIM_SOURCE_STATUS_MISMATCH", dialogue_id=dialogue_id,
                        context_item_id=item_id, status="CONTESTED",
                        details="Claim status differs from the exact source Context Status Event; composition is blocked.",
                        claim_ids=(claim.claim_id,), evidence_ids=claim.evidence_ids,
                        blocks_composition=True,
                    ))
                    continue
                expected_previous = event.get("previous_status")
                actual_previous = prior_status.get(item_id)
                if actual_previous is None:
                    actual_previous = next(
                        (row["status"] for row in before["context_item_states"]
                         if row["context_item_id"] == item_id), None
                    )
                if expected_previous != actual_previous:
                    findings.append(ConflictFinding(
                        finding_id=f"CF:{dialogue_id}:{event_id}:STATUS_CHAIN_GAP",
                        finding_type="STATUS_CHAIN_GAP", dialogue_id=dialogue_id,
                        context_item_id=item_id, status="CONTESTED",
                        details=f"Event previous_status={expected_previous!r} does not match prior Context state {actual_previous!r}.",
                        claim_ids=(claim.claim_id,), evidence_ids=claim.evidence_ids,
                        blocks_composition=True,
                    ))
                snapshot_status = next(
                    (row["status"] for row in after["context_item_states"]
                     if row["context_item_id"] == item_id), None
                )
                if snapshot_status != event["new_status"]:
                    findings.append(ConflictFinding(
                        finding_id=f"CF:{dialogue_id}:{event_id}:SNAPSHOT_STATUS_MISMATCH",
                        finding_type="SNAPSHOT_STATUS_MISMATCH", dialogue_id=dialogue_id,
                        context_item_id=item_id, status="CONTESTED",
                        details="Post-Turn Context Snapshot disagrees with the source Status Event.",
                        claim_ids=(claim.claim_id,), evidence_ids=claim.evidence_ids,
                        blocks_composition=True,
                    ))
                prior_status[item_id] = event["new_status"]

        for state in dialogue["context_snapshots"][-1]["context_item_states"]:
            if state["status"] == "PROPOSED":
                related = [row for row in graph.claims
                           if row.dialogue_id == dialogue_id and row.context_item_id == state["context_item_id"]]
                findings.append(ConflictFinding(
                    finding_id=f"CF:{dialogue_id}:{state['context_item_id']}:UNCONFIRMED_PROPOSAL",
                    finding_type="UNCONFIRMED_PROPOSAL", dialogue_id=dialogue_id,
                    context_item_id=state["context_item_id"], status="UNRESOLVED",
                    details="The final pinned Context Snapshot still records this item as PROPOSED; do not describe it as accepted or confirmed.",
                    claim_ids=tuple(row.claim_id for row in related),
                    evidence_ids=tuple(sorted({v for row in related for v in row.evidence_ids})),
                ))

        annotation = dialogue.get("research_annotations")
        if isinstance(annotation, dict) and annotation.get("direction_accuracy_status") == "UNVERIFIED":
            related = [row for row in graph.claims
                       if row.dialogue_id == dialogue_id
                       and row.context_item_id in {"station-direction", "station-location-question"}]
            findings.append(ConflictFinding(
                finding_id=f"CF:{dialogue_id}:{annotation.get('finding_id', 'DIRECTION')}:ACCURACY_UNVERIFIED",
                finding_type="FACTUAL_ACCURACY_UNVERIFIED", dialogue_id=dialogue_id,
                status="UNVERIFIED",
                details="A direction response exists, but no independent route evidence verifies that it leads to the station.",
                claim_ids=tuple(row.claim_id for row in related),
                evidence_ids=tuple(sorted({v for row in related for v in row.evidence_ids})),
            ))

    if len(selection.dialogue_ids) > 1:
        findings.append(ConflictFinding(
            finding_id="CF:SELECTION:INDEPENDENT_DIALOGUES",
            finding_type="INDEPENDENT_DIALOGUES_NO_BRIDGE", dialogue_id="MULTIPLE",
            status="NEEDS_REVIEW",
            details="No approved Context Bridge connects the selected Dialogues. Keep each in its own Section; do not imply continuous events or shared participant knowledge.",
        ))
    ordered = tuple(sorted(findings, key=lambda row: row.finding_id))
    blocked = any(row.blocks_composition for row in ordered)
    report_id = "3e-conflicts-" + hashlib.sha256(
        (selection.selection_id + "\0" + graph.graph_id + "\0" +
         "\0".join(row.finding_id for row in ordered)).encode("utf-8")
    ).hexdigest()[:20]
    return ConflictReport(report_id, selection.selection_id, graph.graph_id, ordered, blocked)
