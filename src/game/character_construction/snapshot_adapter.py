"""Assemble immutable S5.0 snapshots from validated Character Construction output.

This adapter creates a snapshot envelope only. It never invokes S5.3, C1,
an Evidence provider, or a UI callback.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.game.character_construction.models import (
    CharacterConstructionError,
    CharacterConstructionResult,
    CharacterConstructionTrace,
    MappingStatus,
)
from src.game.character_construction.scope_binding import ResolvedScopeBinding
from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment,
    ConstructionState,
    SourceTrust,
    StructuralOutcome,
    SubmissionSnapshot,
)


class CharacterSnapshotAssemblyError(ValueError):
    """Invalid Character Construction to S5.0 snapshot assembly input."""


class SnapshotAssemblyStatus(str, Enum):
    READY = "READY"
    NOT_READY = "NOT_READY"


@dataclass(frozen=True)
class CharacterSubmissionTrace:
    contract_version: str
    snapshot_digest: str
    composition_id: str
    composition_revision: int
    scenario_id: str
    composition_mode: str
    character_profile_version: str
    source_raw_text: str
    constructed_surface_text: str
    source_composition_order: tuple[str, ...]
    construction_order: tuple[str, ...]
    construction_provenance: tuple[CharacterConstructionTrace, ...]
    scope_registry_record_id: str | None
    scope_registry_schema_version: str | None
    captured_context_digest: str
    captured_intent_digest: str
    context_raw_profile_version: str | None
    intent_raw_profile_version: str | None
    context_digest_matched: bool
    intent_digest_matched: bool

    def __post_init__(self) -> None:
        if self.contract_version != "character-submission-trace-v1":
            raise CharacterSnapshotAssemblyError("unsupported trace contract version")
        for name in (
            "snapshot_digest", "composition_id", "scenario_id", "composition_mode",
            "character_profile_version", "captured_context_digest", "captured_intent_digest",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterSnapshotAssemblyError(f"{name} must be non-empty")
        if len(self.snapshot_digest) != 64 or len(self.captured_context_digest) != 64 or len(self.captured_intent_digest) != 64:
            raise CharacterSnapshotAssemblyError("snapshot and captured scope digests must be SHA-256 hex strings")
        if type(self.composition_revision) is not int or self.composition_revision < 0:
            raise CharacterSnapshotAssemblyError("composition_revision must be non-negative")
        if not isinstance(self.source_raw_text, str) or not isinstance(self.constructed_surface_text, str):
            raise CharacterSnapshotAssemblyError("source and constructed surfaces must be strings")
        if not isinstance(self.source_composition_order, tuple) or not isinstance(self.construction_order, tuple):
            raise CharacterSnapshotAssemblyError("order provenance must be tuples")
        if not isinstance(self.construction_provenance, tuple) or any(
            not isinstance(item, CharacterConstructionTrace) for item in self.construction_provenance
        ):
            raise CharacterSnapshotAssemblyError("construction_provenance contains invalid records")
        if type(self.context_digest_matched) is not bool or type(self.intent_digest_matched) is not bool:
            raise CharacterSnapshotAssemblyError("digest match flags must be bool")


@dataclass(frozen=True)
class CharacterSubmissionEnvelope:
    snapshot: SubmissionSnapshot
    trace: CharacterSubmissionTrace

    def __post_init__(self) -> None:
        if not isinstance(self.snapshot, SubmissionSnapshot):
            raise CharacterSnapshotAssemblyError("snapshot must be a SubmissionSnapshot")
        if not isinstance(self.trace, CharacterSubmissionTrace):
            raise CharacterSnapshotAssemblyError("trace must be a CharacterSubmissionTrace")
        if self.snapshot.digest != self.trace.snapshot_digest:
            raise CharacterSnapshotAssemblyError("trace digest does not match the immutable snapshot")


@dataclass(frozen=True)
class CharacterSnapshotAssemblyResult:
    status: SnapshotAssemblyStatus
    envelope: CharacterSubmissionEnvelope | None = None
    missing_character_occurrence_ids: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, SnapshotAssemblyStatus):
            raise CharacterSnapshotAssemblyError("status must be SnapshotAssemblyStatus")
        if self.status is SnapshotAssemblyStatus.READY:
            if self.envelope is None or self.missing_character_occurrence_ids or self.issue_codes:
                raise CharacterSnapshotAssemblyError("READY requires an envelope and no blocking issues")
        elif self.envelope is not None:
            raise CharacterSnapshotAssemblyError("NOT_READY cannot contain a snapshot envelope")


class CharacterSubmissionSnapshotAdapter:
    """Build S5.0 from a READY Character mapping and explicitly resolved scope."""

    def build(
        self,
        construction: CharacterConstructionResult,
        scope: ResolvedScopeBinding,
    ) -> CharacterSnapshotAssemblyResult:
        if not isinstance(construction, CharacterConstructionResult):
            raise CharacterSnapshotAssemblyError("construction must be CharacterConstructionResult")
        if not isinstance(scope, ResolvedScopeBinding):
            raise CharacterSnapshotAssemblyError("scope must be ResolvedScopeBinding")
        if construction.status is not MappingStatus.READY or construction.output is None:
            return CharacterSnapshotAssemblyResult(
                status=SnapshotAssemblyStatus.NOT_READY,
                missing_character_occurrence_ids=construction.missing_character_occurrence_ids,
                issue_codes=construction.issue_codes or ("CHARACTER_CONSTRUCTION_INCOMPLETE",),
            )

        output = construction.output
        if output.scenario_id != scope.scenario_id:
            raise CharacterSnapshotAssemblyError("Construction and Scope Scenario IDs must match")
        if output.tile_mode.value != "SEPARATE":
            raise CharacterSnapshotAssemblyError("CT-4 v1 requires explicit TileMode.SEPARATE")
        if output.requirements_complete:
            assessment = ConstructionAssessment(
                ConstructionState.COMPLETE,
                StructuralOutcome.VALID,
            )
        else:
            assessment = ConstructionAssessment(
                ConstructionState.PARTIAL,
                StructuralOutcome.NOT_EVALUATED,
            )

        snapshot = SubmissionSnapshot(
            scenario_id=output.scenario_id,
            tile_mode=output.tile_mode,
            surface_text=output.constructed_surface_text,
            construction=assessment,
            token_occurrences=output.token_occurrences,
            particle_assignments=output.particle_assignments,
            punctuation=output.punctuation,
            context_id=scope.context_id,
            intent_id=scope.intent_id,
            context_profile_version=scope.context_profile_version,
            intent_profile_version=scope.intent_profile_version,
            context_completeness=scope.context_completeness,
            intent_completeness=scope.intent_completeness,
            source_trust=SourceTrust.LIVE_SUBMISSION,
        )
        trace = CharacterSubmissionTrace(
            contract_version="character-submission-trace-v1",
            snapshot_digest=snapshot.digest,
            composition_id=output.composition_id,
            composition_revision=output.composition_revision,
            scenario_id=output.scenario_id,
            composition_mode=output.composition_mode,
            character_profile_version=output.profile_version,
            source_raw_text=output.source_raw_text,
            constructed_surface_text=output.constructed_surface_text,
            source_composition_order=output.source_composition_order,
            construction_order=output.construction_order,
            construction_provenance=output.provenance,
            scope_registry_record_id=scope.registry_record_id,
            scope_registry_schema_version=scope.registry_schema_version,
            captured_context_digest=scope.captured_context_digest,
            captured_intent_digest=scope.captured_intent_digest,
            context_raw_profile_version=scope.context_raw_profile_version,
            intent_raw_profile_version=scope.intent_raw_profile_version,
            context_digest_matched=scope.context_digest_matched,
            intent_digest_matched=scope.intent_digest_matched,
        )
        return CharacterSnapshotAssemblyResult(
            status=SnapshotAssemblyStatus.READY,
            envelope=CharacterSubmissionEnvelope(snapshot, trace),
        )
