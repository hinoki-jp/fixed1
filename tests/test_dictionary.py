import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.dictionary import JitendexSQLiteAdapter, lookup_text


class DictionaryLookupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "jitendex.db"
        with sqlite3.connect(self.db) as connection:
            connection.execute("""CREATE TABLE terms (
                id INTEGER PRIMARY KEY, word TEXT, reading TEXT, term_tags TEXT,
                entry_id INTEGER, rules TEXT, score TEXT, part_of_speech TEXT,
                definitions TEXT, examples TEXT, attribution TEXT, forms TEXT,
                raw_entry_json TEXT)""")
            connection.execute("INSERT INTO terms VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                1, "御免なさい", "ごめんなさい", "[]", 1270680, "[]", "100",
                '["Expression"]', '["I am sorry"]', '[]', '[]', "[]", "{}"))
            connection.execute("INSERT INTO terms VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                2, "ご免なさい", "ごめんなさい", "[]", 1270680, "[]", "95",
                '["Expression"]', '["I am sorry"]', '[]', '[]', "[]", "{}"))
            connection.execute("INSERT INTO terms VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                3, "遅れる", "おくれる", "[]", 1589040, "[]", "90",
                '["Verb"]', '["to be late"]', '[]', '[]',
                json.dumps(["遅れる"], ensure_ascii=False), "{}"))
        connection.close()

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_kana_phrase_and_spelling_forms(self):
        adapter = JitendexSQLiteAdapter(self.db)
        for query in ("ごめんなさい", "御免なさい", "ご免なさい"):
            with self.subTest(query=query):
                matches = adapter.lookup(query)
                self.assertIn(1270680, [m["entries"][0]["entry_id"] for m in matches])

    def test_phrase_and_inflected_token(self):
        results = lookup_text("ごめんなさい、遅れました", JitendexSQLiteAdapter(self.db))
        entry_ids = [item["entries"][0]["entry_id"] for item in results]
        self.assertIn(1270680, entry_ids)
        self.assertIn(1589040, entry_ids)
        inflected = next(item for item in results if item["entries"][0]["entry_id"] == 1589040)
        self.assertEqual(inflected["base_form"], "遅れる")
        self.assertTrue(inflected["is_conjugated"])


    def test_fetch_candidates_accepts_turso_list_result(self):
        row = {
            "id": 10, "word": "猫", "reading": "ねこ", "term_tags": "[]",
            "entry_id": 10, "rules": "[]", "score": "100",
            "part_of_speech": '["Noun"]', "definitions": '["cat"]',
            "examples": "[]", "attribution": "[]", "forms": '["ねこ"]',
            "raw_entry_json": "{}",
        }

        class ListConnection:
            def execute(self, sql, parameters):
                return [row]

        entries = JitendexSQLiteAdapter(self.db)._fetch_candidates(
            ListConnection(), ["猫"]
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["word"], "猫")
        self.assertEqual(entries[0]["definitions"], ["cat"])
        self.assertEqual(entries[0]["forms"], ["ねこ"])

    def test_fetch_candidates_accepts_sqlite_cursor_result(self):
        row = {
            "id": 11, "word": "犬", "reading": "いぬ", "term_tags": "[]",
            "entry_id": 11, "rules": "[]", "score": "90",
            "part_of_speech": '["Noun"]', "definitions": '["dog"]',
            "examples": "[]", "attribution": "[]", "forms": "[]",
            "raw_entry_json": "{}",
        }

        class Cursor:
            def fetchall(self):
                return [row]

        class CursorConnection:
            def execute(self, sql, parameters):
                return Cursor()

        entries = JitendexSQLiteAdapter(self.db)._fetch_candidates(
            CursorConnection(), ["犬"]
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["word"], "犬")
        self.assertEqual(entries[0]["definitions"], ["dog"])

    def test_fetch_candidates_returns_empty_for_no_candidates(self):
        class ConnectionThatMustNotExecute:
            def execute(self, sql, parameters):
                raise AssertionError("execute must not be called for empty candidates")

        entries = JitendexSQLiteAdapter(self.db)._fetch_candidates(
            ConnectionThatMustNotExecute(), []
        )
        self.assertEqual(entries, [])


if __name__ == "__main__":
    unittest.main()
