# C2.1 Contract Hardening Notes

**Status:** Implemented on the C2.1 pull-request branch; pending local test execution and review.

This note records the safeguards added after the first C2.1 review. It does not change the C1 evaluator or activate a new policy.

## Evidence record completeness

Evidence records now distinguish:
- `review_status`: workflow lifecycle (draft, needs review, approved, rejected).
- `evidence_status`: whether the evidence itself is verified or unverified.
- `scenario_id`, `context_scope`, and `intent_scope`: explicit applicability boundaries.
- `dimension_scope` and `dimension_outcomes`: the dimensions addressed and the explicitly reviewed outcome for each addressed dimension.
- `match_method` and `matched_submission_facts`: deterministic match provenance; facts cannot be supplied without a method, or vice versa.
- `rationale`, `feedback_refs`, record version, dataset version, and source provenance.

A default evidence status is UNVERIFIED. Approval of a record is not silently treated as verification of its content.

## Decision safety

- A non-COMPLETE submission must have NOT_EVALUATED for all four dimensions.
- NOT_EVALUATED requires SUBMISSION_INCOMPLETE and cannot cite judgment or feedback evidence.
- A COMPLETE submission cannot use SUBMISSION_INCOMPLETE as a reason.
- Quality decisions require supporting evidence references.
- `EvaluationDecision.validate_evidence` checks scenario identity, evidence existence, dimension scope, approved review state, verified evidence state, and an explicit per-dimension outcome matching the decision.
- UNVERIFIED_CANDIDATE evidence cannot support player-facing quality outcomes.
- Feedback references must be present on approved, verified, dimension-scoped evidence.

These are contract integrity checks only. They do not assign GOOD, ACCEPTABLE, or NEEDS_IMPROVEMENT. That remains the responsibility of a future replaceable policy.

## Compatibility boundary

C1 `EvaluationInput`, `EvaluationEvidence`, `EvaluationPolicy`, `PolicyDecision`, `EvaluationResult`, Hybrid v1, Scenario Schema, Game Session, Sentence Reconstructor, Sentence Engine, and UI are not modified or wired to these new contracts.

## Validation status

New regression tests cover the additional constraints. The GitHub connector can update and inspect repository files, but it does not execute this repository's Python test suite. Run the focused test module and full suite in the project environment before treating this branch as test-verified.
