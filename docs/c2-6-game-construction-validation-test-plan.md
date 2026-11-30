# C2.6 — Game Construction Validation & Test Plan

**Status:** Design & Test Plan draft. Implementation and Streamlit deployment are not authorized by this document.
**Parent:** C2.5 Project Acceptance Record
**Purpose:** Define validation of the player-facing game-construction experience, then request separate approval before building a dedicated Streamlit Test Lab.

## 1. Decision and phase boundary

C2.6 is divided into two separately authorized steps:

1. **C2.6-A — Design & Test Plan (this document):** define invariants, automated coverage, manual user-acceptance procedure, issue handling, and deployment safeguards.
2. **C2.6-B — Streamlit Test Lab:** may begin only after the user reviews and explicitly approves this plan.

This PR is documentation-only. It must not change Python source, tests, workflows, Scenario data, dependencies, Streamlit entry points, or application configuration.

C2.6 does not authorize C3, live Submit integration, replacement of the existing C1 Submit path, production evidence, or merging any stacked PR.

## 2. Product foundations that must not change

The test harness validates the existing game; it is not a reason to redesign its learning model.

### 2.1 Learning objective

The game teaches players to construct Japanese sentences that fit a communicative context. It is not an exact-order tile-matching quiz and must not assume that one authored reference sentence is the only valid answer.

### 2.2 Challenge — primary mode

- The player infers what to communicate from the available conversational context.
- Do not reveal the player's communicative goal, hidden player-turn dialogue, accepted-answer text, or equivalent answer-revealing content before Submit.
- The player constructs a sentence using lexical tiles and separately selected particles.
- A particle tile that can target multiple slots requires an explicit slot choice. The system must not silently choose a host.
- Wrong or unusual constructions remain editable. Do not force a restart, auto-correct, or silently replace the player's choice.
- Time/speed may be observed for later product decisions, but C2.6 must not introduce speed bonuses, scoring, lives, or penalties.

### 2.3 Guided — supplemental practice mode

- Guided may show authored hints and explanations from the Scenario.
- Guided presents lexical items with explicitly selected particle choices as attached tiles (for example, 学校に), according to the existing composer contract.
- Guided permits repeated practice without lives, penalties, or a requirement to pass before Challenge is available.
- Guided must not use a different language-evaluation standard from Challenge.
- Hints must come from existing Scenario content. Missing hint content is omitted, not invented.

### 2.4 Same underlying construction semantics

Challenge and Guided are different player experiences, not different definitions of correct Japanese.

| Play mode | Player-facing tile representation | S5 representation mapping |
|---|---|---|
| Challenge | Lexical tiles and separately selected particle tiles | SEPARATE |
| Guided | Lexical text with explicit particle choices attached to a Guided tile | ATTACHED |

For equivalent constructions, the normalized logical submission must preserve lexical occurrence order, particle value, slot, host occurrence, and punctuation facts. The test harness must not alter player choices merely to make the modes appear equivalent.

### 2.5 Evaluation boundaries

- Grammar, Naturalness, Context, and Meaning remain four separate dimensions of equal importance.
- Structural validity, construction completeness, scope completeness, and linguistic quality are different questions.
- A structurally complete construction is not proof of grammaticality or naturalness.
- Unknown or unreviewed answers must not default to wrong.
- No evidence or incomplete scope must not be converted into NEEDS_IMPROVEMENT.
- Incomplete or structurally invalid construction is NOT_EVALUATED, not a negative language grade.
- C2.5's TEST_ONLY_UNVERIFIED boundary remains in force. The production Evidence allowlist remains empty.

## 3. Verified implementation baseline and known limitations

The design is based on repository implementation contracts inspected for this phase.

### 3.1 Existing modules to exercise, not replace

| Responsibility | Existing module |
|---|---|
| Scenario loading and validation | src/game/scenario_repository.py; src/game/scenario_model.py |
| Challenge/Guided tile generation | src/game/particle_composer.py; src/game/scenario_tile_builder.py |
| Immutable player construction actions | src/game/game_session.py |
| Play-flow coordination | src/game/play_flow.py |
| Sentence surface reconstruction | src/game/sentence_reconstructor.py |
| Isolated Game-like to S5 snapshot adapter | src/game/language_evaluation/game_submit_adapter.py (C2.5; test-only fixture boundary) |

