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
from .dependency import (
    DependencyImpactItem,
    DependencyImpactReport,
    DependencyNode,
    DependencyNodeRef,
    DependencySnapshot,
    analyze_dependency_impact,
    build_dependency_snapshot,
)
from .mrmp_adapter import (
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
    build_mrmp_evidence_references,
)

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
    "MRMPDialogueRecord",
    "MRMPInterlocutorRecord",
    "MRMPLicenseEvidence",
    "MRMPSourceBundle",
    "build_mrmp_evidence_references",
    "DependencyNodeRef",
    "DependencyNode",
    "DependencySnapshot",
    "DependencyImpactItem",
    "DependencyImpactReport",
    "build_dependency_snapshot",
    "analyze_dependency_impact",
]
