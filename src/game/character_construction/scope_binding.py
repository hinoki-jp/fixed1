"""Canonical Context/Intent scope binding for Character Construction snapshots.

This module resolves evaluation scope metadata only. It does not evaluate language,
load evidence, mutate Scenario Schema v1, or call S5.3.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Mapping

from src.game.language_evaluation.c2_contracts import ProfileCompleteness


class CharacterScopeBindingError(ValueError):
    """Invalid scope registry record or captured Scenario payload."""


def canonical_scenario_object_digest(value: Mapping) -> str:
    """Digest one exact captured Scenario object using the C2.4 canonical JSON rules."""
    if not isinstance(value, Mapping):
        raise CharacterScopeBindingError("captured scope object must be a mapping")
    try:
        encoded = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise CharacterScopeBindingError("scope object is not canonical JSON data") from exc
    return hashlib.sha256(encoded).hexdigest()


def qualify_scope_profile_version(registry_schema_version: str, raw_profile_version: str) -> str:
    """Return the deterministic C2.4 qualified profile-version token."""
    for name, value in (
        ("registry_schema_version", registry_schema_version),
        ("raw_profile_version", raw_profile_version),
    ):
        if not isinstance(value, str) or not value.strip():
            raise CharacterScopeBindingError(f"{name} must be non-empty")
    canonical = json.dumps(
        [registry_schema_version, raw_profile_version],
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return f"scope-binding-version-v1:{digest}"


@dataclass(frozen=True)
class ScopeProfileBinding:
    profile_id: str | None
    raw_profile_version: str | None
    completeness: ProfileCompleteness

    def __post_init__(self) -> None:
        if not isinstance(self.completeness, ProfileCompleteness):
            raise CharacterScopeBindingError("completeness must be ProfileCompleteness")
        if (self.profile_id is None) != (self.raw_profile_version is None):
            raise CharacterScopeBindingError("profile_id and raw_profile_version must be supplied together")
        for name in ("profile_id", "raw_profile_version"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise CharacterScopeBindingError(f"{name} must be non-empty when supplied")
        if self.completeness is ProfileCompleteness.COMPLETE:
            if self.profile_id is None or self.raw_profile_version is None:
                raise CharacterScopeBindingError("COMPLETE scope requires profile ID and raw version")


@dataclass(frozen=True)
class ScenarioScopeRegistryRecord:
    record_id: str
    scenario_id: str
    registry_schema_version: str
    context_digest: str
    intent_digest: str
    context: ScopeProfileBinding
    intent: ScopeProfileBinding
    provenance: str

    def __post_init__(self) -> None:
        for name in (
            "record_id", "scenario_id", "registry_schema_version",
            "context_digest", "intent_digest", "provenance",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CharacterScopeBindingError(f"{name} must be non-empty")
        for name in ("context_digest", "intent_digest"):
            value = getattr(self, name)
            if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
                raise CharacterScopeBindingError(f"{name} must be a lowercase SHA-256 hex digest")
        if not isinstance(self.context, ScopeProfileBinding) or not isinstance(self.intent, ScopeProfileBinding):
            raise CharacterScopeBindingError("context and intent must be ScopeProfileBinding records")


@dataclass(frozen=True)
class ResolvedScopeBinding:
    scenario_id: str
    captured_context_digest: str
    captured_intent_digest: str
    context_id: str | None
    intent_id: str | None
    context_profile_version: str | None
    intent_profile_version: str | None
    context_completeness: ProfileCompleteness
    intent_completeness: ProfileCompleteness
    registry_record_id: str | None
    registry_schema_version: str | None
    context_raw_profile_version: str | None
    intent_raw_profile_version: str | None
    context_digest_matched: bool
    intent_digest_matched: bool

    def __post_init__(self) -> None:
        if not isinstance(self.scenario_id, str) or not self.scenario_id.strip():
            raise CharacterScopeBindingError("scenario_id must be non-empty")
        for name in ("captured_context_digest", "captured_intent_digest"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) != 64:
                raise CharacterScopeBindingError(f"{name} must be a SHA-256 digest")
        for name in ("context_completeness", "intent_completeness"):
            if not isinstance(getattr(self, name), ProfileCompleteness):
                raise CharacterScopeBindingError(f"{name} must be ProfileCompleteness")
        for name in (
            "context_id", "intent_id", "context_profile_version", "intent_profile_version",
            "registry_record_id", "registry_schema_version",
            "context_raw_profile_version", "intent_raw_profile_version",
        ):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise CharacterScopeBindingError(f"{name} must be non-empty when supplied")
        if type(self.context_digest_matched) is not bool or type(self.intent_digest_matched) is not bool:
            raise CharacterScopeBindingError("digest match flags must be bool")


class CharacterScenarioScopeResolver:
    """Resolve Context and Intent independently against the exact captured Scenario objects."""

    def resolve(
        self,
        scenario_id: str,
        captured_context: Mapping,
        captured_intent: Mapping,
        record: ScenarioScopeRegistryRecord | None,
    ) -> ResolvedScopeBinding:
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise CharacterScopeBindingError("scenario_id must be non-empty")
        context_digest = canonical_scenario_object_digest(captured_context)
        intent_digest = canonical_scenario_object_digest(captured_intent)

        if record is None or record.scenario_id != scenario_id:
            return self._unbound(scenario_id, context_digest, intent_digest)

        context_matches = record.context_digest == context_digest
        intent_matches = record.intent_digest == intent_digest
        context = record.context if context_matches else ScopeProfileBinding(
            None, None, ProfileCompleteness.NOT_DEFINED
        )
        intent = record.intent if intent_matches else ScopeProfileBinding(
            None, None, ProfileCompleteness.NOT_DEFINED
        )
        return ResolvedScopeBinding(
            scenario_id=scenario_id,
            captured_context_digest=context_digest,
            captured_intent_digest=intent_digest,
            context_id=context.profile_id,
            intent_id=intent.profile_id,
            context_profile_version=(
                qualify_scope_profile_version(record.registry_schema_version, context.raw_profile_version)
                if context.completeness is ProfileCompleteness.COMPLETE else None
            ),
            intent_profile_version=(
                qualify_scope_profile_version(record.registry_schema_version, intent.raw_profile_version)
                if intent.completeness is ProfileCompleteness.COMPLETE else None
            ),
            context_completeness=context.completeness,
            intent_completeness=intent.completeness,
            registry_record_id=record.record_id,
            registry_schema_version=record.registry_schema_version,
            context_raw_profile_version=context.raw_profile_version,
            intent_raw_profile_version=intent.raw_profile_version,
            context_digest_matched=context_matches,
            intent_digest_matched=intent_matches,
        )

    @staticmethod
    def _unbound(scenario_id: str, context_digest: str, intent_digest: str) -> ResolvedScopeBinding:
        return ResolvedScopeBinding(
            scenario_id=scenario_id,
            captured_context_digest=context_digest,
            captured_intent_digest=intent_digest,
            context_id=None,
            intent_id=None,
            context_profile_version=None,
            intent_profile_version=None,
            context_completeness=ProfileCompleteness.NOT_DEFINED,
            intent_completeness=ProfileCompleteness.NOT_DEFINED,
            registry_record_id=None,
            registry_schema_version=None,
            context_raw_profile_version=None,
            intent_raw_profile_version=None,
            context_digest_matched=False,
            intent_digest_matched=False,
        )
