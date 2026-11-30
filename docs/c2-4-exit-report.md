# Phase C2.4 — Design Exit Report

**Phase:** C2.4 — Runtime Integration Contract & Readiness  
**Status:** DESIGN REVIEW REVISION IN PROGRESS; Design Exit remains pending until the review findings below are incorporated and rechecked.  
**Branch:** `phase-c2-4-runtime-integration-readiness`  
**Base:** Acceptance Closure PR #16 head `342a7faf98d81e954e0f68219527e0304f5d461a`  
**Scope:** Documentation-only; no runtime, tests, workflows, data, or application code changed

## 1. Outcome

The initial C2.4 draft established the integration boundary between the existing Game flow and S5.3 Runtime. The independent document review identified unresolved Guided lexical-source/duplicate-variant semantics, error classification, validation precedence, and missing test cases. Design Exit must remain pending until the revised contracts are internally consistent.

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

## 4. Review findings and required revisions

The following items are mandatory before Design Exit can be marked passed:

1. Guided lexical/particle source: derive lexical text from the captured Scenario vocabulary by `token_id`; never split combined `display_text` heuristically; compare the display string against the exact lexical-plus-particle reconstruction.
2. Guided repeated token ID: distinguish multiple Guided variants for one Blueprint token (invalid duplicate selection) from legitimate repeated surface text represented by distinct token IDs/Blueprint positions.
3. Deterministic error mapping: missing selected tile IDs and inconsistent source identity are adapter input contract failures; resolvable semantic mapping defects are structural invalidity.
4. Scenario ID mismatch: classify consistently as `ADAPTER_INPUT_INVALID`, not as a structural issue code.
5. Validation precedence: source-envelope errors first; structural defects among supplied selections second; then EMPTY, valid PARTIAL, and COMPLETE/VALID.
6. Test Matrix: add canonical digest determinism, no C1 fallback, provenance preservation, punctuation after particle, and incomplete-plus-invalid precedence cases.

## 5. Revised exit criteria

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

## 6. Outstanding conditions before C2.5

C2.4 has documented these as work items/guards, not as completed runtime capabilities:

1. **Structural validator:** GameSession completion is not a structural validator. C2.5 must implement and test the isolated validation logic before constructing COMPLETE/VALID snapshots.
2. **Occurrence mapping:** Current reconstruction data does not supply occurrence IDs. C2.5 must construct deterministic occurrence IDs from explicit selected tile instances and reject ambiguous hosts.
3. **Context/intent registry:** Current Scenario Schema v1 does not provide profile IDs or versions. C2.5 may use explicit synthetic registry fixtures for tests; production scope data must not be fabricated.
4. **Lexical keys:** Scenario vocabulary currently provides token text/meaning but no normalized lemma key. The adapter therefore uses exact surface strings conservatively. It must not invent lemma normalization; a future lemma mapping requires its own versioned review.
5. **C1 routing:** The current Submit path still uses C1. A later C3 integration must define one authoritative evaluation path per Submit before changing the flow.
6. **Production Evidence:** The allowlist is empty. No production grade can be presumed available, and no source is approved by this phase.
7. **Linguistic review:** The S4 Linguistic Review Exit Gate remains unmet. CI and adapter tests do not certify Japanese correctness.

These conditions do not invalidate the C2.4 design exit. They are mandatory constraints for the next design/implementation proposal.

## 7. Validation and limitations

- C2.4 contains documentation only.
- No test suite was run because no executable code, tests, or workflow changed.
- The source review was performed against the S5.3 branch and the Acceptance Closure branch point stated above.
- C2.4 does not claim that PR #15 or PR #16 is merged; both remain separate Draft/open work in the project stack.
- No review or merge action is implied by this report.

## 8. Next-step authorization

C2.4 design exit is **not yet passed**. After the five-document revision is complete, the revised branch must be checked for consistency and compared with the review findings. C2.5 is **not started** and still requires separate explicit authorization.

C2.5 should remain limited to immutable Game-like input fixtures, deterministic mapping, structural validation, test-only scope metadata, and S5.3 runtime invocation. It must not change GameSession, GamePlayFlow, UI, C1, Scenario Schema, Sentence Engine, Sentence Reconstructor, or `app.py`.

C3 actual Game integration remains a later, separate authorization. No merge is requested.
