"""Isolated C2.5 Game-like Submit adapter; no GameSession/UI integration."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Any, Mapping

from src.game.scenario_model import GameScenario, ScenarioDataError
from src.game.language_evaluation.c2_contracts import (
    ConstructionAssessment,
    ConstructionState,
    ParticleHostAssignment,
    ProfileCompleteness,
    PunctuationMark,
    SourceTrust,
    StructuralOutcome,
    SubmissionSnapshot,
    TileMode,
    TokenKind,
    TokenOccurrence,
)
from src.game.language_evaluation.runtime_orchestrator import (
    RuntimeExecution,
    RuntimeOrchestrator,
)


ADAPTER_CONTRACT_VERSION = "game-like-submit-adapter-v1"
SCENARIO_DIGEST_VERSION = "scenario-json-canonical-v1"
OCCURRENCE_ID_VERSION = "game-tile-occurrence-v1"
SCOPE_VERSION_PREFIX = "scope-binding-version-v1:"


class AdapterInputError(ValueError):
    """Operational source-envelope failure; no Snapshot is created."""


class AdapterRuntimeError(RuntimeError):
    """S5.3 failed; this is not a language-evaluation result."""


class AdapterErrorCode(str, Enum):
    ADAPTER_INPUT_INVALID = "ADAPTER_INPUT_INVALID"
    SNAPSHOT_CONTRACT_INVALID = "SNAPSHOT_CONTRACT_INVALID"
    RUNTIME_FAILURE = "RUNTIME_FAILURE"
    SERIALIZATION_FAILURE = "SERIALIZATION_FAILURE"


@dataclass(frozen=True)
class ParticleChoiceInput:
    slot_id: str
    particle: str

    def __post_init__(self) -> None:
        if not isinstance(self.slot_id, str) or not self.slot_id:
            raise AdapterInputError("particle choice slot_id must be non-empty text")
        if not isinstance(self.particle, str) or not self.particle:
            raise AdapterInputError("particle choice particle must be non-empty text")


@dataclass(frozen=True)
class TileInput:
    tile_id: str
    display_text: str
    kind: str
    token_id: str
    slot_ids: tuple[str, ...] = ()
    particle_choices: tuple[ParticleChoiceInput, ...] = ()

    def __post_init__(self) -> None:
        for name in ("tile_id", "display_text", "kind", "token_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise AdapterInputError(f"tile {name} must be non-empty text")
        object.__setattr__(self, "slot_ids", tuple(self.slot_ids))
        object.__setattr__(self, "particle_choices", tuple(self.particle_choices))
        if any(not isinstance(x, str) or not x for x in self.slot_ids):
            raise AdapterInputError("tile slot_ids must contain non-empty strings")
        if len(self.slot_ids) != len(set(self.slot_ids)):
            raise AdapterInputError("tile slot_ids must be unique")
        if any(not isinstance(x, ParticleChoiceInput) for x in self.particle_choices):
            raise AdapterInputError("tile particle_choices must contain ParticleChoiceInput values")


@dataclass(frozen=True)
class SelectedTileInput:
    tile_id: str
    display_text: str
    kind: str
    token_id: str
    slot_ids: tuple[str, ...]
    assigned_slot_ids: tuple[str, ...]
    particle_choices: tuple[ParticleChoiceInput, ...]

    def __post_init__(self) -> None:
        for name in ("tile_id", "display_text", "kind", "token_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise AdapterInputError(f"selected tile {name} must be non-empty text")
        for name in ("slot_ids", "assigned_slot_ids", "particle_choices"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if any(not isinstance(x, str) or not x for x in self.slot_ids + self.assigned_slot_ids):
            raise AdapterInputError("selected tile slot IDs must be non-empty strings")
        if len(self.slot_ids) != len(set(self.slot_ids)) or len(self.assigned_slot_ids) != len(set(self.assigned_slot_ids)):
            raise AdapterInputError("selected tile slot IDs must be unique")
        if any(not isinstance(x, ParticleChoiceInput) for x in self.particle_choices):
            raise AdapterInputError("selected particle choices have an invalid type")


@dataclass(frozen=True)
class ReconstructionCapture:
    scenario_id: str
    mode: str
    selected_tile_ids: tuple[str, ...]
    surface_text: str
    token_sequence: tuple[str, ...]
    particle_assignments: tuple[tuple[str, str, str, str], ...]
    warnings: tuple[str, ...] = ()
    applied_punctuation_rule_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("scenario_id", "mode"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise AdapterInputError(f"reconstruction {name} must be non-empty text")
        for name in ("selected_tile_ids", "token_sequence", "particle_assignments",
                     "warnings", "applied_punctuation_rule_ids"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if any(not isinstance(x, str) or not x for x in self.selected_tile_ids + self.token_sequence):
            raise AdapterInputError("reconstruction IDs must be non-empty strings")
        if any(
            not isinstance(item, tuple) or len(item) != 4
            or any(not isinstance(value, str) or not value for value in item)
            for item in self.particle_assignments
        ):
            raise AdapterInputError("reconstruction particle assignments must be four-string tuples")
        if any(not isinstance(x, str) for x in self.warnings + self.applied_punctuation_rule_ids):
            raise AdapterInputError("reconstruction warnings and punctuation IDs must be strings")
        if not isinstance(self.surface_text, str):
            raise AdapterInputError("reconstruction surface_text must be text")


@dataclass(frozen=True)
class ScopeRegistryRecord:
    registry_schema_version: str
    record_id: str
    scenario_id: str
    context_digest: str
    intent_digest: str
    context_id: str | None
    context_profile_version: str | None
    context_completeness: str
    intent_id: str | None
    intent_profile_version: str | None
    intent_completeness: str
    provenance: str

    def __post_init__(self) -> None:
        for name in (
            "registry_schema_version", "record_id", "scenario_id", "context_digest",
            "intent_digest", "context_completeness", "intent_completeness", "provenance",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise AdapterInputError(f"scope registry {name} must be non-empty text")
        for profile_name, version_name, completeness in (
            ("context_id", "context_profile_version", self.context_completeness),
            ("intent_id", "intent_profile_version", self.intent_completeness),
        ):
            profile_id, profile_version = getattr(self, profile_name), getattr(self, version_name)
            if completeness == "COMPLETE":
                if not isinstance(profile_id, str) or not profile_id.strip():
                    raise AdapterInputError(f"complete scope registry profile requires {profile_name}")
                if not isinstance(profile_version, str) or not profile_version.strip():
                    raise AdapterInputError(f"complete scope registry profile requires {version_name}")
            elif profile_id is not None and (not isinstance(profile_id, str) or not profile_id.strip()):
                raise AdapterInputError(f"{profile_name} must be non-empty text or None")
            elif profile_version is not None and (not isinstance(profile_version, str) or not profile_version.strip()):
                raise AdapterInputError(f"{version_name} must be non-empty text or None")
        if self.context_completeness not in {"COMPLETE", "INCOMPLETE", "NOT_DEFINED"}:
            raise AdapterInputError("invalid context profile completeness")
        if self.intent_completeness not in {"COMPLETE", "INCOMPLETE", "NOT_DEFINED"}:
            raise AdapterInputError("invalid intent profile completeness")


@dataclass(frozen=True)
class GameLikeSubmission:
    """Deep-copied, immutable input envelope captured for one explicit Submit."""

    scenario_json: str
    scenario_id: str
    session_scenario_id: str
    tile_bank_scenario_id: str
    reconstruction_scenario_id: str
    play_mode: str
    tile_bank_mode: str
    tile_bank: tuple[TileInput, ...]
    selected_tiles: tuple[SelectedTileInput, ...]
    required_token_ids: tuple[str, ...]
    required_particle_slot_ids: tuple[str, ...]
    valid_particle_slot_ids: tuple[str, ...]
    reconstruction: ReconstructionCapture

    def __post_init__(self) -> None:
        for name in (
            "scenario_json", "scenario_id", "session_scenario_id",
            "tile_bank_scenario_id", "reconstruction_scenario_id",
            "play_mode", "tile_bank_mode",
        ):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise AdapterInputError(f"captured {name} must be non-empty text")
        for name in (
            "tile_bank", "selected_tiles", "required_token_ids",
            "required_particle_slot_ids", "valid_particle_slot_ids",
        ):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if any(not isinstance(x, TileInput) for x in self.tile_bank):
            raise AdapterInputError("tile_bank must contain TileInput values")
        if any(not isinstance(x, SelectedTileInput) for x in self.selected_tiles):
            raise AdapterInputError("selected_tiles must contain SelectedTileInput values")
        if not isinstance(self.reconstruction, ReconstructionCapture):
            raise AdapterInputError("reconstruction must be a ReconstructionCapture")


@dataclass(frozen=True)
class RawParticleChoiceFact:
    """One unmodified particle choice from a selected Tile, with its audit disposition."""

    choice_index: int
    slot_id: str
    particle: str
    occurrence_id: str
    host_occurrence_id: str | None
    disposition: str

    def to_dict(self) -> dict:
        return {
            "choice_index": self.choice_index,
            "slot_id": self.slot_id,
            "particle": self.particle,
            "occurrence_id": self.occurrence_id,
            "host_occurrence_id": self.host_occurrence_id,
            "disposition": self.disposition,
        }


@dataclass(frozen=True)
class RawSelectedAssignmentFact:
    """Exact selected-Tile assignment facts, separate from normalized S5.0 arrays."""

    tile_id: str
    token_id: str
    tile_kind: str
    assigned_slot_ids: tuple[str, ...]
    particle_choices: tuple[RawParticleChoiceFact, ...]

    def to_dict(self) -> dict:
        return {
            "tile_id": self.tile_id,
            "token_id": self.token_id,
            "tile_kind": self.tile_kind,
            "assigned_slot_ids": list(self.assigned_slot_ids),
            "particle_choices": [choice.to_dict() for choice in self.particle_choices],
        }


@dataclass(frozen=True)
class AdapterTrace:
    adapter_version: str
    scenario_digest_version: str
    scenario_digest: str
    source_selected_tile_ids: tuple[str, ...]
    raw_registry_schema_version: str | None
    registry_record_id: str | None
    registry_provenance: str | None
    context_source_digest: str
    intent_source_digest: str
    raw_context_profile_version: str | None
    raw_intent_profile_version: str | None
    context_qualified_profile_version: str | None
    intent_qualified_profile_version: str | None
    raw_selected_assignments: tuple[RawSelectedAssignmentFact, ...]
    raw_reconstruction_particle_assignments: tuple[tuple[str, str, str, str], ...]

    def to_dict(self) -> dict:
        return {
            "adapter_version": self.adapter_version,
            "scenario_digest_version": self.scenario_digest_version,
            "scenario_digest": self.scenario_digest,
            "source_selected_tile_ids": list(self.source_selected_tile_ids),
            "raw_registry_schema_version": self.raw_registry_schema_version,
            "registry_record_id": self.registry_record_id,
            "registry_provenance": self.registry_provenance,
            "context_source_digest": self.context_source_digest,
            "intent_source_digest": self.intent_source_digest,
            "raw_context_profile_version": self.raw_context_profile_version,
            "raw_intent_profile_version": self.raw_intent_profile_version,
            "context_qualified_profile_version": self.context_qualified_profile_version,
            "intent_qualified_profile_version": self.intent_qualified_profile_version,
            "raw_selected_assignments": [
                item.to_dict() for item in self.raw_selected_assignments
            ],
            "raw_reconstruction_particle_assignments": [
                list(item) for item in self.raw_reconstruction_particle_assignments
            ],
        }


@dataclass(frozen=True)
class AdapterSubmissionResult:
    snapshot: SubmissionSnapshot
    runtime_execution: RuntimeExecution
    serialized_result: str
    trace: AdapterTrace

    def is_current_for(self, current_snapshot: SubmissionSnapshot) -> bool:
        """Return false when the visible attempt no longer matches this Submit result."""
        return (
            isinstance(current_snapshot, SubmissionSnapshot)
            and current_snapshot.digest == self.snapshot.digest
            and current_snapshot.digest == self.runtime_execution.snapshot_digest
        )

    @property
    def digest(self) -> str:
        return _sha256(_canonical_json({
            "snapshot": self.snapshot.to_dict(),
            "runtime_execution": self.runtime_execution.to_dict(),
            "serialized_result": self.serialized_result,
            "trace": self.trace.to_dict(),
        }).encode("utf-8"))


def _canonical_json(value: object) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise AdapterInputError("value is not canonical JSON") from exc


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def scenario_digest(value: object) -> str:
    return _sha256(_canonical_json(value).encode("utf-8"))


def _occurrence_id(*parts: str) -> str:
    return json.dumps([OCCURRENCE_ID_VERSION, *parts], ensure_ascii=False, separators=(",", ":"))


def _qualified_profile_version(registry_version: str, raw_profile_version: str) -> str:
    digest = _sha256(_canonical_json([registry_version, raw_profile_version]).encode("utf-8"))
    return SCOPE_VERSION_PREFIX + digest


def capture_game_like_submission(
    *,
    scenario_data: Mapping[str, Any],
    session_scenario_id: str,
    tile_bank_scenario_id: str,
    reconstruction: ReconstructionCapture,
    play_mode: str,
    tile_bank_mode: str,
    tile_bank: tuple[TileInput, ...],
    selected_tiles: tuple[SelectedTileInput, ...],
    required_token_ids: tuple[str, ...],
    required_particle_slot_ids: tuple[str, ...],
    valid_particle_slot_ids: tuple[str, ...],
) -> GameLikeSubmission:
    """Capture mutable Scenario JSON once; all downstream steps use this JSON copy."""
    try:
        scenario = GameScenario.from_dict(scenario_data)
        copied = scenario.to_dict()
        encoded = _canonical_json(copied)
    except (ScenarioDataError, TypeError, ValueError) as exc:
        raise AdapterInputError(f"invalid captured Scenario: {exc}") from exc
    return GameLikeSubmission(
        scenario_json=encoded,
        scenario_id=scenario.scenario_id,
        session_scenario_id=session_scenario_id,
        tile_bank_scenario_id=tile_bank_scenario_id,
        reconstruction_scenario_id=reconstruction.scenario_id,
        play_mode=play_mode,
        tile_bank_mode=tile_bank_mode,
        tile_bank=tuple(tile_bank),
        selected_tiles=tuple(selected_tiles),
        required_token_ids=tuple(required_token_ids),
        required_particle_slot_ids=tuple(required_particle_slot_ids),
        valid_particle_slot_ids=tuple(valid_particle_slot_ids),
        reconstruction=reconstruction,
    )


class GameToSnapshotAdapter:
    """Build one S5.0 snapshot and invoke only the injected S5.3 runtime."""

    def __init__(self, runtime: RuntimeOrchestrator) -> None:
        if not isinstance(runtime, RuntimeOrchestrator):
            raise TypeError("runtime must be an injected RuntimeOrchestrator")
        self.runtime = runtime

    def submit(
        self,
        captured: GameLikeSubmission,
        *,
        scope_registry: ScopeRegistryRecord | None = None,
    ) -> AdapterSubmissionResult:
        if not isinstance(captured, GameLikeSubmission):
            raise AdapterInputError("captured input must be GameLikeSubmission")
        try:
            scenario_data = json.loads(captured.scenario_json)
            scenario = GameScenario.from_dict(scenario_data)
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise AdapterInputError("ADAPTER_INPUT_INVALID: captured Scenario JSON is invalid") from exc
        if captured.scenario_json != _canonical_json(scenario.to_dict()):
            raise AdapterInputError("ADAPTER_INPUT_INVALID: captured Scenario JSON is not canonical")
        self._validate_source_envelope(captured, scenario)
        context_digest = scenario_digest(scenario.data["context"])
        intent_digest = scenario_digest(scenario.data["communicative_intent"])
        scope = self._resolve_scope(scenario, context_digest, intent_digest, scope_registry)

        try:
            issues, state, occurrences, assignments, punctuation, surface = self._map_structure(
                captured, scenario
            )
        except Exception as exc:
            raise AdapterInputError("SNAPSHOT_MAPPING_INVALID: structural mapping did not complete") from exc
        if issues:
            assessment = ConstructionAssessment(
                ConstructionState.INVALID_STRUCTURE, StructuralOutcome.INVALID, tuple(issues)
            )
        elif not captured.selected_tiles:
            assessment = ConstructionAssessment(
                ConstructionState.EMPTY, StructuralOutcome.NOT_EVALUATED
            )
        elif not self._requirements_complete(captured):
            assessment = ConstructionAssessment(
                ConstructionState.PARTIAL, StructuralOutcome.NOT_EVALUATED
            )
        else:
            assessment = ConstructionAssessment(
                ConstructionState.COMPLETE, StructuralOutcome.VALID
            )

        try:
            snapshot = SubmissionSnapshot(
                scenario_id=scenario.scenario_id,
                tile_mode=TileMode.SEPARATE if captured.play_mode == "challenge" else TileMode.ATTACHED,
                surface_text=surface,
                construction=assessment,
                token_occurrences=occurrences,
                particle_assignments=assignments,
                punctuation=punctuation,
                context_id=scope["context_id"],
                intent_id=scope["intent_id"],
                context_profile_version=scope["context_version"],
                intent_profile_version=scope["intent_version"],
                context_completeness=scope["context_completeness"],
                intent_completeness=scope["intent_completeness"],
                source_trust=SourceTrust.TEST_ONLY_UNVERIFIED,
                source_state_code="C2_5_ADAPTER_FIXTURE",
                source_dataset_version="c2-5-game-like-fixtures-v1",
                source_structural_validation_status="c2-5-adapter-structural-validator-v1",
                contract_version="submission-snapshot-v1",
            )
        except Exception as exc:
            raise AdapterInputError("SNAPSHOT_CONTRACT_INVALID: adapter output violates S5.0") from exc
        trace = AdapterTrace(
            ADAPTER_CONTRACT_VERSION, SCENARIO_DIGEST_VERSION,
            scenario_digest(scenario.data),
            tuple(item.tile_id for item in captured.selected_tiles),
            scope["registry_schema_version"], scope["registry_record_id"],
            scope["registry_provenance"], context_digest, intent_digest,
            scope["raw_context_version"], scope["raw_intent_version"],
            scope["context_version"], scope["intent_version"],
            self._raw_selected_assignment_facts(captured, snapshot),
            tuple(captured.reconstruction.particle_assignments),
        )
        try:
            execution = self.runtime.evaluate(snapshot)
        except Exception as exc:
            raise AdapterRuntimeError("S5.3 runtime failed; no C1 fallback was attempted") from exc
        try:
            runtime_serialized = self.runtime.serialize(execution)
            serialized = _canonical_json({
                "adapter_contract_version": ADAPTER_CONTRACT_VERSION,
                "scenario_digest_version": SCENARIO_DIGEST_VERSION,
                "snapshot_digest": snapshot.digest,
                "snapshot": snapshot.to_dict(),
                "adapter_trace": trace.to_dict(),
                "runtime_execution": execution.to_dict(),
                "runtime_serialized_result": runtime_serialized,
            })
        except Exception as exc:
            raise AdapterRuntimeError("S5.3 result serialization failed; no fallback was attempted") from exc
        return AdapterSubmissionResult(snapshot, execution, serialized, trace)

    @staticmethod
    def _validate_source_envelope(captured: GameLikeSubmission, scenario: GameScenario) -> None:
        ids = {
            captured.scenario_id, captured.session_scenario_id,
            captured.tile_bank_scenario_id, captured.reconstruction_scenario_id,
            scenario.scenario_id, captured.reconstruction.scenario_id,
        }
        if len(ids) != 1:
            raise AdapterInputError("ADAPTER_INPUT_INVALID: Scenario/session/tile-bank/reconstruction identity mismatch")
        if captured.play_mode not in {"challenge", "guided"} or captured.tile_bank_mode != captured.play_mode:
            raise AdapterInputError("ADAPTER_INPUT_INVALID: play mode and tile-bank mode mismatch")
        if captured.reconstruction.mode != captured.play_mode:
            raise AdapterInputError("ADAPTER_INPUT_INVALID: reconstruction mode mismatch")
        bank_ids = [item.tile_id for item in captured.tile_bank]
        selected_ids = [item.tile_id for item in captured.selected_tiles]
        if len(bank_ids) != len(set(bank_ids)):
            raise AdapterInputError("ADAPTER_INPUT_INVALID: duplicate tile IDs in captured Tile Bank")
        if len(selected_ids) != len(set(selected_ids)):
            raise AdapterInputError("ADAPTER_INPUT_INVALID: duplicate selected tile IDs")
        bank = {item.tile_id: item for item in captured.tile_bank}
        for selected in captured.selected_tiles:
            tile = bank.get(selected.tile_id)
            if tile is None:
                raise AdapterInputError("ADAPTER_INPUT_INVALID: selected tile ID is absent from captured Tile Bank")
            expected = (
                tile.display_text, tile.kind, tile.token_id, tile.slot_ids, tile.particle_choices
            )
            observed = (
                selected.display_text, selected.kind, selected.token_id,
                selected.slot_ids, selected.particle_choices if selected.kind == "guided" else tile.particle_choices,
            )
            if expected[:4] != observed[:4]:
                raise AdapterInputError("ADAPTER_INPUT_INVALID: selected tile differs from captured Tile Bank")
            if selected.kind == "guided" and selected.particle_choices != tile.particle_choices:
                raise AdapterInputError("ADAPTER_INPUT_INVALID: Guided selection differs from its exact Tile Bank variant")
            if selected.kind == "particle" and any(
                choice not in tile.particle_choices for choice in selected.particle_choices
            ):
                raise AdapterInputError("ADAPTER_INPUT_INVALID: selected particle choice is absent from its Tile Bank tile")
        if tuple(captured.reconstruction.selected_tile_ids) != tuple(selected_ids):
            raise AdapterInputError("ADAPTER_INPUT_INVALID: reconstruction selected tile IDs differ from captured selection")
        vocabulary_ids = tuple(item["token_id"] for item in scenario.data["vocabulary"] if item["required"])
        required_tokens = vocabulary_ids
        token_set = set(required_tokens)
        required_slots = tuple(
            slot["slot_id"] for slot in scenario.data["particle_slots"]
            if slot["required"] and slot["token_id"] in token_set
        )
        valid_slots = tuple(slot["slot_id"] for slot in scenario.data["particle_slots"])
        if (
            captured.required_token_ids != required_tokens
            or captured.required_particle_slot_ids != required_slots
            or captured.valid_particle_slot_ids != valid_slots
        ):
            raise AdapterInputError("ADAPTER_INPUT_INVALID: captured completion requirements differ from Scenario")

    @staticmethod
    def _resolve_scope(scenario, context_digest, intent_digest, record):
        empty = {
            "context_id": None, "intent_id": None,
            "context_version": None, "intent_version": None,
            "context_completeness": ProfileCompleteness.NOT_DEFINED,
            "intent_completeness": ProfileCompleteness.NOT_DEFINED,
            "registry_schema_version": None, "registry_record_id": None,
            "registry_provenance": None, "raw_context_version": None,
            "raw_intent_version": None,
        }
        if record is None:
            return empty
        if not isinstance(record, ScopeRegistryRecord):
            raise AdapterInputError("scope_registry must be ScopeRegistryRecord")
        result = dict(empty)
        result.update({
            "registry_schema_version": record.registry_schema_version,
            "registry_record_id": record.record_id,
            "registry_provenance": record.provenance,
            "raw_context_version": record.context_profile_version,
            "raw_intent_version": record.intent_profile_version,
        })
        if record.scenario_id != scenario.scenario_id:
            return result
        if record.context_digest == context_digest and record.context_completeness == "COMPLETE":
            result.update({
                "context_id": record.context_id,
                "context_version": _qualified_profile_version(
                    record.registry_schema_version, record.context_profile_version
                ),
                "context_completeness": ProfileCompleteness.COMPLETE,
                "raw_context_version": record.context_profile_version,
            })
        elif record.context_digest == context_digest and record.context_completeness == "INCOMPLETE":
            result["context_completeness"] = ProfileCompleteness.INCOMPLETE
        if record.intent_digest == intent_digest and record.intent_completeness == "COMPLETE":
            result.update({
                "intent_id": record.intent_id,
                "intent_version": _qualified_profile_version(
                    record.registry_schema_version, record.intent_profile_version
                ),
                "intent_completeness": ProfileCompleteness.COMPLETE,
                "raw_intent_version": record.intent_profile_version,
            })
        elif record.intent_digest == intent_digest and record.intent_completeness == "INCOMPLETE":
            result["intent_completeness"] = ProfileCompleteness.INCOMPLETE
        return result

    @staticmethod
    def _raw_selected_assignment_facts(
        captured: GameLikeSubmission,
        snapshot: SubmissionSnapshot,
    ) -> tuple[RawSelectedAssignmentFact, ...]:
        """Preserve every raw selected assignment, including facts omitted from S5.0.

        The S5.0 arrays remain contract-safe and normalized. This parallel trace is
        audit-only: it never feeds the matcher or policy and never repairs input.
        """
        lexical_occurrences_by_token: dict[str, list[str]] = {}
        for tile in captured.selected_tiles:
            if tile.kind != "particle":
                lexical_occurrences_by_token.setdefault(tile.token_id, []).append(
                    _occurrence_id(tile.tile_id, "lexical")
                )
        # Token ID is not an occurrence identity. A host is traceable only
        # when exactly one selected lexical occurrence owns that Token ID.
        host_occurrence_by_token = {
            token_id: occurrence_ids[0]
            for token_id, occurrence_ids in lexical_occurrences_by_token.items()
            if len(occurrence_ids) == 1
        }

        snapshot_assignments = {
            (item.slot_id, item.particle_occurrence_id, item.particle, item.host_occurrence_id)
            for item in snapshot.particle_assignments
        }
        seen_slot_ids: set[str] = set()
        facts: list[RawSelectedAssignmentFact] = []
        for tile in captured.selected_tiles:
            choices: list[RawParticleChoiceFact] = []
            for index, choice in enumerate(tile.particle_choices):
                occurrence_id = _occurrence_id(
                    tile.tile_id, "particle", choice.slot_id
                )
                # Guided tiles carry their own lexical+particle occurrence,
                # so their host is the exact tile instance. Challenge particle
                # tiles require a unique lexical Token occurrence.
                host_occurrence_id = (
                    _occurrence_id(tile.tile_id, "lexical")
                    if tile.kind == "guided"
                    else host_occurrence_by_token.get(tile.token_id)
                )
                assignment_key = (
                    choice.slot_id, occurrence_id, choice.particle,
                    host_occurrence_id,
                )
                if choice.slot_id in seen_slot_ids:
                    disposition = "REJECTED_DUPLICATE_SLOT_ASSIGNMENT"
                else:
                    seen_slot_ids.add(choice.slot_id)
                    disposition = (
                        "PRESENT_IN_DIAGNOSTIC_SNAPSHOT"
                        if assignment_key in snapshot_assignments
                        else "NOT_EMITTED_BY_STRUCTURAL_MAPPING"
                    )
                choices.append(RawParticleChoiceFact(
                    index, choice.slot_id, choice.particle, occurrence_id,
                    host_occurrence_id, disposition,
                ))
            facts.append(RawSelectedAssignmentFact(
                tile.tile_id, tile.token_id, tile.kind,
                tuple(tile.assigned_slot_ids), tuple(choices),
            ))
        return tuple(facts)

    @staticmethod
    def _requirements_complete(captured: GameLikeSubmission) -> bool:
        present_tokens = {item.token_id for item in captured.selected_tiles if item.kind != "particle"}
        present_slots = {
            choice.slot_id for item in captured.selected_tiles for choice in item.particle_choices
        }
        return (
            set(captured.required_token_ids).issubset(present_tokens)
            and set(captured.required_particle_slot_ids).issubset(present_slots)
        )

    @staticmethod
    def _map_structure(captured, scenario):
        data = scenario.data
        vocabulary = {item["token_id"]: item for item in data["vocabulary"]}
        slots = {item["slot_id"]: item for item in data["particle_slots"]}
        blueprint = data[f"{captured.play_mode}_blueprint"]
        blueprint_tokens = tuple(blueprint["token_ids"])
        blueprint_slot_ids = tuple(blueprint["particle_slot_ids"])
        blueprint_slots = set(blueprint_slot_ids)
        selected = captured.selected_tiles
        issues: list[str] = []
        if len(blueprint_tokens) != len(set(blueprint_tokens)):
            issues.append("DUPLICATE_BLUEPRINT_TOKEN_ID")
        if len(blueprint_slot_ids) != len(blueprint_slots):
            issues.append("DUPLICATE_BLUEPRINT_PARTICLE_SLOT_ID")
        if any(token_id not in vocabulary for token_id in blueprint_tokens):
            issues.append("UNKNOWN_BLUEPRINT_TOKEN")
        if any(slot_id not in slots for slot_id in blueprint_slot_ids):
            issues.append("UNKNOWN_BLUEPRINT_PARTICLE_SLOT")
        for slot_id in blueprint_slot_ids:
            slot_record = slots.get(slot_id)
            if slot_record is not None and slot_record["token_id"] not in blueprint_tokens:
                issues.append("BLUEPRINT_PARTICLE_SLOT_TOKEN_MISMATCH")
        punctuation_rule_ids = [rule["rule_id"] for rule in data["punctuation_rules"]]
        if len(punctuation_rule_ids) != len(set(punctuation_rule_ids)):
            issues.append("DUPLICATE_PUNCTUATION_RULE_ID")
        if any(rule["after_token_id"] not in vocabulary for rule in data["punctuation_rules"]):
            issues.append("PUNCTUATION_TOKEN_REFERENCE_INVALID")
        lexical_by_token: dict[str, SelectedTileInput] = {}
        ambiguous_token_ids: set[str] = set()
        particles_by_token: dict[str, list[tuple[SelectedTileInput, ParticleChoiceInput]]] = {}
        selected_particles: list[tuple[str, str, str, str]] = []
        selected_tokens: list[str] = []

        for tile in selected:
            if tile.token_id not in vocabulary or tile.token_id not in blueprint_tokens:
                issues.append("UNKNOWN_TOKEN_REFERENCE")
                continue
            token = vocabulary[tile.token_id]
            token_blueprint_slots_list = []
            for slot_id in blueprint["particle_slot_ids"]:
                slot_record = slots.get(slot_id)
                if slot_record is None:
                    issues.append("UNKNOWN_BLUEPRINT_PARTICLE_SLOT")
                    continue
                if slot_record["token_id"] == tile.token_id:
                    token_blueprint_slots_list.append(slot_id)
            token_blueprint_slots = tuple(token_blueprint_slots_list)
            if captured.play_mode == "challenge":
                if tile.kind == "vocabulary":
                    if tile.slot_ids:
                        issues.append("CHALLENGE_LEXICAL_TILE_HAS_SLOT_LINKS")
                    if tile.display_text != token["text"]:
                        issues.append("CHALLENGE_DISPLAY_TEXT_MISMATCH")
                    if tile.token_id in lexical_by_token:
                        issues.append("DUPLICATE_TOKEN_OCCURRENCE")
                        ambiguous_token_ids.add(tile.token_id)
                    else:
                        lexical_by_token[tile.token_id] = tile
                        selected_tokens.append(tile.token_id)
                    if tile.particle_choices or tile.assigned_slot_ids:
                        issues.append("LEXICAL_TILE_HAS_PARTICLE_ASSIGNMENT")
                elif tile.kind == "particle":
                    if len(tile.particle_choices) != 1 or len(tile.assigned_slot_ids) != 1:
                        issues.append("CHALLENGE_PARTICLE_SELECTION_NOT_EXACTLY_ONE_SLOT")
                        continue
                    choice = tile.particle_choices[0]
                    if tile.assigned_slot_ids != (choice.slot_id,):
                        issues.append("PARTICLE_SLOT_ASSIGNMENT_MISMATCH")
                    if choice.slot_id not in blueprint_slots or choice.slot_id not in slots:
                        issues.append("UNKNOWN_PARTICLE_SLOT")
                        continue
                    slot = slots[choice.slot_id]
                    if slot["token_id"] != tile.token_id or choice.particle not in slot["allowed_particles"]:
                        issues.append("PARTICLE_NOT_ALLOWED_FOR_SLOT")
                    if tile.display_text != choice.particle:
                        issues.append("CHALLENGE_PARTICLE_DISPLAY_MISMATCH")
                    expected_linked_slots = tuple(
                        slot_id for slot_id in token_blueprint_slots
                        if choice.particle in slots[slot_id]["allowed_particles"]
                    )
                    if tile.slot_ids != expected_linked_slots:
                        issues.append("CHALLENGE_PARTICLE_TILE_LINKS_MISMATCH")
                    if choice.slot_id not in tile.slot_ids:
                        issues.append("PARTICLE_CHOICE_OUTSIDE_TILE_SLOTS")
                    for linked_slot_id in tile.slot_ids:
                        linked = slots.get(linked_slot_id)
                        if linked is None or linked["token_id"] != tile.token_id:
                            issues.append("PARTICLE_TILE_HOST_LINK_INVALID")
                        elif choice.particle not in linked["allowed_particles"]:
                            issues.append("PARTICLE_TILE_LINK_CHOICE_INVALID")
                    particles_by_token.setdefault(tile.token_id, []).append((tile, choice))
                    selected_particles.append((tile.tile_id, tile.token_id, choice.slot_id, choice.particle))
                else:
                    issues.append("INVALID_CHALLENGE_TILE_KIND")
            else:
                if tile.kind != "guided":
                    issues.append("INVALID_GUIDED_TILE_KIND")
                    continue
                if tile.token_id in lexical_by_token:
                    issues.append("GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS")
                    ambiguous_token_ids.add(tile.token_id)
                    continue
                lexical_by_token[tile.token_id] = tile
                selected_tokens.append(tile.token_id)
                if tile.slot_ids != token_blueprint_slots:
                    issues.append("GUIDED_TILE_SLOT_LINKS_MISMATCH")
                raw_choices = tile.particle_choices
                raw_choice_slots = tuple(choice.slot_id for choice in raw_choices)
                if len(raw_choice_slots) != len(set(raw_choice_slots)):
                    issues.append("DUPLICATE_GUIDED_PARTICLE_SLOT")
                choices_list = []
                seen_choice_slots = set()
                for choice in raw_choices:
                    if choice.slot_id in seen_choice_slots:
                        continue
                    seen_choice_slots.add(choice.slot_id)
                    choices_list.append(choice)
                choices = tuple(choices_list)
                choice_slots = tuple(choice.slot_id for choice in raw_choices)
                if tuple(tile.assigned_slot_ids) != choice_slots:
                    issues.append("GUIDED_SLOT_ASSIGNMENT_MISMATCH")
                expected_order = tuple(
                    slot_id for slot_id in blueprint["particle_slot_ids"] if slot_id in set(choice_slots)
                )
                if choice_slots != expected_order:
                    issues.append("GUIDED_PARTICLE_CHOICE_ORDER_MISMATCH")
                for choice in choices:
                    slot = slots.get(choice.slot_id)
                    if slot is None or choice.slot_id not in blueprint_slots:
                        issues.append("UNKNOWN_PARTICLE_SLOT")
                        continue
                    if slot["token_id"] != tile.token_id or choice.particle not in slot["allowed_particles"]:
                        issues.append("PARTICLE_NOT_ALLOWED_FOR_SLOT")
                    if choice.slot_id not in tile.slot_ids:
                        issues.append("PARTICLE_CHOICE_OUTSIDE_TILE_SLOTS")
                expected_display = token["text"] + "".join(choice.particle for choice in choices)
                if tile.display_text != expected_display:
                    issues.append("GUIDED_DISPLAY_TEXT_MISMATCH")
                for choice in choices:
                    particles_by_token.setdefault(tile.token_id, []).append((tile, choice))
                    selected_particles.append((tile.tile_id, tile.token_id, choice.slot_id, choice.particle))

        for token_id, choices in particles_by_token.items():
            if token_id not in lexical_by_token:
                issues.append("ORPHAN_PARTICLE_TILE")
            seen_slots = [choice.slot_id for _, choice in choices]
            if len(seen_slots) != len(set(seen_slots)):
                issues.append("DUPLICATE_PARTICLE_SLOT_ASSIGNMENT")

        for token_id in selected_tokens:
            if token_id not in blueprint_tokens:
                issues.append("TOKEN_NOT_IN_BLUEPRINT")

        occurrence_values: list[tuple[str, str, str, TokenKind]] = []
        assignment_values: list[tuple[str, str, str, str]] = []
        punctuation_values: list[PunctuationMark] = []
        applied_rules: list[str] = []
        surface_parts: list[str] = []
        token_sequence: list[str] = []
        for token_id in selected_tokens:
            tile = lexical_by_token[token_id]
            token_text = vocabulary[token_id]["text"]
            token_sequence.append(token_id)
            host_id = _occurrence_id(tile.tile_id, "lexical")
            occurrence_values.append((host_id, token_text, token_text, TokenKind.LEXICAL))
            segment = token_text
            host_occurrence_id = host_id
            # Invalid repeated-token input has no unique particle host. Keep
            # the raw selected facts in AdapterTrace, but emit no guessed
            # normalized particle occurrence or host assignment.
            choices = [] if token_id in ambiguous_token_ids else particles_by_token.get(token_id, [])
            if captured.play_mode == "challenge":
                choices = sorted(choices, key=lambda item: selected.index(item[0]))
            else:
                choices = sorted(
                    choices,
                    key=lambda item: blueprint["particle_slot_ids"].index(item[1].slot_id),
                )
            for particle_tile, choice in choices:
                particle_id = _occurrence_id(particle_tile.tile_id, "particle", choice.slot_id)
                occurrence_values.append((particle_id, choice.particle, choice.particle, TokenKind.PARTICLE))
                assignment_values.append((choice.slot_id, particle_id, choice.particle, host_occurrence_id))
                segment += choice.particle

            for rule in data["punctuation_rules"]:
                if token_id in ambiguous_token_ids:
                    continue
                if rule["after_token_id"] == token_id and not segment.endswith(rule["text"]):
                    boundary = len(occurrence_values)
                    ordinal = sum(1 for item in punctuation_values if item.boundary_index == boundary)
                    punctuation_values.append(PunctuationMark(rule["rule_id"], boundary, ordinal, rule["text"]))
                    segment += rule["text"]
                    applied_rules.append(rule["rule_id"])
            surface_parts.append(segment)

        expected_selected_ids = tuple(item.tile_id for item in selected)
        expected_particles = tuple(selected_particles)
        reconstruction = captured.reconstruction
        if reconstruction.selected_tile_ids != expected_selected_ids:
            issues.append("RECONSTRUCTION_SELECTION_MISMATCH")
        if reconstruction.token_sequence != tuple(token_sequence):
            issues.append("RECONSTRUCTION_TOKEN_SEQUENCE_MISMATCH")
        if tuple(reconstruction.particle_assignments) != expected_particles:
            issues.append("RECONSTRUCTION_PARTICLE_ASSIGNMENT_MISMATCH")
        if reconstruction.applied_punctuation_rule_ids != tuple(applied_rules):
            issues.append("RECONSTRUCTION_PUNCTUATION_MISMATCH")
        surface = "".join(surface_parts)
        if reconstruction.surface_text != surface:
            issues.append("RECONSTRUCTION_SURFACE_MISMATCH")
        for warning in reconstruction.warnings:
            if any(term in warning for term in (
                "no selected Token", "Multiple selected Token", "ambiguous host", "Unknown tile kind",
            )):
                issues.append("RECONSTRUCTION_STRUCTURAL_WARNING")
        occurrences = tuple(
            TokenOccurrence(occurrence_id, index, text, lexical_key, kind)
            for index, (occurrence_id, text, lexical_key, kind) in enumerate(occurrence_values)
        )
        safe_assignment_values = []
        seen_slots, seen_particle_ids = set(), set()
        for value in assignment_values:
            slot_id, particle_id, particle, host_id = value
            if slot_id in seen_slots or particle_id in seen_particle_ids:
                issues.append("DUPLICATE_PARTICLE_SLOT_ASSIGNMENT")
                continue
            seen_slots.add(slot_id)
            seen_particle_ids.add(particle_id)
            safe_assignment_values.append(value)
        assignments = tuple(
            ParticleHostAssignment(slot_id, particle_id, particle, host_id)
            for slot_id, particle_id, particle, host_id in safe_assignment_values
        )
        safe_punctuation = []
        seen_punctuation_ids = set()
        for mark in punctuation_values:
            if mark.punctuation_id in seen_punctuation_ids:
                issues.append("DUPLICATE_PUNCTUATION_RULE_ID")
                continue
            seen_punctuation_ids.add(mark.punctuation_id)
            safe_punctuation.append(mark)
        return tuple(sorted(set(issues))), None, occurrences, assignments, tuple(safe_punctuation), surface
