"""Smoke test for the pinned MRMP source manifest."""

import unittest

from research.ecp_mc.linguistic_research import build_mrmp_evidence_references
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_PINNED_BLOBS,
    MRMP_SOURCE_REVISION,
)


class MRMPManifestSmokeTests(unittest.TestCase):
    def test_pinned_manifest_is_available_through_adapter(self):
        self.assertEqual(len(MRMP_SOURCE_REVISION), 40)
        self.assertIn(
            "multi_relational_multi_party_chat_corpus/dialogues/B_family/B10901.json",
            MRMP_PINNED_BLOBS,
        )
        self.assertTrue(callable(build_mrmp_evidence_references))


if __name__ == "__main__":
    unittest.main()
