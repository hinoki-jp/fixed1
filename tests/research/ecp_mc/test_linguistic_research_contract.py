"""Unit tests for Linguistic Research Core v0.1 Models and Validation."""

import dataclasses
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
    validate_research_graph,
)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def make_evidence(
    evidence_id: str = "ER-1", source_type: str = "CORPUS_DIALOGUE",
    locator: dict | None = None,
) -> EvidenceReference:
    excerpt = "父には叩きつける予定です"
    return EvidenceReference(
        evidence_ref_id=evidence_id,
        revision=1,
        source_id="MRMP:B10901",
        source_type=source_type,
        source_revision="git:e6e39cb896df88781c7a2e0451226a527c5f1e2e",
        evidence_kind="UTTERANCE",
        locator_scheme="MRMP_DIALOGUE_UTTERANCE",
        locator_json=canonical_json_object(locator or {
            "dialogue_id": "B10901", "utterance_sequence": 9,
        }),
        content_sha256=digest(excerpt),
        provenance_json=canonical_json_object({
            "corpus": "MRMP", "license": "CC BY-SA 4.0",
        }),
        excerpt_text=excerpt,
        language="ja",
        rights_basis="CC BY-SA 4.0",
        usage_scope="INTERNAL_RESEARCH_ONLY",
    )


def make_scope() -> ResearchScope:
    return ResearchScope(
        phenomenon="Japanese family reference terms",
        languages=("ja",),
        unit_of_analysis=("lexical_form", "utterance"),
        population_or_domain="MRMP first-time/family conversations",
        registers=("informal_chat",),
    )


def make_request(evidence_ref: EvidenceReferenceRef) -> LinguisticResearchRequest:
    return LinguisticResearchRequest(
        request_id="REQ-1",
        revision=1,
        research_question="How do speakers choose family reference terms in context?",
        scope=make_scope(),
        objectives=("describe lexical form variation",),
        planned_methods=("contextual_pragmatic_comparison",),
        input_evidence_refs=(evidence_ref,),
        inference_policy="MIXED",
    )


def make_run(evidence_ref: EvidenceReferenceRef) -> LinguisticAnalysisRun:
    return LinguisticAnalysisRun(
        run_id="RUN-1",
        request_ref=ResearchRequestRef("REQ-1", 1),
        revision=1,
        method_type="CONTEXTUAL_PRAGMATIC_COMPARISON",
        method_version="0.1",
        execution_mode="AI_ASSISTED",
        input_evidence_refs=(evidence_ref,),
        parameters_json=canonical_json_object({"compare_speaker_context": True}),
        status="COMPLETED",
        started_at="2026-12-03T10:00:00+07:00",
        completed_at="2026-12-03T10:00:05+07:00",
        tool_or_model="ChatGPT",
        tool_or_model_version="GPT-6",
    )


