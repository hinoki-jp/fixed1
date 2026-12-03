"""Tests for Phase E2's independent dimension readiness contracts."""
from __future__ import annotations

import unittest
from dataclasses import replace

from research.ecp_mc.linguistic_evaluation import (
    EvaluationSubject, EvidenceRef, sha256_text,
)
from research.ecp_mc.linguistic_evaluation.dimensions import (
    BASE_REQUIREMENTS, CONDITIONAL_REQUIREMENTS, DIMENSION_CONTRACT_VERSION,
    ComponentEvidence, DimensionInputProfile, assess_dimension_eligibility,
    required_components, require_eligible_for_evaluation,
)


def ref(name: str) -> EvidenceRef:
    return EvidenceRef(f"evidence:{name}", 1, sha256_text(name))


def subject() -> EvaluationSubject:
    return EvaluationSubject(
        "subject-e2", 1, "ja", "utterance", (ref("target"),),
    )


def profile_for(dimension: str, *, features: tuple[str, ...] = (),
                omit: tuple[str, ...] = ()) -> DimensionInputProfile:
    components = required_components(dimension, features) - set(omit)
    return DimensionInputProfile(tuple(
        ComponentEvidence(name, subject().target_evidence_refs if name == "target_text" else (ref(name),)) for name in sorted(components)
    ), features)


