"""Local integration checks for Render's PORT and health-check contract."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_SCRIPT = PROJECT_ROOT / "backend" / "gemini_sentence_backend.py"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class RenderCompatibilityTests(unittest.TestCase):
    def test_local_host_and_port_configuration_is_preserved(self):
        from unittest.mock import Mock, patch

        import gemini_sentence_backend as backend

        server = Mock()
        with patch.dict(os.environ, {"EVAL_HOST": "127.0.0.1", "EVAL_PORT": "9876"}, clear=True):
            with patch.object(backend, "ThreadingHTTPServer", return_value=server) as server_factory:
                backend.main()
        server_factory.assert_called_once_with(("127.0.0.1", 9876), backend.EvaluationHandler)
        server.serve_forever.assert_called_once_with()

    def test_render_port_starts_server_and_health_is_independent_of_content(self):
        port = _free_port()
        with tempfile.TemporaryDirectory() as temp_dir:
            env = os.environ.copy()
            env.update({
                "PORT": str(port),
                "EVAL_HOST": "127.0.0.1",  # PORT mode must still bind 0.0.0.0.
                "EVAL_PORT": "1",  # PORT must take precedence.
                "GAME_CONTENT_PATH": str(Path(temp_dir) / "not-provisioned-content"),
                "PLAY_HISTORY_PATH": str(Path(temp_dir) / "history.sqlite3"),
            })
            process = subprocess.Popen(
                [sys.executable, str(BACKEND_SCRIPT)],
                cwd=PROJECT_ROOT,
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            base_url = f"http://127.0.0.1:{port}"
            try:
                response = None
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and process.poll() is None:
                    try:
                        with urlopen(base_url + "/health", timeout=0.5) as result:
                            response = (result.status, json.loads(result.read().decode("utf-8")))
                        break
                    except (OSError, URLError):
                        time.sleep(0.1)
                self.assertIsNone(process.poll(), "Backend exited before serving its health check")
                self.assertEqual(response, (200, {"status": "ok"}))

                request = Request(
                    base_url + "/api/v1/sessions",
                    data=b'{"contract_version":"1.0","game_mode":"scenario"}',
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=2)
                try:
                    body = json.loads(error.exception.read().decode("utf-8"))
                    self.assertEqual(error.exception.code, 503)
                finally:
                    error.exception.close()
                self.assertEqual(body["error"]["code"], "content_unavailable")
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

    def test_workspace_content_is_present_but_not_approved(self):
        from content_repository import JsonContentRepository

        content_root = PROJECT_ROOT / "data" / "game_content"
        repository = JsonContentRepository(content_root)
        manifest = json.loads((content_root / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["scenarios"]), 26)
        self.assertEqual({item["status"] for item in manifest["scenarios"]}, {"pending_review"})
        self.assertEqual(repository.list_ready(), [])
        pending = repository.list_demo()
        self.assertGreater(len(pending), 0)
        self.assertTrue(all(item["status"] == "pending_review" for item in pending))


if __name__ == "__main__":
    unittest.main()

