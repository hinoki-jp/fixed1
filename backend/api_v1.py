"""Versioned session and segment API used by the Godot client."""

from __future__ import annotations

import datetime as dt
import json
import random
import uuid
from typing import Any

from content_repository import ContentError, JsonContentRepository
from play_history import PlayHistoryRepository
from sentence_analyzer import AnalyzerUnavailable
from shared_dictionary import SharedDictionaryService


CONTRACT_VERSION = "1.0"
DIMENSIONS = ("grammar", "naturalness", "context", "meaning")
DIMENSION_STATUSES = {"Good", "Acceptable", "Needs improvement", "Unverified"}


class ApiV1Service:
    def __init__(self, content: JsonContentRepository, history: PlayHistoryRepository, evaluator,
                 dictionary_service_factory=SharedDictionaryService):
        self.content = content
        self.history = history
        self.evaluator = evaluator
        self.dictionary_service_factory = dictionary_service_factory

    def create_session(self, level: str | None = None, game_mode: str = "scenario") -> dict[str, Any]:
        if game_mode not in ("scenario", "demo"):
            raise ApiV1Error(400, "invalid_request", "Unsupported game_mode.")
        scenarios = self.content.list_demo(level) if game_mode == "demo" else self.content.list_ready(level)
        if not scenarios:
            raise ApiV1Error(503, "content_unavailable", "No ready game scenario is available.")
        scenario = random.SystemRandom().choice(scenarios)
        session_id = str(uuid.uuid4())
        gameplay = self.content.gameplay_view(scenario, session_id, game_mode)
        self.history.create_session({
            "session_id": session_id,
            "scenario_id": scenario["scenario_id"],
            "scenario_revision": scenario["revision"],
            "game_mode": game_mode,
            "prompt_snapshot": json.dumps({
                "situation": scenario["situation"], "prompt": scenario["prompt"]
            }, ensure_ascii=False),
        }, gameplay["token_supply"])
        return gameplay

    def evaluate_segment(self, body: Any) -> tuple[dict[str, Any], bool]:
        request_id = body.get("request_id") if isinstance(body, dict) else None
        if not isinstance(body, dict) or body.get("contract_version") != CONTRACT_VERSION:
            raise ApiV1Error(400, "invalid_request", "Unsupported or missing contract_version.")
        for key in ("request_id", "session_id", "scenario_id", "game_mode"):
            if not isinstance(body.get(key), str) or not body[key].strip():
                raise ApiV1Error(400, "invalid_request", f"{key} is required.")
        if not isinstance(request_id, str) or len(request_id) > 128:
            raise ApiV1Error(400, "invalid_request", "request_id is invalid.")
        if body.get("game_mode") not in ("scenario", "demo"):
            raise ApiV1Error(400, "invalid_request", "Unsupported game_mode.")
        segment_id = body.get("segment_id")
        if not isinstance(segment_id, int) or isinstance(segment_id, bool) or segment_id < 1:
            raise ApiV1Error(400, "invalid_request", "segment_id is invalid.")
        token_sequence = body.get("constructed_token_sequence")
        if not isinstance(token_sequence, list) or not token_sequence:
            raise ApiV1Error(400, "invalid_request", "constructed_token_sequence must not be empty.")
        if len(token_sequence) > 2000:
            raise ApiV1Error(400, "invalid_request", "Token sequence is too long.")
        normalized: list[dict[str, Any]] = []
        for index, value in enumerate(token_sequence):
            if not isinstance(value, dict) or not isinstance(value.get("token_instance_id"), str):
                raise ApiV1Error(400, "invalid_request", "Every token must have a token_instance_id.")
            normalized.append({"token_instance_id": value["token_instance_id"], "position": index})
        if len({item["token_instance_id"] for item in normalized}) != len(normalized):
            raise ApiV1Error(400, "invalid_request", "Token IDs must be unique within a segment.")
        session = self.history.get_session(body["session_id"])
        if not session or session["scenario_id"] != body["scenario_id"]:
            raise ApiV1Error(404, "session_not_found", "Session or scenario was not found.")
        if body["game_mode"] != session["game_mode"]:
            raise ApiV1Error(409, "game_mode_mismatch", "Submission mode does not match its session.")
        scenario = self.content.get_revision(session["scenario_id"], session["scenario_revision"],
                                             allow_pending=session["game_mode"] == "demo")
        if scenario is None:
            raise ApiV1Error(409, "content_revision_unavailable", "Session content revision is unavailable.")
        # Only the exact IDs issued for this session can determine submitted text.
        # Session-issued IDs are persisted and authoritative.
        issued = self.history.get_issued_tokens(session["session_id"])
        issued_map = {item["token_instance_id"]: item for item in issued}
        if any(item["token_instance_id"] not in issued_map for item in normalized):
            raise ApiV1Error(422, "invalid_token", "A token was not issued to this session.")
        for item in normalized:
            item["text"] = issued_map[item["token_instance_id"]]["display_text"]
        sentence = "".join(item["text"] for item in normalized)
        submitted_at = body.get("submitted_at")
        if not isinstance(submitted_at, str) or not submitted_at.strip():
            submitted_at = dt.datetime.now(dt.timezone.utc).isoformat()
        assignments = body.get("particle_assignments", [])
        if not isinstance(assignments, list):
            raise ApiV1Error(400, "invalid_request", "particle_assignments must be an array.")
        payload_for_hash = dict(body)
        payload_for_hash["constructed_token_sequence"] = normalized
        record = {
            "play_id": str(uuid.uuid4()), "request_id": request_id,
            "session_id": session["session_id"], "scenario_id": session["scenario_id"],
            "scenario_revision": session["scenario_revision"], "segment_id": segment_id,
            "game_mode": body["game_mode"], "submitted_at": submitted_at,
            "prompt_snapshot": session["prompt_snapshot"], "constructed_sentence": sentence,
            "token_sequence": normalized, "particle_assignments": assignments,
            "source_refs": [source for answer in scenario["target_answers"]
                            for source in answer.get("source_refs", [])],
            "jitendex_refs": [entry for answer in scenario["target_answers"]
                              for entry in answer.get("jitendex_entry_refs", [])],
            "request_payload": payload_for_hash,
        }
        try:
            saved, created = self.history.create_pending_and_consume(record)
        except ValueError as exc:
            raise ApiV1Error(409, "idempotency_conflict", str(exc)) from exc
        if not created:
            if saved["processing_status"] == "failed":
                try:
                    saved = self.history.reset_for_retry(request_id, payload_for_hash) or saved
                except ValueError as exc:
                    raise ApiV1Error(409, "idempotency_conflict", str(exc)) from exc
                if saved["processing_status"] == "pending":
                    created = True
            if not created:
                return self._response(saved), saved["processing_status"] == "pending"
        try:
            result = self._evaluate(scenario, sentence, session["game_mode"])
            saved = self.history.finish(request_id, "completed", evaluation=result)
        except ApiV1Error as exc:
            saved = self.history.finish(request_id, "failed", error={
                "code": exc.code, "message": exc.message, "retryable": exc.http_status in (429, 502, 503, 504),
            })
            raise
        return self._response(saved), False

    def _evaluate(self, scenario: dict[str, Any], sentence: str, game_mode: str = "scenario") -> dict[str, Any]:
        try:
            # Game evaluation always uses the dedicated Turso + Gemini
            # Translate & Explain workflow, independent of human review status.
            return self.evaluator(sentence)
        except Exception as exc:
            code = getattr(exc, "code", "evaluation_unavailable")
            message = getattr(exc, "message", "Evaluation service is unavailable.")
            status = getattr(exc, "http_status", 503)
            raise ApiV1Error(status, code, message) from exc

    @staticmethod
    def _response(record: dict[str, Any]) -> dict[str, Any]:
        evaluation = record.get("evaluation")
        return {
            "contract_version": CONTRACT_VERSION,
            "request_id": record["request_id"],
            "evaluation_id": record["play_id"],
            "session_id": record["session_id"],
            "scenario_id": record["scenario_id"],
            "segment_id": record["segment_id"],
            "constructed_sentence": record["constructed_sentence"],
            "processing_status": record["processing_status"],
            "persistence_status": record["persistence_status"],
            "result": evaluation,
            "error": record.get("error"),
        }


class ApiV1Error(Exception):
    def __init__(self, http_status: int, code: str, message: str):
        super().__init__(message)
        self.http_status = http_status
        self.code = code
        self.message = message

