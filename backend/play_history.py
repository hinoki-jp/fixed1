"""SQLite repository for independent, durable game play history."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 3


class PlayHistoryRepository:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS schema_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS play_records (
                    play_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL UNIQUE,
                    payload_hash TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    scenario_id TEXT NOT NULL,
                    scenario_revision INTEGER NOT NULL,
                    segment_id INTEGER NOT NULL,
                    game_mode TEXT NOT NULL,
                    submitted_at TEXT NOT NULL,
                    prompt_snapshot TEXT NOT NULL,
                    constructed_sentence TEXT NOT NULL,
                    token_sequence_json TEXT NOT NULL,
                    particle_assignments_json TEXT NOT NULL,
                    source_refs_json TEXT NOT NULL DEFAULT '[]',
                    jitendex_refs_json TEXT NOT NULL DEFAULT '[]',
                    processing_status TEXT NOT NULL,
                    persistence_status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 1,
                    evaluation_json TEXT,
                    error_json TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS game_sessions (
                    session_id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    scenario_revision INTEGER NOT NULL,
                    game_mode TEXT NOT NULL,
                    prompt_snapshot TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS issued_tokens (
                    token_instance_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES game_sessions(session_id),
                    display_text TEXT NOT NULL,
                    supply_index INTEGER NOT NULL,
                    consumed_by_request_id TEXT,
                    UNIQUE(session_id, supply_index)
                );
                CREATE INDEX IF NOT EXISTS idx_token_session ON issued_tokens(session_id);
                CREATE INDEX IF NOT EXISTS idx_play_created_at ON play_records(created_at);
                CREATE INDEX IF NOT EXISTS idx_play_scenario ON play_records(scenario_id);
                CREATE INDEX IF NOT EXISTS idx_play_session ON play_records(session_id);
                CREATE INDEX IF NOT EXISTS idx_play_sentence ON play_records(constructed_sentence);
            """)
            current = db.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()
            columns = {row["name"] for row in db.execute("PRAGMA table_info(play_records)")}
            if "source_refs_json" not in columns:
                db.execute("ALTER TABLE play_records ADD COLUMN source_refs_json TEXT NOT NULL DEFAULT '[]'")
            if "jitendex_refs_json" not in columns:
                db.execute("ALTER TABLE play_records ADD COLUMN jitendex_refs_json TEXT NOT NULL DEFAULT '[]'")
            if "attempts" not in columns:
                db.execute("ALTER TABLE play_records ADD COLUMN attempts INTEGER NOT NULL DEFAULT 1")
            if current is None:
                db.execute("INSERT INTO schema_meta(key, value) VALUES('schema_version', ?)",
                           (str(SCHEMA_VERSION),))
            elif int(current["value"]) > SCHEMA_VERSION:
                raise RuntimeError("Play History database schema is newer than this backend")
            elif int(current["value"]) < SCHEMA_VERSION:
                db.execute("UPDATE schema_meta SET value=? WHERE key='schema_version'", (str(SCHEMA_VERSION),))

    @staticmethod
    def payload_hash(payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def create_pending(self, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        request_id = record["request_id"]
        digest = self.payload_hash(record["request_payload"])
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM play_records WHERE request_id=?", (request_id,)).fetchone()
            if prior:
                db.execute("COMMIT")
                if prior["payload_hash"] != digest:
                    raise ValueError("request_id was already used with a different payload")
                return self._decode(prior), False
            db.execute("""INSERT INTO play_records(
                play_id, request_id, payload_hash, session_id, scenario_id, scenario_revision,
                segment_id, game_mode, submitted_at, prompt_snapshot, constructed_sentence,
                token_sequence_json, particle_assignments_json, source_refs_json, jitendex_refs_json,
                processing_status, persistence_status
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'pending','saved')""", (
                record["play_id"], request_id, digest, record["session_id"], record["scenario_id"],
                record["scenario_revision"], record["segment_id"], record["game_mode"],
                record["submitted_at"], record["prompt_snapshot"], record["constructed_sentence"],
                json.dumps(record["token_sequence"], ensure_ascii=False),
                json.dumps(record.get("particle_assignments", []), ensure_ascii=False),
                json.dumps(record.get("source_refs", []), ensure_ascii=False),
                json.dumps(record.get("jitendex_refs", []), ensure_ascii=False),
            ))
            db.execute("COMMIT")
            return self.get_by_request_id(request_id), True

    def create_session(self, session: dict[str, Any], tokens: list[dict[str, Any]]) -> None:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO game_sessions(session_id,scenario_id,scenario_revision,game_mode,prompt_snapshot) "
                       "VALUES(?,?,?,?,?)", (session["session_id"], session["scenario_id"],
                       session["scenario_revision"], session["game_mode"], session["prompt_snapshot"]))
            db.executemany("INSERT INTO issued_tokens(token_instance_id,session_id,display_text,supply_index) "
                           "VALUES(?,?,?,?)", [(t["token_instance_id"], session["session_id"],
                           t["display_text"], t["supply_index"]) for t in tokens])
            db.execute("COMMIT")

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM game_sessions WHERE session_id=?", (session_id,)).fetchone()
        return dict(row) if row else None

    def get_issued_tokens(self, session_id: str) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            rows = db.execute("SELECT token_instance_id, display_text, supply_index, consumed_by_request_id "
                              "FROM issued_tokens WHERE session_id=? ORDER BY supply_index", (session_id,)).fetchall()
        return [dict(row) for row in rows]

    def create_pending_and_consume(self, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Atomically persist a submission and consume its issued token IDs."""
        request_id = record["request_id"]
        digest = self.payload_hash(record["request_payload"])
        token_ids = [t["token_instance_id"] for t in record["token_sequence"]]
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM play_records WHERE request_id=?", (request_id,)).fetchone()
            if prior:
                db.execute("COMMIT")
                if prior["payload_hash"] != digest:
                    raise ValueError("request_id was already used with a different payload")
                return self._decode(prior), False
            if len(set(token_ids)) != len(token_ids):
                db.execute("ROLLBACK")
                raise ValueError("duplicate token instance id in segment")
            for token_id in token_ids:
                token = db.execute("SELECT * FROM issued_tokens WHERE token_instance_id=? AND session_id=?",
                                   (token_id, record["session_id"])).fetchone()
                if token is None or token["consumed_by_request_id"] is not None:
                    db.execute("ROLLBACK")
                    raise ValueError("token instance is unknown or already submitted")
            db.execute("""INSERT INTO play_records(
                play_id, request_id, payload_hash, session_id, scenario_id, scenario_revision,
                segment_id, game_mode, submitted_at, prompt_snapshot, constructed_sentence,
                token_sequence_json, particle_assignments_json, source_refs_json, jitendex_refs_json,
                processing_status, persistence_status
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'pending','saved')""", (
                record["play_id"], request_id, digest, record["session_id"], record["scenario_id"],
                record["scenario_revision"], record["segment_id"], record["game_mode"],
                record["submitted_at"], record["prompt_snapshot"], record["constructed_sentence"],
                json.dumps(record["token_sequence"], ensure_ascii=False),
                json.dumps(record.get("particle_assignments", []), ensure_ascii=False),
                json.dumps(record.get("source_refs", []), ensure_ascii=False),
                json.dumps(record.get("jitendex_refs", []), ensure_ascii=False),
            ))
            db.executemany("UPDATE issued_tokens SET consumed_by_request_id=? "
                           "WHERE token_instance_id=? AND session_id=?",
                           [(request_id, token_id, record["session_id"]) for token_id in token_ids])
            db.execute("COMMIT")
        return self.get_by_request_id(request_id), True

    def finish(self, request_id: str, processing_status: str,
               evaluation: dict[str, Any] | None = None,
               error: dict[str, Any] | None = None) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            db.execute("""UPDATE play_records SET processing_status=?, evaluation_json=?, error_json=?,
                updated_at=CURRENT_TIMESTAMP WHERE request_id=?""", (
                processing_status,
                json.dumps(evaluation, ensure_ascii=False) if evaluation is not None else None,
                json.dumps(error, ensure_ascii=False) if error is not None else None,
                request_id,
            ))
        return self.get_by_request_id(request_id)

    def reset_for_retry(self, request_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        digest = self.payload_hash(payload)
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM play_records WHERE request_id=?", (request_id,)).fetchone()
            if row is None:
                db.execute("ROLLBACK")
                return None
            if row["payload_hash"] != digest:
                db.execute("ROLLBACK")
                raise ValueError("request_id was already used with a different payload")
            error = json.loads(row["error_json"]) if row["error_json"] else {}
            if row["processing_status"] != "failed" or not error.get("retryable"):
                db.execute("COMMIT")
                return self._decode(row)
            db.execute("UPDATE play_records SET processing_status='pending', error_json=NULL, attempts=attempts+1, "
                       "updated_at=CURRENT_TIMESTAMP WHERE request_id=?", (request_id,))
            db.execute("COMMIT")
        return self.get_by_request_id(request_id)

    def get_by_request_id(self, request_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM play_records WHERE request_id=?", (request_id,)).fetchone()
        return self._decode(row) if row else None

    def list_records(self, scenario_id: str = "", since: str = "", until: str = "", limit: int = 100,
                     offset: int = 0) -> list[dict[str, Any]]:
        clauses: list[str] = []
        values: list[Any] = []
        if scenario_id:
            clauses.append("scenario_id=?")
            values.append(scenario_id)
        if since:
            clauses.append("date(created_at)>=date(?)")
            values.append(since)
        if until:
            clauses.append("date(created_at)<=date(?)")
            values.append(until)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with closing(self._connect()) as db:
            rows = db.execute(f"SELECT * FROM play_records{where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                              (*values, max(1, min(limit, 500)), max(0, offset))).fetchall()
        return [self._decode(row) for row in rows]

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        for key in ("token_sequence_json", "particle_assignments_json", "source_refs_json",
                    "jitendex_refs_json", "evaluation_json", "error_json"):
            result[key.removesuffix("_json")] = json.loads(result[key]) if result[key] else None
        return result

