"""Linguistic Research Core v0.1: source-neutral immutable domain contracts."""

from .models import (
    CONTRACT_VERSION,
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
)
from .validation import canonical_json_object, validate_research_graph

__all__ = [
    "CONTRACT_VERSION",
    "ResearchScope",
    "EvidenceReference",
    "EvidenceReferenceRef",
    "ResearchRequestRef",
    "AnalysisRunRef",
    "LinguisticFindingRef",
    "LinguisticResearchRequest",
    "LinguisticAnalysisRun",
    "FindingEvidenceRelation",
    "FindingRelation",
    "LinguisticFinding",
    "canonical_json_object",
    "validate_research_graph",
]
