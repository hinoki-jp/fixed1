"""Revision lifecycle and dependency recovery integration tests using pinned raw MRMP artifacts.

These tests exercise five lifecycle slices through the real MRMP adapter and
Research Core contracts. They are deterministic and in-memory; no persistence,
UI, network access, or linguistic approval is implied.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from dataclasses import replace
from pathlib import Path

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
    validate_research_graph,
    build_dependency_snapshot,
    analyze_dependency_impact,
    DependencyNodeRef,
)
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_DIALOGUE_ROOT,
    MRMP_INTERLOCUTORS_PATH,
    MRMP_LICENSE_PATH,
    MRMP_SOURCE_REVISION,
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
    build_mrmp_evidence_references,
)

FIXTURE_ROOT = Path(__file__).parent.parent.parent / "fixtures" / "mrmp"
DIALOGUE_10501 = f"{MRMP_DIALOGUE_ROOT}/B10501.json"
DIALOGUE_10901 = f"{MRMP_DIALOGUE_ROOT}/B10901.json"


def read_fixture(relative_path: str) -> str:
    return (FIXTURE_ROOT / relative_path).read_text(encoding="utf-8")


def load_real_mrmp_evidence() -> tuple[EvidenceReference, ...]:
    """Verify complete pinned raw artifacts before extracting real evidence."""
    raw_10501 = read_fixture(DIALOGUE_10501)
    raw_10901 = read_fixture(DIALOGUE_10901)
    raw_interlocutors = read_fixture(MRMP_INTERLOCUTORS_PATH)
    raw_license = read_fixture(MRMP_LICENSE_PATH)

    dialogue_10501 = MRMPDialogueRecord.from_raw_content(
        raw_content=raw_10501,
        source_revision=MRMP_SOURCE_REVISION,
        source_path=DIALOGUE_10501,
    )
    dialogue_10901 = MRMPDialogueRecord.from_raw_content(
        raw_content=raw_10901,
        source_revision=MRMP_SOURCE_REVISION,
        source_path=DIALOGUE_10901,
    )
    enoki = MRMPInterlocutorRecord.from_raw_content(
        raw_content=raw_interlocutors,
        interlocutor_id="えのき",
        source_revision=MRMP_SOURCE_REVISION,
    )
    tebasaki = MRMPInterlocutorRecord.from_raw_content(
        raw_content=raw_interlocutors,
        interlocutor_id="てばさき",
        source_revision=MRMP_SOURCE_REVISION,
    )
    license_evidence = MRMPLicenseEvidence.from_raw_content(
        raw_content=raw_license,
        source_revision=MRMP_SOURCE_REVISION,
    )
    bundle = MRMPSourceBundle(
        dialogues=(dialogue_10501, dialogue_10901),
        interlocutors=(enoki, tebasaki),
        license_evidence=license_evidence,
    )
    evidence = build_mrmp_evidence_references(
        bundle,
        utterance_ids_by_dialogue={
            "B10501": (9, 13),
            "B10901": (9, 13),
        },
    )
    if len(evidence) != 6:
        raise AssertionError("expected four utterance and two interlocutor EvidenceReferences")
    return evidence


def make_scope() -> ResearchScope:
    return ResearchScope(
        phenomenon="Contextual use of Japanese family reference terms",
        languages=("ja",),
        unit_of_analysis=("utterance", "speaker_relationship_metadata"),
        population_or_domain="Selected pinned MRMP family-dialogue records",
        registers=("text_chat",),
        conditions=("Internal research only",),
    )


def evidence_ref(item: EvidenceReference) -> EvidenceReferenceRef:
    return EvidenceReferenceRef(
        item.evidence_ref_id, item.revision, item.content_sha256
    )


def make_request(
    evidence: tuple[EvidenceReference, ...], revision: int = 1
) -> LinguisticResearchRequest:
    return LinguisticResearchRequest(
        request_id="REQ-MRMP-LIFECYCLE-001",
        revision=revision,
        research_question=(
            "What do the selected MRMP utterances and relationship metadata "
            "establish about Japanese family-reference forms and context?"
            if revision == 1 else
            "How do family-reference forms relate to speaker, hearer, referent "
            "and surrounding dialogue context in the selected MRMP records?"
        ),
        scope=make_scope(),
        objectives=(
            "Preserve source-level evidence and provenance",
            "Separate lexical observations from contextual interpretation",
            "Avoid unsupported referent and chronology claims",
        ),
        planned_methods=(
            "Deterministic evidence trace",
            "Contextual comparison of selected dialogue records",
        ),
        input_evidence_refs=tuple(evidence_ref(item) for item in evidence),
        inference_policy="MIXED",
    )


def make_run(
    request: LinguisticResearchRequest,
    evidence: tuple[EvidenceReference, ...],
    run_id: str = "RUN-MRMP-LIFECYCLE-001",
) -> LinguisticAnalysisRun:
    return LinguisticAnalysisRun(
        run_id=run_id,
        request_ref=ResearchRequestRef(request.request_id, request.revision),
        revision=1,
        method_type="MRMP_CONTEXTUAL_EVIDENCE_TRACE",
        method_version="0.1",
        execution_mode="DETERMINISTIC",
        input_evidence_refs=tuple(evidence_ref(item) for item in evidence),
        parameters_json=canonical_json_object({
            "source_revision": f"git:{MRMP_SOURCE_REVISION}",
            "evidence_count": len(evidence),
            "lifecycle_test": True,
        }),
        status="COMPLETED",
        started_at="2026-12-03T22:30:00+07:00",
        completed_at="2026-12-03T22:30:01+07:00",
        tool_or_model="MRMP Evidence Adapter + Linguistic Research Core",
        tool_or_model_version="0.1",
    )


def make_findings(
    request: LinguisticResearchRequest,
    run: LinguisticAnalysisRun,
    evidence: tuple[EvidenceReference, ...],
    revision: int = 1,
) -> tuple[LinguisticFinding, ...]:
    groups = (
        ("LF-MRMP-LEXICAL-001", evidence[2:4],
         "B10901 utterance 9 contains 父, while utterance 13 contains お父さん."),
        ("LF-MRMP-CONTROL-001", evidence[0:2],
         "The selected B10501 utterances concern a weather discussion."),
        ("LF-MRMP-RELATION-001", evidence[4:6],
         "MRMP interlocutor metadata records reciprocal relationship details for えのき and てばさき."),
    )
    result = []
    for finding_id, linked_evidence, statement in groups:
        finding_ref = LinguisticFindingRef(finding_id, revision)
        relations = tuple(
            FindingEvidenceRelation(
                relation_id=f"{finding_id}:REV:{revision}:EVIDENCE:{index}",
                finding_ref=finding_ref,
                evidence_ref=evidence_ref(item),
                relation_type="SUPPORTS",
                rationale="The exact pinned MRMP source item supports this bounded observation.",
            )
            for index, item in enumerate(linked_evidence, start=1)
        )
        limitations = ()
        if finding_id == "LF-MRMP-LEXICAL-001":
            limitations = (
                "The selected evidence does not establish that 父 and お父さん refer to the same person.",
            )
        elif finding_id == "LF-MRMP-RELATION-001":
            limitations = (
                "Relationship metadata does not independently identify the referent of either utterance.",
            )
        result.append(LinguisticFinding(
            finding_id=finding_id,
            revision=revision,
            finding_type="CORPUS_OBSERVATION",
            statement=statement,
            scope=make_scope(),
            request_ref=ResearchRequestRef(request.request_id, request.revision),
            analysis_run_refs=(AnalysisRunRef(run.run_id, run.revision),),
            evidence_relations=relations,
            epistemic_status="CANDIDATE",
            review_status="NOT_REVIEWED",
            limitations=limitations,
        ))
    return tuple(result)


def make_snapshot(
    evidence: tuple[EvidenceReference, ...],
    request: LinguisticResearchRequest,
    run: LinguisticAnalysisRun | tuple[LinguisticAnalysisRun, ...],
    findings: tuple[LinguisticFinding, ...],
    relations: tuple[FindingRelation, ...] = (),
    *,
    validate: bool = True,
):
    runs = run if isinstance(run, tuple) else (run,)
    return build_dependency_snapshot(
        request=request,
        analysis_runs=runs,
        findings=findings,
        evidence_references=evidence,
        finding_relations=relations,
        validate=validate,
    )


def impact_status(report, kind: str, object_id: str) -> str:
    return next(
        item.status for item in report.affected
        if item.kind == kind and item.object_id == object_id
    )


class MRMPRevisionLifecycleIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw_evidence = load_real_mrmp_evidence()
        cls.request_v1 = make_request(cls.raw_evidence, 1)
        cls.run_v1 = make_run(cls.request_v1, cls.raw_evidence)
        cls.findings_v1 = make_findings(
            cls.request_v1, cls.run_v1, cls.raw_evidence, 1
        )
        cls.snapshot_v1 = make_snapshot(
            cls.raw_evidence, cls.request_v1, cls.run_v1, cls.findings_v1
        )

    def test_1_evidence_replacement_preserves_source_history_and_recovers_dependents(self):
        old = self.raw_evidence[2]
        replacement = replace(old, revision=2)
        current_evidence = (
            *self.raw_evidence[:2], replacement, *self.raw_evidence[3:]
        )
        # Intermediate graph deliberately retains old dependent references.
        intermediate = make_snapshot(
            current_evidence, self.request_v1, self.run_v1,
            self.findings_v1, validate=False,
        )
        root = DependencyNodeRef(
            "EVIDENCE", old.evidence_ref_id, old.revision, old.content_sha256
        )
        stale = analyze_dependency_impact(
            previous=self.snapshot_v1, current=intermediate, changed_roots=(root,)
        )
        self.assertEqual(impact_status(stale, "RESEARCH_REQUEST", self.request_v1.request_id), "STALE")
        self.assertEqual(impact_status(stale, "ANALYSIS_RUN", self.run_v1.run_id), "STALE")
        self.assertEqual(impact_status(stale, "FINDING", self.findings_v1[0].finding_id), "STALE")

        request_v2 = make_request(current_evidence, 2)
        run_v2 = make_run(request_v2, current_evidence, "RUN-MRMP-LIFECYCLE-002")
        findings_v2 = make_findings(request_v2, run_v2, current_evidence, 2)
        recovered = make_snapshot(current_evidence, request_v2, run_v2, findings_v2)
        report = analyze_dependency_impact(
            previous=self.snapshot_v1, current=recovered, changed_roots=(root,)
        )
        self.assertEqual(len(report.stale), 0)
        self.assertEqual(impact_status(report, "RESEARCH_REQUEST", request_v2.request_id), "REFRESHED")
        self.assertEqual(impact_status(report, "ANALYSIS_RUN", run_v2.run_id), "ADDED")
        self.assertEqual(impact_status(report, "FINDING", findings_v2[0].finding_id), "REFRESHED")

        # Revision 1 remains intact in the prior snapshot and source metadata
        # is carried forward without rewriting the pinned upstream artifact.
        old_node = self.snapshot_v1.get("EVIDENCE", old.evidence_ref_id)
        new_node = recovered.get("EVIDENCE", old.evidence_ref_id)
        self.assertEqual(old_node.revision, 1)
        self.assertEqual(new_node.revision, 2)
        self.assertEqual(old.content_sha256, replacement.content_sha256)
        self.assertEqual(old.locator_json, replacement.locator_json)
        self.assertEqual(old.provenance_json, replacement.provenance_json)
        self.assertEqual(old.rights_basis, "CC BY-SA 4.0")
        self.assertEqual(old.usage_scope, "INTERNAL_RESEARCH_ONLY")

    def test_2_request_revision_invalidates_old_run_and_finding_then_recovers(self):
        request_v2 = make_request(self.raw_evidence, 2)
        intermediate = make_snapshot(
            self.raw_evidence, request_v2, self.run_v1,
            self.findings_v1, validate=False,
        )
        root = DependencyNodeRef("RESEARCH_REQUEST", self.request_v1.request_id, 1)
        stale = analyze_dependency_impact(
            previous=self.snapshot_v1, current=intermediate, changed_roots=(root,)
        )
        self.assertEqual(impact_status(stale, "ANALYSIS_RUN", self.run_v1.run_id), "STALE")
        self.assertEqual(impact_status(stale, "FINDING", self.findings_v1[0].finding_id), "STALE")

        run_v2 = make_run(request_v2, self.raw_evidence, "RUN-MRMP-REQUEST-REV2")
        findings_v2 = make_findings(request_v2, run_v2, self.raw_evidence, 2)
        recovered = make_snapshot(
            self.raw_evidence, request_v2, run_v2, findings_v2
        )
        report = analyze_dependency_impact(
            previous=self.snapshot_v1, current=recovered, changed_roots=(root,)
        )
        self.assertEqual(len(report.stale), 0)
        self.assertEqual(impact_status(report, "ANALYSIS_RUN", self.run_v1.run_id), "REMOVED")
        self.assertEqual(impact_status(report, "ANALYSIS_RUN", run_v2.run_id), "ADDED")
        self.assertEqual(impact_status(report, "FINDING", findings_v2[0].finding_id), "REFRESHED")
        self.assertEqual(self.snapshot_v1.get("RESEARCH_REQUEST", request_v2.request_id).revision, 1)
        self.assertEqual(recovered.get("RESEARCH_REQUEST", request_v2.request_id).revision, 2)

    def test_3_analysis_run_recreation_requires_finding_relink(self):
        new_run = make_run(
            self.request_v1, self.raw_evidence, "RUN-MRMP-RECREATED-002"
        )
        intermediate = make_snapshot(
            self.raw_evidence, self.request_v1, new_run,
            self.findings_v1, validate=False,
        )
        root = DependencyNodeRef("ANALYSIS_RUN", self.run_v1.run_id, 1)
        stale = analyze_dependency_impact(
            previous=self.snapshot_v1, current=intermediate, changed_roots=(root,)
        )
        self.assertEqual(impact_status(stale, "FINDING", self.findings_v1[0].finding_id), "STALE")

        findings_v2 = make_findings(
            self.request_v1, new_run, self.raw_evidence, 2
        )
        recovered = make_snapshot(
            self.raw_evidence, self.request_v1, new_run, findings_v2
        )
        report = analyze_dependency_impact(
            previous=self.snapshot_v1, current=recovered, changed_roots=(root,)
        )
        self.assertEqual(len(report.stale), 0)
        # A newly created run is not downstream of the old run; verify its
        # presence in the recovered snapshot rather than misclassifying it as
        # an impact item rooted at the old run.
        self.assertEqual(recovered.get("ANALYSIS_RUN", new_run.run_id).revision, 1)
        self.assertEqual(impact_status(report, "FINDING", findings_v2[0].finding_id), "REFRESHED")
        self.assertEqual(self.snapshot_v1.get("ANALYSIS_RUN", self.run_v1.run_id).revision, 1)
        self.assertIsNone(recovered.get("ANALYSIS_RUN", self.run_v1.run_id))

    def test_4_finding_revision_and_supersedes_preserve_old_and_new_lineage(self):
        old_source, old_target = self.findings_v1[:2]
        new_source = replace(
            old_source,
            revision=2,
            evidence_relations=tuple(
                replace(
                    relation,
                    relation_id=relation.relation_id + ":REV2",
                    finding_ref=LinguisticFindingRef(old_source.finding_id, 2),
                )
                for relation in old_source.evidence_relations
            ),
            statement=old_source.statement + " Revised after a second analysis pass.",
        )
        superseded_target = replace(
            old_target,
            revision=2,
            evidence_relations=tuple(
                replace(
                    relation,
                    relation_id=relation.relation_id + ":REV2",
                    finding_ref=LinguisticFindingRef(old_target.finding_id, 2),
                )
                for relation in old_target.evidence_relations
            ),
            epistemic_status="SUPERSEDED",
            limitations=old_target.limitations + (
                "Superseded by the updated lexical/contextual finding.",
            ),
        )
        supersedes = FindingRelation(
            relation_id="REL-MRMP-SUPERSEDES-001",
            source_finding_ref=LinguisticFindingRef(new_source.finding_id, 2),
            target_finding_ref=LinguisticFindingRef(superseded_target.finding_id, 2),
            relation_type="SUPERSEDES",
            rationale="The revised source finding replaces the earlier target finding.",
        )
        current_findings = (new_source, superseded_target, self.findings_v1[2])
        current = make_snapshot(
            self.raw_evidence, self.request_v1, self.run_v1,
            current_findings, (supersedes,),
        )
        root = DependencyNodeRef("FINDING", old_source.finding_id, 1)
        report = analyze_dependency_impact(
            previous=self.snapshot_v1, current=current, changed_roots=(root,)
        )
        self.assertEqual(impact_status(report, "FINDING", old_target.finding_id), "REFRESHED")
        self.assertEqual(superseded_target.epistemic_status, "SUPERSEDED")
        self.assertIn(
            DependencyNodeRef("FINDING", new_source.finding_id, 2),
            current.get("FINDING", superseded_target.finding_id).dependencies,
        )
        self.assertEqual(self.snapshot_v1.get("FINDING", old_source.finding_id).revision, 1)
        self.assertEqual(self.snapshot_v1.get("FINDING", old_target.finding_id).revision, 1)

    def test_5_full_evidence_to_finding_recovery_uses_real_mrmp_graph(self):
        old_evidence = self.raw_evidence[2]
        replacement = replace(old_evidence, revision=2)
        current_evidence = (
            *self.raw_evidence[:2], replacement, *self.raw_evidence[3:]
        )
        request_v2 = make_request(current_evidence, 2)
        run_v2 = make_run(
            request_v2, current_evidence, "RUN-MRMP-FULL-RECOVERY-002"
        )
        findings_v2 = make_findings(
            request_v2, run_v2, current_evidence, 2
        )
        current = make_snapshot(
            current_evidence, request_v2, run_v2, findings_v2
        )
        root = DependencyNodeRef(
            "EVIDENCE", old_evidence.evidence_ref_id, 1,
            old_evidence.content_sha256,
        )
        report = analyze_dependency_impact(
            previous=self.snapshot_v1, current=current, changed_roots=(root,)
        )
        self.assertEqual(len(report.stale), 0)
        self.assertEqual(impact_status(report, "RESEARCH_REQUEST", request_v2.request_id), "REFRESHED")
        self.assertEqual(impact_status(report, "ANALYSIS_RUN", self.run_v1.run_id), "REMOVED")
        self.assertEqual(impact_status(report, "ANALYSIS_RUN", run_v2.run_id), "ADDED")
        for finding in findings_v2:
            self.assertEqual(
                impact_status(report, "FINDING", finding.finding_id), "REFRESHED"
            )

        validate_research_graph(
            request=request_v2,
            analysis_runs=(run_v2,),
            findings=findings_v2,
            evidence_references=current_evidence,
        )
        # Confirm the real source's excerpt digest, provenance and license are
        # still intact after the Evidence revision and full graph recovery.
        for item in current_evidence:
            self.assertEqual(
                hashlib.sha256(item.excerpt_text.encode("utf-8")).hexdigest(),
                item.content_sha256,
            )
            provenance = json.loads(item.provenance_json)
            locator = json.loads(item.locator_json)
            self.assertEqual(
                provenance["source_revision"], f"git:{MRMP_SOURCE_REVISION}"
            )
            self.assertEqual(provenance["source_locator"], locator)
            self.assertEqual(item.rights_basis, "CC BY-SA 4.0")
            self.assertEqual(item.usage_scope, "INTERNAL_RESEARCH_ONLY")
        self.assertTrue(all(item.review_status == "NOT_REVIEWED" for item in findings_v2))


if __name__ == "__main__":
    unittest.main()
