"""Traceability audit tests for exact spans and complete derived hierarchy."""

import unittest
from dataclasses import replace

from research.ecp_mc.article.article_composer import build_article_candidate
from research.ecp_mc.article.traceability import audit_article_traceability


class TraceabilityTests(unittest.TestCase):
    def setUp(self):
        from research.ecp_mc.article.source_selection import load_source_selection
        from research.ecp_mc.article.editorial_brief import create_editorial_brief
        self.selection = load_source_selection(("MC-D01", "MC-D02", "MC-D03"))
        self.brief = create_editorial_brief(
            brief_id="3e-traceability-brief", revision="1",
            topic="三つの会話例",
            purpose="Internal deterministic Dialogue-to-Article transformation research",
            target_audience="Internal ECP-MC researchers",
            target_language="ja", register="plain explanatory style",
            target_level="N5-compatible target; not verified",
            source_selection=self.selection,
            review_requirements=("PROPOSITION_PRESERVATION", "TRACEABILITY_REQUIRED",
                                 "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE",
                                 "LINGUISTIC_REVIEW_REQUIRED"),
        )
        self.bundle = build_article_candidate(self.selection, self.brief)

    def audit(self, **overrides):
        return audit_article_traceability(
            overrides.get("selection", self.selection),
            overrides.get("ledger", self.bundle.ledger),
            overrides.get("claim_graph", self.bundle.claim_graph),
            overrides.get("proposition_report", self.bundle.proposition_report),
            overrides.get("sentences", self.bundle.sentences),
            overrides.get("transformations", self.bundle.transformations),
            overrides.get("paragraphs", self.bundle.paragraphs),
            overrides.get("sections", self.bundle.sections),
            overrides.get("article", self.bundle.article),
        )

    def test_full_article_traceability_audit_passes(self):
        report = self.audit()
        self.assertTrue(report.valid, report.issues)
        self.assertEqual(report.checked_sentence_ids, tuple(sorted(self.bundle.article.sentence_ids)))
        self.assertEqual(report.checked_claim_ids, tuple(sorted(self.bundle.article.claim_ids)))
        self.assertEqual(report.checked_evidence_ids, tuple(sorted(self.bundle.article.evidence_ids)))

    def test_wrong_source_segment_offset_is_detected(self):
        target = next(row for row in self.bundle.ledger.records if row.evidence_kind == "UTTERANCE_SEGMENT")
        changed = replace(target, start_offset=target.start_offset + 1, end_offset=target.end_offset + 1)
        ledger = replace(
            self.bundle.ledger,
            records=tuple(changed if row.evidence_id == target.evidence_id else row
                          for row in self.bundle.ledger.records),
        )
        report = self.audit(ledger=ledger)
        self.assertFalse(report.valid)
        self.assertTrue(any("exact source text/span differs" in issue for issue in report.issues))

    def test_sentence_provenance_mismatch_is_detected(self):
        target = self.bundle.sentences[0]
        changed = replace(target, provenance_json='{"claim_ids":[],"evidence_ids":[]}')
        sentences = (changed,) + self.bundle.sentences[1:]
        report = self.audit(sentences=sentences)
        self.assertFalse(report.valid)
        self.assertTrue(any("serialized provenance differs" in issue for issue in report.issues))

    def test_article_body_mutation_is_detected(self):
        changed = replace(self.bundle.article, body=self.bundle.article.body + "不正な追記")
        report = self.audit(article=changed)
        self.assertFalse(report.valid)
        self.assertTrue(any("Article body differs" in issue for issue in report.issues))

    def test_invalid_proposition_report_blocks_traceability_acceptance(self):
        changed = replace(self.bundle.proposition_report, valid=False, issues=("source mismatch",))
        report = self.audit(proposition_report=changed)
        self.assertFalse(report.valid)
        self.assertTrue(any("proposition validation" in issue.lower() for issue in report.issues))


if __name__ == "__main__":
    unittest.main()
