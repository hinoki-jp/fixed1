"""Tests for Naturalness profile registry and E2 adapters (E3B)."""
from __future__ import annotations

import hashlib
import json
import unittest

from research.ecp_mc.linguistic_evaluation import EvaluationSubject, EvidenceRef
from research.ecp_mc.linguistic_integration.naturalness_profiles import (
    BCCWJQueryObservation,
    NATURALNESS_REFERENCE_PROFILES,
    RIGHTS_REVIEW,
    RIGHTS_RESTRICTED,
    adapt_bccwj_query_observation,
    build_naturalness_readiness,
    get_naturalness_profile,
)


def ref(name: str) -> EvidenceRef:
    return EvidenceRef(name, 1, hashlib.sha256(name.encode()).hexdigest())


def subject() -> EvaluationSubject:
    target = ref("target:sample-1")
    return EvaluationSubject("subject-1", 1, "ja", "sentence", (target,))


class NaturalnessRegistryTests(unittest.TestCase):
    def test_mrmp_profile_uses_actual_full_corpus_population_and_keeps_rights_separate(self):
        profile = get_naturalness_profile("NAT-CHAT-MRMP")
        self.assertIn("66 MRMP corpus participants", profile.comparison_population)
        self.assertIn("960 dialogues", profile.comparable_reference_basis)
        self.assertIn("100,680 utterances", profile.comparable_reference_basis)
        self.assertEqual(profile.rights_status, RIGHTS_REVIEW)
        self.assertTrue(profile.full_sentence_comparison)
        self.assertNotIn("native speakers", profile.comparison_population.lower())

    def test_mrmp_profile_builds_e2_eligible_without_creating_quality_result(self):
        result = build_naturalness_readiness(
            subject=subject(), profile_id="NAT-CHAT-MRMP", eligibility_id="elig-mrmp"
        )
        self.assertEqual(result.decision, "ELIGIBLE")
        self.assertEqual(result.dimension_id, "naturalness")
        self.assertEqual(result.missing_components, ())
        self.assertEqual(result.requirement_profile_id, "naturalness-minimum")
        self.assertFalse(hasattr(result, "naturalness_score"))

    def test_unknown_profile_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unknown Naturalness profile"):
            build_naturalness_readiness(
                subject=subject(), profile_id="NAT-UNKNOWN", eligibility_id="x"
            )

    def test_registry_has_separate_bccwj_editions(self):
        self.assertNotEqual(
            NATURALNESS_REFERENCE_PROFILES["NAT-WRITTEN-BCCWJ1"].evidence_ref,
            NATURALNESS_REFERENCE_PROFILES["NAT-WRITTEN-BCCWJ2"].evidence_ref,
        )

    def test_cejc_is_query_limited_and_not_full_sentence_eligible(self):
        profile = get_naturalness_profile("NAT-SPOKEN-CEJC")
        self.assertEqual(profile.rights_status, RIGHTS_RESTRICTED)
        self.assertEqual(profile.capability, "MORPHOLOGICAL_QUERY_ONLY")
        self.assertFalse(profile.full_sentence_comparison)
        with self.assertRaisesRegex(ValueError, "query-limited"):
            build_naturalness_readiness(
                subject=subject(), profile_id="NAT-SPOKEN-CEJC", eligibility_id="x"
            )


class BCCWJObservationAdapterTests(unittest.TestCase):
    def observation(self):
        return BCCWJQueryObservation(
            profile_id="NAT-WRITTEN-BCCWJ1",
            query_fingerprint_sha256=hashlib.sha256("学校に行く".encode()).hexdigest(),
            query_method="exact_lemma_sequence",
            corpus_edition="BCCWJ1",
            genre_stratum="books",
            period_stratum="1986-2006",
            hit_count=18,
            denominator=104300000,
            denominator_unit="words",
            queried_at="2026-12-04T00:00:00+00:00",
            interface_name="Shonagon",
            source_locator="https://www2.ninjal.ac.jp/...",
        )

    def test_stores_aggregate_counts_and_query_metadata_only(self):
        result = adapt_bccwj_query_observation(self.observation())
        data = json.loads(result.aggregate_json)
        self.assertEqual(data["hit_count"], 18)
        self.assertEqual(data["denominator"], 104300000)
        self.assertEqual(data["genre_stratum"], "books")
        self.assertNotIn("query_text", data)
        self.assertNotIn("excerpt", data)
        self.assertNotIn("kwic", data)
        self.assertEqual(result.evidence_ref.content_sha256,
                         hashlib.sha256(result.aggregate_json.encode()).hexdigest())

    def test_rejects_bccwj_edition_profile_mismatch(self):
        with self.assertRaisesRegex(ValueError, "does not match profile_id"):
            BCCWJQueryObservation(
                profile_id="NAT-WRITTEN-BCCWJ1",
                query_fingerprint_sha256="a" * 64,
                query_method="exact",
                corpus_edition="BCCWJ2",
                genre_stratum="books",
                period_stratum="2006-2010",
                hit_count=1,
                denominator=100,
                denominator_unit="words",
                queried_at="2026-12-04T00:00:00+00:00",
                interface_name="Chunagon",
                source_locator="https://example.org",
            )

    def test_rejects_invalid_aggregate_counts(self):
        with self.assertRaisesRegex(ValueError, "0 <= hit_count"):
            BCCWJQueryObservation(
                profile_id="NAT-WRITTEN-BCCWJ2",
                query_fingerprint_sha256="a" * 64,
                query_method="exact",
                corpus_edition="BCCWJ2",
                genre_stratum="books",
                period_stratum="2006-2010",
                hit_count=11,
                denominator=10,
                denominator_unit="words",
                queried_at="2026-12-04T00:00:00+00:00",
                interface_name="Chunagon",
                source_locator="https://example.org",
            )

    def test_bccwj_query_observation_can_complete_reference_basis(self):
        obs = adapt_bccwj_query_observation(self.observation())
        result = build_naturalness_readiness(
            subject=subject(),
            profile_id="NAT-WRITTEN-BCCWJ1",
            eligibility_id="elig-bccwj",
            observation_evidence=(obs.evidence_ref,),
        )
        self.assertEqual(result.decision, "ELIGIBLE")
        self.assertIn("comparable_reference_basis", result.available_components)

    def test_bccwj_requires_a_query_observation(self):
        with self.assertRaisesRegex(ValueError, "requires at least one aggregate query observation"):
            build_naturalness_readiness(
                subject=subject(), profile_id="NAT-WRITTEN-BCCWJ1", eligibility_id="elig-bccwj-missing"
            )

    def test_bccwj_observation_cannot_be_reused_across_editions(self):
        obs = adapt_bccwj_query_observation(self.observation())
        with self.assertRaisesRegex(ValueError, "does not match selected profile"):
            build_naturalness_readiness(
                subject=subject(), profile_id="NAT-WRITTEN-BCCWJ2",
                eligibility_id="elig-bccwj-wrong-edition", observation_evidence=(obs.evidence_ref,)
            )

    def test_subject_language_must_match_profile(self):
        english_subject = EvaluationSubject("subject-en", 1, "en", "sentence", (ref("target:english"),))
        with self.assertRaisesRegex(ValueError, "language does not match"):
            build_naturalness_readiness(
                subject=english_subject, profile_id="NAT-CHAT-MRMP", eligibility_id="elig-language-mismatch"
            )


if __name__ == "__main__":
    unittest.main()
