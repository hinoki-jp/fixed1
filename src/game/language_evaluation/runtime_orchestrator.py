"""S5.3 dependency-injected orchestration for the C2 language evaluation path.

This module composes existing immutable C2 contracts. It does not connect to
GameSession/UI, load a production dataset, or infer linguistic judgments.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Protocol, runtime_checkable

from src.game.language_evaluation.c2_contracts import (
    ConstructionState,
    EvidenceBundle,
    SourceTrust,
    StructuralOutcome,
    SubmissionSnapshot,
    S5ContractError,
)
from src.game.language_evaluation.decision_validator import (
    DecisionValidationError,
    DecisionValidator,
)
from src.game.language_evaluation.evidence_contracts import EvidenceCollection
from src.game.language_evaluation.evaluation_policy import (
    DeterministicEvidencePolicy,
    EvaluationPolicy,
    PolicyEvaluationResult,
    _policy_version_for_source_types,
)
from src.game.language_evaluation.submission_matcher import (
    ExactStructuralMatcher,
    MatchResult,
)


RUNTIME_CONTRACT_VERSION = "language-evaluation-runtime-v1"
VALIDATOR_VERSION = "decision-validator-v1"
SERIALIZER_VERSION = "canonical-json-result-v1"
NO_EVIDENCE_BUNDLE_VERSION = "no-evidence-v1"

# No production source type has been approved for this runtime slice.
# Additions require a separately reviewed source/provenance decision.
PRODUCTION_EVIDENCE_SOURCE_TYPES = frozenset()


class RuntimeOrchestrationError(ValueError):
    """Raised when runtime dependencies or orchestration contracts are invalid."""


class RuntimeEvidencePath(str, Enum):
    NOT_EVALUABLE = "NOT_EVALUABLE"
    TEST_ONLY_ISOLATED = "TEST_ONLY_ISOLATED"
    PROVIDER = "PROVIDER"


@dataclass(frozen=True)
class ProductionEvidenceConfig:
    """Explicit production trust configuration; empty and fail-closed by default."""

    allowed_source_types: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.allowed_source_types, (str, bytes)):
            raise RuntimeOrchestrationError("allowed_source_types must be a sequence, not text")
        try:
            values = tuple(self.allowed_source_types)
        except TypeError as exc:
            raise RuntimeOrchestrationError("allowed_source_types must be a sequence") from exc
        if any(not isinstance(item, str) or not item.strip() for item in values):
            raise RuntimeOrchestrationError("allowed_source_types must contain non-empty strings")
        if len(values) != len(set(values)):
            raise RuntimeOrchestrationError("allowed_source_types must be unique")
        unapproved = set(values) - PRODUCTION_EVIDENCE_SOURCE_TYPES
        if unapproved:
            raise RuntimeOrchestrationError(
                "production evidence source types are not approved: "
                + ", ".join(sorted(unapproved))
            )
        object.__setattr__(self, "allowed_source_types", tuple(sorted(values)))

    @property
    def policy_version(self) -> str:
        return _policy_version_for_source_types(self.allowed_source_types)


@runtime_checkable
class EvidenceProvider(Protocol):
    """Returns one atomic, version-consistent EvidenceBundle for a snapshot."""

    @property
    def version(self) -> str: ...

    def load_bundle(self, snapshot: SubmissionSnapshot) -> EvidenceBundle: ...


@runtime_checkable
class ResultSerializer(Protocol):
    """Serializes an immutable runtime result deterministically."""

    @property
    def version(self) -> str: ...

    def serialize(self, execution: "RuntimeExecution") -> str: ...


@dataclass(frozen=True)
class RuntimeExecution:
    snapshot_digest: str
    evaluation: PolicyEvaluationResult
    evidence_path: RuntimeEvidencePath
    evidence_bundle_id: str | None
    evidence_bundle_digest: str | None
    evidence_dataset_version: str | None
    matcher_result: MatchResult | None
    provider_version: str | None
    validator_version: str = VALIDATOR_VERSION
    serializer_version: str = SERIALIZER_VERSION
    runtime_contract_version: str = RUNTIME_CONTRACT_VERSION

    def __post_init__(self) -> None:
        if not isinstance(self.snapshot_digest, str) or not self.snapshot_digest.strip():
            raise RuntimeOrchestrationError("snapshot_digest must be non-empty text")
        if not isinstance(self.evaluation, PolicyEvaluationResult):
            raise RuntimeOrchestrationError("evaluation must be a PolicyEvaluationResult")
        object.__setattr__(self, "evidence_path", RuntimeEvidencePath(self.evidence_path))
        bundle_fields = (
            self.evidence_bundle_id,
            self.evidence_bundle_digest,
            self.evidence_dataset_version,
        )
        if any(value is None for value in bundle_fields) and not all(value is None for value in bundle_fields):
            raise RuntimeOrchestrationError("Evidence Bundle metadata must be present together")
        if self.matcher_result is not None and not isinstance(self.matcher_result, MatchResult):
            raise RuntimeOrchestrationError("matcher_result must be a MatchResult or None")
        if self.matcher_result is None and self.evidence_bundle_id is not None:
            raise RuntimeOrchestrationError("Evidence Bundle metadata requires a MatchResult")
        if self.matcher_result is not None and self.evidence_bundle_id is None:
            raise RuntimeOrchestrationError("MatchResult requires Evidence Bundle metadata")
        if self.evidence_path in {
            RuntimeEvidencePath.PROVIDER, RuntimeEvidencePath.TEST_ONLY_ISOLATED
        } and (self.matcher_result is None or self.evidence_bundle_id is None):
            raise RuntimeOrchestrationError("evaluable execution requires MatchResult and Evidence Bundle metadata")
        decision = self.evaluation.decision
        trace = self.evaluation.trace
        if decision.snapshot_digest != self.snapshot_digest or trace.snapshot_digest != self.snapshot_digest:
            raise RuntimeOrchestrationError("runtime result is not bound to its exact snapshot digest")
        if self.evidence_path is RuntimeEvidencePath.NOT_EVALUABLE:
            if self.matcher_result is not None or self.evidence_bundle_id is not None or self.provider_version is not None:
                raise RuntimeOrchestrationError("non-evaluable execution cannot load Evidence or a provider")
            if decision.evidence_bundle_id is not None or trace.evidence_bundle_id is not None:
                raise RuntimeOrchestrationError("non-evaluable decision cannot reference an Evidence Bundle")
            if any(item.status.value != "not_evaluated" for item in decision.dimensions.values()):
                raise RuntimeOrchestrationError("non-evaluable execution requires four NOT_EVALUATED decisions")
        elif self.evidence_path is RuntimeEvidencePath.TEST_ONLY_ISOLATED:
            if self.provider_version is not None:
                raise RuntimeOrchestrationError("test-only execution cannot identify or invoke a production provider")
            if self.matcher_result is None or self.matcher_result.source_trust not in {
                SourceTrust.TEST_ONLY_UNVERIFIED, SourceTrust.SYNTHETIC_POLICY_TEST
            }:
                raise RuntimeOrchestrationError("isolated test-only path requires a test-only MatchResult")
            if any(
                item.status.value != "unverified" or item.evidence_ids or item.feedback_ids
                for item in decision.dimensions.values()
            ):
                raise RuntimeOrchestrationError("test-only execution cannot contain a quality or unevaluated decision")
        else:
            if not isinstance(self.provider_version, str) or not self.provider_version.strip():
                raise RuntimeOrchestrationError("provider execution requires a provider version")
            if self.matcher_result is not None and self.matcher_result.source_trust in {
                SourceTrust.TEST_ONLY_UNVERIFIED, SourceTrust.SYNTHETIC_POLICY_TEST
            }:
                raise RuntimeOrchestrationError("test-only trust cannot be represented as a production provider execution")
        if self.matcher_result is not None:
            if (
                self.matcher_result.snapshot_digest != self.snapshot_digest
                or self.matcher_result.evidence_bundle_id != self.evidence_bundle_id
                or self.matcher_result.evidence_bundle_digest != self.evidence_bundle_digest
                or decision.evidence_bundle_id != self.evidence_bundle_id
                or decision.evidence_bundle_digest != self.evidence_bundle_digest
                or trace.evidence_bundle_id != self.evidence_bundle_id
                or trace.evidence_bundle_digest != self.evidence_bundle_digest
                or decision.evidence_dataset_version != self.evidence_dataset_version
                or decision.matcher_version != self.matcher_result.matcher_version
            ):
                raise RuntimeOrchestrationError("runtime result Evidence/Matcher provenance is inconsistent")
        for field in ("validator_version", "serializer_version", "runtime_contract_version"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise RuntimeOrchestrationError(f"{field} must be non-empty text")

    def to_dict(self) -> dict:
        return {
            "runtime_contract_version": self.runtime_contract_version,
            "validator_version": self.validator_version,
            "serializer_version": self.serializer_version,
            "snapshot_digest": self.snapshot_digest,
            "evidence_path": self.evidence_path.value,
            "provider_version": self.provider_version,
            "evidence_bundle": None if self.evidence_bundle_id is None else {
                "bundle_id": self.evidence_bundle_id,
                "bundle_digest": self.evidence_bundle_digest,
                "dataset_version": self.evidence_dataset_version,
            },
            "matcher_result": None if self.matcher_result is None else self.matcher_result.to_dict(),
            "evaluation": self.evaluation.to_dict(),
        }

    @property
    def digest(self) -> str:
        payload = json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class CanonicalJSONResultSerializer:
    """Stable JSON serialization; no timestamps, random IDs, or mutable session data."""

    version = SERIALIZER_VERSION

    def serialize(self, execution: RuntimeExecution) -> str:
        if not isinstance(execution, RuntimeExecution):
            raise TypeError("execution must be a RuntimeExecution")
        return json.dumps(
            execution.to_dict(),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )


class RuntimeOrchestrator:
    """Compose Snapshot -> Provider -> Matcher -> Policy -> Validator -> Serializer."""

    def __init__(
        self,
        evidence_provider: EvidenceProvider,
        *,
        config: ProductionEvidenceConfig | None = None,
        matcher: ExactStructuralMatcher | None = None,
        policy: EvaluationPolicy | None = None,
        validator: DecisionValidator | None = None,
        serializer: ResultSerializer | None = None,
    ) -> None:
        if not callable(getattr(evidence_provider, "load_bundle", None)):
            raise RuntimeOrchestrationError("evidence_provider must implement load_bundle(snapshot)")
        self.config = config or ProductionEvidenceConfig()
        if not isinstance(self.config, ProductionEvidenceConfig):
            raise RuntimeOrchestrationError("config must be ProductionEvidenceConfig")
        self.evidence_provider = evidence_provider
        self.matcher = matcher or ExactStructuralMatcher()
        self.policy = policy or DeterministicEvidencePolicy(
            allowed_source_types=self.config.allowed_source_types
        )
        self.validator = validator or DecisionValidator(
            allowed_source_types=self.config.allowed_source_types
        )
        self.serializer = serializer or CanonicalJSONResultSerializer()
        if not isinstance(getattr(self.matcher, "version", None), str) or not self.matcher.version:
            raise RuntimeOrchestrationError("matcher must expose a non-empty version")
        if not callable(getattr(self.matcher, "match", None)):
            raise RuntimeOrchestrationError("matcher must implement match(snapshot, bundle)")
        if not isinstance(getattr(self.policy, "version", None), str):
            raise RuntimeOrchestrationError("policy must expose a version")
        if not callable(getattr(self.policy, "evaluate", None)):
            raise RuntimeOrchestrationError("policy must implement evaluate(snapshot, match_result, bundle)")
        if self.policy.version != self.config.policy_version:
            raise RuntimeOrchestrationError("policy version differs from production source configuration")
        if not isinstance(self.validator, DecisionValidator):
            raise RuntimeOrchestrationError("runtime requires the independent S5.2 DecisionValidator or a strict subclass")
        if self.validator._allowed_source_types != frozenset(self.config.allowed_source_types):
            raise RuntimeOrchestrationError("DecisionValidator source allowlist differs from ProductionEvidenceConfig")
        if self.validator._allowed_source_types != frozenset(self.config.allowed_source_types):
            raise RuntimeOrchestrationError("DecisionValidator source allowlist differs from ProductionEvidenceConfig")
        if not isinstance(getattr(self.serializer, "version", None), str) or not self.serializer.version.strip():
            raise RuntimeOrchestrationError("serializer must expose a non-empty version")
        if not callable(getattr(self.serializer, "serialize", None)):
            raise RuntimeOrchestrationError("serializer must implement serialize(execution)")

    @staticmethod
    def _is_language_evaluable(snapshot: SubmissionSnapshot) -> bool:
        return (
            snapshot.construction.state is ConstructionState.COMPLETE
            and snapshot.construction.structural_outcome is StructuralOutcome.VALID
        )

    def evaluate(self, snapshot: SubmissionSnapshot) -> RuntimeExecution:
        if not isinstance(snapshot, SubmissionSnapshot):
            raise TypeError("snapshot must be a SubmissionSnapshot")

        if not self._is_language_evaluable(snapshot):
            evaluation = self.policy.evaluate(snapshot)
            self.validator.validate(evaluation, snapshot)
            return RuntimeExecution(
                snapshot.digest, evaluation, RuntimeEvidencePath.NOT_EVALUABLE,
                None, None, None, None, None,
                validator_version=VALIDATOR_VERSION,
                serializer_version=self.serializer.version,
            )

        if snapshot.source_trust in {
            SourceTrust.TEST_ONLY_UNVERIFIED,
            SourceTrust.SYNTHETIC_POLICY_TEST,
        }:
            # Do not call the configured provider for test-only source data.
            # An empty, deterministic bundle preserves the S5.0 COMPLETE/VALID
            # decision envelope without promoting pilot/test records.
            bundle = EvidenceBundle(
                bundle_id=f"isolated-no-evidence-{snapshot.digest[:16]}",
                bundle_version=NO_EVIDENCE_BUNDLE_VERSION,
                scenario_id=snapshot.scenario_id,
                matcher_version=self.matcher.version,
                evidence_collection=EvidenceCollection(
                    snapshot.scenario_id, NO_EVIDENCE_BUNDLE_VERSION, ()
                ),
                match_specs=(),
            )
            evidence_path = RuntimeEvidencePath.TEST_ONLY_ISOLATED
            provider_version = None
        else:
            provider_version = getattr(self.evidence_provider, "version", None)
            if not isinstance(provider_version, str) or not provider_version.strip():
                raise RuntimeOrchestrationError("EvidenceProvider must expose a non-empty version")
            bundle = self.evidence_provider.load_bundle(snapshot)
            if not isinstance(bundle, EvidenceBundle):
                raise RuntimeOrchestrationError("EvidenceProvider must return one validated EvidenceBundle")
            if bundle.scenario_id != snapshot.scenario_id:
                raise RuntimeOrchestrationError("EvidenceProvider returned a bundle for another scenario")
            evidence_path = RuntimeEvidencePath.PROVIDER

        try:
            match_result = self.matcher.match(snapshot, bundle)
        except S5ContractError:
            raise
        evaluation = self.policy.evaluate(snapshot, match_result, bundle)
        # Policy performs its own validation; this is the independent runtime gate.
        self.validator.validate(evaluation, snapshot, match_result, bundle)
        return RuntimeExecution(
            snapshot_digest=snapshot.digest,
            evaluation=evaluation,
            evidence_path=evidence_path,
            evidence_bundle_id=bundle.bundle_id,
            evidence_bundle_digest=bundle.digest,
            evidence_dataset_version=bundle.bundle_version,
            matcher_result=match_result,
            provider_version=provider_version,
            validator_version=VALIDATOR_VERSION,
            serializer_version=self.serializer.version,
        )

    def serialize(self, execution: RuntimeExecution) -> str:
        return self.serializer.serialize(execution)

    def evaluate_and_serialize(self, snapshot: SubmissionSnapshot) -> str:
        return self.serialize(self.evaluate(snapshot))
