"""JSON repository for GameScenario records; independent of SentenceRepository."""
from __future__ import annotations

import json
from pathlib import Path

from src.game.scenario_model import GameScenario, ScenarioDataError
from src.game.scenario_validator import ScenarioValidator

DEFAULT_SCENARIO_DATASET = Path(__file__).resolve().parents[2] / "data" / "game_scenarios" / "n5_scenarios.json"


class ScenarioRepositoryError(ValueError):
    """Raised when scenario data cannot be read, parsed, or validated."""


class ScenarioRepository:
    def __init__(self, path: str | Path = DEFAULT_SCENARIO_DATASET, *, require_ready: bool = True):
        self.path = Path(path)
        self.require_ready = require_ready
        self._scenarios: tuple[GameScenario, ...] | None = None

    def load(self) -> list[GameScenario]:
        if self._scenarios is not None: return list(self._scenarios)
        try:
            root = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise ScenarioRepositoryError(f"Could not read scenario dataset: {self.path}") from exc
        except json.JSONDecodeError as exc:
            raise ScenarioRepositoryError(f"Invalid JSON in scenario dataset: {self.path}: {exc.msg}") from exc
        if not isinstance(root, dict) or set(root) != {"schema_version", "scenarios"}:
            raise ScenarioRepositoryError("Scenario dataset root must contain schema_version and scenarios")
        if type(root["schema_version"]) is not int or root["schema_version"] != 1:
            raise ScenarioRepositoryError(f"Unsupported dataset schema_version: {root.get('schema_version')!r}")
        if not isinstance(root["scenarios"], list):
            raise ScenarioRepositoryError("scenarios must be an array")
        records: list[GameScenario] = []
        seen: set[str] = set()
        validator = ScenarioValidator()
        for index, item in enumerate(root["scenarios"]):
            try:
                scenario = GameScenario.from_dict(item)
            except (ScenarioDataError, TypeError, ValueError) as exc:
                raise ScenarioRepositoryError(f"Invalid scenario at index {index}: {exc}") from exc
            if scenario.scenario_id in seen:
                raise ScenarioRepositoryError(f"Duplicate scenario_id at index {index}: {scenario.scenario_id!r}")
            seen.add(scenario.scenario_id)
            result = validator.validate(scenario)
            if result.errors:
                raise ScenarioRepositoryError(f"Invalid scenario {scenario.scenario_id!r}: {'; '.join(result.errors)}")
            if self.require_ready and not result.is_ready:
                raise ScenarioRepositoryError(f"Scenario {scenario.scenario_id!r} is not ready: {'; '.join(result.warnings)}")
            records.append(scenario)
        self._scenarios = tuple(records)
        return list(records)

    def get(self, scenario_id: str) -> GameScenario | None:
        return next((s for s in self.load() if s.scenario_id == scenario_id), None)

    def filter(self, *, jlpt_level: str | None = None, category: str | None = None) -> list[GameScenario]:
        return [s for s in self.load() if (jlpt_level is None or s.level == jlpt_level)
                and (category is None or s.category == category)]
