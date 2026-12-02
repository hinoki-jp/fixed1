"""Revisioned dependency graph with selective, review-aware invalidation."""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class DependencyEdge:
    source_id: str
    dependent_id: str

    def __post_init__(self) -> None:
        if not self.source_id or not self.dependent_id or self.source_id == self.dependent_id:
            raise ValueError("dependency edge requires two distinct non-empty node IDs")


@dataclass(frozen=True, slots=True)
class DependencyStatus:
    node_id: str
    status: str = "FRESH"
    revision: int = 1
    reason: str | None = None

    def __post_init__(self) -> None:
        if not self.node_id or self.status not in {"FRESH", "STALE", "STALE_REVIEW_REQUIRED"}:
            raise ValueError("invalid dependency node status")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("dependency node revision must be a positive integer")


@dataclass(frozen=True, slots=True)
class InvalidationRecord:
    revision: int
    changed_node_ids: tuple[str, ...]
    invalidated_node_ids: tuple[str, ...]
    review_required_node_ids: tuple[str, ...]
    impact_known: bool
    prior_statuses: tuple[tuple[str, str, int], ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("invalidation revision must be a positive integer")
        if not all(isinstance(value, tuple) for value in (
            self.changed_node_ids, self.invalidated_node_ids,
            self.review_required_node_ids, self.prior_statuses
        )):
            raise ValueError("invalidation history collections must be immutable tuples")
        if set(self.invalidated_node_ids) & set(self.review_required_node_ids):
            raise ValueError("a node cannot be stale and review-required in one invalidation")
        if type(self.impact_known) is not bool:
            raise ValueError("impact_known must be boolean")
        all_ids = self.changed_node_ids + self.invalidated_node_ids + self.review_required_node_ids
        if any(not isinstance(value, str) or not value for value in all_ids):
            raise ValueError("dependency invalidation IDs must be non-empty strings")
        if any(len(values) != len(set(values)) for values in (
            self.changed_node_ids, self.invalidated_node_ids, self.review_required_node_ids
        )):
            raise ValueError("dependency invalidation IDs must be unique within each role")
        if not self.changed_node_ids:
            raise ValueError("dependency invalidation requires at least one changed source node")
        if (self.impact_known and self.review_required_node_ids
                or not self.impact_known and self.invalidated_node_ids):
            raise ValueError("dependency invalidation status sets must match impact_known")
        if any(not isinstance(row, tuple) or len(row) != 3
               or not isinstance(row[0], str) or not row[0]
               or row[1] != "FRESH"
               or isinstance(row[2], bool) or not isinstance(row[2], int) or row[2] < 1
               for row in self.prior_statuses):
            raise ValueError("prior dependency statuses must be immutable FRESH revision triples")
        prior_ids = tuple(row[0] for row in self.prior_statuses)
        affected_ids = self.invalidated_node_ids + self.review_required_node_ids
        if len(prior_ids) != len(set(prior_ids)) or set(prior_ids) != set(affected_ids):
            raise ValueError("dependency invalidation must preserve one prior status per affected node")


@dataclass(frozen=True, slots=True)
class ReviewResolutionRecord:
    revision: int
    node_id: str
    prior_status: str
    prior_node_revision: int
    reviewer_id: str
    evidence_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        if (isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1
                or isinstance(self.prior_node_revision, bool) or not isinstance(self.prior_node_revision, int)
                or self.prior_node_revision < 1):
            raise ValueError("dependency review revisions must be positive integers")
        if not self.node_id or not self.reviewer_id:
            raise ValueError("dependency review requires node and reviewer IDs")
        if self.prior_status not in {"STALE", "STALE_REVIEW_REQUIRED"}:
            raise ValueError("dependency review must resolve a previously stale node")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs or any(
            not isinstance(value, str) or not value for value in self.evidence_refs
        ):
            raise ValueError("dependency review evidence must be a non-empty immutable tuple")


@dataclass(frozen=True, slots=True)
class DependencyState:
    edges: tuple[DependencyEdge, ...] = ()
    statuses: tuple[DependencyStatus, ...] = ()
    history: tuple[InvalidationRecord, ...] = ()
    review_history: tuple[ReviewResolutionRecord, ...] = ()
    revision: int = 0

    def __post_init__(self) -> None:
        if not all(isinstance(value, tuple) for value in (
            self.edges, self.statuses, self.history, self.review_history
        )):
            raise ValueError("Dependency State collections must be immutable tuples")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 0:
            raise ValueError("Dependency State revision must be a non-negative integer")
        edge_pairs = [(edge.source_id, edge.dependent_id) for edge in self.edges]
        if len(edge_pairs) != len(set(edge_pairs)):
            raise ValueError("duplicate dependency edges")
        node_ids = [item.node_id for item in self.statuses]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("duplicate dependency node statuses")
        known_node_ids = set(node_ids)
        if not {value for edge in self.edges for value in (edge.source_id, edge.dependent_id)}.issubset(known_node_ids):
            raise ValueError("every dependency edge endpoint must have an explicit node status")
        for record in self.history:
            referenced = set(record.changed_node_ids + record.invalidated_node_ids + record.review_required_node_ids)
            referenced.update(row[0] for row in record.prior_statuses)
            if not referenced.issubset(known_node_ids):
                raise ValueError("dependency invalidation history references an unknown node")
        if any(record.node_id not in known_node_ids for record in self.review_history):
            raise ValueError("dependency review history references an unknown node")
        history_revisions = [record.revision for record in self.history]
        review_revisions = [record.revision for record in self.review_history]
        all_revisions = history_revisions + review_revisions
        if (history_revisions != sorted(history_revisions)
                or review_revisions != sorted(review_revisions)
                or len(all_revisions) != len(set(all_revisions))
                or any(value > self.revision for value in all_revisions)):
            raise ValueError("dependency history revisions must be unique, ordered and within the current state")
        expected_status = {node_id: "FRESH" for node_id in node_ids}
        expected_node_revision = {node_id: 1 for node_id in node_ids}
        audit_events = [
            (record.revision, "INVALIDATION", record) for record in self.history
        ] + [
            (record.revision, "REVIEW", record) for record in self.review_history
        ]
        for _, event_type, record in sorted(audit_events, key=lambda entry: entry[0]):
            if event_type == "INVALIDATION":
                status = "STALE" if record.impact_known else "STALE_REVIEW_REQUIRED"
                affected = record.invalidated_node_ids if record.impact_known else record.review_required_node_ids
                for node_id in affected:
                    expected_status[node_id] = status
                    expected_node_revision[node_id] += 1
            else:
                expected_status[record.node_id] = "FRESH"
                expected_node_revision[record.node_id] += 1
        for status in self.statuses:
            if status.status != expected_status[status.node_id]:
                raise ValueError("dependency node status does not match its immutable audit history")
            if status.revision != expected_node_revision[status.node_id]:
                raise ValueError("dependency node revision does not match its immutable audit history")
        _assert_acyclic(self.edges)


def create_dependency_state(node_ids: tuple[str, ...] = ()) -> DependencyState:
    if len(node_ids) != len(set(node_ids)):
        raise ValueError("node IDs must be unique")
    return DependencyState(statuses=tuple(DependencyStatus(node_id=value) for value in node_ids))


def add_dependency_node(
    state: DependencyState,
    node_id: str,
    *,
    expected_revision: int,
) -> DependencyState:
    """Add a new graph node before invalidation history begins."""
    _check_revision(state, expected_revision)
    if not isinstance(node_id, str) or not node_id:
        raise ValueError("dependency node ID must be a non-empty string")
    if any(item.node_id == node_id for item in state.statuses):
        return state
    if state.history or state.review_history:
        raise ValueError("dependency graph topology is frozen after invalidation/review history begins")
    return replace(
        state,
        statuses=tuple(sorted(
            state.statuses + (DependencyStatus(node_id=node_id),),
            key=lambda item: item.node_id,
        )),
        revision=state.revision + 1,
    )


def add_dependency(
    state: DependencyState,
    source_id: str,
    dependent_id: str,
    *,
    expected_revision: int,
) -> DependencyState:
    _check_revision(state, expected_revision)
    edge = DependencyEdge(source_id, dependent_id)
    if edge in state.edges:
        return state
    if state.history or state.review_history:
        raise ValueError("dependency graph topology is frozen after invalidation/review history begins")
    statuses = {item.node_id: item for item in state.statuses}
    stale_endpoints = [
        node_id for node_id in (source_id, dependent_id)
        if node_id in statuses and statuses[node_id].status != "FRESH"
    ]
    if stale_endpoints:
        raise ValueError("dependency edges cannot be added to stale nodes before human review: " + ", ".join(stale_endpoints))
    for node_id in (source_id, dependent_id):
        statuses.setdefault(node_id, DependencyStatus(node_id=node_id))
    candidate = replace(
        state, edges=state.edges + (edge,),
        statuses=tuple(statuses[key] for key in sorted(statuses)),
        revision=state.revision + 1,
    )
    _assert_acyclic(candidate.edges)
    return candidate


def invalidate_dependents(
    state: DependencyState,
    changed_node_ids: tuple[str, ...],
    *,
    expected_revision: int,
    impact_known: bool = True,
) -> DependencyState:
    """Invalidate only the transitive dependent closure of changed source nodes."""
    _check_revision(state, expected_revision)
    if type(impact_known) is not bool:
        raise ValueError("impact_known must be an explicit boolean")
    if not isinstance(changed_node_ids, tuple) or any(not isinstance(value, str) or not value for value in changed_node_ids):
        raise ValueError("changed_node_ids must be a tuple of non-empty IDs")
    changed = tuple(dict.fromkeys(changed_node_ids))
    if not changed:
        raise ValueError("at least one changed node ID is required")
    graph: dict[str, set[str]] = {}
    for edge in state.edges:
        graph.setdefault(edge.source_id, set()).add(edge.dependent_id)
    known = {item.node_id for item in state.statuses}
    unknown = set(changed) - known - {value for edge in state.edges for value in (edge.source_id, edge.dependent_id)}
    if unknown:
        raise ValueError(f"changed nodes are not in the dependency graph: {sorted(unknown)}")
    current_statuses = {item.node_id: item.status for item in state.statuses}
    stale_sources = [node_id for node_id in changed if current_statuses.get(node_id, "FRESH") != "FRESH"]
    if stale_sources:
        raise ValueError(f"stale source nodes must be reviewed before they can be revised: {sorted(stale_sources)}")
    descendants: set[str] = set()
    frontier = list(changed)
    while frontier:
        source = frontier.pop()
        for child in graph.get(source, set()):
            if child not in descendants and child not in changed:
                descendants.add(child)
                frontier.append(child)
    status_map = {item.node_id: item for item in state.statuses}
    already_stale = [
        node_id for node_id in descendants
        if status_map.get(node_id, DependencyStatus(node_id=node_id)).status != "FRESH"
    ]
    if already_stale:
        raise ValueError(
            "resolve existing stale dependents before applying another overlapping invalidation: "
            + ", ".join(sorted(already_stale))
        )
    prior_statuses = tuple(
        (node_id, status_map.get(node_id, DependencyStatus(node_id=node_id)).status,
         status_map.get(node_id, DependencyStatus(node_id=node_id)).revision)
        for node_id in sorted(descendants)
    )
    for node_id in descendants:
        previous = status_map.get(node_id, DependencyStatus(node_id=node_id))
        new_status = "STALE" if impact_known else "STALE_REVIEW_REQUIRED"
        status_map[node_id] = replace(
            previous, status=new_status, revision=previous.revision + 1,
            reason="DEPENDENCY_CHANGED" if impact_known else "IMPACT_UNCERTAIN",
        )
    next_revision = state.revision + 1
    record = InvalidationRecord(
        revision=next_revision, changed_node_ids=tuple(sorted(changed)),
        invalidated_node_ids=tuple(sorted(descendants)) if impact_known else (),
        review_required_node_ids=tuple(sorted(descendants)) if not impact_known else (),
        impact_known=impact_known, prior_statuses=prior_statuses,
    )
    return replace(
        state,
        statuses=tuple(status_map[key] for key in sorted(status_map)),
        history=state.history + (record,), revision=next_revision,
    )


def resolve_stale_node(
    state: DependencyState,
    node_id: str,
    *,
    expected_revision: int,
    reviewer_id: str,
    evidence_refs: tuple[str, ...],
) -> DependencyState:
    _check_revision(state, expected_revision)
    if not reviewer_id or not evidence_refs:
        raise ValueError("resolving stale state requires reviewer identity and evidence")
    status_map = {item.node_id: item for item in state.statuses}
    current = status_map.get(node_id)
    if current is None or current.status == "FRESH":
        raise ValueError("node is not stale")
    reverse_graph: dict[str, set[str]] = {}
    for edge in state.edges:
        reverse_graph.setdefault(edge.dependent_id, set()).add(edge.source_id)
    ancestors: set[str] = set()
    frontier = list(reverse_graph.get(node_id, set()))
    while frontier:
        ancestor = frontier.pop()
        if ancestor not in ancestors:
            ancestors.add(ancestor)
            frontier.extend(reverse_graph.get(ancestor, set()))
    stale_ancestors = sorted(
        ancestor for ancestor in ancestors
        if status_map.get(ancestor) is not None and status_map[ancestor].status != "FRESH"
    )
    if stale_ancestors:
        raise ValueError(
            "resolve stale upstream dependencies before this downstream node: "
            + ", ".join(stale_ancestors)
        )
    latest_invalidation = next((
        record for record in reversed(state.history)
        if node_id in record.invalidated_node_ids or node_id in record.review_required_node_ids
    ), None)
    if latest_invalidation is None:
        raise ValueError("stale node has no invalidation history")
    prior_status = next(
        (status for candidate_id, status, _ in latest_invalidation.prior_statuses
         if candidate_id == node_id),
        "FRESH",
    )
    if prior_status in {"STALE", "STALE_REVIEW_REQUIRED"}:
        raise ValueError("earlier dependency invalidation must be resolved first")
    record = ReviewResolutionRecord(
        revision=state.revision + 1, node_id=node_id,
        prior_status=current.status, prior_node_revision=current.revision,
        reviewer_id=reviewer_id, evidence_refs=tuple(evidence_refs),
    )
    status_map[node_id] = replace(
        current, status="FRESH", revision=current.revision + 1,
        reason="HUMAN_REVIEWED:" + reviewer_id + ":" + ",".join(evidence_refs),
    )
    return replace(
        state, statuses=tuple(status_map[key] for key in sorted(status_map)),
        review_history=state.review_history + (record,), revision=state.revision + 1,
    )


def _assert_acyclic(edges: tuple[DependencyEdge, ...]) -> None:
    graph: dict[str, set[str]] = {}
    nodes: set[str] = set()
    for edge in edges:
        graph.setdefault(edge.source_id, set()).add(edge.dependent_id)
        nodes.update((edge.source_id, edge.dependent_id))
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            raise ValueError("dependency graph must be acyclic")
        if node in visited:
            return
        visiting.add(node)
        for child in graph.get(node, set()):
            visit(child)
        visiting.remove(node)
        visited.add(node)

    for node in nodes:
        visit(node)


def _check_revision(state: DependencyState, expected_revision: int) -> None:
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise ValueError("expected dependency revision must be an integer")
    if expected_revision != state.revision:
        raise ValueError(
            f"stale dependency revision: expected {expected_revision}, current {state.revision}"
        )
