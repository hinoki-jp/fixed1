"""Tests for explicit Editorial Brief source and policy constraints."""

import unittest

from research.ecp_mc.article.editorial_brief import (
    create_editorial_brief,
    validate_editorial_brief,
)
from research.ecp_mc.article.source_selection import load_source_selection


class EditorialBriefTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))

    def test_creates_brief_with_exact_selected_scope_and_length_policy(self):
        brief = create_editorial_brief(
            brief_id="ECP-3E-BRIEF-01",
            revision="r1",
            topic="Three independent dialogue examples",
            purpose="Internal deterministic transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja",
            register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=("TRACEABILITY", "PROPOSITION_PRESERVATION",
                                 "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE"),
        )
        self.assertEqual(brief.source_dialogue_ids, ("MC-D01", "MC-D02", "MC-D03"))
        self.assertEqual(brief.length_policy_id, "ECP-MC-SHORT-ARTICLE-LENGTH")
        self.assertEqual(brief.length_policy_version, "1.0")
        self.assertEqual(brief.inference_policy, "DISABLED")
        validate_editorial_brief(brief, self.selection)

    def test_rejects_brief_with_different_source_selection(self):
        brief = create_editorial_brief(
            brief_id="ECP-3E-BRIEF-02",
            revision="r1",
            topic="One dialogue",
            purpose="Research",
            target_audience="Internal",
            target_language="ja",
            register="plain",
            source_selection=self.selection,
            review_requirements=("TRACEABILITY",),
        )
        other = load_source_selection(("MC-D01",))
        with self.assertRaises(ValueError):
            validate_editorial_brief(brief, other)


if __name__ == "__main__":
    unittest.main()