class TestDimensionRequirementProfiles(unittest.TestCase):
    def test_four_dimensions_have_independent_base_requirements(self):
        self.assertEqual(BASE_REQUIREMENTS["grammar"], {"target_text", "language"})
        self.assertIn("comparable_reference_basis", BASE_REQUIREMENTS["naturalness"])
        self.assertIn("dialogue_context", BASE_REQUIREMENTS["context"])
        self.assertIn("comparison_proposition_or_representation", BASE_REQUIREMENTS["meaning"])
        self.assertNotIn("dialogue_context", BASE_REQUIREMENTS["grammar"])

    def test_each_dimension_is_eligible_when_its_own_requirements_are_present(self):
        for dimension in BASE_REQUIREMENTS:
            with self.subTest(dimension=dimension):
                result = assess_dimension_eligibility(
                    subject=subject(), dimension_id=dimension,
                    profile=profile_for(dimension), eligibility_id=f"ok-{dimension}",
                )
                self.assertEqual(result.decision, "ELIGIBLE")
                self.assertEqual(result.missing_components, ())
                self.assertEqual(result.requirement_profile_version, DIMENSION_CONTRACT_VERSION)

    def test_every_missing_base_component_blocks_that_dimension(self):
        for dimension, requirements in BASE_REQUIREMENTS.items():
            for missing in requirements:
                with self.subTest(dimension=dimension, missing=missing):
                    result = assess_dimension_eligibility(
                        subject=subject(), dimension_id=dimension,
                        profile=profile_for(dimension, omit=(missing,)),
                        eligibility_id=f"missing-{dimension}-{missing}",
                    )
                    self.assertEqual(result.decision, "NOT_ELIGIBLE")
                    self.assertIn(missing, result.missing_components)
                    with self.assertRaisesRegex(ValueError, "prohibited"):
                        require_eligible_for_evaluation(result)

    def test_grammar_does_not_require_context_by_default(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar"), eligibility_id="grammar-no-context",
        )
        self.assertEqual(result.decision, "ELIGIBLE")
        self.assertNotIn("dialogue_context", result.available_components)

    def test_target_text_component_must_match_subject_target_evidence(self):
        profile = DimensionInputProfile((
            ComponentEvidence("target_text", (ref("different-target"),)),
            ComponentEvidence("language", (ref("language"),)),
        ))
        with self.assertRaisesRegex(ValueError, "must cite every EvaluationSubject target"):
            assess_dimension_eligibility(
                subject=subject(), dimension_id="grammar",
                profile=profile, eligibility_id="wrong-target-evidence",
            )

    def test_naturalness_requires_register_and_comparable_reference_basis(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="naturalness",
            profile=profile_for("naturalness", omit=("register", "comparable_reference_basis")),
            eligibility_id="naturalness-no-reference",
        )
        self.assertEqual(result.decision, "NOT_ELIGIBLE")
        self.assertEqual(set(result.missing_components), {"register", "comparable_reference_basis"})

    def test_context_requires_context_and_participant_situation_information(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="context",
            profile=profile_for("context", omit=("dialogue_context", "participant_roles")),
            eligibility_id="context-incomplete",
        )
        self.assertEqual(result.decision, "NOT_ELIGIBLE")
        self.assertEqual(set(result.missing_components), {"dialogue_context", "participant_roles"})

    def test_meaning_sentence_semantics_does_not_automatically_require_dialogue(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="meaning",
            profile=profile_for("meaning"), eligibility_id="meaning-sentence",
        )
        self.assertEqual(result.decision, "ELIGIBLE")
        self.assertNotIn("dialogue_context", result.available_components)

    def test_meaning_speaker_intent_requires_rich_contextual_evidence(self):
        required = CONDITIONAL_REQUIREMENTS["meaning"]["speaker_intent"]
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="meaning",
            profile=profile_for("meaning", features=("speaker_intent",),
                                omit=("pragmatic_evidence", "listener_identity")),
            eligibility_id="intent-isolated",
        )
        self.assertEqual(result.decision, "NOT_ELIGIBLE")
        self.assertTrue(required.issuperset(result.missing_components))
        self.assertIn("pragmatic_evidence", result.missing_components)
        self.assertIn("listener_identity", result.missing_components)

    def test_deictic_and_ellipsis_meaning_require_dialogue_context(self):
        for feature in ("deictic_or_anaphoric", "ellipsis"):
            with self.subTest(feature=feature):
                result = assess_dimension_eligibility(
                    subject=subject(), dimension_id="meaning",
                    profile=profile_for("meaning", features=(feature,),
                                        omit=("dialogue_context",)),
                    eligibility_id=f"meaning-{feature}",
                )
                self.assertEqual(result.decision, "NOT_ELIGIBLE")
                self.assertIn("dialogue_context", result.missing_components)

    def test_method_specific_syntax_and_modality_are_conditional(self):
        syntax = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar", features=("requires_syntax",)),
            eligibility_id="grammar-syntax",
        )
        self.assertIn("syntactic_representation", syntax.available_components)
        context = assess_dimension_eligibility(
            subject=subject(), dimension_id="context",
            profile=profile_for("context", features=("requires_prosody",),
                                omit=("audio_signal",)),
            eligibility_id="context-prosody",
        )
        self.assertEqual(context.decision, "NOT_ELIGIBLE")
        self.assertIn("audio_signal", context.missing_components)

    def test_eligibility_revalidates_conditional_requirements_from_profile_id(self):
        eligible = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar", features=("requires_syntax",)),
            eligibility_id="grammar-syntax-eligible",
        )
        self.assertIn("requires_syntax", eligible.requirement_profile_id)
        tampered = replace(
            eligible,
            available_components=("language", "target_text"),
        )
        with self.assertRaisesRegex(ValueError, "syntactic_representation"):
            require_eligible_for_evaluation(tampered)

    def test_relationship_metadata_is_conditional_for_context_and_meaning(self):
        for dimension in ("context", "meaning"):
            with self.subTest(dimension=dimension):
                feature_profile = profile_for(
                    dimension, features=("requires_relationship_metadata",),
                    omit=("participant_relationship",),
                )
                result = assess_dimension_eligibility(
                    subject=subject(), dimension_id=dimension,
                    profile=feature_profile, eligibility_id=f"relationship-{dimension}",
                )
                self.assertEqual(result.decision, "NOT_ELIGIBLE")
                self.assertIn("participant_relationship", result.missing_components)

    def test_tokenization_is_required_only_when_grammar_method_declares_it(self):
        baseline = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar"), eligibility_id="grammar-surface-only",
        )
        tokenized_method = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar", features=("requires_tokenization",),
                                omit=("tokenization",)),
            eligibility_id="grammar-tokenization-required",
        )
        self.assertEqual(baseline.decision, "ELIGIBLE")
        self.assertEqual(tokenized_method.decision, "NOT_ELIGIBLE")
        self.assertIn("tokenization", tokenized_method.missing_components)

    def test_cross_conversation_history_is_conditional_not_universal(self):
        baseline = assess_dimension_eligibility(
            subject=subject(), dimension_id="context",
            profile=profile_for("context"), eligibility_id="context-baseline",
        )
        extended = assess_dimension_eligibility(
            subject=subject(), dimension_id="context",
            profile=profile_for("context",
                                features=("requires_cross_conversation_speaker_history",)),
            eligibility_id="context-history",
        )
        self.assertEqual(baseline.decision, "ELIGIBLE")
        self.assertIn("cross_conversation_history", extended.available_components)

    def test_unknown_component_and_wrong_dimension_feature_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "unknown component"):
            ComponentEvidence("hand_wavy_context", (ref("x"),))
        with self.assertRaisesRegex(ValueError, "unsupported method features"):
            required_components("grammar", ("speaker_intent",))

    def test_out_of_scope_is_not_misreported_as_missing_or_incorrect(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="meaning",
            profile=DimensionInputProfile((), out_of_scope_reason_code="TASK_NOT_SEMANTIC"),
            eligibility_id="out-of-scope",
        )
        self.assertEqual(result.decision, "OUT_OF_SCOPE")
        self.assertEqual(result.missing_components, ())
        with self.assertRaisesRegex(ValueError, "OUT_OF_SCOPE"):
            require_eligible_for_evaluation(result)

    def test_profile_is_immutable_and_rejects_duplicate_components(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            DimensionInputProfile((
                ComponentEvidence("target_text", (ref("a"),)),
                ComponentEvidence("target_text", (ref("b"),)),
            ))
        with self.assertRaisesRegex(ValueError, "immutable tuple"):
            DimensionInputProfile([])  # type: ignore[arg-type]

    def test_dimension_and_subject_are_bound_in_readiness_record(self):
        result = assess_dimension_eligibility(
            subject=subject(), dimension_id="grammar",
            profile=profile_for("grammar"), eligibility_id="bound",
        )
        self.assertEqual(result.dimension_id, "grammar")
        self.assertEqual(result.subject_ref.subject_id, "subject-e2")


if __name__ == "__main__":
    unittest.main()