The current Streamlit v0.2 prototype is prototype_app_v2.py. The older prototype_app.py is not the target for this test harness. The root app.py is protected and must not be modified.

### 3.2 Existing behavior that tests must respect

- GameSession is immutable: select, remove, reorder, clear, and completion checks return new state values.
- check_completion() checks required token and particle-slot presence. It is not the S5 structural validator and is not language evaluation.
- Challenge particle tiles may link to multiple slots. Selecting such a tile requires an explicit slot_id; the selected choice is recorded explicitly.
- Guided tiles carry explicit ParticleChoice records. Combined display text must not be parsed heuristically to recover particles.
- SentenceReconstructor preserves selected tile IDs, token sequence, particle assignments, surface text, warnings, and applied punctuation-rule IDs.
- The current reconstructor attaches Challenge particles by token_id. If repeated selected lexical tiles share the same token_id, it currently warns and attaches to the first occurrence. C2.5's occurrence-aware adapter must not inherit that fallback as a valid host-resolution rule.
- Reconstruction preserves unusual or incomplete attempts; it does not consult accepted answers or judge Japanese.
- GamePlayFlow.submit() currently uses the existing C1 evaluation path. C2.5 is not wired into the live Submit flow.
- The C2.5 adapter accepts immutable Game-like fixture input; it is not a live GameSession or UI adapter.

These are test constraints, not permission to retrofit or rewrite existing modules during C2.6-A.

## 4. C2.6-B target: dedicated Streamlit Test Lab

If separately approved, the Test Lab should be a new entry point named construction_test_app.py.

It must be isolated from:
- app.py (must not be edited or repurposed);
- prototype_app.py (older v0.1 prototype);
- prototype_app_v2.py (existing v0.2 prototype, unchanged unless separately authorized);
- the live C1 Submit route.

### 4.1 Intended data path

The Test Lab loads the tracked Scenario dataset from the checked-out Git repository, using the existing Scenario Repository and current Scenario schema. It must not require manual ZIP upload or jitendex.db.

The test-only construction path exercises existing components in order:

Scenario Repository → Scenario Model → Scenario Tile Builder / Particle Composer → GameSession / Play Flow → SentenceReconstructor

A separate, explicitly labelled diagnostic fixture path may capture immutable Game-like facts for C2.5 adapter tests. It must not be presented as live production Submit integration and must remain TEST_ONLY_UNVERIFIED.

### 4.2 Required interface areas

1. **Scenario selection:** choose an existing Scenario and show its level and safe player-facing context.
2. **Mode selection:** switch between Challenge and Guided while preserving their distinct tile representations.
3. **Construction board:** show available tiles and selected construction; support actions exposed by the existing game flow.
4. **Construction controls:** select, remove, reorder, clear, and check completion where supported by the current engine.
5. **Particle choice:** in Challenge, explicitly choose the target slot when a particle tile has multiple linked slots; in Guided, display the explicit attached particle choice.
6. **Reconstruction preview:** show exact reconstructed surface and a clearly separated diagnostic view of token sequence, particle assignments, punctuation, and warnings.
7. **Progress state:** distinguish EMPTY, BUILDING, PARTIAL, and COMPLETE as represented by the Game layer. Never label COMPLETE as “Japanese correct.”
8. **Submit boundary:** do not replace the current C1 Submit route. Any C2.5 adapter demonstration must be a separate, explicitly named test-only action with its trust limitation visible.
9. **Test notes:** allow the tester to record a test-case ID and observed issue. Do not persist player profiles, scores, or personal history.

### 4.3 Challenge secrecy and Guided disclosure

The Test Lab has two display layers:

- **Player-facing layer:** content the selected play mode is allowed to reveal.
- **Tester diagnostics layer:** internal IDs, expected fixture facts, adapter traces, and structural details, available only when the tester explicitly opens diagnostics.

Tester diagnostics must not leak into the Challenge player-facing layer. Hidden player-turn dialogue, communicative goal, accepted-answer text, and answer-derived hints must not appear in Challenge before Submit, even if available in a tester-only diagnostic panel.

Guided may reveal only authored hint levels and content already supported by the Scenario. Missing hint content must be omitted.

### 4.4 State and result presentation

