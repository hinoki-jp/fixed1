"""Pure, revision-guarded workspace operations with atomic failure semantics."""
from __future__ import annotations
from dataclasses import replace
from uuid import uuid4
from .composition_workspace import CompositionWorkspace, WordGroup
from .models.character_token import CharacterTokenInstance
from .models.punctuation import PunctuationInstance
from .validation import require_valid_workspace

class StaleWorkspaceRevision(RuntimeError):
    pass

def _check(workspace: CompositionWorkspace, expected_revision: int) -> None:
    if workspace.revision != expected_revision:
        raise StaleWorkspaceRevision(
            f"stale workspace revision: expected {expected_revision}, current {workspace.revision}"
        )

def _finish(workspace: CompositionWorkspace, expected_revision: int, **changes) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    candidate = workspace.next_revision(**changes)
    require_valid_workspace(candidate)
    return candidate

def create_workspace(inventory, mode: str = "CHALLENGE") -> CompositionWorkspace:
    if mode not in {"WORD_FIRST", "SENTENCE_FIRST"}:
        raise ValueError("mode must be WORD_FIRST or SENTENCE_FIRST")
    workspace = CompositionWorkspace(
        workspace_id=str(uuid4()),
        session_id=inventory.session_id,
        fixture_revision=inventory.fixture_revision,
        mode=mode,
        tokens=inventory.tokens,
        punctuation=inventory.punctuation,
    )
    require_valid_workspace(workspace)
    return workspace

