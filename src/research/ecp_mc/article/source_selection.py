"""Fail-closed source selection for the single Project-Owner-approved 3E fixture."""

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
) -> SourceSelection:
    """Build a selection from already-read source data; private for focused fault tests."""
    if not isinstance(fixture, Mapping):
        raise SourceSelectionError("fixture root must be an object")
    if fixture_git_blob_sha != SOURCE_FIXTURE_GIT_BLOB_SHA:
        raise SourceSelectionError("fixture revision is not the owner-approved immutable revision")
    if fixture.get("fixture_schema_version") != SOURCE_FIXTURE_SCHEMA:
        raise SourceSelectionError("unsupported source fixture schema")
    if fixture.get("fixture_set_id") != SOURCE_FIXTURE_SET_ID:
        raise SourceSelectionError("source fixture identity mismatch")
    if fixture.get("release_status") != "AI_REVIEWED_RESEARCH_ONLY":
        raise SourceSelectionError("source fixture is not classified AI_REVIEWED_RESEARCH_ONLY")
    usage_scope = fixture.get("usage_scope")
    if not isinstance(usage_scope, str) or "Research-only" not in usage_scope:
        raise SourceSelectionError("source fixture Research-only use-scope metadata is missing")
    review_policy = fixture.get("review_policy")
    if not isinstance(review_policy, Mapping):
        raise SourceSelectionError("source fixture review policy is missing")
    if (
        review_policy.get("review_status") != "AI_REVIEWED_RESEARCH_ONLY"
        or review_policy.get("reviewer_type") != "AI"
        or review_policy.get("human_review_status") != "NOT_PERFORMED"
        or review_policy.get("player_facing_approval_status") != "NOT_APPROVED"
        or review_policy.get("benchmark_approval_status") != "NOT_APPROVED"
    ):
        raise SourceSelectionError("source fixture review/approval metadata is contradictory")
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
                           knowledge_refs, event_refs, attributions)

    snapshot = _canonical_json(fixture)
    content_sha = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()
    selection_id = "3e-source-" + hashlib.sha256(
        (fixture_git_blob_sha + "\0" + "\0".join(requested_dialogue_ids)).encode("utf-8")
    ).hexdigest()[:20]
    return SourceSelection(
        selection_id=selection_id,
        source_path=SOURCE_FIXTURE_PATH,
        fixture_set_id=SOURCE_FIXTURE_SET_ID,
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
        fixture_origin=OWNER_SOURCE_ORIGIN,
        fixture_creator_agent=OWNER_SOURCE_CREATOR,
        original_references_status=OWNER_ORIGINAL_REFERENCES,
        eligibility_status=OWNER_ELIGIBILITY,
        usage_scope=INTERNAL_USE_SCOPE,
        fixture_review_status="AI_REVIEWED_RESEARCH_ONLY",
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
        # The fixture has no independent Turn revision field; pin it to the immutable fixture revision.
        turn_revisions.append((turn_id, f"fixture-blob:{fixture_git_blob_sha}"))
        origin = turn.get("provenance")
        if not isinstance(origin, Mapping) or not isinstance(origin.get("source_id"), str) or not origin.get("source_id"):
            raise SourceSelectionError(f"{turn_id}: reported source attribution is incomplete")
        reported_origin = origin.get("origin")
        if not isinstance(reported_origin, str) or not reported_origin:
            raise SourceSelectionError(f"{turn_id}: reported source origin is missing")
        attributions.append(SourceAttribution(
            dialogue_id=dialogue_id,
            turn_id=turn_id,
            source_id=origin["source_id"],
            reported_origin=reported_origin,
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
                if segment.get("ai_review_status") != "AI_REVIEWED_RESEARCH_ONLY":
                    raise SourceSelectionError(f"{segment_id}: AI research-only review status is required")
                local_segments.add(segment_id)
                segment_ids.append(segment_id)
                segment_revisions.append((segment_id, f"fixture-blob:{fixture_git_blob_sha}"))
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
