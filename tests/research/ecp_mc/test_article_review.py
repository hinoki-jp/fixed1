"""Structural review gate tests; no Human or linguistic approval is inferred."""

import unittest
from dataclasses import replace

from research.ecp_mc.article.article_composer import build_article_candidate
from research.ecp_mc.article.review import review_article_candidate
from research.ecp_mc.article.source_selection import load_source_selection
from research.ecp_mc.article.editorial_brief import create_editorial_brief


class ArticleReviewTests(unittest.TestCase):
    def setUp(self):
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = create_editorial_brief(
            brief_id="3e-review-brief", revision="1",
            topic="三つの会話例",
            purpose="Internal deterministic Dialogue-to-Article transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja", register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=(
                "PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE", "LINGUISTIC_REVIEW_REQUIRED",
            ),
        )
        self.bundle = build_article_candidate(self.selection, self.brief)

    def review(self, **overrides):
        return review_article_candidate(
            overrides.get("article", self.bundle.article),
            overrides.get("selection", self.selection),
            overrides.get("brief", self.brief),
            overrides.get("proposition_report", self.bundle.proposition_report),
            overrides.get("traceability_report", self.bundle.traceability_report),
            overrides.get("transformations", self.bundle.transformations),
        )

    def test_structural_review_passes_without_promoting_approval(self):
        report = self.review()
        self.assertEqual(report.structural_status, "PASS")
        self.assertEqual(report.editorial_status, "REVIEW_REQUIRED")
        self.assertEqual(report.human_review_status, "NOT_PERFORMED")
        self.assertEqual(
            report.required_reviews,
            ("HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE", "LINGUISTIC_REVIEW_REQUIRED"),
        )
        self.assertEqual(
            report.linguistic_dimensions,
            (("Grammar", "Unverified"), ("Naturalness", "Unverified"),
             ("Context", "Unverified"), ("Meaning", "Unverified")),
        )

    def test_missing_human_or_linguistic_review_requirement_blocks(self):
        brief = replace(self.brief, review_requirements=("TRACEABILITY_REQUIRED",))
        report = self.review(brief=brief)
        self.assertEqual(report.structural_status, "BLOCKED")
        self.assertTrue(any("Human Review" in issue for issue in report.issues))
        self.assertTrue(any("linguistic review" in issue.lower() for issue in report.issues))

    def test_wrong_language_or_inference_policy_blocks(self):
        brief = replace(self.brief, target_language="en")
        report = self.review(brief=brief)
        self.assertEqual(report.structural_status, "BLOCKED")
        self.assertTrue(any("language/inference" in issue for issue in report.issues))

    def test_overlength_candidate_is_blocked_not_truncated(self):
        article = replace(
            self.bundle.article,
            measured_grapheme_clusters=401,
            length_status="LENGTH_LIMIT_EXCEEDED",
        )
        report = self.review(article=article)
        self.assertEqual(report.structural_status, "BLOCKED")
        self.assertTrue(any("400 Unicode EGC" in issue for issue in report.issues))
        self.assertEqual(article.body, self.bundle.article.body)

    def test_invalid_traceability_or_proposition_report_blocks(self):
        bad_trace = replace(self.bundle.traceability_report, valid=False, issues=("broken lineage",))
        self.assertEqual(self.review(traceability_report=bad_trace).structural_status, "BLOCKED")
        bad_prop = replace(self.bundle.proposition_report, valid=False, issues=("bad proposition",))
        self.assertEqual(self.review(proposition_report=bad_prop).structural_status, "BLOCKED")

    def test_article_model_refuses_approval_promotion(self):
        with self.assertRaises(ValueError):
            replace(self.bundle.article, article_status="APPROVED")


if __name__ == "__main__":
    unittest.main()
