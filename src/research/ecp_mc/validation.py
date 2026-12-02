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
    punctuation_ids = [p.punctuation_instance_id for p in workspace.punctuation]
    if len(punctuation_ids) != len(set(punctuation_ids)):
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
        placed = {t.character_instance_id for t in workspace.tokens
                  if t.current_location == "SENTENCE_SEQUENCE"}
        if len(workspace.sentence_order) != len(set(workspace.sentence_order)) or set(workspace.sentence_order) != placed:
            issues.append("sentence order and token locations disagree")
        if workspace.groups or workspace.group_order or workspace.word_order:
            issues.append("sentence-first active state must not contain active word groups/order")
        if any(t.current_location not in {"SOURCE_POOL", "SENTENCE_SEQUENCE"} for t in workspace.tokens):
            issues.append("invalid token location in sentence-first mode")
    elif workspace.mode == "WORD_FIRST":
        if len(workspace.group_order) != len(set(workspace.group_order)):
            issues.append("duplicate group IDs in group order")
        actual_group_order = tuple(a.split(":", 1)[1] for a in workspace.word_order if a.startswith("group:"))
        if actual_group_order != workspace.group_order:
            issues.append("group_order does not match word-order group atoms")
        if set(workspace.group_order) != set(group_map):
            issues.append("group order and group inventory disagree")
        atom_ids = list(workspace.word_order)
        if len(atom_ids) != len(set(atom_ids)):
            issues.append("duplicate atoms in word order")
        placed = {t.character_instance_id for t in workspace.tokens
                  if t.current_location != "SOURCE_POOL"}
        if set(ordered) != placed:
            issues.append("word order, group membership and token locations disagree")
        for token in workspace.tokens:
            group_id = group_membership.get(token.character_instance_id)
            if group_id and token.current_location != "WORD_GROUP:" + group_id:
                issues.append(f"group member location mismatch: {token.character_instance_id}")
            if not group_id and token.current_location == "WORD_GROUP":
                issues.append(f"token has an unqualified group location: {token.character_instance_id}")
            if not group_id and token.current_location.startswith("WORD_GROUP:"):
                issues.append(f"token claims group membership without group relation: {token.character_instance_id}")
            if not group_id and token.current_location not in {"SOURCE_POOL", "WORD_SEQUENCE"}:
                issues.append(f"invalid token location in word-first mode: {token.character_instance_id}")
    else:
        issues.append(f"unknown composition mode: {workspace.mode}")

    for token in workspace.tokens:
        if token.current_location == "SOURCE_POOL" and token.character_instance_id in ordered:
            issues.append(f"source-pool token is also placed: {token.character_instance_id}")
    for punctuation in workspace.punctuation:
        if punctuation.position > len(ordered):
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
