"""Article-specific dependency adapter over the existing ECP-MC dependency tracker."""
from __future__ import annotations

import json
from dataclasses import dataclass, replace

from research.ecp_mc.dependency_tracker import (
    DependencyState, add_dependency, create_dependency_state, invalidate_dependents,
)
from research.ecp_mc.models.context_bridge import ContextBridge
from .models import (
    ArticleParagraph, ArticleSection, ArticleSentence, ClaimGraph, ContextLineageDependency,
    EvidenceLedger, ShortArticle, SourceSelection, TransformationRecord,
)


class ArticleDependencyError(ValueError):
    """Article dependency metadata is missing, inconsistent or outside source scope."""


def source_node_id(kind: str, value: str) -> str:
    allowed = {
        "SOURCE_REVISION", "TURN", "SEGMENT", "CONTEXT_ITEM",
        "CONTEXT_SNAPSHOT", "CONTEXT_EVENT", "CONTEXT_DELTA", "CONTEXT_BRIDGE",
        "PARTICIPANT_KNOWLEDGE",
    }
    if kind not in allowed or not isinstance(value, str) or not value:
        raise ValueError("unsupported or empty Article dependency source reference")
    return f"{kind}:{value}"


def adapt_context_bridge_dependency(
    bridge: ContextBridge,
    *,
    context_item_evidence_map: tuple[tuple[str, tuple[str, ...]], ...] = (),
    reference_only: bool | None = None,
) -> ContextLineageDependency:
    """Adapt a real 2A Bridge into the 3E typed lineage contract.

    Each selected 2A Context Item must be explicitly mapped to 3E consumer
    Evidence IDs. Source corpus locators are never silently treated as
    Article Evidence IDs.
    """
    if not isinstance(bridge, ContextBridge):
        raise ArticleDependencyError("3E Bridge adapter requires an actual 2A ContextBridge")
    if bridge.review_status not in {"REVIEWED", "APPROVED", "AI_REVIEWED_RESEARCH_ONLY"}:
        raise ArticleDependencyError("2A ContextBridge is not authorized for 3E Research dependency use")
    if bridge.review_status == "AI_REVIEWED_RESEARCH_ONLY" and not bridge.research_authorization_ref:
        raise ArticleDependencyError("Research-only ContextBridge lacks Project Owner authorization provenance")
    if not isinstance(context_item_evidence_map, tuple):
        raise ArticleDependencyError("Context Item to Evidence mapping must be an immutable tuple")
    if any(
        not isinstance(row, tuple) or len(row) != 2
        or not isinstance(row[0], str) or not row[0]
        or not isinstance(row[1], tuple) or not row[1]
        or any(not isinstance(value, str) or not value for value in row[1])
        or len(row[1]) != len(set(row[1]))
        for row in context_item_evidence_map
    ):
        raise ArticleDependencyError("each Context Item mapping requires an immutable non-empty tuple of unique 3E Evidence IDs")
    mapped_item_ids = tuple(row[0] for row in context_item_evidence_map)
    if len(mapped_item_ids) != len(set(mapped_item_ids)):
        raise ArticleDependencyError("each selected Context Item may be mapped only once")
    flattened_evidence_ids = tuple(
        evidence_id
        for _context_item_id, evidence_ids in context_item_evidence_map
        for evidence_id in evidence_ids
    )
    if len(flattened_evidence_ids) != len(set(flattened_evidence_ids)):
        raise ArticleDependencyError("mapped 3E Evidence IDs must be unique across Context Items")

    bridge_is_reference_only = (
        bridge.bridge_type == "REFERENCE_ONLY" or bridge.transformation == "REFERENCE_ONLY"
    )
    if reference_only is not None and type(reference_only) is not bool:
        raise ArticleDependencyError("reference_only must be an explicit boolean when supplied")
    if reference_only is not None and reference_only != bridge_is_reference_only:
        raise ArticleDependencyError("3E dependency mode must match the actual 2A ContextBridge type")
    if bridge_is_reference_only:
        if context_item_evidence_map:
            raise ArticleDependencyError("Reference-only ContextBridge cannot be mapped to dependent Evidence")
    elif (
        not bridge.selected_context_item_ids
        or mapped_item_ids != bridge.selected_context_item_ids
        or not flattened_evidence_ids
    ):
        raise ArticleDependencyError("Context-carrying ContextBridge requires an exact Evidence mapping for every selected Item")

    return ContextLineageDependency(
        kind="CONTEXT_BRIDGE",
        reference_id=bridge.context_bridge_id,
        revision=f"{bridge.revision}:{bridge.content_sha256}",
        evidence_ids=flattened_evidence_ids,
        reference_only=bridge_is_reference_only,
    )


