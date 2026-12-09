"""Read-only Jitendex access over Turso's SQL-over-HTTP pipeline protocol."""

from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from typing import Any


class DictionaryServiceError(RuntimeError):
    pass


def _encode_value(value: Any) -> dict[str, Any]:
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    return {"type": "text", "value": str(value)}


def _decode_value(value: dict[str, Any]) -> Any:
    kind = value.get("type")
    if kind == "null":
        return None
    if kind == "integer":
        return int(value["value"])
    if kind == "float":
        return value.get("value")
    if kind == "text":
        return value.get("value", "")
    if kind == "blob":
        return value.get("base64", "")
    raise DictionaryServiceError("Turso returned an unsupported value type")


class TursoHttpClient:
    def __init__(self, database_url: str | None = None, auth_token: str | None = None,
                 timeout: float = 8.0):
        self.database_url = (database_url or os.environ.get("TURSO_DATABASE_URL", "")).strip()
        self.auth_token = (auth_token or os.environ.get("TURSO_AUTH_TOKEN", "")).strip()
        self.timeout = timeout
        if not self.database_url or not self.auth_token:
            raise DictionaryServiceError("Turso is not configured on the backend")

    def _endpoint(self) -> str:
        parsed = urlparse(self.database_url)
        if parsed.scheme not in ("libsql", "https") or not parsed.netloc:
            raise DictionaryServiceError("TURSO_DATABASE_URL is invalid")
        return f"https://{parsed.netloc}/v2/pipeline"

    def execute_many(self, statements: list[tuple[str, tuple[Any, ...]]]) -> list[list[dict[str, Any]]]:
        requests = []
        for sql, args in statements:
            requests.append({"type": "execute", "stmt": {
                "sql": sql,
                "args": [_encode_value(arg) for arg in args],
                "want_rows": True,
            }})
        body = json.dumps({"requests": requests}, ensure_ascii=False).encode("utf-8")
        request = Request(self._endpoint(), data=body, method="POST", headers={
            "Authorization": f"Bearer {self.auth_token}",
            "Content-Type": "application/json",
        })
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            exc.close()
            raise DictionaryServiceError(f"Turso returned HTTP {exc.code}") from exc
        except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise DictionaryServiceError("Turso request failed") from exc
        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list) or len(results) != len(statements):
            raise DictionaryServiceError("Turso response has an invalid result count")
        decoded: list[list[dict[str, Any]]] = []
        for result in results:
            if result.get("type") != "ok":
                raise DictionaryServiceError("Turso rejected a dictionary query")
            response_data = result.get("response", {})
            execute_result = response_data.get("result", {})
            columns = [str(column.get("name", "")) for column in execute_result.get("cols", [])]
            rows = execute_result.get("rows", [])
            decoded.append([{columns[i]: _decode_value(value)
                             for i, value in enumerate(row) if i < len(columns)} for row in rows])
        return decoded


class JitendexRepository:
    """Fetch only exact entries for analyzed terms; never downloads the corpus."""

    _SQL = ("SELECT word, reading, part_of_speech, definitions, forms, entry_id "
            "FROM terms WHERE word = ? ORDER BY score DESC LIMIT 5")

    def __init__(self, client: TursoHttpClient | None = None):
        self.client = client or TursoHttpClient()

    def lookup_tokens(self, tokens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        terms: list[str] = []
        for token in tokens:
            for key in ("base_form", "surface"):
                term = str(token.get(key, "")).strip()
                if term and term not in terms:
                    terms.append(term)
        if not terms:
            return []
        rows_by_term = self.client.execute_many([(self._SQL, (term,)) for term in terms])
        entries: dict[str, dict[str, Any]] = {}
        for rows in rows_by_term:
            for row in rows:
                entry_id = str(row.get("entry_id", ""))
                if entry_id:
                    entries[entry_id] = row
        return list(entries.values())

