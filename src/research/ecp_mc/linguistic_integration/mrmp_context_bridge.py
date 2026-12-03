"""E3B bridge from pinned MRMP evidence into E1/E2 Context readiness.

This is an integration-layer module: E1 stays source-neutral and Research Core
models remain unchanged. Context means prior turns only; future turns are never
added to the target's context. No Context quality judgment is produced.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Iterator

from ..linguistic_evaluation import (
    ComponentEvidence,
    DimensionEligibility,
    DimensionInputProfile,
    EvaluationSubject,
    EvidenceRef,
    assess_dimension_eligibility,
    canonical_json_object,
)
from ..linguistic_research import (
    EvidenceReference,
    MRMPSourceBundle,
    build_mrmp_evidence_references,
)
from ..linguistic_research.mrmp_adapter import (
    MRMP_LICENSE_IDENTIFIER,
    MRMP_LICENSE_URL,
    MRMP_REPOSITORY,
)
from ..linguistic_research.validation import canonical_json_object as research_canonical_json_object


CONTEXT_WINDOW_POLICY = "ALL_PRECEDING_UTTERANCES_ONLY"


@dataclass(frozen=True, slots=True)
class MRMPContextReadiness:
    dialogue_id: str
    utterance_id: int
    speaker_id: str
    listener_ids: tuple[str, ...]
    subject: EvaluationSubject
    eligibility: DimensionEligibility
    target_evidence: EvidenceReference
    context_evidence_ids: tuple[str, ...]


def _e1_ref(item: EvidenceReference) -> EvidenceRef:
    return EvidenceRef(
        evidence_id=item.evidence_ref_id,
        revision=item.revision,
        content_sha256=item.content_sha256,
    )


def _dialogue_metadata_reference(dialogue) -> EvidenceReference:
    payload = json.loads(dialogue.payload_json)
    metadata = {
        "dialogue_id": dialogue.dialogue_id,
        "dialogue_type": payload.get("dialogue_type"),
        "interlocutors": payload.get("interlocutors", []),
        "relationship_participants": payload.get("relationship", []),
    }
    metadata_content = research_canonical_json_object(metadata)
    locator = {
        "repository_path": dialogue.source_path,
        "dialogue_id": dialogue.dialogue_id,
        "field_paths": [
            "dialogue_type",
            "interlocutors",
            "relationship",
        ],
        "source_artifact_git_blob_sha1": dialogue.source_git_blob_sha1,
    }
    provenance = {
        "corpus": "Multi-Relational Multi-Party Chat Corpus",
        "corpus_abbreviation": "MRMP",
        "repository": MRMP_REPOSITORY,
        "source_revision": dialogue.source_revision,
        "source_artifact_path": dialogue.source_path,
        "source_artifact_git_blob_sha1": dialogue.source_git_blob_sha1,
        "source_locator": locator,
        "derived_representation": "Canonical JSON projection of source dialogue metadata fields",
        "license": {
            "identifier": MRMP_LICENSE_IDENTIFIER,
            "url": MRMP_LICENSE_URL,
            "evidence_path": "LICENSE",
        },
        "usage_scope": "INTERNAL_RESEARCH_ONLY",
        "source_identity_check": "PINNED_RAW_ARTIFACT_VERIFIED_BY_MRMP_ADAPTER",
    }
    return EvidenceReference(
        evidence_ref_id=f"MRMP:{dialogue.dialogue_id}:DIALOGUE_METADATA",
        revision=1,
        source_id=f"MRMP:{dialogue.dialogue_id}",
        source_type="CORPUS_DIALOGUE_METADATA",
        source_revision=dialogue.source_revision,
        evidence_kind="DIALOGUE_METADATA",
        locator_scheme="MRMP_DIALOGUE_FIELDS",
        locator_json=research_canonical_json_object(locator),
        content_sha256=hashlib.sha256(metadata_content.encode("utf-8")).hexdigest(),
        provenance_json=research_canonical_json_object(provenance),
        excerpt_text=None,
        language=None,
        media_type="application/json",
        rights_basis=MRMP_LICENSE_IDENTIFIER,
        usage_scope="INTERNAL_RESEARCH_ONLY",
        extensions_json=research_canonical_json_object({
            "dialogue_type": metadata["dialogue_type"],
            "participant_ids": metadata["interlocutors"],
            "relationship_participant_ids": metadata["relationship_participants"],
            "role_mapping_policy": (
                "speaker is read from the target utterance; explicitly mentioned "
                "listeners are read from mention_to; remaining participants are "
                "not assigned a social role"
            ),
        }),
    )


def iter_mrmp_context_readiness(
    bundle: MRMPSourceBundle,
    evidence_references: tuple[EvidenceReference, ...] | None = None,
) -> Iterator[MRMPContextReadiness]:
    """Yield one E2 Context readiness record per MRMP utterance.

    The caller may pass the EvidenceReference tuple produced by the existing
    full-corpus MRMP ingestion. If omitted, the existing MRMP adapter is called.
    An utterance is Context-eligible only when the source supplies prior dialogue
    context, speaker, explicit listener, participant roles, and dialogue type.
    An empty mention_to is not converted into an assumed listener.
    """
    if not isinstance(bundle, MRMPSourceBundle):
        raise ValueError("bundle must be an MRMPSourceBundle")
    evidence = (
        build_mrmp_evidence_references(bundle)
        if evidence_references is None
        else evidence_references
    )
    if not isinstance(evidence, tuple) or any(
        not isinstance(item, EvidenceReference) for item in evidence
    ):
        raise ValueError("evidence_references must be a tuple of EvidenceReference values")
    evidence_by_id = {item.evidence_ref_id: item for item in evidence}
    if len(evidence_by_id) != len(evidence):
        raise ValueError("MRMP evidence contains duplicate evidence_ref_id values")

    relationship_evidence_by_speaker = {
        item.evidence_ref_id.split(":")[2]: item
        for item in evidence
        if item.evidence_kind == "SPEAKER_RELATIONSHIP_METADATA"
        and item.evidence_ref_id.startswith("MRMP:INTERLOCUTOR:")
    }

    for dialogue in bundle.dialogues:
        payload = json.loads(dialogue.payload_json)
        dialogue_id = dialogue.dialogue_id
        participants = payload.get("interlocutors")
        utterances = payload.get("utterances")
        dialogue_type = payload.get("dialogue_type")
        if not isinstance(participants, list) or not participants:
            raise ValueError(f"{dialogue_id} must contain participant IDs")
        if not isinstance(utterances, list) or not utterances:
            raise ValueError(f"{dialogue_id} must contain utterances")
        metadata_evidence = _dialogue_metadata_reference(dialogue)
        metadata_ref = _e1_ref(metadata_evidence)
        preceding: list[EvidenceReference] = []

        for utterance in utterances:
            utterance_id = utterance["utterance_id"]
            speaker_id = utterance["interlocutor_id"]
            mention_to = tuple(utterance.get("mention_to", ()))
            evidence_id = f"MRMP:{dialogue_id}:UTT:{utterance_id:04d}"
            target = evidence_by_id.get(evidence_id)
            if target is None:
                raise ValueError(f"missing MRMP target EvidenceReference: {evidence_id}")
            target_ref = _e1_ref(target)
            preceding_refs = tuple(_e1_ref(item) for item in preceding)
            context_refs = preceding_refs + (metadata_ref,)

            scope = {
                "source": "MRMP",
                "dialogue_id": dialogue_id,
                "dialogue_type": dialogue_type,
                "target_utterance_id": utterance_id,
                "speaker_id": speaker_id,
                "explicit_mention_to": list(mention_to),
                "context_window_policy": CONTEXT_WINDOW_POLICY,
                "future_turns_included": False,
                "participant_ids": participants,
            }
            subject = EvaluationSubject(
                subject_id=f"MRMP:E3B:{dialogue_id}:UTT:{utterance_id:04d}",
                revision=1,
                language="ja",
                target_unit="utterance",
                target_evidence_refs=(target_ref,),
                context_evidence_refs=context_refs,
                scope_json=canonical_json_object(scope),
            )

            components = [
                ComponentEvidence("target_text", (target_ref,)),
                ComponentEvidence("language", (target_ref,)),
                ComponentEvidence("speaker_identity", (target_ref,)),
            ]
            if preceding_refs:
                components.append(ComponentEvidence("dialogue_context", preceding_refs))
            if participants and speaker_id in participants:
                components.append(ComponentEvidence(
                    "participant_roles", (metadata_ref, target_ref)
                ))
            if mention_to:
                components.append(ComponentEvidence("listener_identity", (target_ref,)))
            if isinstance(dialogue_type, str) and dialogue_type.strip():
                components.append(ComponentEvidence("situation_or_topic", (metadata_ref,)))

            related_refs: list[EvidenceRef] = []
            for participant_id in (speaker_id, *mention_to):
                related = relationship_evidence_by_speaker.get(participant_id)
                if related is not None:
                    related_refs.append(_e1_ref(related))
            if related_refs:
                unique_related = tuple({
                    (item.evidence_id, item.revision): item for item in related_refs
                }.values())
                components.append(ComponentEvidence(
                    "participant_relationship", unique_related
                ))

            eligibility = assess_dimension_eligibility(
                subject=subject,
                dimension_id="context",
                profile=DimensionInputProfile(tuple(components)),
                eligibility_id=f"{subject.subject_id}:CONTEXT-ELIGIBILITY",
            )
            yield MRMPContextReadiness(
                dialogue_id=dialogue_id,
                utterance_id=utterance_id,
                speaker_id=speaker_id,
                listener_ids=mention_to,
                subject=subject,
                eligibility=eligibility,
                target_evidence=target,
                context_evidence_ids=tuple(item.evidence_ref_id for item in preceding),
            )
            preceding.append(target)
