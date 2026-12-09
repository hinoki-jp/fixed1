# Game Backend

The backend uses Python's standard library and the existing Gemini Interactions bridge. It provides the versioned Game API and creates a separate SQLite history database at `play_history/play_history.sqlite3` on first startup.

## Run locally

From the game project root:

```powershell
python backend/gemini_sentence_backend.py
```

The default listener is `127.0.0.1:8765`. Set `EVAL_HOST` and `EVAL_PORT` through the process environment for a deployed service. Do not put credentials in the Godot project.

## Server configuration

Configure these as backend environment variables or host-managed secrets:

- `GEMINI_API_KEY` — required for Gemini evaluation. The model is `gemini-3.5-flash-lite`.
- `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN` — read-only dictionary lookup credentials for the Jitendex database.
- `DICTIONARY_PROJECT_PATH` — optional path to the existing Dictionary Lookup project. When set, the backend uses `src.dictionary` and `src.translator.prepare_dictionary_data`; the backend's parameterized read-only Turso adapter is the fallback.
- `GAME_RESULTS_API_KEY` — required by the Game Results list and CSV endpoints. Configure the same value in the Streamlit server environment/secrets.
- `PLAY_HISTORY_PATH` — optional absolute path for the SQLite file. Keep it on persistent storage for MVP deployment.
- `GAME_CONTENT_PATH` — optional path to the Game Content JSON root; defaults to `data/game_content`.
- `GEMINI_TIMEOUT_SECONDS`, `EVAL_ALLOWED_ORIGINS` — optional operational settings where supported by the host.

Never print environment variable values to logs. Do not commit `.env`, Streamlit secrets, Turso tokens, or Gemini keys.

## API

- `POST /api/v1/sessions` — returns a ready scenario prompt and token supply; never returns Target Answers.
- `POST /api/v1/segments/evaluate` — validates session-issued Token IDs, persists a pending record, then evaluates.
- `GET /api/v1/segments/result?request_id=...` — reads a submission/result for asynchronous clients.
- `GET /api/v1/results` — protected, paginated Play History query.
- `GET /api/v1/results.csv` — protected CSV export.

All API v1 payloads use Contract Version `1.0`. The old `/evaluate` route remains as a compatibility endpoint for legacy clients; it does not provide session or Token provenance guarantees.

The Godot `Token_Spawner` requests an API v1 session by default from `http://127.0.0.1:8765`. Its default startup mode is **Demo (unreviewed)** so the current pending-review content can be played without changing its review status. Demo responses are clearly labeled in the game, submissions are persisted with all language dimensions `Unverified`, and Gemini/dictionary evaluation is skipped. Demo sessions are stored as `game_mode=demo` and must not be interpreted as approved language content.

Production mode requests only scenarios whose manifest and answers are approved. If the backend has no ready approved scenario or cannot be reached, the game displays a startup status and does not silently submit through the legacy route. The `request_backend_session` Inspector setting is only for isolated legacy regression tests; do not use it as the release gameplay path.

To run a local Demo without Turso or Gemini credentials, start this backend from the game project root, then open the Godot project in Demo mode:

```powershell
python backend/gemini_sentence_backend.py
```

The default API listener is `127.0.0.1:8765`. Game Results will be recorded in the separate `play_history/play_history.sqlite3` database. Production evaluation still requires server-side Gemini and read-only Turso configuration.

