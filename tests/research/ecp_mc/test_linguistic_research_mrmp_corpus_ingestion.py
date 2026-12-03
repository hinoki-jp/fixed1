"""Full-corpus MRMP ingestion and Research Core integration test.

The test runs in CI against the exact pinned upstream checkout. It is skipped
in ordinary offline test runs when MRMP_CORPUS_ROOT is not provided.
"""
from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

from research.ecp_mc.linguistic_research import (
    AnalysisRunRef,
    EvidenceReferenceRef,
    FindingEvidenceRelation,
    LinguisticAnalysisRun,
    LinguisticFinding,
    LinguisticFindingRef,
    LinguisticResearchRequest,
    ResearchRequestRef,
    ResearchScope,
    build_mrmp_evidence_references,
    canonical_json_object,
    validate_research_graph,
)
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_CORPUS_VERSION,
    MRMP_DIALOGUE_BASE,
    MRMP_INTERLOCUTORS_PATH,
    MRMP_LICENSE_PATH,
    MRMP_SOURCE_REVISION,
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
)

CORPUS_ROOT_ENV = os.environ.get("MRMP_CORPUS_ROOT")


@unittest.skipUnless(CORPUS_ROOT_ENV, "MRMP_CORPUS_ROOT is required for the full pinned-corpus integration test")
class MRMPCorpusWideIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(CORPUS_ROOT_ENV).resolve()
        cls.dialogues = []
        for group in ("A_first_time", "B_family"):
            folder = cls.root / MRMP_DIALOGUE_BASE / group
            for source_file in sorted(folder.glob("*.json")):
                raw = source_file.read_text(encoding="utf-8")
                relative_path = source_file.relative_to(cls.root).as_posix()
                cls.dialogues.append(MRMPDialogueRecord.from_raw_content(
                    raw_content=raw,
                    source_revision=MRMP_SOURCE_REVISION,
                    source_path=relative_path,
                ))

        interlocutor_path = cls.root / MRMP_INTERLOCUTORS_PATH
        interlocutors_raw = interlocutor_path.read_text(encoding="utf-8")
        interlocutor_payload = json.loads(interlocutors_raw)
        cls.interlocutors = tuple(
            MRMPInterlocutorRecord.from_raw_content(
                raw_content=interlocutors_raw,
                interlocutor_id=speaker_id,
                source_revision=MRMP_SOURCE_REVISION,
            )
            for speaker_id in sorted(interlocutor_payload)
        )
        license_raw = (cls.root / MRMP_LICENSE_PATH).read_text(encoding="utf-8")
        cls.license_evidence = MRMPLicenseEvidence.from_raw_content(
            raw_content=license_raw,
            source_revision=MRMP_SOURCE_REVISION,
        )
        cls.bundle = MRMPSourceBundle(
            dialogues=tuple(cls.dialogues),
            interlocutors=cls.interlocutors,
            license_evidence=cls.license_evidence,
        )

    def test_every_dialogue_and_utterance_flows_through_research_core(self):
        self.assertEqual(len(self.dialogues), 960)
        self.assertEqual(
            sum(item.dialogue_id.startswith("A") for item in self.dialogues), 477
        )
        self.assertEqual(
            sum(item.dialogue_id.startswith("B") for item in self.dialogues), 483
        )
        self.assertEqual(len(self.interlocutors), 66)
        self.assertTrue(self.license_evidence.raw_artifact_verified)

        evidence = build_mrmp_evidence_references(self.bundle)
        utterance_count = sum(
            len(json.loads(item.payload_json)["utterances"])
            for item in self.dialogues
        )
        pair_count = sum(
            json.loads(item.payload_json)["pair_information"]["pair_flag"] is True
            for item in self.interlocutors
        )
        self.assertEqual(utterance_count, 100680)
        self.assertEqual(
            sum(item.evidence_kind == "UTTERANCE" for item in evidence),
            utterance_count,
        )
        self.assertEqual(
            sum(item.evidence_kind == "SPEAKER_RELATIONSHIP_METADATA" for item in evidence),
            pair_count,
        )
        self.assertEqual(len(evidence), utterance_count + pair_count)
        self.assertTrue(all(item.usage_scope == "INTERNAL_RESEARCH_ONLY" for item in evidence))
        self.assertTrue(all(item.rights_basis == "CC BY-SA 4.0" for item in evidence))
        self.assertTrue(all(item.source_revision == f"git:{MRMP_SOURCE_REVISION}" for item in evidence))

        evidence_refs = tuple(
            EvidenceReferenceRef(item.evidence_ref_id, item.revision, item.content_sha256)
            for item in evidence
        )
        scope = ResearchScope(
            phenomenon="Corpus-wide MRMP source ingestion integrity",
            languages=("ja",),
            unit_of_analysis=("utterance", "speaker_relationship_metadata"),
            population_or_domain=f"All MRMP {MRMP_CORPUS_VERSION} pinned dialogues",
            registers=("text_chat",),
            conditions=(f"Source revision {MRMP_SOURCE_REVISION}", "Internal research only"),
        )
        request = LinguisticResearchRequest(
            request_id="REQ-MRMP-CORPUS-WIDE-001",
            revision=1,
            research_question=(
                "Can all dialogue and eligible speaker-relationship evidence from "
                "the pinned MRMP corpus be represented and traced by the Research Core?"
            ),
            scope=scope,
            objectives=(
                "Preserve every utterance as a source-verifiable EvidenceReference",
                "Preserve eligible speaker relationship metadata without inferring referents",
                "Validate the complete Request to Analysis Run to Finding graph",
            ),
            planned_methods=(
                "Pinned raw-artifact verification",
                "Deterministic MRMP evidence conversion",
                "Linguistic Research Core graph validation",
            ),
            input_evidence_refs=evidence_refs,
            inference_policy="OBSERVATION_ONLY",
        )
        run = LinguisticAnalysisRun(
            run_id="RUN-MRMP-CORPUS-WIDE-001",
            request_ref=ResearchRequestRef(request.request_id, request.revision),
            revision=1,
            method_type="MRMP_CORPUS_WIDE_INGESTION",
            method_version="0.1",
            execution_mode="DETERMINISTIC",
            input_evidence_refs=evidence_refs,
            parameters_json=canonical_json_object({
                "source_revision": f"git:{MRMP_SOURCE_REVISION}",
                "dialogue_count": len(self.dialogues),
                "utterance_count": utterance_count,
                "evidence_count": len(evidence),
                "verify_raw_git_blob_sha1": True,
                "preserve_full_dialogue_context": True,
            }),
            status="COMPLETED",
            started_at="2026-12-03T17:00:00+00:00",
            completed_at="2026-12-03T17:00:01+00:00",
            tool_or_model="MRMP Evidence Adapter + Linguistic Research Core",
            tool_or_model_version="0.1",
        )

        by_id = {item.evidence_ref_id: item for item in evidence}
        findings = []
        for group, dialogue_id in (("A_first_time", "A00101"), ("B_family", "B10001")):
            evidence_id = f"MRMP:{dialogue_id}:UTT:0000"
            source_evidence = by_id[evidence_id]
            finding_id = f"LF-MRMP-INGESTION-{dialogue_id}-001"
            finding_ref = LinguisticFindingRef(finding_id, 1)
            relation = FindingEvidenceRelation(
                relation_id=f"{finding_id}:REL:001",
                finding_ref=finding_ref,
                evidence_ref=EvidenceReferenceRef(
                    source_evidence.evidence_ref_id,
                    source_evidence.revision,
                    source_evidence.content_sha256,
                ),
                relation_type="SUPPORTS",
                rationale="Exact source utterance retained with pinned revision, blob hash, locator, and excerpt hash.",
            )
            findings.append(LinguisticFinding(
                finding_id=finding_id,
                revision=1,
                finding_type="CORPUS_INGESTION_TRACE",
                statement=(
                    f"The first utterance evidence for {dialogue_id} in {group} "
                    "is represented and traceable through the corpus-wide ingestion run."
                ),
                scope=scope,
                request_ref=ResearchRequestRef(request.request_id, request.revision),
                analysis_run_refs=(AnalysisRunRef(run.run_id, run.revision),),
                evidence_relations=(relation,),
                epistemic_status="CANDIDATE",
                review_status="NOT_REVIEWED",
                limitations=(
                    "This is an ingestion and provenance finding, not a linguistic judgment "
                    "about Grammar, Naturalness, Context, or Meaning.",
                ),
            ))

        validate_research_graph(
            request=request,
            analysis_runs=(run,),
            findings=tuple(findings),
            evidence_references=evidence,
        )
        self.assertEqual(run.input_evidence_refs, request.input_evidence_refs)
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(item.review_status == "NOT_REVIEWED" for item in findings))


if __name__ == "__main__":
    unittest.main()
