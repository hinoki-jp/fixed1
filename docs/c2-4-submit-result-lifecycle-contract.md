# Phase C2.4 — Submit, Result, and Lifecycle Contract

**Status:** Design-only; no runtime changes  
**Related:** `c2-4-runtime-integration-readiness.md`, `c2-4-game-to-snapshot-mapping.md`

## 1. Purpose

This document defines the event and lifecycle contract between a future Game integration and the already implemented S5.3 RuntimeOrchestrator. It does not implement a caller or change the current C1 Submit path.

## 2. Event model

The following events are distinct:

| Event | May update Game state? | May call S5.3? | Notes |
|---|---:|---:|---|
| Start Challenge / Guided | Yes | No | Creates scenario, tile bank, and GameSession |
| Select tile | Yes | No | New immutable GamePlayState |
| Remove tile | Yes | No | New immutable GamePlayState |
| Reorder tile | Yes | No | New immutable GamePlayState |
| Clear construction | Yes | No | Clears attempt and prior result |
| Check completion / progress | May update progress view | No | Requirement-presence check only |
| Show Guided hint | UI/view only | No | Must not evaluate |
| Render / refresh | No | No | Must not evaluate |
| Explicit Submit | Captures immutable view | Yes, once per explicit request | Sole evaluation trigger |
| Edit after Submit | Yes | No | Invalidates the previous result view |
| Reset / next scenario | Yes | No | Discards transient prior attempt/result |

No background effect, render callback, state hydration, or selection handler may invoke the evaluator.

## 3. Submit operation

A future Submit adapter must perform this sequence:

1. Receive one explicit Submit command for the current GamePlayState.
2. Capture a frozen input envelope containing the exact Scenario version/data, GameSession, selected tile IDs in order, tile bank identity, play mode, and scope-registry binding. Because `GameScenario.data` is a nested mutable dict/list even though the wrapper is frozen, deep-copy `GameScenario.to_dict()` into canonical JSON and compute its digest at this boundary.
3. Validate the source envelope before attempting S5 mapping: Scenario ID, GameSession ID, tile-bank ID, and reconstruction ID (when supplied) must agree; every selected `tile_id` must resolve to exactly one bank entry; selected tile IDs must be unique. A failure here is `ADAPTER_INPUT_INVALID` / operational contract failure because the adapter cannot establish which source facts are authoritative.
4. Reconstruct the player's attempt from the captured Scenario copy and captured selected-tile values, without rereading or mutating live Game objects.
5. Run structural validation on every selected item and every explicit reference, even when required elements are missing.
6. Apply the fixed classification precedence: (a) source-envelope/identity failure → operational adapter error; (b) any structural defect in the supplied selected items/references → `INVALID_STRUCTURE / INVALID`; (c) no selected tile instances and no structural defect → `EMPTY / NOT_EVALUATED`; (d) non-empty with required tokens or slots missing and no structural defect → `PARTIAL / NOT_EVALUATED`; (e) all requirements present and every structural check passes → `COMPLETE / VALID`.
7. Build the S5.0 SubmissionSnapshot only from explicit, validated mapping facts. If an operational error prevents a valid S5 envelope from being formed, return an adapter/contract error rather than inventing one.
8. For EMPTY, PARTIAL, or INVALID_STRUCTURE, produce the corresponding S5.0 non-evaluable result without calling the Evidence Provider or matcher.
9. If COMPLETE/VALID, invoke the injected S5.3 RuntimeOrchestrator once with the immutable snapshot.
10. Bind the returned RuntimeExecution and serialized result to that exact snapshot digest.
11. Return a new application state containing the attempt snapshot, result envelope, and display-safe status; do not mutate the captured GameSession.

If snapshot construction or source-envelope validation fails before a trustworthy S5.0 envelope can be formed, return `ADAPTER_INPUT_INVALID` or `SNAPSHOT_CONTRACT_INVALID` as appropriate. Do not invent a substitute snapshot. A selected tile ID absent from the captured tile bank is always `ADAPTER_INPUT_INVALID`; a bank tile that exists but contains a semantically invalid token/slot/particle reference is `INVALID_STRUCTURE`.

