"""Dialogue Thread/Branch operations with revision-pinned ancestry and no implicit Context copy."""
from __future__ import annotations

from dataclasses import replace

from .models.context_bridge import ContextBridge
from .models.dialogue_thread import DialogueThread, DialogueThreadNode


def create_dialogue_thread(
    thread_id: str,
    root_dialogue_id: str,
    root_dialogue_revision: str,
) -> DialogueThread:
    root = DialogueThreadNode(
        dialogue_id=root_dialogue_id,
        dialogue_revision=root_dialogue_revision,
        branch_id=f"{thread_id}:root",
    )
    return DialogueThread(
        thread_id=thread_id, root_dialogue_id=root_dialogue_id,
        revision=1, nodes=(root,),
    )


def create_dialogue_branch(
    thread: DialogueThread,
    *,
    dialogue_id: str,
    dialogue_revision: str,
    branch_id: str,
    parent_dialogue_id: str,
    parent_revision: str,
    expected_revision: int,
    context_bridge: ContextBridge | None = None,
) -> DialogueThread:
    _check_thread_revision(thread, expected_revision)
    if not all((dialogue_id, dialogue_revision, branch_id, parent_dialogue_id, parent_revision)):
        raise ValueError("Dialogue Branch requires explicit Dialogue, Branch and parent revision identities")
    if any(node.dialogue_id == dialogue_id for node in thread.nodes):
        raise ValueError("Dialogue ID already exists in this Thread")
    if any(node.branch_id == branch_id for node in thread.nodes):
        raise ValueError("Branch ID already exists in this Thread")
    parent = next((node for node in thread.nodes if node.dialogue_id == parent_dialogue_id), None)
    if parent is None or parent_revision not in parent.revision_history:
        raise ValueError("Branch must pin an exact existing parent Dialogue revision")
    bridge_id = None
    bridge_revision = None
    bridge_sha256 = None
    if context_bridge is not None:
        if context_bridge.review_status not in {"REVIEWED", "APPROVED"}:
            raise PermissionError("Branch Context Bridge must be human-reviewed")
        if (context_bridge.target_dialogue_id != dialogue_id
                or context_bridge.target_dialogue_revision != dialogue_revision):
            raise ValueError("Branch Context Bridge target must match the new Dialogue identity/revision")
        if (
            context_bridge.source_dialogue_id != parent_dialogue_id
            or context_bridge.source_dialogue_revision != parent_revision
        ):
            raise ValueError("Branch Context Bridge source must match the exact pinned parent Dialogue revision")
        source = next(
            (node for node in thread.nodes if node.dialogue_id == context_bridge.source_dialogue_id),
            None,
        )
        if source is None or context_bridge.source_dialogue_revision not in source.revision_history:
            raise ValueError("Branch Context Bridge source must reference an exact Dialogue Thread revision")
        bridge_id = context_bridge.context_bridge_id
        bridge_revision = context_bridge.revision
        bridge_sha256 = context_bridge.content_sha256
    node = DialogueThreadNode(
        dialogue_id=dialogue_id,
        dialogue_revision=dialogue_revision,
        branch_id=branch_id,
        parent_dialogue_id=parent_dialogue_id,
        parent_revision=parent_revision,
        context_bridge_id=bridge_id,
        context_bridge_revision=bridge_revision,
        context_bridge_sha256=bridge_sha256,
        inherited_local_context_ids=(),
    )
    return replace(thread, nodes=thread.nodes + (node,), revision=thread.revision + 1)


def revise_dialogue_thread_node(
    thread: DialogueThread,
    dialogue_id: str,
    new_dialogue_revision: str,
    *,
    expected_revision: int,
) -> DialogueThread:
    _check_thread_revision(thread, expected_revision)
    if not new_dialogue_revision:
        raise ValueError("new Dialogue revision must be explicit")
    node = next((value for value in thread.nodes if value.dialogue_id == dialogue_id), None)
    if node is None:
        raise ValueError("Dialogue is not a member of this Thread")
    if new_dialogue_revision in node.revision_history:
        raise ValueError("Dialogue revision already exists in this node history")
    updated = replace(
        node,
        dialogue_revision=new_dialogue_revision,
        revision_history=node.revision_history + (new_dialogue_revision,),
    )
    return replace(
        thread,
        nodes=tuple(updated if value.dialogue_id == dialogue_id else value for value in thread.nodes),
        revision=thread.revision + 1,
    )


def get_dialogue_branch_context_bridge_id(
    thread: DialogueThread,
    dialogue_id: str,
) -> str | None:
    node = next((value for value in thread.nodes if value.dialogue_id == dialogue_id), None)
    if node is None:
        raise ValueError("Dialogue is not a member of this Thread")
    return node.context_bridge_id


def _check_thread_revision(thread: DialogueThread, expected_revision: int) -> None:
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise ValueError("expected Thread revision must be an integer")
    if expected_revision != thread.revision:
        raise ValueError(
            f"stale Thread revision: expected {expected_revision}, current {thread.revision}"
        )



def validate_dialogue_branch_context_bridge(
    thread: DialogueThread,
    dialogue_id: str,
    context_bridge: ContextBridge,
) -> bool:
    """Validate a supplied Bridge against the exact immutable revision pinned by a Branch."""
    node = next((value for value in thread.nodes if value.dialogue_id == dialogue_id), None)
    if node is None:
        raise ValueError("Dialogue is not a member of this Thread")
    if (
        node.context_bridge_id != context_bridge.context_bridge_id
        or node.context_bridge_revision != context_bridge.revision
        or node.context_bridge_sha256 != context_bridge.content_sha256
        or context_bridge.target_dialogue_id != node.dialogue_id
        or context_bridge.target_dialogue_revision != node.dialogue_revision
        or context_bridge.source_dialogue_id != node.parent_dialogue_id
        or context_bridge.source_dialogue_revision != node.parent_revision
    ):
        raise ValueError("supplied Context Bridge does not match the exact revision pinned by this Branch")
    return True
