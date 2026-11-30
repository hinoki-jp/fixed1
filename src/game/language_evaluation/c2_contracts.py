"""Additive S5.0 C2.2 contracts; no matching or policy execution lives here."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from types import MappingProxyType
from typing import Mapping

from src.game.language_evaluation.evidence_contracts import (
    DecisionStatus,
    EvidenceCollection,
    EvidenceRecord,
    MatchMethod,
)


class S5ContractError(ValueError):
    """Raised when an S5.0 value violates its versioned contract."""


class ConstructionState(str, Enum):
    EMPTY = "EMPTY"
    BUILDING = "BUILDING"
    PARTIAL = "PARTIAL"
    COMPLETE = "COMPLETE"
    INVALID_STRUCTURE = "INVALID_STRUCTURE"


class StructuralOutcome(str, Enum):
    NOT_EVALUATED = "NOT_EVALUATED"
    VALID = "VALID"
    INVALID = "INVALID"


class SourceTrust(str, Enum):
    LIVE_SUBMISSION = "LIVE_SUBMISSION"
    TEST_ONLY_UNVERIFIED = "TEST_ONLY_UNVERIFIED"
    SYNTHETIC_POLICY_TEST = "SYNTHETIC_POLICY_TEST"


class TileMode(str, Enum):
    ATTACHED = "ATTACHED"
    SEPARATE = "SEPARATE"


class TokenKind(str, Enum):
    LEXICAL = "LEXICAL"
    PARTICLE = "PARTICLE"


class ProfileCompleteness(str, Enum):
    COMPLETE = "COMPLETE"
    INCOMPLETE = "INCOMPLETE"
    NOT_DEFINED = "NOT_DEFINED"


class FixtureOrigin(str, Enum):
    S4_PILOT_TEST_ONLY = "S4_PILOT_TEST_ONLY"
    SYNTHETIC_POLICY_TEST = "SYNTHETIC_POLICY_TEST"


class DecisionReasonCodeV2(str, Enum):
    EVIDENCE_SUPPORTED = "EVIDENCE_SUPPORTED"
    EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"
    EVIDENCE_CONFLICT = "EVIDENCE_CONFLICT"
    EVIDENCE_UNVERIFIED = "EVIDENCE_UNVERIFIED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    SUBMISSION_INCOMPLETE = "SUBMISSION_INCOMPLETE"
    STRUCTURE_NOT_VALIDATED = "STRUCTURE_NOT_VALIDATED"
    STRUCTURE_INVALID = "STRUCTURE_INVALID"
    NO_APPLICABLE_EVIDENCE = "NO_APPLICABLE_EVIDENCE"
    CONTEXT_SCOPE_INCOMPLETE = "CONTEXT_SCOPE_INCOMPLETE"


_DIMENSION_ORDER = ("grammar", "naturalness", "context", "meaning")
_QUALITY_STATUSES = {
    DecisionStatus.GOOD,
    DecisionStatus.ACCEPTABLE,
    DecisionStatus.NEEDS_IMPROVEMENT,
}


def _required_text(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise S5ContractError(f"{field} must be non-empty text")


def _enum_value(value: object, enum_type: type[Enum], field: str):
    try:
        return enum_type(value)
    except (TypeError, ValueError) as exc:
        raise S5ContractError(f"invalid {field}: {value!r}") from exc


def _tuple_of(value: object, item_type: type, field: str) -> tuple:
    if isinstance(value, (str, bytes)):
        raise S5ContractError(f"{field} must be a sequence")
    try:
        result = tuple(value)
    except TypeError as exc:
        raise S5ContractError(f"{field} must be a sequence") from exc
    if any(not isinstance(item, item_type) for item in result):
        raise S5ContractError(f"{field} contains an invalid item type")
    return result


def _canonical_digest(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ConstructionAssessment:
    state: ConstructionState
    structural_outcome: StructuralOutcome
    issue_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "state", _enum_value(self.state, ConstructionState, "construction state"))
        object.__setattr__(
            self, "structural_outcome",
            _enum_value(self.structural_outcome, StructuralOutcome, "structural outcome"),
        )
        codes = tuple(self.issue_codes)
        if any(not isinstance(code, str) or not code.strip() for code in codes):
            raise S5ContractError("issue_codes must contain non-empty strings")
        if len(codes) != len(set(codes)):
            raise S5ContractError("issue_codes must be unique")
        object.__setattr__(self, "issue_codes", tuple(sorted(codes)))

        if self.state is ConstructionState.INVALID_STRUCTURE:
            if self.structural_outcome is not StructuralOutcome.INVALID or not codes:
                raise S5ContractError("INVALID_STRUCTURE requires INVALID outcome and issue codes")
        elif self.state is ConstructionState.COMPLETE:
            if self.structural_outcome not in {
                StructuralOutcome.NOT_EVALUATED, StructuralOutcome.VALID
            } or codes:
                raise S5ContractError("COMPLETE requires NOT_EVALUATED or VALID outcome and no issue codes")
        else:
            if self.structural_outcome is not StructuralOutcome.NOT_EVALUATED or codes:
                raise S5ContractError("incomplete construction requires NOT_EVALUATED and no issue codes")

    def to_dict(self) -> dict:
        return {
            "state": self.state.value,
            "structural_outcome": self.structural_outcome.value,
            "issue_codes": list(self.issue_codes),
        }


@dataclass(frozen=True)
class LegacyConstructionMapping:
    assessment: ConstructionAssessment
    source_state_code: str
    source_dataset_version: str
    source_structural_validation_status: str
    source_trust: SourceTrust

    def __post_init__(self) -> None:
        if not isinstance(self.assessment, ConstructionAssessment):
            raise S5ContractError("assessment must be a ConstructionAssessment")
        _required_text(self.source_state_code, "source_state_code")
        _required_text(self.source_dataset_version, "source_dataset_version")
        _required_text(self.source_structural_validation_status, "source_structural_validation_status")
        object.__setattr__(self, "source_trust", _enum_value(
            self.source_trust, SourceTrust, "source trust"
        ))
        if self.source_trust is not SourceTrust.TEST_ONLY_UNVERIFIED:
            raise S5ContractError("legacy corpus mappings must remain TEST_ONLY_UNVERIFIED")


def map_legacy_construction_state(
    source_state: str,
    dataset_version: str,
    structural_validation_status: str,
) -> LegacyConstructionMapping:
    """Split legacy S2 construction labels from source trust and structural-validation state."""
    _required_text(dataset_version, "dataset_version")
    _required_text(structural_validation_status, "structural_validation_status")
    if structural_validation_status != "fixture_declared_not_runtime_validated":
        raise S5ContractError("S2 pilot adapter requires the declared-not-runtime-validated source marker")
    mapping = {
        "COMPLETE": ConstructionAssessment(ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED),
        "INCOMPLETE": ConstructionAssessment(ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED),
        "COMPLETE_UNVERIFIED": ConstructionAssessment(ConstructionState.COMPLETE, StructuralOutcome.NOT_EVALUATED),
    }
    if source_state not in mapping:
        raise S5ContractError(f"unsupported legacy construction state: {source_state!r}")
    return LegacyConstructionMapping(
        mapping[source_state], source_state, dataset_version,
        structural_validation_status, SourceTrust.TEST_ONLY_UNVERIFIED
    )


@dataclass(frozen=True)
class TokenOccurrence:
    occurrence_id: str
    sequence_index: int
    text: str
    lexical_key: str
    kind: TokenKind

    def __post_init__(self) -> None:
        _required_text(self.occurrence_id, "occurrence_id")
        if type(self.sequence_index) is not int or self.sequence_index < 0:
            raise S5ContractError("sequence_index must be a non-negative integer")
        _required_text(self.text, "token text")
        _required_text(self.lexical_key, "lexical_key")
        object.__setattr__(self, "kind", _enum_value(self.kind, TokenKind, "token kind"))


@dataclass(frozen=True)
class ParticleHostAssignment:
    slot_id: str
    particle_occurrence_id: str
    particle: str
    host_occurrence_id: str

    def __post_init__(self) -> None:
        for field in ("slot_id", "particle_occurrence_id", "particle", "host_occurrence_id"):
            _required_text(getattr(self, field), field)


@dataclass(frozen=True)
class PunctuationMark:
    punctuation_id: str
    boundary_index: int
    ordinal: int
    mark: str

    def __post_init__(self) -> None:
        _required_text(self.punctuation_id, "punctuation_id")
        _required_text(self.mark, "punctuation mark")
        if type(self.boundary_index) is not int or self.boundary_index < 0:
            raise S5ContractError("boundary_index must be a non-negative integer")
        if type(self.ordinal) is not int or self.ordinal < 0:
            raise S5ContractError("punctuation ordinal must be a non-negative integer")


@dataclass(frozen=True)
class OccurrenceSignature:
    sequence_index: int
    kind: str
    text: str
    lexical_key: str

    def __post_init__(self) -> None:
        if type(self.sequence_index) is not int or self.sequence_index < 0:
            raise S5ContractError("signature sequence_index must be non-negative")
        _required_text(self.kind, "signature token kind")
        _required_text(self.text, "signature token text")
        _required_text(self.lexical_key, "signature lexical_key")

    def to_dict(self) -> dict:
        return {
            "sequence_index": self.sequence_index,
            "kind": self.kind,
            "text": self.text,
            "lexical_key": self.lexical_key,
        }


@dataclass(frozen=True)
class ParticleSignature:
    slot_id: str
    particle_index: int
    particle: str
    host_index: int

    def __post_init__(self) -> None:
        _required_text(self.slot_id, "signature slot_id")
        _required_text(self.particle, "signature particle")
        if type(self.particle_index) is not int or self.particle_index < 0:
            raise S5ContractError("signature particle_index must be non-negative")
        if type(self.host_index) is not int or self.host_index < 0:
            raise S5ContractError("signature host_index must be non-negative")

    def to_dict(self) -> dict:
        return {
            "slot_id": self.slot_id,
            "particle_index": self.particle_index,
            "particle": self.particle,
            "host_index": self.host_index,
        }


@dataclass(frozen=True)
class PunctuationSignature:
    boundary_index: int
    ordinal: int
    mark: str

    def __post_init__(self) -> None:
        if type(self.boundary_index) is not int or self.boundary_index < 0:
            raise S5ContractError("signature punctuation boundary must be non-negative")
        if type(self.ordinal) is not int or self.ordinal < 0:
            raise S5ContractError("signature punctuation ordinal must be non-negative")
        _required_text(self.mark, "signature punctuation mark")

    def to_dict(self) -> dict:
        return {
            "boundary_index": self.boundary_index,
            "ordinal": self.ordinal,
            "mark": self.mark,
        }


@dataclass(frozen=True)
class SubmissionSignature:
    occurrences: tuple[OccurrenceSignature, ...]
    particles: tuple[ParticleSignature, ...]
    punctuation: tuple[PunctuationSignature, ...]

    def __post_init__(self) -> None:
        occurrences = _tuple_of(self.occurrences, OccurrenceSignature, "signature occurrences")
        particles = _tuple_of(self.particles, ParticleSignature, "signature particles")
        punctuation = _tuple_of(self.punctuation, PunctuationSignature, "signature punctuation")
        object.__setattr__(self, "occurrences", occurrences)
        object.__setattr__(self, "particles", particles)
        object.__setattr__(self, "punctuation", punctuation)
        if [item.sequence_index for item in occurrences] != list(range(len(occurrences))):
            raise S5ContractError("signature occurrence indices must be contiguous and ordered")
        if any(item.kind not in {kind.value for kind in TokenKind} for item in occurrences):
            raise S5ContractError("signature occurrence has an invalid token kind")
        if any(item.particle_index >= len(occurrences) or item.host_index >= len(occurrences)
               for item in particles):
            raise S5ContractError("signature particle references an unknown occurrence index")
        if len({item.slot_id for item in particles}) != len(particles):
            raise S5ContractError("signature particle slot IDs must be unique")
        if len({item.particle_index for item in particles}) != len(particles):
            raise S5ContractError("signature particle occurrence indices must be unique")
        for item in particles:
            particle_occurrence = occurrences[item.particle_index]
            host_occurrence = occurrences[item.host_index]
            if particle_occurrence.kind != TokenKind.PARTICLE.value or particle_occurrence.text != item.particle:
                raise S5ContractError("signature particle must reference a matching particle occurrence")
            if host_occurrence.kind != TokenKind.LEXICAL.value:
                raise S5ContractError("signature particle host must reference a lexical occurrence")
        particles = tuple(sorted(particles, key=lambda item: (item.particle_index, item.slot_id)))
        punctuation = tuple(sorted(punctuation, key=lambda item: (item.boundary_index, item.ordinal)))
        object.__setattr__(self, "particles", particles)
        object.__setattr__(self, "punctuation", punctuation)
        if any(item.boundary_index > len(occurrences) for item in punctuation):
            raise S5ContractError("signature punctuation boundary exceeds occurrence sequence")

    def to_dict(self) -> dict:
        return {
            "occurrences": [item.to_dict() for item in self.occurrences],
            "particles": [item.to_dict() for item in self.particles],
            "punctuation": [item.to_dict() for item in self.punctuation],
        }


@dataclass(frozen=True)
class SubmissionSnapshot:
    scenario_id: str
    tile_mode: TileMode
    surface_text: str
    construction: ConstructionAssessment
    token_occurrences: tuple[TokenOccurrence, ...]
    particle_assignments: tuple[ParticleHostAssignment, ...] = ()
    punctuation: tuple[PunctuationMark, ...] = ()
    context_id: str | None = None
    intent_id: str | None = None
    context_profile_version: str | None = None
    intent_profile_version: str | None = None
    context_completeness: ProfileCompleteness = ProfileCompleteness.NOT_DEFINED
    intent_completeness: ProfileCompleteness = ProfileCompleteness.NOT_DEFINED
    source_trust: SourceTrust = SourceTrust.LIVE_SUBMISSION
    source_state_code: str | None = None
    source_dataset_version: str | None = None
    source_structural_validation_status: str | None = None
    contract_version: str = "submission-snapshot-v1"

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        if not isinstance(self.surface_text, str):
            raise S5ContractError("surface_text must be text")
        object.__setattr__(self, "tile_mode", _enum_value(self.tile_mode, TileMode, "tile mode"))
        if not isinstance(self.construction, ConstructionAssessment):
            raise S5ContractError("construction must be a ConstructionAssessment")
        for name, enum_type in (
            ("context_completeness", ProfileCompleteness),
            ("intent_completeness", ProfileCompleteness),
            ("source_trust", SourceTrust),
        ):
            object.__setattr__(self, name, _enum_value(getattr(self, name), enum_type, name))
        for name in ("context_id", "intent_id", "context_profile_version", "intent_profile_version"):
            value = getattr(self, name)
            if value is not None:
                _required_text(value, name)
        if self.context_completeness is ProfileCompleteness.COMPLETE:
            if not self.context_id or not self.context_profile_version:
                raise S5ContractError("complete context profile requires ID and version")
        if self.intent_completeness is ProfileCompleteness.COMPLETE:
            if not self.intent_id or not self.intent_profile_version:
                raise S5ContractError("complete intent profile requires ID and version")
        if self.source_trust is SourceTrust.TEST_ONLY_UNVERIFIED:
            _required_text(self.source_state_code, "source_state_code")
            _required_text(self.source_dataset_version, "source_dataset_version")
            _required_text(
                self.source_structural_validation_status, "source_structural_validation_status"
            )
        else:
            if self.source_state_code is not None:
                _required_text(self.source_state_code, "source_state_code")
            if self.source_dataset_version is not None:
                _required_text(self.source_dataset_version, "source_dataset_version")
            if self.source_structural_validation_status is not None:
                _required_text(
                    self.source_structural_validation_status, "source_structural_validation_status"
                )
        _required_text(self.contract_version, "contract_version")

        occurrences = _tuple_of(self.token_occurrences, TokenOccurrence, "token_occurrences")
        assignments = _tuple_of(self.particle_assignments, ParticleHostAssignment, "particle_assignments")
        punctuation = _tuple_of(self.punctuation, PunctuationMark, "punctuation")
        object.__setattr__(self, "token_occurrences", occurrences)
        object.__setattr__(self, "particle_assignments", assignments)
        assignments = tuple(sorted(assignments, key=lambda item: (item.slot_id, item.particle_occurrence_id)))
        punctuation = tuple(sorted(punctuation, key=lambda item: (item.boundary_index, item.ordinal)))
        object.__setattr__(self, "particle_assignments", assignments)
        object.__setattr__(self, "punctuation", punctuation)

        ids = [item.occurrence_id for item in occurrences]
        if len(ids) != len(set(ids)):
            raise S5ContractError("occurrence_id values must be unique")
        indices = [item.sequence_index for item in occurrences]
        if indices != list(range(len(occurrences))):
            raise S5ContractError("sequence_index values must be contiguous and ordered from zero")
        by_id = {item.occurrence_id: item for item in occurrences}

        slots = [item.slot_id for item in assignments]
        particle_ids = [item.particle_occurrence_id for item in assignments]
        if len(slots) != len(set(slots)) or len(particle_ids) != len(set(particle_ids)):
            raise S5ContractError("particle slots and particle occurrences must be unique")
        for assignment in assignments:
            particle = by_id.get(assignment.particle_occurrence_id)
            host = by_id.get(assignment.host_occurrence_id)
            if particle is None or host is None:
                raise S5ContractError("particle assignment references an unknown occurrence")
            if particle.kind is not TokenKind.PARTICLE or particle.text != assignment.particle:
                raise S5ContractError("particle assignment must reference the matching particle occurrence")
            if host.kind is not TokenKind.LEXICAL:
                raise S5ContractError("particle host must reference a lexical occurrence")

        punctuation_ids = [item.punctuation_id for item in punctuation]
        punctuation_positions = [(item.boundary_index, item.ordinal) for item in punctuation]
        if len(punctuation_ids) != len(set(punctuation_ids)):
            raise S5ContractError("punctuation IDs must be unique")
        if len(punctuation_positions) != len(set(punctuation_positions)):
            raise S5ContractError("punctuation boundary/ordinal pairs must be unique")
        if any(item.boundary_index > len(occurrences) for item in punctuation):
            raise S5ContractError("punctuation boundary exceeds occurrence sequence")

    def logical_signature(self, punctuation_sensitive: bool = False) -> SubmissionSignature:
        by_id = {item.occurrence_id: item for item in self.token_occurrences}
        index_by_id = {item.occurrence_id: item.sequence_index for item in self.token_occurrences}
        occurrences = tuple(
            OccurrenceSignature(item.sequence_index, item.kind.value, item.text, item.lexical_key)
            for item in self.token_occurrences
        )
        particles = tuple(sorted(
            (
                ParticleSignature(
                    item.slot_id,
                    index_by_id[item.particle_occurrence_id],
                    item.particle,
                    index_by_id[item.host_occurrence_id],
                )
                for item in self.particle_assignments
            ),
            key=lambda item: (item.particle_index, item.slot_id),
        ))
        marks = ()
        if punctuation_sensitive:
            marks = tuple(
                PunctuationSignature(item.boundary_index, item.ordinal, item.mark)
                for item in sorted(self.punctuation, key=lambda item: (item.boundary_index, item.ordinal))
            )
        return SubmissionSignature(occurrences, particles, marks)

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "tile_mode": self.tile_mode.value,
            "surface_text": self.surface_text,
            "construction": self.construction.to_dict(),
            "token_occurrences": [
                {
                    "occurrence_id": item.occurrence_id,
                    "sequence_index": item.sequence_index,
                    "text": item.text,
                    "lexical_key": item.lexical_key,
                    "kind": item.kind.value,
                }
                for item in self.token_occurrences
            ],
            "particle_assignments": [
                {
                    "slot_id": item.slot_id,
                    "particle_occurrence_id": item.particle_occurrence_id,
                    "particle": item.particle,
                    "host_occurrence_id": item.host_occurrence_id,
                }
                for item in self.particle_assignments
            ],
            "punctuation": [
                {
                    "punctuation_id": item.punctuation_id,
                    "boundary_index": item.boundary_index,
                    "ordinal": item.ordinal,
                    "mark": item.mark,
                }
                for item in self.punctuation
            ],
            "context_id": self.context_id,
            "intent_id": self.intent_id,
            "context_profile_version": self.context_profile_version,
            "intent_profile_version": self.intent_profile_version,
            "context_completeness": self.context_completeness.value,
            "intent_completeness": self.intent_completeness.value,
            "source_trust": self.source_trust.value,
            "source_state_code": self.source_state_code,
            "source_dataset_version": self.source_dataset_version,
            "source_structural_validation_status": self.source_structural_validation_status,
            "contract_version": self.contract_version,
        }

    @property
    def digest(self) -> str:
        return _canonical_digest(self.to_dict())


def assert_mode_equivalent(
    left: SubmissionSnapshot, right: SubmissionSnapshot, punctuation_sensitive: bool = False
) -> None:
    if left.scenario_id != right.scenario_id:
        raise S5ContractError("mode-equivalent snapshots must share scenario_id")
    if left.tile_mode is right.tile_mode:
        raise S5ContractError("mode-equivalence comparison requires different tile modes")
    if left.construction != right.construction:
        raise S5ContractError("mode-equivalent snapshots must share construction assessment")
    if (
        left.context_id, left.intent_id, left.context_profile_version, left.intent_profile_version,
        left.context_completeness, left.intent_completeness,
    ) != (
        right.context_id, right.intent_id, right.context_profile_version, right.intent_profile_version,
        right.context_completeness, right.intent_completeness,
    ):
        raise S5ContractError("mode-equivalent snapshots must share context/intent scope")
    if left.logical_signature(punctuation_sensitive) != right.logical_signature(punctuation_sensitive):
        raise S5ContractError("ATTACHED/SEPARATE logical signatures differ")


@dataclass(frozen=True)
class EvidenceMatchSpec:
    spec_id: str
    evidence_id: str
    scenario_id: str
    bundle_version: str
    matcher_version: str
    context_id: str
    intent_id: str
    context_profile_version: str
    intent_profile_version: str
    match_method: MatchMethod
    signature: SubmissionSignature
    punctuation_sensitive: bool = False

    def __post_init__(self) -> None:
        for field in (
            "spec_id", "evidence_id", "scenario_id", "bundle_version", "matcher_version",
            "context_id", "intent_id", "context_profile_version", "intent_profile_version",
        ):
            _required_text(getattr(self, field), field)
        object.__setattr__(self, "match_method", _enum_value(
            self.match_method, MatchMethod, "match method"
        ))
        if self.match_method not in {MatchMethod.EXACT_STRUCTURAL, MatchMethod.REVIEWED_ALTERNATIVE}:
            raise S5ContractError("S5 initial matcher supports only EXACT_STRUCTURAL and REVIEWED_ALTERNATIVE")
        if not isinstance(self.signature, SubmissionSignature):
            raise S5ContractError("signature must be a SubmissionSignature")
        if type(self.punctuation_sensitive) is not bool:
            raise S5ContractError("punctuation_sensitive must be boolean")
        if not self.punctuation_sensitive and self.signature.punctuation:
            raise S5ContractError("punctuation-insensitive Match Specification cannot contain punctuation facts")

    def validate_scope(self, snapshot: SubmissionSnapshot) -> None:
        """Validate exact context/intent identity and profile versions without matching tokens."""
        if not isinstance(snapshot, SubmissionSnapshot):
            raise S5ContractError("snapshot must be a SubmissionSnapshot")
        if snapshot.scenario_id != self.scenario_id:
            raise S5ContractError("snapshot scenario differs from Match Specification")
        if (
            snapshot.context_completeness is not ProfileCompleteness.COMPLETE
            or snapshot.intent_completeness is not ProfileCompleteness.COMPLETE
        ):
            raise S5ContractError("context/intent profile is incomplete or undefined")
        if (
            snapshot.context_id != self.context_id
            or snapshot.intent_id != self.intent_id
            or snapshot.context_profile_version != self.context_profile_version
            or snapshot.intent_profile_version != self.intent_profile_version
        ):
            raise S5ContractError("snapshot context/intent profile scope or version differs")

    def to_dict(self) -> dict:
        return {
            "spec_id": self.spec_id,
            "evidence_id": self.evidence_id,
            "scenario_id": self.scenario_id,
            "bundle_version": self.bundle_version,
            "matcher_version": self.matcher_version,
            "context_id": self.context_id,
            "intent_id": self.intent_id,
            "context_profile_version": self.context_profile_version,
            "intent_profile_version": self.intent_profile_version,
            "match_method": self.match_method.value,
            "signature": self.signature.to_dict(),
            "punctuation_sensitive": self.punctuation_sensitive,
        }


@dataclass(frozen=True)
class EvidenceBundle:
    bundle_id: str
    bundle_version: str
    scenario_id: str
    matcher_version: str
    evidence_collection: EvidenceCollection
    match_specs: tuple[EvidenceMatchSpec, ...]

    def __post_init__(self) -> None:
        for field in ("bundle_id", "bundle_version", "scenario_id", "matcher_version"):
            _required_text(getattr(self, field), field)
        if not isinstance(self.evidence_collection, EvidenceCollection):
            raise S5ContractError("evidence_collection must be a C2.1 EvidenceCollection")
        if self.evidence_collection.scenario_id != self.scenario_id:
            raise S5ContractError("bundle and EvidenceCollection scenario_id differ")
        if self.evidence_collection.dataset_version != self.bundle_version:
            raise S5ContractError("EvidenceCollection version differs from bundle version")
        specs = _tuple_of(self.match_specs, EvidenceMatchSpec, "match_specs")
        object.__setattr__(self, "match_specs", specs)
        spec_ids = [item.spec_id for item in specs]
        if len(spec_ids) != len(set(spec_ids)):
            raise S5ContractError("Match Specification IDs must be unique")
        records = {item.evidence_id: item for item in self.evidence_collection.records}
        for spec in specs:
            if spec.scenario_id != self.scenario_id or spec.bundle_version != self.bundle_version:
                raise S5ContractError("Match Specification scenario or bundle version mismatch")
            if spec.matcher_version != self.matcher_version:
                raise S5ContractError("Match Specification matcher version mismatch")
            record = records.get(spec.evidence_id)
            if record is None:
                raise S5ContractError("Match Specification references a missing Evidence ID")
            if record.match_method is not spec.match_method:
                raise S5ContractError("Match Specification method differs from EvidenceRecord")
            if spec.context_id not in record.context_scope or spec.intent_id not in record.intent_scope:
                raise S5ContractError("Match Specification context/intent is not explicitly in Evidence scope")
        for record in self.evidence_collection.records:
            if record.match_method is MatchMethod.REVIEWED_CASE:
                raise S5ContractError("REVIEWED_CASE is deferred and unsupported in the initial S5 matcher")
            if record.match_method in {MatchMethod.EXACT_STRUCTURAL, MatchMethod.REVIEWED_ALTERNATIVE}:
                if not any(spec.evidence_id == record.evidence_id for spec in specs):
                    raise S5ContractError("matchable EvidenceRecord has no Match Specification")

    def to_dict(self) -> dict:
        records = sorted(
            self.evidence_collection.records, key=lambda item: item.evidence_id
        )
        return {
            "bundle_id": self.bundle_id,
            "bundle_version": self.bundle_version,
            "scenario_id": self.scenario_id,
            "matcher_version": self.matcher_version,
            "evidence_collection": EvidenceCollection(
                self.scenario_id, self.bundle_version, tuple(records)
            ).to_dict(),
            "match_specs": [
                item.to_dict() for item in sorted(
                    self.match_specs, key=lambda item: (item.evidence_id, item.spec_id)
                )
            ],
        }

    @property
    def digest(self) -> str:
        return _canonical_digest(self.to_dict())


@dataclass(frozen=True)
class DimensionDecisionV2:
    dimension: str
    status: DecisionStatus
    evidence_ids: tuple[str, ...]
    reason_code: DecisionReasonCodeV2
    explanation: str = ""
    feedback_ids: tuple[str, ...] = ()
    requires_review: bool = False

    def __post_init__(self) -> None:
        if self.dimension not in _DIMENSION_ORDER:
            raise S5ContractError(f"invalid dimension: {self.dimension!r}")
        object.__setattr__(self, "status", _enum_value(self.status, DecisionStatus, "decision status"))
        object.__setattr__(self, "reason_code", _enum_value(
            self.reason_code, DecisionReasonCodeV2, "decision reason code"
        ))
        evidence_ids = tuple(sorted(self.evidence_ids))
        feedback_ids = tuple(sorted(self.feedback_ids))
        for field, values in (("evidence_ids", evidence_ids), ("feedback_ids", feedback_ids)):
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise S5ContractError(f"{field} must contain non-empty strings")
            if len(values) != len(set(values)):
                raise S5ContractError(f"{field} values must be unique")
        object.__setattr__(self, "evidence_ids", evidence_ids)
        object.__setattr__(self, "feedback_ids", feedback_ids)
        if not isinstance(self.explanation, str) or type(self.requires_review) is not bool:
            raise S5ContractError("invalid explanation or requires_review value")
        if self.status in _QUALITY_STATUSES:
            if not evidence_ids or self.reason_code is not DecisionReasonCodeV2.EVIDENCE_SUPPORTED:
                raise S5ContractError("quality decisions require Evidence IDs and EVIDENCE_SUPPORTED")
        elif self.status is DecisionStatus.NOT_EVALUATED:
            if self.reason_code not in {
                DecisionReasonCodeV2.SUBMISSION_INCOMPLETE,
                DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED,
                DecisionReasonCodeV2.STRUCTURE_INVALID,
            } or evidence_ids or feedback_ids:
                raise S5ContractError("NOT_EVALUATED requires an incomplete/invalid reason and no evidence")
        elif self.status is DecisionStatus.UNVERIFIED:
            if evidence_ids or feedback_ids:
                raise S5ContractError("UNVERIFIED cannot cite quality evidence or feedback")
            if self.reason_code is DecisionReasonCodeV2.EVIDENCE_CONFLICT and not self.requires_review:
                raise S5ContractError("EVIDENCE_CONFLICT requires requires_review=true")


@dataclass(frozen=True)
class EvaluationDecisionV2:
    scenario_id: str
    construction: ConstructionAssessment
    dimensions: Mapping[str, DimensionDecisionV2]
    snapshot_digest: str
    evidence_bundle_id: str | None
    evidence_bundle_digest: str | None
    evidence_dataset_version: str | None
    policy_version: str
    matcher_version: str
    contract_version: str = "evaluation-decision-v2"

    def __post_init__(self) -> None:
        _required_text(self.scenario_id, "scenario_id")
        if not isinstance(self.construction, ConstructionAssessment):
            raise S5ContractError("construction must be a ConstructionAssessment")
        _required_text(self.snapshot_digest, "snapshot_digest")
        for field in ("policy_version", "matcher_version", "contract_version"):
            _required_text(getattr(self, field), field)
        bundle_values = (
            self.evidence_bundle_id, self.evidence_bundle_digest, self.evidence_dataset_version
        )
        if any(value is None for value in bundle_values) and not all(value is None for value in bundle_values):
            raise S5ContractError("Evidence Bundle ID, digest, and dataset version must be present together")
        for field, value in zip(
            ("evidence_bundle_id", "evidence_bundle_digest", "evidence_dataset_version"), bundle_values
        ):
            if value is not None:
                _required_text(value, field)
        if not isinstance(self.dimensions, Mapping):
            raise S5ContractError("dimensions must be a mapping")
        copied = dict(self.dimensions)
        if tuple(copied) != _DIMENSION_ORDER:
            raise S5ContractError(f"dimensions must contain exactly {_DIMENSION_ORDER!r} in stable order")
        for name, decision in copied.items():
            if not isinstance(decision, DimensionDecisionV2) or decision.dimension != name:
                raise S5ContractError(f"decision for {name!r} is invalid")

        state = self.construction.state
        if state in {ConstructionState.EMPTY, ConstructionState.BUILDING, ConstructionState.PARTIAL}:
            if any(
                item.status is not DecisionStatus.NOT_EVALUATED
                or item.reason_code is not DecisionReasonCodeV2.SUBMISSION_INCOMPLETE
                for item in copied.values()
            ):
                raise S5ContractError("incomplete construction requires four NOT_EVALUATED/SUBMISSION_INCOMPLETE decisions")
            if self.evidence_bundle_id is not None:
                raise S5ContractError("incomplete construction cannot carry an Evidence Bundle")
        elif state is ConstructionState.INVALID_STRUCTURE:
            if any(
                item.status is not DecisionStatus.NOT_EVALUATED
                or item.reason_code is not DecisionReasonCodeV2.STRUCTURE_INVALID
                for item in copied.values()
            ):
                raise S5ContractError("invalid structure requires four NOT_EVALUATED/STRUCTURE_INVALID decisions")
            if self.evidence_bundle_id is not None:
                raise S5ContractError("invalid structure cannot carry an Evidence Bundle")
        elif self.construction.structural_outcome is StructuralOutcome.NOT_EVALUATED:
            if any(
                item.status is not DecisionStatus.NOT_EVALUATED
                or item.reason_code is not DecisionReasonCodeV2.STRUCTURE_NOT_VALIDATED
                for item in copied.values()
            ):
                raise S5ContractError("complete but unvalidated structure requires four NOT_EVALUATED/STRUCTURE_NOT_VALIDATED decisions")
            if self.evidence_bundle_id is not None:
                raise S5ContractError("unvalidated structure cannot carry an Evidence Bundle")
        else:
            if self.evidence_bundle_id is None:
                raise S5ContractError("structurally valid complete submissions require an Evidence Bundle reference")
            if any(item.status is DecisionStatus.NOT_EVALUATED for item in copied.values()):
                raise S5ContractError("structurally valid complete submissions cannot use NOT_EVALUATED dimensions")
        object.__setattr__(self, "dimensions", MappingProxyType(copied))

    def validate_snapshot(self, snapshot: SubmissionSnapshot) -> None:
        """Bind this result to the exact immutable submitted snapshot."""
        if not isinstance(snapshot, SubmissionSnapshot):
            raise S5ContractError("snapshot must be a SubmissionSnapshot")
        if (
            snapshot.scenario_id != self.scenario_id
            or snapshot.digest != self.snapshot_digest
            or snapshot.construction != self.construction
        ):
            raise S5ContractError("decision and Submission Snapshot provenance differ")

    def validate_evidence(self, bundle: EvidenceBundle) -> None:
        """Validate decision references against the exact immutable Evidence Bundle."""
        if not isinstance(bundle, EvidenceBundle):
            raise S5ContractError("bundle must be an EvidenceBundle")
        if (
            bundle.scenario_id != self.scenario_id
            or bundle.bundle_id != self.evidence_bundle_id
            or bundle.digest != self.evidence_bundle_digest
            or bundle.bundle_version != self.evidence_dataset_version
            or bundle.matcher_version != self.matcher_version
        ):
            raise S5ContractError("decision and Evidence Bundle provenance or matcher version differ")
        records = {item.evidence_id: item for item in bundle.evidence_collection.records}
        for dimension, decision in self.dimensions.items():
            for evidence_id in decision.evidence_ids:
                record = records.get(evidence_id)
                if record is None:
                    raise S5ContractError(f"unknown Evidence ID: {evidence_id}")
                if not record.applies_to(dimension):
                    raise S5ContractError(f"Evidence ID {evidence_id} is out of scope for {dimension}")
                if decision.status in _QUALITY_STATUSES:
                    if (
                        record.review_status.value != "approved"
                        or record.evidence_status.value != "verified"
                        or record.evidence_type.value == "unverified_candidate"
                        or dict(record.dimension_outcomes).get(dimension) != decision.status.value
                    ):
                        raise S5ContractError(
                            "quality decision requires approved, verified, dimension-matched Evidence"
                        )
            if decision.feedback_ids:
                allowed = {
                    ref for record in bundle.evidence_collection.records
                    if record.applies_to(dimension)
                    and record.review_status.value == "approved"
                    and record.evidence_status.value == "verified"
                    and record.evidence_type.value != "unverified_candidate"
                    for ref in record.feedback_refs
                }
                if not set(decision.feedback_ids).issubset(allowed):
                    raise S5ContractError("feedback IDs are not backed by approved Evidence")

    def to_dict(self) -> dict:
        return {
            "scenario_id": self.scenario_id,
            "construction": self.construction.to_dict(),
            "dimensions": {
                name: {
                    "dimension": item.dimension,
                    "status": item.status.value,
                    "evidence_ids": list(item.evidence_ids),
                    "reason_code": item.reason_code.value,
                    "explanation": item.explanation,
                    "feedback_ids": list(item.feedback_ids),
                    "requires_review": item.requires_review,
                }
                for name, item in self.dimensions.items()
            },
            "snapshot_digest": self.snapshot_digest,
            "evidence_bundle_id": self.evidence_bundle_id,
            "evidence_bundle_digest": self.evidence_bundle_digest,
            "evidence_dataset_version": self.evidence_dataset_version,
            "policy_version": self.policy_version,
            "matcher_version": self.matcher_version,
            "contract_version": self.contract_version,
        }


@dataclass(frozen=True)
class FixtureEnvelope:
    fixture_id: str
    origin: FixtureOrigin
    dataset_version: str
    payload_digest: str

    def __post_init__(self) -> None:
        for field in ("fixture_id", "dataset_version", "payload_digest"):
            _required_text(getattr(self, field), field)
        object.__setattr__(self, "origin", _enum_value(self.origin, FixtureOrigin, "fixture origin"))
