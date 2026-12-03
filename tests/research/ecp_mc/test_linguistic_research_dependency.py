"""Tests for in-memory Research Dependency Adapter and change propagation."""

from __future__ import annotations

import hashlib
import unittest

from research.ecp_mc.linguistic_research import (
    AnalysisRunRef,
    EvidenceReference,
    EvidenceReferenceRef,
    FindingEvidenceRelation,
    FindingRelation,
    LinguisticAnalysisRun,
    LinguisticFinding,
    LinguisticFindingRef,
    LinguisticResearchRequest,
    ResearchRequestRef,
    ResearchScope,
    canonical_json_object,
)
from research.ecp_mc.linguistic_research.dependency import (
    DependencyNodeRef,
    analyze_dependency_impact,
    build_dependency_snapshot,
)


def make_evidence(revision: int, excerpt: str) -> EvidenceReference:
    return EvidenceReference(
        evidence_ref_id="E-001",
        revision=revision,
        source_id="SOURCE-001",
        source_type="RESEARCH_ARTICLE",
        source_revision=f"revision-{revision}",
        evidence_kind="TEXT_EXCERPT",
        locator_scheme="TEST_SECTION",
        locator_json=canonical_json_object({"section": "2.1", "offset": 12}),
        content_sha256=hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
        provenance_json=canonical_json_object({
            "source": "dependency-adapter-test",
            "source_revision": f"revision-{revision}",
        }),
        excerpt_text=excerpt,
        language="ja",
        rights_basis="RESEARCH_ONLY",
        usage_scope="INTERNAL_RESEARCH_ONLY",
    )


def make_scope() -> ResearchScope:
    return ResearchScope(
        phenomenon="Dependency propagation test",
        languages=("ja",),
        unit_of_analysis=("utterance",),
        population_or_domain="Unit test fixture",
    )


def make_request(evidence: EvidenceReference, revision: int) -> LinguisticResearchRequest:
    return LinguisticResearchRequest(
        request_id="REQ-001",
        revision=revision,
        research_question="Does the dependency graph track revisions?",
        scope=make_scope(),
        objectives=("Track source changes",),
        planned_methods=("Deterministic dependency analysis",),
        input_evidence_refs=(
            EvidenceReferenceRef(
                evidence.evidence_ref_id, evidence.revision, evidence.content_sha256
            ),
        ),
    )


def make_run(
    request: LinguisticResearchRequest,
    evidence: EvidenceReference,
    revision: int,
    run_id: str = "RUN-001",
) -> LinguisticAnalysisRun:
    return LinguisticAnalysisRun(
        run_id=run_id,
        request_ref=ResearchRequestRef(request.request_id, request.revision),
        revision=revision,
        method_type="DEPENDENCY_TEST",
        method_version="0.1",
        execution_mode="DETERMINISTIC",
        input_evidence_refs=(
            EvidenceReferenceRef(
                evidence.evidence_ref_id, evidence.revision, evidence.content_sha256
            ),
        ),
        parameters_json=canonical_json_object({"run_revision": revision}),
        status="COMPLETED",
        started_at="2026-12-03T10:00:00+07:00",
        completed_at="2026-12-03T10:00:01+07:00",
    )


def make_finding(
    request: LinguisticResearchRequest,
    run: LinguisticAnalysisRun,
    evidence: EvidenceReference,
    finding_id: str = "F-001",
    revision: int = 1,
    epistemic_status: str = "CANDIDATE",
) -> LinguisticFinding:
    finding_ref = LinguisticFindingRef(finding_id, revision)
    return LinguisticFinding(
        finding_id=finding_id,
        revision=revision,
        finding_type="TEST_OBSERVATION",
        statement="The finding depends on the analysis run and evidence.",
        scope=make_scope(),
        request_ref=ResearchRequestRef(request.request_id, request.revision),
        analysis_run_refs=(AnalysisRunRef(run.run_id, run.revision),),
        evidence_relations=(
            FindingEvidenceRelation(
                relation_id=f"{finding_id}-EVIDENCE-{revision}",
                finding_ref=finding_ref,
                evidence_ref=EvidenceReferenceRef(
                    evidence.evidence_ref_id, evidence.revision, evidence.content_sha256
                ),
                relation_type="SUPPORTS",
                rationale="Test fixture evidence supports the observation.",
            ),
        ),
        epistemic_status=epistemic_status,
        review_status="NOT_REVIEWED",
    )


