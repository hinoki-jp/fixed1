# Phase C2.3 S5.0 — Contract Decisions

**Status:** Proposed additive contract decisions and contract-only implementation  
**Dependency:** C2.1 Evidence/Decision Contracts PR #2 (this branch is stacked on its exact head)  
**Specification:** S5 runtime foundation, review-reconciled in PR #11  
**Scope:** Contracts, deterministic serialization, focused contract tests only  
**Runtime status:** Not implemented  
**S5.1 authorization:** Not granted by this document

## 1. Purpose and decision record

This document records the S5.0 decisions required before implementing Snapshot/Matcher runtime behavior. The decisions preserve C1 and C2.1 as compatibility baselines and add versioned C2.2 contracts.

The implementation in this S5.0 slice may define immutable data contracts, validation, adapters for test-only legacy states, canonical serialization, and focused contract tests. It must not implement runtime orchestration, matching execution, evaluation policy, UI/GameSession integration, or player-facing behavior.

## 2. Compatibility and dependency

- C1 public contracts, Hybrid v1, Scenario Schema, GameSession, Sentence Reconstructor, Sentence Engine, UI, and app.py remain unchanged.
- C2.1 classes in src/game/language_evaluation/evidence_contracts.py are reused as the authoritative EvidenceRecord and EvidenceCollection types.
- C2.1 EvaluationDecision, DimensionDecision, and DecisionReasonCode remain unchanged.
- C2.2 adds new types in separate modules and uses an explicit evaluation-decision-v2 contract identifier.
- This implementation branch starts from C2.1 PR #2 head cbc9de75ddd7be41b4aabc4883c6f73acf2c142a; it does not copy C2.1 classes.
- S4-T PR #10 remains a documentation dependency for safe corpus use. Its repository-backed audit is recorded separately. No PR is merged by S5.0.

## 3. Construction state decision

### 3.1 Canonical C2 construction state

Use exactly:

- EMPTY
- BUILDING
- PARTIAL
- COMPLETE
- INVALID_STRUCTURE

Construction state describes the player's construction only. It never describes whether Japanese language is approved or verified.

### 3.2 Legacy source mapping

The S2 pilot combines construction and evidence confidence in one legacy label. The test-only adapter must split them:

| Legacy S2 value | C2 construction state | Structural outcome | Source trust |
|---|---|---|---|
| COMPLETE | COMPLETE | NOT_EVALUATED | TEST_ONLY_UNVERIFIED |
| INCOMPLETE | PARTIAL | NOT_EVALUATED | TEST_ONLY_UNVERIFIED |
| COMPLETE_UNVERIFIED | COMPLETE | NOT_EVALUATED | TEST_ONLY_UNVERIFIED |

The adapter preserves the exact original source-state code, dataset version, and structural-validation marker. For the current S2 pilot, that marker is fixture_declared_not_runtime_validated and the adapter rejects other marker values rather than guessing. It does not infer EMPTY or BUILDING from INCOMPLETE. It does not create an EvidenceRecord, Accepted Answer, or quality decision.

INVALID_STRUCTURE is a C2 runtime structural result, not a legacy linguistic status. It requires one or more stable structural issue codes.

## 4. Invalid structure and decision envelope

Structural outcome is a separate field from construction state and language dimensions:

- NOT_EVALUATED — structural validation has not run or cannot yet run.
- VALID — completed structure passed the construction validator.
- INVALID — completed submission failed structural validation and carries one or more issue codes.

A COMPLETE construction may therefore be COMPLETE/NOT_EVALUATED before validation or COMPLETE/VALID after validation. COMPLETE alone never implies structural validity. INVALID_STRUCTURE is the post-validation state for a completed structure that failed validation.

For INVALID_STRUCTURE, the versioned C2.2 decision envelope must carry:

- construction_state=INVALID_STRUCTURE;
- structural_outcome=INVALID;
- one or more structural issue codes;
- exactly four dimension decisions, each NOT_EVALUATED;
- reason code STRUCTURE_INVALID for all four dimensions;
- no evidence IDs or feedback IDs.

For EMPTY, BUILDING, or PARTIAL, all four dimensions are NOT_EVALUATED with SUBMISSION_INCOMPLETE.

For COMPLETE/NOT_EVALUATED, all four dimensions are NOT_EVALUATED with STRUCTURE_NOT_VALIDATED and no Evidence Bundle is loaded. Language evaluation begins only after the structural validator returns COMPLETE/VALID. A COMPLETE/VALID construction with no approved evidence is UNVERIFIED, not wrong.

A new DimensionDecisionV2 and EvaluationDecisionV2 preserve these rules without changing C2.1 types. STRUCTURE_INVALID is added only to the C2.2 reason-code enum.

