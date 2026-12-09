import io
import json
import unittest
from unittest.mock import patch

from jitendex_turso import JitendexRepository, TursoHttpClient, _decode_value, _encode_value


class TursoProtocolTests(unittest.TestCase):
    def test_value_encoding(self):
        self.assertEqual(_encode_value("語"), {"type": "text", "value": "語"})
        self.assertEqual(_encode_value(12), {"type": "integer", "value": "12"})
        self.assertEqual(_decode_value({"type": "integer", "value": "12"}), 12)

    def test_parameterized_read_only_lookup_uses_http_pipeline(self):
        payload = {"results": [
            {"type": "ok", "response": {"type": "execute", "result": {
                "cols": [{"name": "word"}, {"name": "entry_id"}],
                "rows": [[{"type": "text", "value": "泳ぐ"}, {"type": "text", "value": "123"}]],
            }}},
            {"type": "ok", "response": {"type": "execute", "result": {
                "cols": [{"name": "word"}, {"name": "entry_id"}], "rows": [],
            }}},
        ]}
        client = TursoHttpClient("libsql://db.example.turso.io", "token-for-test")
        repo = JitendexRepository(client)
        with patch("jitendex_turso.urlopen", return_value=io.BytesIO(json.dumps(payload).encode("utf-8"))) as mocked:
            result = repo.lookup_tokens([{"surface": "泳い", "base_form": "泳ぐ"}])
        self.assertEqual(result, [{"word": "泳ぐ", "entry_id": "123"}])
        request = mocked.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/v2/pipeline"))
        request_payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request_payload["requests"][0]["stmt"]["args"][0],
                         {"type": "text", "value": "泳ぐ"})

    def test_missing_credentials_fail_before_network(self):
        with patch.dict("os.environ", {"TURSO_DATABASE_URL": "", "TURSO_AUTH_TOKEN": ""}):
            with self.assertRaises(RuntimeError):
                TursoHttpClient()


if __name__ == "__main__":
    unittest.main()

