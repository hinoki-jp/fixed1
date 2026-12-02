"""Immutable point-in-time capture and pure pipeline for Character submission.

This boundary freezes the exact Composition revision, construction draft, character
source records, profile, and resolved Context/Intent scope before S5.0 assembly.
It does not invoke S5.3, C1, evidence providers, or UI callbacks.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from types import MappingProxyType
from collections.abc import Mapping

from src.game.character_construction.adapter import CharacterConstructionAdapter
from src.game.character_construction.models import (
    CharacterConstructionDraft,
    CharacterConstructionResult,
    CharacterConstructionProfile,
)
from src.game.character_construction.scope_binding import ResolvedScopeBinding
from src.game.character_construction.snapshot_adapter import (
    CharacterSnapshotAssemblyResult,
    CharacterSubmissionSnapshotAdapter,
)
from src.game.character_tokens.character_models import (
    CharacterDefinition,
    CharacterSourceRecord,
)
from src.game.character_tokens.composition_models import CompositionOutput


class CharacterSubmissionCaptureError(ValueError):
    """Invalid or inconsistent immutable Character submission capture."""


def _capture_payload(
    composition: CompositionOutput,
    draft: CharacterConstructionDraft,
    profile: CharacterConstructionProfile,
    definitions: tuple[CharacterDefinition, ...],
    source_records: tuple[CharacterSourceRecord, ...],
    scope: ResolvedScopeBinding,
) -> dict[str, object]:
    return {
        "contract_version": "character-submission-capture-v1",
        "composition": json.loads(composition.to_json()),
        "draft": {
            "composition_id": draft.composition_id,
            "composition_revision": draft.composition_revision,
            "scenario_id": draft.scenario_id,
            "lexical_occurrences": [
                {
                    "id": item.lexical_occurrence_id,
                    "character_occurrence_ids": list(item.character_occurrence_ids),
                    "source_text_span_id": item.source_text_span_id,
                }
                for item in draft.lexical_occurrences
            ],
            "particle_occurrences": [
                {
                    "id": item.particle_occurrence_id,
                    "character_occurrence_ids": list(item.character_occurrence_ids),
                    "slot_id": item.slot_id,
                    "host_lexical_occurrence_id": item.host_lexical_occurrence_id,
                    "source_text_span_id": item.source_text_span_id,
                }
                for item in draft.particle_occurrences
            ],
            "construction_order": list(draft.construction_order),
        },
        "profile": {
            "scenario_id": profile.scenario_id,
            "profile_version": profile.profile_version,
            "particle_slots": [
                {
                    "slot_id": item.slot_id,
                    "allowed_surfaces": list(item.allowed_surfaces),
                    "required": item.required,
                }
                for item in profile.particle_slots
            ],
        },
        "definitions": [
            {
                "id": item.character_definition_id,
                "surface": item.surface,
                "category": item.category.value,
                "unicode_policy_version": item.unicode_policy_version,
            }
            for item in definitions
        ],
        "source_records": [
            {
                "id": item.source_record_id,
                "scenario_id": item.scenario_id,
                "character_definition_id": item.character_definition_id,
                "source_type": item.source_type.value,
                "scenario_version": item.scenario_version,
            }
            for item in source_records
        ],
        "scope": {
            "scenario_id": scope.scenario_id,
            "captured_context_digest": scope.captured_context_digest,
            "captured_intent_digest": scope.captured_intent_digest,
            "context_id": scope.context_id,
            "intent_id": scope.intent_id,
            "context_profile_version": scope.context_profile_version,
            "intent_profile_version": scope.intent_profile_version,
            "context_completeness": scope.context_completeness.value,
            "intent_completeness": scope.intent_completeness.value,
            "registry_record_id": scope.registry_record_id,
            "registry_schema_version": scope.registry_schema_version,
            "context_raw_profile_version": scope.context_raw_profile_version,
            "intent_raw_profile_version": scope.intent_raw_profile_version,
            "context_digest_matched": scope.context_digest_matched,
            "intent_digest_matched": scope.intent_digest_matched,
        },
    }


def _digest_payload(payload: dict[str, object]) -> str:
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class CharacterSubmissionCapture:
    composition: CompositionOutput
    draft: CharacterConstructionDraft
    profile: CharacterConstructionProfile
    definitions: tuple[CharacterDefinition, ...]
    source_records: tuple[CharacterSourceRecord, ...]
    scope: ResolvedScopeBinding
    capture_digest: str

    def __post_init__(self) -> None:
        if not isinstance(self.composition, CompositionOutput):
            raise CharacterSubmissionCaptureError("composition must be CompositionOutput")
        if not isinstance(self.draft, CharacterConstructionDraft):
            raise CharacterSubmissionCaptureError("draft must be CharacterConstructionDraft")
        if not isinstance(self.profile, CharacterConstructionProfile):
            raise CharacterSubmissionCaptureError("profile must be CharacterConstructionProfile")
        if not isinstance(self.scope, ResolvedScopeBinding):
            raise CharacterSubmissionCaptureError("scope must be ResolvedScopeBinding")
        if not isinstance(self.definitions, tuple) or any(
            not isinstance(item, CharacterDefinition) for item in self.definitions
        ):
            raise CharacterSubmissionCaptureError("definitions must be an immutable tuple")
        if not isinstance(self.source_records, tuple) or any(
            not isinstance(item, CharacterSourceRecord) for item in self.source_records
        ):
            raise CharacterSubmissionCaptureError("source_records must be an immutable tuple")
        if (
            self.draft.composition_id != self.composition.composition_id
            or self.draft.composition_revision != self.composition.composition_revision
            or self.draft.scenario_id != self.composition.scenario_id
            or self.profile.scenario_id != self.composition.scenario_id
            or self.scope.scenario_id != self.composition.scenario_id
        ):
            raise CharacterSubmissionCaptureError(
                "Composition, draft, profile, and scope must target the exact Scenario and Composition revision"
            )
        definition_ids = [item.character_definition_id for item in self.definitions]
        source_ids = [item.source_record_id for item in self.source_records]
        if len(definition_ids) != len(set(definition_ids)) or len(source_ids) != len(set(source_ids)):
            raise CharacterSubmissionCaptureError("captured definition and source record IDs must be unique")
        if not isinstance(self.capture_digest, str) or len(self.capture_digest) != 64 or any(
            ch not in "0123456789abcdef" for ch in self.capture_digest
        ):
            raise CharacterSubmissionCaptureError("capture_digest must be a lowercase SHA-256 digest")
        expected = _digest_payload(_capture_payload(
            self.composition, self.draft, self.profile, self.definitions, self.source_records, self.scope
        ))
        if self.capture_digest != expected:
            raise CharacterSubmissionCaptureError("capture_digest does not match captured immutable inputs")

    @property
    def definitions_by_id(self) -> Mapping[str, CharacterDefinition]:
        return MappingProxyType({item.character_definition_id: item for item in self.definitions})

    @property
    def source_records_by_id(self) -> Mapping[str, CharacterSourceRecord]:
        return MappingProxyType({item.source_record_id: item for item in self.source_records})


class CharacterSubmissionCaptureAdapter:
    """Capture only immutable domain records; never retain caller-owned mappings."""

    def capture(
        self,
        composition: CompositionOutput,
        draft: CharacterConstructionDraft,
        profile: CharacterConstructionProfile,
        definitions: Mapping[str, CharacterDefinition],
        source_records: Mapping[str, CharacterSourceRecord],
        scope: ResolvedScopeBinding,
    ) -> CharacterSubmissionCapture:
        if not isinstance(definitions, Mapping) or not isinstance(source_records, Mapping):
            raise CharacterSubmissionCaptureError("definitions and source_records must be mappings")
        if not isinstance(composition, CompositionOutput):
            raise CharacterSubmissionCaptureError("composition must be CompositionOutput")
        if not isinstance(draft, CharacterConstructionDraft):
            raise CharacterSubmissionCaptureError("draft must be CharacterConstructionDraft")
        if not isinstance(profile, CharacterConstructionProfile):
            raise CharacterSubmissionCaptureError("profile must be CharacterConstructionProfile")
        if not isinstance(scope, ResolvedScopeBinding):
            raise CharacterSubmissionCaptureError("scope must be ResolvedScopeBinding")
        if any(not isinstance(item, CharacterDefinition) for item in definitions.values()):
            raise CharacterSubmissionCaptureError("definitions contains a non-CharacterDefinition value")
        if any(not isinstance(item, CharacterSourceRecord) for item in source_records.values()):
            raise CharacterSubmissionCaptureError("source_records contains a non-CharacterSourceRecord value")
        copied_definitions = tuple(
            sorted(definitions.values(), key=lambda item: item.character_definition_id)
        )
        copied_sources = tuple(
            sorted(source_records.values(), key=lambda item: item.source_record_id)
        )
        if any(key != value.character_definition_id for key, value in definitions.items()):
            raise CharacterSubmissionCaptureError("definition mapping keys must match definition IDs")
        if any(key != value.source_record_id for key, value in source_records.items()):
            raise CharacterSubmissionCaptureError("source mapping keys must match source record IDs")
        payload = _capture_payload(
            composition, draft, profile, copied_definitions, copied_sources, scope
        )
        return CharacterSubmissionCapture(
            composition=composition,
            draft=draft,
            profile=profile,
            definitions=copied_definitions,
            source_records=copied_sources,
            scope=scope,
            capture_digest=_digest_payload(payload),
        )


@dataclass(frozen=True)
class CharacterSubmissionPipelineResult:
    capture_digest: str
    construction: CharacterConstructionResult
    snapshot: CharacterSnapshotAssemblyResult

    def __post_init__(self) -> None:
        if not isinstance(self.capture_digest, str) or len(self.capture_digest) != 64:
            raise CharacterSubmissionCaptureError("pipeline result requires a capture digest")
        if not isinstance(self.construction, CharacterConstructionResult):
            raise CharacterSubmissionCaptureError("construction result has invalid type")
        if not isinstance(self.snapshot, CharacterSnapshotAssemblyResult):
            raise CharacterSubmissionCaptureError("snapshot result has invalid type")


class CharacterSubmissionPipeline:
    """Run deterministic Character mapping and S5.0 assembly from one frozen capture."""

    def __init__(self) -> None:
        self._construction = CharacterConstructionAdapter()
        self._snapshot = CharacterSubmissionSnapshotAdapter()

    def execute(self, capture: CharacterSubmissionCapture) -> CharacterSubmissionPipelineResult:
        if not isinstance(capture, CharacterSubmissionCapture):
            raise CharacterSubmissionCaptureError("capture must be CharacterSubmissionCapture")
        construction = self._construction.build(
            capture.composition,
            capture.draft,
            capture.profile,
            capture.definitions_by_id,
            capture.source_records_by_id,
        )
        snapshot = self._snapshot.build(construction, capture.scope)
        return CharacterSubmissionPipelineResult(
            capture_digest=capture.capture_digest,
            construction=construction,
            snapshot=snapshot,
        )