| Category | Meaning | Display rule |
|---|---|---|
| Construction progress | Required tokens/slots are present or missing | Show missing elements neutrally; allow continued editing |
| Structural diagnostic | Tile, slot, occurrence, host, punctuation, or source mapping is invalid | Show a technical construction issue; do not call it a Japanese grammar error |
| Scope completeness | Context/Intent binding is absent, incomplete, or stale | Keep separate from structural validity |
| Language decision | Versioned policy returns a decision for one of four dimensions | Display only returned status and supported explanation |
| Operational failure | Invalid source envelope, adapter/runtime/serialization failure | Preserve the attempt; show neutral technical error; no language grade |

Do not calculate a total score, average dimensions, rank answers, or reward speed in this phase.

## 5. Automated test plan

Tests should reuse existing real modules and Scenario fixtures wherever possible. Avoid fake Tile Banks or mocks for the main integration path. Mocks are acceptable for verifying that prohibited calls do not occur.

### A. Scenario and Tile Bank integrity

| ID | Test | Expected result |
|---|---|---|
| A-01 | Load every tracked N5 Scenario through the real repository | All records load through the existing strict schema |
| A-02 | Start Challenge and Guided sessions for every Scenario | Session and Tile Bank Scenario IDs agree |
| A-03 | Validate unique Tile IDs and token/slot references | Invalid or dangling references are rejected at the owning boundary |
| A-04 | Verify required token and particle-slot availability | Session start rejects a Tile Bank that cannot represent required elements |
| A-05 | Verify synthetic S4/S5 fixtures do not enter the production Scenario repository | Test-only fixtures remain isolated from player-facing Scenario loading |

### B. Mode representation and parity

| ID | Test | Expected result |
|---|---|---|
| B-01 | Build Challenge Tile Bank | Lexical and particle choices are separately represented |
| B-02 | Build Guided Tile Bank | Guided tiles contain explicit lexical and particle-choice facts |
| B-03 | Compare equivalent authored constructions in both modes | Equivalent surface, lexical sequence, particle slot/value mapping, and punctuation are preserved |
| B-04 | Select a multi-slot Challenge particle tile without slot_id | Explicit slot-selection error; no guessed slot |
| B-05 | Select that tile with a valid linked slot_id | Exactly the chosen slot/particle choice is recorded |
| B-06 | Select a particle for an unrelated token/slot | Rejected; no host reassignment |
| B-07 | Select two Guided variants for the same token occurrence, where offered | Ambiguity is not silently normalized into two occurrences |
| B-08 | Use repeated surface text represented by distinct token IDs | Distinct lexical occurrences remain distinguishable |

### C. Player construction actions and state lifecycle

| ID | Test | Expected result |
|---|---|---|
| C-01 | Start with no selected tiles | EMPTY |
| C-02 | Select one valid tile | New immutable session; prior session remains unchanged |
| C-03 | Select the same Tile ID twice | Duplicate selection is rejected |
| C-04 | Select an unknown Tile ID | Rejected without leaking internal identifiers into player-facing error text |
| C-05 | Remove a selected tile | New session preserves remaining selections and order |
| C-06 | Remove an unselected tile | Rejected without changing the session |
| C-07 | Reorder selected tiles | New order is reflected without mutating the old session |
| C-08 | Reorder using an invalid index or unknown Tile ID | Rejected without changing the session |
| C-09 | Clear construction | Selected tiles and stale progress are cleared |
| C-10 | Check incomplete construction | PARTIAL and missing IDs are reported; attempt remains editable |
| C-11 | Complete required token/slot presence | COMPLETE is progress only, not language correctness |
| C-12 | Continue editing after a partial check | Player can add/remove/reorder without forced restart |
| C-13 | Construct a wrong or unusual particle combination that is structurally representable | Player choice is preserved; no auto-correction or forced restart |

### D. Reconstruction and diagnostic integrity

