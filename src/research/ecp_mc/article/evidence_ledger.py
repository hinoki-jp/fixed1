"""Build exact source-span and Context lineage evidence without rewriting 3B state."""

from __future__ import annotations

import json
import hashlib
from typing import Any, Mapping

from .models import EvidenceLedger, EvidenceRecord, SourceSelection


class EvidenceLedgerError(ValueError):
    """The selected source cannot provide complete, revision-pinned evidence."""


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _evidence_id(kind: str, dialogue_id: str, entity_id: str) -> str:
    return f"EV:{kind}:{dialogue_id}:{entity_id}"


def build_evidence_ledger(selection: SourceSelection) -> EvidenceLedger:
    """Create evidence records from the pinned fixture's exact Segments and Context refs.

    Context snapshots and Participant Knowledge are carried as source records. This
    module does not recreate the 3B Context lifecycle or infer new Context state.
    """
    if not isinstance(selection, SourceSelection):
        raise TypeError("selection must be a validated SourceSelection")
    fixture = json.loads(selection.source_snapshot_json)
    selected_ids = set(selection.dialogue_ids)
    records: list[EvidenceRecord] = []

    for dialogue in fixture["dialogues"]:
        dialogue_id = dialogue["dialogue_id"]
        if dialogue_id not in selected_ids:
            continue
        snapshots = dialogue["context_snapshots"]
        knowledge = dialogue["participant_knowledge_records"]
        snapshots_by_turn_before = {
            turn["turn_id"]: turn["context_before_snapshot_id"]
            for turn in dialogue["turns"]
        }
        after_snapshot_by_turn = {
            snapshot["after_turn_id"]: snapshot
            for snapshot in snapshots if snapshot.get("after_turn_id")
        }
        snapshot_by_id = {snapshot["context_snapshot_id"]: snapshot for snapshot in snapshots}
        knowledge_by_segment: dict[str, list[Mapping[str, Any]]] = {}
        knowledge_by_event: dict[str, list[Mapping[str, Any]]] = {}
        for row in knowledge:
            segment_id = row.get("source_utterance_segment_id")
            event_id = row.get("source_status_event_id")
            if segment_id:
                knowledge_by_segment.setdefault(segment_id, []).append(row)
            if event_id:
                knowledge_by_event.setdefault(event_id, []).append(row)

        event_rows: dict[str, tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]] = {}
        for turn in dialogue["turns"]:
            for update in turn.get("state_updates", []):
                status_evidence = update["status_evidence"]
                event_rows[status_evidence["status_event_id"]] = (turn, update, status_evidence)

        for turn in dialogue["turns"]:
            turn_id = turn["turn_id"]
            before_id = snapshots_by_turn_before[turn_id]
            before_snapshot = snapshot_by_id[before_id]
            after_snapshot = after_snapshot_by_turn.get(turn_id)
            if after_snapshot is None:
                raise EvidenceLedgerError(f"{turn_id}: after-Turn Context Snapshot is missing")
            turn_origin = turn["provenance"]
            patterns = turn["candidate_patterns"]
            for pattern in patterns:
                pattern_id = pattern["pattern_id"]
                cursor = 0
                for segment in pattern["utterance_segments"]:
                    segment_id = segment["segment_id"]
                    text = segment["text"]
                    start, end = cursor, cursor + len(text)
                    cursor = end
                    segment_knowledge = tuple(
                        row["knowledge_ref_id"] for row in knowledge_by_segment.get(segment_id, [])
                    )
                    locator = {
                        "source_path": selection.source_path,
                        "fixture_git_blob_sha": selection.fixture_git_blob_sha,
                        "dialogue_id": dialogue_id,
                        "dialogue_revision": dialogue["dialogue_version"],
                        "turn_id": turn_id,
                        "turn_revision": f"fixture-blob:{selection.fixture_git_blob_sha}",
                        "pattern_id": pattern_id,
                        "segment_id": segment_id,
                        "segment_sequence_index": segment["sequence_index"],
                        "coordinate_system": "UNICODE_CODEPOINT",
                        "start_offset": start,
                        "end_offset": end,
                        "context_before_snapshot_id": before_id,
                        "context_after_snapshot_id": after_snapshot["context_snapshot_id"],
                    }
                    provenance = {
                        "fixture_origin": selection.fixture_origin,
                        "fixture_creator_agent": selection.fixture_creator_agent,
                        "original_references_status": selection.original_references_status,
                        "turn_source_id": turn_origin["source_id"],
                        "turn_reported_origin": turn_origin["origin"],
                        "turn_reported_origin_verification": "UNVERIFIED",
                        "usage_scope": selection.usage_scope,
                    }
                    records.append(EvidenceRecord(
                        evidence_id=_evidence_id("SEGMENT", dialogue_id, segment_id),
                        selection_id=selection.selection_id,
                        source_revision=selection.source_revision,
                        dialogue_id=dialogue_id,
                        evidence_kind="UTTERANCE_SEGMENT",
                        source_entity_id=segment_id,
                        source_locator_json=_json(locator),
                        provenance_json=_json(provenance),
                        review_status=segment["review_status"],
                        source_review_status=selection.fixture_review_status,
                        source_text=text,
                        start_offset=start,
                        end_offset=end,
                        coordinate_system="UNICODE_CODEPOINT",
                        context_snapshot_refs=(
                            (before_snapshot["context_snapshot_id"], before_snapshot["snapshot_revision"]),
                            (after_snapshot["context_snapshot_id"], after_snapshot["snapshot_revision"]),
                        ),
                        participant_knowledge_refs=segment_knowledge,
                    ))
                if cursor != len(pattern["utterance"]):
                    raise EvidenceLedgerError(f"{pattern_id}: Segment offsets do not cover exact utterance")

        for snapshot in snapshots:
            locator = {
                "source_path": selection.source_path,
                "fixture_git_blob_sha": selection.fixture_git_blob_sha,
                "dialogue_id": dialogue_id,
                "dialogue_revision": dialogue["dialogue_version"],
                "context_snapshot_id": snapshot["context_snapshot_id"],
                "snapshot_revision": snapshot["snapshot_revision"],
                "event_sequence_boundary": snapshot["event_sequence_boundary"],
                "context_item_states": snapshot["context_item_states"],
                "source_status_event_ids": snapshot["source_status_event_ids"],
                "participant_knowledge_refs": snapshot["participant_knowledge_refs"],
                "source_refs": snapshot["source_refs"],
                "policy_version": snapshot["policy_version"],
                "staleness_status": snapshot["staleness_status"],
            }
            records.append(EvidenceRecord(
                evidence_id=_evidence_id("SNAPSHOT", dialogue_id, snapshot["context_snapshot_id"]),
                selection_id=selection.selection_id,
                source_revision=selection.source_revision,
                dialogue_id=dialogue_id,
                evidence_kind="CONTEXT_SNAPSHOT",
                source_entity_id=snapshot["context_snapshot_id"],
                source_locator_json=_json(locator),
                provenance_json=_json({
                    "fixture_origin": selection.fixture_origin,
                    "fixture_creator_agent": selection.fixture_creator_agent,
                    "original_references_status": selection.original_references_status,
                }),
                review_status=snapshot["review_status"],
                source_review_status=selection.fixture_review_status,
            ))

        for event_id, (turn, update, status_evidence) in event_rows.items():
            related_snapshots = tuple(
                (snapshot["context_snapshot_id"], snapshot["snapshot_revision"])
                for snapshot in snapshots if event_id in snapshot["source_status_event_ids"]
            )
            related_knowledge = tuple(
                row["knowledge_ref_id"] for row in knowledge_by_event.get(event_id, [])
            )
            locator = {
                "source_path": selection.source_path,
                "fixture_git_blob_sha": selection.fixture_git_blob_sha,
                "dialogue_id": dialogue_id,
                "turn_id": turn["turn_id"],
                "context_item_id": update.get("context_item_id", update.get("fact_id")),
                "status_event_id": event_id,
                "event_type": status_evidence["event_type"],
                "previous_status": status_evidence.get("previous_status"),
                "new_status": status_evidence["new_status"],
                "actor_participant_ids": status_evidence.get("actor_participant_ids", []),
                "recipient_participant_ids": status_evidence.get("recipient_participant_ids", []),
                "status_scope": status_evidence["status_scope"],
                "evidence_kind": status_evidence["evidence_kind"],
                "evidence_refs": status_evidence["evidence_refs"],
                "source_pattern_id": status_evidence["source_pattern_id"],
                "source_utterance_segment_id": status_evidence["source_utterance_segment_id"],
                "policy_version": status_evidence["policy_version"],
                "context_snapshot_refs": related_snapshots,
                "participant_knowledge_refs": related_knowledge,
            }
            records.append(EvidenceRecord(
                evidence_id=_evidence_id("EVENT", dialogue_id, event_id),
                selection_id=selection.selection_id,
                source_revision=selection.source_revision,
                dialogue_id=dialogue_id,
                evidence_kind="CONTEXT_STATUS_EVENT",
                source_entity_id=event_id,
                source_locator_json=_json(locator),
                provenance_json=_json({
                    "fixture_origin": selection.fixture_origin,
                    "fixture_creator_agent": selection.fixture_creator_agent,
                    "original_references_status": selection.original_references_status,
                    "turn_source_id": turn["provenance"]["source_id"],
                    "turn_reported_origin": turn["provenance"]["origin"],
                    "turn_reported_origin_verification": "UNVERIFIED",
                }),
                review_status=status_evidence["review_status"],
                source_review_status=selection.fixture_review_status,
                context_snapshot_refs=related_snapshots,
                participant_knowledge_refs=related_knowledge,
            ))

        for row in knowledge:
            locator = {
                "source_path": selection.source_path,
                "fixture_git_blob_sha": selection.fixture_git_blob_sha,
                "dialogue_id": dialogue_id,
                "knowledge_ref_id": row["knowledge_ref_id"],
                "participant_id": row["participant_id"],
                "context_item_id": row["context_item_id"],
                "relation": row["relation"],
                "source_status_event_id": row["source_status_event_id"],
                "source_turn_id": row["source_turn_id"],
                "source_pattern_id": row["source_pattern_id"],
                "source_utterance_segment_id": row["source_utterance_segment_id"],
            }
            records.append(EvidenceRecord(
                evidence_id=_evidence_id("KNOWLEDGE", dialogue_id, row["knowledge_ref_id"]),
                selection_id=selection.selection_id,
                source_revision=selection.source_revision,
                dialogue_id=dialogue_id,
                evidence_kind="PARTICIPANT_KNOWLEDGE",
                source_entity_id=row["knowledge_ref_id"],
                source_locator_json=_json(locator),
                provenance_json=_json({
                    "fixture_origin": selection.fixture_origin,
                    "fixture_creator_agent": selection.fixture_creator_agent,
                    "original_references_status": selection.original_references_status,
                }),
                review_status=row["review_status"],
                source_review_status=selection.fixture_review_status,
            ))

    ordered = tuple(sorted(records, key=lambda row: row.evidence_id))
    ledger_id = "3e-evidence-" + hashlib.sha256(
        (selection.selection_id + "\0" + "\0".join(row.evidence_id for row in ordered)).encode("utf-8")
    ).hexdigest()[:20]
    return EvidenceLedger(
        ledger_id=ledger_id,
        selection_id=selection.selection_id,
        source_revision=selection.source_revision,
        records=ordered,
    )
