# Phase C2.3 S5.3 — Runtime Orchestration

**Status:** Implementation slice opened as a stacked Draft PR; not merged  
**Base:** S5.2 approved technical head (PR #14 branch; S5.2 remains unmerged)  
**Dependencies:** C2.1 evidence contracts, S5.0 snapshot/decision contracts, S5.1 exact matcher, S5.2 policy/validator  
**Scope:** Dependency-injected runtime composition, production trust configuration boundary, deterministic result envelope/serialization, boundary tests  
**Explicitly excluded:** Production Evidence loader/dataset, UI, GameSession, Challenge/Guided, Sentence Engine, Sentence Reconstructor, app.py, C1 changes, persistence, player scores, linguistic adjudication

## 1. Purpose and architecture

S5.3 composes the already-reviewed C2 contracts and S5.1/S5.2 components into an independently testable Language Evaluation runtime:

`SubmissionSnapshot → EvidenceProvider → ExactStructuralMatcher → EvaluationPolicy → DecisionValidator → ResultSerializer`

The runtime accepts an immutable `SubmissionSnapshot`; it does not read or mutate a live GameSession, UI state, or tile bank. The caller is responsible for creating the snapshot at the Submit boundary in a future integration phase. S5.3 itself does not add that caller or connect to GameSession.

## 2. Runtime orchestration

`src/game/language_evaluation/runtime_orchestrator.py` provides:

- `EvidenceProvider` protocol: returns one atomic, version-consistent S5.0 `EvidenceBundle` for the supplied snapshot. It must expose a provider version.
- `RuntimeOrchestrator`: coordinates provider, exact matcher, replaceable `EvaluationPolicy`, independent `DecisionValidator`, and result serializer through constructor injection.
- `RuntimeExecution`: immutable envelope binding the decision and trace to the exact snapshot digest, Evidence Bundle ID/digest/dataset version, MatchResult, provider version, validator version, serializer version, and runtime contract version.
- `ResultSerializer` protocol and `CanonicalJSONResultSerializer`: stable JSON with sorted keys, compact separators, UTF-8 Japanese text, and no timestamp/random identifiers.
- `evaluate()`, `serialize()`, and `evaluate_and_serialize()`: independently callable runtime boundary.

The runtime does not silently substitute an empty bundle when a provider fails, does not retry against another dataset version, and does not repair malformed provider output. Contract failures are surfaced.

## 3. Construction and source-trust gates

| Snapshot condition | Runtime behavior |
|---|---|
| EMPTY / BUILDING / PARTIAL | Policy returns four NOT_EVALUATED decisions; provider and matcher are not called |
| INVALID_STRUCTURE | Four NOT_EVALUATED/STRUCTURE_INVALID; provider and matcher are not called |
| COMPLETE / structural NOT_EVALUATED | Four NOT_EVALUATED/STRUCTURE_NOT_VALIDATED; provider and matcher are not called |
| COMPLETE / VALID + TEST_ONLY_UNVERIFIED or SYNTHETIC_POLICY_TEST | Production provider is not called; an empty deterministic no-evidence bundle is used only to preserve the S5.0 complete/valid decision envelope; result remains UNVERIFIED |
| COMPLETE / VALID + LIVE_SUBMISSION | One atomic Evidence Bundle is requested from the injected provider, then matched, evaluated, independently validated, and serialized |

The test-only short circuit prevents S4 pilot and synthetic snapshots from reaching a production Evidence Provider. The empty bundle contains no Evidence records and no Match Specifications. It does not promote pilot data or create a quality decision.

A live submission with no matching/eligible evidence remains UNVERIFIED. A provider exception or invalid bundle is not converted into a negative language judgment or a successful empty-evidence result.

## 4. Production Evidence trust boundary

`ProductionEvidenceConfig` has an empty default allowlist and computes the effective policy version from that exact configuration. It rejects every source type not present in `PRODUCTION_EVIDENCE_SOURCE_TYPES`.

That registry is deliberately empty in this implementation: **no production Evidence Source Type has yet been approved**. Therefore S5.3 can exercise the runtime boundary but cannot issue a production GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT decision from a real source. Until a source type is separately reviewed and explicitly registered, all live evidence candidates remain excluded by the S5.2 fail-closed policy.

The reserved `synthetic_policy_test` source is not part of the production registry and cannot be configured through `ProductionEvidenceConfig`. The S5.2 test harness remains separate. A future source registration requires its own provenance review, allowlist update, policy-version change, and tests; this PR does not approve any source.

## 5. Validation and replay

For COMPLETE/VALID live submissions the runtime:

1. obtains exactly one Evidence Bundle from the provider;
2. checks the returned type and scenario;
3. invokes the version-pinned exact matcher;
4. invokes the replaceable policy;
5. invokes the independent DecisionValidator again at the runtime boundary;
6. constructs an immutable RuntimeExecution with all version/digest references.

The policy already validates its own result. The second validator call is intentional defense in depth. The runtime envelope rejects inconsistent snapshot, matcher, Evidence Bundle, or dataset provenance.

The canonical serializer includes runtime, validator, serializer, snapshot, provider (when used), Evidence Bundle, matcher, policy, and decision-contract versions/digests, plus the complete MatchResult, policy decision, and policy trace. The initial version identifiers are `language-evaluation-runtime-v1`, `decision-validator-v1`, and `canonical-json-result-v1`. Repeating the same evaluation with the same snapshot, provider bundle, matcher, policy configuration, validator, and serializer must produce the same payload and digest.

No persistence, cache, event bus, background job, network call, fallback provider, or automatic retry is introduced.

## 6. Test matrix

`tests/test_s5_runtime_orchestration.py` covers:

- default-empty production allowlist and rejection of synthetic/unregistered source types;
- EMPTY / BUILDING / PARTIAL / INVALID_STRUCTURE / COMPLETE-but-unvalidated construction states do not call provider or matcher;
- incomplete Context and Intent profiles are independently non-wildcard;
- complete live submission calls provider once and binds the exact bundle metadata;
- live no-evidence remains UNVERIFIED, never NEEDS_IMPROVEMENT;
- matched but unregistered source remains UNVERIFIED;
- S4/test-only source bypasses the production provider and yields no quality evidence;
- provider wrong-scenario and invalid return values fail closed without fallback;
- injected policy and DecisionValidator must match the production configuration fingerprint;
- incomplete/forged RuntimeExecution envelopes and test-only-to-provider trust promotion are rejected;
- deterministic serialization and version/digest replay, including explicit validator and serializer versions;
- independent DecisionValidator is invoked at the runtime boundary;
- malformed runtime provenance envelope is rejected.

The S5.3 workflow runs its focused tests followed by S5.2, S5.1, S5.0, C2.1, and unchanged C1 compatibility suites. The Full Repository Test Suite is extended to run on this branch and PRs targeting the S5.2 branch.

## 7. Non-goals and compatibility

- No change to C1 public contracts or Hybrid v1.
- No change to C2.1, S5.0, S5.1, or S5.2 contracts/behavior.
- No Production Evidence loader, provider implementation, dataset discovery, or source approval.
- No S4 pilot promotion, accepted-answer generation, or linguistic certification.
- No UI, GameSession, Challenge/Guided, Sentence Reconstructor, Sentence Engine, or app.py changes.
- No AI/API, fuzzy matching, similarity scoring, dictionary lookup, or inferred particle reassignment.
- No persistence, player data, score aggregation, analytics, or multiplayer.

## 8. S5.3 technical exit gate

- [x] Runtime orchestrates only immutable snapshots and atomic Evidence Bundles.
- [x] Non-evaluable and test-only paths never call the production provider.
- [x] Production source registry remains empty until separately approved.
- [x] Provider, matcher, policy, validator, and serializer contracts are version-bound and testable.
- [x] Independent validator is invoked at runtime.
- [x] Deterministic serialization/replay tests pass.
- [x] S5.2, S5.1, S5.0, C2.1, and C1 regressions pass unchanged.
- [x] Full Repository Test Suite passes at the validated S5.3 PR head.
- [x] No forbidden UI/GameSession/Engine/C1 integration or S4 evidence promotion occurs.

**Technical validation:** Passed on S5.3 PR head `f4140da6404b24959e9c668391ace57df873f0b7` with 139 focused compatibility tests and 311 full-repository tests. The CI evidence is recorded in PR #15. Project-level S5.3 acceptance remains a separate decision.

Passing S5.3 does not authorize UI/GameSession integration. That requires a separate project decision and phase authorization. This PR remains Draft and unmerged; no merge is requested.