| ID | Test | Expected result |
|---|---|---|
| D-01 | Reconstruct an empty attempt | Empty surface and is_empty are consistent |
| D-02 | Reconstruct a partial attempt | Exact selected attempt is preserved |
| D-03 | Reconstruct a deliberately unusual order | No sorting into a reference-answer order |
| D-04 | Reconstruct Challenge particle before its lexical host in selection order | Explicit host behavior and warning are preserved as currently specified |
| D-05 | Reconstruct an orphan particle | Particle remains observable with a warning; it is not silently discarded |
| D-06 | Reconstruct punctuation | Only explicit Scenario punctuation rules are applied |
| D-07 | Move a punctuation-bearing token relative to other tokens | Punctuation remains bound to its explicit Scenario token rule |
| D-08 | Reconstruct repeated token IDs | Current first-occurrence warning/behavior is captured as a known limitation; it is not mistaken for C2.5 occurrence-safe mapping |
| D-09 | Reconstruct with a mismatched Scenario ID | Operational reconstruction error; no substitute Scenario |
| D-10 | Reconstruct twice from the same immutable inputs | Deterministic result; inputs remain unchanged |
| D-11 | Inspect warnings and assignments | Tester diagnostics retain raw facts; player UI does not expose internal IDs or raw warnings |

### E. Submit boundary and C2.5 test-only adapter

| ID | Test | Expected result |
|---|---|---|
| E-01 | Select/remove/reorder/clear/check completion | No language-evaluation runtime call |
| E-02 | Use separate diagnostic fixture action, if implemented | One immutable captured input; no live Submit replacement |
| E-03 | Challenge fixture mapping | TileMode.SEPARATE; only explicitly selected particle slot |
| E-04 | Guided fixture mapping | TileMode.ATTACHED; lexical source and particle choice remain explicit |
| E-05 | Malformed or mismatched source envelope | ADAPTER_INPUT_INVALID; no snapshot or language grade |
| E-06 | Structurally invalid selection facts | INVALID_STRUCTURE; all four language dimensions remain NOT_EVALUATED |
| E-07 | EMPTY or PARTIAL construction | No evidence-provider or matcher call |
| E-08 | COMPLETE/VALID with incomplete Context or Intent scope | Structural validity remains separate; four dimensions remain UNVERIFIED with scope reason |
| E-09 | TEST_ONLY_UNVERIFIED input | Production provider is bypassed; no production evidence is created |
| E-10 | Runtime or serializer failure | Operational error; no C1 fallback |
| E-11 | Edit after a prior diagnostic result | Prior result is visibly stale/not-current for changed snapshot |
| E-12 | Repeated explicit Submit | Each test request is traceable to its own immutable snapshot; no implicit evaluation on render |

### F. Four-dimension and epistemic safety

| ID | Test | Expected result |
|---|---|---|
| F-01 | Render four different dimension statuses | Grammar, Naturalness, Context, Meaning remain separate |
| F-02 | Render all UNVERIFIED | UI does not label the answer wrong |
| F-03 | Render NOT_EVALUATED | UI explains construction/eligibility, not language quality |
| F-04 | No matching evidence | No default NEEDS_IMPROVEMENT |
| F-05 | Conflicting or excluded evidence | Preserve UNVERIFIED and its reason/review state |
| F-06 | Inspect result presentation | No total score, average, rank, or speed bonus |

### G. Streamlit UI and session-state behavior

| ID | Test | Expected result |
|---|---|---|
| G-01 | Change Scenario or mode | Fresh matching session/Tile Bank; old selections do not leak |
| G-02 | Trigger rerun after each construction action | Current immutable session state is retained exactly once |
| G-03 | Switch Challenge to Guided and back | Mode-specific tiles are rebuilt; previous mode selections are not reinterpreted |
| G-04 | Trigger display-only rerun | No selection, reconstruction mutation, or evaluation side effect |
| G-05 | Open/close tester diagnostics | Challenge player-facing content remains secret |
| G-06 | Open Guided hints | Only authored Scenario hint content is revealed |
| G-07 | Encounter action error | Neutral, non-punitive message; no internal IDs exposed |
| G-08 | Restart/reset test app session | No player profile, score, or persistent personal history is created |

### H. Repository, deployment, and privacy safeguards

| ID | Test | Expected result |
|---|---|---|
| H-01 | Run Test Lab from clean checkout | Scenario data loads from tracked repository paths |
| H-02 | Inspect required files | No jitendex.db or oversized personal/local database is required |
| H-03 | Inspect entry-point diff | New construction_test_app.py only; app.py, prototype_app.py, prototype_app_v2.py unchanged |
| H-04 | Inspect runtime writes | No user/player data or persistent score is written to repository |
| H-05 | Inspect dependency changes | Any new dependency is justified and synchronized with workflow/manifest |
| H-06 | Deploy test branch to Streamlit Community Cloud | Deployment points to approved repository, branch, and test entry point only |
| H-07 | Verify deployed revision | Build/revision is tied to exact Git commit |
| H-08 | Verify secrets/configuration | No secret unless a documented feature truly requires it; never commit secrets |

