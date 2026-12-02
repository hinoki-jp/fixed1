"""MC-38: source revision invalidation with selective downstream staleness."""

import unittest

from research.ecp_mc.article.article_composer import (
    compose_paragraph, compose_section, compose_short_article,
)
from research.ecp_mc.article.claim_graph import build_claim_graph
from research.ecp_mc.article.conflict_analyzer import analyze_conflicts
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
    elif kind == "CONTEXT_SNAPSHOT" and "@" in value:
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


if __name__ == "__main__":
    unittest.main()
