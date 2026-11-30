# Phase C2.3 S5.1 — Snapshot and Exact Matcher

**Status:** Implementation slice opened; draft and not merged  
**Base:** S5.0 branch head accepted by the project; C2.1 dependency retained transitively  
**Scope:** Immutable snapshot serialization/replay and deterministic exact candidate matching only  
**Explicitly excluded:** Policy resolution, quality grades, Evidence Loader, runtime orchestration, GameSession/UI integration

## 1. Implemented responsibilities

### 1.1 Snapshot replay

`src/game/language_evaluation/submission_matcher.py` adds `snapshot_from_dict`, the strict inverse of the S5.0 `SubmissionSnapshot.to_dict()` representation.

- Requires the exact snapshot-v1 field set and nested field sets.
- Requires `contract_version == submission-snapshot-v1`; unsupported snapshot contract versions are rejected both during deserialization and before matching.
- Rejects unknown/missing keys and malformed nested records.
- Requires collection fields and `construction.issue_codes` to be JSON arrays; strings, mappings, nulls, and scalar values are rejected rather than coerced.
- Reconstructs frozen S5.0 values, allowing their existing validators to enforce occurrence IDs, sequence indices, particle-host identity, punctuation boundaries, context/intent completeness, and source-trust rules.
- Replayed snapshots preserve canonical serialization and digest.

No GameSession or mutable session object is accepted or retained.

### 1.2 Exact structural matcher

`ExactStructuralMatcher` is version-pinned (initial version `exact-structural-v1`) and accepts only a `SubmissionSnapshot` plus one already-constructed `EvidenceBundle`.

- Checks snapshot contract version, scenario equality, and matcher-version equality.
- Matches only COMPLETE + VALID submissions.
- Requires complete context and intent profiles and exact profile ID/version scope.
- Compares the full occurrence-aware `SubmissionSignature`; no fuzzy, edit-distance, token-text-only, suffix, or heuristic fallback.
- Preserves repeated identical occurrences by sequence index and particle host occurrence index.
- Honors the Match Specification's explicit punctuation-sensitivity flag.
- Supports only explicit EXACT_STRUCTURAL and REVIEWED_ALTERNATIVE specs already validated by the S5.0 EvidenceBundle contract. REVIEWED_CASE remains rejected upstream.
- ATTACHED and SEPARATE tile mode and raw occurrence IDs are retained in snapshot provenance but excluded from the logical signature.

### 1.3 Match trace

The matcher returns immutable `MatchResult` and `MatchAttempt` records.

Each attempt reports the Evidence ID, Match Specification ID, method, structural outcome, reason code, and expected/observed signature digests where comparison was possible. The result binds the trace to the exact snapshot digest, Evidence Bundle ID/digest, matcher version, and source trust.

The matcher returns candidate Evidence IDs only. It does not inspect review approval to assign a grade, does not resolve conflicts, and does not emit GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED, or NOT_EVALUATED language decisions. Policy and eligibility belong to S5.2.

## 2. Safety boundaries

- EMPTY, BUILDING, PARTIAL, COMPLETE/NOT_EVALUATED, and INVALID_STRUCTURE submissions do not produce candidate matches.
- Missing/incomplete context or intent is not a wildcard.
- TEST_ONLY_UNVERIFIED source trust is preserved in the match result. A structural candidate match is not an approval or a language-quality decision.
- S4 Pilot records remain test-only and must not be promoted by this matcher. Production loader isolation and policy eligibility are not implemented in S5.1.
- No files in C1, Scenario Schema, GameSession, Sentence Reconstructor, Sentence Engine, UI, or app.py are changed.
- C2.1 authoritative EvidenceRecord/EvidenceCollection classes are reused; no duplicate evidence contracts are introduced.

## 3. Focused tests and repository validation

`tests/test_s5_snapshot_matcher.py` covers exact match, strict mismatch/no fuzzy fallback, duplicate occurrence and particle-host identity, punctuation sensitivity, ATTACHED/SEPARATE parity, context/intent scope, incomplete and invalid construction gates, matcher/bundle version binding, explicit reviewed-alternative matching, TEST_ONLY trust preservation, strict snapshot serialization/replay and version rejection, malformed JSON-array rejection, deterministic trace output, and stable attempt ordering.

The S5.1 focused workflow reruns S5.1, S5.0, C2.1, and existing C1 compatibility regression suites. A separate Full Repository Test Suite workflow installs the pinned Python 3.12 NLP environment, verifies the real GiNZA model, and runs every repository unittest. Actual results must be read from the corresponding GitHub Actions runs; a focused pass is not a substitute for the full suite.

## 4. S5.1 exit gate

S5.1 is not complete until:
1. focused S5.1 tests pass;
2. S5.0 and C2.1 regression tests pass;
3. C1 focused regression tests pass unchanged;
4. the Full Repository Test Suite passes in the pinned project-compatible environment;
5. code review confirms the matcher emits candidate IDs/traces only and contains no policy-grade logic;
6. ATTACHED/SEPARATE, occurrence identity, host identity, context/intent, snapshot contract version, and source-trust safety boundaries remain intact.

S5.2 Policy and Decision Validation remain out of scope and require a separate implementation slice. S5.1 does not authorize production Evidence loading or player-facing evaluation.
