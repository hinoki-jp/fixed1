"""Dictionary adapters and phrase-aware Jitendex SQLite lookup."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path

from sudachipy import dictionary as sudachi_dictionary
from sudachipy import tokenizer as sudachi_tokenizer_module

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = Path(os.getenv("JITENDEX_DB", BASE_DIR / "data" / "jitendex.db"))
_tokenizer = sudachi_dictionary.Dictionary().create()
_mode = sudachi_tokenizer_module.Tokenizer.SplitMode.C


class DictionaryAdapter:
    """Small common interface; adapters query only the requested word/text."""
    name = "Dictionary"

    def lookup(self, query: str) -> list[dict]:
        raise NotImplementedError


def parse_json_field(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return value


def katakana_to_hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "\u30a1" <= c <= "\u30f6" else c for c in text)


def _flatten_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for nested in value.values():
            yield from _flatten_strings(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from _flatten_strings(nested)


def _canonical(text):
    return "".join(c for c in katakana_to_hiragana(text).casefold() if c.isalnum() or "\u3040" <= c <= "\u30ff" or "\u3400" <= c <= "\u9fff")


class JitendexSQLiteAdapter(DictionaryAdapter):
    name = "Jitendex"
    JSON_FIELDS = ("term_tags", "rules", "part_of_speech", "definitions", "examples", "attribution", "forms", "raw_entry_json")
    COLUMNS = "id, word, reading, term_tags, entry_id, rules, score, part_of_speech, definitions, examples, attribution, forms, raw_entry_json"

    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = Path(database_path)

    def _connect(self):
        if os.environ.get("TURSO_DATABASE_URL", "").strip():
            from src.turso_sqlite_adapter import TursoSqliteConnection
            return TursoSqliteConnection()
        connection = sqlite3.connect(str(self.database_path))
        connection.row_factory = sqlite3.Row
        return connection

    def _candidate_sets(self, text):
        """Build a small set from Sudachi tokens, never every character substring."""
        phrase_candidates = set()
        token_candidates = {}
        allowed_pos = {"名詞", "動詞", "形容詞", "形状詞", "副詞", "連体詞", "接続詞", "感動詞", "代名詞"}
        ignored_phrase_starts = {"助動詞", "助詞", "補助記号", "記号"}

        for part in filter(None, re.split(r"[、。，．！？!?・\s]+", text)):
            tokens = analyze_word(part)
            if len(part) >= 2:
                phrase_candidates.add(part)

            for token in tokens:
                if token["part_of_speech"] not in allowed_pos:
                    continue
                for candidate in (token["surface"], token["base_form"], token["reading"], token["surface_reading"]):
                    if candidate and candidate != "*":
                        token_candidates.setdefault(candidate, []).append(token)

            surfaces = [token["surface"] for token in tokens]
            for start, token in enumerate(tokens):
                if token["part_of_speech"] in ignored_phrase_starts:
                    continue
                combined = ""
                for end in range(start, min(len(tokens), start + 8)):
                    combined += surfaces[end]
                    if end > start and len(combined) >= 2:
                        phrase_candidates.add(combined)

        return phrase_candidates, token_candidates

    def _candidates(self, text):
        phrases, tokens = self._candidate_sets(text)
        return sorted(phrases | set(tokens), key=lambda value: (-len(value), value))

    def _fetch_candidates(self, connection, candidates):
        # One indexed query for this input. Both columns have SQLite indexes;
        # no table scan and no per-candidate query loop is used.
        words = sorted(set(candidates))[:400]
        readings = sorted({katakana_to_hiragana(word) for word in words})
        if not words:
            return []
        word_placeholders = ",".join("?" for _ in words)
        reading_placeholders = ",".join("?" for _ in readings)
        query_result = connection.execute(
            f"SELECT {self.COLUMNS} FROM terms "
            f"WHERE word IN ({word_placeholders}) OR reading IN ({reading_placeholders}) "
            "ORDER BY CAST(score AS REAL) DESC",
            (*words, *readings),
        )
        # sqlite3 returns a Cursor; the Turso HTTP adapter returns a list
        # of dictionaries. Normalize both interfaces before processing rows.
        rows = (
            query_result.fetchall()
            if callable(getattr(query_result, "fetchall", None))
            else query_result
        )
        entries = [dict(row) for row in rows]
        for row in entries:
            for field in self.JSON_FIELDS:
                row[field] = parse_json_field(row.get(field))
        return entries

    @staticmethod
    def _entry_aliases(entry):
        aliases = {entry.get("word", ""), entry.get("reading", "")}
        aliases.update(_flatten_strings(entry.get("forms")))
        return {s for s in aliases if s and len(s) <= 60}

    def lookup(self, query, reading=None):
        if not os.environ.get("TURSO_DATABASE_URL", "").strip() and not self.database_path.exists():
            return []
        phrase_candidates, token_candidates = self._candidate_sets(query)
        if reading:
            phrase_candidates.add(query)
            token_candidates.setdefault(reading, [])
        candidates = sorted(phrase_candidates | set(token_candidates), key=lambda value: (-len(value), value))[:400]
        connection = self._connect()
        try:
            entries = self._fetch_candidates(connection, candidates)
        finally:
            connection.close()
        candidates_by_key = {}
        for candidate in candidates:
            candidates_by_key.setdefault(_canonical(candidate), []).append(candidate)
        matches = []
        for entry in entries:
            matched_candidates = set()
            for alias in self._entry_aliases(entry):
                matched_candidates.update(candidates_by_key.get(_canonical(alias), ()))
            for candidate in matched_candidates:
                is_phrase = candidate in phrase_candidates
                contexts = token_candidates.get(candidate, [])
                context = contexts[0] if contexts else {}
                matches.append({"surface": context.get("surface", candidate),
                                "base_form": context.get("base_form", entry.get("word", candidate)),
                                "reading": context.get("reading", entry.get("reading", "")),
                                "surface_reading": context.get("surface_reading", ""),
                                "part_of_speech": context.get("part_of_speech", ""),
                                "is_conjugated": context.get("surface", candidate) != context.get("base_form", entry.get("word", candidate)),
                                "match_type": "phrase" if is_phrase else "token",
                                "query_candidate": candidate,
                                "entries": [entry]})
        # `score` is TEXT in this SQLite schema, so it must be numerically
        # converted by SQL before sorting; Python never negates the stored string.
        matches.sort(key=lambda x: -len(x["surface"]))
        unique, seen = [], set()
        for match in matches:
            row = match["entries"][0]
            key = (row.get("entry_id"), row.get("word"), match["surface"])
            if key not in seen:
                seen.add(key)
                unique.append(match)
        return unique


def analyze_word(text):
    results = []
    for token in _tokenizer.tokenize(text, _mode):
        base = token.dictionary_form()
        if base == "*":
            base = token.normalized_form()
        bases = _tokenizer.tokenize(base, _mode)
        results.append({"surface": token.surface(), "base_form": base,
                        "reading": "".join(t.reading_form() for t in bases) if bases else token.reading_form(),
                        "surface_reading": token.reading_form(), "part_of_speech": token.part_of_speech()[0]})
    return results


def search_word(word, reading=None):
    adapter = JitendexSQLiteAdapter()
    return [entry for group in adapter.lookup(word, reading=reading) for entry in group["entries"]]


def lookup_text(text, adapter=None):
    """Use one local indexed lookup for phrases and tokens, then annotate results."""
    adapter = adapter or JitendexSQLiteAdapter()
    if isinstance(adapter, JitendexSQLiteAdapter):
        all_matches = adapter.lookup(text)
        phrase_matches = [match for match in all_matches if match.get("match_type") == "phrase"]
        token_matches = [match for match in all_matches if match.get("match_type") == "token"]
        phrase_texts = [match.get("query_candidate", "") for match in phrase_matches]
        found_ids = {str(entry.get("entry_id")) for group in phrase_matches for entry in group.get("entries", [])}
        results = list(phrase_matches)
        base_candidates_found = {
            str(match.get("base_form"))
            for match in token_matches
            if str(match.get("query_candidate")) in {
                str(match.get("base_form")), str(match.get("reading"))
            }
        }
        for match in token_matches:
            if str(match["query_candidate"]) not in {
                str(match.get("base_form")), str(match.get("surface")), str(match.get("reading"))
            }:
                continue
            if any(match["query_candidate"] in phrase for phrase in phrase_texts):
                continue
            if (match.get("surface") != match.get("base_form")
                    and str(match.get("query_candidate")) == str(match.get("surface"))
                    and str(match.get("base_form")) in base_candidates_found):
                continue
            record = match["entries"][0]
            if str(record.get("entry_id")) in found_ids:
                continue
            found_ids.add(str(record.get("entry_id")))
            results.append(match)
        return results

    phrase_matches = adapter.lookup(text)
    found_ids = {entry.get("entry_id") for group in phrase_matches for entry in group.get("entries", [])}
    allowed_pos = {"名詞", "動詞", "形容詞", "形状詞", "副詞", "連体詞", "接続詞", "感動詞", "代名詞"}
    for token in analyze_word(text):
        if token["part_of_speech"] not in allowed_pos:
            continue
        for candidate in dict.fromkeys((token["base_form"], token["surface"])):
            for entry in (adapter.lookup(candidate) if candidate else []):
                for record in entry.get("entries", []):
                    if record.get("entry_id") in found_ids:
                        continue
                    found_ids.add(record.get("entry_id"))
                    phrase_matches.append({**entry, "surface": token["surface"], "base_form": token["base_form"],
                                           "reading": token["reading"], "surface_reading": token["surface_reading"],
                                           "part_of_speech": token["part_of_speech"],
                                           "is_conjugated": token["surface"] != token["base_form"], "match_type": "token"})
    return phrase_matches