## 6. Manual user-acceptance testing

The user will test the Test Lab together with the assistant after C2.6-B is separately approved and deployed. Automated tests do not replace this stage.

### 6.1 Test session procedure

For each manual case:

1. Record test ID, Scenario ID, and selected mode.
2. Record the exact player action sequence.
3. Record expected behavior and observed behavior.
4. Capture a screenshot or concise reproduction note when useful. Avoid exposing private account information or secrets.
5. Classify the issue and assign a reproducible case ID.
6. Fix only within approved scope, add a regression test, and rerun affected focused tests.
7. Re-run the paired Challenge/Guided case when a change could affect mode parity.
8. Re-run the full repository suite before acceptance.

### 6.2 Initial manual test set

| Manual ID | Scenario | Mode | What the user verifies |
|---|---|---|---|
| UAT-01 | Self-introduction | Challenge | Goal is not revealed; player can infer context and build with separate particles |
| UAT-02 | Self-introduction | Guided | Attached tiles and authored hints are understandable and optional |
| UAT-03 | Going somewhere | Challenge | Player can choose destination particle explicitly; no auto-selection |
| UAT-04 | Going somewhere | Guided | Attached presentation such as 学校に is clear and consistent |
| UAT-05 | Activity location | Both | Equivalent particle choices reconstruct consistently across modes |
| UAT-06 | Friend/activity or object/action | Challenge | Wrong/alternative construction remains editable; no forced restart |
| UAT-07 | Yesterday/events | Guided | Hints support practice without blocking repeated attempts |
| UAT-08 | Any Scenario | Both | Remove, reorder, clear, and continue-after-check behave predictably |
| UAT-09 | Any Scenario | Both | Reconstruction preview matches exact selected attempt and punctuation rules |
| UAT-10 | Any Scenario | Challenge | Tester diagnostics do not leak hidden goal or accepted-answer content into player view |

Exact Scenario IDs must be taken from the tracked Scenario dataset at implementation time. Do not invent or hard-code IDs in the test instructions.

### 6.3 Issue severity

| Severity | Definition | Acceptance treatment |
|---|---|---|
| P0 — Critical | Challenge answer/goal leak; silent player-choice rewrite; production evidence or protected Submit path accidentally invoked; secret/player data exposure | Stop testing/deployment; block acceptance |
| P1 — Major | Incorrect particle host/slot, mode parity failure, lost attempt, wrong state transition, reconstruction corruption, false language grade | Block acceptance until fixed and regression-tested |
| P2 — Moderate | Misleading progress/hint presentation, inaccessible control, confusing but non-destructive diagnostic, recoverable UI-state issue | Fix or explicitly defer with user approval and documented limitation |
| P3 — Minor | Cosmetic layout, wording, spacing, non-blocking visual inconsistency | May defer with tracked note |

A software test failure is not evidence that the Japanese sentence is linguistically wrong. Keep software defects and linguistic review outcomes in separate records.

## 7. Test evidence and acceptance record

For each validation run, preserve:
- exact source commit SHA and PR merge ref where applicable;
- focused test command, result, and count;
- full repository test command, result, and count;
- Python and relevant package versions;
- GitHub Actions run IDs and artifact IDs;
- Test Lab deployment URL, selected branch, and deployed commit SHA (only after deployment is authorized);
- manual UAT case IDs, outcomes, issue IDs, and accepted limitations.

Do not claim tests passed without actual CI output. Do not treat a local manual run as a full-suite result. Preserve a durable phase acceptance record in the repository, following the C2.5 convention.

## 8. Streamlit deployment strategy (future C2.6-B only)

The preferred first deployment is a dedicated test branch and entry point, not the default production application.

