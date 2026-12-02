"""Focused, deterministic tests for the isolated EGC spike harness."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research_apps.ecp_mc_spikes.unicode_egc_spike import (
    parse_grapheme_break_test,
    segment_regex,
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
        source = "か\u3099"
        self.assertEqual(segment_regex(source), [source])
        self.assertEqual("".join(segment_regex(source)), source)

    def test_combining_handakuten_is_not_normalized(self) -> None:
        source = "は\u309a"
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
        source = "あ\ud800い"
        actual = segment_regex(source)
        self.assertEqual("".join(actual), source)

    def test_empty_input(self) -> None:
        self.assertEqual(segment_regex(""), [])


class GraphemeBreakTestParserTests(unittest.TestCase):
    def test_parses_boundaries_and_keeps_exact_codepoints(self) -> None:
        fixture = "÷ 304B × 3099 ÷ 3002 ÷ # Japanese combining dakuten and punctuation\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mini-GraphemeBreakTest.txt"
            path.write_text(fixture, encoding="utf-8")
            cases = list(parse_grapheme_break_test(path))
        self.assertEqual(cases, [(1, "か\u3099。", ["か\u3099", "。"])])


if __name__ == "__main__":
    unittest.main()
