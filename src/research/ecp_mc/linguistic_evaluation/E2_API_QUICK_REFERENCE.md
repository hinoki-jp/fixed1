# E2 Contract API Quick Reference

The public API is exported from `research.ecp_mc.linguistic_evaluation`.

- `ComponentEvidence(component_id, evidence_refs)`: declares one present component and its supporting E1 EvidenceRefs.
- `DimensionInputProfile(components, method_features=(), out_of_scope_reason_code=None)`: immutable inventory for one readiness assessment.
- `required_components(dimension_id, method_features=())`: returns the exact base plus conditional requirement set.
- `assess_dimension_eligibility(subject, dimension_id, profile, eligibility_id, revision=1)`: creates an E1 DimensionEligibility record.
- `require_eligible_for_evaluation(eligibility)`: fail-closed guard that re-derives required components from the dimension and versioned profile ID.

The `target_text` component must cite every target EvidenceRef already declared by the EvaluationSubject. This prevents a readiness profile from claiming that it has assessed a different target. All component references are carried into the E1 eligibility record.

E2 does not accept free-form component names, does not infer a missing component, and does not create a DimensionEvaluation. The future evaluator must still pass E1's `validate_evaluation_bundle()`.
