"""MC-38: source revision invalidation with selective downstream staleness."""

import unittest
import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

from research.ecp_mc.article.article_composer import (
    compose_paragraph, compose_section, compose_short_article,
)
from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
from research.ecp_mc.article.models import ContextLineageDependency
from research.ecp_mc.article.evidence_ledger import _build_context_projection
from research.ecp_mc.context_bridge import create_context_bridge
from research.ecp_mc.models.context import ContextDelta
from research.ecp_mc.article.dependency_tracker import (
    ArticleDependencyError, build_article_dependency_graph,
    SourceRevisionChange, derived_node_id, invalidate_article_dependencies, source_node_id,
)
from research.ecp_mc.article.editorial_brief import create_editorial_brief
from research.ecp_mc.article.evidence_ledger import build_evidence_ledger
from research.ecp_mc.article.outline_builder import build_outline
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.transformation import transform_dialogue


def _build_article(dialogue_ids=("MC-D01", "MC-D02", "MC-D03")):
    selection = load_source_selection(dialogue_ids)
    brief = create_editorial_brief(
        brief_id="3e-dependency-brief", revision="1",
        topic="三つの会話例",
        purpose="Internal deterministic Dialogue-to-Article transformation research",
        target_audience="Internal ECP-MC researchers",
        target_language="ja", register="plain explanatory style",
        target_level="N5-compatible target; not verified",
        source_selection=selection,
        review_requirements=("PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                             "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE"),
    )
    ledger = build_evidence_ledger(selection)
    claim_graph = build_claim_graph(selection, ledger)
    conflicts = analyze_conflicts(selection, claim_graph)
    outline = build_outline(selection, brief, claim_graph, conflicts)
    sentences, transformations, paragraphs, sections = [], [], [], []
    for outline_section in outline.sections:
        section_paragraphs = []
        for outline_paragraph in outline_section.paragraphs:
            sentence_rows, transformation_rows = transform_dialogue(
                outline_section.dialogue_id, selection, brief, ledger, claim_graph, conflicts
            )
            paragraph = compose_paragraph(
                outline_paragraph, sentence_rows, transformation_rows, selection, brief
            )
            sentences.extend(sentence_rows)
            transformations.extend(transformation_rows)
            paragraphs.append(paragraph)
            section_paragraphs.append(paragraph)
        sections.append(compose_section(outline_section, tuple(section_paragraphs), selection, brief))
    article = compose_short_article(outline, tuple(sections), selection, brief)
    dependency_graph = build_article_dependency_graph(
        selection, ledger, claim_graph, tuple(sentences), tuple(transformations),
        tuple(paragraphs), tuple(sections), article,
    )
    return (
        selection, ledger, claim_graph, tuple(sentences), tuple(transformations),
        tuple(paragraphs), tuple(sections), article, dependency_graph,
    )


def _status_map(graph):
    return {row.node_id: row.status for row in graph.state.statuses}


def _revision_change(selection, node_id, new_revision):
    kind, _, value = node_id.partition(":")
    if kind == "SOURCE_REVISION":
        old_revision = value
    elif kind in {"CONTEXT_SNAPSHOT", "CONTEXT_DELTA", "CONTEXT_BRIDGE"} and "@" in value:
        old_revision = value.rsplit("@", 1)[1]
    else:
        old_revision = selection.source_revision
    return SourceRevisionChange(node_id, old_revision, new_revision)


class ArticleDependencyTests(unittest.TestCase):
    def setUp(self):
        (
            self.selection, self.ledger, self.claim_graph, self.sentences,
            self.transformations, self.paragraphs, self.sections, self.article, self.graph,
        ) = _build_article()

    def test_builds_deterministic_acyclic_source_to_article_graph(self):
        rebuilt = build_article_dependency_graph(
            self.selection, self.ledger, self.claim_graph, self.sentences,
            self.transformations, self.paragraphs, self.sections, self.article,
        )
        self.assertEqual(self.graph, rebuilt)
        self.assertTrue(self.graph.source_node_ids)
        self.assertEqual(self.graph.article_node_id, derived_node_id("ARTICLE", self.article.article_id))
        self.assertIn(self.graph.source_revision_node_id, self.graph.source_node_ids)
        self.assertGreater(self.graph.state.revision, 0)

    def test_turn_revision_invalidates_only_its_transitive_article_branch(self):
        changed_turn = source_node_id("TURN", "D01-T01")
        updated, report = invalidate_article_dependencies(
            self.graph, (changed_turn,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed_turn, "source-rev-new-turn"),),
        )
        statuses = _status_map(updated)
        proposal_claim = next(
            row.claim_id for row in self.claim_graph.claims
            if row.dialogue_id == "MC-D01" and row.source_turn_id == "D01-T01"
        )
        affected_sentence = next(
            row.sentence_id for row in self.sentences if proposal_claim in row.claim_ids
        )
        affected_paragraph = next(row.paragraph_id for row in self.paragraphs if row.dialogue_id == "MC-D01")
        affected_section = next(row.section_id for row in self.sections if row.dialogue_id == "MC-D01")
        self.assertEqual(statuses[changed_turn], "FRESH")
        self.assertEqual(statuses[derived_node_id("CLAIM", proposal_claim)], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses[derived_node_id("SENTENCE", affected_sentence)], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses[derived_node_id("PARAGRAPH", affected_paragraph)], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses[derived_node_id("SECTION", affected_section)], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")
        for sentence in self.sentences:
            if sentence.dialogue_id in {"MC-D02", "MC-D03"} or sentence.sentence_id != affected_sentence:
                self.assertEqual(statuses[derived_node_id("SENTENCE", sentence.sentence_id)], "FRESH")
        for section in self.sections:
            if section.dialogue_id != "MC-D01":
                self.assertEqual(statuses[derived_node_id("SECTION", section.section_id)], "FRESH")
        self.assertEqual(report.affected_article_ids, (self.article.article_id,))
        self.assertIn(proposal_claim, report.affected_claim_ids)
        self.assertEqual(report.revision_changes[0].old_revision, self.selection.source_revision)
        self.assertEqual(report.revision_changes[0].new_revision, "source-rev-new-turn")

    def test_uncertain_impact_requires_review_without_claiming_known_staleness(self):
        changed_turn = source_node_id("TURN", "D02-T01")
        updated, report = invalidate_article_dependencies(
            self.graph, (changed_turn,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed_turn, "source-rev-new-uncertain"),),
            impact_known=False,
        )
        statuses = _status_map(updated)
        self.assertFalse(report.impact_known)
        self.assertTrue(report.review_required_node_ids)
        self.assertFalse(report.invalidated_node_ids)
        self.assertEqual(
            {statuses[node_id] for node_id in report.review_required_node_ids},
            {"STALE_REVIEW_REQUIRED"},
        )

    def test_known_impact_cannot_bypass_required_review_status(self):
        with self.assertRaises(ArticleDependencyError):
            invalidate_article_dependencies(
                self.graph, (source_node_id("TURN", "D01-T01"),),
                expected_revision=self.graph.state.revision,
                revision_changes=(_revision_change(
                    self.selection, source_node_id("TURN", "D01-T01"), "source-rev-new-known"
                ),),
                impact_known=True,
            )

    def test_unknown_source_reference_is_rejected(self):
        with self.assertRaises(ArticleDependencyError):
            invalidate_article_dependencies(
                self.graph, ("TURN:UNKNOWN-TURN",),
                expected_revision=self.graph.state.revision,
                revision_changes=(SourceRevisionChange("TURN:UNKNOWN-TURN", "old", "new"),),
            )

    def test_missing_revision_change_record_is_rejected(self):
        with self.assertRaises(ArticleDependencyError):
            invalidate_article_dependencies(
                self.graph, (source_node_id("TURN", "D01-T01"),),
                expected_revision=self.graph.state.revision, revision_changes=(),
            )

    def test_old_revision_mismatch_is_rejected(self):
        changed = source_node_id("TURN", "D01-T01")
        with self.assertRaises(ArticleDependencyError):
            invalidate_article_dependencies(
                self.graph, (changed,), expected_revision=self.graph.state.revision,
                revision_changes=(SourceRevisionChange(changed, "wrong-old-revision", "new-revision"),),
            )

    def test_stale_dependency_revision_is_rejected(self):
        with self.assertRaises(ArticleDependencyError):
            invalidate_article_dependencies(
                self.graph, (source_node_id("TURN", "D01-T01"),),
                expected_revision=self.graph.state.revision - 1,
                revision_changes=(_revision_change(
                    self.selection, source_node_id("TURN", "D01-T01"), "source-rev-new-stale"
                ),),
            )

    def test_source_revision_change_invalidates_all_derived_content(self):
        updated, report = invalidate_article_dependencies(
            self.graph, (self.graph.source_revision_node_id,),
            expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(
                self.selection, self.graph.source_revision_node_id, "git-blob:new-source-revision"
            ),),
        )
        statuses = _status_map(updated)
        self.assertEqual(report.affected_article_ids, (self.article.article_id,))
        self.assertTrue(report.affected_claim_ids)
        self.assertTrue(report.affected_sentence_ids)
        self.assertTrue(report.affected_paragraph_ids)
        self.assertTrue(report.affected_section_ids)
        self.assertEqual(statuses[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_context_snapshot_change_reaches_dependent_claims(self):
        claim = next(row for row in self.claim_graph.claims if row.dialogue_id == "MC-D03")
        snapshot_id, snapshot_revision = claim.canonical_context_snapshot_refs[0]
        changed = source_node_id("CONTEXT_SNAPSHOT", f"{snapshot_id}@{snapshot_revision}")
        updated, report = invalidate_article_dependencies(
            self.graph, (changed,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed, "snapshot-revision-new"),),
        )
        self.assertTrue(report.affected_claim_ids)
        self.assertTrue(report.affected_paragraph_ids)
        self.assertEqual(_status_map(updated)[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_source_segment_change_reaches_only_its_claim_and_article(self):
        claim = next(row for row in self.claim_graph.claims if row.dialogue_id == "MC-D02")
        changed = source_node_id("SEGMENT", claim.source_segment_id)
        updated, report = invalidate_article_dependencies(
            self.graph, (changed,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed, "segment-revision-new"),),
        )
        self.assertIn(claim.claim_id, report.affected_claim_ids)
        self.assertEqual(_status_map(updated)[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_context_item_change_reaches_its_claim_and_article(self):
        claim = next(row for row in self.claim_graph.claims if row.dialogue_id == "MC-D01")
        changed = source_node_id("CONTEXT_ITEM", claim.context_item_id)
        updated, report = invalidate_article_dependencies(
            self.graph, (changed,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed, "context-item-revision-new"),),
        )
        self.assertIn(claim.claim_id, report.affected_claim_ids)
        self.assertEqual(_status_map(updated)[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_context_event_change_reaches_its_claim_and_article(self):
        claim = next(row for row in self.claim_graph.claims if row.canonical_context_event_ids)
        changed = source_node_id("CONTEXT_EVENT", claim.canonical_context_event_ids[0])
        updated, report = invalidate_article_dependencies(
            self.graph, (changed,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed, "context-event-revision-new"),),
        )
        self.assertIn(claim.claim_id, report.affected_claim_ids)
        self.assertEqual(_status_map(updated)[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_participant_knowledge_change_reaches_claim_and_article(self):
        claim = next(row for row in self.claim_graph.claims if row.participant_knowledge_refs)
        changed = source_node_id("PARTICIPANT_KNOWLEDGE", claim.participant_knowledge_refs[0])
        updated, report = invalidate_article_dependencies(
            self.graph, (changed,), expected_revision=self.graph.state.revision,
            revision_changes=(_revision_change(self.selection, changed, "knowledge-revision-new"),),
        )
        self.assertIn(claim.claim_id, report.affected_claim_ids)
        self.assertEqual(_status_map(updated)[self.graph.article_node_id], "STALE_REVIEW_REQUIRED")

    def test_context_lineage_dependencies_require_explicit_delta_and_bridge_evidence_modes(self):
        with self.assertRaises(ValueError):
            ContextLineageDependency(
                kind="CONTEXT_DELTA", reference_id="delta-without-evidence",
                revision="delta-rev-1",
            )
        with self.assertRaises(ValueError):
            ContextLineageDependency(
                kind="CONTEXT_BRIDGE", reference_id="bridge-without-evidence",
                revision="1:hash",
            )
        with self.assertRaises(ValueError):
            ContextLineageDependency(
                kind="CONTEXT_BRIDGE", reference_id="bridge-reference-only-with-evidence",
                revision="1:hash", evidence_ids=("EV-1",), reference_only=True,
            )
        with self.assertRaises(ValueError):
            ContextLineageDependency(
                kind="CONTEXT_DELTA", reference_id="delta-reference-only",
                revision="delta-rev-1", evidence_ids=("EV-1",), reference_only=True,
            )

    def test_context_delta_and_reference_only_bridge_lineage_from_2a_are_tracked_selectively(self):
        # The manifest explicitly labels the Bridge as a test-only reference boundary.
        manifest_path = (
            Path(__file__).resolve().parents[3] / "docs" / "research" / "fixtures"
            / "multi-sentence-context-lineage-adapter-v0.1.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["fixture_kind"], "DERIVED_TEST_MANIFEST")
        self.assertEqual(manifest["source_fixture"]["fixture_set_id"], "ECP-MC-PILOT-DRAFT-01")
        self.assertFalse(manifest["bridge_test_case"]["asserts_event_continuity"])
        self.assertEqual(manifest["bridge_test_case"]["bridge_type"], "REFERENCE_ONLY")

        projection = _build_context_projection(self.selection)
        d01_snapshot_rows = [
            (source, canonical) for dialogue_id, source, canonical in projection["snapshots"]
            if dialogue_id == "MC-D01"
        ]
        d01_snapshots = [canonical for _source, canonical in d01_snapshot_rows]
        d02_snapshots = [
            canonical for dialogue_id, _source, canonical in projection["snapshots"]
            if dialogue_id == "MC-D02"
        ]
        self.assertGreaterEqual(len(d01_snapshots), 2)
        self.assertGreaterEqual(len(d02_snapshots), 1)
        before, after = d01_snapshots[0], d01_snapshots[1]
        self.assertEqual(
            d01_snapshot_rows[0][0]["context_snapshot_id"],
            manifest["context_delta_test_case"]["from_source_snapshot_id"],
        )
        self.assertEqual(
            d01_snapshot_rows[1][0]["context_snapshot_id"],
            manifest["context_delta_test_case"]["to_source_snapshot_id"],
        )
        before_payload, after_payload = json.loads(before.canonical_payload), json.loads(after.canonical_payload)

        before_items = {row.context_item_id: asdict(row) for row in before.items}
        after_items = {row.context_item_id: asdict(row) for row in after.items}
        before_knowledge = {
            (row.context_item_id, row.participant_id): asdict(row)
            for row in before.participant_knowledge
        }
        after_knowledge = {
            (row.context_item_id, row.participant_id): asdict(row)
            for row in after.participant_knowledge
        }
        before_events = {row["event_id"]: row for row in before_payload["ordered_events"]}
        after_events = {row["event_id"]: row for row in after_payload["ordered_events"]}
        common_events = set(before_events) & set(after_events)
        delta = ContextDelta(
            from_snapshot_id=before.snapshot_id,
            to_snapshot_id=after.snapshot_id,
            added_item_ids=tuple(sorted(set(after_items) - set(before_items))),
            removed_item_ids=tuple(sorted(set(before_items) - set(after_items))),
            changed_item_ids=tuple(sorted(
                key for key in set(before_items) & set(after_items)
                if before_items[key] != after_items[key]
            )),
            changed_participant_knowledge=tuple(sorted(
                key for key in set(before_knowledge) & set(after_knowledge)
                if before_knowledge[key] != after_knowledge[key]
            )),
            added_event_ids=tuple(sorted(set(after_events) - set(before_events))),
            removed_event_ids=tuple(sorted(set(before_events) - set(after_events))),
            changed_event_ids=tuple(sorted(
                key for key in common_events if before_events[key] != after_events[key]
            )),
            event_order_changed=(
                tuple(value for value in before.ordered_event_ids if value in common_events)
                != tuple(value for value in after.ordered_event_ids if value in common_events)
            ),
            policy_version_changed=before.policy_version != after.policy_version,
            policy_inputs_changed=before_payload["policy"] != after_payload["policy"],
            invalidation_history_changed=False,
            review_resolution_history_changed=False,
        )
        delta_revision = hashlib.sha256(
            json.dumps(asdict(delta), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        added_event_ids = set(delta.added_event_ids)
        d01_evidence_ids = tuple(
            row.evidence_id for row in self.ledger.records
            if row.dialogue_id == "MC-D01"
            and row.evidence_id in self.article.evidence_ids
            and (
                (row.evidence_kind == "CONTEXT_STATUS_EVENT" and row.source_entity_id in added_event_ids)
                or (
                    row.evidence_kind == "UTTERANCE_SEGMENT"
                    and json.loads(row.source_locator_json).get("turn_id") == "D01-T01"
                )
                or (
                    row.evidence_kind == "CONTEXT_SNAPSHOT"
                    and row.source_entity_id in {f"3B:{before.snapshot_id}", f"3B:{after.snapshot_id}"}
                )
            )
        )
        self.assertTrue(d01_evidence_ids)

        bridge = create_context_bridge(
            d01_snapshots[-1],
            d02_snapshots[0],
            context_bridge_id=manifest["bridge_test_case"]["context_bridge_id"],
            bridge_type="REFERENCE_ONLY",
            selected_context_item_ids=(),
            excluded_context_item_ids=tuple(item.context_item_id for item in d01_snapshots[-1].items),
            transformation="REFERENCE_ONLY",
            recipient_scope=(),
            reason=manifest["bridge_test_case"]["reason"],
        )
        self.assertEqual(bridge.review_status, "NEEDS_REVIEW")
        self.assertEqual(bridge.knowledge_transfer_status, "NONE")
        self.assertEqual(bridge.selected_context_item_ids, ())

        delta_dependency = ContextLineageDependency(
            kind="CONTEXT_DELTA",
            reference_id=f"{delta.from_snapshot_id}->{delta.to_snapshot_id}",
            revision=delta_revision,
            evidence_ids=d01_evidence_ids,
        )
        bridge_dependency = ContextLineageDependency(
            kind="CONTEXT_BRIDGE",
            reference_id=bridge.context_bridge_id,
            revision=f"{bridge.revision}:{bridge.content_sha256}",
            evidence_ids=(),
            reference_only=True,
        )
        article_with_lineage = replace(
            self.article,
            context_bridge_refs=(bridge.context_bridge_id,),
            context_lineage_dependencies=(delta_dependency, bridge_dependency),
        )
        graph = build_article_dependency_graph(
            self.selection, self.ledger, self.claim_graph, self.sentences,
            self.transformations, self.paragraphs, self.sections, article_with_lineage,
        )
        delta_node = source_node_id(
            "CONTEXT_DELTA", f"{delta_dependency.reference_id}@{delta_dependency.revision}"
        )
        bridge_node = source_node_id(
            "CONTEXT_BRIDGE", f"{bridge_dependency.reference_id}@{bridge_dependency.revision}"
        )
        edges = {(edge.source_id, edge.dependent_id) for edge in graph.state.edges}
        self.assertTrue(any(source == delta_node for source, _ in edges))
        self.assertIn((bridge_node, graph.article_node_id), edges)
        self.assertFalse(article_with_lineage.cross_dialogue_synthesis)

        updated, report = invalidate_article_dependencies(
            graph, (delta_node,), expected_revision=graph.state.revision,
            revision_changes=(SourceRevisionChange(
                delta_node, delta_dependency.revision, "delta-revision-2"
            ),),
        )
        statuses = _status_map(updated)
        self.assertTrue(report.affected_claim_ids)
        self.assertTrue(report.affected_evidence_ids)
        self.assertEqual(statuses[graph.article_node_id], "STALE_REVIEW_REQUIRED")
        for sentence in self.sentences:
            if sentence.dialogue_id in {"MC-D02", "MC-D03"}:
                self.assertEqual(
                    statuses[derived_node_id("SENTENCE", sentence.sentence_id)], "FRESH"
                )

        bridge_updated, bridge_report = invalidate_article_dependencies(
            graph, (bridge_node,), expected_revision=graph.state.revision,
            revision_changes=(SourceRevisionChange(
                bridge_node, bridge_dependency.revision, "2:next-content-sha"
            ),),
        )
        self.assertFalse(bridge_report.affected_evidence_ids)
        self.assertFalse(bridge_report.affected_claim_ids)
        self.assertEqual(
            _status_map(bridge_updated)[graph.article_node_id], "STALE_REVIEW_REQUIRED"
        )


if __name__ == "__main__":
    unittest.main()
