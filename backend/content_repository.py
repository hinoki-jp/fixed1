"""Read-only loader and validator for private game-content JSON files."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


CONTENT_SCHEMA_VERSION = "1.0"


class ContentError(ValueError):
    pass


class JsonContentRepository:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def list_ready(self, level: str | None = None) -> list[dict[str, Any]]:
        manifest_path = self.root / "manifest.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ContentError("Game content manifest is unavailable or invalid") from exc
        if manifest.get("content_schema_version") != CONTENT_SCHEMA_VERSION:
            raise ContentError("Unsupported game content schema version")
        scenarios: list[dict[str, Any]] = []
        for item in manifest.get("scenarios", []):
            if not isinstance(item, dict) or item.get("status") != "ready":
                continue
            if level and item.get("level") != level:
                continue
            scenario_id = item.get("scenario_id")
            revision = item.get("revision")
            if not isinstance(scenario_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", scenario_id) \
                    or not isinstance(revision, int):
                continue
            scenario = self.get_revision(scenario_id, revision, manifest_entry=item)
            if scenario is None:
                continue
            if scenario.get("status") == "ready":
                scenarios.append(scenario)
        return scenarios

    def list_demo(self, level: str | None = None) -> list[dict[str, Any]]:
        """Load structurally usable, unreviewed scenarios for a clearly marked demo."""
        try:
            manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ContentError("Game content manifest is unavailable or invalid") from exc
        if manifest.get("content_schema_version") != CONTENT_SCHEMA_VERSION:
            raise ContentError("Unsupported game content schema version")
        scenarios: list[dict[str, Any]] = []
        for item in manifest.get("scenarios", []):
            if not isinstance(item, dict) or item.get("status") != "pending_review":
                continue
            if level and item.get("level") != level:
                continue
            scenario = self.get_revision(item.get("scenario_id", ""), item.get("revision", 0),
                                         manifest_entry=item, allow_pending=True)
            if scenario is not None:
                scenarios.append(scenario)
        return scenarios

    def get_revision(self, scenario_id: str, revision: int,
                     manifest_entry: dict[str, Any] | None = None,
                     allow_pending: bool = False) -> dict[str, Any] | None:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", scenario_id):
            return None
        if manifest_entry is None:
            try:
                manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return None
            manifest_entry = next((item for item in manifest.get("scenarios", [])
                                   if isinstance(item, dict) and item.get("scenario_id") == scenario_id
                                   and item.get("revision") == revision
                                   and item.get("status") in (("ready", "retired", "pending_review") if allow_pending else ("ready", "retired"))), None)
        allowed = ("ready", "retired", "pending_review") if allow_pending else ("ready", "retired")
        if not isinstance(manifest_entry, dict) or manifest_entry.get("status") not in allowed:
            return None
        relative = str(manifest_entry.get("path", f"scenarios/{scenario_id}.json"))
        path = (self.root / relative).resolve()
        if path.parent != (self.root / "scenarios").resolve():
            return None
        try:
            scenario = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if scenario.get("scenario_id") != scenario_id or scenario.get("revision") != revision:
            return None
        if scenario.get("status") not in allowed or not self.validate_scenario(scenario, allow_pending=allow_pending):
            return None
        return scenario

    @staticmethod
    def validate_scenario(value: Any, allow_pending: bool = False) -> bool:
        if not isinstance(value, dict):
            return False
        if value.get("content_schema_version") != CONTENT_SCHEMA_VERSION:
            return False
        allowed = ("ready", "retired", "pending_review") if allow_pending else ("ready", "retired")
        if value.get("status") not in allowed:
            return False
        if not re.fullmatch(r"[A-Za-z0-9_-]+", str(value.get("scenario_id", ""))):
            return False
        if not all(isinstance(value.get(key), str) and value[key].strip() for key in
                   ("scenario_id", "situation", "prompt")):
            return False
        if not isinstance(value.get("revision"), int) or value["revision"] < 1:
            return False
        answers = value.get("target_answers")
        if not isinstance(answers, list) or not answers:
            return False
        answer_ids: set[str] = set()
        for answer in answers:
            if not isinstance(answer, dict):
                return False
            answer_id = answer.get("answer_id")
            surface = answer.get("surface")
            sequence = answer.get("token_sequence")
            status = answer.get("review_status")
            if not isinstance(answer_id, str) or not answer_id or answer_id in answer_ids:
                return False
            answer_ids.add(answer_id)
            if status not in ("pending_review", "reviewed", "approved", "rejected"):
                return False
            if not isinstance(surface, str) or not surface.strip() or not isinstance(sequence, list) \
                    or not sequence or any(not isinstance(token, str) or not token for token in sequence) \
                    or "".join(sequence) != surface:
                return False
            if status == "approved":
                sources = answer.get("source_refs")
                if not isinstance(sources, list) or not sources:
                    return False
                if not isinstance(answer.get("evaluation_evidence"), list) \
                        or not answer["evaluation_evidence"]:
                    return False
                for source in sources:
                    if not isinstance(source, dict) or source.get("provider") != "Tatoeba" \
                            or not source.get("sentence_id") or not source.get("license") or not source.get("url"):
                        return False
        approved = [a for a in answers if isinstance(a, dict)
                    and a.get("review_status") == "approved"
                    and isinstance(a.get("answer_id"), str)
                    and isinstance(a.get("surface"), str) and a["surface"].strip()]
        for answer in approved:
            sequence = answer.get("token_sequence")
            if not isinstance(sequence, list) or not sequence \
                    or any(not isinstance(token, str) or not token for token in sequence) \
                    or "".join(sequence) != answer["surface"]:
                return False
        pending = [a for a in answers if isinstance(a, dict) and a.get("review_status") == "pending_review"]
        return bool(approved or (allow_pending and value.get("status") == "pending_review" and pending))

    @staticmethod
    def build_token_supply(scenario: dict[str, Any], session_id: str, include_pending: bool = False) -> list[dict[str, Any]]:
        """Build the minimal multiset that covers each approved answer.

        Existing game content uses one Japanese Unicode code point per token.
        Tokens are issued in the order of the first approved answer, with only
        additional multiplicity needed by other answers appended.
        """
        answer_statuses = {"approved", "pending_review"} if include_pending else {"approved"}
        answers = [a for a in scenario["target_answers"]
                   if a.get("review_status") in answer_statuses]
        counts_by_answer: list[dict[str, int]] = []
        answer_tokens: list[list[str]] = []
        first_order: list[str] = []
        maximum: dict[str, int] = {}
        for answer in answers:
            counts: dict[str, int] = {}
            tokens = answer.get("token_sequence") or list(answer["surface"])
            answer_tokens.append(tokens)
            for token in tokens:
                counts[token] = counts.get(token, 0) + 1
                if not first_order or token not in first_order:
                    if token not in first_order:
                        first_order.append(token)
            counts_by_answer.append(counts)
            for token, count in counts.items():
                maximum[token] = max(maximum.get(token, 0), count)
        supply: list[dict[str, Any]] = []
        for token in first_order:
            for occurrence in range(maximum[token]):
                supply.append({
                    "token_instance_id": f"{session_id}-tok-{len(supply) + 1:06d}",
                    "token_type": "character",
                    "display_text": token,
                    "supply_index": len(supply),
                })
        for choice in scenario.get("supplementary_choices", []):
            if not isinstance(choice, dict) or choice.get("review_status") != "approved":
                continue
            if choice.get("role") not in ("accepted_choice", "decoy"):
                continue
            choice_tokens = choice.get("token_sequence")
            if not isinstance(choice_tokens, list) or not choice_tokens:
                continue
            if "".join(choice_tokens) != str(choice.get("text", "")):
                raise ContentError("Supplementary choice token_sequence does not match text")
            for token in choice_tokens:
                supply.append({
                    "token_instance_id": f"{session_id}-tok-{len(supply) + 1:06d}",
                    "token_type": "character",
                    "display_text": token,
                    "supply_index": len(supply),
                })
        for counts in counts_by_answer:
            available: dict[str, int] = {}
            for item in supply:
                token = item["display_text"]
                available[token] = available.get(token, 0) + 1
            if any(available.get(token, 0) < count for token, count in counts.items()):
                raise ContentError("Token supply does not cover an approved answer")
        return supply

    @staticmethod
    def gameplay_view(scenario: dict[str, Any], session_id: str, game_mode: str = "scenario") -> dict[str, Any]:
        view = {
            "contract_version": "1.0",
            "session_id": session_id,
            "scenario": {
                "scenario_id": scenario["scenario_id"],
                "revision": scenario["revision"],
                "level": scenario.get("level", "prototype"),
                "situation": scenario["situation"],
                "prompt": scenario["prompt"],
            },
            "token_supply": JsonContentRepository.build_token_supply(
                scenario, session_id, include_pending=game_mode == "demo"),
            "game_mode": game_mode,
        }
        if game_mode == "demo":
            view["demo_notice"] = "DEMO CONTENT — Japanese language review is pending; evaluation is unverified."
        return view

