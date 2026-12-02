"""Contract tests for immutable ECP-MC-3E source and brief models."""

import dataclasses
import unittest

from research.ecp_mc.article.models import EditorialBrief, SourceAttribution


class ArticleModelTests(unittest.TestCase):
    def test_source_attribution_is_explicitly_unverified(self):
        value = SourceAttribution(
            dialogue_id="D1", turn_id="T1", source_id="SRC1",
            reported_origin="human-authored draft for ECP-MC pilot",
        )
        self.assertEqual(value.verification_status, "UNVERIFIED")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            value.reported_origin = "verified"

    def test_source_attribution_cannot_promote_legacy_origin(self):
        with self.assertRaises(ValueError):
            SourceAttribution("D1", "T1", "SRC1", "reported", "VERIFIED")

    def test_editorial_brief_rejects_inference_in_initial_baseline(self):
        with self.assertRaises(ValueError):
            EditorialBrief(
                brief_id="B1", revision="r1", topic="topic", purpose="research",
                target_audience="internal", target_language="ja", register="plain",
                target_level="N5 target", source_selection_id="S1",
                source_dialogue_ids=("D1",), inference_policy="ENABLED",
                quotation_policy="EXACT", review_requirements=("TRACEABILITY",),
                length_policy_id="ECP-MC-SHORT-ARTICLE-LENGTH",
                length_policy_version="1.0", template_version="v0.1",
            )

    def test_editorial_brief_requires_owner_length_policy(self):
        with self.assertRaises(ValueError):
            EditorialBrief(
                brief_id="B1", revision="r1", topic="topic", purpose="research",
                target_audience="internal", target_language="ja", register="plain",
                target_level=None, source_selection_id="S1",
                source_dialogue_ids=("D1",), inference_policy="DISABLED",
                quotation_policy="EXACT", review_requirements=("TRACEABILITY",),
                length_policy_id="OTHER", length_policy_version="1.0",
                template_version="v0.1",
            )


if __name__ == "__main__":
    unittest.main()
