"""Immutable contracts for ECP-MC-3E source selection and editorial scope."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceAttribution:
    """A source-origin statement with an explicit verification level."""

    dialogue_id: str
    turn_id: str
    source_id: str
    reported_origin: str
    verification_status: str = "UNVERIFIED"

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value for value in (
            self.dialogue_id, self.turn_id, self.source_id, self.reported_origin
        )):
            raise ValueError("source attribution requires explicit source identities and origin")
        if self.verification_status not in {"UNVERIFIED", "PINNED_SOURCE_RECORD"}:
            raise ValueError("source attribution verification status is unsupported")


@dataclass(frozen=True, slots=True)
class SourceSelection:
    """Pinned, immutable snapshot of explicitly selected eligible source Dialogues."""

    selection_id: str
    source_path: str
    fixture_set_id: str
    fixture_schema_version: str
    fixture_git_blob_sha: str
    fixture_content_sha256: str
    source_revision: str
    dialogue_ids: tuple[str, ...]
    dialogue_revisions: tuple[tuple[str, str], ...]
    turn_ids: tuple[str, ...]
    turn_revisions: tuple[tuple[str, str], ...]
    segment_ids: tuple[str, ...]
    segment_revisions: tuple[tuple[str, str], ...]
    context_snapshot_refs: tuple[tuple[str, str, str, str, str], ...]
    participant_knowledge_refs: tuple[tuple[str, str, str], ...]
    status_event_refs: tuple[tuple[str, str, str], ...]
    source_attributions: tuple[SourceAttribution, ...]
    fixture_origin: str
    fixture_creator_agent: str
    original_references_status: str
    eligibility_status: str
    usage_scope: str
    fixture_review_status: str
    human_review_status: str
    linguistic_dimensions: tuple[tuple[str, str], ...]
    source_snapshot_json: str

    def __post_init__(self) -> None:
        required = (
            self.selection_id, self.source_path, self.fixture_set_id,
            self.fixture_schema_version, self.fixture_git_blob_sha,
            self.fixture_content_sha256, self.source_revision,
            self.fixture_origin, self.fixture_creator_agent,
            self.original_references_status, self.eligibility_status,
            self.usage_scope, self.fixture_review_status,
            self.human_review_status, self.source_snapshot_json,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("SourceSelection requires complete identity, provenance and scope")
        for digest in (self.fixture_git_blob_sha, self.fixture_content_sha256):
            if len(digest) != 40 and digest == self.fixture_git_blob_sha:
                raise ValueError("fixture Git blob SHA must be a 40-character SHA-1 digest")
            if len(digest) != 64 and digest == self.fixture_content_sha256:
                raise ValueError("fixture content SHA must be a 64-character SHA-256 digest")
            if any(char not in "0123456789abcdef" for char in digest):
                raise ValueError("fixture digests must be lowercase hexadecimal")
        if self.source_revision != f"git-blob:{self.fixture_git_blob_sha}":
            raise ValueError("source revision must pin the exact derived source fixture Git blob")
        if not isinstance(self.dialogue_ids, tuple) or not self.dialogue_ids:
            raise ValueError("SourceSelection requires an explicit non-empty Dialogue ID tuple")
        if len(self.dialogue_ids) != len(set(self.dialogue_ids)):
            raise ValueError("selected Dialogue IDs must be unique")
        tuple_fields = (
            self.dialogue_revisions, self.turn_ids, self.turn_revisions,
            self.segment_ids, self.segment_revisions, self.context_snapshot_refs,
            self.participant_knowledge_refs, self.status_event_refs,
            self.source_attributions, self.linguistic_dimensions,
        )
        if any(not isinstance(value, tuple) for value in tuple_fields):
            raise ValueError("SourceSelection collections must be immutable tuples")
        if len(self.turn_ids) != len(set(self.turn_ids)):
            raise ValueError("selected Turn IDs must be unique")
        if len(self.segment_ids) != len(set(self.segment_ids)):
            raise ValueError("selected Segment IDs must be unique")
        if self.fixture_origin == "AI_GENERATED":
            if self.fixture_creator_agent != "ChatGPT":
                raise ValueError("AI fixture creator provenance must retain the Project Owner declaration")
            if self.original_references_status != "UNAVAILABLE_UNVERIFIED":
                raise ValueError("unavailable original references must remain explicitly disclosed")
            if self.eligibility_status != "ACCEPTED_BY_PROJECT_OWNER":
                raise ValueError("AI fixture eligibility must remain the Project Owner's internal research decision")
            if self.usage_scope != "INTERNAL_RESEARCH_ONLY":
                raise ValueError("AI fixture use is restricted to internal Research-only scope")
            if self.fixture_review_status != "AI_REVIEWED_RESEARCH_ONLY":
                raise ValueError("AI fixture review status cannot be promoted")
        elif self.fixture_origin == "EXTERNAL_CORPUS":
            if self.fixture_creator_agent != "MRMP":
                raise ValueError("external corpus creator identity must remain MRMP")
            if self.original_references_status != "AVAILABLE_PINNED_UPSTREAM_RECORDS":
                raise ValueError("MRMP original source records and revisions must remain pinned")
            if self.eligibility_status != "APPROVED_BY_PROJECT_OWNER_FOR_INTERNAL_ARTICLE_COMPOSITION":
                raise ValueError("MRMP requires explicit Project Owner Article-source approval")
            if self.usage_scope != "INTERNAL_ARTICLE_COMPOSITION":
                raise ValueError("MRMP source approval is scoped to internal Article composition")
            if self.fixture_review_status != "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION":
                raise ValueError("MRMP source approval must remain distinct from Human/Linguistic Review")
        else:
            raise ValueError("unsupported Article source origin")
        if self.human_review_status != "NOT_PERFORMED":
            raise ValueError("source Human Review status cannot be promoted")
        if self.linguistic_dimensions != (
            ("Grammar", "Unverified"),
            ("Naturalness", "Unverified"),
            ("Context", "Unverified"),
            ("Meaning", "Unverified"),
        ):
            raise ValueError("all four linguistic dimensions must remain Unverified")
        try:
            snapshot = json.loads(self.source_snapshot_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("SourceSelection snapshot must be valid JSON") from exc
        canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != self.fixture_content_sha256:
            raise ValueError("SourceSelection snapshot content hash mismatch")
        if self.fixture_origin == "EXTERNAL_CORPUS":
            if snapshot.get("source_package_git_blob_sha") != self.fixture_git_blob_sha:
                raise ValueError("MRMP SourceSelection package blob SHA differs from its pinned identity")
            corpus = snapshot.get("source_corpus", {})
            license_data = corpus.get("license", {}) if isinstance(corpus, dict) else {}
            approval = snapshot.get("project_scope_amendment", {})
            if (
                corpus.get("abbreviation") != "MRMP"
                or corpus.get("revision", {}).get("git_commit") != "e6e39cb896df88781c7a2e0451226a527c5f1e2e"
                or license_data.get("identifier") != "CC BY-SA 4.0"
                or approval.get("owner_authorization") is None
                or "approved MRMP" not in approval.get("owner_authorization", "")
            ):
                raise ValueError("MRMP source selection lacks pinned corpus, license, or Project Owner approval provenance")


@dataclass(frozen=True, slots=True)
class EditorialBrief:
    """Explicit, versioned editorial constraints; no source scope is inferred."""

    brief_id: str
    revision: str
    topic: str
    purpose: str
    target_audience: str
    target_language: str
    register: str
    target_level: str | None
    source_selection_id: str
    source_dialogue_ids: tuple[str, ...]
    inference_policy: str
    quotation_policy: str
    review_requirements: tuple[str, ...]
    length_policy_id: str
    length_policy_version: str
    template_version: str

    def __post_init__(self) -> None:
        required = (
            self.brief_id, self.revision, self.topic, self.purpose,
            self.target_audience, self.target_language, self.register,
            self.source_selection_id, self.inference_policy,
            self.quotation_policy, self.length_policy_id,
            self.length_policy_version, self.template_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("EditorialBrief requires explicit identity, purpose, audience and policy values")
        if self.target_level is not None and (
            not isinstance(self.target_level, str) or not self.target_level
        ):
            raise ValueError("target_level must be absent or an explicit target label")
        if not isinstance(self.source_dialogue_ids, tuple) or not self.source_dialogue_ids:
            raise ValueError("EditorialBrief requires an explicit non-empty source Dialogue scope")
        if len(self.source_dialogue_ids) != len(set(self.source_dialogue_ids)):
            raise ValueError("EditorialBrief source Dialogue IDs must be unique")
        if not isinstance(self.review_requirements, tuple) or not self.review_requirements:
            raise ValueError("EditorialBrief requires explicit review requirements")
        if any(not isinstance(value, str) or not value for value in self.review_requirements):
            raise ValueError("EditorialBrief review requirements must be non-empty strings")
        if self.inference_policy != "DISABLED":
            raise ValueError("inference is disabled in the initial deterministic 3E baseline")
        if self.length_policy_id != "ECP-MC-SHORT-ARTICLE-LENGTH" or self.length_policy_version != "1.0":
            raise ValueError("Short Article must use the owner-approved 400-EGC policy v1.0")


@dataclass(frozen=True, slots=True)
class EvidenceRecord:
    """One immutable source span or explicit Context/knowledge lineage record."""

    evidence_id: str
    selection_id: str
    source_revision: str
    dialogue_id: str
    evidence_kind: str
    source_entity_id: str
    source_locator_json: str
    provenance_json: str
    review_status: str
    source_review_status: str
    source_text: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    coordinate_system: str | None = None
    context_snapshot_refs: tuple[tuple[str, str], ...] = ()
    participant_knowledge_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        required = (
            self.evidence_id, self.selection_id, self.source_revision,
            self.dialogue_id, self.evidence_kind, self.source_entity_id,
            self.source_locator_json, self.provenance_json,
            self.review_status, self.source_review_status,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("EvidenceRecord requires explicit source identity, locator and provenance")
        if self.evidence_kind not in {
            "UTTERANCE_SEGMENT", "CONTEXT_STATUS_EVENT",
            "CONTEXT_SNAPSHOT", "PARTICIPANT_KNOWLEDGE",
        }:
            raise ValueError("unsupported EvidenceRecord kind")
        if self.review_status != "NEEDS_REVIEW":
            raise ValueError("source evidence review status cannot be promoted")
        if self.source_review_status not in {
            "AI_REVIEWED_RESEARCH_ONLY",
            "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION",
        }:
            raise ValueError("source evidence must retain its exact approved source-review profile")
        if self.evidence_kind == "UTTERANCE_SEGMENT":
            if not isinstance(self.source_text, str) or not self.source_text:
                raise ValueError("utterance evidence requires exact non-empty source text")
            if (isinstance(self.start_offset, bool) or not isinstance(self.start_offset, int)
                    or isinstance(self.end_offset, bool) or not isinstance(self.end_offset, int)
                    or self.start_offset < 0 or self.end_offset <= self.start_offset):
                raise ValueError("utterance evidence requires a valid half-open source span")
            if self.coordinate_system != "UNICODE_CODEPOINT":
                raise ValueError("source span coordinate system must be explicit Unicode code points")
            if self.end_offset - self.start_offset != len(self.source_text):
                raise ValueError("source span length must match exact source text code-point length")
        elif any(value is not None for value in (
            self.source_text, self.start_offset, self.end_offset, self.coordinate_system
        )):
            raise ValueError("non-utterance evidence cannot claim a text span")
        if not isinstance(self.context_snapshot_refs, tuple) or not isinstance(self.participant_knowledge_refs, tuple):
            raise ValueError("EvidenceRecord lineage collections must be immutable tuples")
        if any(not isinstance(row, tuple) or len(row) != 2
               or any(not isinstance(value, str) or not value for value in row)
               for row in self.context_snapshot_refs):
            raise ValueError("Context Snapshot references must contain ID/revision pairs")
        if any(not isinstance(value, str) or not value for value in self.participant_knowledge_refs):
            raise ValueError("Participant Knowledge references must be non-empty strings")
        try:
            json.loads(self.source_locator_json)
            json.loads(self.provenance_json)
        except json.JSONDecodeError as exc:
            raise ValueError("EvidenceRecord locator and provenance must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class ContextProjectionRecord:
    """Explicit mapping from a fixture Context event to the canonical 3B Context API."""

    selection_id: str
    dialogue_id: str
    source_status_event_id: str
    source_context_item_id: str
    canonical_context_item_id: str
    projection_type: str
    mapping_basis: str
    source_turn_id: str
    source_pattern_id: str
    source_segment_id: str
    source_status: str
    canonical_status: str
    source_policy_version: str
    canonical_policy_version: str
    source_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_event_ids: tuple[str, ...]
    participant_knowledge_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        required = (
            self.selection_id, self.dialogue_id, self.source_status_event_id,
            self.source_context_item_id, self.canonical_context_item_id,
            self.projection_type, self.mapping_basis, self.source_turn_id,
            self.source_pattern_id, self.source_segment_id, self.source_status,
            self.canonical_status, self.source_policy_version, self.canonical_policy_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("ContextProjectionRecord requires complete source and canonical identities")
        if self.projection_type not in {
            "LIFECYCLE_STATUS_EVENT", "PARTICIPANT_ACKNOWLEDGEMENT", "CONTEXT_QUALIFICATION"
        }:
            raise ValueError("unsupported Context projection type")
        if self.mapping_basis not in {
            "DIRECT_CONTEXT_ITEM_ID",
            "REPLY_TO_TURN_AND_PRIOR_DELIVERED_INFORMATION_TO_ACKNOWLEDGER",
            "REPLY_TO_TURN_AND_PRIOR_PROPOSAL_TO_CONSTRAINT_SPEAKER",
        }:
            raise ValueError("unsupported Context projection mapping basis")
        if not all(isinstance(value, tuple) for value in (
            self.source_snapshot_refs, self.canonical_snapshot_refs,
            self.canonical_event_ids, self.participant_knowledge_refs,
        )):
            raise ValueError("Context projection references must be immutable tuples")
        if len(self.source_snapshot_refs) != 2 or len(self.canonical_snapshot_refs) != 2:
            raise ValueError("Context projection requires before/after Snapshot pairs")
        for refs in (self.source_snapshot_refs, self.canonical_snapshot_refs):
            if any(not isinstance(row, tuple) or len(row) != 2
                   or any(not isinstance(value, str) or not value for value in row)
                   for row in refs):
                raise ValueError("Snapshot references must contain exact ID/revision pairs")
        if not self.canonical_event_ids or len(self.canonical_event_ids) != len(set(self.canonical_event_ids)):
            raise ValueError("Context projection requires unique canonical Event IDs")
        if len(self.participant_knowledge_refs) != len(set(self.participant_knowledge_refs)):
            raise ValueError("Context projection Participant Knowledge refs must be unique")


@dataclass(frozen=True, slots=True)
class EvidenceLedger:
    """Ordered evidence inventory for one exact SourceSelection."""

    ledger_id: str
    selection_id: str
    source_revision: str
    records: tuple[EvidenceRecord, ...]
    context_projection_records: tuple[ContextProjectionRecord, ...] = ()

    def __post_init__(self) -> None:
        if not self.ledger_id or not self.selection_id or not self.source_revision:
            raise ValueError("EvidenceLedger identity and source revision are required")
        if not isinstance(self.records, tuple) or not self.records:
            raise ValueError("EvidenceLedger requires an immutable non-empty record tuple")
        ids = [record.evidence_id for record in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("EvidenceRecord IDs must be unique")
        if any(record.selection_id != self.selection_id or record.source_revision != self.source_revision
               for record in self.records):
            raise ValueError("EvidenceRecord source scope/revision differs from its ledger")
        if not isinstance(self.context_projection_records, tuple):
            raise ValueError("Context projection records must be an immutable tuple")
        projection_ids = [row.source_status_event_id for row in self.context_projection_records]
        if len(projection_ids) != len(set(projection_ids)):
            raise ValueError("source Context Status Event projection IDs must be unique")
        if any(row.selection_id != self.selection_id for row in self.context_projection_records):
            raise ValueError("Context projection source scope differs from its ledger")

    def get(self, evidence_id: str) -> EvidenceRecord:
        for record in self.records:
            if record.evidence_id == evidence_id:
                return record
        raise KeyError(evidence_id)

    def get_projection(self, source_status_event_id: str) -> ContextProjectionRecord:
        for record in self.context_projection_records:
            if record.source_status_event_id == source_status_event_id:
                return record
        raise KeyError(source_status_event_id)


@dataclass(frozen=True, slots=True)
class ClaimEvidenceRelation:
    """One explicit Claim-to-Evidence edge; evidence roles are never collapsed."""

    claim_id: str
    evidence_id: str
    relation: str
    rationale: str

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (
            self.claim_id, self.evidence_id, self.rationale
        )):
            raise ValueError("ClaimEvidenceRelation requires claim/evidence IDs and rationale")
        if self.relation not in {"SUPPORTS", "CONTRADICTS", "QUALIFIES", "CONTEXTUALIZES"}:
            raise ValueError("unsupported Claim-to-Evidence relation")


@dataclass(frozen=True, slots=True)
class ClaimRecord:
    """A source-derived proposition record; its editorial status remains unapproved."""

    claim_id: str
    selection_id: str
    source_revision: str
    dialogue_id: str
    context_item_id: str
    claim_type: str
    status: str
    attributes_json: str
    status_event_id: str
    source_turn_id: str
    source_pattern_id: str
    source_segment_id: str
    evidence_ids: tuple[str, ...]
    context_snapshot_refs: tuple[tuple[str, str], ...]
    participant_knowledge_refs: tuple[str, ...]
    editorial_status: str = "NEEDS_REVIEW"
    transformation_type: str = "DIRECT"
    is_inference: bool = False
    canonical_context_item_id: str | None = None
    canonical_context_snapshot_refs: tuple[tuple[str, str], ...] = ()
    canonical_context_event_ids: tuple[str, ...] = ()
    context_projection_type: str = "LIFECYCLE_STATUS_EVENT"

    def __post_init__(self) -> None:
        required = (
            self.claim_id, self.selection_id, self.source_revision,
            self.dialogue_id, self.context_item_id, self.claim_type,
            self.status, self.attributes_json, self.status_event_id,
            self.source_turn_id, self.source_pattern_id, self.source_segment_id,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("ClaimRecord requires complete proposition and source identity")
        if self.status not in {
            "ASSERTED", "PROPOSED", "QUESTIONED", "ANSWERED", "ACCEPTED",
            "CONFIRMED", "DECLINED", "RETRACTED", "SUPERSEDED", "UNRESOLVED",
        }:
            raise ValueError("unsupported source Context status")
        if self.editorial_status != "NEEDS_REVIEW":
            raise ValueError("AI-only source Claims must remain NEEDS_REVIEW")
        if self.transformation_type not in {
            "DIRECT", "PARAPHRASE", "SYNTHESIS", "INFERENCE", "EDITORIAL_CONNECTIVE",
        }:
            raise ValueError("unsupported Claim transformation type")
        if self.transformation_type == "INFERENCE" or self.is_inference:
            raise ValueError("inference is disabled in the initial 3E baseline")
        if type(self.is_inference) is not bool:
            raise ValueError("is_inference must be an explicit boolean")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise ValueError("every Claim requires explicit Evidence IDs")
        if len(self.evidence_ids) != len(set(self.evidence_ids)):
            raise ValueError("Claim Evidence IDs must be unique")
        if not isinstance(self.context_snapshot_refs, tuple) or not isinstance(self.participant_knowledge_refs, tuple):
            raise ValueError("Claim lineage collections must be immutable tuples")
        if self.canonical_context_item_id is not None and not self.canonical_context_item_id:
            raise ValueError("canonical_context_item_id must be absent or non-empty")
        if not isinstance(self.canonical_context_snapshot_refs, tuple) or not isinstance(self.canonical_context_event_ids, tuple):
            raise ValueError("canonical Context lineage collections must be immutable tuples")
        if self.context_projection_type not in {"LIFECYCLE_STATUS_EVENT", "PARTICIPANT_ACKNOWLEDGEMENT", "CONTEXT_QUALIFICATION"}:
            raise ValueError("unsupported Claim Context projection type")
        try:
            attributes = json.loads(self.attributes_json)
        except json.JSONDecodeError as exc:
            raise ValueError("Claim attributes must be valid JSON") from exc
        if not isinstance(attributes, dict):
            raise ValueError("Claim attributes must be a JSON object")


@dataclass(frozen=True, slots=True)
class ClaimGraph:
    """Immutable Claim graph tied to one exact Evidence Ledger."""

    graph_id: str
    selection_id: str
    source_revision: str
    evidence_ledger_id: str
    evidence_ids: tuple[str, ...]
    claims: tuple[ClaimRecord, ...]
    relations: tuple[ClaimEvidenceRelation, ...]

    def __post_init__(self) -> None:
        if not all((self.graph_id, self.selection_id, self.source_revision, self.evidence_ledger_id)):
            raise ValueError("ClaimGraph identity and source revision are required")
        if not isinstance(self.evidence_ids, tuple) or not isinstance(self.claims, tuple) or not isinstance(self.relations, tuple):
            raise ValueError("ClaimGraph collections must be immutable tuples")
        if len(self.evidence_ids) != len(set(self.evidence_ids)):
            raise ValueError("ClaimGraph Evidence IDs must be unique")
        claim_ids = [claim.claim_id for claim in self.claims]
        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError("Claim IDs must be unique")
        if any(claim.selection_id != self.selection_id or claim.source_revision != self.source_revision
               for claim in self.claims):
            raise ValueError("Claim source scope/revision differs from its graph")
        claim_set, evidence_set = set(claim_ids), set(self.evidence_ids)
        for claim in self.claims:
            if not set(claim.evidence_ids).issubset(evidence_set):
                raise ValueError(f"Claim {claim.claim_id} references unknown Evidence")
        for relation in self.relations:
            if relation.claim_id not in claim_set or relation.evidence_id not in evidence_set:
                raise ValueError("ClaimEvidenceRelation references an unknown Claim or Evidence")
        relation_pairs = [(row.claim_id, row.evidence_id) for row in self.relations]
        if len(relation_pairs) != len(set(relation_pairs)):
            raise ValueError("Claim-to-Evidence relation pairs must be unique")


@dataclass(frozen=True, slots=True)
class ConflictFinding:
    finding_id: str
    finding_type: str
    dialogue_id: str
    status: str
    details: str
    claim_ids: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    context_item_id: str | None = None
    blocks_composition: bool = False

    def __post_init__(self) -> None:
        if not all(isinstance(v, str) and v for v in (
            self.finding_id, self.finding_type, self.dialogue_id, self.status, self.details
        )):
            raise ValueError("ConflictFinding identity and details are required")
        if self.status not in {"UNRESOLVED", "UNVERIFIED", "CONTESTED", "QUALIFIED", "NEEDS_REVIEW"}:
            raise ValueError("unsupported ConflictFinding status")
        if type(self.blocks_composition) is not bool:
            raise ValueError("blocks_composition must be boolean")
        if not isinstance(self.claim_ids, tuple) or not isinstance(self.evidence_ids, tuple):
            raise ValueError("ConflictFinding references must be immutable tuples")


@dataclass(frozen=True, slots=True)
class ConflictReport:
    report_id: str
    selection_id: str
    claim_graph_id: str
    findings: tuple[ConflictFinding, ...]
    composition_blocked: bool

    def __post_init__(self) -> None:
        if not all((self.report_id, self.selection_id, self.claim_graph_id)):
            raise ValueError("ConflictReport identity is required")
        if not isinstance(self.findings, tuple) or type(self.composition_blocked) is not bool:
            raise ValueError("ConflictReport fields must be immutable and explicit")
        ids = [row.finding_id for row in self.findings]
        if len(ids) != len(set(ids)):
            raise ValueError("ConflictFinding IDs must be unique")
        if self.composition_blocked != any(row.blocks_composition for row in self.findings):
            raise ValueError("blocking flag must match ConflictFinding records")


@dataclass(frozen=True, slots=True)
class OutlineParagraph:
    paragraph_id: str
    dialogue_id: str
    turn_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    context_snapshot_refs: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        if not self.paragraph_id or not self.dialogue_id:
            raise ValueError("OutlineParagraph identity is required")
        if not isinstance(self.turn_ids, tuple) or not self.turn_ids:
            raise ValueError("OutlineParagraph requires ordered source Turns")
        if not isinstance(self.claim_ids, tuple) or not self.claim_ids:
            raise ValueError("OutlineParagraph requires source Claims")
        if not isinstance(self.context_snapshot_refs, tuple):
            raise ValueError("OutlineParagraph Context refs must be immutable")
        if len(self.turn_ids) != len(set(self.turn_ids)) or len(self.claim_ids) != len(set(self.claim_ids)):
            raise ValueError("OutlineParagraph references must be unique")


@dataclass(frozen=True, slots=True)
class OutlineSection:
    section_id: str
    dialogue_id: str
    title: str
    order_index: int
    paragraphs: tuple[OutlineParagraph, ...]

    def __post_init__(self) -> None:
        if not self.section_id or not self.dialogue_id or not self.title:
            raise ValueError("OutlineSection identity and title are required")
        if isinstance(self.order_index, bool) or not isinstance(self.order_index, int) or self.order_index < 0:
            raise ValueError("OutlineSection order_index must be non-negative")
        if not isinstance(self.paragraphs, tuple) or not self.paragraphs:
            raise ValueError("OutlineSection requires immutable Paragraph slots")
        if any(row.dialogue_id != self.dialogue_id for row in self.paragraphs):
            raise ValueError("an OutlineSection cannot mix independent Dialogues")


@dataclass(frozen=True, slots=True)
class ArticleOutline:
    outline_id: str
    selection_id: str
    claim_graph_id: str
    article_title: str
    source_dialogue_ids: tuple[str, ...]
    sections: tuple[OutlineSection, ...]
    cross_dialogue_synthesis: bool = False
    context_bridge_refs: tuple[str, ...] = ()
    composition_policy: str = "ONE_SECTION_PER_DIALOGUE_NO_IMPLICIT_CROSS_DIALOGUE_CONTINUITY"

    def __post_init__(self) -> None:
        if not all((self.outline_id, self.selection_id, self.claim_graph_id, self.article_title)):
            raise ValueError("ArticleOutline identity and title are required")
        if not isinstance(self.source_dialogue_ids, tuple) or not self.source_dialogue_ids:
            raise ValueError("ArticleOutline requires explicit Dialogue scope")
        if not isinstance(self.sections, tuple) or not self.sections:
            raise ValueError("ArticleOutline requires immutable Sections")
        if not isinstance(self.context_bridge_refs, tuple):
            raise ValueError("Context Bridge refs must be immutable")
        if type(self.cross_dialogue_synthesis) is not bool or self.cross_dialogue_synthesis:
            raise ValueError("cross-Dialogue synthesis is disabled in the initial 3E baseline")
        if tuple(row.dialogue_id for row in self.sections) != self.source_dialogue_ids:
            raise ValueError("Sections must preserve explicit source Dialogue order")
        if any(row.order_index != i for i, row in enumerate(self.sections)):
            raise ValueError("Section order indexes must be contiguous and deterministic")


@dataclass(frozen=True, slots=True)
class PropositionValidationReport:
    report_id: str
    selection_id: str
    evidence_ledger_id: str
    claim_graph_id: str
    checked_claim_ids: tuple[str, ...]
    issues: tuple[str, ...]
    valid: bool

    def __post_init__(self) -> None:
        if not all((self.report_id, self.selection_id, self.evidence_ledger_id, self.claim_graph_id)):
            raise ValueError("PropositionValidationReport identity is required")
        if not isinstance(self.checked_claim_ids, tuple) or not isinstance(self.issues, tuple):
            raise ValueError("PropositionValidationReport collections must be immutable")
        if type(self.valid) is not bool or self.valid != (not self.issues):
            raise ValueError("PropositionValidationReport valid flag must match its issues")
        if len(self.checked_claim_ids) != len(set(self.checked_claim_ids)):
            raise ValueError("checked Claim IDs must be unique")


@dataclass(frozen=True, slots=True)
class ArticleSentence:
    sentence_id: str
    dialogue_id: str
    text: str
    claim_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    source_turn_ids: tuple[str, ...]
    source_segment_ids: tuple[str, ...]
    participant_knowledge_refs: tuple[str, ...]
    canonical_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_event_ids: tuple[str, ...]
    transformation_type: str
    template_id: str
    template_version: str
    source_revision: str
    editorial_status: str = "NEEDS_REVIEW"
    provenance_json: str = "{}"

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (
            self.sentence_id, self.dialogue_id, self.text, self.transformation_type,
            self.template_id, self.template_version, self.source_revision,
        )):
            raise ValueError("ArticleSentence identity, text and transformation metadata are required")
        if not self.text.endswith(("。", "！", "？")):
            raise ValueError("ArticleSentence must preserve explicit sentence punctuation")
        for name, values in (
            ("claim_ids", self.claim_ids), ("evidence_ids", self.evidence_ids),
            ("source_turn_ids", self.source_turn_ids), ("source_segment_ids", self.source_segment_ids),
            ("canonical_context_event_ids", self.canonical_context_event_ids),
        ):
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"ArticleSentence {name} must be a non-empty unique tuple")
        if not isinstance(self.participant_knowledge_refs, tuple) or len(self.participant_knowledge_refs) != len(set(self.participant_knowledge_refs)):
            raise ValueError("ArticleSentence participant-knowledge references must be immutable and unique")
        if not isinstance(self.canonical_context_snapshot_refs, tuple) or not self.canonical_context_snapshot_refs:
            raise ValueError("ArticleSentence requires canonical Context Snapshot references")
        if self.transformation_type not in {"DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"}:
            raise ValueError("unsupported ArticleSentence transformation type")
        if self.editorial_status != "NEEDS_REVIEW":
            raise ValueError("AI-only ArticleSentence must remain NEEDS_REVIEW")
        try:
            json.loads(self.provenance_json)
        except json.JSONDecodeError as exc:
            raise ValueError("ArticleSentence provenance must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class TransformationRecord:
    transformation_id: str
    selection_id: str
    source_revision: str
    brief_id: str
    brief_revision: str
    transformation_type: str
    template_id: str
    template_version: str
    input_claim_ids: tuple[str, ...]
    input_evidence_ids: tuple[str, ...]
    output_entity_ids: tuple[str, ...]
    slot_values_json: str
    input_revisions_json: str
    deterministic: bool = True
    inference_used: bool = False
    editorial_status: str = "NEEDS_REVIEW"

    def __post_init__(self) -> None:
        required = (
            self.transformation_id, self.selection_id, self.source_revision,
            self.brief_id, self.brief_revision, self.transformation_type,
            self.template_id, self.template_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("TransformationRecord identity and version metadata are required")
        if self.transformation_type not in {"DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"}:
            raise ValueError("unsupported or disabled Transformation type")
        for name, values in (
            ("input_claim_ids", self.input_claim_ids),
            ("input_evidence_ids", self.input_evidence_ids),
            ("output_entity_ids", self.output_entity_ids),
        ):
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"TransformationRecord {name} must be a non-empty unique tuple")
        if type(self.deterministic) is not bool or not self.deterministic:
            raise ValueError("3E transformations must be explicitly deterministic")
        if type(self.inference_used) is not bool or self.inference_used:
            raise ValueError("inference is disabled in the initial 3E baseline")
        if self.editorial_status != "NEEDS_REVIEW":
            raise ValueError("TransformationRecord cannot promote editorial status")
        try:
            json.loads(self.slot_values_json)
            json.loads(self.input_revisions_json)
        except json.JSONDecodeError as exc:
            raise ValueError("TransformationRecord slot values and revisions must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class ArticleParagraph:
    """Deterministic paragraph composed from ordered Article Sentences in one Outline slot."""

    paragraph_id: str
    outline_paragraph_id: str
    dialogue_id: str
    text: str
    sentence_ids: tuple[str, ...]
    transformation_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    source_turn_ids: tuple[str, ...]
    source_segment_ids: tuple[str, ...]
    participant_knowledge_refs: tuple[str, ...]
    outline_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_event_ids: tuple[str, ...]
    source_revision: str
    brief_id: str
    brief_revision: str
    template_version: str
    editorial_status: str = "NEEDS_REVIEW"
    provenance_json: str = "{}"

    def __post_init__(self) -> None:
        required = (
            self.paragraph_id, self.outline_paragraph_id, self.dialogue_id, self.text,
            self.source_revision, self.brief_id, self.brief_revision, self.template_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("ArticleParagraph identity, text and revisions are required")
        for name, values in (
            ("sentence_ids", self.sentence_ids), ("transformation_ids", self.transformation_ids),
            ("claim_ids", self.claim_ids), ("evidence_ids", self.evidence_ids),
            ("source_turn_ids", self.source_turn_ids), ("source_segment_ids", self.source_segment_ids),
            ("canonical_context_event_ids", self.canonical_context_event_ids),
        ):
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"ArticleParagraph {name} must be a non-empty unique tuple")
        if not isinstance(self.participant_knowledge_refs, tuple) or len(self.participant_knowledge_refs) != len(set(self.participant_knowledge_refs)):
            raise ValueError("ArticleParagraph participant-knowledge references must be immutable and unique")
        if not isinstance(self.outline_context_snapshot_refs, tuple) or not self.outline_context_snapshot_refs:
            raise ValueError("ArticleParagraph must preserve Outline Context Snapshot references")
        if not isinstance(self.canonical_context_snapshot_refs, tuple) or not self.canonical_context_snapshot_refs:
            raise ValueError("ArticleParagraph must preserve canonical Context Snapshot references")
        if self.editorial_status != "NEEDS_REVIEW":
            raise ValueError("AI-only ArticleParagraph must remain NEEDS_REVIEW")
        try:
            json.loads(self.provenance_json)
        except json.JSONDecodeError as exc:
            raise ValueError("ArticleParagraph provenance must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class ArticleSection:
    """Deterministic Section composed from ordered Paragraphs in one Outline Section."""

    section_id: str
    outline_section_id: str
    dialogue_id: str
    title: str
    order_index: int
    text: str
    paragraph_ids: tuple[str, ...]
    sentence_ids: tuple[str, ...]
    transformation_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    source_turn_ids: tuple[str, ...]
    source_segment_ids: tuple[str, ...]
    participant_knowledge_refs: tuple[str, ...]
    outline_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_event_ids: tuple[str, ...]
    source_revision: str
    brief_id: str
    brief_revision: str
    template_version: str
    editorial_status: str = "NEEDS_REVIEW"
    provenance_json: str = "{}"

    def __post_init__(self) -> None:
        required = (
            self.section_id, self.outline_section_id, self.dialogue_id, self.title,
            self.text, self.source_revision, self.brief_id, self.brief_revision,
            self.template_version,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("ArticleSection identity, title, text and revisions are required")
        if isinstance(self.order_index, bool) or not isinstance(self.order_index, int) or self.order_index < 0:
            raise ValueError("ArticleSection order_index must be non-negative")
        for name, values in (
            ("paragraph_ids", self.paragraph_ids), ("sentence_ids", self.sentence_ids),
            ("transformation_ids", self.transformation_ids), ("claim_ids", self.claim_ids),
            ("evidence_ids", self.evidence_ids), ("source_turn_ids", self.source_turn_ids),
            ("source_segment_ids", self.source_segment_ids),
            ("canonical_context_event_ids", self.canonical_context_event_ids),
        ):
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"ArticleSection {name} must be a non-empty unique tuple")
        if not isinstance(self.participant_knowledge_refs, tuple) or len(self.participant_knowledge_refs) != len(set(self.participant_knowledge_refs)):
            raise ValueError("ArticleSection participant-knowledge references must be immutable and unique")
        if not isinstance(self.outline_context_snapshot_refs, tuple) or not self.outline_context_snapshot_refs:
            raise ValueError("ArticleSection must preserve Outline Context Snapshot references")
        if not isinstance(self.canonical_context_snapshot_refs, tuple) or not self.canonical_context_snapshot_refs:
            raise ValueError("ArticleSection must preserve canonical Context Snapshot references")
        if self.editorial_status != "NEEDS_REVIEW":
            raise ValueError("AI-only ArticleSection must remain NEEDS_REVIEW")
        try:
            json.loads(self.provenance_json)
        except json.JSONDecodeError as exc:
            raise ValueError("ArticleSection provenance must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class ContextLineageDependency:
    """Explicit 2A Context Delta/Bridge revision consumed by Article evidence."""

    kind: str
    reference_id: str
    revision: str
    evidence_ids: tuple[str, ...] = ()
    reference_only: bool = False

    def __post_init__(self) -> None:
        if self.kind not in {"CONTEXT_DELTA", "CONTEXT_BRIDGE"}:
            raise ValueError("Context lineage dependency must be a Context Delta or Bridge")
        if not self.reference_id or not self.revision:
            raise ValueError("Context lineage dependency requires exact identity and revision")
        if not isinstance(self.evidence_ids, tuple):
            raise ValueError("Context lineage evidence IDs must be an immutable tuple")
        if any(not isinstance(value, str) or not value for value in self.evidence_ids):
            raise ValueError("Context lineage evidence IDs must be non-empty strings")
        if len(self.evidence_ids) != len(set(self.evidence_ids)):
            raise ValueError("Context lineage evidence IDs must be unique")
        if type(self.reference_only) is not bool:
            raise ValueError("Context lineage reference_only flag must be boolean")
        if self.kind == "CONTEXT_DELTA" and (not self.evidence_ids or self.reference_only):
            raise ValueError("Context Delta must identify dependent Evidence and cannot be reference-only")
        if self.kind == "CONTEXT_BRIDGE":
            if self.reference_only and self.evidence_ids:
                raise ValueError("reference-only Context Bridge cannot claim dependent Evidence")
            if not self.reference_only and not self.evidence_ids:
                raise ValueError("Context-carrying Bridge must identify dependent Evidence")


@dataclass(frozen=True, slots=True)
class ShortArticle:
    """Internal Research-only Short Article candidate with complete source lineage."""

    article_id: str
    outline_id: str
    source_selection_id: str
    claim_graph_id: str
    title: str
    body: str
    source_dialogue_ids: tuple[str, ...]
    section_ids: tuple[str, ...]
    paragraph_ids: tuple[str, ...]
    sentence_ids: tuple[str, ...]
    transformation_ids: tuple[str, ...]
    claim_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    source_turn_ids: tuple[str, ...]
    source_segment_ids: tuple[str, ...]
    participant_knowledge_refs: tuple[str, ...]
    outline_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_snapshot_refs: tuple[tuple[str, str], ...]
    canonical_context_event_ids: tuple[str, ...]
    source_revision: str
    brief_id: str
    brief_revision: str
    template_version: str
    length_policy_id: str
    length_policy_version: str
    measured_grapheme_clusters: int
    maximum_grapheme_clusters: int
    length_status: str
    article_status: str
    fixture_origin: str
    fixture_creator_agent: str
    original_references_status: str
    eligibility_status: str
    usage_scope: str
    fixture_review_status: str
    human_review_status: str
    linguistic_dimensions: tuple[tuple[str, str], ...]
    cross_dialogue_synthesis: bool = False
    context_bridge_refs: tuple[str, ...] = ()
    context_lineage_dependencies: tuple[ContextLineageDependency, ...] = ()
    provenance_json: str = "{}"

    def __post_init__(self) -> None:
        required = (
            self.article_id, self.outline_id, self.source_selection_id, self.claim_graph_id,
            self.title, self.body, self.source_revision, self.brief_id, self.brief_revision,
            self.template_version, self.length_policy_id, self.length_policy_version,
            self.fixture_origin, self.fixture_creator_agent, self.original_references_status,
            self.eligibility_status, self.usage_scope, self.fixture_review_status,
            self.human_review_status,
        )
        if any(not isinstance(value, str) or not value for value in required):
            raise ValueError("ShortArticle identity, body and provenance metadata are required")
        for name, values in (
            ("source_dialogue_ids", self.source_dialogue_ids), ("section_ids", self.section_ids),
            ("paragraph_ids", self.paragraph_ids), ("sentence_ids", self.sentence_ids),
            ("transformation_ids", self.transformation_ids), ("claim_ids", self.claim_ids),
            ("evidence_ids", self.evidence_ids), ("source_turn_ids", self.source_turn_ids),
            ("source_segment_ids", self.source_segment_ids), ("canonical_context_event_ids", self.canonical_context_event_ids),
        ):
            if not isinstance(values, tuple) or not values or len(values) != len(set(values)):
                raise ValueError(f"ShortArticle {name} must be a non-empty unique tuple")
        for name, values in (
            ("participant_knowledge_refs", self.participant_knowledge_refs),
            ("outline_context_snapshot_refs", self.outline_context_snapshot_refs),
            ("canonical_context_snapshot_refs", self.canonical_context_snapshot_refs),
            ("context_bridge_refs", self.context_bridge_refs),
        ):
            if not isinstance(values, tuple) or len(values) != len(set(values)):
                raise ValueError(f"ShortArticle {name} must be an immutable unique tuple")
        if not isinstance(self.context_lineage_dependencies, tuple):
            raise ValueError("ShortArticle Context lineage dependencies must be an immutable tuple")
        if any(not isinstance(row, ContextLineageDependency) for row in self.context_lineage_dependencies):
            raise ValueError("ShortArticle Context lineage dependencies must use the typed contract")
        dependency_ids = [(row.kind, row.reference_id) for row in self.context_lineage_dependencies]
        if len(dependency_ids) != len(set(dependency_ids)):
            raise ValueError("ShortArticle Context lineage dependencies must be unique")
        bridge_dependency_ids = {
            row.reference_id for row in self.context_lineage_dependencies
            if row.kind == "CONTEXT_BRIDGE"
        }
        if set(self.context_bridge_refs) != bridge_dependency_ids:
            raise ValueError("ShortArticle Context Bridge refs must match explicit Bridge dependencies")
        if not self.outline_context_snapshot_refs or not self.canonical_context_snapshot_refs:
            raise ValueError("ShortArticle must preserve both Outline and canonical Context Snapshot lineage")
        if isinstance(self.measured_grapheme_clusters, bool) or not isinstance(self.measured_grapheme_clusters, int) or self.measured_grapheme_clusters < 0:
            raise ValueError("ShortArticle grapheme count must be a non-negative integer")
        if self.maximum_grapheme_clusters != 400:
            raise ValueError("ShortArticle v1.0 maximum must remain exactly 400 grapheme clusters")
        expected_length_status = "PASS" if self.measured_grapheme_clusters <= 400 else "LENGTH_LIMIT_EXCEEDED"
        if self.length_status != expected_length_status:
            raise ValueError("ShortArticle length status must match the measured grapheme count")
        if self.length_policy_id != "ECP-MC-SHORT-ARTICLE-LENGTH" or self.length_policy_version != "1.0":
            raise ValueError("ShortArticle must pin the approved length policy v1.0")
        if self.article_status != "REVIEW_REQUIRED":
            raise ValueError("initial 3E ShortArticle must remain REVIEW_REQUIRED")
        if self.fixture_origin == "AI_GENERATED":
            if self.fixture_creator_agent != "ChatGPT" or self.original_references_status != "UNAVAILABLE_UNVERIFIED":
                raise ValueError("ShortArticle must preserve AI-generated fixture provenance and unavailable references")
            if self.eligibility_status != "ACCEPTED_BY_PROJECT_OWNER" or self.usage_scope != "INTERNAL_RESEARCH_ONLY":
                raise ValueError("AI-generated ShortArticle must remain Project Owner-accepted Internal Research-only")
            if self.fixture_review_status != "AI_REVIEWED_RESEARCH_ONLY":
                raise ValueError("AI-generated ShortArticle source review status cannot be promoted")
        elif self.fixture_origin == "EXTERNAL_CORPUS":
            if self.fixture_creator_agent != "MRMP" or self.original_references_status != "AVAILABLE_PINNED_UPSTREAM_RECORDS":
                raise ValueError("MRMP ShortArticle must preserve upstream corpus provenance")
            if self.eligibility_status != "APPROVED_BY_PROJECT_OWNER_FOR_INTERNAL_ARTICLE_COMPOSITION" or self.usage_scope != "INTERNAL_ARTICLE_COMPOSITION":
                raise ValueError("MRMP ShortArticle must remain within its Project Owner-approved Article scope")
            if self.fixture_review_status != "SOURCE_APPROVED_FOR_INTERNAL_ARTICLE_COMPOSITION":
                raise ValueError("MRMP source approval must not be confused with Human/Linguistic Review")
        else:
            raise ValueError("unsupported ShortArticle source origin")
        if self.human_review_status != "NOT_PERFORMED":
            raise ValueError("ShortArticle Human Review status cannot be promoted")
        if self.linguistic_dimensions != (
            ("Grammar", "Unverified"), ("Naturalness", "Unverified"),
            ("Context", "Unverified"), ("Meaning", "Unverified"),
        ):
            raise ValueError("ShortArticle must preserve all four Unverified linguistic dimensions")
        if type(self.cross_dialogue_synthesis) is not bool or self.cross_dialogue_synthesis:
            raise ValueError("cross-Dialogue synthesis is disabled in the initial 3E baseline")
        try:
            json.loads(self.provenance_json)
        except json.JSONDecodeError as exc:
            raise ValueError("ShortArticle provenance must be valid JSON") from exc


@dataclass(frozen=True, slots=True)
class TraceabilityAuditReport:
    report_id: str
    selection_id: str
    article_id: str
    checked_sentence_ids: tuple[str, ...]
    checked_claim_ids: tuple[str, ...]
    checked_evidence_ids: tuple[str, ...]
    issues: tuple[str, ...]
    valid: bool

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (
            self.report_id, self.selection_id, self.article_id,
        )):
            raise ValueError("TraceabilityAuditReport identity is required")
        for name, values in (
            ("checked_sentence_ids", self.checked_sentence_ids),
            ("checked_claim_ids", self.checked_claim_ids),
            ("checked_evidence_ids", self.checked_evidence_ids),
            ("issues", self.issues),
        ):
            if not isinstance(values, tuple) or len(values) != len(set(values)):
                raise ValueError(f"TraceabilityAuditReport {name} must be immutable and unique")
        if type(self.valid) is not bool or self.valid != (not self.issues):
            raise ValueError("TraceabilityAuditReport valid flag must match its issues")


@dataclass(frozen=True, slots=True)
class ArticleReviewReport:
    review_id: str
    article_id: str
    structural_status: str
    editorial_status: str
    human_review_status: str
    required_reviews: tuple[str, ...]
    linguistic_dimensions: tuple[tuple[str, str], ...]
    issues: tuple[str, ...]

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (
            self.review_id, self.article_id, self.structural_status,
            self.editorial_status, self.human_review_status,
        )):
            raise ValueError("ArticleReviewReport identity/status is required")
        if self.structural_status not in {"PASS", "BLOCKED"}:
            raise ValueError("ArticleReviewReport structural status is invalid")
        if self.editorial_status != "REVIEW_REQUIRED" or self.human_review_status != "NOT_PERFORMED":
            raise ValueError("ArticleReviewReport cannot promote editorial or Human Review status")
        if not isinstance(self.required_reviews, tuple) or len(self.required_reviews) != len(set(self.required_reviews)):
            raise ValueError("ArticleReviewReport required reviews must be immutable and unique")
        if not isinstance(self.linguistic_dimensions, tuple) or not isinstance(self.issues, tuple):
            raise ValueError("ArticleReviewReport collections must be immutable")
        if self.structural_status != ("PASS" if not self.issues else "BLOCKED"):
            raise ValueError("ArticleReviewReport structural status must match issues")
