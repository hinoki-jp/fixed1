import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import gemini_sentence_backend as backend
from api_v1 import ApiV1Service
from content_repository import JsonContentRepository
from play_history import PlayHistoryRepository
from test_phase2_foundation import scenario


class ApiV1HttpIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name) / "content"
        (root / "scenarios").mkdir(parents=True)
        value = scenario()
        (root / "scenarios" / "fixture_1.json").write_text(json.dumps(value), encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps({
            "content_schema_version": "1.0",
            "scenarios": [{"scenario_id": "fixture_1", "revision": 1,
                           "level": "test", "status": "ready",
                           "path": "scenarios/fixture_1.json"}],
        }), encoding="utf-8")
        self.history = PlayHistoryRepository(Path(self.temp.name) / "play_history.sqlite3")

        def evaluator(_text, **_kwargs):
            return {
                "completion": "complete", "meaning_th": "ความหมาย", "feedback_th": "ดี",
                "natural_alternative": "", "warnings": [],
                "dimensions": {key: {"status": "Good", "confidence": "high", "feedback_th": "ผ่าน"}
                               for key in ("grammar", "naturalness", "context", "meaning")},
            }

        self.service = ApiV1Service(JsonContentRepository(root), self.history, evaluator=evaluator)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), backend.EvaluationHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.api_patcher = patch.object(backend, "_api_v1", return_value=self.service)
        self.history_patcher = patch.object(backend, "_HISTORY", self.history)
        self.key_patcher = patch.dict("os.environ", {"GAME_RESULTS_API_KEY": "test-only"})
        self.api_patcher.start()
        self.history_patcher.start()
        self.key_patcher.start()

    def tearDown(self):
        self.key_patcher.stop()
        self.history_patcher.stop()
        self.api_patcher.stop()
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join(timeout=2)
        self.temp.cleanup()

    def request_json(self, method, path, payload=None, headers=None):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(self.base_url + path, data=body, method=method,
                          headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            try:
                return error.code, json.loads(error.read().decode("utf-8"))
            finally:
                error.close()

    def test_http_session_evaluation_history_and_csv_use_same_persisted_attempt(self):
        status, session = self.request_json("POST", "/api/v1/sessions", {"contract_version": "1.0"})
        self.assertEqual(status, 201)
        self.assertNotIn("target_answers", session)
        self.assertNotIn("translation", json.dumps(session))
        ids = [item["token_instance_id"] for item in session["token_supply"][:2]]
        self.assertEqual(len(set(ids)), 2)

        body = {
            "contract_version": "1.0", "request_id": "http-request-1",
            "session_id": session["session_id"], "scenario_id": session["scenario"]["scenario_id"],
            "segment_id": 1, "game_mode": "scenario", "submitted_at": "2026-12-09T12:00:00Z",
            "constructed_token_sequence": [{"token_instance_id": token_id} for token_id in ids],
        }
        status, response = self.request_json("POST", "/api/v1/segments/evaluate", body)
        self.assertEqual(status, 200)
        self.assertEqual(response["constructed_sentence"], "はは")
        self.assertEqual(response["processing_status"], "completed")
        self.assertEqual(response["persistence_status"], "saved")
        self.assertEqual(set(response["result"]["dimensions"]), {"grammar", "naturalness", "context", "meaning"})

        repeated_status, repeated = self.request_json("POST", "/api/v1/segments/evaluate", body)
        self.assertEqual(repeated_status, 200)
        self.assertEqual(repeated["evaluation_id"], response["evaluation_id"])
        self.assertEqual(len(self.history.list_records()), 1)

        history_status, history = self.request_json("GET", "/api/v1/results", headers={"X-Game-Results-Key": "test-only"})
        self.assertEqual(history_status, 200)
        self.assertEqual(history["results"][0]["constructed_sentence"], "はは")
        csv_request = Request(self.base_url + "/api/v1/results.csv", headers={"X-Game-Results-Key": "test-only"})
        with urlopen(csv_request, timeout=3) as csv_response:
            csv_data = csv_response.read().decode("utf-8-sig")
            self.assertEqual(csv_response.status, 200)
        self.assertIn("constructed_sentence", csv_data)

        conflict = dict(body, submitted_at="2026-12-09T12:01:00Z")
        conflict_status, conflict_result = self.request_json("POST", "/api/v1/segments/evaluate", conflict)
        self.assertEqual(conflict_status, 409)
        self.assertEqual(conflict_result["error"]["code"], "idempotency_conflict")


if __name__ == "__main__":
    unittest.main()