## 4. Scope completeness is not structural validity

The adapter must resolve Context/Intent scope separately from Game structural validation. Missing registry data or a stale registry digest does not make an otherwise coherent tile/occurrence/particle/punctuation mapping structurally invalid.

| Captured submission | Structural result | Scope result | S5.3 behavior |
|---|---|---|---|
| All required elements present; all structural references valid; no registry record | COMPLETE / VALID | NOT_DEFINED / INCOMPLETE | Runtime may run; S5.1 reports `CONTEXT_SCOPE_INCOMPLETE`; S5.2 returns four UNVERIFIED decisions with that reason |
| All required elements present; structure valid; registry digest stale | COMPLETE / VALID | Old binding rejected; affected scope NOT_DEFINED / INCOMPLETE | Same incomplete-scope decision path; stale IDs/versions are not reused |
| Occurrence/host/punctuation/surface reference invalid | INVALID_STRUCTURE / INVALID | Scope is not used to repair or mask the defect | Non-evaluable result; provider/matcher not called |

For incomplete scope, the existing S5.1 matcher blocks evidence-spec matching when either profile is incomplete. The existing S5.2 policy therefore returns UNVERIFIED independently for Grammar, Naturalness, Context, and Meaning; it does not infer that only the Context dimension is uncertain. This is the current S5.1/S5.2 contract and must not be silently narrowed by the adapter.

A test-only proof may submit a COMPLETE/VALID snapshot with missing profile IDs and `NOT_DEFINED` completeness under `SourceTrust.TEST_ONLY_UNVERIFIED`. S5.3 bypasses the configured production provider and uses its deterministic empty no-evidence envelope; no profile IDs or Evidence Records are created. The resulting four decisions must be UNVERIFIED / `CONTEXT_SCOPE_INCOMPLETE`, not NOT_EVALUATED, INVALID_STRUCTURE, or an operational error.

The S5.0 snapshot contract has no separate registry-schema-version field. C2.5 must use the qualified profile-version token defined in the Mapping Contract, while retaining raw registry version/provenance in the adapter trace. A registry-version change must change the qualified token and therefore the snapshot digest carried by RuntimeExecution.

## 5. Immutable snapshot and stale-result rules

- Snapshot creation is a point-in-time operation. Later edits must not alter the snapshot or RuntimeExecution.
- The captured Scenario JSON must be a deep copy. Reconstruction, structural validation, and context/intent digest checks for one Submit must all use that same captured copy; do not reread mutable Scenario data between steps.
- The adapter must not retain a live reference to GameSession, tile bank dictionaries, UI collections, or mutable Scenario data.
- The result must carry the snapshot digest created at Submit.
- A result is displayable only while the current attempt digest equals the result's snapshot digest.
- Any subsequent selection, removal, reorder, clear, or scenario change invalidates the previous result for the current view. This matches the existing `GamePlayFlow._after_edit()` clearing reconstruction/evaluation.
- The old result may remain in a local diagnostic variable for the duration of the request, but no persistence/history is introduced in C2.4.
- Repeated explicit Submit actions are separate evaluation requests. C2.4 defines no idempotency key, deduplication, caching, or automatic retry. A future phase may add an explicit idempotency contract, but may not assume one.

## 5. Runtime result consumption

The S5.3 RuntimeExecution is authoritative. The result consumer must preserve:

- exact snapshot digest;
- the returned four-dimension decision;
- the structural outcome and structural issue codes when present;
- decision reason codes and review-required flags;
- evidence IDs and feedback IDs, when legitimately present;
- Evidence Bundle ID, digest, and dataset version, when the provider path was used;
- matcher result/trace and matcher version;
- policy/effective policy version;
- provider version when used;
- validator version, serializer version, and runtime contract version.

