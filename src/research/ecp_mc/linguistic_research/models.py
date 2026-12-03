"""Immutable, source-neutral domain models for Linguistic Research Core v0.1.

JSON object payloads are stored as canonical JSON strings so frozen dataclasses
cannot expose mutable nested dictionaries. Use canonical_json_object() when
constructing locator, provenance, extension, or parameter payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .validation import (
    require_canonical_json_object,
    require_distinct_refs,
    require_enum_string,
    require_non_empty_string,
    require_optional_string,
    require_positive_int,
    require_sha256,
    require_string_tuple,
    require_timezone_aware_iso8601,
    require_ordered_timestamps,
    require_tuple,
    verify_sha256_text,
)

CONTRACT_VERSION = "linguistic-research-contract-v0.1"

EPISTEMIC_STATUSES = frozenset({
    "DRAFT", "CANDIDATE", "SUPPORTED", "QUALIFIED",
    "CONTESTED", "UNRESOLVED", "REJECTED", "SUPERSEDED",
})
REVIEW_STATUSES = frozenset({
    "NOT_REVIEWED", "AI_REVIEWED_RESEARCH_ONLY", "HUMAN_REVIEWED",
})
ANALYSIS_STATUSES = frozenset({"COMPLETED", "PARTIAL", "FAILED"})
EXECUTION_MODES = frozenset({
    "HUMAN_LED", "AI_ASSISTED", "DETERMINISTIC", "STATISTICAL",
})
INFERENCE_POLICIES = frozenset({
    "OBSERVATION_ONLY", "EXPLICIT_INFERENCE", "MIXED",
})
FINDING_EVIDENCE_RELATIONS = frozenset({
    "SUPPORTS", "CONTRADICTS", "QUALIFIES", "CONTEXTUALIZES",
    "EXEMPLIFIES", "COUNTEREXAMPLE", "REFUTES",
})
FINDING_RELATIONS = frozenset({
    "DERIVED_FROM", "QUALIFIES", "COMPETES_WITH",
    "CONTRADICTS", "SUPERSEDES", "REFINES",
})


@dataclass(frozen=True, slots=True)
class ResearchScope:
    phenomenon: str
    languages: tuple[str, ...]
    unit_of_analysis: tuple[str, ...]
    population_or_domain: str | None = None
    registers: tuple[str, ...] = ()
    conditions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        require_non_empty_string(self.phenomenon, "phenomenon")
        require_string_tuple(self.languages, "languages", allow_empty=False, unique=True)
        require_string_tuple(self.unit_of_analysis, "unit_of_analysis", allow_empty=False, unique=True)
        require_optional_string(self.population_or_domain, "population_or_domain")
        require_string_tuple(self.registers, "registers", unique=True)
        require_string_tuple(self.conditions, "conditions")


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    """A stable locator to one exact evidence unit in any supported source."""

    evidence_ref_id: str
    revision: int
    source_id: str
    source_type: str
    source_revision: str
    evidence_kind: str
    locator_scheme: str
    locator_json: str
    content_sha256: str
    provenance_json: str
    excerpt_text: str | None = None
    language: str | None = None
    media_type: str | None = None
    rights_basis: str | None = None
    usage_scope: str | None = None
    extensions_json: str = "{}"

    def __post_init__(self) -> None:
        for field in (
            "evidence_ref_id", "source_id", "source_type", "source_revision",
            "evidence_kind", "locator_scheme",
        ):
            require_non_empty_string(getattr(self, field), field)
        require_positive_int(self.revision, "revision")
        require_canonical_json_object(self.locator_json, "locator_json")
        require_canonical_json_object(self.provenance_json, "provenance_json")
        require_canonical_json_object(self.extensions_json, "extensions_json")
        require_sha256(self.content_sha256, "content_sha256")
        for field in ("excerpt_text", "language", "media_type", "rights_basis", "usage_scope"):
            require_optional_string(getattr(self, field), field)
        if self.excerpt_text is not None:
            verify_sha256_text(self.excerpt_text, self.content_sha256)


@dataclass(frozen=True, slots=True)
class EvidenceReferenceRef:
    evidence_ref_id: str
    revision: int
    content_sha256: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.evidence_ref_id, "evidence_ref_id")
        require_positive_int(self.revision, "revision")
        require_sha256(self.content_sha256, "content_sha256")


@dataclass(frozen=True, slots=True)
class ResearchRequestRef:
    request_id: str
    revision: int

    def __post_init__(self) -> None:
        require_non_empty_string(self.request_id, "request_id")
        require_positive_int(self.revision, "revision")


@dataclass(frozen=True, slots=True)
class AnalysisRunRef:
    run_id: str
    revision: int

    def __post_init__(self) -> None:
        require_non_empty_string(self.run_id, "run_id")
        require_positive_int(self.revision, "revision")


@dataclass(frozen=True, slots=True)
class LinguisticFindingRef:
    finding_id: str
    revision: int

    def __post_init__(self) -> None:
        require_non_empty_string(self.finding_id, "finding_id")
        require_positive_int(self.revision, "revision")


@dataclass(frozen=True, slots=True)
class LinguisticResearchRequest:
    request_id: str
    revision: int
    research_question: str
    scope: ResearchScope
    objectives: tuple[str, ...]
    planned_methods: tuple[str, ...]
    input_evidence_refs: tuple[EvidenceReferenceRef, ...] = ()
    inclusion_criteria: tuple[str, ...] = ()
    exclusion_criteria: tuple[str, ...] = ()
    inference_policy: Literal[
        "OBSERVATION_ONLY", "EXPLICIT_INFERENCE", "MIXED"
    ] = "OBSERVATION_ONLY"
    contract_version: str = CONTRACT_VERSION

    def __post_init__(self) -> None:
        require_non_empty_string(self.request_id, "request_id")
        require_positive_int(self.revision, "revision")
        require_non_empty_string(self.research_question, "research_question")
        if not isinstance(self.scope, ResearchScope):
            raise ValueError("scope must be a ResearchScope")
        require_string_tuple(self.objectives, "objectives", allow_empty=False)
        require_string_tuple(self.planned_methods, "planned_methods", allow_empty=False)
        require_tuple(self.input_evidence_refs, "input_evidence_refs")
        if any(not isinstance(ref, EvidenceReferenceRef) for ref in self.input_evidence_refs):
            raise ValueError("input_evidence_refs must contain EvidenceReferenceRef values")
        require_distinct_refs(
            self.input_evidence_refs, "input_evidence_refs",
            lambda ref: (ref.evidence_ref_id, ref.revision),
        )
        require_string_tuple(self.inclusion_criteria, "inclusion_criteria")
        require_string_tuple(self.exclusion_criteria, "exclusion_criteria")
        require_enum_string(self.inference_policy, INFERENCE_POLICIES, "inference_policy")
        require_non_empty_string(self.contract_version, "contract_version")
        if self.contract_version != CONTRACT_VERSION:
            raise ValueError("unsupported Linguistic Research Contract version")


@dataclass(frozen=True, slots=True)
class LinguisticAnalysisRun:
    run_id: str
    request_ref: ResearchRequestRef
    revision: int
    method_type: str
    method_version: str
    execution_mode: str
    input_evidence_refs: tuple[EvidenceReferenceRef, ...]
    parameters_json: str
    status: Literal["COMPLETED", "PARTIAL", "FAILED"]
    started_at: str
    completed_at: str | None = None
    tool_or_model: str | None = None
    tool_or_model_version: str | None = None
    prompt_or_method_ref: str | None = None

    def __post_init__(self) -> None:
        require_non_empty_string(self.run_id, "run_id")
        if not isinstance(self.request_ref, ResearchRequestRef):
            raise ValueError("request_ref must be a ResearchRequestRef")
        require_positive_int(self.revision, "revision")
        for field in ("method_type", "method_version"):
            require_non_empty_string(getattr(self, field), field)
        require_enum_string(self.execution_mode, EXECUTION_MODES, "execution_mode")
        require_tuple(self.input_evidence_refs, "input_evidence_refs")
        if not self.input_evidence_refs:
            raise ValueError("AnalysisRun requires at least one input Evidence Reference")
        if any(not isinstance(ref, EvidenceReferenceRef) for ref in self.input_evidence_refs):
            raise ValueError("input_evidence_refs must contain EvidenceReferenceRef values")
        require_distinct_refs(
            self.input_evidence_refs, "input_evidence_refs",
            lambda ref: (ref.evidence_ref_id, ref.revision),
        )
        require_canonical_json_object(self.parameters_json, "parameters_json")
        require_enum_string(self.status, ANALYSIS_STATUSES, "status")
        require_timezone_aware_iso8601(self.started_at, "started_at")
        if self.completed_at is not None:
            require_ordered_timestamps(self.started_at, self.completed_at)
        for field in ("tool_or_model", "tool_or_model_version", "prompt_or_method_ref"):
            require_optional_string(getattr(self, field), field)
        if self.completed_at is None:
            raise ValueError("AnalysisRun must record when execution ended")


@dataclass(frozen=True, slots=True)
class FindingEvidenceRelation:
    relation_id: str
    finding_ref: LinguisticFindingRef
    evidence_ref: EvidenceReferenceRef
    relation_type: str
    rationale: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.relation_id, "relation_id")
        if not isinstance(self.finding_ref, LinguisticFindingRef):
            raise ValueError("finding_ref must be a LinguisticFindingRef")
        if not isinstance(self.evidence_ref, EvidenceReferenceRef):
            raise ValueError("evidence_ref must be an EvidenceReferenceRef")
        require_enum_string(
            self.relation_type, FINDING_EVIDENCE_RELATIONS, "relation_type"
        )
        require_non_empty_string(self.rationale, "rationale")


@dataclass(frozen=True, slots=True)
class FindingRelation:
    relation_id: str
    source_finding_ref: LinguisticFindingRef
    target_finding_ref: LinguisticFindingRef
    relation_type: str
    rationale: str

    def __post_init__(self) -> None:
        require_non_empty_string(self.relation_id, "relation_id")
        if not isinstance(self.source_finding_ref, LinguisticFindingRef):
            raise ValueError("source_finding_ref must be a LinguisticFindingRef")
        if not isinstance(self.target_finding_ref, LinguisticFindingRef):
            raise ValueError("target_finding_ref must be a LinguisticFindingRef")
        if self.source_finding_ref == self.target_finding_ref:
            raise ValueError("FindingRelation cannot connect a Finding revision to itself")
        require_enum_string(self.relation_type, FINDING_RELATIONS, "relation_type")
        require_non_empty_string(self.rationale, "rationale")


@dataclass(frozen=True, slots=True)
class LinguisticFinding:
    finding_id: str
    revision: int
    finding_type: str
    statement: str
    scope: ResearchScope
    request_ref: ResearchRequestRef
    analysis_run_refs: tuple[AnalysisRunRef, ...]
    evidence_relations: tuple[FindingEvidenceRelation, ...]
    epistemic_status: str
    review_status: str = "NOT_REVIEWED"
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    counterexample_refs: tuple[EvidenceReferenceRef, ...] = ()
    reviewer_id: str | None = None
    research_authorization_ref: str | None = None

    def __post_init__(self) -> None:
        require_non_empty_string(self.finding_id, "finding_id")
        require_positive_int(self.revision, "revision")
        for field in ("finding_type", "statement"):
            require_non_empty_string(getattr(self, field), field)
        if not isinstance(self.scope, ResearchScope):
            raise ValueError("scope must be a ResearchScope")
        if not isinstance(self.request_ref, ResearchRequestRef):
            raise ValueError("request_ref must be a ResearchRequestRef")
        require_tuple(self.analysis_run_refs, "analysis_run_refs")
        if not self.analysis_run_refs or any(
            not isinstance(ref, AnalysisRunRef) for ref in self.analysis_run_refs
        ):
            raise ValueError("Finding requires one or more AnalysisRunRef values")
        require_distinct_refs(
            self.analysis_run_refs, "analysis_run_refs",
            lambda ref: (ref.run_id, ref.revision),
        )
        require_tuple(self.evidence_relations, "evidence_relations")
        if not self.evidence_relations or any(
            not isinstance(item, FindingEvidenceRelation) for item in self.evidence_relations
        ):
            raise ValueError("Finding requires one or more FindingEvidenceRelation values")
        if any(
            item.finding_ref != LinguisticFindingRef(self.finding_id, self.revision)
            for item in self.evidence_relations
        ):
            raise ValueError("each Evidence relation must reference this exact Finding revision")
        require_distinct_refs(
            self.evidence_relations, "evidence_relations",
            lambda item: (item.relation_id,),
        )
        require_enum_string(self.epistemic_status, EPISTEMIC_STATUSES, "epistemic_status")
        require_enum_string(self.review_status, REVIEW_STATUSES, "review_status")
        require_string_tuple(self.conditions, "conditions")
        require_string_tuple(self.limitations, "limitations")
        require_tuple(self.counterexample_refs, "counterexample_refs")
        if any(not isinstance(ref, EvidenceReferenceRef) for ref in self.counterexample_refs):
            raise ValueError("counterexample_refs must contain EvidenceReferenceRef values")
        require_distinct_refs(
            self.counterexample_refs, "counterexample_refs",
            lambda ref: (ref.evidence_ref_id, ref.revision),
        )
        counterexample_keys = {
            (item.evidence_ref.evidence_ref_id, item.evidence_ref.revision)
            for item in self.evidence_relations
            if item.relation_type in {"COUNTEREXAMPLE", "REFUTES"}
        }
        if any((ref.evidence_ref_id, ref.revision) not in counterexample_keys
               for ref in self.counterexample_refs):
            raise ValueError("counterexample_refs require COUNTEREXAMPLE or REFUTES relations")
        require_optional_string(self.reviewer_id, "reviewer_id")
        require_optional_string(self.research_authorization_ref, "research_authorization_ref")
        if self.review_status == "HUMAN_REVIEWED" and self.reviewer_id is None:
            raise ValueError("HUMAN_REVIEWED Finding requires reviewer_id")
        if self.review_status != "HUMAN_REVIEWED" and self.reviewer_id is not None:
            raise ValueError("reviewer_id is only valid for HUMAN_REVIEWED status")
        if self.review_status == "AI_REVIEWED_RESEARCH_ONLY":
            if self.research_authorization_ref is None:
                raise ValueError("AI_REVIEWED_RESEARCH_ONLY requires research_authorization_ref")
        elif self.research_authorization_ref is not None:
            raise ValueError("research_authorization_ref is only valid for Research-only AI review")
