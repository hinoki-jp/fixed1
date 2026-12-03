"""Smoke test for the pinned MRMP source manifest."""

import unittest

from research.ecp_mc.linguistic_research import build_mrmp_evidence_references
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_PINNED_BLOBS,
    MRMP_SOURCE_REVISION,
    MRMP_DIALOGUE_ROOT,
    MRMP_INTERLOCUTORS_PATH,
    MRMP_LICENSE_PATH,
)


class MRMPManifestSmokeTests(unittest.TestCase):
    def test_pinned_manifest_is_available_through_adapter(self):
        self.assertEqual(len(MRMP_SOURCE_REVISION), 40)
        self.assertIn(
            "multi_relational_multi_party_chat_corpus/dialogues/B_family/B10901.json",
            MRMP_PINNED_BLOBS,
        )
        self.assertTrue(callable(build_mrmp_evidence_references))
        self.assertEqual(
            MRMP_PINNED_BLOBS[f"{MRMP_DIALOGUE_ROOT}/B10901.json"],
            "dd5a3de07adc517202ed28eba7bf4ddf36ea01d1",
        )
        self.assertEqual(
            MRMP_PINNED_BLOBS[MRMP_INTERLOCUTORS_PATH],
            "1f0e8e8425f995192e2150f8aa5686629c19fbb5",
        )
        self.assertEqual(
            MRMP_PINNED_BLOBS[MRMP_LICENSE_PATH],
            "7d4f96c54aa155a17387e64501c50b6a0469932c",
        )


if __name__ == "__main__":
    unittest.main()