## 5. Occurrence identity and mode-independent signature

### 5.1 Preserve two identity layers

Every token occurrence retains:

- its raw occurrence ID from the source/snapshot;
- a deterministic zero-based sequence_index assigned from normalized token-occurrence order.

Raw IDs are unique within one snapshot and remain available for traceability. They are not expected to match across ATTACHED and SEPARATE modes.

The logical signature references occurrences by sequence index. This preserves repeated identical tokens as distinct occurrences and avoids comparing raw mode-specific IDs.

### 5.2 Particle-host references

Each particle assignment retains:

- particle occurrence ID;
- particle value;
- host occurrence ID;
- slot ID.

Validation resolves both raw IDs to occurrences and checks that the particle occurrence is a particle and the host is a lexical occurrence. The logical signature stores particle and host sequence indices, so two identical host tokens at different positions cannot collapse into one.

### 5.3 Tile-mode parity

Tile mode and raw tile IDs are snapshot diagnostics and are excluded from the logical language signature.

ATTACHED and SEPARATE signatures are equivalent only after a validated one-to-one ordered correspondence confirms the same occurrence count, sequence positions, token kinds/values, particle positions/values/host positions, and any punctuation facts required by the Match Specification. No suffix stripping, ID guessing, or token-text-only pairing is allowed.

Punctuation is represented separately from lexical occurrences as a boundary position and mark. A Match Specification explicitly declares whether punctuation is signature-sensitive.

## 6. Context and intent scope

A submission snapshot carries context_id, intent_id, and explicit profile versions/completeness.

Profile completeness is represented independently from linguistic review:

- COMPLETE
- INCOMPLETE
- NOT_DEFINED

A profile marked COMPLETE means its required context/intent fields are structurally populated; it does not certify linguistic correctness.

A Match Specification must identify exact context_id, intent_id, context profile version, and intent profile version. Missing values never act as wildcards. Incomplete or undefined profiles cannot support a quality decision; the affected dimension remains UNVERIFIED with a scope-incomplete reason.

S4 pilot profiles marked scope_prompt_in_spec or not_yet_defined remain incomplete test data.

## 7. Evidence Bundle and version consistency

EvidenceCollection and Match Specifications are loaded as one immutable Evidence Bundle.

The bundle has one scenario ID, bundle/dataset version, matcher version, manifest, and canonical digest. Validation requires:

1. EvidenceCollection scenario and dataset version equal the bundle manifest.
2. Every Match Specification declares the same scenario and bundle version.
3. Every Match Specification references an existing Evidence ID.
4. Every Match Specification's method matches the referenced EvidenceRecord's method.
5. Each record eligible for exact or reviewed-alternative matching has at least one explicit Match Specification.
6. No Match Specification refers to a missing EvidenceRecord.
7. All Match Specifications are supported by the selected matcher version.
8. The canonical digest covers both the EvidenceCollection and Match Specifications in stable order.

The runtime must reject a mixed-version or partial bundle at load time. It must never fall back to another dataset or matcher version.

## 8. Multiple evidence and conflict policy

The first policy release will apply these deterministic semantics per dimension:

- Multiple matched, approved, verified, in-scope records with the same explicit quality status form one coherent outcome. Include all supporting Evidence IDs in stable sorted order.
- If eligible matched records support different quality statuses for the same dimension, return UNVERIFIED, reason EVIDENCE_CONFLICT, and requires_review=true.
- No implicit precedence is inferred from evidence type, timestamp, record order, or ID order.
- Conflicts are dimension-local.
- Unapproved, unverified, test-only, out-of-scope, or unmatched records do not vote.

The S5.0 contract layer validates that a decision can carry multiple stable Evidence IDs. The actual grouping/resolution algorithm belongs to S5.2 and must have focused policy tests before activation.

## 9. Reviewed-case matching deferred

The first S5 matcher release supports only EXACT_STRUCTURAL and explicit REVIEWED_ALTERNATIVE signatures.

REVIEWED_CASE matching is deferred, even though C2.1 has a type and enum value for it. S5.1 must reject it as unsupported rather than approximate it with case IDs, fuzzy similarity, or broad context matching. Enabling it requires a later versioned specification and tests.

## 10. Snapshot immutability and serialization

The C2 snapshot is an immutable value captured at Submit. It contains no live GameSession reference.

- All sequences are defensively copied to tuples.
- Nested records are frozen.
- Raw tile mode and raw occurrence IDs remain in the snapshot serialization for replay/diagnostics.
- The logical signature excludes tile mode and raw IDs but preserves ordered occurrence identity by sequence index.
- Snapshot digest uses canonical JSON serialization with stable key and sequence ordering.
- Evidence Bundle digest covers its complete manifest, evidence records, and match specifications.
- Replay must identify snapshot, bundle, contract, matcher, and policy versions.