The consumer must not recalculate a status from the raw surface text, match count, tile order, or UI mode. It must not drop provenance fields needed for audit/replay.

### 5.1 Four dimensions

The consumer always preserves the order:

1. Grammar
2. Naturalness
3. Context
4. Meaning

Each dimension is displayed independently. There is no total score, average, weighted score, pass/fail summary that overrides individual dimensions, or mode-specific grading scale.

### 5.2 Status semantics

| Status | Required display meaning | Forbidden interpretation |
|---|---|---|
| GOOD | Approved, verified, in-scope evidence supports this dimension | "All possible Japanese speakers would agree" |
| ACCEPTABLE | Approved, verified, in-scope evidence supports an acceptable outcome | Equivalent to GOOD or a universal naturalness guarantee |
| NEEDS_IMPROVEMENT | Approved, verified, in-scope evidence supports this improvement outcome | Default for no match, missing evidence, or uncertainty |
| UNVERIFIED | No justified quality conclusion is available | Incorrect / failed / bad Japanese |
| NOT_EVALUATED | Language quality was not evaluated for this dimension | Incorrect / failed / bad Japanese |

A UI may localize labels and explanations, but it must preserve these meanings. A missing match is not negative evidence. A conflict is UNVERIFIED with its conflict reason, not resolved by precedence.

### 5.3 Structural feedback

Structural issue codes are not language-quality feedback. They may be presented separately as actionable construction or data-integrity messages.

- EMPTY / PARTIAL: show missing required elements using the existing completion-progress facts.
- COMPLETE / NOT_EVALUATED: explain that structural validation has not established an evaluable submission; do not assign a language grade.
- INVALID_STRUCTURE: show the stable structural issue(s) separately; do not claim the Japanese is linguistically wrong.
- COMPLETE / VALID: display the four language dimensions returned by the runtime.

Do not expose internal stack traces, evidence source configuration, or hidden Challenge intent text in ordinary player-facing messages.

## 6. Error taxonomy

Errors must remain distinct from successful non-evaluable and language-evaluation results.

| Error code / category | Trigger | Runtime/provider call? | Result behavior |
|---|---|---:|---|
| `ADAPTER_INPUT_INVALID` | Wrong input type, missing frozen fields, source objects disagree; Scenario/session/tile-bank/reconstruction IDs mismatch; selected tile ID absent from captured bank; duplicate selected tile ID; malformed/missing source envelope | No | Operational adapter/contract failure; no S5 snapshot or language grade |
| `SNAPSHOT_MAPPING_INVALID` | Occurrence, host, punctuation, or scope mapping cannot be established from otherwise consistent source objects | No | `INVALID_STRUCTURE / INVALID` with stable issue codes if representable in S5; otherwise adapter/contract error |
| `SNAPSHOT_CONTRACT_INVALID` | S5.0 constructor/parser rejects the generated snapshot | No | Operational contract error; never repair and retry |
| `EVIDENCE_PROVIDER_FAILURE` | Provider raises or is unavailable | Provider attempted | Operational error; no fallback bundle |
| `EVIDENCE_BUNDLE_INVALID` | Provider returns wrong type, wrong scenario, invalid bundle, or inconsistent version | Provider attempted | Operational contract error; no fallback |
| `MATCHER_CONTRACT_FAILURE` | Matcher contract/version/scope validation fails | After bundle | Operational error, not a language grade |
| `DECISION_VALIDATION_FAILURE` | Independent validator rejects the policy result | After policy | Operational error; do not display an unvalidated grade |
| `RESULT_SERIALIZATION_FAILURE` | Serializer cannot produce the canonical result | After decision | Operational error; do not report success |
| `CONTEXT_SCOPE_INCOMPLETE` | Scope metadata is absent/incomplete but represented by a valid snapshot | Yes only if snapshot is structurally evaluable | Explicit UNVERIFIED decision/reason according to S5.1/S5.2; not a transport error |

