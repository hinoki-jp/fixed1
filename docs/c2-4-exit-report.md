# Phase C2.4 — Design Exit Report

**Phase:** C2.4 — Runtime Integration Contract & Readiness  
**Status:** DESIGN EXIT PASSED; implementation readiness remains conditional  
**Branch:** `phase-c2-4-runtime-integration-readiness`  
**Base:** Acceptance Closure PR #16 head `342a7faf98d81e954e0f68219527e0304f5d461a`  
**Scope:** Documentation-only; no runtime, tests, workflows, data, or application code changed

## 1. Outcome

C2.4 has completed its design deliverables. The integration boundary between the existing Game flow and S5.3 Runtime is now specified with explicit mapping rules, non-evaluable behavior, error/lifecycle semantics, mode compatibility, and a staged test matrix.

This is a **design exit**, not a runtime integration exit. No Game-to-Snapshot adapter exists as a result of C2.4. No GameSession or UI code was changed. No production Evidence source was approved.

## 2. Deliverables

| File | Purpose | Status |
|---|---|---|
| `docs/c2-4-runtime-integration-readiness.md` | Overall architecture, scope, integration gaps, decisions, and phase gates | Complete |
| `docs/c2-4-game-to-snapshot-mapping.md` | Source-to-S5 field mapping, occurrence identity, particle host rules, punctuation, scope registry | Complete |
| `docs/c2-4-submit-result-lifecycle-contract.md` | Explicit Submit, immutable result binding, status consumption, operational error taxonomy | Complete |
| `docs/c2-4-integration-test-matrix.md` | C2.5 adapter tests and future C3 integration/regression tests | Complete |
| `docs/c2-4-exit-report.md` | This exit record and outstanding conditions | Complete |

## 3. Repository facts incorporated

The design was checked against the S5.3 branch source, including:

- `src/game/game_session.py`
- `src/game/construction_state.py`
- `src/game/particle_composer.py`
- `src/game/scenario_tile_builder.py`
- `src/game/scenario_model.py`
- `src/game/sentence_reconstructor.py`
- `src/game/play_flow.py`
- `src/game/language_evaluation/c2_contracts.py`
- `src/game/language_evaluation/submission_matcher.py`
- `src/game/language_evaluation/runtime_orchestrator.py`
- S5.0 and S5.3 specifications

The design preserves the following verified distinctions:

1. Current `GamePlayFlow.submit()` calls C1, not S5.3.
2. Current Game completion checks required element presence, not S5 structural validity.
3. `GameScenario` is a frozen wrapper around mutable nested JSON data; a future Submit adapter must deep-copy/canonicalize Scenario data at the boundary.
4. Game `challenge/guided` and S5 `SEPARATE/ATTACHED` are separate concepts. For the inspected composer, the representation mapping is Challenge → SEPARATE and Guided → ATTACHED.
5. Current reconstruction does not expose occurrence IDs and uses a first-match behavior when repeated lexical token IDs make a particle host ambiguous. The new adapter contract rejects ambiguity instead of inheriting that fallback.
6. Scenario Schema v1 contains context/intent descriptions but not the IDs/profile versions required by S5.0. A separate explicit scope registry is required.
7. S5.3 consumes immutable SubmissionSnapshot values and does not read GameSession/UI state.
8. The production Evidence source registry remains empty; S4 Pilot and synthetic fixtures remain test-only.

## 4. Exit criteria

- [x] Submit-only boundary is explicit.
- [x] Adapter, structural validator, runtime, and result-consumer responsibilities are separated.
- [x] Construction completeness is separate from structural validity.
- [x] Play-mode and TileMode mapping is explicit and conditional on the current composer representation.
- [x] Occurrence identity and exact particle-host mapping are specified.
- [x] Ambiguous/repeated token and particle assignments fail closed; no first-match repair.
- [x] Punctuation identity and boundary mapping are specified.
- [x] Context/intent IDs, profile versions, canonical source digests, and missing-registry behavior are specified.
- [x] Four independent evaluation dimensions and all five statuses retain their S5 meanings.
- [x] Operational failures are distinct from NOT_EVALUATED and UNVERIFIED.
- [x] Challenge intent secrecy and Guided hint behavior are specified.
- [x] C1 compatibility and the no-double-evaluation migration boundary are explicit.
- [x] C2.5 and C3 test layers are separated and covered by a test matrix.
- [x] No implementation or production configuration was changed.

## 5. Outstanding conditions before C2.5

C2.4 has documented these as work items/guards, not as completed runtime capabilities:

1. **Structural validator:** GameSession completion is not a structural validator. C2.5 must implement and test the isolated validation logic before constructing COMPLETE/VALID snapshots.
2. **Occurrence mapping:** Current reconstruction data does not supply occurrence IDs. C2.5 must construct deterministic occurrence IDs from explicit selected tile instances and reject ambiguous hosts.
3. **Context/intent registry:** Current Scenario Schema v1 does not provide profile IDs or versions. C2.5 may use explicit synthetic registry fixtures for tests; production scope data must not be fabricated.
4. **Lexical keys:** Scenario vocabulary currently provides token text/meaning but no normalized lemma key. The adapter therefore uses exact surface strings conservatively. It must not invent lemma normalization; a future lemma mapping requires its own versioned review.
5. **C1 routing:** The current Submit path still uses C1. A later C3 integration must define one authoritative evaluation path per Submit before changing the flow.
6. **Production Evidence:** The allowlist is empty. No production grade can be presumed available, and no source is approved by this phase.
7. **Linguistic review:** The S4 Linguistic Review Exit Gate remains unmet. CI and adapter tests do not certify Japanese correctness.

These conditions do not invalidate the C2.4 design exit. They are mandatory constraints for the next design/implementation proposal.

## 6. Validation and limitations

- C2.4 contains documentation only.
- No test suite was run because no executable code, tests, or workflow changed.
- The source review was performed against the S5.3 branch and the Acceptance Closure branch point stated above.
- C2.4 does not claim that PR #15 or PR #16 is merged; both remain separate Draft/open work in the project stack.
- No review or merge action is implied by this report.

## 7. Next-step authorization

C2.4 design exit is recorded as complete. C2.5 is **not started** by this report. A separate explicit authorization is required before implementing the isolated adapter prototype.

C2.5 should remain limited to immutable Game-like input fixtures, deterministic mapping, structural validation, test-only scope metadata, and S5.3 runtime invocation. It must not change GameSession, GamePlayFlow, UI, C1, Scenario Schema, Sentence Engine, Sentence Reconstructor, or `app.py`.

C3 actual Game integration remains a later, separate authorization. No merge is requested.
