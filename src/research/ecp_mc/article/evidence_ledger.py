"""Build exact source-span and Context lineage evidence without rewriting 3B state."""

from __future__ import annotations

import json
import hashlib
from dataclasses import asdict
from typing import Any, Mapping

from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, create_context_state, register_context_item,
)
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent

from .models import ContextProjectionRecord, EvidenceLedger, EvidenceRecord, SourceSelection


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
    projection = _build_context_projection(selection)
    fixture = json.loads(selection.source_snapshot_json)
    source_corpus = fixture.get("source_corpus", {})
    turn_revision_by_id = dict(selection.turn_revisions)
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
                        "turn_revision": turn_revision_by_id[turn_id],
                        "pattern_id": pattern_id,
                        "segment_id": segment_id,
                        "segment_sequence_index": segment["sequence_index"],
                        "coordinate_system": "UNICODE_CODEPOINT",
                        "start_offset": start,
                        "end_offset": end,
                        "context_before_snapshot_id": before_id,
                        "context_after_snapshot_id": after_snapshot["context_snapshot_id"],
                        "upstream_source_path": turn_origin.get("source_path"),
                        "upstream_source_git_blob_sha": turn_origin.get("source_git_blob_sha"),
                        "upstream_source_commit": turn_origin.get("source_commit"),
                        "upstream_utterance_id": turn_origin.get("utterance_id"),
                    }
                    provenance = {
                        "fixture_origin": selection.fixture_origin,
                        "fixture_creator_agent": selection.fixture_creator_agent,
                        "original_references_status": selection.original_references_status,
                        "turn_source_id": turn_origin["source_id"],
                        "turn_reported_origin": turn_origin["origin"],
                        "turn_reported_origin_verification": (
                            "UNVERIFIED" if selection.fixture_origin == "AI_GENERATED"
                            else "PINNED_SOURCE_RECORD"
                        ),
                        "usage_scope": selection.usage_scope,
                        "source_corpus_revision": source_corpus.get("revision", {}).get("git_commit"),
                        "source_license": source_corpus.get("license", {}).get("identifier"),
                        "source_attribution": source_corpus.get("attribution"),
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


    # Keep fixture snapshots as source evidence; these additional records are produced by the existing 3B Context Engine.
    for dialogue_id, source_snapshot, canonical_snapshot in projection["snapshots"]:
        locator = {
            "snapshot_origin": "3B_CONTEXT_ENGINE_CANONICAL",
            "source_path": selection.source_path,
            "fixture_git_blob_sha": selection.fixture_git_blob_sha,
            "dialogue_id": dialogue_id,
            "source_fixture_snapshot_id": source_snapshot["context_snapshot_id"],
            "source_fixture_snapshot_revision": source_snapshot["snapshot_revision"],
            "canonical_snapshot_id": canonical_snapshot.snapshot_id,
            "snapshot_version": canonical_snapshot.snapshot_version,
            "dialogue_revision": canonical_snapshot.dialogue_revision,
            "policy_version": canonical_snapshot.policy_version,
            "policy_sha256": canonical_snapshot.policy_sha256,
            "content_sha256": canonical_snapshot.content_sha256,
            "canonical_payload": canonical_snapshot.canonical_payload,
            "ordered_event_ids": canonical_snapshot.ordered_event_ids,
        }
        records.append(EvidenceRecord(
            evidence_id=_evidence_id("3B_SNAPSHOT", dialogue_id, canonical_snapshot.snapshot_id),
            selection_id=selection.selection_id,
            source_revision=selection.source_revision,
            dialogue_id=dialogue_id,
            evidence_kind="CONTEXT_SNAPSHOT",
            source_entity_id=f"3B:{canonical_snapshot.snapshot_id}",
            source_locator_json=_json(locator),
            provenance_json=_json({
                "derivation": "EXISTING_3B_CONTEXT_ENGINE_API",
                "projection_rule_version": "ECP-MC-3E-CONTEXT-PROJECTION-v0.1",
                "fixture_origin": selection.fixture_origin,
                "fixture_creator_agent": selection.fixture_creator_agent,
                "original_references_status": selection.original_references_status,
                "human_review_status": "NOT_PERFORMED",
            }),
            review_status="NEEDS_REVIEW",
            source_review_status=selection.fixture_review_status,
            context_snapshot_refs=(
                (source_snapshot["context_snapshot_id"], source_snapshot["snapshot_revision"]),
                (canonical_snapshot.snapshot_id, canonical_snapshot.content_sha256),
            ),
            participant_knowledge_refs=tuple(source_snapshot["participant_knowledge_refs"]),
        ))

    projection_by_event = {row.source_status_event_id: row for row in projection["records"]}
    for dialogue_id, event, source_event_id, canonical_item_id, projection_type in projection["events"]:
        projection_record = projection_by_event[source_event_id]
        locator = {
            "event_origin": "3B_CONTEXT_ENGINE_CANONICAL",
            "source_path": selection.source_path,
            "fixture_git_blob_sha": selection.fixture_git_blob_sha,
            "dialogue_id": dialogue_id,
            "source_status_event_id": source_event_id,
            "canonical_event": asdict(event),
            "canonical_context_item_id": canonical_item_id,
            "projection_type": projection_type,
            "mapping_basis": projection_record.mapping_basis,
            "canonical_policy_version": projection_record.canonical_policy_version,
        }
        records.append(EvidenceRecord(
            evidence_id=_evidence_id("3B_EVENT", dialogue_id, event.event_id),
            selection_id=selection.selection_id,
            source_revision=selection.source_revision,
            dialogue_id=dialogue_id,
            evidence_kind="CONTEXT_STATUS_EVENT",
            source_entity_id=f"3B:{event.event_id}",
            source_locator_json=_json(locator),
            provenance_json=_json({
                "derivation": "EXISTING_3B_CONTEXT_ENGINE_API",
                "source_status_event_id": source_event_id,
                "fixture_origin": selection.fixture_origin,
                "original_references_status": selection.original_references_status,
                "human_review_status": "NOT_PERFORMED",
            }),
            review_status="NEEDS_REVIEW",
            source_review_status=selection.fixture_review_status,
            context_snapshot_refs=projection_record.canonical_snapshot_refs,
            participant_knowledge_refs=projection_record.participant_knowledge_refs,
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
        context_projection_records=projection["records"],
    )


def _resolve_related_context_item(
    dialogue: Mapping[str, Any],
    turn: Mapping[str, Any],
    speaker_id: str,
    expected_prior_type: str,
) -> tuple[str, str]:
    """Resolve non-lifecycle events only through an explicit reply-to relationship."""
    reply_to = tuple(turn.get("reply_to_turn_ids", ()))
    if len(reply_to) != 1:
        raise EvidenceLedgerError(f"{turn['turn_id']}: event requires exactly one explicit reply-to Turn")
    prior_turn = next((row for row in dialogue["turns"] if row["turn_id"] == reply_to[0]), None)
    if prior_turn is None:
        raise EvidenceLedgerError(f"{turn['turn_id']}: reply-to Turn is absent")
    candidates = []
    for update in prior_turn["state_updates"]:
        status_evidence = update["status_evidence"]
        if (update.get("type") == expected_prior_type
                and speaker_id in tuple(status_evidence.get("recipient_participant_ids", ()))):
            candidates.append(update.get("context_item_id", update.get("fact_id")))
    candidates = [value for value in candidates if value]
    if len(candidates) != 1:
        raise EvidenceLedgerError(
            f"{turn['turn_id']}: related Context Item is not uniquely grounded in the prior Turn"
        )
    if expected_prior_type == "INFORMATION":
        basis = "REPLY_TO_TURN_AND_PRIOR_DELIVERED_INFORMATION_TO_ACKNOWLEDGER"
    else:
        basis = "REPLY_TO_TURN_AND_PRIOR_PROPOSAL_TO_CONSTRAINT_SPEAKER"
    return candidates[0], basis


def _build_context_projection(selection: SourceSelection) -> dict[str, Any]:
    """Project fixture events through existing 3B APIs; never recreate Context lifecycle rules."""
    fixture = json.loads(selection.source_snapshot_json)
    selected = set(selection.dialogue_ids)
    snapshots_out, events_out, projection_rows = [], [], []
    snapshot_maps: dict[tuple[str, str], Any] = {}
    source_item_maps: dict[str, dict[str, str]] = {}

    action_by_type = {
        "PROPOSAL_MADE": "PROPOSE",
        "PROPOSAL_ACCEPTED": "ACCEPT",
        "PROPOSAL_DECLINED": "ACCEPT",
        "QUESTION_RAISED": "QUESTION",
        "QUESTION_ANSWERED": "ANSWER",
        "INFORMATION_PROVIDED": "ASSERT",
        "CONSTRAINT_ASSERTED": "QUALIFY",
        "ACKNOWLEDGEMENT": "ACKNOWLEDGE",
    }
    kind_by_type = {
        "PROPOSAL": "PROPOSAL",
        "UNRESOLVED_QUESTION": "QUESTION",
        "QUESTION": "QUESTION",
        "INFORMATION": "FACT",
    }
    speech_act_by_action = {"PROPOSE": "PROPOSAL", "QUESTION": "QUESTION", "ASSERT": "ASSERTION"}

    for dialogue in fixture["dialogues"]:
        dialogue_id = dialogue["dialogue_id"]
        if dialogue_id not in selected:
            continue
        policy = ContextPolicy()
        state = create_context_state(dialogue_id, dialogue["dialogue_version"])
        raw_snapshots = dialogue["context_snapshots"]
        raw_snapshot_by_id = {row["context_snapshot_id"]: row for row in raw_snapshots}
        raw_initial = raw_snapshot_by_id.get(dialogue["initial_context_snapshot_id"])
        if raw_initial is None:
            raise EvidenceLedgerError(f"{dialogue_id}: initial source Context Snapshot is missing")
        initial = build_context_snapshot(state, policy)
        snapshot_maps[(dialogue_id, raw_initial["context_snapshot_id"])] = initial
        snapshots_out.append((dialogue_id, raw_initial, initial))
        source_item_map: dict[str, str] = {}
        source_item_maps[dialogue_id] = source_item_map
        items_by_id: dict[str, ContextItem] = {}
        knowledge_by_event: dict[str, list[Mapping[str, Any]]] = {}
        for row in dialogue["participant_knowledge_records"]:
            knowledge_by_event.setdefault(row["source_status_event_id"], []).append(row)
        segment_by_id = {
            segment["segment_id"]: segment["text"]
            for turn in dialogue["turns"]
            for pattern in turn["candidate_patterns"]
            for segment in pattern["utterance_segments"]
        }
        raw_after_by_turn = {
            row["after_turn_id"]: row for row in raw_snapshots if row.get("after_turn_id")
        }

        for turn in dialogue["turns"]:
            turn_id = turn["turn_id"]
            raw_before_id = turn["context_before_snapshot_id"]
            before_canonical = snapshot_maps.get((dialogue_id, raw_before_id))
            before_raw = raw_snapshot_by_id.get(raw_before_id)
            if before_canonical is None or before_raw is None:
                raise EvidenceLedgerError(f"{turn_id}: canonical pre-Turn Context Snapshot is missing")
            turn_rows = []

            for update in turn["state_updates"]:
                source_evidence = update["status_evidence"]
                source_event_id = source_evidence["status_event_id"]
                source_item_id = update.get("context_item_id", update.get("fact_id"))
                event_type = source_evidence["event_type"]
                action = action_by_type.get(event_type)
                if action is None or not source_item_id:
                    raise EvidenceLedgerError(f"{source_event_id}: unsupported event or missing Context Item ID")
                actor_ids = tuple(source_evidence.get("actor_participant_ids", ()))
                recipient_ids = tuple(source_evidence.get("recipient_participant_ids", ()))
                if len(actor_ids) != 1:
                    raise EvidenceLedgerError(f"{source_event_id}: exactly one source actor is required")
                actor_id = actor_ids[0]
                pattern_id = source_evidence["source_pattern_id"]
                segment_id = source_evidence["source_utterance_segment_id"]
                segment_text = segment_by_id.get(segment_id)
                if not segment_text:
                    raise EvidenceLedgerError(f"{source_event_id}: exact source Segment is missing")
                evidence_ref = (
                    f"pilot:{turn_id}:{pattern_id}:{segment_id}"
                    if selection.fixture_origin == "AI_GENERATED"
                    else f"mrmp:{turn_id}:{pattern_id}:{segment_id}"
                )

                if action == "ACKNOWLEDGE":
                    canonical_item_id, mapping_basis = _resolve_related_context_item(
                        dialogue, turn, actor_id, "INFORMATION"
                    )
                    projection_type = "PARTICIPANT_ACKNOWLEDGEMENT"
                    current_item = items_by_id.get(canonical_item_id)
                    if current_item is None:
                        raise EvidenceLedgerError(f"{source_event_id}: acknowledgement target is not present")
                    canonical_event = ContextStatusEvent(
                        event_id=source_event_id, dialogue_id=dialogue_id,
                        sequence_index=len(state.events), context_item_id=canonical_item_id,
                        actor_id=actor_id, action="ACKNOWLEDGE", target_id=canonical_item_id,
                        recipient_id=actor_id, scope=dialogue_id, evidence_refs=(evidence_ref,),
                        policy_version=policy.policy_version, review_status="NEEDS_REVIEW",
                        source_turn_id=turn_id, source_pattern_id=pattern_id,
                        source_segment_ids=(segment_id,), actor_participant_ids=(actor_id,),
                        recipient_participant_ids=(actor_id,), source_segment_id=segment_id,
                    )
                    state = append_context_event(
                        state, canonical_event, expected_revision=state.revision, policy=policy
                    )
                elif action == "QUALIFY":
                    canonical_item_id, mapping_basis = _resolve_related_context_item(
                        dialogue, turn, actor_id, "PROPOSAL"
                    )
                    projection_type = "CONTEXT_QUALIFICATION"
                    current_item = items_by_id.get(canonical_item_id)
                    if current_item is None:
                        raise EvidenceLedgerError(f"{source_event_id}: qualification target is not present")
                    recipient_id = recipient_ids[0] if recipient_ids else None
                    canonical_event = ContextStatusEvent(
                        event_id=source_event_id, dialogue_id=dialogue_id,
                        sequence_index=len(state.events), context_item_id=canonical_item_id,
                        actor_id=actor_id, action="QUALIFY", target_id=canonical_item_id,
                        recipient_id=recipient_id, scope=dialogue_id, evidence_refs=(evidence_ref,),
                        policy_version=policy.policy_version, review_status="NEEDS_REVIEW",
                        source_turn_id=turn_id, source_pattern_id=pattern_id,
                        source_segment_ids=(segment_id,), actor_participant_ids=actor_ids,
                        recipient_participant_ids=recipient_ids, source_segment_id=segment_id,
                    )
                    state = append_context_event(
                        state, canonical_event, expected_revision=state.revision, policy=policy
                    )
                else:
                    canonical_item_id = source_item_id
                    mapping_basis = "DIRECT_CONTEXT_ITEM_ID"
                    projection_type = "LIFECYCLE_STATUS_EVENT"
                    recipient_id = recipient_ids[0] if recipient_ids else None
                    if canonical_item_id not in items_by_id:
                        if action not in {"PROPOSE", "ASSERT", "QUESTION"}:
                            raise EvidenceLedgerError(
                                f"{source_event_id}: first Context event cannot initialize this lifecycle"
                            )
                        kind = kind_by_type.get(update.get("type"), "OTHER")
                        item = ContextItem(
                            context_item_id=canonical_item_id, dialogue_id=dialogue_id,
                            proposition_type=update.get("type", "UNSPECIFIED"),
                            actor_id=actor_id, action=action.lower(), target=segment_text,
                            recipient_id=recipient_id, scope=dialogue_id,
                            evidence_refs=(evidence_ref,), status=update["status"],
                            source_turn_id=turn_id, source_pattern_id=pattern_id,
                            source_segment_ids=(segment_id,), attribution=actor_id,
                            speech_act=speech_act_by_action[action],
                            status_scope=source_evidence["status_scope"],
                            status_evidence_refs=(evidence_ref,), review_status="NEEDS_REVIEW",
                            kind=kind,
                        )
                        canonical_event = ContextStatusEvent(
                            event_id=source_event_id, dialogue_id=dialogue_id,
                            sequence_index=len(state.events), context_item_id=canonical_item_id,
                            actor_id=actor_id, action=action, target_id=segment_text,
                            recipient_id=recipient_id, scope=dialogue_id,
                            evidence_refs=(evidence_ref,), previous_status=None,
                            new_status=update["status"], status_scope=source_evidence["status_scope"],
                            policy_version=policy.policy_version, review_status="NEEDS_REVIEW",
                            source_turn_id=turn_id, source_pattern_id=pattern_id,
                            source_segment_ids=(segment_id,), actor_participant_ids=actor_ids,
                            recipient_participant_ids=recipient_ids, source_segment_id=segment_id,
                        )
                        state = register_context_item(
                            state, item, canonical_event, expected_revision=state.revision
                        )
                        items_by_id[canonical_item_id] = item
                    else:
                        current_item = next(row for row in state.items
                                            if row.context_item_id == canonical_item_id)
                        acceptance_value = None
                        if action == "ACCEPT":
                            acceptance_value = "ACCEPTED" if update["status"] == "ACCEPTED" else "DECLINED"
                        canonical_event = ContextStatusEvent(
                            event_id=source_event_id, dialogue_id=dialogue_id,
                            sequence_index=len(state.events), context_item_id=canonical_item_id,
                            actor_id=actor_id, action=action, target_id=current_item.target,
                            recipient_id=recipient_id, scope=dialogue_id,
                            evidence_refs=(evidence_ref,), acceptance_value=acceptance_value,
                            previous_status=source_evidence.get("previous_status"),
                            new_status=update["status"], status_scope=source_evidence["status_scope"],
                            policy_version=policy.policy_version, review_status="NEEDS_REVIEW",
                            source_turn_id=turn_id, source_pattern_id=pattern_id,
                            source_segment_ids=(segment_id,), actor_participant_ids=actor_ids,
                            recipient_participant_ids=recipient_ids, source_segment_id=segment_id,
                        )
                        state = append_context_event(
                            state, canonical_event, expected_revision=state.revision, policy=policy
                        )

                canonical_event_ids = [canonical_event.event_id]
                events_out.append((dialogue_id, canonical_event, source_event_id,
                                   canonical_item_id, projection_type))
                if source_evidence.get("delivery_status") == "DELIVERED":
                    if not recipient_ids:
                        raise EvidenceLedgerError(f"{source_event_id}: DELIVERED event has no recipient")
                    for recipient in recipient_ids:
                        delivery_id = f"{source_event_id}__DELIVERY__{recipient}"
                        delivery_event = ContextStatusEvent(
                            event_id=delivery_id, dialogue_id=dialogue_id,
                            sequence_index=len(state.events), context_item_id=canonical_item_id,
                            actor_id=actor_id, action="DELIVER", target_id=recipient,
                            recipient_id=recipient, scope=dialogue_id, evidence_refs=(evidence_ref,),
                            policy_version=policy.policy_version, review_status="NEEDS_REVIEW",
                            source_turn_id=turn_id, source_pattern_id=pattern_id,
                            source_segment_ids=(segment_id,), actor_participant_ids=actor_ids,
                            recipient_participant_ids=(recipient,), delivery_status="DELIVERED",
                            source_segment_id=segment_id,
                        )
                        state = append_context_event(
                            state, delivery_event, expected_revision=state.revision, policy=policy
                        )
                        events_out.append((dialogue_id, delivery_event, source_event_id,
                                           canonical_item_id, "DELIVERY"))
                        canonical_event_ids.append(delivery_id)

                prior_mapping = source_item_map.get(source_item_id)
                if prior_mapping is not None and prior_mapping != canonical_item_id:
                    raise EvidenceLedgerError(f"{source_item_id}: source Context Item maps inconsistently")
                source_item_map[source_item_id] = canonical_item_id
                current_status = next(row.status for row in state.items
                                      if row.context_item_id == canonical_item_id)
                turn_rows.append({
                    "selection_id": selection.selection_id,
                    "dialogue_id": dialogue_id,
                    "source_status_event_id": source_event_id,
                    "source_context_item_id": source_item_id,
                    "canonical_context_item_id": canonical_item_id,
                    "projection_type": projection_type,
                    "mapping_basis": mapping_basis,
                    "source_turn_id": turn_id,
                    "source_pattern_id": pattern_id,
                    "source_segment_id": segment_id,
                    "source_status": update["status"],
                    "canonical_status": current_status,
                    "source_policy_version": source_evidence["policy_version"],
                    "canonical_policy_version": policy.policy_version,
                    "canonical_event_ids": tuple(canonical_event_ids),
                    "participant_knowledge_refs": tuple(
                        row["knowledge_ref_id"] for row in knowledge_by_event.get(source_event_id, [])
                    ),
                })

            raw_after = raw_after_by_turn.get(turn_id)
            if raw_after is None:
                raise EvidenceLedgerError(f"{turn_id}: source post-Turn Snapshot is missing")
            after_canonical = build_context_snapshot(state, policy)
            snapshot_maps[(dialogue_id, raw_after["context_snapshot_id"])] = after_canonical
            snapshots_out.append((dialogue_id, raw_after, after_canonical))
            for row in turn_rows:
                row["source_snapshot_refs"] = (
                    (before_raw["context_snapshot_id"], before_raw["snapshot_revision"]),
                    (raw_after["context_snapshot_id"], raw_after["snapshot_revision"]),
                )
                row["canonical_snapshot_refs"] = (
                    (before_canonical.snapshot_id, before_canonical.content_sha256),
                    (after_canonical.snapshot_id, after_canonical.content_sha256),
                )
                projection_rows.append(ContextProjectionRecord(**row))

        # Verify source snapshot state and participant communication against canonical 3B output.
        for raw_snapshot in raw_snapshots:
            canonical = snapshot_maps.get((dialogue_id, raw_snapshot["context_snapshot_id"]))
            if canonical is None:
                raise EvidenceLedgerError(f"{raw_snapshot['context_snapshot_id']}: canonical Snapshot is missing")
            canonical_items = {row.context_item_id: row for row in canonical.items}
            canonical_events = set(canonical.ordered_event_ids)
            for source_event_id in raw_snapshot["source_status_event_ids"]:
                if source_event_id not in canonical_events:
                    raise EvidenceLedgerError(f"{raw_snapshot['context_snapshot_id']}: source event is absent canonically")
            projection_by_source_item = {
                row.source_context_item_id: row for row in projection_rows
                if row.dialogue_id == dialogue_id
            }
            for source_state in raw_snapshot["context_item_states"]:
                projected = projection_by_source_item.get(source_state["context_item_id"])
                if projected is None:
                    raise EvidenceLedgerError(f"{source_state['context_item_id']}: no canonical Context projection")
                canonical_item = canonical_items.get(projected.canonical_context_item_id)
                if canonical_item is None:
                    raise EvidenceLedgerError(f"{source_state['context_item_id']}: canonical Context Item is missing")
                if (projected.projection_type != "CONTEXT_QUALIFICATION"
                        and canonical_item.status != source_state["status"]):
                    raise EvidenceLedgerError(f"{raw_snapshot['context_snapshot_id']}: source/canonical status mismatch")
                if source_state["latest_status_event_id"] not in canonical_events:
                    raise EvidenceLedgerError(f"{raw_snapshot['context_snapshot_id']}: latest source event is absent")
            knowledge_by_id = {row["knowledge_ref_id"]: row
                               for row in dialogue["participant_knowledge_records"]}
            canonical_knowledge = {(row.context_item_id, row.participant_id): row
                                   for row in canonical.participant_knowledge}
            for knowledge_ref in raw_snapshot["participant_knowledge_refs"]:
                source_knowledge = knowledge_by_id[knowledge_ref]
                projected = projection_by_source_item.get(source_knowledge["context_item_id"])
                if projected is None:
                    raise EvidenceLedgerError(f"{knowledge_ref}: source knowledge has no Context projection")
                projected_knowledge = canonical_knowledge.get(
                    (projected.canonical_context_item_id, source_knowledge["participant_id"])
                )
                if projected_knowledge is None or source_knowledge["relation"] != "COMMUNICATED_TO":
                    raise EvidenceLedgerError(f"{knowledge_ref}: unsupported/missing canonical Participant Knowledge")
                if (projected_knowledge.delivery_status != "DELIVERED"
                        or projected_knowledge.communication_status != "COMMUNICATED_TO"
                        or projected_knowledge.knowledge_status != "UNKNOWN_TO"):
                    raise EvidenceLedgerError(f"{knowledge_ref}: canonical communication/knowledge status mismatch")

    return {
        "snapshots": snapshots_out,
        "events": events_out,
        "records": tuple(sorted(projection_rows, key=lambda row: row.source_status_event_id)),
    }
