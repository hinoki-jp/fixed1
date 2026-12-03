"""In-memory dependency tracking and change-impact analysis for Linguistic Research.

This adapter builds immutable snapshots from Research Core objects. It performs
no persistence, UI work, network access, or mutation of the underlying models.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import Literal

from .models import (
    AnalysisRunRef,
    EvidenceReference,
    EvidenceReferenceRef,
    FindingRelation,
    LinguisticAnalysisRun,
    LinguisticFinding,
    LinguisticFindingRef,
    LinguisticResearchRequest,
    ResearchRequestRef,
)
from .validation import canonical_json_object, require_non_empty_string, require_positive_int, validate_research_graph

DEPENDENCY_NODE_KINDS = frozenset({
    "EVIDENCE", "RESEARCH_REQUEST", "ANALYSIS_RUN", "FINDING",
})
IMPACT_STATUSES = frozenset({"ADDED", "REFRESHED", "STALE", "UNCHANGED", "REMOVED"})


@dataclass(frozen=True, slots=True)
class DependencyNodeRef:
    """Stable identity and exact revision for a node in a dependency snapshot."""

    kind: str
    object_id: str
    revision: int
    content_hash: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in DEPENDENCY_NODE_KINDS:
            raise ValueError(f"unsupported dependency node kind: {self.kind}")
        require_non_empty_string(self.object_id, "object_id")
        require_positive_int(self.revision, "revision")
        if self.content_hash is not None:
            if (len(self.content_hash) != 64
                    or any(char not in "0123456789abcdef" for char in self.content_hash)):
                raise ValueError("content_hash must be a lowercase SHA-256 digest")


@dataclass(frozen=True, slots=True)
class DependencyNode:
    """One immutable Research Core object and the exact objects it depends on."""

    kind: str
    object_id: str
    revision: int
    fingerprint: str
    dependencies: tuple[DependencyNodeRef, ...]
    content_hash: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in DEPENDENCY_NODE_KINDS:
            raise ValueError(f"unsupported dependency node kind: {self.kind}")
        require_non_empty_string(self.object_id, "object_id")
        require_positive_int(self.revision, "revision")
        if (len(self.fingerprint) != 64
                or any(char not in "0123456789abcdef" for char in self.fingerprint)):
            raise ValueError("fingerprint must be a lowercase SHA-256 digest")
        if self.content_hash is not None and (
            len(self.content_hash) != 64
            or any(char not in "0123456789abcdef" for char in self.content_hash)
        ):
            raise ValueError("content_hash must be a lowercase SHA-256 digest")
        if not isinstance(self.dependencies, tuple):
            raise ValueError("dependencies must be an immutable tuple")
        if any(not isinstance(item, DependencyNodeRef) for item in self.dependencies):
            raise ValueError("dependencies must contain DependencyNodeRef values")
        keys = [(item.kind, item.object_id, item.revision) for item in self.dependencies]
        if len(keys) != len(set(keys)):
            raise ValueError("dependency node contains duplicate dependency references")


@dataclass(frozen=True, slots=True)
class DependencySnapshot:
    """An immutable, in-memory view of one coherent or intentionally partial graph."""

    nodes: tuple[DependencyNode, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.nodes, tuple):
            raise ValueError("snapshot nodes must be an immutable tuple")
        if any(not isinstance(item, DependencyNode) for item in self.nodes):
            raise ValueError("snapshot nodes contain an invalid node")
        keys = [(item.kind, item.object_id) for item in self.nodes]
        if len(keys) != len(set(keys)):
            raise ValueError("snapshot contains duplicate object identities")

    def get(self, kind: str, object_id: str) -> DependencyNode | None:
        return next(
            (item for item in self.nodes if item.kind == kind and item.object_id == object_id),
            None,
        )


@dataclass(frozen=True, slots=True)
class DependencyImpactItem:
    kind: str
    object_id: str
    depth: int
    previous_revision: int | None
    current_revision: int | None
    status: Literal["ADDED", "REFRESHED", "STALE", "UNCHANGED", "REMOVED"]

    def __post_init__(self) -> None:
        if self.kind not in DEPENDENCY_NODE_KINDS:
            raise ValueError(f"unsupported dependency node kind: {self.kind}")
        require_non_empty_string(self.object_id, "object_id")
        require_positive_int(self.depth, "depth")
        if self.previous_revision is not None:
            require_positive_int(self.previous_revision, "previous_revision")
        if self.current_revision is not None:
            require_positive_int(self.current_revision, "current_revision")
        if self.status not in IMPACT_STATUSES:
            raise ValueError(f"unsupported impact status: {self.status}")


@dataclass(frozen=True, slots=True)
class DependencyImpactReport:
    changed_roots: tuple[DependencyNodeRef, ...]
    affected: tuple[DependencyImpactItem, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.changed_roots, tuple) or not isinstance(self.affected, tuple):
            raise ValueError("impact report collections must be immutable tuples")
        if any(not isinstance(item, DependencyNodeRef) for item in self.changed_roots):
            raise ValueError("changed_roots must contain DependencyNodeRef values")
        if any(not isinstance(item, DependencyImpactItem) for item in self.affected):
            raise ValueError("affected must contain DependencyImpactItem values")

    @property
    def stale(self) -> tuple[DependencyImpactItem, ...]:
        return tuple(item for item in self.affected if item.status == "STALE")

    @property
    def refreshed(self) -> tuple[DependencyImpactItem, ...]:
        return tuple(item for item in self.affected if item.status == "REFRESHED")

    @property
    def removed(self) -> tuple[DependencyImpactItem, ...]:
        return tuple(item for item in self.affected if item.status == "REMOVED")

    @property
    def added(self) -> tuple[DependencyImpactItem, ...]:
        return tuple(item for item in self.affected if item.status == "ADDED")

    @property
    def is_fully_refreshed(self) -> bool:
        return not self.stale and not self.removed


def _fingerprint(
    value: object, dependencies: tuple[DependencyNodeRef, ...] = ()
) -> str:
    # Dependency edges are part of the node's effective revision. In
    # particular, changing a FindingRelation must refresh the target Finding
    # even when its own LinguisticFinding dataclass is otherwise unchanged.
    payload = canonical_json_object({
        "object": asdict(value),
        "dependencies": [asdict(item) for item in dependencies],
    })
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _node_ref(kind: str, object_id: str, revision: int, content_hash: str | None = None) -> DependencyNodeRef:
    return DependencyNodeRef(kind, object_id, revision, content_hash)


def build_dependency_snapshot(
    *,
    request: LinguisticResearchRequest,
    analysis_runs: tuple[LinguisticAnalysisRun, ...],
    findings: tuple[LinguisticFinding, ...],
    evidence_references: tuple[EvidenceReference, ...],
    finding_relations: tuple[FindingRelation, ...] = (),
    validate: bool = True,
) -> DependencySnapshot:
    """Build a dependency snapshot from Research Core objects.

    With validate=True, the supplied objects must form a valid Research Core
    graph. Set validate=False only for impact analysis of a deliberately
    inconsistent/intermediate revision, such as a changed source whose
    dependents have not yet been refreshed.
    """
    if validate:
        validate_research_graph(
            request=request,
            analysis_runs=analysis_runs,
            findings=findings,
            evidence_references=evidence_references,
            finding_relations=finding_relations,
        )
    for values, field in (
        (analysis_runs, "analysis_runs"),
        (findings, "findings"),
        (evidence_references, "evidence_references"),
        (finding_relations, "finding_relations"),
    ):
        if not isinstance(values, tuple):
            raise ValueError(f"{field} must be an immutable tuple")

    nodes: list[DependencyNode] = []

    for item in evidence_references:
        if not isinstance(item, EvidenceReference):
            raise ValueError("evidence_references contains an invalid model")
        nodes.append(DependencyNode(
            kind="EVIDENCE",
            object_id=item.evidence_ref_id,
            revision=item.revision,
            fingerprint=_fingerprint(item, ()),
            dependencies=(),
            content_hash=item.content_sha256,
        ))

    request_dependencies = tuple(
        _node_ref("EVIDENCE", ref.evidence_ref_id, ref.revision, ref.content_sha256)
        for ref in request.input_evidence_refs
    )
    nodes.append(DependencyNode(
        kind="RESEARCH_REQUEST",
        object_id=request.request_id,
        revision=request.revision,
        fingerprint=_fingerprint(request, request_dependencies),
        dependencies=request_dependencies,
    ))

    for item in analysis_runs:
        if not isinstance(item, LinguisticAnalysisRun):
            raise ValueError("analysis_runs contains an invalid model")
        dependencies = (
            _node_ref("RESEARCH_REQUEST", item.request_ref.request_id, item.request_ref.revision),
            *tuple(
                _node_ref("EVIDENCE", ref.evidence_ref_id, ref.revision, ref.content_sha256)
                for ref in item.input_evidence_refs
            ),
        )
        nodes.append(DependencyNode(
            kind="ANALYSIS_RUN",
            object_id=item.run_id,
            revision=item.revision,
            fingerprint=_fingerprint(item, dependencies),
            dependencies=dependencies,
        ))

    finding_dependencies: dict[str, list[DependencyNodeRef]] = {}
    for item in findings:
        if not isinstance(item, LinguisticFinding):
            raise ValueError("findings contains an invalid model")
        dependencies = [
            _node_ref("RESEARCH_REQUEST", item.request_ref.request_id, item.request_ref.revision),
            *(
                _node_ref("ANALYSIS_RUN", ref.run_id, ref.revision)
                for ref in item.analysis_run_refs
            ),
            *(
                _node_ref("EVIDENCE", relation.evidence_ref.evidence_ref_id,
                          relation.evidence_ref.revision, relation.evidence_ref.content_sha256)
                for relation in item.evidence_relations
            ),
        ]
        finding_dependencies[item.finding_id] = dependencies

    for relation in finding_relations:
        if not isinstance(relation, FindingRelation):
            raise ValueError("finding_relations contains an invalid model")
        target_dependencies = finding_dependencies.get(relation.target_finding_ref.finding_id)
        if target_dependencies is None:
            if validate:
                raise ValueError("FindingRelation target is missing from the supplied snapshot")
            continue
        target_dependencies.append(_node_ref(
            "FINDING",
            relation.source_finding_ref.finding_id,
            relation.source_finding_ref.revision,
        ))

    for item in findings:
        nodes.append(DependencyNode(
            kind="FINDING",
            object_id=item.finding_id,
            revision=item.revision,
            fingerprint=_fingerprint(item, tuple(finding_dependencies[item.finding_id])),
            dependencies=tuple(finding_dependencies[item.finding_id]),
        ))

    return DependencySnapshot(tuple(nodes))


def _identity(ref: DependencyNodeRef) -> tuple[str, str]:
    return ref.kind, ref.object_id


def _dependency_is_current(
    node: DependencyNode,
    current: DependencySnapshot,
) -> bool:
    for ref in node.dependencies:
        dependency = current.get(ref.kind, ref.object_id)
        if dependency is None or dependency.revision != ref.revision:
            return False
        if ref.content_hash is not None:
            # Evidence node fingerprints include all metadata; the exact
            # evidence content digest is represented in its identity ref.
            # Snapshot construction has no mutable object payload, so compare
            # the content digest recorded in the dependency's fingerprint
            # through the explicit hash index below.
            if dependency.content_hash != ref.content_hash:
                return False
    return True


def analyze_dependency_impact(
    *,
    previous: DependencySnapshot,
    current: DependencySnapshot,
    changed_roots: tuple[DependencyNodeRef, ...],
) -> DependencyImpactReport:
    """Trace direct and transitive dependents of explicitly changed old nodes.

    The adapter is stateless: callers supply the prior and current snapshots.
    A dependent is REFRESHED only when its own revision/fingerprint changed
    and every dependency reference resolves to the current exact revision.
    """
    if not isinstance(previous, DependencySnapshot) or not isinstance(current, DependencySnapshot):
        raise ValueError("previous and current must be DependencySnapshot values")
    if not isinstance(changed_roots, tuple) or not changed_roots:
        raise ValueError("changed_roots must be a non-empty tuple")
    if any(not isinstance(item, DependencyNodeRef) for item in changed_roots):
        raise ValueError("changed_roots must contain DependencyNodeRef values")

    reverse: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for snapshot in (previous, current):
        for node in snapshot.nodes:
            dependent = (node.kind, node.object_id)
            for dependency in node.dependencies:
                reverse.setdefault(_identity(dependency), set()).add(dependent)

    distances: dict[tuple[str, str], int] = {}
    frontier: list[tuple[tuple[str, str], int]] = []
    for root in changed_roots:
        old_node = previous.get(root.kind, root.object_id)
        if old_node is None or old_node.revision != root.revision:
            raise ValueError("changed root does not resolve to the exact previous revision")
        if root.content_hash is not None and old_node.content_hash != root.content_hash:
            raise ValueError("changed root content hash does not match the previous snapshot")
        new_node = current.get(root.kind, root.object_id)
        if new_node is not None and (
            new_node.revision == old_node.revision
            and new_node.fingerprint == old_node.fingerprint
        ):
            raise ValueError("changed root has not changed between the supplied snapshots")
        frontier.append((_identity(root), 0))

    while frontier:
        key, depth = frontier.pop(0)
        for dependent in reverse.get(key, set()):
            if dependent in distances and distances[dependent] <= depth + 1:
                continue
            distances[dependent] = depth + 1
            frontier.append((dependent, depth + 1))

    root_keys = {_identity(item) for item in changed_roots}
    affected: list[DependencyImpactItem] = []
    for key, depth in sorted(distances.items(), key=lambda item: (item[1], item[0])):
        if key in root_keys:
            continue
        old_node = previous.get(*key)
        new_node = current.get(*key)
        if new_node is None:
            status = "REMOVED"
        elif not _dependency_is_current(new_node, current):
            status = "STALE"
        elif old_node is None:
            status = "ADDED"
        elif (
            old_node.revision != new_node.revision
            or old_node.fingerprint != new_node.fingerprint
        ):
            status = "REFRESHED"
        else:
            status = "UNCHANGED"
        affected.append(DependencyImpactItem(
            kind=key[0],
            object_id=key[1],
            depth=depth,
            previous_revision=old_node.revision if old_node else None,
            current_revision=new_node.revision if new_node else None,
            status=status,
        ))

    return DependencyImpactReport(changed_roots, tuple(affected))
