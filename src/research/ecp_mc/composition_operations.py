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

def create_workspace(inventory, mode: str = "WORD_FIRST") -> CompositionWorkspace:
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
    if workspace.mode == "SENTENCE_FIRST":
        ordered = list(workspace.sentence_order)
        if not 0 <= target_index <= len(ordered):
            raise IndexError("target index outside sentence sequence")
        ordered.insert(target_index, instance_id)
        tokens = tuple(t.with_location("SENTENCE_SEQUENCE") if t.character_instance_id == instance_id else t
                       for t in workspace.tokens)
        changes = {"sentence_order": tuple(ordered), "tokens": tokens}
    else:
        atoms = list(workspace.word_order)
        if not 0 <= target_index <= len(atoms):
            raise IndexError("target index outside word-first arrangement")
        atoms.insert(target_index, f"token:{instance_id}")
        tokens = tuple(t.with_location("WORD_SEQUENCE") if t.character_instance_id == instance_id else t
                       for t in workspace.tokens)
        changes = {"word_order": tuple(atoms), "tokens": tokens}
    return _finish(workspace, expected_revision, construction_status="IN_PROGRESS", **changes)

