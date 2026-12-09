import tempfile
import unittest
from pathlib import Path

from api_v1 import ApiV1Error, ApiV1Service
from content_repository import JsonContentRepository
from play_history import PlayHistoryRepository


def scenario():
    return {
        "content_schema_version": "1.0",
        "scenario_id": "fixture_1",
        "revision": 1,
        "level": "test",
        "status": "ready",
        "situation": "A situation",
        "prompt": "Prompt without answer",
        "target_answers": [
            {"answer_id": "a1", "surface": "はは", "token_sequence": ["は", "は"], "review_status": "approved",
             "source_refs": [{"provider": "Tatoeba", "sentence_id": 1, "license": "test", "url": "https://example.test/1"}],
             "evaluation_evidence": [{"type": "manual_review"}]},
            {"answer_id": "a2", "surface": "ははは", "token_sequence": ["は", "は", "は"], "review_status": "approved",
             "source_refs": [{"provider": "Tatoeba", "sentence_id": 2, "license": "test", "url": "https://example.test/2"}],
             "evaluation_evidence": [{"type": "manual_review"}]},
            {"answer_id": "pending", "surface": "はははは", "token_sequence": ["は", "は", "は", "は"],
             "review_status": "pending_review", "source_refs": [], "evaluation_evidence": []},
        ],
        "supplementary_choices": [],
    }


