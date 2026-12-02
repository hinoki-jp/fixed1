"""Atomic, immutable and revision-guarded Composition Workspace operations."""
from __future__ import annotations
from dataclasses import replace
import json
from uuid import uuid4
from .composition_workspace import CompositionWorkspace, WordGroup
from .validation import require_valid_workspace

class StaleWorkspaceRevision(RuntimeError):
    pass

def _check(ws, expected):
    if ws.revision != expected:
        raise StaleWorkspaceRevision(f"expected revision {expected}, current revision {ws.revision}")

def _finish(ws, expected, **changes):
    _check(ws, expected)
    candidate = ws.next_revision(**changes)
    require_valid_workspace(candidate)
    return candidate

def create_workspace(inventory, mode="WORD_FIRST"):
    if mode not in {"WORD_FIRST", "SENTENCE_FIRST"}:
        raise ValueError("mode must be WORD_FIRST or SENTENCE_FIRST")
    ws = CompositionWorkspace(
        workspace_id=str(uuid4()), session_id=inventory.session_id,
        fixture_revision=inventory.fixture_revision, mode=mode,
        tokens=inventory.tokens, punctuation=inventory.punctuation,
        scenario_id=inventory.scenario_id, dialogue_id=inventory.dialogue_id,
        dialogue_revision=inventory.dialogue_revision, turn_id=inventory.turn_id,
        turn_revision=inventory.turn_revision, speaker_id=inventory.speaker_id,
        addressee_id=inventory.addressee_id, selected_pattern_id=inventory.selected_pattern_id,
        source_refs=inventory.source_refs, construction_history_ref=inventory.construction_history_ref,
        patterns=inventory.patterns)
    require_valid_workspace(ws)
    return ws

def place_instance(ws, instance_id, target_index, expected_revision):
    _check(ws, expected_revision)
    token = ws.token_map().get(instance_id)
    if token is None:
        raise KeyError(instance_id)
    if token.current_location != "SOURCE_POOL":
        raise ValueError("instance must be in SOURCE_POOL before placement")
    if ws.mode == "SENTENCE_FIRST":
        order = list(ws.sentence_order)
        if not 0 <= target_index <= len(order):
            raise IndexError("target index outside sentence sequence")
        order.insert(target_index, instance_id)
        key, value, location = "sentence_order", tuple(order), "SENTENCE_SEQUENCE"
    else:
        order = list(ws.word_order)
        if not 0 <= target_index <= len(order):
            raise IndexError("target index outside word-first arrangement")
        order.insert(target_index, "token:" + instance_id)
        key, value, location = "word_order", tuple(order), "WORD_SEQUENCE"
    tokens = tuple(t.with_location(location) if t.character_instance_id == instance_id else t
                   for t in ws.tokens)
    return _finish(ws, expected_revision, **{key:value, "tokens":tokens,
                   "construction_status":"IN_PROGRESS"})

def remove_instance(ws, instance_id, expected_revision):
    _check(ws, expected_revision)
    token = ws.token_map().get(instance_id)
    if token is None:
        raise KeyError(instance_id)
    if token.current_location == "SOURCE_POOL":
        raise ValueError("cannot remove an instance that is already in SOURCE_POOL")
    tokens = list(ws.tokens)
    for i, item in enumerate(tokens):
        if item.character_instance_id == instance_id:
            tokens[i] = item.with_location("SOURCE_POOL")
            break
    if ws.mode == "SENTENCE_FIRST":
        changes = {"sentence_order":tuple(x for x in ws.sentence_order if x != instance_id)}
    else:
        atoms, groups = list(ws.word_order), []
        for group in ws.groups:
            if instance_id not in group.member_instance_ids:
                groups.append(group)
                continue
            members = tuple(x for x in group.member_instance_ids if x != instance_id)
            atom = "group:" + group.group_id
            if len(members) == 1:
                atoms[atoms.index(atom)] = "token:" + members[0]
                for i, item in enumerate(tokens):
                    if item.character_instance_id == members[0]:
                        tokens[i] = item.with_location("WORD_SEQUENCE")
            elif members:
                groups.append(replace(group, member_instance_ids=members, revision=group.revision+1))
            else:
                atoms.remove(atom)
        atoms = [a for a in atoms if a != "token:" + instance_id]
        changes = {"word_order":tuple(atoms), "groups":tuple(groups),
                   "group_order":tuple(a.split(":",1)[1] for a in atoms if a.startswith("group:"))}
    return _finish(ws, expected_revision, tokens=tuple(tokens),
                   construction_status="IN_PROGRESS", **changes)

