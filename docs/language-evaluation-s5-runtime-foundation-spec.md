# Phase C2.3 S5 — Evaluation Runtime Foundation Specification

**Status:** Implementation specification; no runtime implementation in this change  
**Depends on:** C1 baseline; C2.1 evidence/decision contracts (PR #2); S4-T test-only boundaries (PR #10)  
**Current implementation status:** Not started  
**Compatibility rule:** C1 public contracts and behavior remain unchanged

## 1. Purpose

S5 defines the first runtime layer that can consume versioned evidence contracts, match deterministic submission facts, apply a replaceable evaluation policy, and produce a validated four-dimension decision.

S5 is not a linguistic-review phase. It must be testable with synthetic policy fixtures and the existing 50-case pilot only for structural/safety behavior. It must not promote provisional Japanese examples into approved evidence.

This specification is a planning artifact. It does not authorize changes to C1, Scenario Schema, Game Session, Sentence Reconstructor, Sentence Engine, UI, or app.py.

## 2. Repository and dependency baseline

The current C1 implementation is the stable compatibility baseline. The C2.1 contracts are additive and currently exist on the separate Evidence Contracts PR #2 branch; they are not assumed to be present in this specification branch's base.

Before S5 runtime implementation begins, the implementation branch must have a reproducible dependency on the reviewed C2.1 contract commit. Preferred sequence:

1. Review and accept/merge the C2.1 contract PR through the project's normal approval process; or
2. If it remains unmerged, create a clearly stacked implementation branch based on its exact head SHA, with the dependency stated in the PR and no attempt to merge it implicitly.

Do not copy or fork the contract classes into a second competing implementation. Do not merge PR #2 as part of S5 without explicit authorization.

S4-T PR #10 is the documentation boundary for provisional corpus use. The original S4 linguistic-review Exit Gate remains NOT PASSED.

## 3. Non-negotiable principles

1. Grammar, Naturalness, Context, and Meaning are separate dimensions in stable order.
2. Evidence, not similarity or model intuition, supports quality judgments.
3. GOOD, ACCEPTABLE, and NEEDS_IMPROVEMENT require approved, verified, dimension-matched evidence.
4. UNVERIFIED and NOT_EVALUATED are epistemic states, not quality grades.
5. No-match is never negative evidence.
6. Incomplete construction is not automatically wrong.
7. Evaluation occurs only on explicit Submit; S5 itself must not trigger evaluation during tile placement.
8. Policy and evidence are versioned and replaceable independently of the engine.
9. Evaluation must be deterministic and reproducible for the same input, evidence snapshot, matcher version, and policy version.
10. No AI/API, fuzzy semantic judgment, external dictionary lookup, or hidden free-text language inference is introduced.
11. S4 pilot records remain TEST_ONLY and player_facing_eligible=false.
12. Synthetic policy fixtures are isolated from language corpus data and clearly marked as synthetic.

## 4. Existing C1 and C2.1 boundaries

### 4.1 C1 baseline

C1 currently exposes:

- EvaluationInput with scenario_id, mode, surface_text, token_sequence, particle_assignments, is_empty, construction_status, missing_token_ids, missing_particle_slot_ids, and reconstruction_warnings.
- LanguageEvaluationEngine orchestrating an injected EvaluationPolicy.
- Hybrid v1 exact matching of accepted/unverified Scenario answers.
- EvaluationResult with four dimensions and policy/evidence version fields.

Known C1 limitations remain deliberate: no occurrence identity in EvaluationInput or NormalizedParticleAssignment, no context/intent IDs in EvaluationInput, no active reviewed-case decision path, no active ACCEPTABLE/NEEDS_IMPROVEMENT path, and no feedback resolver. S5 must not patch these limitations in place by changing C1's public contract.

### 4.2 C2.1 contracts

The C2.1 contract layer defines immutable EvidenceProvenance, EvidenceRecord, EvidenceCollection, DimensionDecision, and EvaluationDecision, including explicit evidence validation. Its structural validation does not make linguistic judgments.

S5 must use these contracts as the authoritative C2.1 types once their dependency is available. If a required capability is absent, add a separately versioned additive C2 contract rather than silently altering C1.

### 4.3 Contract gaps to resolve before runtime code

The current C2.1 contracts are a sound base but do not yet provide all runtime matching and snapshot details. The implementation plan must explicitly resolve these gaps:

- **Matching signature:** EvidenceRecord has provenance, scopes, match method, and matched_submission_facts, but no typed expected submission signature. S5 needs a separate immutable, versioned match-spec type keyed by evidence_id (or an explicitly reviewed additive extension) so the matcher can compare a submission with evidence without treating the submission's observed facts as its own expected pattern.
- **Occurrence identity:** C1 token/particle structures cannot distinguish repeated identical occurrences. S5's new snapshot/match-spec path must carry stable occurrence IDs and particle host occurrence IDs. Do not flatten away occurrence identity.
- **Context and intent:** S5 needs explicit context_id and intent_id (or a versioned equivalent) in its submission snapshot and evidence match scope. Missing context must not be treated as a wildcard.
- **Construction states:** C2.1 EvaluationDecision currently accepts EMPTY, BUILDING, PARTIAL, COMPLETE and requires all dimensions NOT_EVALUATED for any non-COMPLETE state. The S2 corpus also distinguishes COMPLETE_UNVERIFIED and INVALID_STRUCTURE. Before implementation, define an additive, versioned submission/construction-state contract that preserves the distinction between structural completeness, structural invalidity, and language verification. Do not overload COMPLETE to hide INVALID_STRUCTURE or imply linguistic verification. Do not modify C1's existing state vocabulary.
- **Result provenance:** Preserve policy_version, evidence_dataset_version, contract_version, matcher_version, and the exact evidence IDs used per dimension. A result must be serializable and reproducible.

No runtime code should be written until these gaps have explicit contract decisions and tests.

## 5. Target architecture

Keep each responsibility narrow:

| Component | Responsibility | Must not do |
|---|---|---|
| Submission Snapshot Contract | Immutable submitted facts, construction state, context/intent, occurrence identity | Judge Japanese correctness |
| Evidence Snapshot Loader | Load one versioned evidence collection and matching specs | Change evidence or infer approval |
| Evidence Matcher | Deterministic matching of normalized facts to explicit match specs | Assign quality statuses |
| Evaluation Policy | Resolve applicable evidence into one decision per dimension | Read UI/session state or perform linguistic guesses |
| Decision Validator | Validate evidence references, scope, approval, status, and provenance | Change a policy decision silently |
| Evaluation Runtime/Engine | Orchestrate snapshot, matcher, policy, validation, and result assembly | Hard-code linguistic rules or mutate GameSession |
| Feedback Resolver (later slice) | Resolve approved feedback references | Alter decisions |

The runtime should be constructed through dependency injection. Evidence source, matcher, and policy must be replaceable without rewriting orchestration.

Suggested module boundaries (names are proposals, not fixed public API):

- submission snapshot / evaluation input contract;
- evidence match specifications and matcher protocol;
- evidence collection provider;
- C2 policy protocol and deterministic policy implementation;
- decision validation and result serialization;
- runtime orchestration.

Do not create duplicate versions of C2.1 contract classes in the runtime package.

## 6. Submission snapshot contract

The S5 snapshot must be immutable and independent of mutable GameSession objects. It should contain, at minimum:

- scenario_id;
- tile_mode (ATTACHED or SEPARATE) as presentation metadata;
- context_id and intent_id;
- surface_text and normalized token sequence;
- stable token occurrence IDs, preserving repeated identical tokens;
- particle assignments with slot_id, particle value, host token ID, and host occurrence ID;
- construction state and missing token/particle-slot references;
- reconstruction warnings;
- snapshot/contract version.

Rules:

- Tile mode must not alter the logical submission signature. ATTACHED and SEPARATE equivalents must normalize to the same semantic facts while retaining the original mode for diagnostics.
- Occurrence identity must survive normalization and serialization.
- Particle host references must be validated against actual occurrences.
- Punctuation must remain separate from lexical token identity and preserve position.
- The snapshot is captured at Submit; no live mutable session reference may escape.
- Context/intent must be explicit. A missing value is not a wildcard and cannot broaden evidence applicability.

This is a new C2 snapshot path; do not change C1 EvaluationInput as a shortcut.

## 7. Matching contract

Introduce a deterministic matcher interface that receives a validated submission snapshot plus a versioned set of match specifications.

A match specification must be linked to one evidence_id and define:

- matching method and matcher version;
- scenario/context/intent scope;
- normalized ordered token occurrence signature;
- semantic particle assignments including host occurrence identity;
- punctuation/segment facts only where the evidence explicitly requires them;
- any declared permitted variation, represented as explicit alternatives rather than fuzzy thresholds.

Initial S5 matcher scope:

1. exact structural match;
2. exact reviewed-alternative match when explicitly declared by an approved evidence record;
3. reviewed-case match only when an explicit case signature and approved evidence scope exist.

No edit distance, embedding similarity, language-model inference, token-order heuristics, or automatic particle reassignment.

The matcher returns candidate evidence IDs and a trace explaining which facts matched or failed. It does not return GOOD/WRONG or any quality grade.

## 8. Evidence eligibility and safety

For a quality decision (GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT), all of the following are required:

- evidence record exists in the selected immutable collection;
- record applies to the current scenario, context, intent, and dimension;
- review_status is APPROVED;
- evidence_status is VERIFIED;
- evidence type is not UNVERIFIED_CANDIDATE;
- the dimension outcome explicitly matches the proposed decision status;
- provenance and record/dataset versions are present;
- the matcher reports the required explicit match.

A record with draft, needs_review, rejected, unverified, or out-of-scope status cannot support a quality decision.

For S4 pilot cases, all evidence remains unapproved/unverified and TEST_ONLY. Such records may be loaded for safety tests, but must always resolve to UNVERIFIED for complete submissions or NOT_EVALUATED for incomplete submissions. They must never enter the approved quality-evidence path.

An empty evidence collection or no match must produce UNVERIFIED for each evaluated dimension, not NEEDS_IMPROVEMENT.

## 9. Policy semantics and precedence

The policy evaluates each dimension independently in DIMENSION_ORDER.

Required initial deterministic rules:

1. If the snapshot is explicitly incomplete under the approved construction contract, return NOT_EVALUATED for every dimension with SUBMISSION_INCOMPLETE; do not issue a language judgment.
2. If the snapshot is structurally invalid, return a typed construction-validation outcome outside language quality grading. The policy must not relabel it as NEEDS_IMPROVEMENT.
3. For a structurally complete submission, gather only applicable evidence for each dimension.
4. Ignore unapproved/unverified records as quality support, but retain their IDs in diagnostic trace only if the result contract explicitly permits that.
5. If no approved verified applicable match exists, return UNVERIFIED with NO_APPLICABLE_EVIDENCE or EVIDENCE_INSUFFICIENT as appropriate.
6. If exactly one coherent approved verified outcome applies, return that explicit outcome and cite its evidence IDs.
7. If approved evidence conflicts and no explicit precedence rule resolves it, return UNVERIFIED with EVIDENCE_CONFLICT and requires_review=true.
8. Never infer ACCEPTABLE or NEEDS_IMPROVEMENT from partial similarity, no-match, or a source-coverage code.
9. Do not combine dimensions into a single quality score.

The implementation must document a deterministic precedence table and test every row before enabling multiple evidence families in the same policy release.

## 10. Result contract

The S5 result must preserve:

- scenario_id and submitted snapshot reference/version;
- structural/construction outcome separately from language evaluation;
- exactly four dimension decisions in stable order;
- per-dimension status, evidence IDs, reason code, explanation, feedback references (if resolver exists), and requires_review;
- policy, evidence dataset, contract, and matcher versions;
- deterministic serialization.

The C2.1 EvaluationDecision is the baseline decision envelope. If the new snapshot/construction distinction requires a revised envelope, introduce a versioned C2 decision contract and explicit serializer compatibility tests. Do not silently change decision-contract-v1 semantics.

Historical results are immutable. New evidence or policy versions produce new results; they do not rewrite old serialized results.

## 11. Synthetic test fixture design

Synthetic fixtures must live in a dedicated test-only location, separate from data/variation_corpus. They must include an unmistakable origin marker such as 'fixture_origin: synthetic_policy_test' and must never be imported by production evidence loaders.

Required fixture families:

- approved exact positive evidence for each dimension;
- one answer with different explicit outcomes across dimensions;
- approved reviewed alternative;
- approved negative/corrective evidence supporting NEEDS_IMPROVEMENT for one dimension only;
- ACCEPTABLE evidence with an explicit reviewed limitation;
- draft / needs_review / rejected evidence;
- unverified candidate;
- conflicting approved evidence;
- no applicable evidence;
- context mismatch and intent mismatch;
- incomplete submission;
- structurally invalid submission;
- duplicate identical token occurrences with distinct occurrence IDs;
- wrong particle host occurrence;
- ATTACHED/SEPARATE equivalent representations;
- evidence and policy version changes.

Synthetic fixtures may exercise quality statuses only by explicitly supplying synthetic approved/verified evidence. Passing these tests proves implementation behavior against the declared contract, not Japanese correctness.

The 50-case pilot is used only for loading, parity, occurrence, host, construction-state, and UNVERIFIED/NOT_EVALUATED safety tests.

## 12. S5 implementation slices and gates

### S5.0 — Contract decisions (before runtime code)

- Resolve the matching-signature type.
- Resolve occurrence-aware snapshot and particle-host types.
- Resolve explicit context/intent scoping.
- Resolve COMPLETE_UNVERIFIED and INVALID_STRUCTURE handling without changing C1.
- Decide whether the existing C2.1 decision envelope is sufficient or a new version is required.
- Define deterministic result serialization and evidence trace semantics.

**Exit:** decisions documented; contract-level tests approved; C1 unchanged.

### S5.1 — Snapshot and matcher

- Implement immutable C2 snapshot.
- Implement versioned match-spec contract.
- Implement exact structural matcher and match trace.
- Add occurrence identity, particle host, punctuation, context/intent, and tile-mode parity tests.

**Exit:** matcher deterministic; no policy grades emitted by matcher.

### S5.2 — Policy and decision validation

- Implement replaceable policy protocol and first deterministic policy.
- Implement per-dimension precedence and conflict handling.
- Validate every quality decision against approved verified evidence.
- Keep no-match and unverified evidence on UNVERIFIED path.

**Exit:** all synthetic policy tests pass; pilot remains non-player-facing and non-approving.

### S5.3 — Runtime orchestration

- Compose snapshot, evidence provider, matcher, policy, validator, and result serializer.
- Preserve C1 as a separate implementation and compatibility path.
- Add deterministic replay/version tests and integration tests at the Language Evaluation boundary only.

**Exit:** C2 runtime is independently testable; C1 regression suite unchanged.

S5 does not include UI or GameSession integration. Those belong to later phases after S5 acceptance.

## 13. Required test matrix

| Area | Required assertions |
|---|---|
| Contract validation | Invalid fields, duplicate IDs, invalid scopes, invalid versions rejected |
| Snapshot | Immutable; preserves occurrence identity, host occurrence, context/intent, punctuation |
| Matcher | Exact deterministic match; no fuzzy fallback; ATTACHED/SEPARATE parity |
| Evidence eligibility | Only approved + verified + in-scope evidence supports quality status |
| Four dimensions | Each dimension resolved independently; partial evidence does not fill others |
| No-match | UNVERIFIED, never NEEDS_IMPROVEMENT |
| Conflict | UNVERIFIED + conflict reason + review flag unless explicit precedence is approved |
| Incomplete | NOT_EVALUATED for all dimensions under the declared incomplete contract |
| Invalid structure | Separate structural outcome, no language-quality grade |
| Pilot safety | All provisional S4 cases remain TEST_ONLY; never quality evidence |
| Versioning | Policy/evidence/matcher/contract versions serialized and replayable |
| C1 compatibility | Existing C1 tests and public contracts unchanged |

Test reports must distinguish focused S5 tests from the full repository suite. Do not report tests as passed unless they were actually run and their output is available.

## 14. Explicit non-goals

S5 does not implement:

- AI, LLM, external API, dictionary, or fuzzy language judgment;
- linguistic adjudication of the 50 pilot cases;
- player-facing Accepted Answers from provisional data;
- changes to C1 public contracts or Hybrid v1 behavior;
- changes to Scenario Schema, GameSession, Sentence Reconstructor, Sentence Engine, app.py, or UI;
- Challenge/Guided integration;
- persistent player scores, accounts, analytics, or multiplayer;
- automatic migration or rewriting of historical results;
- aggregate scoring across the four dimensions.

## 15. Acceptance criteria for this specification

- [x] C1 baseline and known limitations are stated.
- [x] C2.1 contract dependency and branch sequencing are explicit.
- [x] Missing matching, occurrence, context/intent, and construction-state contracts are identified.
- [x] UNVERIFIED, NOT_EVALUATED, and structural invalidity remain distinct.
- [x] Four dimensions remain independent.
- [x] Synthetic fixtures are separated from the Japanese pilot.
- [x] Runtime responsibilities and implementation slices are defined.
- [x] Test matrix and non-goals are explicit.
- [ ] Runtime implementation completed — not part of this specification.
- [ ] S5 implementation exit gate passed — not yet evaluated.

## 16. Authorization boundary

This document is an implementation specification only. It is ready for project-level review as the proposed S5 plan. Runtime implementation should begin only after the specification and S5.0 contract decisions are accepted. No pull request is merged by this work.


## 17. Review-driven clarifications required before S5.0 approval

The following decisions resolve the review observations. They refine this specification; they do not authorize S5.1 runtime implementation.

### 17.1 Construction state is not language-verification state

S5 uses a C2-specific construction contract and does not expand C1's `ConstructionStatus` or C1 public EvaluationInput.

Canonical C2 construction states:

- `EMPTY`
- `BUILDING`
- `PARTIAL`
- `COMPLETE`
- `INVALID_STRUCTURE`

`COMPLETE_UNVERIFIED` is not a construction state. It is a legacy/source-corpus label that combines two concerns and must be split by the test-only adapter:

- construction state: `COMPLETE`;
- structural outcome: `NOT_EVALUATED`, because S2 explicitly labels structural validation as fixture-declared and not runtime-validated;
- source trust: `TEST_ONLY_UNVERIFIED`;
- original source structural-validation marker: `fixture_declared_not_runtime_validated`.

The adapter preserves the source-state code, dataset version, and structural-validation marker. It rejects an unknown structural-validation marker instead of guessing. A complete-but-unvalidated pilot row must produce four NOT_EVALUATED/STRUCTURE_NOT_VALIDATED dimension decisions and must not load an Evidence Bundle. Only a later runtime structural validation result of VALID permits language evaluation.

Likewise, a source row labelled `INCOMPLETE` maps only to the broad C2 `PARTIAL` state while retaining its original source-state code. The adapter must not invent whether the player was EMPTY or BUILDING.

The adapter must preserve the original source code and dataset version for diagnostics. Source trust never changes construction state and never creates evidence eligibility.

### 17.2 Invalid structure has a structural result and four non-language decisions

Structural invalidity is not a language-quality status.

The C2 decision envelope is versioned separately from C2.1 `decision-contract-v1`. The new envelope carries a required structural outcome and the four dimension decisions.

For `INVALID_STRUCTURE`:

- structural outcome is `INVALID` with one or more stable structural issue codes;
- all four dimensions are `NOT_EVALUATED`;
- each dimension uses the new reason code `STRUCTURE_INVALID`;
- no evidence IDs or feedback IDs may be attached to those decisions;
- no Evidence Bundle may be loaded or referenced;
- the structural issue list is preserved outside the four language dimensions.

For `EMPTY`, `BUILDING`, or `PARTIAL`, all four dimensions are `NOT_EVALUATED` with `SUBMISSION_INCOMPLETE`, and no Evidence Bundle may be loaded or referenced. For `COMPLETE/NOT_EVALUATED`, all four dimensions are `NOT_EVALUATED` with `STRUCTURE_NOT_VALIDATED` and no Evidence Bundle is loaded. Only `COMPLETE/VALID` may proceed to language evaluation; its dimensions may still be `UNVERIFIED`. The new C2.2 reason code `STRUCTURE_NOT_VALIDATED` does not alter C2.1.

The C2.1 `EvaluationDecision`, `DecisionReasonCode`, and their validation semantics remain unchanged. A C2.2 decision envelope and dimension-decision type are additive; they must not be implemented by mutating C2.1 classes.

### 17.3 Mode-independent occurrence signature

Raw occurrence IDs in S2 are mode-specific (for example, `WO-01-ATTACHED-T2` and `WO-01-SEPARATE-T2`). They must not be compared as if they were identical, and suffix stripping or ID guessing is prohibited.

The C2 snapshot retains each raw occurrence ID and assigns a deterministic zero-based `sequence_index` from the normalized submitted token-occurrence order. Particle assignments retain raw particle/host occurrence references and are also represented in the logical signature by the corresponding particle and host sequence indices.

The logical signature therefore contains ordered occurrence facts, not a set of token strings. Two identical tokens at different positions remain distinct. ATTACHED and SEPARATE snapshots are equivalent only when:

- the ordered occurrence facts match position-by-position;
- token kind and lexical value match at each position;
- every particle occurrence maps to the same particle sequence index;
- every particle host maps to the same host sequence index;
- punctuation facts match when the selected Match Specification is punctuation-sensitive.

Tile mode and raw tile IDs are retained as diagnostics but excluded from the logical language signature. A parity adapter must validate a one-to-one ordered mapping; it must not infer correspondence from ID suffixes.

### 17.4 Evidence bundle version consistency

Evidence records and Match Specifications are loaded atomically as one immutable Evidence Bundle. The bundle has one bundle ID/version and a manifest.

Validation requires:

- collection scenario and dataset version match the manifest;
- every Match Specification declares the same bundle/dataset version and scenario;
- every Match Specification references an existing Evidence ID;
- every matchable evidence record has the required explicit Match Specification;
- no specification references an absent record;
- the selected matcher version is compatible with every specification;
- the serialized manifest digest covers both the Evidence Collection and Match Specifications.

The runtime must not accept separately loaded, mismatched Evidence and Match Specification versions. A partial or inconsistent bundle is a load-time contract error, not a reason to fall back to a different version.

### 17.5 Multiple evidence outcomes and deterministic conflict handling

For each dimension, the policy groups only matched, approved, verified, in-scope evidence.

- If one eligible record supports a status, return that status with its Evidence ID.
- If multiple eligible records support the same status, they form one coherent outcome; include all supporting Evidence IDs in stable sorted order.
- If eligible records support different quality statuses for the same dimension, return `UNVERIFIED` with `EVIDENCE_CONFLICT` and `requires_review=true`.
- No implicit precedence is assigned by evidence type, record order, timestamp, or lexical sorting.
- Evidence that is draft, needs-review, rejected, unverified, test-only, out-of-scope, or unmatched cannot vote in a quality outcome.

This rule is dimension-local. Agreement in Grammar does not resolve a conflict in Context.

### 17.6 Reviewed-case matching deferred

Although C2.1 defines `REVIEWED_CASE` and `REVIEWED_CASE` match metadata, the first S5 matcher release will support only:

- `EXACT_STRUCTURAL`;
- `REVIEWED_ALTERNATIVE`, represented by an explicit alternative signature.

Reviewed-case matching is deferred. It will not be silently approximated by broad case IDs, token similarity, or context-only matching. A future version must define a distinct case signature, applicability semantics, tests, and migration/version rules before enabling it.

### 17.7 Context and intent completeness

A non-empty context_id and intent_id are necessary but not sufficient.

The snapshot and Match Specification must identify the exact context and intent profile versions. A profile whose definition state is `scope_prompt_in_spec` or `not_yet_defined` is incomplete and cannot be treated as a wildcard or as a fully specified review context. Such a submission cannot receive a quality decision from evidence that requires a complete context/intent profile; the affected dimension remains `UNVERIFIED` with an explicit scope-incomplete reason.

The S4 pilot's partial context/intent profiles remain test-only. They are not promoted by the existence of IDs.

### 17.8 Required additional contract tests

S5.0 contract tests must cover:

- all construction states and the test-only adapter mapping, including preservation of original source-state codes and the source structural-validation marker;
- COMPLETE/NOT_EVALUATED producing NOT_EVALUATED/STRUCTURE_NOT_VALIDATED rather than a language grade;
- INVALID_STRUCTURE with separate structural issue data and four NOT_EVALUATED/STRUCTURE_INVALID dimensions;
- no quality status or evidence references on incomplete/invalid submissions;
- repeated identical token occurrences with distinct sequence indices;
- mode-specific raw IDs mapped by ordered occurrence correspondence, without suffix heuristics;
- ATTACHED/SEPARATE logical-signature parity and deliberate mismatch rejection;
- particle host references resolving to the correct occurrence index;
- punctuation-sensitive and punctuation-insensitive match signatures;
- context/intent missing, incomplete, wrong-version, and exact-match behavior;
- atomic Evidence Bundle version and manifest validation;
- multiple matching Evidence IDs with the same outcome;
- multiple matching Evidence IDs with conflicting outcomes;
- deterministic Evidence ID ordering and serialization;
- rejection/deferment of REVIEWED_CASE matching in the first matcher version;
- immutable snapshot behavior after source/session objects change;
- stable serialization/replay using the same snapshot, bundle, matcher, policy, and contract versions.

S5.0 is not complete until these contract decisions are implemented as additive C2.2 contracts and the focused contract tests pass. S5.1 remains blocked until S5.0 is reviewed and explicitly accepted.
