"""Strict JSON repository for the separate Context/Intent Scope Registry."""
from __future__ import annotations

import json
from pathlib import Path

from src.game.character_construction.scope_binding import (
    CharacterScopeBindingError,
    ScenarioScopeRegistryRecord,
    ScopeProfileBinding,
)
from src.game.language_evaluation.c2_contracts import ProfileCompleteness

DEFAULT_SCOPE_REGISTRY = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "evaluation_scope_registry"
    / "registry.json"
)


class ScenarioScopeRegistryRepositoryError(ValueError):
    """Raised when the Scope Registry catalog is malformed or ambiguous."""


class ScenarioScopeRegistryRepository:
    ROOT_KEYS = {"schema_version", "registry_schema_version", "records"}
    RECORD_KEYS = {
        "record_id", "scenario_id", "context_digest", "intent_digest",
        "context", "intent", "provenance",
    }
    PROFILE_KEYS = {"profile_id", "raw_profile_version", "completeness"}

    def __init__(self, path: str | Path = DEFAULT_SCOPE_REGISTRY) -> None:
        self.path = Path(path)
        self._records: tuple[ScenarioScopeRegistryRecord, ...] | None = None
        self._registry_schema_version: str | None = None

    @property
    def registry_schema_version(self) -> str:
        self.load()
        assert self._registry_schema_version is not None
        return self._registry_schema_version

    def load(self) -> tuple[ScenarioScopeRegistryRecord, ...]:
        if self._records is not None:
            return self._records
        try:
            root = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise ScenarioScopeRegistryRepositoryError(
                f"Could not read Scenario Scope Registry: {self.path}"
            ) from exc
        except json.JSONDecodeError as exc:
            raise ScenarioScopeRegistryRepositoryError(
                f"Invalid Scope Registry JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ) from exc

        if not isinstance(root, dict) or set(root) != self.ROOT_KEYS:
            raise ScenarioScopeRegistryRepositoryError(
                "Scope Registry root must contain exactly schema_version, registry_schema_version, and records"
            )
        if type(root["schema_version"]) is not int or root["schema_version"] != 1:
            raise ScenarioScopeRegistryRepositoryError("Unsupported Scope Registry schema_version")
        registry_version = root["registry_schema_version"]
        if not isinstance(registry_version, str) or not registry_version.strip():
            raise ScenarioScopeRegistryRepositoryError("registry_schema_version must be non-empty")
        if not isinstance(root["records"], list):
            raise ScenarioScopeRegistryRepositoryError("records must be an array")

        records: list[ScenarioScopeRegistryRecord] = []
        record_ids: set[str] = set()
        scenario_ids: set[str] = set()
        for index, item in enumerate(root["records"]):
            try:
                record = self._parse_record(item, registry_version)
            except (CharacterScopeBindingError, TypeError, ValueError, KeyError) as exc:
                raise ScenarioScopeRegistryRepositoryError(
                    f"Invalid Scope Registry record at index {index}: {exc}"
                ) from exc
            if record.record_id in record_ids:
                raise ScenarioScopeRegistryRepositoryError(
                    f"Duplicate Scope Registry record_id at index {index}: {record.record_id!r}"
                )
            if record.scenario_id in scenario_ids:
                raise ScenarioScopeRegistryRepositoryError(
                    f"Duplicate active Scope Registry scenario_id at index {index}: {record.scenario_id!r}"
                )
            record_ids.add(record.record_id)
            scenario_ids.add(record.scenario_id)
            records.append(record)

        self._registry_schema_version = registry_version
        self._records = tuple(records)
        return self._records

    def get(self, scenario_id: str) -> ScenarioScopeRegistryRecord | None:
        if not isinstance(scenario_id, str) or not scenario_id.strip():
            raise ScenarioScopeRegistryRepositoryError("scenario_id must be non-empty")
        return next((item for item in self.load() if item.scenario_id == scenario_id), None)

    @classmethod
    def _parse_record(cls, item: object, registry_version: str) -> ScenarioScopeRegistryRecord:
        if not isinstance(item, dict) or set(item) != cls.RECORD_KEYS:
            raise ScenarioScopeRegistryRepositoryError(
                "record must contain exactly record_id, scenario_id, context_digest, intent_digest, context, intent, and provenance"
            )
        return ScenarioScopeRegistryRecord(
            record_id=item["record_id"],
            scenario_id=item["scenario_id"],
            registry_schema_version=registry_version,
            context_digest=item["context_digest"],
            intent_digest=item["intent_digest"],
            context=cls._parse_profile(item["context"]),
            intent=cls._parse_profile(item["intent"]),
            provenance=item["provenance"],
        )

    @classmethod
    def _parse_profile(cls, item: object) -> ScopeProfileBinding:
        if not isinstance(item, dict) or set(item) != cls.PROFILE_KEYS:
            raise ScenarioScopeRegistryRepositoryError(
                "scope profile must contain exactly profile_id, raw_profile_version, and completeness"
            )
        try:
            completeness = ProfileCompleteness(item["completeness"])
        except (TypeError, ValueError) as exc:
            raise ScenarioScopeRegistryRepositoryError("invalid scope completeness value") from exc
        return ScopeProfileBinding(
            profile_id=item["profile_id"],
            raw_profile_version=item["raw_profile_version"],
            completeness=completeness,
        )