def derived_node_id(kind: str, value: str) -> str:
    allowed = {"EVIDENCE", "CLAIM", "TRANSFORMATION", "SENTENCE", "PARAGRAPH", "SECTION", "ARTICLE"}
    if kind not in allowed or not isinstance(value, str) or not value:
        raise ValueError("unsupported or empty Article dependency entity reference")
    return f"{kind}:{value}"


@dataclass(frozen=True, slots=True)
class ArticleDependencyGraph:
    state: DependencyState
    source_revision_node_id: str
    source_node_ids: tuple[str, ...]
    article_node_id: str

    def __post_init__(self) -> None:
        if not self.source_revision_node_id or not self.article_node_id:
            raise ValueError("Article dependency graph requires source revision and Article nodes")
        if not isinstance(self.source_node_ids, tuple) or not self.source_node_ids:
            raise ValueError("Article dependency graph requires explicit source nodes")
        known = {row.node_id for row in self.state.statuses}
        if not set(self.source_node_ids).issubset(known):
            raise ValueError("Article dependency source nodes are absent from the dependency state")
        if self.source_revision_node_id not in self.source_node_ids or self.article_node_id not in known:
            raise ValueError("Article dependency root or Article node is absent")


@dataclass(frozen=True, slots=True)
class SourceRevisionChange:
    source_node_id: str
    old_revision: str
    new_revision: str

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (
            self.source_node_id, self.old_revision, self.new_revision,
        )):
            raise ValueError("Source revision change requires source node and old/new revisions")
        if self.old_revision == self.new_revision:
            raise ValueError("Source revision change must identify a changed revision")


@dataclass(frozen=True, slots=True)
class ArticleStalenessReport:
    changed_source_node_ids: tuple[str, ...]
    revision_changes: tuple[SourceRevisionChange, ...]
    invalidated_node_ids: tuple[str, ...]
    review_required_node_ids: tuple[str, ...]
    affected_claim_ids: tuple[str, ...]
    affected_evidence_ids: tuple[str, ...]
    affected_sentence_ids: tuple[str, ...]
    affected_paragraph_ids: tuple[str, ...]
    affected_section_ids: tuple[str, ...]
    affected_article_ids: tuple[str, ...]
    impact_known: bool
    dependency_revision: int

    def __post_init__(self) -> None:
        collections = (
            self.changed_source_node_ids, self.invalidated_node_ids,
            self.review_required_node_ids, self.affected_claim_ids,
            self.affected_evidence_ids, self.affected_sentence_ids,
            self.affected_paragraph_ids, self.affected_section_ids,
            self.affected_article_ids,
        )
        if any(not isinstance(row, tuple) or len(row) != len(set(row)) for row in collections):
            raise ValueError("Article staleness report references must be immutable and unique")
        if not self.changed_source_node_ids:
            raise ValueError("Article staleness report requires changed source references")
        if not isinstance(self.revision_changes, tuple):
            raise ValueError("Article staleness report requires immutable source revision changes")
        if tuple(sorted(row.source_node_id for row in self.revision_changes)) != tuple(sorted(self.changed_source_node_ids)):
            raise ValueError("Article staleness report must record old/new revisions for every changed source node")
        if type(self.impact_known) is not bool:
            raise ValueError("Article staleness impact status must be explicit")
        if (self.impact_known and self.review_required_node_ids
                or not self.impact_known and self.invalidated_node_ids):
            raise ValueError("Article staleness sets do not match impact-known status")
        if isinstance(self.dependency_revision, bool) or not isinstance(self.dependency_revision, int):
            raise ValueError("Article dependency revision must be an integer")


