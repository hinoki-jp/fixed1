"""Small HTTP client for the Game Results API; contains no UI or SQL logic."""

import json
from urllib.request import Request, urlopen


class GameResultsClient:
    def __init__(self, base_url: str, api_key: str = "", timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _request(self, path: str) -> bytes:
        headers = {}
        if self.api_key:
            headers["X-Game-Results-Key"] = self.api_key
        with urlopen(Request(self.base_url + path, headers=headers), timeout=self.timeout) as response:
            return response.read()

    def list_results(self, query_string: str) -> list[dict]:
        payload = json.loads(self._request("/api/v1/results?" + query_string).decode("utf-8"))
        return payload.get("results", [])

    def export_csv(self, query_string: str) -> bytes:
        return self._request("/api/v1/results.csv?" + query_string)

