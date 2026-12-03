# E2 Readiness Decision Flow

1. Bind the evaluation task to an E1 `EvaluationSubject` with stable target evidence references.
2. Choose exactly one dimension: `grammar`, `naturalness`, `context`, or `meaning`.
3. Declare the evidence-backed components in `DimensionInputProfile`.
4. Declare method feature flags only when the intended method uses those capabilities.
5. Call `assess_dimension_eligibility()`.
   - Missing mandatory or conditional components → `NOT_ELIGIBLE` with the missing component IDs.
   - Explicitly out-of-scope task → `OUT_OF_SCOPE` with its reason code.
   - All declared requirements satisfied → `ELIGIBLE`.
6. Call `require_eligible_for_evaluation()` before any future evaluator. It re-derives requirements from the dimension and feature-bearing profile ID.
7. A later evaluator must still construct and validate the E1 manifest/evaluation bundle. E2 does not perform this evaluation step.

## Example: target sentence grammar task

An E1 subject targets a Japanese utterance. Its component inventory includes `target_text` referencing the exact same target EvidenceRef as the subject and `language` referencing the language metadata. With no method feature requiring syntax or morphology, the result can be `ELIGIBLE` for the grammar minimum profile.

If the selected method declares `requires_syntax`, `syntactic_representation` becomes mandatory. Omitting it produces `NOT_ELIGIBLE`; the system must not downgrade the task to a partial score.

## Example: speaker-intent meaning task

The method declares `speaker_intent`. In addition to the Meaning base profile, it must provide dialogue context, stable speaker and listener IDs, participant roles, relationship metadata, situation/topic, and pragmatic evidence. An isolated target word cannot satisfy this profile.

## Non-goals

This decision flow does not select benchmarks, judge whether evidence is linguistically persuasive, compute metrics, infer intent, or map findings into Research Core. Those are later, separately authorized phases.
