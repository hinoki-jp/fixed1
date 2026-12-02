from __future__ import annotations
import unittest
from research.ecp_mc.grapheme_segmenter import (
    EGC_PACKAGE_VERSION, EGC_POLICY_ID, GraphemeSegmentationError, segment_graphemes
)
from importlib import metadata

class GraphemeSegmenterTests(unittest.TestCase):
    def test_exact_pinned_package_is_installed(self):
        self.assertEqual(metadata.version("regex"), EGC_PACKAGE_VERSION)
        self.assertEqual(EGC_PACKAGE_VERSION, "2026.11.30")

    def test_japanese_combining_dakuten_is_one_cluster_without_normalization(self):
        source="か\u3099"
        self.assertEqual(segment_graphemes(source), [source])
        self.assertEqual("".join(segment_graphemes(source)), source)

    def test_halfwidth_kana_is_preserved(self):
        self.assertEqual(segment_graphemes("ｶﾞ"), ["ｶﾞ"])

    def test_duplicate_graphemes_remain_two_clusters(self):
        self.assertEqual(segment_graphemes("ああ"), ["あ","あ"])

    def test_empty_input(self):
        self.assertEqual(segment_graphemes(""), [])

    def test_wrong_input_type_rejected(self):
        with self.assertRaises(TypeError):
            segment_graphemes(b"abc")

    def test_policy_is_explicit(self):
        self.assertEqual(EGC_POLICY_ID, "UAX29-49-UNICODE-18.0.0-regex-2026.11.30")

if __name__ == "__main__":
    unittest.main()
