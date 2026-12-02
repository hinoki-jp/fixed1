"""Dialogue Thread and Branch identity; no implicit Context inheritance."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DialogueThreadNode:
    dialogue_id: str
    dialogue_revision: str
    branch_id: str
    parent_dialogue_id: str | None = None
    parent_revision: str | None = None
    context_bridge_id: str | None = None
    context_bridge_revision: int | None = None
    context_bridge_sha256: str | None = None
    inherited_local_context_ids: tuple[str, ...] = ()
    revision_history: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not all((self.dialogue_id, self.dialogue_revision, self.branch_id)):
            raise ValueError("Thread node requires Dialogue, revision and branch identities")
        if (self.parent_dialogue_id is None) != (self.parent_revision is None):
            raise ValueError("Thread node parent Dialogue and revision must be supplied together")
        if self.parent_dialogue_id is not None and (
            not self.parent_dialogue_id or not self.parent_revision
        ):
            raise ValueError("Thread node parent identity/revision cannot be empty")
        if self.context_bridge_id is not None and not self.context_bridge_id:
            raise ValueError("context_bridge_id must be absent or non-empty")
        if self.context_bridge_id is None:
            if self.context_bridge_revision is not None or self.context_bridge_sha256 is not None:
                raise ValueError("Bridge revision/hash cannot exist without a Bridge identity")
        else:
            if (isinstance(self.context_bridge_revision, bool)
                    or not isinstance(self.context_bridge_revision, int)
                    or self.context_bridge_revision < 1):
                raise ValueError("a linked Context Bridge requires a positive pinned revision")
            if (not isinstance(self.context_bridge_sha256, str)
                    or len(self.context_bridge_sha256) != 64
                    or any(char not in "0123456789abcdef" for char in self.context_bridge_sha256)):
                raise ValueError("a linked Context Bridge requires a lowercase SHA-256 content hash")
        if not isinstance(self.inherited_local_context_ids, tuple) or self.inherited_local_context_ids:
            raise ValueError("Dialogue Branches never inherit Local Context implicitly")
        if not isinstance(self.revision_history, tuple):
            raise ValueError("Dialogue revision history must be an immutable tuple")
        if not self.revision_history:
            object.__setattr__(self, "revision_history", (self.dialogue_revision,))
        if (self.revision_history[-1] != self.dialogue_revision
                or len(self.revision_history) != len(set(self.revision_history))
                or any(not isinstance(value, str) or not value for value in self.revision_history)):
            raise ValueError("Dialogue revision history must be unique and end at the current revision")


@dataclass(frozen=True, slots=True)
class DialogueThread:
    thread_id: str
    root_dialogue_id: str
    revision: int
    nodes: tuple[DialogueThreadNode, ...]

    def __post_init__(self) -> None:
        if not self.thread_id or not self.root_dialogue_id:
            raise ValueError("Dialogue Thread requires thread and root Dialogue IDs")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("Dialogue Thread revision must be a positive integer")
        if not isinstance(self.nodes, tuple) or not self.nodes:
            raise ValueError("Dialogue Thread requires an immutable non-empty node tuple")
        dialogue_ids = tuple(node.dialogue_id for node in self.nodes)
        branch_ids = tuple(node.branch_id for node in self.nodes)
        if len(dialogue_ids) != len(set(dialogue_ids)) or len(branch_ids) != len(set(branch_ids)):
            raise ValueError("Dialogue Thread Dialogue and Branch IDs must be unique")
        roots = tuple(node for node in self.nodes if node.parent_dialogue_id is None)
        if len(roots) != 1 or roots[0].dialogue_id != self.root_dialogue_id:
            raise ValueError("Dialogue Thread must have exactly its declared root Dialogue")
        known: dict[str, DialogueThreadNode] = {}
        for node in self.nodes:
            if node.parent_dialogue_id is not None:
                parent = known.get(node.parent_dialogue_id)
                if parent is None or node.parent_revision not in parent.revision_history:
                    raise ValueError("Branch parent must reference an earlier exact Dialogue revision")
            known[node.dialogue_id] = node