class Phase2FoundationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name) / "content"
        (root / "schema").mkdir(parents=True)
        (root / "scenarios").mkdir()
        import json
        (root / "scenarios" / "fixture_1.json").write_text(json.dumps(scenario()), encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps({
            "content_schema_version": "1.0",
            "scenarios": [{"scenario_id": "fixture_1", "revision": 1,
                           "level": "test", "status": "ready"}],
        }), encoding="utf-8")
        self.content = JsonContentRepository(root)
        self.history = PlayHistoryRepository(Path(self.temp.name) / "play_history.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def test_token_multiset_covers_each_approved_answer_with_distinct_ids(self):
        supply = self.content.build_token_supply(scenario(), "session")
        self.assertEqual([x["display_text"] for x in supply], ["は", "は", "は"])
        self.assertEqual(len({x["token_instance_id"] for x in supply}), 3)
        self.assertTrue(all(x["token_instance_id"].startswith("session-") for x in supply))

    def test_gameplay_view_never_contains_answers_or_translations(self):
        view = self.content.gameplay_view(scenario(), "session")
        self.assertNotIn("target_answers", view)
        self.assertNotIn("translation", str(view))

    def test_pending_review_content_is_not_playable(self):
        value = scenario()
        value["target_answers"] = [{"answer_id": "x", "surface": "文", "token_sequence": ["文"], "review_status": "pending_review"}]
        self.assertFalse(self.content.validate_scenario(value))

    def test_demo_session_keeps_pending_status_and_persists_unverified_without_evaluator(self):
        import json
        manifest = json.loads((self.content.root / "manifest.json").read_text(encoding="utf-8"))
        manifest["scenarios"][0]["status"] = "pending_review"
        (self.content.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        value = scenario()
        value["status"] = "pending_review"
        value["target_answers"] = [value["target_answers"][2]]
        (self.content.root / "scenarios" / "fixture_1.json").write_text(json.dumps(value), encoding="utf-8")
        self.assertFalse(self.content.list_ready())

        def must_not_run(*_args, **_kwargs):
            raise AssertionError("Demo mode must not call Gemini/dictionary evaluation")

        service = ApiV1Service(self.content, self.history, evaluator=must_not_run)
        session = service.create_session("test", game_mode="demo")
        self.assertEqual(session["game_mode"], "demo")
        self.assertIn("DEMO CONTENT", session["demo_notice"])
        self.assertNotIn("target_answers", session)
        self.assertEqual(len({t["token_instance_id"] for t in session["token_supply"]}),
                         len(session["token_supply"]))
        answer = session["token_supply"][:4]
        result, pending = service.evaluate_segment({
            "contract_version": "1.0", "request_id": "demo-1", "session_id": session["session_id"],
            "scenario_id": session["scenario"]["scenario_id"], "segment_id": 1, "game_mode": "demo",
            "submitted_at": "2026-12-09T12:00:00Z",
            "constructed_token_sequence": [{"token_instance_id": t["token_instance_id"]} for t in answer],
        })
        self.assertFalse(pending)
        self.assertEqual(result["processing_status"], "completed")
        self.assertEqual(result["result"]["evaluation_status"], "unverified")
        self.assertEqual({d["status"] for d in result["result"]["dimensions"].values()}, {"Unverified"})
        self.assertEqual(self.history.get_by_request_id("demo-1")["game_mode"], "demo")

    def _session(self):
        return ApiV1Service(self.content, self.history, evaluator=lambda _text: {
            "assessment": "complete", "meaning_th": "meaning", "explanation_th": "explanation"
        }).create_session("test")

    def test_session_issues_persisted_unique_tokens_and_submission_reconstructs_server_text(self):
        service = ApiV1Service(self.content, self.history, evaluator=lambda _text, **_kwargs: {
            "completion": "complete", "meaning_th": "meaning", "feedback_th": "feedback",
            "natural_alternative": "", "warnings": [],
            "dimensions": {key: {"status": "Good", "confidence": "high", "feedback_th": "ok"}
                           for key in ("grammar", "naturalness", "context", "meaning")}
        })
        session = service.create_session("test")
        body = {
            "contract_version": "1.0", "request_id": "request-1",
            "session_id": session["session_id"], "scenario_id": "fixture_1", "segment_id": 1,
            "game_mode": "scenario", "submitted_at": "2026-12-09T00:00:00Z",
            "constructed_token_sequence": [
                {"token_instance_id": item["token_instance_id"]}
                for item in session["token_supply"][:2]
            ],
        }
        response, pending = service.evaluate_segment(body)
        self.assertFalse(pending)
        self.assertEqual(response["constructed_sentence"], "はは")
        self.assertEqual(response["result"]["evaluation_status"], "completed")
        self.assertEqual(self.history.get_by_request_id("request-1")["processing_status"], "completed")

    def test_reused_token_is_rejected_and_retry_returns_original_record(self):
        service = ApiV1Service(self.content, self.history, evaluator=lambda _text, **_kwargs: {
            "completion": "complete", "meaning_th": "meaning", "feedback_th": "feedback",
            "natural_alternative": "", "warnings": [],
            "dimensions": {key: {"status": "Good", "confidence": "high", "feedback_th": "ok"}
                           for key in ("grammar", "naturalness", "context", "meaning")}
        })
        session = service.create_session("test")
        token = session["token_supply"][0]["token_instance_id"]
        body = {"contract_version": "1.0", "request_id": "request-2",
                "session_id": session["session_id"], "scenario_id": "fixture_1", "segment_id": 1,
                "game_mode": "scenario", "submitted_at": "2026-12-09T00:00:00Z",
                "constructed_token_sequence": [{"token_instance_id": token}]}
        first, _ = service.evaluate_segment(body)
        second, _ = service.evaluate_segment(body)
        self.assertEqual(first["evaluation_id"], second["evaluation_id"])
        body["request_id"] = "request-3"
        with self.assertRaises(ApiV1Error):
            service.evaluate_segment(body)

    def test_unknown_token_wrong_session_and_duplicate_instance_ids_are_rejected(self):
        service = ApiV1Service(self.content, self.history, evaluator=lambda *_args, **_kwargs: {})
        session = service.create_session("test")
        base = {"contract_version": "1.0", "request_id": "provenance-check",
                "session_id": session["session_id"], "scenario_id": "fixture_1", "segment_id": 1,
                "game_mode": "scenario", "submitted_at": "2026-12-09T00:00:00Z",
                "constructed_token_sequence": [{"token_instance_id": "unknown-token"}]}
        with self.assertRaises(ApiV1Error) as unknown:
            service.evaluate_segment(base)
        self.assertEqual(unknown.exception.code, "invalid_token")

        wrong_session = dict(base, request_id="wrong-session", session_id="foreign-session")
        with self.assertRaises(ApiV1Error) as missing:
            service.evaluate_segment(wrong_session)
        self.assertEqual(missing.exception.code, "session_not_found")

        issued_id = session["token_supply"][0]["token_instance_id"]
        duplicate = dict(base, request_id="duplicate-token", constructed_token_sequence=[
            {"token_instance_id": issued_id}, {"token_instance_id": issued_id},
        ])
        with self.assertRaises(ApiV1Error) as duplicated:
            service.evaluate_segment(duplicate)
        self.assertEqual(duplicated.exception.code, "invalid_request")

    def test_approved_answer_evidence_cannot_be_downgraded_by_gemini_completion_guess(self):
        class EmptyDictionary:
            def analyze_and_lookup(self, _text):
                return [], []

        result = ApiV1Service(self.content, self.history, evaluator=lambda *_args, **_kwargs: {
            "completion": "incomplete", "meaning_th": "meaning", "feedback_th": "model feedback",
            "natural_alternative": "", "warnings": [],
            "dimensions": {key: {"status": "Needs improvement", "confidence": "low", "feedback_th": "model"}
                           for key in ("grammar", "naturalness", "context", "meaning")},
        }, dictionary_service_factory=EmptyDictionary)._evaluate(scenario(), "はは")
        self.assertEqual(result["evaluation_status"], "completed")
        self.assertEqual({item["status"] for item in result["dimensions"].values()}, {"Good"})

    def test_request_id_conflict_is_detected(self):
        record = {"request_id": "same", "request_payload": {"a": 1}, "play_id": "p1",
                  "session_id": "s", "scenario_id": "c", "scenario_revision": 1,
                  "segment_id": 1, "game_mode": "scenario", "submitted_at": "now",
                  "prompt_snapshot": "prompt", "constructed_sentence": "文",
                  "token_sequence": [], "particle_assignments": []}
        self.history.create_pending(record)
        record["play_id"] = "p2"
        record["request_payload"] = {"a": 2}
        with self.assertRaises(ValueError):
            self.history.create_pending(record)

    def test_failed_retryable_request_can_retry_explicitly_without_reconsuming_tokens(self):
        calls = [0]
        def evaluator(_text, **_kwargs):
            calls[0] += 1
            if calls[0] == 1:
                raise ApiV1Error(503, "temporary", "try later")
            return {
                "completion": "complete", "meaning_th": "meaning", "feedback_th": "feedback",
                "natural_alternative": "", "warnings": [],
                "dimensions": {key: {"status": "Unverified", "confidence": "low", "feedback_th": "ok"}
                               for key in ("grammar", "naturalness", "context", "meaning")}
            }
        service = ApiV1Service(self.content, self.history, evaluator=evaluator)
        session = service.create_session("test")
        body = {"contract_version": "1.0", "request_id": "retry-request",
                "session_id": session["session_id"], "scenario_id": "fixture_1", "segment_id": 1,
                "game_mode": "scenario", "submitted_at": "2026-12-09T00:00:00Z",
                "constructed_token_sequence": [{"token_instance_id": session["token_supply"][0]["token_instance_id"]}]}
        with self.assertRaises(ApiV1Error):
            service.evaluate_segment(body)
        result, pending = service.evaluate_segment(body)
        self.assertFalse(pending)
        self.assertEqual(result["processing_status"], "completed")
        self.assertEqual(self.history.get_by_request_id("retry-request")["attempts"], 2)


if __name__ == "__main__":
    unittest.main()