def place_instance(workspace: CompositionWorkspace, instance_id: str, target_index: int,
                   expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    token_map = workspace.token_map()
    token = token_map.get(instance_id)
    if token is None:
        raise KeyError(instance_id)
    if token.current_location != "SOURCE_POOL":
        raise ValueError("instance must be in SOURCE_POOL before placement")
    ordered = list(workspace.ordered_instance_ids())
    if not 0 <= target_index <= len(ordered):
        raise IndexError("target index outside construction")
    ordered.insert(target_index, instance_id)
    tokens = tuple(t.with_location(
        "SENTENCE_SEQUENCE" if workspace.mode == "SENTENCE_FIRST" else "WORD_SEQUENCE"
    ) if t.character_instance_id == instance_id else t for t in workspace.tokens)
    changes = ({"sentence_order": tuple(ordered), "tokens": tokens} if workspace.mode == "SENTENCE_FIRST"
               else {"word_order": tuple(f"token:{x}" for x in ordered if x in set(ordered)),
                     "tokens": tokens})
    # Preserve group atoms when inserting into a word-first construction.
    if workspace.mode == "WORD_FIRST":
        atoms = list(workspace.word_order)
        atoms.insert(target_index, f"token:{instance_id}")
        changes["word_order"] = tuple(atoms)
    return _finish(workspace, expected_revision, construction_status="IN_PROGRESS", **changes)

def remove_instance(workspace: CompositionWorkspace, instance_id: str,
                    expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    token = workspace.token_map().get(instance_id)
    if token is None:
        raise KeyError(instance_id)
    tokens = tuple(t.with_location("SOURCE_POOL") if t.character_instance_id == instance_id else t
                   for t in workspace.tokens)
    groups = []
    word_order = list(workspace.word_order)
    if workspace.mode == "SENTENCE_FIRST":
        order = tuple(x for x in workspace.sentence_order if x != instance_id)
        changes = {"sentence_order": order}
    else:
        new_groups = []
        for group in workspace.groups:
            members = tuple(x for x in group.member_instance_ids if x != instance_id)
            if members:
                new_groups.append(replace(group, member_instance_ids=members, revision=group.revision + 1))
            else:
                word_order = [a for a in word_order if a != f"group:{group.group_id}"]
        for group in new_groups:
            if instance_id in group.member_instance_ids:
                raise AssertionError("removed token remains in group")
        word_order = [a for a in word_order if a != f"token:{instance_id}"]
        changes = {"word_order": tuple(word_order), "groups": tuple(new_groups),
                   "group_order": tuple(g for g in workspace.group_order if any(x.group_id == g for x in new_groups))}
    return _finish(workspace, expected_revision, tokens=tokens, construction_status="IN_PROGRESS", **changes)

def create_group(workspace: CompositionWorkspace, member_instance_ids: tuple[str, ...] | list[str],
                 expected_revision: int, group_id: str | None = None) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    if workspace.mode != "WORD_FIRST":
        raise ValueError("groups are available only in WORD_FIRST mode")
    members = tuple(member_instance_ids)
    if len(members) < 2 or len(members) != len(set(members)):
        raise ValueError("a group requires at least two distinct instances")
    atoms = list(workspace.word_order)
    target_atoms = [f"token:{item}" for item in members]
    positions = [atoms.index(atom) for atom in target_atoms if atom in atoms]
    if len(positions) != len(members):
        raise ValueError("all group members must be individually placed in WORD_FIRST order")
    if positions != list(range(min(positions), min(positions) + len(positions))):
        raise ValueError("group members must be contiguous and in the supplied order")
    if [atoms[pos] for pos in positions] != target_atoms:
        raise ValueError("group members must follow their current visible order")
    gid = group_id or str(uuid4())
    if gid in workspace.group_map():
        raise ValueError("group ID already exists")
    insertion = min(positions)
    atoms = [atom for atom in atoms if atom not in set(target_atoms)]
    atoms.insert(insertion, f"group:{gid}")
    tokens = tuple(t.with_location(f"WORD_GROUP:{gid}") if t.character_instance_id in members else t
                   for t in workspace.tokens)
    group = WordGroup(gid, members)
    return _finish(workspace, expected_revision, tokens=tokens,
                   groups=workspace.groups + (group,), group_order=workspace.group_order + (gid,),
                   word_order=tuple(atoms), construction_status="IN_PROGRESS")

def ungroup(workspace: CompositionWorkspace, group_id: str,
            expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    if workspace.mode != "WORD_FIRST":
        raise ValueError("groups are available only in WORD_FIRST mode")
    group = workspace.group_map().get(group_id)
    if group is None:
        raise KeyError(group_id)
    atom = f"group:{group_id}"
    index = workspace.word_order.index(atom)
    atoms = list(workspace.word_order)
    atoms[index:index + 1] = [f"token:{item}" for item in group.member_instance_ids]
    tokens = tuple(t.with_location("WORD_SEQUENCE") if t.character_instance_id in group.member_instance_ids else t
                   for t in workspace.tokens)
    return _finish(workspace, expected_revision, tokens=tokens,
                   groups=tuple(g for g in workspace.groups if g.group_id != group_id),
                   group_order=tuple(g for g in workspace.group_order if g != group_id),
                   word_order=tuple(atoms), construction_status="IN_PROGRESS")

def reorder(workspace: CompositionWorkspace, ordered_refs: tuple[str, ...] | list[str],
            expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    requested = tuple(ordered_refs)
    current = workspace.sentence_order if workspace.mode == "SENTENCE_FIRST" else workspace.word_order
    if len(requested) != len(current) or set(requested) != set(current):
        raise ValueError("reorder must be a permutation of every currently placed item")
    changes = {"sentence_order": requested} if workspace.mode == "SENTENCE_FIRST" else {"word_order": requested}
    return _finish(workspace, expected_revision, construction_status="IN_PROGRESS", **changes)

def move_punctuation(workspace: CompositionWorkspace, punctuation_id: str, position: int,
                     expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    if not 0 <= position <= len(workspace.ordered_instance_ids()):
        raise IndexError("punctuation position outside construction")
    found = False
    punctuation = []
    for item in workspace.punctuation:
        if item.punctuation_instance_id == punctuation_id:
            found = True
            punctuation.append(replace(item, position=position))
        else:
            punctuation.append(item)
    if not found:
        raise KeyError(punctuation_id)
    return _finish(workspace, expected_revision, punctuation=tuple(punctuation))

def switch_mode(workspace: CompositionWorkspace, target_mode: str,
                expected_revision: int) -> CompositionWorkspace:
    _check(workspace, expected_revision)
    if target_mode not in {"WORD_FIRST", "SENTENCE_FIRST"}:
        raise ValueError("unknown composition mode")
    if target_mode == workspace.mode:
        return workspace
    ordered = workspace.ordered_instance_ids()
    if target_mode == "SENTENCE_FIRST":
        tokens = tuple(t.with_location("SENTENCE_SEQUENCE") if t.character_instance_id in set(ordered)
                       else t for t in workspace.tokens)
        history = workspace.mode_history + ("WORD_FIRST_GROUPS_RETAINED_IN_HISTORY",)
        candidate = workspace.next_revision(mode="SENTENCE_FIRST", tokens=tokens,
            sentence_order=ordered, groups=(), group_order=(), word_order=(), mode_history=history)
    else:
        # No linguistic word boundaries are inferred. Each existing token becomes an individual atom.
        tokens = tuple(t.with_location("WORD_SEQUENCE") if t.character_instance_id in set(ordered)
                       else t for t in workspace.tokens)
        history = workspace.mode_history + ("SENTENCE_FIRST_FLATTENED_TO_UNGROUPED_TOKENS",)
        candidate = workspace.next_revision(mode="WORD_FIRST", tokens=tokens,
            sentence_order=(), groups=(), group_order=(),
            word_order=tuple(f"token:{item}" for item in ordered), mode_history=history)
    require_valid_workspace(candidate)
    return candidate

def mark_incomplete(workspace: CompositionWorkspace, expected_revision: int) -> CompositionWorkspace:
    return _finish(workspace, expected_revision, construction_status="INCOMPLETE",
                   submission_status="DRAFT")

def submit(workspace: CompositionWorkspace, expected_revision: int,
           structurally_complete: bool = False) -> CompositionWorkspace:
    status = "STRUCTURALLY_COMPLETE" if structurally_complete else "INCOMPLETE"
    submission = "SUBMITTED" if structurally_complete else "DRAFT"
    return _finish(workspace, expected_revision, construction_status=status,
                   submission_status=submission)

def learner_confirm(workspace: CompositionWorkspace, expected_revision: int) -> CompositionWorkspace:
    if workspace.submission_status != "SUBMITTED":
        raise ValueError("only a submitted construction may be learner-confirmed")
    return _finish(workspace, expected_revision, submission_status="LEARNER_CONFIRMED")
