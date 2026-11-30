# Phase C2.2 S2 — Data-only corpus fixture notes

**Status:** Draft for review  
**Dataset:** `variation-pilot-v1.1-s2.0`  
**Specification:** `docs/variation-corpus-specification-pilot-v1.1.md`  
**Scope:** Data, schema, and documentation only; no generator, runtime adapter, evaluator integration, or gameplay change.

## Contents
- `data/variation_corpus/pilot_v1_1.json`: 50 logical cases, 100 mode-specific instances, 6 supplemental tile-integrity fixtures with 12 explicit mode/variant fixture instances, context/intent profiles, occurrence-aware tokens, explicit particle-host assignments, punctuation positions, sentence segmentation, and provisional four-dimensional expectations.
- `data/variation_corpus/pilot_v1_1.schema.json`: JSON Schema for the fixture's top-level and core record shape.

## Count and identity rules
- All 50 logical IDs from the approved v1.1 matrix are retained.
- Every logical case has one `ATTACHED` and one `SEPARATE` instance.
- The six shared-baseline rows (WO-01, PM-01, TE-01, TS-01, VF-01, PU-01) carry `SHARED_BASELINE_CONTROL`. PM-08 is separately tagged `REPRESENTATION_EQUIVALENCE_CONTROL` and points to the same `BASE-CTRL-01`, as its matrix row specifies; it is not counted as a seventh shared-baseline case.
- TF-01–TF-06 are supplemental and do not increase the 50 × 2 count; they contain 12 explicit mode/variant fixture instances.
- Every lexical and particle occurrence has a unique occurrence ID, even when surface text repeats.
- Punctuation is separate from lexical/particle occurrences and retained in surface order and sentence segmentation.
- ATTACHED tile groups combine a host occurrence with its explicitly assigned particle occurrence(s); SEPARATE mode has one occurrence per tile.

## Review and evidence safety
- All records are unreviewed / needs_review; evidence ID arrays are empty.
- No instance is eligible for player-facing evaluation.
- Provisional P-G is a hypothesis only; runtime-safe status remains UNVERIFIED.
- P-U remains UNVERIFIED; P-NE remains NOT_EVALUATED.
- Scope-prompt and not-yet-defined context/intent profiles are insufficient for evidence approval.
- Structural validation is fixture metadata only; no runtime validator has been run.

## Explicit compatibility boundary
Inspection of current main contracts found:
1. `EvaluationInput.token_sequence` stores token ID strings and has no occurrence-ID field.
2. `NormalizedParticleAssignment` stores token_id, slot_id, and particle, but not token occurrence identity.
3. The accepted-answer matcher refuses submissions with duplicate token IDs because the current contract lacks occurrence identity.
4. `GameScenario` uses strict Scenario Schema v1 key validation; corpus-specific fields cannot be added without a separate compatibility/schema change.

This fixture uses its own occurrence-aware data-only representation. Do not load it into `GameScenario` or pass it to `EvaluationInput` after dropping occurrence IDs. Before S3 or runtime integration, propose the smallest additive adapter/contract that preserves occurrence identity, particle host/slot, context/intent scope, structural state, punctuation, and segmentation. No C1 contract or Scenario Schema change is included here.

## Tile-integrity fixture detail
- TF-01–TF-06 contain explicit occurrence-aware mode fixtures, not only descriptive labels.
- TF-04 records both the declared wrong host and the intended host without repairing the relation.
- TF-03 preserves two distinct particle occurrences on the same host; TF-05 preserves repeated lexical/particle occurrences with distinct occurrence IDs.
- TF-06 includes two variants with identical lexical order but different comma positions in both tile modes.

## Construction-state and control-row checks
- IM-01 and IM-04 are recorded as `INCOMPLETE`; IM-02 and IM-03 remain `COMPLETE`; IM-05 through IM-08 are `COMPLETE_UNVERIFIED` as specified.
- PM-08 is a representation-equivalence control referencing `BASE-CTRL-01`, distinct from the six `SHARED_BASELINE_CONTROL` rows.

## Preparation-time validation
The preparation script asserted 50 logical cases, 100 unique instances (50 per mode), all four dimensions on each instance, resolvable particle occurrence and non-null host references, shared baseline references, empty evidence arrays, and non-player-facing state. These assertions ran during fixture preparation; they are not repository tests or linguistic validation.

## Not included
- S3 variation generator;
- S4 linguistic review or evidence promotion;
- S5 evaluation regression matrix;
- C1/C2 runtime contract or Scenario Schema changes;
- Game Session, Sentence Reconstructor, Sentence Engine, UI, or `app.py` changes.