Proposed deployment configuration after approval:
- Repository: hinoki-jp/fixed1
- Branch: phase-c2-6-streamlit-test-lab (or another branch recorded at implementation time)
- Main file: construction_test_app.py
- Data: tracked data/game_scenarios/n5_scenarios.json
- Runtime: existing repository Python/Streamlit dependency strategy; review dependency changes before deployment
- Persistence: none for player profiles, scores, or personal history
- Secrets: none expected for the initial Scenario-backed harness

Before deployment, verify repository access/authorization in Streamlit Community Cloud and confirm exact branch and main file in deployment settings. Do not assume repository visibility or permissions. Never deploy the test branch as the production app.py application. Do not use a local ZIP as the deployed data source.

A test deployment is not a production release. Keep it isolated, label it clearly as a test environment, and record the deployed commit SHA.

## 9. Implementation sequence after separate approval

This is a proposed order for C2.6-B, not authorized by this design-only approval.

1. **B1 — Test harness skeleton:** add construction_test_app.py; load real Scenario data; initialize real repository/builder/flow; no evaluation integration.
2. **B2 — Construction controls:** connect only supported immutable actions; validate session-state lifecycle.
3. **B3 — Mode-specific presentation:** implement Challenge secrecy and Guided authored hints; verify the two tile representations.
4. **B4 — Reconstruction diagnostics:** display player-safe surface preview and separately gated tester diagnostic panel.
5. **B5 — Test-only adapter fixture view:** only if needed, capture immutable Game-like facts for C2.5; keep TEST_ONLY_UNVERIFIED, no C1 fallback, no live Submit wiring.
6. **B6 — Automated and manual test pass:** run the matrix, fix regressions, and conduct the user's UAT.
7. **B7 — Streamlit test deployment:** deploy approved test branch and entry point; record exact revision and UAT feedback.
8. **B8 — C2.6 acceptance proposal:** prepare test evidence and remaining limitations for explicit user review.

No step proceeds automatically if it exceeds approved scope.

## 10. Explicit exclusions and protected boundaries

C2.6-A and the proposed C2.6-B Test Lab do not authorize:
- changing app.py, prototype_app.py, or prototype_app_v2.py;
- changing Sentence Engine, SentenceData, Scenario Schema v1, Scenario data, or the existing 17 Grammar IDs;
- changing C1 contracts, Hybrid v1, S5.0–S5.3 contracts, or C2.5 adapter behavior;
- wiring C2.5 into live GamePlayFlow.submit() or replacing the C1 Submit path;
- creating a second simultaneous grading path in the live game;
- adding AI/API language evaluation, Dictionary/Vocabulary Engine work, login/player data, persistent scores, multiplayer, or player-history storage;
- promoting S4 Pilot or synthetic fixtures to production evidence;
- enabling a production Evidence Provider or changing the empty production allowlist;
- changing the game into a single-reference-answer exact-order quiz;
- adding speed scoring, lives, penalties, forced restarts, or automatic correction;
- migrating from Streamlit to React, FastAPI, Phaser, or another application architecture;
- merging PR #16–#19 or any other pull request.

Any such work requires a separate design decision and explicit authorization.

## 11. C2.6-A exit criteria

C2.6-A is ready for user review when:
- [x] Challenge and Guided semantics are explicitly preserved.
- [x] Challenge goal secrecy and Guided authored-hint boundaries are specified.
- [x] Existing Game modules and known reconstruction limitations are identified.
- [x] Construction progress is separated from structural validity, scope completeness, and linguistic quality.
- [x] Automated test groups cover Scenario/Tile Bank, mode parity, construction actions, reconstruction, Submit boundary, evaluation safety, UI lifecycle, and deployment/privacy.
- [x] Manual UAT includes both modes and user-observable construction behavior.
- [x] Issue severity, regression procedure, and acceptance evidence requirements are defined.
- [x] Streamlit deployment is planned as a separate test branch and entry point.
- [x] Protected files, contracts, datasets, and non-authorizations are explicit.
- [x] This phase adds no runtime behavior and does not claim tests were run.

## 12. Next authorization gate

After reviewing this plan, the user may separately authorize **C2.6-B — Streamlit Test Lab implementation**. That authorization should permit only the new test entry point, its narrowly scoped tests/configuration, and approved test-branch deployment preparation.

Until that separate approval:
- this PR remains documentation-only;
- no Streamlit app is created or deployed;
- no implementation work starts;
- no pull request is merged.
