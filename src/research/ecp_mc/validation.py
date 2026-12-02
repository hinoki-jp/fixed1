"""Structural invariants only; never claims linguistic correctness."""
from __future__ import annotations
from .composition_workspace import CompositionWorkspace

def validate_workspace(workspace: CompositionWorkspace) -> list[str]:
    issues: list[str] = []
    token_ids = [t.character_instance_id for t in workspace.tokens]
    if len(token_ids) != len(set(token_ids)):
        issues.append("duplicate character instance IDs")
    token_map = workspace.token_map()
    group_map = workspace.group_map()
    if len(group_map) != len(workspace.groups):
        issues.append("duplicate group IDs")
    if len(workspace.punctuation) != len({p.punctuation_instance_id for p in workspace.punctuation}):
        issues.append("duplicate punctuation instance IDs")
    try:
        ordered = workspace.ordered_instance_ids()
    except (KeyError, ValueError) as exc:
        issues.append(f"invalid composition order: {exc}")
        ordered = ()
    if len(ordered) != len(set(ordered)):
        issues.append("a character instance occurs more than once in the construction")
    if set(ordered) - set(token_map):
        issues.append("composition references unknown character instances")
    group_membership: dict[str, str] = {}
    for group in workspace.groups:
        if len(group.member_instance_ids) < 2 or len(group.member_instance_ids) != len(set(group.member_instance_ids)):
            issues.append(f"group {group.group_id} must contain at least two distinct instances")
        for member_id in group.member_instance_ids:
            if member_id in group_membership:
                issues.append(f"instance belongs to more than one group: {member_id}")
            group_membership[member_id] = group.group_id
    if workspace.mode == "SENTENCE_FIRST":
        if set(workspace.sentence_order) != {
            t.character_instance_id for t in workspace.tokens
            if t.current_location == "SENTENCE_SEQUENCE"
        }:
            issues.append("sentence order and token locations disagree")
        if workspace.groups or workspace.word_order:
            issues.append("sentence-first active state must not contain active word groups/order")
    else:
        if len(workspace.group_order) != len(set(workspace.group_order)):
            issues.append("duplicate group IDs in group order")
        if set(workspace.group_order) != {
            g.group_id for g in workspace.groups
        }:
            issues.append("group order and group inventory disagree")
        expected_atoms = set()
        for atom in workspace.word_order:
            try:
                kind, value = atom.split(":", 1)
            except ValueError:
                issues.append(f"malformed word-order atom: {atom!r}")
                continue
            if kind == "token":
                expected_atoms.add(value)
                if value not in token_map:
                    issues.append(f"unknown token atom: {value}")
            elif kind == "group":
                expected_atoms.add(value)
                if value not in group_map:
                    issues.append(f"unknown group atom: {value}")
            else:
                issues.append(f"unknown word-order atom type: {kind}")
        flattened = set(ordered)
        placed = {t.character_instance_id for t in workspace.tokens
                  if t.current_location != "SOURCE_POOL"}
        if flattened != placed:
            issues.append("word order, group membership and token locations disagree")
        for token in workspace.tokens:
            member_group = group_membership.get(token.character_instance_id)
            if member_group and token.current_location != "WORD_GROUP:" + member_group:
                issues.append(f"group member location mismatch: {token.character_instance_id}")
            if not member_group and token.current_location.startswith("WORD_GROUP:"):
                issues.append(f"token claims group membership without group relation: {token.character_instance_id}")
    for token in workspace.tokens:
        loc = token.current_location
        if loc == "SOURCE_POOL":
            if token.character_instance_id in ordered:
                issues.append(f"source-pool token is also placed: {token.character_instance_id}")
        elif loc == "SENTENCE_SEQUENCE":
            if workspace.mode != "SENTENCE_FIRST":
                issues.append("sentence-sequence location used outside sentence-first mode")
        elif loc == "WORD_SEQUENCE":
            if workspace.mode != "WORD_FIRST":
                issues.append("word-sequence location used outside word-first mode")
        elif loc.startswith("WORD_GROUP:"):
            group_id = loc.split(":", 1)[1]
            group = group_map.get(group_id)
            if not group or token.character_instance_id not in group.member_instance_ids:
                issues.append("word-group token membership is inconsistent")
        else:
            issues.append(f"unknown token location: {loc}")
    max_position = len(ordered)
    for punctuation in workspace.punctuation:
        if punctuation.position > max_position:
            issues.append(f"punctuation {punctuation.punctuation_instance_id} is beyond sequence end")
    if workspace.submission_status not in {"DRAFT", "SUBMITTED", "LEARNER_CONFIRMED", "REVISION_REQUIRED"}:
        issues.append("unknown submission status")
    if workspace.construction_status not in {"EMPTY", "IN_PROGRESS", "STRUCTURALLY_COMPLETE", "INCOMPLETE"}:
        issues.append("unknown construction status")
    return issues

def require_valid_workspace(workspace: CompositionWorkspace) -> None:
    issues = validate_workspace(workspace)
    if issues:
        raise ValueError("invalid workspace: " + "; ".join(issues))