def build_article_dependency_graph(
    selection: SourceSelection,
    ledger: EvidenceLedger,
    claim_graph: ClaimGraph,
    sentences: tuple[ArticleSentence, ...],
    transformations: tuple[TransformationRecord, ...],
    paragraphs: tuple[ArticleParagraph, ...],
    sections: tuple[ArticleSection, ...],
    article: ShortArticle,
) -> ArticleDependencyGraph:
    """Map source→Evidence→Claim→Sentence→Paragraph→Section→Article lineage."""
    if ledger.selection_id != selection.selection_id or ledger.source_revision != selection.source_revision:
        raise ArticleDependencyError("Evidence Ledger does not match selected source revision")
    if (claim_graph.selection_id != selection.selection_id
            or claim_graph.source_revision != selection.source_revision
            or claim_graph.evidence_ledger_id != ledger.ledger_id):
        raise ArticleDependencyError("ClaimGraph does not match selected Evidence Ledger")
    if (article.source_selection_id != selection.selection_id
            or article.source_revision != selection.source_revision
            or article.claim_graph_id != claim_graph.graph_id):
        raise ArticleDependencyError("ShortArticle does not match selected source/ClaimGraph")
    for name, values in (
        ("sentences", sentences), ("transformations", transformations),
        ("paragraphs", paragraphs), ("sections", sections),
    ):
        if not isinstance(values, tuple) or not values:
            raise ArticleDependencyError(f"{name} must be a non-empty immutable tuple")
    if tuple(row.sentence_id for row in sentences) != article.sentence_ids:
        raise ArticleDependencyError("Article Sentence order differs from ShortArticle")
    if tuple(row.paragraph_id for row in paragraphs) != article.paragraph_ids:
        raise ArticleDependencyError("Article Paragraph order differs from ShortArticle")
    if tuple(row.section_id for row in sections) != article.section_ids:
        raise ArticleDependencyError("Article Section order differs from ShortArticle")
    if tuple(row.transformation_id for row in transformations) != article.transformation_ids:
        raise ArticleDependencyError("TransformationRecord order differs from ShortArticle")

    claims_by_id = {row.claim_id: row for row in claim_graph.claims}
    evidence_by_id = {row.evidence_id: row for row in ledger.records}
    article_claims, article_evidence = set(article.claim_ids), set(article.evidence_ids)
    if not article_claims.issubset(claims_by_id):
        raise ArticleDependencyError("ShortArticle references a Claim missing from ClaimGraph")
    if not article_evidence.issubset(evidence_by_id):
        raise ArticleDependencyError("ShortArticle references Evidence missing from Evidence Ledger")
    if any(not set(claims_by_id[value].evidence_ids).issubset(article_evidence) for value in article_claims):
        raise ArticleDependencyError("Article Evidence lineage is incomplete for one or more Claims")

    sentence_ids, paragraph_ids = set(article.sentence_ids), set(article.paragraph_ids)
    source_nodes: set[str] = set()
    edges: set[tuple[str, str]] = set()
    revision_node = source_node_id("SOURCE_REVISION", selection.source_revision)
    source_nodes.add(revision_node)

    def add_source(kind: str, value: str) -> str:
        node = source_node_id(kind, value)
        source_nodes.add(node)
        edges.add((revision_node, node))
        return node

    def derived(kind: str, value: str) -> str:
        return derived_node_id(kind, value)

    for turn_id in selection.turn_ids:
        add_source("TURN", turn_id)
    for segment_id in selection.segment_ids:
        add_source("SEGMENT", segment_id)

    for evidence_id in article.evidence_ids:
        evidence = evidence_by_id[evidence_id]
        evidence_node = derived("EVIDENCE", evidence_id)
        locator = json.loads(evidence.source_locator_json)
        for snapshot_id, snapshot_revision in evidence.context_snapshot_refs:
            edges.add((add_source("CONTEXT_SNAPSHOT", f"{snapshot_id}@{snapshot_revision}"), evidence_node))
        for knowledge_ref in evidence.participant_knowledge_refs:
            edges.add((add_source("PARTICIPANT_KNOWLEDGE", knowledge_ref), evidence_node))
        if evidence.evidence_kind == "UTTERANCE_SEGMENT":
            turn_id, segment_id = locator.get("turn_id"), locator.get("segment_id")
            if not turn_id or not segment_id:
                raise ArticleDependencyError(f"{evidence_id}: exact Turn/Segment locator is missing")
            edges.add((add_source("TURN", turn_id), evidence_node))
            edges.add((add_source("SEGMENT", segment_id), evidence_node))
        elif evidence.evidence_kind == "CONTEXT_SNAPSHOT":
            snapshot_id = locator.get("context_snapshot_id") or locator.get("source_fixture_snapshot_id")
            snapshot_revision = locator.get("snapshot_revision") or locator.get("source_fixture_snapshot_revision")
            if snapshot_id and snapshot_revision:
                edges.add((add_source("CONTEXT_SNAPSHOT", f"{snapshot_id}@{snapshot_revision}"), evidence_node))
            canonical_id, canonical_revision = locator.get("canonical_snapshot_id"), locator.get("content_sha256")
            if canonical_id and canonical_revision:
                edges.add((add_source("CONTEXT_SNAPSHOT", f"{canonical_id}@{canonical_revision}"), evidence_node))
        elif evidence.evidence_kind == "CONTEXT_STATUS_EVENT":
            event_id = locator.get("status_event_id") or locator.get("source_status_event_id")
            if event_id:
                edges.add((add_source("CONTEXT_EVENT", event_id), evidence_node))
            canonical_event = locator.get("canonical_event")
            if isinstance(canonical_event, dict) and canonical_event.get("event_id"):
                edges.add((add_source("CONTEXT_EVENT", canonical_event["event_id"]), evidence_node))
        elif evidence.evidence_kind == "PARTICIPANT_KNOWLEDGE":
            knowledge_ref = locator.get("knowledge_ref_id") or evidence.source_entity_id
            edges.add((add_source("PARTICIPANT_KNOWLEDGE", knowledge_ref), evidence_node))

    article_context_nodes: list[str] = []
    for dependency in article.context_lineage_dependencies:
        source = add_source(
            dependency.kind, f"{dependency.reference_id}@{dependency.revision}"
        )
        if dependency.evidence_ids:
            unknown_evidence = set(dependency.evidence_ids) - article_evidence
            if unknown_evidence:
                raise ArticleDependencyError(
                    f"{dependency.kind} dependency references Evidence outside Article: "
                    f"{sorted(unknown_evidence)}"
                )
            for evidence_id in dependency.evidence_ids:
                edges.add((source, derived("EVIDENCE", evidence_id)))
        else:
            if dependency.kind != "CONTEXT_BRIDGE" or not dependency.reference_only:
                raise ArticleDependencyError(
                    "only an explicitly reference-only Context Bridge may depend directly on Article metadata"
                )
            article_context_nodes.append(source)

    for claim_id in article.claim_ids:
        claim = claims_by_id[claim_id]
        claim_node = derived("CLAIM", claim_id)
        edges.add((add_source("TURN", claim.source_turn_id), claim_node))
        edges.add((add_source("SEGMENT", claim.source_segment_id), claim_node))
        edges.add((add_source("CONTEXT_ITEM", claim.context_item_id), claim_node))
        if claim.canonical_context_item_id:
            edges.add((add_source("CONTEXT_ITEM", claim.canonical_context_item_id), claim_node))
        for snapshot_id, revision in claim.context_snapshot_refs + claim.canonical_context_snapshot_refs:
            edges.add((add_source("CONTEXT_SNAPSHOT", f"{snapshot_id}@{revision}"), claim_node))
        for event_id in (claim.status_event_id,) + claim.canonical_context_event_ids:
            edges.add((add_source("CONTEXT_EVENT", event_id), claim_node))
        for knowledge_ref in claim.participant_knowledge_refs:
            edges.add((add_source("PARTICIPANT_KNOWLEDGE", knowledge_ref), claim_node))

    relation_pairs = set()
    for relation in claim_graph.relations:
        if relation.claim_id in article_claims and relation.evidence_id in article_evidence:
            edges.add((derived("EVIDENCE", relation.evidence_id), derived("CLAIM", relation.claim_id)))
            relation_pairs.add((relation.claim_id, relation.evidence_id))
    required_pairs = {
        (claim_id, evidence_id)
        for claim_id in article_claims for evidence_id in claims_by_id[claim_id].evidence_ids
    }
    if not required_pairs.issubset(relation_pairs):
        raise ArticleDependencyError("Claim-to-Evidence dependency edges are incomplete")

    for record in transformations:
        transform_node = derived("TRANSFORMATION", record.transformation_id)
        for claim_id in record.input_claim_ids:
            if claim_id not in article_claims:
                raise ArticleDependencyError("Transformation references Claim outside Article")
            edges.add((derived("CLAIM", claim_id), transform_node))
        for evidence_id in record.input_evidence_ids:
            if evidence_id not in article_evidence:
                raise ArticleDependencyError("Transformation references Evidence outside Article")
            edges.add((derived("EVIDENCE", evidence_id), transform_node))
        if len(record.output_entity_ids) != 1 or record.output_entity_ids[0] not in sentence_ids:
            raise ArticleDependencyError("Transformation output does not resolve to one Article Sentence")
        edges.add((transform_node, derived("SENTENCE", record.output_entity_ids[0])))

    for sentence in sentences:
        sentence_node = derived("SENTENCE", sentence.sentence_id)
        for claim_id in sentence.claim_ids:
            edges.add((derived("CLAIM", claim_id), sentence_node))
    for paragraph in paragraphs:
        paragraph_node = derived("PARAGRAPH", paragraph.paragraph_id)
        for sentence_id in paragraph.sentence_ids:
            if sentence_id not in sentence_ids:
                raise ArticleDependencyError("Paragraph references Sentence outside Article")
            edges.add((derived("SENTENCE", sentence_id), paragraph_node))
    for section in sections:
        section_node = derived("SECTION", section.section_id)
        for paragraph_id in section.paragraph_ids:
            if paragraph_id not in paragraph_ids:
                raise ArticleDependencyError("Section references Paragraph outside Article")
            edges.add((derived("PARAGRAPH", paragraph_id), section_node))
    article_node = derived("ARTICLE", article.article_id)
    for source_node in article_context_nodes:
        edges.add((source_node, article_node))
    for section_id in article.section_ids:
        edges.add((derived("SECTION", section_id), article_node))

    node_ids = {node for edge in edges for node in edge}
    node_ids.add(article_node)
    state = create_dependency_state(tuple(sorted(node_ids)))
    for source_id, dependent_id in sorted(edges):
        state = add_dependency(state, source_id, dependent_id, expected_revision=state.revision)
    return ArticleDependencyGraph(state, revision_node, tuple(sorted(source_nodes)), article_node)


