"""Fail-closed source selection for Project-Owner-approved internal Article sources."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .models import SourceAttribution, SourceSelection

SOURCE_FIXTURE_PATH = "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json"
SOURCE_FIXTURE_GIT_BLOB_SHA = "8f07eae66bceda0d31cad9b5cc6981acce4a7745"
SOURCE_FIXTURE_SCHEMA = "ecp-mc-dialogue-fixture-0.1"
SOURCE_FIXTURE_SET_ID = "ECP-MC-PILOT-DRAFT-01"
MRMP_SOURCE_FIXTURE_PATH = "docs/research/fixtures/mrmp-context-bridge-derived-test-fixture-v0.1.json"
MRMP_SOURCE_FIXTURE_GIT_BLOB_SHA = "33dd841b340926128d7da4471529d4348b9f5b6b"
MRMP_SOURCE_COMMIT = "e6e39cb896df88781c7a2e0451226a527c5f1e2e"
OWNER_SOURCE_ORIGIN = "AI_GENERATED"
OWNER_SOURCE_CREATOR = "ChatGPT"
OWNER_ORIGINAL_REFERENCES = "UNAVAILABLE_UNVERIFIED"
OWNER_ELIGIBILITY = "ACCEPTED_BY_PROJECT_OWNER"
INTERNAL_USE_SCOPE = "INTERNAL_RESEARCH_ONLY"
DIMENSIONS = (
    ("Grammar", "Unverified"),
    ("Naturalness", "Unverified"),
    ("Context", "Unverified"),
    ("Meaning", "Unverified"),
)


class SourceSelectionError(ValueError):
    """The requested source scope is absent, changed, ineligible or ambiguous."""


def _git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def _canonical_json(value: Mapping[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load_source_selection(
    dialogue_ids: Sequence[str],
    fixture_path: str = SOURCE_FIXTURE_PATH,
) -> SourceSelection:
    """Read the immutable approved fixture and select only explicitly named Dialogues.

    The fixture's Git blob SHA is pinned. Any source edit requires a new owner decision
    and authorization-package revision before this loader can accept it.
    """
    if fixture_path.replace("\\", "/") != SOURCE_FIXTURE_PATH:
        raise SourceSelectionError("source path is outside the exact 3E fixture allowlist")
    if dialogue_ids is None or isinstance(dialogue_ids, (str, bytes)):
        raise SourceSelectionError("Dialogue IDs must be supplied explicitly as a sequence")
    requested = tuple(dialogue_ids)
    if not requested or any(not isinstance(value, str) or not value for value in requested):
        raise SourceSelectionError("an explicit non-empty Dialogue ID sequence is required")
    if len(requested) != len(set(requested)):
        raise SourceSelectionError("duplicate Dialogue IDs are not allowed")
    path = Path(fixture_path)
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise SourceSelectionError(f"approved source fixture is unavailable: {fixture_path}") from exc
    actual_blob_sha = _git_blob_sha(raw_bytes)
    if actual_blob_sha != SOURCE_FIXTURE_GIT_BLOB_SHA:
        raise SourceSelectionError(
            "approved source fixture Git blob changed; stop for Project Owner review"
        )
    try:
        fixture = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceSelectionError("approved source fixture is not valid UTF-8 JSON") from exc
    return _build_selection(fixture, requested, actual_blob_sha)


def _build_selection(
    fixture: Mapping[str, Any],
    requested_dialogue_ids: tuple[str, ...],
    fixture_git_blob_sha: str,
    *,
    source_profile: str = "AI_GENERATED",
    source_path: str = SOURCE_FIXTURE_PATH,
) -> SourceSelection:
    """Build a selection from already-read source data; private for focused fault tests."""
    if not isinstance(fixture, Mapping):
        raise SourceSelectionError("fixture root must be an object")
    expected_fixture_blob_sha = (
        SOURCE_FIXTURE_GIT_BLOB_SHA if source_profile == "AI_GENERATED"
        else MRMP_SOURCE_FIXTURE_GIT_BLOB_SHA if source_profile == "MRMP"
        else None
    )
    if fixture_git_blob_sha != expected_fixture_blob_sha:
        raise SourceSelectionError("source fixture revision is not the Project Owner-approved immutable revision")
    if fixture.get("fixture_schema_version") != SOURCE_FIXTURE_SCHEMA:
        raise SourceSelectionError("unsupported source fixture schema")
    review_policy = fixture.get("review_policy")
    if not isinstance(review_policy, Mapping):
        raise SourceSelectionError("source fixture review policy is missing")
    if source_profile == "AI_GENERATED":
        if fixture.get("fixture_set_id") != SOURCE_FIXTURE_SET_ID:
            raise SourceSelectionError("source fixture identity mismatch")
        if fixture.get("release_status") != "AI_REVIEWED_RESEARCH_ONLY":
            raise SourceSelectionError("source fixture is not classified AI_REVIEWED_RESEARCH_ONLY")
        usage_scope = fixture.get("usage_scope")
        if not isinstance(usage_scope, str) or "Research-only" not in usage_scope:
            raise SourceSelectionError("source fixture Research-only use-scope metadata is missing")
        if (
            review_policy.get("review_status") != "AI_REVIEWED_RESEARCH_ONLY"
            or review_policy.get("reviewer_type") != "AI"
            or review_policy.get("human_review_status") != "NOT_PERFORMED"
            or review_policy.get("player_facing_approval_status") != "NOT_APPROVED"
            or review_policy.get("benchmark_approval_status") != "NOT_APPROVED"
        ):
            raise SourceSelectionError("source fixture review/approval metadata is contradictory")
        expected_ai_review_status = "AI_REVIEWED_RESEARCH_ONLY"
        expected_attribution_verification_status = "UNVERIFIED"
    elif source_profile == "MRMP":
        if fixture.get("fixture_set_id") != "MRMP-CORPUS-1.0.0":
            raise SourceSelectionError("MRMP source identity mismatch")
        if fixture.get("release_status") != "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION":
            raise SourceSelectionError("MRMP is not approved for internal Article composition")
        if fixture.get("usage_scope") != "INTERNAL_ARTICLE_COMPOSITION":
            raise SourceSelectionError("MRMP Article source scope is missing or too broad")
        if (
            review_policy.get("review_status") != "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION"
            or review_policy.get("reviewer_type") != "PROJECT_OWNER"
            or review_policy.get("human_review_status") != "NOT_PERFORMED"
            or review_policy.get("linguistic_review_status") != "NOT_PERFORMED"
            or review_policy.get("player_facing_approval_status") != "NOT_APPROVED"
            or review_policy.get("benchmark_approval_status") != "NOT_APPROVED"
        ):
            raise SourceSelectionError("MRMP source approval/review metadata is contradictory")
        expected_ai_review_status = "NOT_PERFORMED"
        expected_attribution_verification_status = "PINNED_SOURCE_RECORD"
    else:
        raise SourceSelectionError("unsupported Article source profile")
    evaluation_policy = fixture.get("evaluation_policy")
    if not isinstance(evaluation_policy, Mapping):
        raise SourceSelectionError("source fixture linguistic evaluation policy is missing")
    if evaluation_policy.get("initial_dimension_status") != "Unverified":
        raise SourceSelectionError("source linguistic dimensions cannot be promoted")
    if evaluation_policy.get("ai_review_does_not_change_dimension_status") is not True:
        raise SourceSelectionError("source fixture does not preserve the AI-only review boundary")
    expected_dimensions = set(name for name, _ in DIMENSIONS)
    if set(evaluation_policy.get("dimensions", ())) != expected_dimensions:
        raise SourceSelectionError("source fixture must declare all four linguistic dimensions")

    dialogues = fixture.get("dialogues")
    if not isinstance(dialogues, list):
        raise SourceSelectionError("source fixture dialogues must be an array")
    by_id: dict[str, Mapping[str, Any]] = {}
    for dialogue in dialogues:
        if not isinstance(dialogue, Mapping):
            raise SourceSelectionError("Dialogue records must be objects")
        dialogue_id = dialogue.get("dialogue_id")
        if not isinstance(dialogue_id, str) or not dialogue_id or dialogue_id in by_id:
            raise SourceSelectionError("Dialogue IDs must be explicit and unique")
        by_id[dialogue_id] = dialogue
    unknown = set(requested_dialogue_ids) - set(by_id)
    if unknown:
        raise SourceSelectionError(f"unknown source Dialogue IDs: {sorted(unknown)}")

    selected = [by_id[value] for value in requested_dialogue_ids]
    turn_ids: list[str] = []
    turn_revisions: list[tuple[str, str]] = []
    segment_ids: list[str] = []
    segment_revisions: list[tuple[str, str]] = []
    dialogue_revisions: list[tuple[str, str]] = []
    snapshot_refs: list[tuple[str, str, str, str, str]] = []
    knowledge_refs: list[tuple[str, str, str]] = []
    event_refs: list[tuple[str, str, str]] = []
    attributions: list[SourceAttribution] = []

    for dialogue in selected:
        dialogue_id = str(dialogue["dialogue_id"])
        dialogue_revision = dialogue.get("dialogue_version")
        if not isinstance(dialogue_revision, str) or not dialogue_revision:
            raise SourceSelectionError(f"{dialogue_id}: exact Dialogue revision is missing")
        dialogue_revisions.append((dialogue_id, dialogue_revision))
        _validate_dialogue(dialogue, dialogue_id, fixture_git_blob_sha,
                           turn_ids, turn_revisions, segment_ids,
                           segment_revisions, snapshot_refs,
                           knowledge_refs, event_refs, attributions,
                           expected_ai_review_status=expected_ai_review_status,
                           attribution_verification_status=expected_attribution_verification_status)

    snapshot = _canonical_json(fixture)
    content_sha = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()
    selection_id = "3e-source-" + hashlib.sha256(
        (fixture_git_blob_sha + "\0" + "\0".join(requested_dialogue_ids)
         + "\0" + content_sha).encode("utf-8")
    ).hexdigest()[:20]
    return SourceSelection(
        selection_id=selection_id,
        source_path=source_path,
        fixture_set_id=fixture["fixture_set_id"],
        fixture_schema_version=SOURCE_FIXTURE_SCHEMA,
        fixture_git_blob_sha=fixture_git_blob_sha,
        fixture_content_sha256=content_sha,
        source_revision=f"git-blob:{fixture_git_blob_sha}",
        dialogue_ids=requested_dialogue_ids,
        dialogue_revisions=tuple(dialogue_revisions),
        turn_ids=tuple(turn_ids),
        turn_revisions=tuple(turn_revisions),
        segment_ids=tuple(segment_ids),
        segment_revisions=tuple(segment_revisions),
        context_snapshot_refs=tuple(snapshot_refs),
        participant_knowledge_refs=tuple(knowledge_refs),
        status_event_refs=tuple(event_refs),
        source_attributions=tuple(attributions),
        fixture_origin=("AI_GENERATED" if source_profile == "AI_GENERATED" else "EXTERNAL_CORPUS"),
        fixture_creator_agent=("ChatGPT" if source_profile == "AI_GENERATED" else "MRMP"),
        original_references_status=("UNAVAILABLE_UNVERIFIED" if source_profile == "AI_GENERATED" else "AVAILABLE_PINNED_UPSTREAM_RECORDS"),
        eligibility_status=("ACCEPTED_BY_PROJECT_OWNER" if source_profile == "AI_GENERATED" else "APPROVED_BY_PROJECT_OWNER_FOR_INTERNAL_ARTICLE_COMPOSITION"),
        usage_scope=("INTERNAL_RESEARCH_ONLY" if source_profile == "AI_GENERATED" else "INTERNAL_ARTICLE_COMPOSITION"),
        fixture_review_status=("AI_REVIEWED_RESEARCH_ONLY" if source_profile == "AI_GENERATED" else "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION"),
        human_review_status="NOT_PERFORMED",
        linguistic_dimensions=DIMENSIONS,
        source_snapshot_json=snapshot,
    )


def _validate_dialogue(
    dialogue: Mapping[str, Any],
    dialogue_id: str,
    fixture_git_blob_sha: str,
    turn_ids: list[str],
    turn_revisions: list[tuple[str, str]],
    segment_ids: list[str],
    segment_revisions: list[tuple[str, str]],
    snapshot_refs: list[tuple[str, str, str, str, str]],
    knowledge_refs: list[tuple[str, str, str]],
    event_refs: list[tuple[str, str, str]],
    attributions: list[SourceAttribution],
    *,
    expected_ai_review_status: str = "AI_REVIEWED_RESEARCH_ONLY",
    attribution_verification_status: str = "UNVERIFIED",
) -> None:
    turns = dialogue.get("turns")
    snapshots = dialogue.get("context_snapshots")
    knowledge = dialogue.get("participant_knowledge_records")
    if not isinstance(turns, list) or not turns:
        raise SourceSelectionError(f"{dialogue_id}: Turns are missing")
    if not isinstance(snapshots, list) or len(snapshots) != len(turns) + 1:
        raise SourceSelectionError(f"{dialogue_id}: complete initial/after-Turn Context Snapshots are required")
    if not isinstance(knowledge, list):
        raise SourceSelectionError(f"{dialogue_id}: Participant Knowledge records are missing")

    turn_map: dict[str, Mapping[str, Any]] = {}
    pattern_map: dict[str, tuple[Mapping[str, Any], Mapping[str, Any]]] = {}
    local_segments: set[str] = set()
    local_events: set[str] = set()
    local_knowledge: set[str] = set()
    for turn in turns:
        if not isinstance(turn, Mapping):
            raise SourceSelectionError(f"{dialogue_id}: Turn records must be objects")
        turn_id = turn.get("turn_id")
        if not isinstance(turn_id, str) or not turn_id or turn_id in turn_map:
            raise SourceSelectionError(f"{dialogue_id}: Turn IDs must be explicit and unique")
        turn_map[turn_id] = turn
        turn_ids.append(turn_id)
        origin = turn.get("provenance")
        if not isinstance(origin, Mapping) or not isinstance(origin.get("source_id"), str) or not origin.get("source_id"):
            raise SourceSelectionError(f"{turn_id}: reported source attribution is incomplete")
        reported_origin = origin.get("origin")
        if not isinstance(reported_origin, str) or not reported_origin:
            raise SourceSelectionError(f"{turn_id}: reported source origin is missing")
        upstream_blob = origin.get("source_git_blob_sha")
        upstream_commit = origin.get("source_commit")
        turn_revision = (
            f"mrmp:{upstream_commit}:{upstream_blob}"
            if isinstance(upstream_commit, str) and upstream_commit
            and isinstance(upstream_blob, str) and len(upstream_blob) == 40
            else f"fixture-blob:{fixture_git_blob_sha}"
        )
        turn_revisions.append((turn_id, turn_revision))
        attributions.append(SourceAttribution(
            dialogue_id=dialogue_id,
            turn_id=turn_id,
            source_id=origin["source_id"],
            reported_origin=reported_origin,
            verification_status=attribution_verification_status,
        ))
        patterns = turn.get("candidate_patterns")
        if not isinstance(patterns, list) or not patterns:
            raise SourceSelectionError(f"{turn_id}: candidate Patterns are missing")
        for pattern in patterns:
            if not isinstance(pattern, Mapping):
                raise SourceSelectionError(f"{turn_id}: Pattern records must be objects")
            pattern_id = pattern.get("pattern_id")
            utterance = pattern.get("utterance")
            if not isinstance(pattern_id, str) or not pattern_id or pattern_id in pattern_map:
                raise SourceSelectionError(f"{turn_id}: Pattern IDs must be explicit and unique")
            if not isinstance(utterance, str) or not utterance:
                raise SourceSelectionError(f"{pattern_id}: source utterance is missing")
            segments = pattern.get("utterance_segments")
            if not isinstance(segments, list) or not segments:
                raise SourceSelectionError(f"{pattern_id}: exact source Segments are required")
            texts: list[str] = []
            seen_sequence: list[int] = []
            for segment in segments:
                if not isinstance(segment, Mapping):
                    raise SourceSelectionError(f"{pattern_id}: Segment records must be objects")
                segment_id = segment.get("segment_id")
                sequence = segment.get("sequence_index")
                text = segment.get("text")
                if not isinstance(segment_id, str) or not segment_id or segment_id in local_segments:
                    raise SourceSelectionError(f"{pattern_id}: Segment IDs must be explicit and unique")
                if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
                    raise SourceSelectionError(f"{segment_id}: sequence_index must be a positive integer")
                if not isinstance(text, str) or not text:
                    raise SourceSelectionError(f"{segment_id}: exact source text is required")
                if segment.get("human_review_status") != "NOT_PERFORMED":
                    raise SourceSelectionError(f"{segment_id}: Human Review status cannot be promoted")
                if segment.get("ai_review_status") != expected_ai_review_status:
                    raise SourceSelectionError(f"{segment_id}: source-specific AI review status is invalid")
                local_segments.add(segment_id)
                segment_ids.append(segment_id)
                segment_revisions.append((segment_id, turn_revision))
                texts.append(text)
                seen_sequence.append(sequence)
            if seen_sequence != sorted(seen_sequence) or len(seen_sequence) != len(set(seen_sequence)):
                raise SourceSelectionError(f"{pattern_id}: Segment order must be explicit and unique")
            if "".join(texts) != utterance:
                raise SourceSelectionError(f"{pattern_id}: Segments do not reconstruct the exact source utterance")
            pattern_map[pattern_id] = (turn, pattern)

    snapshot_map: dict[str, Mapping[str, Any]] = {}
    for snapshot in snapshots:
        if not isinstance(snapshot, Mapping):
            raise SourceSelectionError(f"{dialogue_id}: Context Snapshot records must be objects")
        snapshot_id = snapshot.get("context_snapshot_id")
        revision = snapshot.get("snapshot_revision")
        if not isinstance(snapshot_id, str) or not snapshot_id or snapshot_id in snapshot_map:
            raise SourceSelectionError(f"{dialogue_id}: Context Snapshot IDs must be explicit and unique")
        if not isinstance(revision, str) or not revision:
            raise SourceSelectionError(f"{snapshot_id}: Context Snapshot revision is missing")
        if snapshot.get("dialogue_id") != dialogue_id or snapshot.get("dialogue_revision") != dialogue.get("dialogue_version"):
            raise SourceSelectionError(f"{snapshot_id}: Context Snapshot Dialogue lineage mismatch")
        if snapshot.get("review_status") != "NEEDS_REVIEW" or snapshot.get("staleness_status") != "CURRENT":
            raise SourceSelectionError(f"{snapshot_id}: Context Snapshot review/staleness status is invalid")
        snapshot_map[snapshot_id] = snapshot
        snapshot_refs.append((dialogue_id, snapshot_id, revision,
                              snapshot["review_status"], snapshot["staleness_status"]))

    if len(knowledge) != len({row.get("knowledge_ref_id") for row in knowledge if isinstance(row, Mapping)}):
        raise SourceSelectionError(f"{dialogue_id}: Participant Knowledge IDs are duplicated")
    for row in knowledge:
        if not isinstance(row, Mapping):
            raise SourceSelectionError(f"{dialogue_id}: Participant Knowledge records must be objects")
        ref_id = row.get("knowledge_ref_id")
        participant_id = row.get("participant_id")
        if not isinstance(ref_id, str) or not ref_id or not isinstance(participant_id, str) or not participant_id:
            raise SourceSelectionError(f"{dialogue_id}: Participant Knowledge identity is incomplete")
        if row.get("review_status") != "NEEDS_REVIEW":
            raise SourceSelectionError(f"{ref_id}: Participant Knowledge review status cannot be promoted")
        local_knowledge.add(ref_id)
        knowledge_refs.append((dialogue_id, ref_id, participant_id))

    for turn_id, turn in turn_map.items():
        before_id = turn.get("context_before_snapshot_id")
        if before_id not in snapshot_map:
            raise SourceSelectionError(f"{turn_id}: Context-before Snapshot reference is missing")
        updates = turn.get("state_updates")
        if not isinstance(updates, list):
            raise SourceSelectionError(f"{turn_id}: Context state updates must be explicit")
        for update in updates:
            if not isinstance(update, Mapping):
                raise SourceSelectionError(f"{turn_id}: Context state update must be an object")
            evidence = update.get("status_evidence")
            if not isinstance(evidence, Mapping):
                raise SourceSelectionError(f"{turn_id}: Context status evidence is missing")
            event_id = evidence.get("status_event_id")
            source_turn_id = evidence.get("source_turn_id")
            pattern_id = evidence.get("source_pattern_id")
            segment_id = evidence.get("source_utterance_segment_id")
            if not all(isinstance(value, str) and value for value in (
                event_id, source_turn_id, pattern_id, segment_id
            )):
                raise SourceSelectionError(f"{turn_id}: Context status evidence lineage is incomplete")
            if source_turn_id not in turn_map or pattern_id not in pattern_map:
                raise SourceSelectionError(f"{event_id}: Context evidence references an unknown Turn/Pattern")
            pattern_turn, _ = pattern_map[pattern_id]
            if pattern_turn.get("turn_id") != source_turn_id:
                raise SourceSelectionError(f"{event_id}: Pattern and source Turn do not match")
            pattern_segments = {
                segment.get("segment_id") for segment in pattern_map[pattern_id][1]["utterance_segments"]
            }
            if segment_id not in pattern_segments:
                raise SourceSelectionError(f"{event_id}: Context evidence references an unknown Segment")
            if evidence.get("review_status") != "NEEDS_REVIEW":
                raise SourceSelectionError(f"{event_id}: Context status evidence review status cannot be promoted")
            if evidence.get("new_status") != update.get("status"):
                raise SourceSelectionError(f"{event_id}: Context status evidence disagrees with state update")
            if event_id in local_events:
                raise SourceSelectionError(f"{event_id}: Context status event IDs must be unique")
            local_events.add(event_id)
            event_refs.append((dialogue_id, event_id, source_turn_id))

    for snapshot_id, snapshot in snapshot_map.items():
        for ref_id in snapshot.get("participant_knowledge_refs", []):
            if ref_id not in local_knowledge:
                raise SourceSelectionError(f"{snapshot_id}: missing Participant Knowledge lineage {ref_id}")
        for event_id in snapshot.get("source_status_event_ids", []):
            if event_id not in local_events:
                raise SourceSelectionError(f"{snapshot_id}: missing Context status event lineage {event_id}")
        if not isinstance(snapshot.get("context_item_states"), list):
            raise SourceSelectionError(f"{snapshot_id}: Context Item state list is missing")


def _build_mrmp_article_dialogue(
    dialogue_id: str,
    record_entry: Mapping[str, Any],
    selected_utterance_ids: tuple[int, ...],
    source_commit: str,
) -> dict[str, Any]:
    record = record_entry.get("record")
    source_path = record_entry.get("source_path")
    source_blob_sha = record_entry.get("source_git_blob_sha")
    if not isinstance(record, Mapping) or record.get("dialogue_id") != dialogue_id:
        raise SourceSelectionError(f"{dialogue_id}: pinned MRMP source record is missing or mismatched")
    if not isinstance(source_path, str) or not source_path or not isinstance(source_blob_sha, str) or len(source_blob_sha) != 40:
        raise SourceSelectionError(f"{dialogue_id}: upstream source path/blob provenance is incomplete")
    utterances = record.get("utterances")
    participants = record.get("interlocutors")
    if not isinstance(utterances, list) or not isinstance(participants, list):
        raise SourceSelectionError(f"{dialogue_id}: MRMP dialogue schema is incomplete")
    utterance_by_id = {
        row.get("utterance_id"): row for row in utterances if isinstance(row, Mapping)
    }
    if any(value not in utterance_by_id for value in selected_utterance_ids):
        raise SourceSelectionError(f"{dialogue_id}: selected MRMP utterance ID does not exist")
    dialogue_revision = f"mrmp:{source_commit}:{source_blob_sha}"
    snapshots: list[dict[str, Any]] = []
    turns: list[dict[str, Any]] = []
    context_states: list[dict[str, str]] = []
    source_event_ids: list[str] = []
    initial_snapshot_id = f"{dialogue_id}-MRMP-S00"

    def snapshot(snapshot_id: str, *, after_turn_id: str | None, before_turn_id: str | None, boundary: str):
        return {
            "context_snapshot_id": snapshot_id,
            "snapshot_revision": dialogue_revision,
            "dialogue_id": dialogue_id,
            "dialogue_revision": dialogue_revision,
            "event_sequence_boundary": boundary,
            "before_turn_id": before_turn_id,
            "after_turn_id": after_turn_id,
            "context_item_states": [dict(row) for row in context_states],
            "participant_knowledge_refs": [],
            "source_status_event_ids": list(source_event_ids),
            "source_refs": [
                {"entity_type": "MRMP_DIALOGUE", "entity_id": dialogue_id},
                *([{"entity_type": "MRMP_TURN", "entity_id": after_turn_id}] if after_turn_id else []),
            ],
            "policy_version": "MRMP-SOURCE-OBSERVATION-1.0",
            "review_status": "NEEDS_REVIEW",
            "staleness_status": "CURRENT",
        }

    first_turn_id = f"{dialogue_id}-U{selected_utterance_ids[0]:04d}"
    snapshots.append(snapshot(
        initial_snapshot_id,
        after_turn_id=None,
        before_turn_id=first_turn_id,
        boundary="BEFORE_FIRST_SELECTED_UTTERANCE",
    ))
    previous_snapshot_id = initial_snapshot_id

    for sequence_index, utterance_id in enumerate(selected_utterance_ids, start=1):
        source_utterance = utterance_by_id[utterance_id]
        speaker_id = source_utterance.get("interlocutor_id")
        utterance_text = source_utterance.get("text")
        mention_to = source_utterance.get("mention_to", [])
        if speaker_id not in participants or not isinstance(utterance_text, str) or not utterance_text:
            raise SourceSelectionError(f"{dialogue_id}#{utterance_id}: exact source utterance/speaker is invalid")
        if not isinstance(mention_to, list) or any(value not in participants for value in mention_to):
            raise SourceSelectionError(f"{dialogue_id}#{utterance_id}: mention_to contains an unknown participant")

        turn_id = f"{dialogue_id}-U{utterance_id:04d}"
        pattern_id = f"{turn_id}-P01"
        segment_id = f"{pattern_id}-S01"
        context_item_id = f"MRMP-OBSERVED-UTTERANCE:{dialogue_id}:{utterance_id}"
        event_id = f"MRMP-OBSERVED-EVENT:{dialogue_id}:{utterance_id}"
        after_snapshot_id = f"{dialogue_id}-MRMP-S{sequence_index:02d}"
        source_id = f"{source_path}#utterances[{utterance_id}]"
        segment = {
            "segment_id": segment_id,
            "sequence_index": 1,
            "text": utterance_text,
            "review_status": "NEEDS_REVIEW",
            "ai_review_status": "NOT_PERFORMED",
            "human_review_status": "NOT_PERFORMED",
        }
        pattern = {
            "pattern_id": pattern_id,
            "utterance": utterance_text,
            "relation": "exact_mrmp_corpus_utterance",
            "utterance_segments": [segment],
            "segment_boundary_review_status": "NEEDS_REVIEW",
            "ai_review_status": "NOT_PERFORMED",
            "human_review_status": "NOT_PERFORMED",
        }
        status_evidence = {
            "status_event_id": event_id,
            "event_type": "INFORMATION_PROVIDED",
            "evidence_kind": "CONTEXT_STATUS_EVENT",
            "policy_version": "context-policy-v1",
            "source_turn_id": turn_id,
            "source_pattern_id": pattern_id,
            "source_utterance_segment_id": segment_id,
            "actor_participant_ids": [speaker_id],
            "recipient_participant_ids": [],
            "status_scope": "PARTICIPANT_SPECIFIC",
            "review_status": "NEEDS_REVIEW",
            "previous_status": None,
            "new_status": "ASSERTED",
            "evidence_refs": [
                {"entity_type": "MRMP_DIALOGUE", "entity_id": dialogue_id},
                {"entity_type": "MRMP_UTTERANCE", "entity_id": str(utterance_id)},
            ],
        }
        update = {
            "context_item_id": context_item_id,
            "type": "INFORMATION",
            "status": "ASSERTED",
            "speaker_id": speaker_id,
            "utterance_id": utterance_id,
            "mention_to": list(mention_to),
            "source_record_path": source_path,
            "source_record_blob_sha": source_blob_sha,
            "status_evidence": status_evidence,
        }
        turns.append({
            "turn_id": turn_id,
            "sequence_index": sequence_index,
            "speaker_id": speaker_id,
            "addressee_id": mention_to[0] if len(mention_to) == 1 else None,
            "communicative_intent": "OBSERVED_MRMP_CORPUS_UTTERANCE",
            "expected_response_function": "NOT_INFERRED",
            "context_before_turn": "Only the explicitly selected earlier source utterances in this same dialogue are in scope.",
            "reply_to_turn_ids": [],
            "depends_on_turn_ids": [],
            "state_updates": [update],
            "candidate_patterns": [pattern],
            "context_before_snapshot_id": previous_snapshot_id,
            "context_before_snapshot_revision": dialogue_revision,
            "ai_review_status": "NOT_PERFORMED",
            "human_review_status": "NOT_PERFORMED",
            "provenance": {
                "origin": "MRMP CC BY-SA 4.0 corpus; source record pinned to upstream commit",
                "source_id": source_id,
                "source_path": source_path,
                "source_git_blob_sha": source_blob_sha,
                "source_commit": source_commit,
                "utterance_id": utterance_id,
            },
        })
        context_states.append({
            "context_item_id": context_item_id,
            "status": "ASSERTED",
            "latest_status_event_id": event_id,
        })
        source_event_ids.append(event_id)
        snapshots.append(snapshot(
            after_snapshot_id,
            after_turn_id=turn_id,
            before_turn_id=(
                f"{dialogue_id}-U{selected_utterance_ids[sequence_index]:04d}"
                if sequence_index < len(selected_utterance_ids) else None
            ),
            boundary=f"AFTER_{turn_id}",
        ))
        previous_snapshot_id = after_snapshot_id

    return {
        "dialogue_id": dialogue_id,
        "dialogue_version": dialogue_revision,
        "title": f"MRMP {dialogue_id} selected source utterances",
        "setting": "Pinned excerpt selection from one MRMP Family dialogue; no event or continuity beyond the source record is inferred.",
        "participants": [{"participant_id": value, "role": "MRMP_INTERLOCUTOR"} for value in participants],
        "initial_context": {
            "source_corpus": "MRMP 1.0.0",
            "source_dialogue_type": record.get("dialogue_type"),
            "relationship_participants": list(record.get("relationship", [])),
            "scope": "Selected exact utterances only; no cross-dialogue event continuity is asserted.",
        },
        "turn_order": [row["turn_id"] for row in turns],
        "turns": turns,
        "dialogue_state_transitions": [],
        "initial_context_snapshot_id": initial_snapshot_id,
        "initial_context_snapshot_revision": dialogue_revision,
        "participant_knowledge_records": [],
        "context_snapshots": snapshots,
        "research_annotations": [],
    }


def load_mrmp_source_selection(
    dialogue_ids: Sequence[str],
    utterance_ids_by_dialogue: Mapping[str, Sequence[int]],
    fixture_path: str = MRMP_SOURCE_FIXTURE_PATH,
) -> SourceSelection:
    """Load Project-Owner-approved MRMP excerpts as an Article source selection.

    Only the pinned MRMP 1.0.0 source records embedded in the existing derived
    fixture are available to this adapter. Every selected utterance must be
    named explicitly; no full-dialogue or cross-dialogue scope is inferred.
    """
    if fixture_path.replace("\\", "/") != MRMP_SOURCE_FIXTURE_PATH:
        raise SourceSelectionError("MRMP source path is outside the exact approved fixture allowlist")
    if dialogue_ids is None or isinstance(dialogue_ids, (str, bytes)):
        raise SourceSelectionError("MRMP Dialogue IDs must be supplied explicitly")
    requested = tuple(dialogue_ids)
    if not requested or any(not isinstance(value, str) or not value for value in requested):
        raise SourceSelectionError("an explicit non-empty MRMP Dialogue ID sequence is required")
    if len(requested) != len(set(requested)):
        raise SourceSelectionError("duplicate MRMP Dialogue IDs are not allowed")
    if not isinstance(utterance_ids_by_dialogue, Mapping) or set(utterance_ids_by_dialogue) != set(requested):
        raise SourceSelectionError("explicit utterance IDs are required for every selected MRMP Dialogue")

    path = Path(fixture_path)
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise SourceSelectionError(f"approved MRMP source fixture is unavailable: {fixture_path}") from exc
    actual_blob_sha = _git_blob_sha(raw_bytes)
    if actual_blob_sha != MRMP_SOURCE_FIXTURE_GIT_BLOB_SHA:
        raise SourceSelectionError("approved MRMP source fixture changed; stop for Project Owner source re-approval")
    try:
        source_package = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceSelectionError("MRMP source fixture is not valid UTF-8 JSON") from exc

    if (
        source_package.get("fixture_id") != "ECP-MC-MRMP-CONTEXT-BRIDGE-DERIVED-01"
        or source_package.get("release_status") != "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION"
    ):
        raise SourceSelectionError("MRMP source package identity/Article approval status mismatch")
    corpus = source_package.get("source_corpus", {})
    if (
        corpus.get("revision", {}).get("git_commit") != MRMP_SOURCE_COMMIT
        or corpus.get("revision", {}).get("version") != "1.0.0"
        or corpus.get("license", {}).get("identifier") != "CC BY-SA 4.0"
    ):
        raise SourceSelectionError("MRMP source revision/license does not match the approved source profile")
    authorization = source_package.get("project_scope_amendment", {})
    if "approved MRMP" not in authorization.get("owner_authorization", ""):
        raise SourceSelectionError("MRMP Project Owner Article-source approval is missing")
    records = source_package.get("article_source_records", {})
    if records.get("source_revision") != MRMP_SOURCE_COMMIT:
        raise SourceSelectionError("embedded MRMP records are not pinned to the approved upstream commit")
    raw_dialogues = records.get("dialogues", {})
    speaker_metadata = records.get("speaker_relationship_records")
    artifact_blobs = {
        row.get("path"): row.get("git_blob_sha")
        for row in source_package.get("source_artifacts", [])
        if isinstance(row, Mapping)
    }
    if (
        not isinstance(speaker_metadata, Mapping)
        or speaker_metadata.get("source_path") not in artifact_blobs
        or speaker_metadata.get("source_git_blob_sha") != artifact_blobs.get(speaker_metadata.get("source_path"))
        or not isinstance(speaker_metadata.get("records"), Mapping)
    ):
        raise SourceSelectionError("MRMP reciprocal speaker metadata is not pinned to its upstream source blob")
    selected_dialogues = []
    for dialogue_id in requested:
        entry = raw_dialogues.get(dialogue_id)
        if not isinstance(entry, Mapping):
            raise SourceSelectionError(f"{dialogue_id}: MRMP Dialogue is not included in the approved source package")
        if (
            entry.get("source_path") not in artifact_blobs
            or entry.get("source_git_blob_sha") != artifact_blobs.get(entry.get("source_path"))
        ):
            raise SourceSelectionError(f"{dialogue_id}: embedded MRMP Dialogue does not match its pinned upstream blob record")
        utterance_ids = utterance_ids_by_dialogue[dialogue_id]
        if not isinstance(utterance_ids, (tuple, list)) or not utterance_ids:
            raise SourceSelectionError(f"{dialogue_id}: explicit non-empty utterance ID selection is required")
        normalized_ids = tuple(utterance_ids)
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in normalized_ids):
            raise SourceSelectionError(f"{dialogue_id}: utterance IDs must be non-negative integers")
        if len(normalized_ids) != len(set(normalized_ids)) or normalized_ids != tuple(sorted(normalized_ids)):
            raise SourceSelectionError(f"{dialogue_id}: utterance IDs must be unique and in source order")
        selected_dialogues.append(_build_mrmp_article_dialogue(
            dialogue_id, entry, normalized_ids, MRMP_SOURCE_COMMIT,
        ))

    fixture = {
        "fixture_schema_version": SOURCE_FIXTURE_SCHEMA,
        "fixture_set_id": "MRMP-CORPUS-1.0.0",
        "release_status": "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION",
        "usage_scope": "INTERNAL_ARTICLE_COMPOSITION",
        "source_corpus": corpus,
        "project_scope_amendment": authorization,
        "source_package_git_blob_sha": actual_blob_sha,
        "speaker_relationship_records": speaker_metadata,
        "review_policy": {
            "review_status": "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION",
            "reviewer_type": "PROJECT_OWNER",
            "human_review_status": "NOT_PERFORMED",
            "linguistic_review_status": "NOT_PERFORMED",
            "player_facing_approval_status": "NOT_APPROVED",
            "benchmark_approval_status": "NOT_APPROVED",
        },
        "evaluation_policy": {
            "dimensions": ["Grammar", "Naturalness", "Context", "Meaning"],
            "statuses": ["Good", "Acceptable", "Needs improvement", "Unverified"],
            "initial_dimension_status": "Unverified",
            "ai_review_does_not_change_dimension_status": True,
        },
        "dialogues": selected_dialogues,
    }
    return _build_selection(
        fixture,
        requested,
        actual_blob_sha,
        source_profile="MRMP",
        source_path=MRMP_SOURCE_FIXTURE_PATH,
    )