def create_group(ws, member_instance_ids, expected_revision, group_id=None):
    _check(ws, expected_revision)
    if ws.mode != "WORD_FIRST":
        raise ValueError("groups are available only in WORD_FIRST mode")
    members = tuple(member_instance_ids)
    if len(members) < 2 or len(members) != len(set(members)):
        raise ValueError("a group requires at least two distinct instances")
    atoms = list(ws.word_order)
    wanted = ["token:" + item for item in members]
    positions = [atoms.index(item) for item in wanted if item in atoms]
    if len(positions) != len(members):
        raise ValueError("all group members must be individually placed")
    if positions != list(range(min(positions), min(positions)+len(positions))):
        raise ValueError("group members must be contiguous")
    if [atoms[i] for i in positions] != wanted:
        raise ValueError("group members must follow current visible order")
    gid = group_id or str(uuid4())
    if gid in ws.group_map():
        raise ValueError("group ID already exists")
    index = min(positions)
    atoms = [a for a in atoms if a not in set(wanted)]
    atoms.insert(index, "group:" + gid)
    tokens = tuple(t.with_location("WORD_GROUP:" + gid) if t.character_instance_id in members else t
                   for t in ws.tokens)
    groups = ws.groups + (WordGroup(gid, members),)
    group_order = tuple(a.split(":",1)[1] for a in atoms if a.startswith("group:"))
    return _finish(ws, expected_revision, tokens=tokens, groups=groups,
                   group_order=group_order, word_order=tuple(atoms),
                   construction_status="IN_PROGRESS")

def ungroup(ws, group_id, expected_revision):
    _check(ws, expected_revision)
    if ws.mode != "WORD_FIRST":
        raise ValueError("groups are available only in WORD_FIRST mode")
    group = ws.group_map().get(group_id)
    if group is None:
        raise KeyError(group_id)
    atoms = list(ws.word_order)
    index = atoms.index("group:" + group_id)
    atoms[index:index+1] = ["token:" + item for item in group.member_instance_ids]
    members = set(group.member_instance_ids)
    tokens = tuple(t.with_location("WORD_SEQUENCE") if t.character_instance_id in members else t
                   for t in ws.tokens)
    groups = tuple(g for g in ws.groups if g.group_id != group_id)
    group_order = tuple(a.split(":",1)[1] for a in atoms if a.startswith("group:"))
    return _finish(ws, expected_revision, tokens=tokens, groups=groups,
                   group_order=group_order, word_order=tuple(atoms),
                   construction_status="IN_PROGRESS")

def reorder(ws, ordered_refs, expected_revision):
    _check(ws, expected_revision)
    requested = tuple(ordered_refs)
    current = ws.sentence_order if ws.mode == "SENTENCE_FIRST" else ws.word_order
    if len(requested) != len(current) or set(requested) != set(current):
        raise ValueError("reorder must be a permutation of all placed items")
    if ws.mode == "SENTENCE_FIRST":
        changes = {"sentence_order":requested}
    else:
        changes = {"word_order":requested,
                   "group_order":tuple(a.split(":",1)[1] for a in requested if a.startswith("group:"))}
    return _finish(ws, expected_revision, construction_status="IN_PROGRESS", **changes)

def place_punctuation(ws, punctuation_id, position, expected_revision):
    _check(ws, expected_revision)
    if not isinstance(position, int) or isinstance(position, bool) or not 0 <= position <= len(ws.ordered_instance_ids()):
        raise IndexError("punctuation position outside construction")
    found, items = False, []
    for item in ws.punctuation:
        if item.punctuation_instance_id == punctuation_id:
            if item.current_location != "PUNCTUATION_POOL":
                raise ValueError("punctuation must be in PUNCTUATION_POOL before placement")
            found = True
            items.append(replace(item, position=position, current_location="PUNCTUATION_SEQUENCE",
                                 revision=item.revision+1))
        else:
            items.append(item)
    if not found:
        raise KeyError(punctuation_id)
    return _finish(ws, expected_revision, punctuation=tuple(items))

