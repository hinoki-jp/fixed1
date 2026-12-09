"""Godot -> API v1 -> real pending-review content -> SQLite demo smoke."""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import gemini_sentence_backend as backend
from api_v1 import ApiV1Service
from content_repository import JsonContentRepository
from play_history import PlayHistoryRepository


@unittest.skipUnless(os.environ.get("GODOT_EXECUTABLE"), "Set GODOT_EXECUTABLE for real-content Godot E2E")
class RealContentDemoEndToEndTests(unittest.TestCase):
    def test_actual_pending_scenario_is_playable_only_as_unverified_demo(self):
        project = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as temp:
            history = PlayHistoryRepository(Path(temp) / "play_history.sqlite3")

            def forbidden_evaluator(*_args, **_kwargs):
                raise AssertionError("Demo must not call Gemini or evaluation")

            service = ApiV1Service(JsonContentRepository(project / "data" / "game_content"),
                                   history, evaluator=forbidden_evaluator)
            server = ThreadingHTTPServer(("127.0.0.1", 0), backend.EvaluationHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(backend, "_api_v1", return_value=service), patch.object(backend, "_HISTORY", history):
                    env = dict(os.environ)
                    env["PHASE2_TEST_BACKEND_URL"] = f"http://127.0.0.1:{server.server_port}"
                    run = subprocess.run(
                        [env["GODOT_EXECUTABLE"], "--headless", "--path", str(project),
                         "--script", "res://tests/godot_demo_e2e.gd"],
                        cwd=project, env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=45,
                    )
                self.assertEqual(run.returncode, 0, run.stdout + "\n" + (run.stderr or ""))
                self.assertIn("GODOT_REAL_CONTENT_DEMO_E2E_OK", run.stdout)
                records = history.list_records()
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0]["game_mode"], "demo")
                self.assertEqual(records[0]["processing_status"], "completed")
                self.assertEqual(records[0]["persistence_status"], "saved")
                self.assertEqual(records[0]["evaluation"]["evaluation_status"], "unverified")
            finally:
                server.shutdown()
                thread.join(timeout=2)
                server.server_close()


if __name__ == "__main__":
    unittest.main()

