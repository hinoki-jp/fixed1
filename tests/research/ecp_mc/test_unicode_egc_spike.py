"""Focused, deterministic tests for the isolated EGC spike harness."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research_apps.ecp_mc_spikes.unicode_egc_spike import (
    inspect_test_data,
    parse_grapheme_break_test,
    segment_regex,
    validate_test_data,
)


class UnicodeEgcGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            import regex  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("optional regex package is not installed")

    def test_hiragana_katakana_kanji_and_small_kana(self) -> None:
        self.assertEqual(segment_regex("あカ漢きゃ"), ["あ", "カ", "漢", "き", "ゃ"])

    def test_prolonged_sound_mark_is_preserved_as_its_own_cluster(self) -> None:
        self.assertEqual(segment_regex("スーパー"), ["ス", "ー", "パ", "ー"])

    def test_combining_dakuten_is_not_normalized(self) -> None:
        source = "か\\u3099"
        self.assertEqual(segment_regex(source), [source])
        self.assertEqual("".join(segment_regex(source)), source)

    def test_combining_handakuten_is_not_normalized(self) -> None:
        source = "は\\u309a"
        self.assertEqual(segment_regex(source), [source])
        self.assertEqual("".join(segment_regex(source)), source)

    def test_halfwidth_kana_and_voicing_mark_are_preserved(self) -> None:
        source = "ｶﾞ"
        self.assertEqual(segment_regex(source), [source])
        self.assertEqual("".join(segment_regex(source)), source)

    def test_duplicate_grapheme_values_remain_duplicate_entries(self) -> None:
        self.assertEqual(segment_regex("ああ"), ["あ", "あ"])

    def test_japanese_punctuation_boundaries_are_preserved(self) -> None:
        source = "猫、犬。"
        self.assertEqual(segment_regex(source), ["猫", "、", "犬", "。"])
        self.assertEqual("".join(segment_regex(source)), source)

    def test_malformed_unpaired_surrogate_is_preserved_without_normalization(self) -> None:
        source = "あ\\ud800い"
        actual = segment_regex(source)
        self.assertEqual("".join(actual), source)

    def test_empty_input(self) -> None:
        self.assertEqual(segment_regex(""), [])


class GraphemeBreakTestParserTests(unittest.TestCase):
    def _fixture(self, directory: str, content: str) -> Path:
        path = Path(directory) / "GraphemeBreakTest.txt"
        path.write_text(content, encoding="utf-8", newline="")
        return path

    def test_parses_boundaries_and_keeps_exact_codepoints(self) -> None:
        fixture = "# GraphemeBreakTest-18.0.0.txt\\n÷ 304B × 3099 ÷ 3002 ÷ # Japanese combining dakuten and punctuation\\n"
        with tempfile.TemporaryDirectory() as directory:
            path = self._fixture(directory, fixture)
            cases = list(parse_grapheme_break_test(path))
        self.assertEqual(cases, [(2, "か\\u3099。", ["か\\u3099", "。"])])

    def test_inspects_exact_bytes_header_and_case_count(self) -> None:
        fixture = "# GraphemeBreakTest-18.0.0.txt\\n÷ 3042 ÷\\n"
        with tempfile.TemporaryDirectory() as directory:
            path = self._fixture(directory, fixture)
            metadata = inspect_test_data(path)
        self.assertEqual(metadata["header"], "GraphemeBreakTest-18.0.0.txt")
        self.assertEqual(metadata["case_count"], 1)
        self.assertEqual(metadata["byte_count"], len(fixture.encode("utf-8")))
        self.assertEqual(len(metadata["sha256"]), 64)

    def test_rejects_wrong_unicode_header(self) -> None:
        fixture = "# GraphemeBreakTest-17.0.0.txt\\n÷ 3042 ÷\\n"
        with tempfile.TemporaryDirectory() as directory:
            path = self._fixture(directory, fixture)
            with self.assertRaisesRegex(ValueError, "Unexpected GraphemeBreakTest header"):
                validate_test_data(path, expected_case_count=1)

    def test_rejects_wrong_case_count(self) -> None:
        fixture = "# GraphemeBreakTest-18.0.0.txt\\n÷ 3042 ÷\\n"
        with tempfile.TemporaryDirectory() as directory:
            path = self._fixture(directory, fixture)
            with self.assertRaisesRegex(ValueError, "Unexpected GraphemeBreakTest case count"):
                validate_test_data(path, expected_case_count=853)


if __name__ == "__main__":
    unittest.main()