def remove_punctuation(ws, punctuation_id, expected_revision):
    _check(ws, expected_revision)
    found, items = False, []
    for item in ws.punctuation:
        if item.punctuation_instance_id == punctuation_id:
            if item.current_location != "PUNCTUATION_SEQUENCE":
                raise ValueError("punctuation is not currently placed")
            found = True
            items.append(replace(item, position=0, current_location="PUNCTUATION_POOL",
                                 revision=item.revision+1))
        else:
            items.append(item)
    if not found:
        raise KeyError(punctuation_id)
    return _finish(ws, expected_revision, punctuation=tuple(items))

def move_punctuation(ws, punctuation_id, position, expected_revision):
    _check(ws, expected_revision)
    if not isinstance(position, int) or isinstance(position, bool) or not 0 <= position <= len(ws.ordered_instance_ids()):
        raise IndexError("punctuation position outside construction")
    found, items = False, []
    for item in ws.punctuation:
        if item.punctuation_instance_id == punctuation_id:
            found = True
            if item.current_location != "PUNCTUATION_SEQUENCE":\n                raise ValueError("punctuation must be placed before it can be moved")\n            items.append(replace(item, position=position, revision=item.revision+1))
        else:
            items.append(item)
    if not found:
        raise KeyError(punctuation_id)
    return _finish(ws, expected_revision, punctuation=tuple(items))

def switch_mode(ws, target_mode, expected_revision):
    _check(ws, expected_revision)
    if target_mode not in {"WORD_FIRST", "SENTENCE_FIRST"}:
        raise ValueError("unknown composition mode")
    if target_mode == ws.mode:
        return ws
    ordered = ws.ordered_instance_ids()
    placed = set(ordered)
    if target_mode == "SENTENCE_FIRST":
        snapshot = json.dumps({
            "groups":[{"group_id":g.group_id,"members":list(g.member_instance_ids),"revision":g.revision}
                      for g in ws.groups],
            "word_order":list(ws.word_order)
        }, ensure_ascii=False, sort_keys=True, separators=(",",":"))
        tokens = tuple(t.with_location("SENTENCE_SEQUENCE") if t.character_instance_id in placed else t
                       for t in ws.tokens)
        return _finish(ws, expected_revision, mode=target_mode, tokens=tokens,
            sentence_order=ordered, groups=(), group_order=(), word_order=(),
            mode_history=ws.mode_history+("WORD_FIRST_SNAPSHOT:"+snapshot,))
    snapshot = json.dumps({"sentence_order":list(ws.sentence_order)},
                          ensure_ascii=False, sort_keys=True, separators=(",",":"))
    tokens = tuple(t.with_location("WORD_SEQUENCE") if t.character_instance_id in placed else t
                   for t in ws.tokens)
    return _finish(ws, expected_revision, mode=target_mode, tokens=tokens,
        sentence_order=(), groups=(), group_order=(),
        word_order=tuple("token:"+item for item in ordered),
        mode_history=ws.mode_history+("SENTENCE_FIRST_SNAPSHOT:"+snapshot,))

def mark_incomplete(ws, expected_revision):
    return _finish(ws, expected_revision, construction_status="INCOMPLETE",
                   submission_status="DRAFT")

def submit(ws, expected_revision, structural_policy_passed=False):
    # Only a task-scoped structural policy may assert completeness. This is not
    # a grammatical, naturalness, contextual or semantic correctness verdict.
    status = "STRUCTURALLY_COMPLETE" if structural_policy_passed else "INCOMPLETE"
    submission = "SUBMITTED" if structural_policy_passed else "DRAFT"
    return _finish(ws, expected_revision, construction_status=status, submission_status=submission)

def learner_confirm(ws, expected_revision):
    if ws.submission_status != "SUBMITTED":
        raise ValueError("only a submitted construction may be learner-confirmed")
    return _finish(ws, expected_revision, submission_status="LEARNER_CONFIRMED")
