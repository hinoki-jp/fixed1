"""Language Evaluation public API.

C1 contracts remain supported. C2.1 evidence/decision contracts are additive
and are not yet wired into the C1 evaluation engine or Hybrid v1 policy.
"""
from src.game.language_evaluation.accepted_answer_matcher import AcceptedAnswerMatch, AcceptedAnswerMatcher
from src.game.language_evaluation.evaluation_contract import EvaluationContractError, EvaluationInput
from src.game.language_evaluation.evaluation_engine import LanguageEvaluationEngine, LanguageEvaluationError
from src.game.language_evaluation.hybrid_evaluation_policy import (
    EvaluationEvidence,
    EvaluationPolicy,
    HybridEvaluationPolicy,
    PolicyDecision,
)
from src.game.language_evaluation.evaluation_models import (
    DIMENSION_ORDER,
    DimensionResult,
    EvaluationResult,
    EvaluationStatus,
    MatchType,
    NormalizedParticleAssignment,
)
from src.game.language_evaluation.evidence_contracts import (
    DecisionReasonCode,
    DecisionStatus,
    DimensionDecision,
    EvaluationDecision,
    EvidenceCollection,
    EvidenceContractError,
    EvidenceProvenance,
    EvidenceStatus,
    MatchMethod,
    EvidenceRecord,
    EvidenceType,
    ReviewStatus,
)

__all__ = [
    "AcceptedAnswerMatch", "AcceptedAnswerMatcher", "EvaluationContractError", "EvaluationInput",
    "LanguageEvaluationEngine", "LanguageEvaluationError", "DIMENSION_ORDER", "DimensionResult",
    "EvaluationResult", "EvaluationStatus", "MatchType", "NormalizedParticleAssignment",
    "EvaluationEvidence", "EvaluationPolicy", "HybridEvaluationPolicy", "PolicyDecision",
    "DecisionReasonCode", "DecisionStatus", "DimensionDecision", "EvaluationDecision",
    "EvidenceCollection", "EvidenceContractError", "EvidenceProvenance", "EvidenceRecord",
    "EvidenceType", "ReviewStatus", "EvidenceStatus", "MatchMethod",
]
