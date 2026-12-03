"""End-to-end MRMP raw-artifact → EvidenceReference → Finding integration test.

The fixture files are byte-for-byte copies of the pinned upstream MRMP commit.
No network access or mocked EvidenceReference is used by the main data path.
"""

from __future__ import annotations

import hashlib
import json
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
    canonical_json_object,
    validate_research_graph,
    build_dependency_snapshot,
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


def make_real_mrmp_bundle() -> MRMPSourceBundle:
    """Load complete raw upstream artifacts and verify them before parsing."""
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
    return MRMPSourceBundle(
        dialogues=(dialogue_10501, dialogue_10901),
        interlocutors=(enoki, tebasaki),
        license_evidence=license_evidence,
    )


def make_scope() -> ResearchScope:
    return ResearchScope(
        phenomenon="Contextual use of Japanese family reference terms",
        languages=("ja",),
        unit_of_analysis=("utterance", "speaker_relationship_metadata"),
        population_or_domain="Selected MRMP family-dialogue records",
        registers=("text_chat",),
        conditions=("Internal research only",),
    )


class MRMPResearchDataFlowIntegrationTests(unittest.TestCase):
    def test_raw_mrmp_artifacts_flow_through_research_core_without_metadata_loss(self):
        # 1. Raw MRMP files -> verified source records -> EvidenceReferences.
        bundle = make_real_mrmp_bundle()
        evidence = build_mrmp_evidence_references(
            bundle,
            utterance_ids_by_dialogue={
                "B10501": (9, 13),
                "B10901": (9, 13),
            },
        )
        self.assertEqual(len(evidence), 6)
        self.assertTrue(bundle.license_evidence.raw_artifact_verified)

        expected_artifact_hashes = {
            item.source_path: item.source_git_blob_sha1
            for item in (*bundle.dialogues, *bundle.interlocutors)
        }

        evidence_by_key = {
            (item.evidence_ref_id, item.revision): item for item in evidence
        }
        self.assertEqual(len(evidence_by_key), len(evidence))

        # 2. Request stores revisioned references to the exact Evidence objects.
        evidence_refs = tuple(
            EvidenceReferenceRef(
                item.evidence_ref_id, item.revision, item.content_sha256
            )
            for item in evidence
        )
        request = LinguisticResearchRequest(
            request_id="REQ-MRMP-FULL-FLOW-001",
            revision=1,
            research_question=(
                "What do the selected MRMP utterances and speaker metadata "
                "directly establish about family-reference forms and context?"
            ),
            scope=make_scope(),
            objectives=(
                "Preserve exact source evidence and provenance",
                "Record direct lexical observations separately from relationship metadata",
                "Avoid unsupported referent or chronology claims",
            ),
            planned_methods=(
                "Deterministic source-to-evidence trace",
                "Contextual evidence comparison",
            ),
            input_evidence_refs=evidence_refs,
            inference_policy="MIXED",
        )

        # 3. Analysis Run consumes those same exact references.
        run = LinguisticAnalysisRun(
            run_id="RUN-MRMP-FULL-FLOW-001",
            request_ref=ResearchRequestRef(request.request_id, request.revision),
            revision=1,
            method_type="MRMP_EVIDENCE_TRACE",
            method_version="0.1",
            execution_mode="DETERMINISTIC",
            input_evidence_refs=evidence_refs,
            parameters_json=canonical_json_object({
                "source_revision": f"git:{MRMP_SOURCE_REVISION}",
                "evidence_count": len(evidence),
                "verify_locator_provenance_hash_and_license": True,
            }),
            status="COMPLETED",
            started_at="2026-12-03T22:00:00+07:00",
            completed_at="2026-12-03T22:00:01+07:00",
            tool_or_model="MRMP Evidence Adapter + Research Core",
            tool_or_model_version="0.1",
        )

        self.assertEqual(run.input_evidence_refs, request.input_evidence_refs)

        # 4. Findings point to the same exact evidence through typed relations.
        def make_finding(
            finding_id: str,
            statement: str,
            linked_evidence: tuple,
            limitation: tuple[str, ...] = (),
        ) -> LinguisticFinding:
            finding_ref = LinguisticFindingRef(finding_id, 1)
            relations = tuple(
                FindingEvidenceRelation(
                    relation_id=f"{finding_id}:REL:{index:02d}",
                    finding_ref=finding_ref,
                    evidence_ref=EvidenceReferenceRef(
                        item.evidence_ref_id, item.revision, item.content_sha256
                    ),
                    relation_type="SUPPORTS",
                    rationale="Directly locatable source content for this observation.",
                )
                for index, item in enumerate(linked_evidence, start=1)
            )
            return LinguisticFinding(
                finding_id=finding_id,
                revision=1,
                finding_type="CORPUS_OBSERVATION",
                statement=statement,
                scope=make_scope(),
                request_ref=ResearchRequestRef(request.request_id, request.revision),
                analysis_run_refs=(AnalysisRunRef(run.run_id, run.revision),),
                evidence_relations=relations,
                epistemic_status="CANDIDATE",
                review_status="NOT_REVIEWED",
                limitations=limitation,
            )

        by_id = {item.evidence_ref_id: item for item in evidence}
        findings = (
            make_finding(
                "LF-MRMP-LEXICAL-001",
                "In B10901, utterance 9 by てばさき contains 父, while utterance 13 by えのき contains お父さん.",
                (
                    by_id["MRMP:B10901:UTT:0009"],
                    by_id["MRMP:B10901:UTT:0013"],
                ),
                ("The evidence does not establish that both forms refer to the same person.",),
            ),
            make_finding(
                "LF-MRMP-CONTROL-001",
                "The selected B10501 utterances 9 and 13 concern a weather discussion.",
                (
                    by_id["MRMP:B10501:UTT:0009"],
                    by_id["MRMP:B10501:UTT:0013"],
                ),
            ),
            make_finding(
                "LF-MRMP-RELATION-001",
                "The supplied interlocutor metadata records reciprocal pair information for えのき and てばさき, with relationship details 同居の母と娘 and 産みと育ての母.",
                (
                    by_id["MRMP:INTERLOCUTOR:えのき:PAIR"],
                    by_id["MRMP:INTERLOCUTOR:てばさき:PAIR"],
                ),
                ("Speaker relationship metadata does not independently identify the referent of either B10901 utterance.",),
            ),
        )

        # 5. Validate the complete Request -> Run -> Finding graph with the
        # original EvidenceReference objects, not reconstructed test doubles.
        validate_research_graph(
            request=request,
            analysis_runs=(run,),
            findings=findings,
            evidence_references=evidence,
        )
        dependency_snapshot = build_dependency_snapshot(
            request=request,
            analysis_runs=(run,),
            findings=findings,
            evidence_references=evidence,
        )
        self.assertEqual(len(dependency_snapshot.nodes), 11)
        self.assertEqual(
            sum(node.kind == "EVIDENCE" for node in dependency_snapshot.nodes), 6
        )
        self.assertEqual(
            sum(node.kind == "FINDING" for node in dependency_snapshot.nodes), 3
        )

        # 6. Prove every EvidenceReference can be resolved from every Core ref
        # and that its locator, provenance, hash and rights metadata survived.
        request_keys = {
            (ref.evidence_ref_id, ref.revision, ref.content_sha256)
            for ref in request.input_evidence_refs
        }
        run_keys = {
            (ref.evidence_ref_id, ref.revision, ref.content_sha256)
            for ref in run.input_evidence_refs
        }
        finding_keys = {
            (
                relation.evidence_ref.evidence_ref_id,
                relation.evidence_ref.revision,
                relation.evidence_ref.content_sha256,
            )
            for finding in findings
            for relation in finding.evidence_relations
        }

        for item in evidence:
            key = (item.evidence_ref_id, item.revision, item.content_sha256)
            self.assertIn(key, request_keys)
            self.assertIn(key, run_keys)
            self.assertIn(key, finding_keys)

            # EvidenceReference remains the authoritative metadata-bearing
            # object; Research Core references it by exact ID/revision/hash.
            resolved = evidence_by_key[(item.evidence_ref_id, item.revision)]
            self.assertEqual(resolved, item)
            self.assertEqual(
                hashlib.sha256(resolved.excerpt_text.encode("utf-8")).hexdigest(),
                resolved.content_sha256,
            )
            locator = json.loads(resolved.locator_json)
            provenance = json.loads(resolved.provenance_json)
            self.assertEqual(
                provenance["source_revision"], f"git:{MRMP_SOURCE_REVISION}"
            )
            self.assertEqual(
                provenance["source_artifact_path"],
                locator["repository_path"],
            )
            self.assertEqual(
                provenance["source_locator"], locator
            )
            self.assertEqual(
                provenance["source_artifact_git_blob_sha1"],
                expected_artifact_hashes[locator["repository_path"]],
            )
            self.assertTrue(provenance["source_artifact_raw_bytes_verified"])
            self.assertEqual(resolved.rights_basis, "CC BY-SA 4.0")
            self.assertEqual(resolved.usage_scope, "INTERNAL_RESEARCH_ONLY")
            self.assertEqual(
                provenance["license"]["identifier"], resolved.rights_basis
            )
            self.assertEqual(
                provenance["license"]["url"],
                "https://creativecommons.org/licenses/by-sa/4.0/",
            )
            self.assertEqual(
                provenance["license"]["evidence_git_blob_sha1"],
                "7d4f96c54aa155a17387e64501c50b6a0469932c",
            )

        # Confirm selected exact source records and locator semantics.
        self.assertEqual(
            by_id["MRMP:B10901:UTT:0009"].excerpt_text,
            "父には叩きつける予定です",
        )
        self.assertEqual(
            by_id["MRMP:B10901:UTT:0013"].excerpt_text,
            "お父さんかわいそう・・・",
        )
        self.assertEqual(
            json.loads(by_id["MRMP:B10901:UTT:0009"].locator_json)["utterance_id"],
            9,
        )
        self.assertEqual(
            json.loads(by_id["MRMP:B10901:UTT:0013"].locator_json)["utterance_id"],
            13,
        )
        self.assertEqual(len(findings), 3)
        self.assertTrue(all(f.review_status == "NOT_REVIEWED" for f in findings))


if __name__ == "__main__":
    unittest.main()