class LinguisticResearchContractTests(unittest.TestCase):
    def setUp(self):
        self.evidence = make_evidence()
        self.evidence_ref = EvidenceReferenceRef(
            self.evidence.evidence_ref_id,
            self.evidence.revision,
            self.evidence.content_sha256,
        )
        self.request = make_request(self.evidence_ref)
        self.run = make_run(self.evidence_ref)
        self.finding_ref = LinguisticFindingRef("LF-1", 1)
        self.relation = FindingEvidenceRelation(
            relation_id="REL-1",
            finding_ref=self.finding_ref,
            evidence_ref=self.evidence_ref,
            relation_type="SUPPORTS",
            rationale="The exact utterance contains the form under study.",
        )

    def _finding(self, **overrides):
        values = dict(
            finding_id="LF-1",
            revision=1,
            finding_type="OBSERVATION",
            statement="The sampled utterance contains the lexical form 父.",
            scope=make_scope(),
            request_ref=ResearchRequestRef("REQ-1", 1),
            analysis_run_refs=(AnalysisRunRef("RUN-1", 1),),
            evidence_relations=(self.relation,),
            epistemic_status="CANDIDATE",
        )
        values.update(overrides)
        return LinguisticFinding(**values)

    def test_source_neutral_evidence_supports_multiple_source_types(self):
        for source_type in ("CORPUS_DIALOGUE", "TEXTBOOK", "RESEARCH_ARTICLE", "AUDIO_CORPUS"):
            evidence = make_evidence(source_type=source_type)
            self.assertEqual(evidence.source_type, source_type)

    def test_evidence_payloads_are_canonical_json_objects(self):
        with self.assertRaises(ValueError):
            dataclasses.replace(self.evidence, locator_json='{"b": 2, "a": 1}')
        with self.assertRaises(ValueError):
            dataclasses.replace(self.evidence, locator_json='["not", "an", "object"]')

    def test_evidence_revision_and_hash_are_required(self):
        with self.assertRaises(ValueError):
            dataclasses.replace(self.evidence, revision=True)
        with self.assertRaises(ValueError):
            dataclasses.replace(self.evidence, content_sha256="abc")
        with self.assertRaises(ValueError):
            dataclasses.replace(self.evidence, content_sha256=digest("different text"))

    def test_scope_requires_non_empty_language_and_analysis_unit(self):
        with self.assertRaises(ValueError):
            ResearchScope("phenomenon", (), ("word",))
        with self.assertRaises(ValueError):
            ResearchScope("phenomenon", ("ja",), ())

    def test_request_can_be_created_before_evidence_is_selected(self):
        request = dataclasses.replace(self.request, input_evidence_refs=())
        self.assertEqual(request.input_evidence_refs, ())

    def test_request_allows_explicit_inference_policy_not_article_policy(self):
        self.assertEqual(self.request.inference_policy, "MIXED")
        with self.assertRaises(ValueError):
            dataclasses.replace(self.request, inference_policy="DISABLED")

    def test_analysis_run_requires_evidence_and_timezone_aware_timestamps(self):
        with self.assertRaises(ValueError):
            dataclasses.replace(self.run, input_evidence_refs=())
        with self.assertRaises(ValueError):
            dataclasses.replace(self.run, started_at="2026-12-03T10:00:00")

    def test_analysis_run_rejects_completion_before_start(self):
        with self.assertRaises(ValueError):
            dataclasses.replace(
                self.run,
                started_at="2026-12-03T10:00:05+07:00",
                completed_at="2026-12-03T10:00:00+07:00",
            )

    def test_finding_requires_exact_revisioned_evidence_relation(self):
        finding = self._finding(epistemic_status="SUPPORTED")
        self.assertEqual(finding.epistemic_status, "SUPPORTED")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            finding.statement = "mutated"

    def test_finding_relation_must_point_to_its_own_revision(self):
        wrong = FindingEvidenceRelation(
            "REL-WRONG", LinguisticFindingRef("LF-1", 2),
            self.evidence_ref, "SUPPORTS", "Wrong revision",
        )
        with self.assertRaises(ValueError):
            self._finding(evidence_relations=(wrong,))

    def test_ai_review_requires_explicit_research_authorization(self):
        with self.assertRaises(ValueError):
            self._finding(review_status="AI_REVIEWED_RESEARCH_ONLY")
        value = self._finding(
            review_status="AI_REVIEWED_RESEARCH_ONLY",
            research_authorization_ref="OWNER-AUTH-1",
        )
        self.assertEqual(value.review_status, "AI_REVIEWED_RESEARCH_ONLY")

    def test_human_review_requires_reviewer_and_does_not_change_epistemic_status(self):
        with self.assertRaises(ValueError):
            self._finding(review_status="HUMAN_REVIEWED")
        value = self._finding(
            review_status="HUMAN_REVIEWED", reviewer_id="reviewer-1",
        )
        self.assertEqual(value.epistemic_status, "CANDIDATE")

    def test_finding_relation_connects_distinct_revisions(self):
        relation = FindingRelation(
            "FR-1", LinguisticFindingRef("LF-2", 1),
            LinguisticFindingRef("LF-1", 2), "SUPERSEDES",
            "New revision replaces the earlier finding.",
        )
        self.assertEqual(relation.relation_type, "SUPERSEDES")
        with self.assertRaises(ValueError):
            dataclasses.replace(relation, target_finding_ref=relation.source_finding_ref)

    def test_cross_object_graph_validates_exact_request_run_finding_and_evidence_refs(self):
        finding = self._finding()
        validate_research_graph(
            self.request, (self.run,), (finding,), (self.evidence,),
        )

    def test_cross_object_graph_rejects_evidence_revision_or_hash_drift(self):
        finding = self._finding()
        changed = dataclasses.replace(self.evidence, revision=2)
        with self.assertRaises(ValueError):
            validate_research_graph(
                self.request, (self.run,), (finding,), (changed,),
            )

    def test_cross_object_graph_rejects_unlinked_analysis_run(self):
        finding = self._finding(
            analysis_run_refs=(AnalysisRunRef("MISSING", 1),),
        )
        with self.assertRaises(ValueError):
            validate_research_graph(
                self.request, (self.run,), (finding,), (self.evidence,),
            )

    def test_counterexample_requires_explicit_counterexample_relation(self):
        counter = EvidenceReferenceRef("ER-2", 1, digest("counter"))
        relation = FindingEvidenceRelation(
            "REL-COUNTER", self.finding_ref, counter,
            "SUPPORTS", "Wrong relation for counterexample.",
        )
        with self.assertRaises(ValueError):
            self._finding(
                evidence_relations=(self.relation, relation),
                counterexample_refs=(counter,),
            )

    def test_reference_types_reject_boolean_revisions(self):
        with self.assertRaises(ValueError):
            EvidenceReferenceRef("ER-1", True, digest("x"))
        with self.assertRaises(ValueError):
            ResearchRequestRef("REQ-1", 0)


if __name__ == "__main__":
    unittest.main()