def snapshot(evidence, request, run, findings, relations=(), validate=True):
    runs = run if isinstance(run, tuple) else (run,)
    evidence_items = evidence if isinstance(evidence, tuple) else (evidence,)
    return build_dependency_snapshot(
        request=request,
        analysis_runs=runs,
        findings=tuple(findings),
        evidence_references=evidence_items,
        finding_relations=tuple(relations),
        validate=validate,
    )


class ResearchDependencyAdapterTests(unittest.TestCase):
    def test_evidence_change_propagates_and_detects_stale_then_refreshed_dependents(self):
        old_evidence = make_evidence(1, "父")
        old_request = make_request(old_evidence, 1)
        old_run = make_run(old_request, old_evidence, 1)
        old_finding = make_finding(old_request, old_run, old_evidence)
        previous = snapshot(old_evidence, old_request, old_run, (old_finding,))

        new_evidence = make_evidence(2, "お父さん")
        self.assertEqual(previous.get("EVIDENCE", "E-001").revision, 1)
        self.assertEqual(previous.get("EVIDENCE", "E-001").content_hash,
                         old_evidence.content_sha256)
        # Deliberately leave all dependents on the previous Evidence revision.
        stale_current = snapshot(
            new_evidence, old_request, old_run, (old_finding,), validate=False
        )
        root = DependencyNodeRef(
            "EVIDENCE", old_evidence.evidence_ref_id,
            old_evidence.revision, old_evidence.content_sha256,
        )
        stale_report = analyze_dependency_impact(
            previous=previous, current=stale_current, changed_roots=(root,)
        )
        self.assertEqual(
            {(item.kind, item.object_id, item.status) for item in stale_report.affected},
            {
                ("RESEARCH_REQUEST", "REQ-001", "STALE"),
                ("ANALYSIS_RUN", "RUN-001", "STALE"),
                ("FINDING", "F-001", "STALE"),
            },
        )
        self.assertFalse(stale_report.is_fully_refreshed)

        refreshed_request = make_request(new_evidence, 2)
        refreshed_run = make_run(refreshed_request, new_evidence, 2)
        refreshed_finding = make_finding(
            refreshed_request, refreshed_run, new_evidence, revision=2
        )
        refreshed_current = snapshot(
            new_evidence, refreshed_request, refreshed_run, (refreshed_finding,)
        )
        refreshed_report = analyze_dependency_impact(
            previous=previous, current=refreshed_current, changed_roots=(root,)
        )
        self.assertEqual(len(refreshed_report.refreshed), 3)
        self.assertEqual(len(refreshed_report.stale), 0)
        self.assertTrue(refreshed_report.is_fully_refreshed)

    def test_analysis_run_change_invalidates_dependent_finding_until_refreshed(self):
        evidence = make_evidence(1, "父")
        request = make_request(evidence, 1)
        old_run = make_run(request, evidence, 1)
        old_finding = make_finding(request, old_run, evidence)
        previous = snapshot(evidence, request, old_run, (old_finding,))

        new_run = make_run(request, evidence, 2)
        stale_current = snapshot(
            evidence, request, new_run, (old_finding,), validate=False
        )
        root = DependencyNodeRef("ANALYSIS_RUN", old_run.run_id, old_run.revision)
        report = analyze_dependency_impact(
            previous=previous, current=stale_current, changed_roots=(root,)
        )
        self.assertEqual(
            [(item.kind, item.status) for item in report.affected],
            [("FINDING", "STALE")],
        )

        refreshed_finding = make_finding(
            request, new_run, evidence, revision=2
        )
        refreshed_current = snapshot(evidence, request, new_run, (refreshed_finding,))
        refreshed = analyze_dependency_impact(
            previous=previous, current=refreshed_current, changed_roots=(root,)
        )
        self.assertEqual(refreshed.affected[0].status, "REFRESHED")
        self.assertTrue(refreshed.is_fully_refreshed)

    def test_finding_relation_propagates_revision_to_dependent_finding(self):
        evidence = make_evidence(1, "父")
        request = make_request(evidence, 1)
        run = make_run(request, evidence, 1)
        source_old = make_finding(request, run, evidence, "F-SOURCE", 1)
        target = make_finding(request, run, evidence, "F-TARGET", 1)
        old_relation = FindingRelation(
            relation_id="REL-001",
            source_finding_ref=LinguisticFindingRef("F-SOURCE", 1),
            target_finding_ref=LinguisticFindingRef("F-TARGET", 1),
            relation_type="QUALIFIES",
            rationale="Target finding qualifies the source finding.",
        )
        previous = snapshot(
            evidence, request, run, (source_old, target), (old_relation,)
        )

        source_new = make_finding(request, run, evidence, "F-SOURCE", 2)
        new_relation = FindingRelation(
            relation_id="REL-002",
            source_finding_ref=LinguisticFindingRef("F-SOURCE", 1),
            target_finding_ref=LinguisticFindingRef("F-TARGET", 1),
            relation_type="QUALIFIES",
            rationale="Target finding still points to the old source revision.",
        )
        current = snapshot(
            evidence, request, run, (source_new, target), (new_relation,), validate=False
        )
        root = DependencyNodeRef("FINDING", "F-SOURCE", 1)
        report = analyze_dependency_impact(
            previous=previous, current=current, changed_roots=(root,)
        )
        target_item = next(item for item in report.affected if item.object_id == "F-TARGET")
        self.assertEqual(target_item.status, "STALE")
        self.assertEqual(target_item.depth, 1)


    def test_request_revision_change_marks_old_run_and_finding_stale_then_recovers(self):
        evidence = make_evidence(1, "父")
        old_request = make_request(evidence, 1)
        old_run = make_run(old_request, evidence, 1)
        old_finding = make_finding(old_request, old_run, evidence)
        previous = snapshot(evidence, old_request, old_run, (old_finding,))

        edited_request = make_request(evidence, 2)
        stale_current = snapshot(
            evidence, edited_request, old_run, (old_finding,), validate=False
        )
        root = DependencyNodeRef("RESEARCH_REQUEST", "REQ-001", 1)
        stale = analyze_dependency_impact(
            previous=previous, current=stale_current, changed_roots=(root,)
        )
        self.assertEqual(
            {(item.kind, item.object_id, item.status) for item in stale.affected},
            {
                ("ANALYSIS_RUN", "RUN-001", "STALE"),
                ("FINDING", "F-001", "STALE"),
            },
        )

        new_run = make_run(edited_request, evidence, 1, run_id="RUN-002")
        updated_finding = make_finding(
            edited_request, new_run, evidence, revision=2
        )
        recovered = snapshot(evidence, edited_request, new_run, (updated_finding,))
        report = analyze_dependency_impact(
            previous=previous, current=recovered, changed_roots=(root,)
        )
        self.assertEqual(previous.get("RESEARCH_REQUEST", "REQ-001").revision, 1)
        self.assertEqual(recovered.get("RESEARCH_REQUEST", "REQ-001").revision, 2)
        self.assertIn("RUN-002", {node.object_id for node in recovered.nodes})
        self.assertIn(("RUN-001", "REMOVED"), {
            (item.object_id, item.status) for item in report.affected
            if item.kind == "ANALYSIS_RUN"
        })
        self.assertIn(("RUN-002", "ADDED"), {
            (item.object_id, item.status) for item in report.affected
            if item.kind == "ANALYSIS_RUN"
        })
        self.assertEqual(
            next(item.status for item in report.affected
                 if item.kind == "FINDING" and item.object_id == "F-001"),
            "REFRESHED",
        )

    def test_analysis_run_is_recreated_with_new_identity_and_finding_is_relinked(self):
        evidence = make_evidence(1, "父")
        request = make_request(evidence, 1)
        old_run = make_run(request, evidence, 1)
        old_finding = make_finding(request, old_run, evidence)
        previous = snapshot(evidence, request, old_run, (old_finding,))

        new_run = make_run(request, evidence, 1, run_id="RUN-002")
        stale_current = snapshot(
            evidence, request, (old_run, new_run), (old_finding,), validate=False
        )
        root = DependencyNodeRef("ANALYSIS_RUN", "RUN-001", 1)
        stale = analyze_dependency_impact(
            previous=previous, current=stale_current, changed_roots=(root,)
        )
        self.assertEqual(
            next(item.status for item in stale.affected
                 if item.kind == "FINDING" and item.object_id == "F-001"),
            "STALE",
        )

        updated_finding = make_finding(
            request, new_run, evidence, revision=2
        )
        recovered = snapshot(
            evidence, request, (new_run,), (updated_finding,)
        )
        report = analyze_dependency_impact(
            previous=previous, current=recovered, changed_roots=(root,)
        )
        self.assertEqual(previous.get("ANALYSIS_RUN", "RUN-001").revision, 1)
        self.assertIsNone(recovered.get("ANALYSIS_RUN", "RUN-001"))
        self.assertEqual(recovered.get("ANALYSIS_RUN", "RUN-002").revision, 1)
        self.assertEqual(
            next(item.status for item in report.affected
                 if item.kind == "FINDING" and item.object_id == "F-001"),
            "REFRESHED",
        )

    def test_finding_revision_and_supersedes_relation_preserve_old_history(self):
        evidence = make_evidence(1, "父")
        request = make_request(evidence, 1)
        run = make_run(request, evidence, 1)
        prior_source = make_finding(
            request, run, evidence, "F-NEW", revision=1
        )
        prior_target = make_finding(
            request, run, evidence, "F-OLD", revision=1
        )
        previous = snapshot(
            evidence, request, run, (prior_source, prior_target)
        )

        updated_source = make_finding(
            request, run, evidence, "F-NEW", revision=2
        )
        superseded_target = make_finding(
            request, run, evidence, "F-OLD", revision=2,
            epistemic_status="SUPERSEDED",
        )
        supersedes = FindingRelation(
            relation_id="REL-SUPERSEDES-001",
            source_finding_ref=LinguisticFindingRef("F-NEW", 2),
            target_finding_ref=LinguisticFindingRef("F-OLD", 2),
            relation_type="SUPERSEDES",
            rationale="The revised finding supersedes the earlier conclusion.",
        )
        current = snapshot(
            evidence, request, run, (updated_source, superseded_target),
            relations=(supersedes,),
        )
        root = DependencyNodeRef("FINDING", "F-NEW", 1)
        report = analyze_dependency_impact(
            previous=previous, current=current, changed_roots=(root,)
        )

        self.assertEqual(previous.get("FINDING", "F-NEW").revision, 1)
        self.assertEqual(previous.get("FINDING", "F-OLD").revision, 1)
        self.assertEqual(current.get("FINDING", "F-NEW").revision, 2)
        self.assertEqual(current.get("FINDING", "F-OLD").revision, 2)
        self.assertEqual(
            next(item.status for item in report.affected
                 if item.kind == "FINDING" and item.object_id == "F-OLD"),
            "REFRESHED",
        )
        self.assertEqual(superseded_target.epistemic_status, "SUPERSEDED")
        target_node = current.get("FINDING", "F-OLD")
        self.assertIn(
            DependencyNodeRef("FINDING", "F-NEW", 2),
            target_node.dependencies,
        )

    def test_rejects_changed_root_that_does_not_match_previous_snapshot(self):
        evidence = make_evidence(1, "父")
        request = make_request(evidence, 1)
        run = make_run(request, evidence, 1)
        finding = make_finding(request, run, evidence)
        graph = snapshot(evidence, request, run, (finding,))
        with self.assertRaisesRegex(ValueError, "exact previous revision"):
            analyze_dependency_impact(
                previous=graph,
                current=graph,
                changed_roots=(DependencyNodeRef("EVIDENCE", "E-001", 2),),
            )


if __name__ == "__main__":
    unittest.main()
