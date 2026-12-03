"""E4 Naturalness evidence decomposition tests."""
from __future__ import annotations

import hashlib
import unittest

from research.ecp_mc.linguistic_evaluation import EvaluationSubject, EvidenceRef
from research.ecp_mc.linguistic_integration.naturalness_profiles import (
    BCCWJQueryObservation, adapt_bccwj_query_observation, get_naturalness_profile,
)
from research.ecp_mc.linguistic_integration.naturalness_evidence import (
    DispersionEvidence, NormingEvidence, assess_register_fit,
    build_naturalness_evidence_report, frequency_from_bccwj_query,
)


def ref(name: str) -> EvidenceRef:
    return EvidenceRef(name, 1, hashlib.sha256(name.encode()).hexdigest())


def subject() -> EvaluationSubject:
    return EvaluationSubject("subject-e4", 1, "ja", "sentence", (ref("target:e4"),))


class NaturalnessEvidenceTests(unittest.TestCase):
    def test_bccwj_frequency_is_normalized_but_not_a_score(self):
        observation = BCCWJQueryObservation(
            profile_id="NAT-WRITTEN-BCCWJ1",
            query_fingerprint_sha256=hashlib.sha256("学校に行く".encode()).hexdigest(),
            query_method="lemma_sequence",
            corpus_edition="BCCWJ1",
            genre_stratum="books",
            period_stratum="1986-2006",
            hit_count=12,
            denominator=1000000,
            denominator_unit="tokens",
            queried_at="2026-12-04T00:00:00+00:00",
            interface_name="Shonagon",
            source_locator="https://clrd.ninjal.ac.jp/bccwj/en/",
        )
        result = frequency_from_bccwj_query(adapt_bccwj_query_observation(observation))
        self.assertEqual(result.rate_per_million, 12.0)
        self.assertEqual(result.hit_count, 12)
        self.assertEqual(result.denominator, 1000000)

    def test_dispersion_reports_coverage_and_entropy_independently(self):
        result = DispersionEvidence(
            profile_id="NAT-CHAT-MRMP",
            observation_refs=(ref("dispersion:1"),),
            unit_type="dialogue",
            unit_fingerprints=tuple(hashlib.sha256(f"d{i}".encode()).hexdigest() for i in range(4)),
            hit_counts_by_unit=(10, 0, 0, 10),
            frame_description="All dialogues in the declared First-time stratum",
        )
        self.assertEqual(result.unit_coverage_rate, 0.5)
        self.assertAlmostEqual(result.normalized_entropy, 1.0)

    def test_register_fit_is_profile_compatibility_not_quality(self):
        profile = get_naturalness_profile("NAT-CHAT-MRMP")
        result = assess_register_fit(
            profile=profile,
            target_register=profile.register,
            target_genre_or_medium=profile.genre_or_medium,
            evidence_refs=(profile.evidence_ref,),
        )
        self.assertEqual(result.state, "MATCH")
        self.assertNotIn("naturalness_score", result.__dataclass_fields__)

    def test_bccwj_register_fit_requires_matching_genre_stratum(self):
        profile = get_naturalness_profile("NAT-WRITTEN-BCCWJ1")
        unverified = assess_register_fit(
            profile=profile, target_register=profile.register,
            target_genre_or_medium="books", evidence_refs=(profile.evidence_ref,),
        )
        self.assertEqual(unverified.state, "UNVERIFIED")
        matched = assess_register_fit(
            profile=profile, target_register=profile.register,
            target_genre_or_medium="books", reference_genre_stratum="books",
            evidence_refs=(profile.evidence_ref,),
        )
        self.assertEqual(matched.state, "MATCH")
        mismatch = assess_register_fit(
            profile=profile, target_register=profile.register,
            target_genre_or_medium="books", reference_genre_stratum="newspapers",
            evidence_refs=(profile.evidence_ref,),
        )
        self.assertEqual(mismatch.state, "PARTIAL_MATCH")

    def test_missing_register_metadata_is_unverified(self):
        profile = get_naturalness_profile("NAT-CHAT-MRMP")
        result = assess_register_fit(
            profile=profile, target_register=None, target_genre_or_medium="multi-party text chat",
            evidence_refs=(profile.evidence_ref,),
        )
        self.assertEqual(result.state, "UNVERIFIED")

    def test_norming_keeps_histogram_population_and_review_status(self):
        result = NormingEvidence(
            profile_id="NAT-CHAT-MRMP",
            evidence_refs=(ref("norming:1"),),
            rater_population="Independent Japanese-language raters; population details pending review",
            rater_count=10,
            rated_item_count=4,
            rating_count=40,
            scale_min=1,
            scale_max=5,
            rating_histogram=(2, 5, 10, 15, 8),
            psychometric_review_state="NOT_REVIEWED",
            limitations=("Small illustrative sample",),
            rights_status="REVIEW_REQUIRED",
        )
        self.assertEqual(sum(result.rating_histogram), 40)
        self.assertEqual(result.psychometric_review_state, "NOT_REVIEWED")

    def test_report_does_not_collapse_channels_or_generate_score(self):
        profile = get_naturalness_profile("NAT-CHAT-MRMP")
        register = assess_register_fit(
            profile=profile, target_register=profile.register,
            target_genre_or_medium=profile.genre_or_medium,
            evidence_refs=(profile.evidence_ref,),
        )
        report = build_naturalness_evidence_report(
            subject=subject(), report_id="report-1", profile_id="NAT-CHAT-MRMP",
            register_fit=register, limitations=("MRMP rights status requires clarification",),
        )
        self.assertEqual(report.available_channels, ("register_fit",))
        self.assertEqual(set(report.missing_channels), {"frequency", "dispersion", "norming"})
        self.assertFalse(hasattr(report, "overall_score"))
        self.assertFalse(hasattr(report, "overall_status"))
        self.assertEqual(report.target_evidence_refs, subject().target_evidence_refs)
        self.assertEqual(report.profile_evidence_ref, profile.evidence_ref)

    def test_report_rejects_language_profile_mismatch(self):
        english_subject = EvaluationSubject("subject-en", 1, "en", "sentence", (ref("target:en"),))
        with self.assertRaisesRegex(ValueError, "language does not match"):
            build_naturalness_evidence_report(
                subject=english_subject, report_id="wrong-language", profile_id="NAT-CHAT-MRMP"
            )

    def test_rejects_profile_mixing(self):
        with self.assertRaisesRegex(ValueError, "does not match selected profile"):
            build_naturalness_evidence_report(
                subject=subject(), report_id="bad", profile_id="NAT-CHAT-MRMP",
                frequency=frequency_from_bccwj_query(adapt_bccwj_query_observation(
                    BCCWJQueryObservation(
                        profile_id="NAT-WRITTEN-BCCWJ1",
                        query_fingerprint_sha256="a" * 64,
                        query_method="exact",
                        corpus_edition="BCCWJ1",
                        genre_stratum="books",
                        period_stratum="1986-2006",
                        hit_count=1,
                        denominator=10,
                        denominator_unit="tokens",
                        queried_at="2026-12-04T00:00:00+00:00",
                        interface_name="Shonagon",
                        source_locator="https://clrd.ninjal.ac.jp/bccwj/en/",
                    )
                )),
            )

    def test_cejc_cannot_be_used_for_unsupported_frequency_or_dispersion(self):
        with self.assertRaisesRegex(ValueError, "query-limited"):
            build_naturalness_evidence_report(
                subject=subject(), report_id="cejc", profile_id="NAT-SPOKEN-CEJC",
                dispersion=DispersionEvidence(
                    profile_id="NAT-SPOKEN-CEJC",
                    observation_refs=(ref("cejc:1"),), unit_type="conversation",
                    unit_fingerprints=(hashlib.sha256(b"c1").hexdigest(),),
                    hit_counts_by_unit=(1,), frame_description="illustrative",
                ),
            )


if __name__ == "__main__":
    unittest.main()
