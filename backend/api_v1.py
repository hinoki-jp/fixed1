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
        if game_mode == "demo":
            # Demo submissions are persisted, but never presented as reviewed language results.
            return {
                "evaluation_status": "unverified",
                "dimensions": {key: {"status": "Unverified", "confidence": "low",
                                     "feedback": "Demo content has not completed Japanese language review.",
                                     "evidence": []} for key in DIMENSIONS},
                "feedback": {"language": "en", "summary": "Demo submission saved. Language evaluation was not run.",
                             "meaning": "", "natural_alternative": ""},
                "warnings": ["Demo content is pending human Japanese review; this is not a correctness judgment."],
                "evidence": {"dictionary_available": False, "gemini": None},
            }
        approved = [a for a in scenario["target_answers"] if a.get("review_status") == "approved"]
        exact = next((a for a in approved if a["surface"] == sentence), None)
        reviewed = next((item for item in scenario.get("reviewed_cases", [])
                         if isinstance(item, dict) and item.get("review_status") == "approved"
                         and item.get("surface") == sentence), None)
        warnings: list[str] = []
        analyzed_tokens: list[dict[str, Any]] = []
        dictionary_entries: list[dict[str, Any]] = []
        try:
            analyzed_tokens, dictionary_entries = self.dictionary_service_factory().analyze_and_lookup(sentence)
        except AnalyzerUnavailable:
            warnings.append("SudachiPy or the shared Dictionary Lookup runtime is unavailable; dictionary analysis was skipped.")
        except Exception:
            warnings.append("Jitendex lookup was unavailable for this evaluation.")
        try:
            raw = self.evaluator(
                sentence,
                situation=scenario["situation"],
                prompt=scenario["prompt"],
                accepted_answers=[answer["surface"] for answer in approved],
                analyzed_tokens=analyzed_tokens,
                dictionary_entries=dictionary_entries,
            )
        except Exception as exc:
            code = getattr(exc, "code", "evaluation_unavailable")
            message = getattr(exc, "message", "Evaluation service is unavailable.")
            status = getattr(exc, "http_status", 503)
            raise ApiV1Error(status, code, message) from exc
        completion = raw["completion"]
        evidence_case = exact or reviewed
        dimensions = {}
        for key in DIMENSIONS:
            model_result = raw["dimensions"][key]
            verified = completion == "complete"
            # A specifically approved accepted answer is stronger evidence than
            # Gemini's independent completion guess, so the model cannot
            # downgrade a reviewed answer to incomplete or Needs improvement.
            status = "Good" if exact else (
                reviewed.get("dimensions", {}).get(key, {}).get("status", "Unverified")
                if reviewed and verified else "Unverified"
            )
            dimensions[key] = {
                "status": status,
                "confidence": "high" if exact else (model_result["confidence"] if reviewed else "low"),
                "feedback": (str(model_result["feedback_th"]) or "Matches a reviewed accepted answer."),
                "advisory_model_status": model_result["status"],
                "evidence": ([{"type": "accepted_answer", "answer_id": exact["answer_id"]}]
                             if exact else ([{"type": "reviewed_case"}] if reviewed else [])),
            }
        return {
            "evaluation_status": "completed" if exact else ("incomplete" if completion == "incomplete" else
                                 ("completed" if evidence_case and completion == "complete" else "unverified")),
            "dimensions": dimensions,
            "feedback": {"language": "th", "summary": str(raw.get("feedback_th", "")),
                         "meaning": str(raw.get("meaning_th", "")),
                         "natural_alternative": str(raw.get("natural_alternative", ""))},
            "warnings": warnings + list(raw.get("warnings", [])) + ([] if evidence_case else
                ["No approved answer or reviewed case matches this response; language dimensions remain Unverified."]),
            "evidence": {"accepted_answer_id": exact["answer_id"] if exact else None,
                         "dictionary_entry_ids": [str(entry.get("entry_id", "")) for entry in dictionary_entries],
                         "dictionary_available": bool(dictionary_entries),
                         "gemini": raw},
        }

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

