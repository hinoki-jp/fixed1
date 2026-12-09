import json
import io
import os
import subprocess
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import gemini_sentence_backend as backend


VALID_RESULT = {
    "assessment": "complete",
    "grammar": "correct",
    "naturalness": "natural",
    "meaning_th": "ฉันไปโรงเรียน",
    "explanation_th": "ไวยากรณ์ถูกต้อง",
    "natural_alternative": "",
}


class EvaluationValidationTests(unittest.TestCase):
    def test_accepts_complete_and_incomplete_classifications(self):
        self.assertTrue(backend.validate_evaluation(VALID_RESULT))
        incomplete = dict(VALID_RESULT, assessment="incomplete", grammar="not_applicable")
        self.assertTrue(backend.validate_evaluation(incomplete))

    def test_rejects_invalid_enum_or_missing_field(self):
        self.assertFalse(backend.validate_evaluation(dict(VALID_RESULT, grammar="maybe")))
        self.assertFalse(backend.validate_evaluation({"assessment": "complete"}))

    def test_extracts_last_model_output_text(self):
        response = {
            "status": "completed",
            "steps": [
                {"type": "model_output", "content": [{"type": "text", "text": "{}"}]},
            ],
        }
        self.assertEqual(backend.extract_output_text(response), "{}")

    def test_rejects_non_completed_interaction(self):
        with self.assertRaises(backend.EvaluationError):
            backend.extract_output_text({"status": "failed", "steps": []})

    def test_missing_api_key_fails_before_network_call(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}), patch.object(backend, "urlopen") as mocked:
            with self.assertRaises(backend.EvaluationError) as error:
                backend.evaluate_with_gemini("私は学生です。")
        self.assertEqual(error.exception.code, "gemini_key_missing")
        mocked.assert_not_called()

    def test_all_interactions_use_gemini_35_flash_lite(self):
        output = {
            "status": "completed",
            "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps(VALID_RESULT, ensure_ascii=False)}]}],
        }
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-4-hydrogen"}), patch.object(
            backend, "urlopen", return_value=io.BytesIO(json.dumps(output).encode("utf-8"))
        ) as mocked:
            self.assertEqual(backend.evaluate_with_gemini("私は学校に行きます。"), VALID_RESULT)
        request = mocked.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "gemini-3.5-flash-lite")

    def test_v1_context_evaluation_uses_structured_four_dimension_schema(self):
        result = {
            "completion": "complete",
            "dimensions": {key: {"status": "Unverified", "confidence": "low", "feedback_th": "ตรวจเพิ่ม"}
                           for key in ("grammar", "naturalness", "context", "meaning")},
            "meaning_th": "ความหมาย", "feedback_th": "คำแนะนำ", "natural_alternative": "", "warnings": [],
        }
        interaction = {"status": "completed", "steps": [{"type": "model_output", "content": [
            {"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}]}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch.object(
            backend, "urlopen", return_value=io.BytesIO(json.dumps(interaction).encode("utf-8"))
        ) as mocked:
            actual = backend.evaluate_with_gemini_v1(
                "文です。", situation="สถานการณ์", prompt="โจทย์", accepted_answers=["文です。"],
                analyzed_tokens=[], dictionary_entries=[]
            )
        self.assertEqual(actual, result)
        payload = json.loads(mocked.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(payload["model"], "gemini-3.5-flash-lite")
        self.assertFalse(payload["store"])
        self.assertEqual(set(payload["response_format"]["schema"]["properties"]["dimensions"]["properties"]),
                         {"grammar", "naturalness", "context", "meaning"})

    def test_gemini_timeout_is_mapped_to_gateway_timeout(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch.object(
            backend, "urlopen", side_effect=TimeoutError()
        ):
            with self.assertRaises(backend.EvaluationError) as error:
                backend.evaluate_with_gemini("私は学生です。")
        self.assertEqual(error.exception.http_status, 504)
        self.assertEqual(error.exception.code, "gemini_timeout")

    def test_upstream_502_is_exposed_as_temporary_gemini_unavailability(self):
        upstream_error = HTTPError(
            backend.INTERACTIONS_URL,
            502,
            "Bad Gateway",
            hdrs=None,
            fp=io.BytesIO(json.dumps({"error": {"message": "Upstream test detail"}}).encode("utf-8")),
        )
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch.object(
            backend, "urlopen", side_effect=upstream_error
        ):
            with self.assertRaises(backend.EvaluationError) as error:
                backend.evaluate_with_gemini("私は学校に行きます。")
        self.assertEqual(error.exception.http_status, 503)
        self.assertEqual(error.exception.code, "gemini_unavailable")
        self.assertEqual(error.exception.details["upstream_status"], 502)
        self.assertEqual(error.exception.details["upstream_message"], "Upstream test detail")

    def test_upstream_error_message_redacts_key_and_sentence(self):
        upstream_error = HTTPError(
            backend.INTERACTIONS_URL,
            400,
            "Bad Request",
            hdrs=None,
            fp=io.BytesIO(json.dumps({"error": {"message": "bad 私 fake-secret"}}).encode("utf-8")),
        )
        message = backend._safe_upstream_error_message(upstream_error, "私", "fake-secret")
        self.assertEqual(message, "bad [submitted text] [redacted]")


class BackendRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), backend.EvaluationHandler)
        cls.server.daemon_threads = True
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = "http://127.0.0.1:%d/evaluate" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, body):
        request = Request(
            self.url,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=2) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            status = error.code
            body = json.loads(error.read().decode("utf-8"))
            error.close()
            return status, body

    def test_evaluation_route_echoes_ids_and_source_text(self):
        with patch.object(backend, "evaluate_with_gemini", return_value=VALID_RESULT):
            status, response = self.post({"request_id": "test-route-1", "segment_id": 7, "text": "私は学校に行きます。"})
        self.assertEqual(status, 200)
        self.assertEqual(response["request_id"], "test-route-1")
        self.assertEqual(response["segment_id"], 7)
        self.assertEqual(response["text"], "私は学校に行きます。")
        self.assertEqual(response["result"], VALID_RESULT)

    def test_duplicate_request_id_is_rejected(self):
        body = {"request_id": "test-duplicate-1", "segment_id": 8, "text": "文。"}
        with patch.object(backend, "evaluate_with_gemini", return_value=VALID_RESULT) as mocked:
            self.assertEqual(self.post(body)[0], 200)
            status, response = self.post(body)
        self.assertEqual(status, 409)
        self.assertEqual(response["error"]["code"], "duplicate_request")
        self.assertEqual(mocked.call_count, 1)

    def test_empty_text_is_rejected_without_gemini_call(self):
        with patch.object(backend, "evaluate_with_gemini") as mocked:
            status, response = self.post({"request_id": "test-empty-1", "segment_id": 9, "text": "  "})
        self.assertEqual(status, 400)
        self.assertEqual(response["error"]["code"], "invalid_request")
        mocked.assert_not_called()

    def test_godot_http_flow_survives_backend_key_error_and_keeps_playing(self):
        project_root = Path(__file__).resolve().parent.parent
        godot = Path(r"C:\Godot_v4.7.2-stable_win64\Godot_v4.7.2-stable_win64_console.exe")
        if not godot.exists():
            self.skipTest("Godot 4.7.2 console executable is not installed at the configured path.")

        server = ThreadingHTTPServer(("127.0.0.1", 0), backend.EvaluationHandler)
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        environment = os.environ.copy()
        environment["EVAL_TEST_URL"] = "http://127.0.0.1:%d/evaluate" % server.server_address[1]
        try:
            with patch.object(
                backend,
                "evaluate_with_gemini",
                side_effect=backend.EvaluationError(503, "gemini_key_missing", "No test key."),
            ):
                completed = subprocess.run(
                    [str(godot), "--headless", "--path", str(project_root), "--script", "res://tests/sentence_backend_unavailable_smoke.gd"],
                    cwd=project_root,
                    env=environment,
                    capture_output=True,
                    text=True,
                    timeout=20,
                    check=False,
                )
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("GODOT_BACKEND_ERROR_AND_CONCURRENT_SEGMENTS_OK", completed.stdout)


if __name__ == "__main__":
    unittest.main()

