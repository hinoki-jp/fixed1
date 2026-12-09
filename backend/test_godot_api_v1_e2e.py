import json
import os
import sys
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
from test_phase2_foundation import scenario


@unittest.skipUnless(os.environ.get("GODOT_EXECUTABLE"), "Set GODOT_EXECUTABLE to run the Godot HTTP E2E")
class GodotApiV1EndToEndTests(unittest.TestCase):
    def test_real_godot_inventory_api_v1_and_sqlite_history(self):
        project_root = Path(__file__).resolve().parent.parent
        godot = os.environ["GODOT_EXECUTABLE"]
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "content"
        (root / "scenarios").mkdir(parents=True)
        value = scenario()
        # This mechanical-only answer crosses the real 12-slot inventory limit.
        value["target_answers"][0]["surface"] = "は" * 13
        value["target_answers"][0]["token_sequence"] = ["は"] * 13
        (root / "scenarios" / "fixture_1.json").write_text(json.dumps(value), encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps({
            "content_schema_version": "1.0",
            "scenarios": [{"scenario_id": "fixture_1", "revision": 1,
                           "level": "test", "status": "ready",
                           "path": "scenarios/fixture_1.json"}],
        }), encoding="utf-8")
        history = PlayHistoryRepository(Path(temp.name) / "play_history.sqlite3")

        def evaluator(_text, **_kwargs):
            return {
                "completion": "complete", "meaning_th": "ความหมาย", "feedback_th": "ผ่าน E2E",
                "natural_alternative": "", "warnings": [],
                "dimensions": {key: {"status": "Good", "confidence": "high", "feedback_th": "ผ่าน"}
                               for key in ("grammar", "naturalness", "context", "meaning")},
            }

        service = ApiV1Service(JsonContentRepository(root), history, evaluator=evaluator)
        server = ThreadingHTTPServer(("127.0.0.1", 0), backend.EvaluationHandler)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        self.addCleanup(server_thread.join, timeout=2)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        backend_api = patch.object(backend, "_api_v1", return_value=service)
        history_api = patch.object(backend, "_HISTORY", history)
        backend_api.start()
        history_api.start()
        self.addCleanup(backend_api.stop)
        self.addCleanup(history_api.stop)

        env = dict(os.environ)
        env["PHASE2_TEST_BACKEND_URL"] = f"http://127.0.0.1:{server.server_port}"
        completed = subprocess.run(
            [godot, "--headless", "--path", str(project_root), "--script", "res://tests/godot_api_v1_e2e.gd"],
            cwd=project_root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + "\n" + (completed.stderr or ""))
        self.assertIn("GODOT_BACKEND_SQLITE_E2E_OK", completed.stdout)
        records = history.list_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["scenario_id"], "fixture_1")
        self.assertEqual(records[0]["constructed_sentence"], "は" * 13)
        self.assertEqual(records[0]["processing_status"], "completed")
        self.assertEqual(records[0]["persistence_status"], "saved")
        self.assertEqual(len(records[0]["token_sequence"]), 13)
        self.assertNotIn("target_answers", records[0]["prompt_snapshot"])

        dictionary_project = Path(os.environ.get("DICTIONARY_PROJECT_PATH", ""))
        results_page = dictionary_project / "pages" / "2_Game_Results.py"
        if results_page.is_file():
            sys.path.insert(0, str(dictionary_project))
            try:
                from streamlit.testing.v1 import AppTest

                env_patch = patch.dict(os.environ, {
                    "GAME_BACKEND_URL": f"http://127.0.0.1:{server.server_port}",
                    "GAME_RESULTS_API_KEY": "test-only",
                })
                with env_patch:
                    app = AppTest.from_file(str(results_page)).run(timeout=20)
                self.assertEqual(len(app.exception), 0, app.exception)
                self.assertTrue(app.dataframe)
                self.assertEqual(str(app.dataframe[0].value.iloc[0]["ประโยค"]), "は" * 13)
            finally:
                sys.path.remove(str(dictionary_project))


if __name__ == "__main__":
    unittest.main()