The exact implementation exception names may be defined in a later adapter version. This document freezes the semantic categories, not Python class names. In particular, `SCENARIO_ID_MISMATCH` is not a structural issue code: any disagreement among Scenario, session, tile bank, or reconstruction identity is an adapter input contract failure and must be reported as `ADAPTER_INPUT_INVALID`. Structural issue codes are reserved for defects inside a source envelope whose identity is otherwise consistent.

## 7. Failure handling and retry policy

- Do not convert provider/validator/serializer failures into an empty Evidence Bundle.
- Do not retry against a different dataset version.
- Do not silently switch from S5.3 to C1 if S5.3 fails.
- Do not convert an operational failure into UNVERIFIED; UNVERIFIED is a valid policy result, while an operational failure means no reliable result was completed.
- Preserve the player's current construction on error.
- Do not force a restart or automatically rearrange/correct tiles.
- Do not block further editing after an operational error.
- Any retry must result from a new explicit user Submit action. No automatic retries are introduced.
- If a successful RuntimeExecution is later found to have a stale snapshot digest, suppress its display for the current attempt and record a non-punitive stale-result diagnostic.

## 8. Challenge / Guided presentation boundary

### Challenge

- Do not reveal `communicative_intent.goal`, hidden completion criteria, or answer-specific feedback before explicit Submit.
- Scope IDs and profile versions are internal metadata. They must not be rendered as a substitute for the hidden goal.
- Before Submit, show only the challenge information authorized by the existing Challenge design.
- After Submit, display only the runtime result and feedback that are permitted by its evidence/provenance.

### Guided

- Guided may show authored hints and progressive construction guidance before Submit.
- Showing a hint must not call the evaluation runtime.
- Guided does not receive a separate policy, status threshold, or hidden inference path.
- Guided and Challenge use the same S5 evaluation contract and four dimensions after their representations are normalized.

## 9. Current C1 path and migration boundary

The current `GamePlayFlow.submit()` performs a C1 evaluation. C2.4 does not alter it.

A future C3 integration must choose and document one explicit routing strategy before implementation:

- replace the C1 evaluation call for the selected game flow with the S5.3 runtime; or
- route distinct, explicitly named product flows to distinct engines, without evaluating one Submit twice.

For a single player Submit event, there must be one authoritative evaluation path and one result contract. Do not call C1 and S5.3 sequentially and merge or choose between their grades. Do not change C1 public contracts to make the adapter fit.

The current `GameSession.is_submitted` field is not sufficient to define this lifecycle: the inspected code does not update it in `GamePlayFlow.submit()`. C2.4 does not assign it new semantics.

## 10. Testable lifecycle invariants

- No evaluator/provider/matcher call on select/remove/reorder/clear/check-completion/render/hint.
- Exactly one runtime invocation per explicit Submit request.
- Empty/incomplete/invalid/unvalidated submissions never call the provider or matcher.
- Source identity/missing-bank failures return `ADAPTER_INPUT_INVALID`; structural defects among supplied selected items take precedence over PARTIAL; otherwise valid missing requirements return PARTIAL.
- COMPLETE/VALID enters the runtime regardless of scope completeness; incomplete scope yields four UNVERIFIED decisions under the current S5.1/S5.2 contract. The provider is called only for LIVE_SUBMISSION; test-only/synthetic isolation remains as S5.3 specifies.
- Provider, matcher, policy, validator, and serializer failures remain operational errors.
- A valid no-evidence result is UNVERIFIED, never NEEDS_IMPROVEMENT.
- Four dimensions and all provenance survive serialization and consumption.
- Edits invalidate prior result display; snapshot/result objects remain immutable.
- Challenge intent is not exposed before Submit.
- Challenge and Guided share the same post-submit evaluation semantics.

## 11. Non-goals

No UI implementation, GamePlayFlow modification, GameSession mutation, C1 migration, persistent history, score tracking, analytics, network retry, evidence loading, or production source approval is part of C2.4.