def invalidate_article_dependencies(
    graph: ArticleDependencyGraph,
    changed_source_node_ids: tuple[str, ...],
    *,
    expected_revision: int,
    revision_changes: tuple[SourceRevisionChange, ...],
    impact_known: bool = False,
) -> tuple[ArticleDependencyGraph, ArticleStalenessReport]:
    """Mark only transitive Article descendants STALE_REVIEW_REQUIRED after source changes."""
    if impact_known is not False:
        raise ArticleDependencyError(
            "3E source changes always require review; impact_known=True cannot bypass review status"
        )
    if not isinstance(changed_source_node_ids, tuple) or not changed_source_node_ids:
        raise ArticleDependencyError("changed source references must be a non-empty immutable tuple")
    if len(changed_source_node_ids) != len(set(changed_source_node_ids)):
        raise ArticleDependencyError("changed source references must be unique")
    unknown = set(changed_source_node_ids) - set(graph.source_node_ids)
    if unknown:
        raise ArticleDependencyError(f"changed source references are outside this Article graph: {sorted(unknown)}")
    if not isinstance(revision_changes, tuple) or not revision_changes:
        raise ArticleDependencyError("each changed source node requires an explicit old/new revision record")
    if {row.source_node_id for row in revision_changes} != set(changed_source_node_ids):
        raise ArticleDependencyError("old/new revision records must match the changed source nodes exactly")
    source_revision = graph.source_revision_node_id.partition(":")[2]
    for change in revision_changes:
        kind, _, value = change.source_node_id.partition(":")
        if kind == "SOURCE_REVISION":
            expected_old_revision = value
        elif kind in {"CONTEXT_SNAPSHOT", "CONTEXT_DELTA", "CONTEXT_BRIDGE"} and "@" in value:
            expected_old_revision = value.rsplit("@", 1)[1]
        else:
            expected_old_revision = source_revision
        if change.old_revision != expected_old_revision:
            raise ArticleDependencyError(
                f"{change.source_node_id}: old revision {change.old_revision!r} does not match "
                f"the dependency graph revision {expected_old_revision!r}"
            )
    try:
        next_state = invalidate_dependents(
            graph.state, changed_source_node_ids,
            expected_revision=expected_revision, impact_known=False,
        )
    except ValueError as exc:
        raise ArticleDependencyError(str(exc)) from exc

    record = next_state.history[-1]
    affected = record.invalidated_node_ids + record.review_required_node_ids
    by_kind: dict[str, list[str]] = {}
    for node_id in affected:
        kind, _, value = node_id.partition(":")
        by_kind.setdefault(kind, []).append(value)
    report = ArticleStalenessReport(
        changed_source_node_ids=record.changed_node_ids,
        revision_changes=tuple(sorted(revision_changes, key=lambda row: row.source_node_id)),
        invalidated_node_ids=record.invalidated_node_ids,
        review_required_node_ids=record.review_required_node_ids,
        affected_claim_ids=tuple(sorted(by_kind.get("CLAIM", ()))),
        affected_evidence_ids=tuple(sorted(by_kind.get("EVIDENCE", ()))),
        affected_sentence_ids=tuple(sorted(by_kind.get("SENTENCE", ()))),
        affected_paragraph_ids=tuple(sorted(by_kind.get("PARAGRAPH", ()))),
        affected_section_ids=tuple(sorted(by_kind.get("SECTION", ()))),
        affected_article_ids=tuple(sorted(by_kind.get("ARTICLE", ()))),
        impact_known=False,
        dependency_revision=next_state.revision,
    )
    return replace(graph, state=next_state), report
