"""Minimal read-only SQL adapter for the existing Dictionary Lookup module."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class TursoQueryError(RuntimeError):
    pass


def _wire_value(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    return {"type": "text", "value": str(value)}


def _decode_value(value):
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
    raise TursoQueryError("Turso returned an unsupported SQL value")


class TursoSqliteCursor:
    def __init__(self, connection):
        self.connection = connection
        self._rows = []

    def execute(self, sql, parameters=()):
        if not sql.lstrip().upper().startswith('SELECT '):
            raise TursoQueryError('Only read-only SELECT queries are allowed')
        self._rows = self.connection.execute(sql, parameters)
        return self

    def fetchall(self):
        return self._rows


class TursoSqliteConnection:
    """Exposes the cursor/fetchall calls used by dictionary.search_word."""

    def __init__(self, database_url=None, auth_token=None, timeout=8):
        self.database_url = (database_url or os.environ.get("TURSO_DATABASE_URL", "")).strip()
        self.auth_token = (auth_token or os.environ.get("TURSO_AUTH_TOKEN", "")).strip()
        self.timeout = timeout
        if not self.database_url or not self.auth_token:
            raise TursoQueryError("Turso environment configuration is missing")

    def cursor(self):
        return TursoSqliteCursor(self)

    def close(self):
        return None

    def execute(self, sql, parameters=()):
        if not sql.lstrip().upper().startswith('SELECT '):
            raise TursoQueryError('Only read-only SELECT queries are allowed')
        parsed = urlparse(self.database_url)
        if parsed.scheme not in ("libsql", "https") or not parsed.netloc:
            raise TursoQueryError("TURSO_DATABASE_URL is invalid")
        payload = {"requests": [{"type": "execute", "stmt": {
            "sql": sql, "args": [_wire_value(value) for value in parameters], "want_rows": True
        }}]}
        request = Request(f"https://{parsed.netloc}/v2/pipeline",
                          data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), method="POST",
                          headers={"Authorization": f"Bearer {self.auth_token}",
                                   "Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            error.close()
            raise TursoQueryError(f"Turso returned HTTP {error.code}") from error
        except (URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise TursoQueryError("Turso query failed") from error
        try:
            statement = result["results"][0]
            if statement["type"] != "ok":
                raise TursoQueryError("Turso rejected the dictionary query")
            rows = statement["response"]["result"]["rows"]
            columns = [column["name"] for column in statement["response"]["result"]["cols"]]
            return [dict(zip(columns, (_decode_value(value) for value in row))) for row in rows]
        except (KeyError, IndexError, TypeError) as error:
            raise TursoQueryError("Turso returned an invalid query response") from error

