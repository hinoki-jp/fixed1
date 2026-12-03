# E2 Acceptance Checklist

This checklist records the implemented Phase E2 contract boundary.

- [x] Independent minimum profile for Grammar, Naturalness, Context, and Meaning.
- [x] Evidence-backed component inventory; unknown component names fail closed.
- [x] Method-conditional requirements for syntax, morphology, prosody, visual behavior, cross-conversation history, speaker intent, deixis/anaphora, and ellipsis.
- [x] E2 emits E1 DimensionEligibility only; it does not emit DimensionEvaluation.
- [x] Non-eligible and out-of-scope decisions are rejected by the evaluation guard.
- [x] Conditional method features are embedded in the requirement profile identifier and revalidated.
- [x] Standalone E2 tests plus E1 common-contract regression are run by the E2 workflow.
- [x] No benchmark adapters, benchmark datasets, or linguistic scoring methods are included.

A check mark here describes the intended test coverage. The workflow result is the authoritative evidence that the current commit passes.