## 11. Test-only fixture boundary

S4 Pilot and Synthetic Policy Test fixtures are distinct test fixture origins, not production EvidenceRecords.

- S4 Pilot fixtures remain S4_PILOT_TEST_ONLY.
- Synthetic policy fixtures use SYNTHETIC_POLICY_TEST.
- Both are stored under test-only fixture paths and are never imported by production Evidence loaders.
- A fixture wrapper cannot be passed where an EvidenceCollection is required.
- Synthetic approved/verified EvidenceRecords may be used in isolated tests to exercise quality statuses. This proves policy mechanics only.
- The current repository has no C2 production Evidence loader and no synthetic policy fixtures yet. S5.1/S5.2 must add explicit isolation tests when the loader is introduced.

## 12. C2.2 reason codes

The new versioned reason-code set includes:

- EVIDENCE_SUPPORTED
- EVIDENCE_INSUFFICIENT
- EVIDENCE_CONFLICT
- EVIDENCE_UNVERIFIED
- REVIEW_REQUIRED
- SUBMISSION_INCOMPLETE
- STRUCTURE_NOT_VALIDATED
- STRUCTURE_INVALID
- NO_APPLICABLE_EVIDENCE
- CONTEXT_SCOPE_INCOMPLETE

STRUCTURE_INVALID and CONTEXT_SCOPE_INCOMPLETE are additive C2.2 semantics. They do not modify C2.1 enums.

## 13. S5.0 contract-test acceptance matrix

The focused contract tests must cover:

- canonical construction states and all legacy S2 state mappings;
- original source-state, source dataset version, and source structural-validation marker preservation;
- INVALID_STRUCTURE carrying issue codes and four NOT_EVALUATED/STRUCTURE_INVALID dimensions;
- incomplete submissions carrying four NOT_EVALUATED/SUBMISSION_INCOMPLETE dimensions;
- complete-but-unvalidated submissions remaining COMPLETE structurally with four NOT_EVALUATED/STRUCTURE_NOT_VALIDATED dimensions;
- complete-and-validated submissions with no approved evidence remaining UNVERIFIED linguistically;
- quality decisions requiring Evidence IDs and approved/verified evidence validation through C2.1;
- occurrence ID uniqueness and sequence-index continuity;
- repeated identical tokens remaining distinct by sequence index;
- particle and host occurrence references resolving to correct token kinds;
- mode-specific raw IDs mapped by ordered correspondence, without suffix heuristics;
- ATTACHED/SEPARATE logical-signature equivalence and mismatch rejection;
- punctuation boundary preservation and punctuation-sensitive signature behavior;
- exact context/intent profile version matching and incomplete-scope rejection;
- Evidence Bundle mixed-version, missing-record, wrong-method, and orphan-spec rejection;
- bundle digest stability and mutation sensitivity;
- multiple supporting Evidence IDs serialized in stable order;
- unsupported REVIEWED_CASE matching rejection;
- snapshot immutability after caller-owned lists or mutable session data change;
- stable snapshot/decision serialization and replay metadata.

Policy grouping/conflict resolution, executable matcher behavior, runtime loader isolation, and orchestration remain later S5.1–S5.3 tests. They are not falsely marked complete by S5.0 contract tests.

## 14. S5.0 exit gate

S5.0 may pass only when:

- these decisions are accepted;
- C2.2 contracts are implemented additively on top of the exact C2.1 dependency;
- focused S5.0 contract tests pass;
- C1 files and public contracts remain unchanged;
- S4 pilot and synthetic fixtures remain isolated from production Evidence;
- no Runtime/Matcher/Policy orchestration or UI integration has been included.

S5.1 remains blocked until a separate explicit project-level acceptance of S5.0. This PR does not merge PR #2 or authorize S5.1.


## 15. CI validation record

Latest verified PR workflow run for S5.0 head commit `62bde16f80abedea67d642ce39be04c611a11a0a`:

- [GitHub Actions run #42](https://github.com/hinoki-jp/fixed1/actions/runs/46360442097) — success.
- S5.0 C2.2 contract tests: 29 passed.
- C2.1 Evidence Contract regression tests: 18 passed.
- C1 evaluation contract tests: 6 passed.
- C1 Hybrid policy tests: 5 passed.
- C1 accepted-answer matcher tests: 6 passed.

These are separate focused test commands, not a full repository test-suite run. No runtime matcher, policy grouping, production loader, or orchestration tests are claimed because those components are not part of S5.0.
