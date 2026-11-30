# C2.6 — Game Construction Validation & Test Plan

**Revision:** 3 — PR #21 Special Validation evidence incorporated
**Status:** Revised Design & Test Plan for user re-review. C2.6-A is not yet accepted.
**Parent:** C2.5 Project Acceptance Record
**Purpose:** Define safe, evidence-based validation of the player-facing game-construction experience before separately authorized Test Lab implementation and deployment.

### Revision 3 change record

Revision 3 incorporates the user's review of `pr-21-only.zip` and the PR #21 Special Validation & Regression Session (C2.6-SVS-01). It updates the Repeated Token / Particle Host requirements, Raw Audit Trail, punctuation ambiguity, Context/Intent regression references, and known limitations.

**Evidence boundary:** PR #21 remains a separate Draft/Open/Unmerged validation branch. Its source fixes and CI evidence are referenced here, but they are not present in this PR #20 branch merely because this document describes them. The exact source baseline for any future B1 work must be selected and verified separately.

**Security boundary:** P0 Challenge Secrecy is specified as a non-negotiable design and deployment gate. This revision closes the design-description gap; it does **not** claim that a Test Lab, UI projection, deployed artifact, fresh-session test, or public URL has been implemented or security-tested.

## 1. Decision and phase boundaries

C2.6 is divided into separately authorized gates. Approval of one gate never implies approval of the next.

1. **C2.6-A — Design & Test Plan:** this document. Define invariants, automated coverage, manual UAT, privacy/access boundaries, evidence requirements, and deployment gates.
2. **C2.6-B1 — Test Lab implementation and local validation:** may begin only after explicit user approval of C2.6-A. Create the isolated local Streamlit test entry point and its narrowly scoped tests. No deployment.
3. **C2.6-B2 — Deployment preparation:** after B1 local review, separately verify repository authorization, branch, entry point, dependency strategy, privacy settings, and deployment configuration. Preparation does not publish the app.
4. **C2.6-B3 — Deployment execution:** requires separate explicit user approval after B2. Deploy only the approved test branch and test entry point.
5. **C2.6-C — Manual UAT and acceptance:** user and assistant test Challenge and Guided, record defects, add regressions, and submit evidence for explicit acceptance.

This PR remains documentation-only. It must not change Python source, tests, workflows, Scenario data, dependencies, Streamlit entry points, or application configuration.

C2.6 does not authorize C3, live Submit integration, replacement of the existing C1 Submit path, production evidence, or merging any stacked PR.

## 2. Product foundations that must not change

The Test Lab validates the established game. It is not permission to redesign its learning model or weaken its constraints.

### 2.1 Learning objective and multiple valid constructions

The game teaches players to construct Japanese sentences that fit a communicative context and player intent. It is not an exact-order tile-matching quiz.

- A Scenario's example or Accepted Answer is evidence for that answer only; it is not a universal canonical sequence.
- The player-selected order must be preserved exactly. The system must not sort tiles into a reference-answer order.
- A construction must not be rejected merely because its order differs from an example.
- Optional Scenario components may be omitted where the existing Scenario and Game contracts mark them optional.
- Alternative constructions may use different supported arrangements or particle choices when the existing Scenario/Tile Bank represents them.
- C2.6 must not invent lexical items, particles, grammatical alternatives, or linguistic approval that the current Scenario does not provide.
- The current Game Engine uses a finite Scenario vocabulary and blueprint. It does not yet provide an unrestricted mechanism for adding arbitrary new lexical alternatives or changing required blueprint membership. The Test Lab must report this limitation rather than imply broader capability.
- Preserving a construction is not the same as accepting it as linguistically correct. C2.6 construction tests verify preservation and absence of single-answer forcing; they do not certify every alternative as grammatical, natural, contextually appropriate, or semantically equivalent.

### 2.2 Challenge — primary mode

- The player infers what to communicate from the visible conversational context.
- Before explicit Submit, do not reveal the player's communicative goal, hidden player-turn dialogue/example answer, Accepted Answer text, answer-derived hints, or equivalent answer-revealing content.
- The player constructs a sentence using lexical tiles and separately selected particles.
- A particle tile linked to multiple slots requires an explicit slot choice. Never silently choose or infer a host.
- Wrong, unusual, incomplete, and alternative constructions remain editable. Do not force a restart, auto-correct, or silently replace a player's choice.
- Time/speed may be observed for later product decisions, but C2.6 must not introduce speed bonuses, scoring, lives, or penalties.

### 2.3 Guided — supplemental practice mode

Guided is a practice mode, not a second grading standard. It must support three separately controlled hint levels:

- **Hint 1 — Scenario and dialogue:** reveal the authored situation and relevant dialogue/context.
- **Hint 2 — Grammar / Particle:** reveal only authored grammar or particle guidance and explanations that are explicitly available as such.
- **Hint 3 — Approved example:** reveal only an example that is explicitly verified and approved for this purpose.

Each hint level must be independently showable and hideable. Opening one level must not implicitly open another. Missing or unapproved content must be omitted; do not generate or infer replacement hints.

**Current Schema v1 limitation:** the strict GameScenario Schema v1 currently has fields for context, dialogue, communicative intent, vocabulary, particle slots, accepted/unverified answers, evaluation notes, feedback, and review, but it does not define a dedicated guided_hints object or explicit Hint 1/2/3 fields. Therefore:
- Hint 1 may be assembled only from safe, existing context/dialogue fields, with the same care to avoid displaying unrelated answer content.
- Hint 2 must not reinterpret arbitrary evaluation_notes or feedback as a hint unless the source explicitly identifies that content as grammar/particle guidance. If no clearly authored content exists, hide Hint 2.
- Hint 3 may use only records in accepted_answers that pass the existing Schema v1 verified + approved requirement. Records in unverified_answers must never be displayed as approved examples. These examples are permitted only in Guided; they must never enter the Challenge Player View before Submit.
- C2.6 must not add fields to Scenario Schema v1 or migrate Scenario data to implement hints. If the current source data cannot support a level, that level remains unavailable and this limitation is recorded.

Guided permits repeated practice without lives, penalties, or a requirement to pass before Challenge is available. Challenge must never display Guided hints before Submit.

### 2.4 Same underlying construction semantics

Challenge and Guided are different player experiences, not different definitions of correct Japanese.

| Play mode | Player-facing tile representation | S5 representation mapping |
|---|---|---|
| Challenge | Lexical tiles and separately selected particle tiles | SEPARATE |
| Guided | Lexical text with explicit selected particle choices attached to a Guided tile | ATTACHED |

For equivalent supported constructions, the normalized logical submission must preserve:
- lexical occurrence identity and player-selected order;
- particle value and slot;
- exact particle host occurrence;
- punctuation rule, occurrence boundary, and rendered surface.

The test harness must not rewrite player choices to make the modes appear equivalent. If the current engine cannot establish exact equivalence or host identity, it must report the limitation or fail closed.

### 2.5 Evaluation boundaries

- Grammar, Naturalness, Context, and Meaning remain four separate dimensions of equal importance.
- Construction progress, structural validity, Context/Intent scope completeness, and linguistic quality are separate questions.
- COMPLETE is not “Japanese correct.”
- A structurally complete construction is not proof of grammaticality or naturalness.
- Unknown or unreviewed answers must not default to wrong.
- No evidence or incomplete scope must not be converted into NEEDS_IMPROVEMENT.
- Incomplete or structurally invalid construction is NOT_EVALUATED, not a negative language grade.
- Missing or invalid scope must remain distinct from structural invalidity; a scope problem must not be rewritten as a structural defect.
- Any UI-only evaluation examples must be synthetic, visibly labelled SYNTHETIC UI FIXTURE — NOT A REAL LANGUAGE DECISION, kept outside production Scenario/evidence paths, and must not be presented to players as certified results.
- C2.5's TEST_ONLY_UNVERIFIED boundary remains in force. The production Evidence allowlist remains empty.
- The Test Lab is a construction/reconstruction/diagnostic harness, not a new language-evaluation product or a second grading system.

## 3. Verified implementation baseline and known limitations

This section records repository behavior inspected for this revision. These are constraints for test design, not permission to change runtime code in C2.6-A.

### 3.1 Existing modules to exercise, not replace

| Responsibility | Existing module |
|---|---|
| Scenario loading and strict validation | src/game/scenario_repository.py; src/game/scenario_model.py |
| Challenge/Guided composition | src/game/particle_composer.py |
| Game Tile Bank creation | src/game/scenario_tile_builder.py |
| Immutable player construction actions | src/game/game_session.py |
| Play-flow coordination | src/game/play_flow.py |
| Sentence surface reconstruction | src/game/sentence_reconstructor.py |
| Isolated Game-like to S5 snapshot adapter | src/game/language_evaluation/game_submit_adapter.py (C2.5; test-only fixture boundary) |

The current Streamlit v0.2 prototype is prototype_app_v2.py. The older prototype_app.py is not the target for this harness. Root app.py is protected and must not be modified.

### 3.2 Existing behavior and constraints that tests must respect

- GameSession is immutable: select, remove, reorder, clear, and completion checks return new state values.
- check_completion() checks required token and particle-slot presence. It is not the S5 structural validator and is not language evaluation.
- Challenge particle tiles may link to multiple slots. Selecting such a tile requires an explicit slot_id; the selected choice is recorded explicitly.
- Guided tiles carry explicit ParticleChoice records. Combined display text must not be parsed heuristically to recover particles.
- GamePlayFlow._after_edit() clears the prior progress, reconstruction, and C1 evaluation result after a construction edit. The UI must preserve this invalidation behavior.
- SentenceReconstructor preserves selected Tile IDs, token sequence, particle assignments, surface text, warnings, and applied punctuation-rule IDs.
- **Pre-PR #21 behavior:** the earlier SentenceReconstructor grouped Challenge particle choices by `token_id` and could append a particle to more than one selected lexical Tile when duplicate lexical Token IDs were present. Its warning did not make the first-occurrence host semantically valid.
- **PR #21 validated defensive behavior:** the Special Validation branch changes the Reconstructor so that a Challenge particle with no host remains at its selected position with an orphan warning; if more than one selected lexical occurrence shares its Token ID, the particle remains at its selected position and is not attached to either lexical occurrence. The ambiguity is explicitly warned. Punctuation rules keyed only by that ambiguous Token ID are not applied.
- **PR #21 Adapter defense:** duplicate Challenge and Guided Token occurrences remain structurally invalid. The normalized Snapshot does not emit a guessed particle host assignment for an ambiguous repeated Token ID. Raw Challenge facts retain the selected source facts and use a null `host_occurrence_id` plus a non-emitted disposition where the host cannot be resolved. Guided raw trace uses the exact Guided Tile instance as its host identity, while the duplicate-token construction remains structurally invalid.
- **Current Scenario/Game limitation:** ParticleComposer rejects duplicate Token IDs in a mode blueprint. GameSession and the current Game Tile model do not carry a separately authored player-selected occurrence identity for repeated lexical appearances. PR #21 is defensive handling of malformed/ambiguous inputs; it does not add normal Scenario support for repeated Token occurrences.
- **Required Test Lab behavior:** the Game-to-adapter capture gate must still block an ambiguous GameSession construction before invoking the C2.5 adapter. Separately, the Adapter's direct malformed-fixture regression is defense in depth: if such a fixture bypasses the capture gate, it must remain structurally invalid and must not emit a host-resolved normalized particle assignment. Do not confuse this direct Adapter defense test with permission for the future Test Lab to forward ambiguous GameSession input.
- **Fail-closed rule:** if repeated Token IDs, duplicate lexical occurrences, or any other ambiguity makes the intended particle host unknowable from explicit source facts, preserve the raw attempt for diagnostics, mark the host as unresolved/ambiguous, suppress any authoritative reconstruction/adapter result for that attempt, and do not call the C2.5 adapter from the Game-to-adapter capture path. Do not silently choose the first occurrence. Resolving normal repeated-occurrence support in the underlying Game/Scenario contract is outside C2.6-A and requires a separately reviewed design and implementation change.
- SentenceReconstructor preserves unusual or incomplete attempts; it does not consult Accepted Answers or judge Japanese.
- GamePlayFlow.submit() currently invokes the existing C1 evaluation path. C2.5 is not wired into the live Submit flow.
- The C2.5 adapter accepts an immutable Game-like fixture envelope; it is not a live GameSession or UI adapter.
- Game Tiles are **not GiNZA Bunsetsu Chunks** and are not derived from Sentence Engine chunk boundaries. The Game Tile Blueprint and explicit Scenario token/slot relationships are authoritative for Game Tiles. Do not import GiNZA/Sudachi chunking to decide tile boundaries or particle hosts.
- No Test Lab diagnostic or adapter view may convert a software warning into a linguistic judgment.

### 3.3 PR #21 regression evidence and source-baseline dependency

The following evidence is recorded from the Special Validation Session. It is regression evidence for the targeted source paths, not C2.6 UI validation, linguistic certification, or phase acceptance.

| Evidence | Exact reference | Reported result |
|---|---|---|
| Validated source/test head | `3b35fd6502c072ced4b9a37594e8d8dc9cac06c8` | Repeated-token, Guided occurrence, punctuation, and independent Intent-scope regression changes |
| C2.5 Adapter workflow on final PR #21 report head | Run `46434750337`, artifact `15385588105` | 39/39 passed |
| Full repository workflow on final PR #21 report head | Run `46434750381`, artifact `15385418138` | 351/351 passed |
| PR #21 report-only head | `b5bf05c1279ae872cb90bab7148d9e5922c4ca2c` | Documentation-only commit after source/test head; both workflows rerun successfully |

The earlier source/test-head runs were also recorded as 39/39 (run `46434427801`, artifact `15387261142`) and 351/351 (run `46434427783`, artifact `15385278034`). For current reporting, prefer the reruns on the final PR #21 report head listed above. These results are GitHub Actions evidence; this C2.6-A document does not claim to have rerun those tests locally.

**Regression mapping to this plan:**

- D-08, D-12, and D-17: repeated Token ID and ambiguous-host fail-closed behavior; see PR #21 Reconstructor and Adapter regression tests.
- D-13 through D-16: punctuation after particle, movement/reorder, deterministic reconstruction, and Challenge/Guided parity remain required Test Lab coverage. PR #21 adds the ambiguous-Token punctuation case; it does not complete the entire future UI matrix.
- E-13 and E-17: raw source facts, ambiguous host handling, and the distinction between the Game capture gate and direct Adapter defense.
- E-24: Context remains bound while a stale Intent digest is rejected. The complementary stale Context / valid Intent case is also covered by the existing Adapter regression suite.
- E-18 through E-28 remain separate scope requirements. PR #21 expands automated Adapter coverage but does not establish that every listed case has been exercised through a future Streamlit UI.

**Source-baseline dependency:** PR #21 is still a separate Draft/Open/Unmerged branch. PR #20 does not contain its code changes. Before any future B1 implementation, the selected implementation branch must be checked to confirm that the reviewed Repeated Token / Particle Host defensive fixes are actually present in its source ancestry. This document does not merge, cherry-pick, or otherwise authorize importing PR #21 code.

## 4. C2.6-B1 target: isolated local Streamlit Test Lab

If separately approved, B1 should create a new entry point named construction_test_app.py. B1 is local implementation and local validation only; it does not publish the app.

It must be isolated from:
- app.py (must not be edited or repurposed);
- prototype_app.py (older v0.1 prototype);
- prototype_app_v2.py (existing v0.2 prototype, unchanged unless separately authorized);
- the live C1 Submit route.

### 4.1 Intended data path

The Test Lab loads the tracked Scenario dataset from the checked-out Git repository, using the existing Scenario Repository and current Scenario schema. It must not require manual ZIP upload or jitendex.db.

The main construction path exercises real components in order:

Scenario Repository → Scenario Model → Particle Composer → Scenario Tile Builder → GameSession / Play Flow → SentenceReconstructor

A separate, explicitly labelled diagnostic fixture path may capture immutable Game-like facts for C2.5 adapter tests. It must not be presented as live production Submit integration and must remain TEST_ONLY_UNVERIFIED.

### 4.2 Required interface areas

1. **Scenario selection:** choose an existing Scenario and show only content allowed for the selected mode.
2. **Mode selection:** switch between Challenge and Guided while preserving their distinct tile representations.
3. **Construction board:** show available Tiles and the selected construction in the exact order chosen by the player.
4. **Construction controls:** select, remove, reorder, clear, and check completion where supported by the current engine.
5. **Particle choice:** in Challenge, explicitly choose the target slot when a particle Tile has multiple linked slots; in Guided, display the explicit attached particle choice.
6. **Reconstruction preview:** show the exact player attempt. If host identity is ambiguous, label the reconstruction UNRESOLVED — NOT VALIDATED; do not present the guessed surface as authoritative.
7. **Progress state:** distinguish EMPTY, BUILDING, PARTIAL, and COMPLETE as represented by the Game layer. Never label COMPLETE as “Japanese correct.”
8. **Submit boundary:** do not replace or invoke the current live C1 Submit path from ordinary construction controls. Any C2.5 adapter demonstration must be a separate, explicitly named test-only action, enabled only for unambiguous supported fixture inputs, with its trust limitation visible.
9. **Test notes:** allow the tester to record a test-case ID and observed issue. Do not persist player profiles, scores, or personal history.
10. **Hint controls:** Guided may show independently toggled Hint 1/2/3 only when each level has a valid, explicitly sourced payload. Challenge has no hint controls.

### 4.3 Challenge secrecy, diagnostics access, and public deployment

A click-to-open panel is not access control. A hidden button, query parameter, session-state flag, client-side condition, or obscure URL is not authorization.

**Default deployment rule: no answer-bearing Tester Diagnostics in the deployed Test Lab.**

- The initial Streamlit Community Cloud deployment is not assumed to have authenticated tester access. Unless a real, independently verified authentication/authorization mechanism is separately approved and tested, the deployed app must contain no Tester Diagnostics panel, route, callback, query-parameter switch, downloadable diagnostic bundle, or data payload that exposes hidden answers.
- Do not load or serialize communicative_intent.goal, hidden player-turn dialogue/example answers, accepted_answers, answer-derived hints, or equivalent answer-bearing fields into any player-facing component, browser-visible state, or downloadable response before explicit Submit.
- Build a server-side, allowlisted Player View projection containing only fields permitted for the selected mode. Do not pass the complete Scenario dictionary/object to player-facing rendering helpers.
- For Challenge, show only the intended visible context/dialogue. Filter out hidden player-turn/example lines and all goal/accepted-answer material before it reaches the UI.
- For Guided, reveal only the three authored hint levels under the rules in §2.3. This permission does not authorize answer-bearing content in Challenge.
- If tester diagnostics are needed during development, keep them in a separate local-only test process/configuration that is not included in the deployed entry point. Local-only mode must be explicitly labelled and must not be activated by a URL parameter or player-controlled widget.
- A future authenticated diagnostics service would require a separate security design, explicit approval, server-side authorization checks, and tests for direct URL/API/session bypass. It is not part of C2.6-B1 by default.

Required security tests:
- unauthenticated/new public session cannot access diagnostic views or answer-bearing payloads;
- direct URL, query parameter, widget state, or crafted session state cannot enable diagnostics;
- inspecting player-facing data and rendered output finds no hidden goal, hidden player-turn dialogue, Accepted Answer text, or answer-derived hints before Submit;
- switching modes or rerunning the app does not leak secret fields from a prior mode/session;
- the deployed artifact is checked to ensure local-only diagnostic code/data is absent or unreachable.

**P0 security gate — design closure is not runtime verification:**

1. **C2.6-A design gate:** this plan must explicitly require an allowlisted Player View projection, omission of answer-bearing fields from all player-facing data, absence of public Tester Diagnostics by default, and rejection of every client-controlled diagnostics bypass. Meeting this requirement means the design/test specification is complete enough for review; it does not mean the software has passed a security test.
2. **C2.6-B1 local implementation gate:** the local Test Lab must demonstrate through automated tests and inspection of the actual player-facing object/payload that hidden goal, hidden player-turn dialogue, Accepted Answers, answer-derived hints, and tester-only diagnostics are not present before Submit. Local-only diagnostics, if any, must be isolated from the player-facing path and must not be activated by a user-controlled switch.
3. **C2.6-B2 deployment-preparation gate:** inspect the exact entry point, dependency/build configuration, routes/callbacks, serialized data, and deployment artifact. The artifact must contain no answer-bearing diagnostics capability or data for an unauthenticated public player. B2 is preparation only and must not publish.
4. **C2.6-B3 publication gate:** requires separate explicit approval. After publication, verify from a fresh unauthenticated browser/session and direct public URL that no secret or diagnostics data is reachable. If any answer-bearing data is exposed, stop the test and disable/unpublish the deployment until corrected. A hidden button or inaccessible-looking panel is never sufficient evidence.
5. **No security waiver:** if an independently verified server-side authentication/authorization mechanism is not part of the approved design, public Tester Diagnostics remain prohibited. Do not weaken this rule to make a test pass.

**P0 status at Revision 3:** the design requirements and staged verification gates are specified here. Runtime implementation, local payload inspection, deployment artifact inspection, and fresh public-session verification remain NOT TESTED. P0 therefore remains an acceptance blocker for any public deployment; this document does not mark P0 runtime security as passed.

### 4.4 State and result presentation

| Category | Meaning | Display rule |
|---|---|---|
| Construction progress | Required tokens/slots are present or missing | Show missing elements neutrally; allow continued editing |
| Structural diagnostic | Tile, slot, occurrence, host, punctuation, or source mapping is invalid | Show a technical construction issue; do not call it a Japanese grammar error |
| Scope completeness | Context/Intent binding is absent, incomplete, stale, or digest-mismatched | Keep separate from structural validity |
| Language decision | Existing versioned policy returns a decision for one of four dimensions | Display only the actual returned status and supported explanation; never fabricate a result |
| Synthetic UI fixture | Fixed display data used only to test layout | Label conspicuously as synthetic and non-authoritative; isolate from real player sessions and production evidence |
| Operational failure | Invalid source envelope, adapter/runtime/serialization failure | Preserve the player's construction; show a neutral technical error; no language grade |

Do not calculate a total score, average dimensions, rank answers, or reward speed in this phase.

## 5. Automated test plan

Tests should reuse existing real modules and tracked Scenario fixtures wherever possible. Avoid fake Tile Banks or mocks for the main integration path. Mocks are acceptable for verifying that prohibited calls do not occur. Synthetic fixtures must be isolated from the production Scenario repository and clearly identified.

### A. Scenario and Tile Bank integrity

| ID | Test | Expected result |
|---|---|---|
| A-01 | Load every tracked N5 Scenario through the real repository | All records load through the existing strict Schema v1 |
| A-02 | Start Challenge and Guided sessions for every Scenario | Session and Tile Bank Scenario IDs agree |
| A-03 | Validate unique Tile IDs and token/slot references | Invalid or dangling references are rejected at the owning boundary |
| A-04 | Verify required token and particle-slot availability | Session start rejects a Tile Bank that cannot represent required elements |
| A-05 | Verify synthetic S4/S5 fixtures do not enter the production Scenario repository | Test-only fixtures remain isolated from player-facing Scenario loading |
| A-06 | Verify Scenario vocabulary/blueprints are the source of Game Tiles | No GiNZA Bunsetsu Chunk or Sentence Engine chunk boundary is used to split or define Game Tiles |
| A-07 | Verify required and optional vocabulary flags | Optional components can be omitted where the existing contract permits; required components remain progress requirements |
| A-08 | Verify Scenario examples are not treated as the only valid construction | Loading one Accepted Answer does not create an exact-order constraint in the construction board |

### B. Mode representation, alternatives, and parity

| ID | Test | Expected result |
|---|---|---|
| B-01 | Build Challenge Tile Bank | Lexical and particle choices are separately represented |
| B-02 | Build Guided Tile Bank | Guided Tiles contain explicit lexical and particle-choice facts |
| B-03 | Compare equivalent supported constructions in both modes | Equivalent surface, lexical occurrence order, particle slot/value/host, and punctuation are preserved |
| B-04 | Select a multi-slot Challenge particle Tile without slot_id | Explicit slot-selection error; no guessed slot |
| B-05 | Select that Tile with a valid linked slot_id | Exactly the chosen slot/particle choice is recorded |
| B-06 | Select a particle for an unrelated token/slot | Rejected; no host reassignment |
| B-07 | Select two Guided variants for the same token occurrence, where offered | Ambiguity is not silently normalized into two occurrences |
| B-08 | Use repeated surface text represented by distinct token IDs | Distinct lexical entries remain distinguishable |
| B-09 | Build two different supported word orders from the same Scenario Tile Bank | Each exact player-selected order is preserved; neither is sorted to an Accepted Answer |
| B-10 | Build an alternative particle choice allowed by the explicit Scenario slot | The chosen particle/slot is preserved; no substitution with a reference choice |
| B-11 | Omit an optional vocabulary Tile | Construction remains editable and is not rejected solely for omitting that optional Tile |
| B-12 | Compare multiple constructions that are intended by the test fixture to express the same communicative intent | The construction layer preserves each distinct construction and does not assert that only one is valid; linguistic validity remains ungraded unless independently supported by approved evidence |
| B-13 | Attempt a lexical or particle alternative not represented by the current Scenario/Tile Bank | Report unsupported input/coverage limitation; do not invent a Tile or silently claim the engine supports arbitrary alternatives |

**Interpretation rule:** B-09 through B-12 test preservation, non-normalization, optionality, and absence of a single-reference-answer gate. They do not prove Japanese correctness. Where the current fixed blueprint cannot express a proposed alternative, record a coverage gap rather than changing Schema v1 or inventing data within C2.6-A.

### C. Player construction actions and state lifecycle

| ID | Test | Expected result |
|---|---|---|
| C-01 | Start with no selected Tiles | EMPTY |
| C-02 | Select one valid Tile | New immutable session; prior session remains unchanged |
| C-03 | Select the same Tile ID twice | Duplicate selection is rejected |
| C-04 | Select an unknown Tile ID | Rejected without leaking internal identifiers into player-facing error text |
| C-05 | Remove a selected Tile | New session preserves remaining selections and order |
| C-06 | Remove an unselected Tile | Rejected without changing the session |
| C-07 | Reorder selected Tiles | New order is reflected without mutating the old session |
| C-08 | Reorder using an invalid index or unknown Tile ID | Rejected without changing the session |
| C-09 | Clear construction | Selected Tiles and stale progress are cleared |
| C-10 | Check incomplete construction | PARTIAL and missing IDs are reported; attempt remains editable |
| C-11 | Complete required token/slot presence | COMPLETE is progress only, not language correctness |
| C-12 | Continue editing after a partial check | Player can add/remove/reorder without forced restart |
| C-13 | Construct a wrong or unusual particle combination that is structurally representable | Player choice is preserved; no auto-correction or forced restart |
| C-14 | Construct a supported alternative order for the same communicative context | No forced return to the authored example order |
| C-15 | Change word order while retaining the player's selected items | Exact selected order is retained in state and reconstruction |
| C-16 | Omit an optional component allowed by the Scenario | No rejection merely because the construction differs from the example |
| C-17 | Compare two distinct supported constructions for one intent | Both remain representable; construction layer does not declare one the only valid answer |

### D. Reconstruction, occurrence identity, punctuation, and diagnostic integrity

| ID | Test | Expected result |
|---|---|---|
| D-01 | Reconstruct an empty attempt | Empty surface and is_empty are consistent |
| D-02 | Reconstruct a partial attempt | Exact selected attempt is preserved |
| D-03 | Reconstruct a deliberately unusual order | No sorting into a reference-answer order |
| D-04 | Reconstruct Challenge particle before its lexical host in selection order | Explicit host facts and warning are preserved; no host is guessed from proximity |
| D-05 | Reconstruct an orphan particle | Particle remains observable with a warning; it is not silently discarded |
| D-06 | Reconstruct punctuation | Only explicit Scenario punctuation rules are applied |
| D-07 | Move a punctuation-bearing lexical occurrence relative to other tokens | Punctuation remains attached to its explicit lexical occurrence/rule, not a guessed position |
| D-08 | Reconstruct repeated token IDs | Keep each selected lexical Tile in player order; leave an ambiguous Challenge particle at its selected position; emit an explicit ambiguous-host warning; do not attach it to the first or any other lexical occurrence; do not apply punctuation keyed only to the ambiguous Token ID |
| D-09 | Reconstruct with a mismatched Scenario ID | Operational reconstruction error; no substitute Scenario |
| D-10 | Reconstruct twice from the same immutable inputs | Deterministic result; inputs remain unchanged |
| D-11 | Inspect warnings and assignments | Tester-only local diagnostics retain raw facts; player UI receives no internal IDs or raw warnings |
| D-12 | Use different lexical Tile IDs with the same token_id, distinct intended occurrences, and a particle intended for the second occurrence | Preserve the raw selected order and facts; current Game contracts cannot establish the second occurrence host, so mark unresolved/ambiguous and fail closed. PR #21 regression behavior leaves the Challenge particle at its selected position and attaches it to neither occurrence. Never attach to the first occurrence automatically |
| D-13 | Place punctuation after a lexical occurrence that has an attached particle | Render punctuation after the particle-bearing segment and preserve the correct boundary after both lexical and particle occurrences |
| D-14 | Move a lexical occurrence with its particle and punctuation | Host and punctuation boundaries continue to reference the same occurrence after reorder |
| D-15 | Reconstruct the same construction repeatedly | Punctuation is neither duplicated nor dropped |
| D-16 | Compare equivalent Challenge and Guided constructions with punctuation after a particle | Equivalent punctuation facts and final surface are preserved across SEPARATE/ATTACHED representations |
| D-17 | Feed ambiguous repeated-token construction toward adapter capture | Adapter path is blocked before snapshot creation; no guessed host enters a seemingly valid adapter result |

**Occurrence identity hard rule:** Tile ID, Token ID, and occurrence identity are distinct concepts. A Token ID identifies a vocabulary entry, not one particular appearance in a sentence. Particle host assignment must refer to the exact lexical occurrence selected by the player. If the current GameSession/Scenario contracts cannot express that identity, the Test Lab must fail closed and document the engine limitation; C2.6-A must not disguise it as a passing test.

### E. Submit boundary, C2.5 adapter trace, and Scope Registry regression

| ID | Test | Expected result |
|---|---|---|
| E-01 | Select/remove/reorder/clear/check completion | No language-evaluation runtime call |
| E-02 | Use a separate diagnostic fixture action, if implemented | One immutable captured input; no live Submit replacement |
| E-03 | Challenge fixture mapping | TileMode.SEPARATE; only explicitly selected particle slot |
| E-04 | Guided fixture mapping | TileMode.ATTACHED; lexical source and particle choice remain explicit |
| E-05 | Malformed or mismatched source envelope | ADAPTER_INPUT_INVALID; no snapshot or language grade |
| E-06 | Structurally invalid selection facts | INVALID_STRUCTURE; all four language dimensions remain NOT_EVALUATED |
| E-07 | EMPTY or PARTIAL construction | No evidence-provider or matcher call |
| E-08 | COMPLETE/VALID with incomplete Context or Intent scope | Structural validity remains separate; four dimensions remain UNVERIFIED with the relevant scope reason |
| E-09 | TEST_ONLY_UNVERIFIED input | Production provider is bypassed; no production evidence is created |
| E-10 | Runtime or serializer failure | Operational error; no C1 fallback; original Game construction remains available |
| E-11 | Edit after a prior diagnostic result | Prior result is marked STALE/not-current and bound to its original Snapshot digest; it cannot be displayed as the current construction's result |
| E-12 | Repeated explicit diagnostic Submit | Each request is traceable to its own immutable Snapshot; no implicit evaluation on render |
| E-13 | Compare raw Game construction with captured Game-like input, AdapterTrace, and Snapshot | Preserve selected Tile order/IDs, Token IDs, explicit slot choices, raw Particle Assignments, reconstruction facts, punctuation facts, rejected dispositions, and diagnostics; no surface-text parsing or guessed host |
| E-14 | Verify the Game-to-GameLike capture envelope | Bind Scenario ID, Session Scenario ID, Tile Bank Scenario ID, Reconstruction Scenario ID, play mode, Tile Bank, selected Tiles, required token/slot IDs, and Reconstruction capture; mismatches fail before Snapshot |
| E-15 | Verify result-to-Snapshot binding | Adapter result, serialized result, RuntimeExecution, and snapshot.digest agree; is_current_for() becomes false after any construction change |
| E-16 | Force Runtime or Serializer exception after capture | Preserve the immutable raw input and current GameSession; show operational failure only; never invoke C1 fallback |
| E-17 | Duplicate token occurrence / ambiguous host at Game-to-adapter capture boundary | Preserve raw Game source facts for diagnosis and block the Game capture path before invoking the C2.5 adapter. Separately, direct malformed-fixture Adapter regression must return INVALID_STRUCTURE and emit no guessed normalized host assignment; this defensive Adapter test does not waive the Game capture gate |
| E-18 | Context complete / Intent complete with matching digests and versions | Scope is bound to the matching Scenario digests and qualified profile versions; proceed only under TEST_ONLY_UNVERIFIED |
| E-19 | Context incomplete / Intent complete | Four dimensions remain UNVERIFIED with Context-specific reason; structural validity is unchanged |
| E-20 | Context complete / Intent incomplete | Four dimensions remain UNVERIFIED with Intent-specific reason; structural validity is unchanged |
| E-21 | No Scope Registry record | Context and Intent remain NOT_DEFINED/UNVERIFIED; no fabricated scope IDs |
| E-22 | Registry record references another Scenario | No Context/Intent binding is accepted; four dimensions remain UNVERIFIED |
| E-23 | Context digest mismatch / Intent digest matches | Context is not bound; matching Intent may remain bound; overall decision remains UNVERIFIED with Context reason |
| E-24 | Context digest matches / Intent digest mismatch | Matching Context may remain bound; Intent is not bound; overall decision remains UNVERIFIED with Intent reason |
| E-25 | Both Context and Intent digests mismatch | Neither scope is bound; four dimensions remain UNVERIFIED |
| E-26 | Registry schema version or raw profile version changes | Qualified version changes; stale binding is not silently reused; the exact new record/version must be validated |
| E-27 | Scope Registry record is malformed or missing required profile identity/version | Reject malformed registry input or leave that scope unbound according to the C2.5 contract; never fabricate completeness |
| E-28 | Scope complete but bound to a different submission/Scenario context | Do not treat scope as applicable merely because a registry record exists; verify exact digest and Scenario binding |
| E-29 | Adapter receives a malformed direct fixture with duplicate Challenge or Guided Token occurrences | Construction remains INVALID_STRUCTURE; no guessed normalized Particle Host Assignment is emitted; raw selected facts and rejection dispositions remain inspectable |
| E-30 | Context digest matches while Intent digest is stale (and the complementary Context-stale / Intent-valid case) | The matching scope remains independently bound; the stale scope is NOT_DEFINED/unbound; no stale scope ID is reused; four language dimensions remain UNVERIFIED with the relevant scope reason |

**Game-to-adapter capture requirements:**

1. Capture only after an explicit tester action; never on Streamlit rerun or ordinary tile selection.
2. Preserve raw selected Tile records in player-selected order, including tile_id, token_id, kind, display_text, slot_ids, assigned_slot_ids, and exact particle_choices.
3. Preserve the raw ReconstructionResult fields and warnings without editing, normalizing, or parsing surface_text to infer assignments.
4. Preserve Scenario, Session, Tile Bank, and Reconstruction identity fields plus required/valid token and particle-slot IDs.
5. Carry occurrence identity only when it is explicit in the source construction contract. Never manufacture a host occurrence from token_id or first-match order.
6. If source GameSession cannot provide occurrence identity for a repeated token, mark the assignment unresolved and block adapter invocation. Do not downgrade the requirement to fit the existing adapter.
7. Retain the C2.5 AdapterTrace raw selected-assignment and reconstruction-assignment records, including rejection/disposition reasons. A normalized Snapshot must not erase the raw source audit trail.
8. Bind every result to its immutable Snapshot digest. Any edit creates a different current construction and makes the earlier result stale.
9. Keep this entire path labelled TEST_ONLY_UNVERIFIED; it is not live Submit and not production language evaluation.

**Scope interpretation:** Context and Intent are independently bound to their own exact Scenario digests and versioned Registry provenance. Missing, incomplete, stale, wrong-Scenario, or digest-mismatched scope must never be converted into Structural Invalidity. A complete Context does not compensate for missing Intent, and vice versa.

**PR #21 regression note:** the direct Adapter suite now covers both digest-mismatch directions. In the stale-Intent case, matching Context remains COMPLETE and bound while Intent becomes NOT_DEFINED and its stale ID is not reused. This is Adapter-level regression evidence only; it does not prove Streamlit/UI scope integration.

### F. Four-dimension and epistemic safety

| ID | Test | Expected result |
|---|---|---|
| F-01 | Render four different dimension statuses using a synthetic UI fixture | Grammar, Naturalness, Context, Meaning remain separate; fixture is clearly marked synthetic and non-authoritative |
| F-02 | Render all UNVERIFIED | UI does not label the answer wrong |
| F-03 | Render NOT_EVALUATED | UI explains construction/eligibility, not language quality |
| F-04 | No matching evidence | No default NEEDS_IMPROVEMENT |
| F-05 | Conflicting or excluded evidence | Preserve UNVERIFIED and its reason/review state |
| F-06 | Inspect result presentation | No total score, average, rank, or speed bonus |
| F-07 | Start a normal player session while synthetic UI fixture mode is disabled | No synthetic evaluation data is loaded or displayed |
| F-08 | Attempt to export or reuse a synthetic UI fixture as Scenario/evidence data | Rejected or unavailable; fixture cannot enter production Scenario or evidence paths |

### G. Streamlit UI, Challenge secrecy, Guided hints, and session state

| ID | Test | Expected result |
|---|---|---|
| G-01 | Change Scenario or mode | Fresh matching session/Tile Bank; old selections do not leak |
| G-02 | Trigger rerun after each construction action | Current immutable session state is retained exactly once |
| G-03 | Switch Challenge to Guided and back | Mode-specific Tiles are rebuilt; previous mode selections are not reinterpreted |
| G-04 | Trigger display-only rerun | No selection, reconstruction mutation, or evaluation side effect |
| G-05 | Inspect deployed Test Lab for Tester Diagnostics | No answer-bearing diagnostics panel, route, callback, or payload exists without separately approved and verified authorization |
| G-06 | Open Guided Hint 1/2/3 independently | Each available level is independently showable/hideable; opening one does not reveal another |
| G-07 | Encounter action error | Neutral, non-punitive message; no internal IDs exposed |
| G-08 | Restart/reset Test Lab session | No player profile, score, or persistent personal history is created |
| G-09 | Open Challenge from a fresh unauthenticated session/public URL | No hidden goal, hidden player-turn dialogue, Accepted Answer, or answer-derived hint is accessible |
| G-10 | Attempt to enable diagnostics through direct URL, query parameter, widget state, crafted session state, or hidden control | Access is denied or the capability is absent; client-controlled state never grants tester privilege |
| G-11 | Inspect Player View projection, rendered output, and browser-visible data | No answer-bearing fields or diagnostic payload are sent before explicit Submit |
| G-12 | Toggle Hint 1, Hint 2, and Hint 3 separately in Guided | Each toggle is independent and can be hidden without changing the others |
| G-13 | Scenario lacks one or more explicit hint payloads | Missing levels are not shown; no inferred or generated replacement content |
| G-14 | Hint 3 references an unverified/unapproved answer | It is not shown as an approved example |
| G-15 | Open Challenge after Guided hints were viewed in the same browser session | No Guided hint content or answer-bearing data leaks into Challenge |
| G-16 | Trigger an operational error during construction/diagnostic capture | Current immutable construction remains available; previous result is stale or absent, not silently reused |
| G-17 | Verify Challenge context projection | Only the intended visible context/dialogue is shown; hidden player-turn/example lines and goal/answer data are excluded |
| G-18 | Verify local-only tester diagnostics | Diagnostics are absent from the deployed artifact and cannot be enabled by a public user-controlled switch |

### H. Repository, deployment, and privacy safeguards

| ID | Test | Expected result |
|---|---|---|
| H-01 | Run Test Lab from clean checkout | Scenario data loads from tracked repository paths |
| H-02 | Inspect required files | No jitendex.db or oversized personal/local database is required |
| H-03 | Inspect entry-point diff | New construction_test_app.py only; app.py, prototype_app.py, prototype_app_v2.py unchanged |
| H-04 | Inspect runtime writes | No user/player data or persistent score is written to repository |
| H-05 | Inspect dependency changes | Any new dependency is justified and synchronized with workflow/manifest |
| H-06 | Prepare deployment configuration | Repository, approved test branch, and construction_test_app.py are recorded; preparation does not publish |
| H-07 | Verify deployed revision after separate authorization | Build/revision is tied to exact Git commit and approved test branch |
| H-08 | Verify secrets/configuration | No secret unless a separately approved authenticated feature truly requires it; never commit secrets |
| H-09 | Open deployed Test Lab from a fresh browser/session and public URL | No Tester Diagnostics or answer-bearing content is accessible without verified authorization |
| H-10 | Inspect deployment artifact and app routes | No local diagnostic switch, hidden route, query-parameter bypass, or answer-bearing diagnostic data is included in the public deployment |
| H-11 | Verify deployment authorization record | B2 preparation and B3 publication have separate explicit approvals; B1 approval alone cannot publish |

## 6. Manual user-acceptance testing

The user and assistant conduct UAT only after local B1 is approved and implemented. Public deployment is not a prerequisite for local UAT. If remote testing is desired, it occurs only after separate B2 and B3 authorization. Automated tests do not replace this stage.

### 6.1 Test session procedure

For each manual case:

1. Record test ID, Scenario ID, selected mode, branch, and commit SHA.
2. Record the exact player action sequence.
3. Record expected behavior and observed behavior.
4. Capture a screenshot or concise reproduction note when useful. Do not capture hidden answer data in a player-facing/public report.
5. Classify the issue and assign a reproducible case ID.
6. Keep Software/Structural, Scenario/Content, Evaluation/Evidence, and Linguistic Review issues in separate categories.
7. Fix only within separately approved scope, add a regression test, and rerun affected focused tests.
8. Re-run the paired Challenge/Guided case when a change could affect mode parity.
9. Re-run the full repository suite before acceptance.

### 6.2 Initial manual test set

| Manual ID | Scenario | Mode | What the user verifies |
|---|---|---|---|
| UAT-01 | Self-introduction | Challenge | Goal and example answer are not revealed; player infers context and builds with separate particles |
| UAT-02 | Self-introduction | Guided | Hint levels, when available, are independent; attached Tiles are understandable and optional |
| UAT-03 | Going somewhere | Challenge | Player can choose destination particle explicitly; no auto-selection |
| UAT-04 | Going somewhere | Guided | Attached presentation such as 学校に is clear; only available authored hints appear |
| UAT-05 | Activity location | Both | Equivalent supported constructions preserve host, particle, order, and punctuation across modes |
| UAT-06 | Friend/activity or object/action | Challenge | Wrong/alternative construction remains editable; no forced restart or canonical reordering |
| UAT-07 | Yesterday/events | Guided | Hints support practice without blocking repeated attempts; unapproved examples remain hidden |
| UAT-08 | Any Scenario | Both | Remove, reorder, clear, and continue-after-check behave predictably |
| UAT-09 | Any Scenario | Both | Reconstruction preview matches exact selected attempt and explicit punctuation rules |
| UAT-10 | Any Scenario | Challenge | No hidden goal/answer appears in Player View; no public Tester Diagnostics |
| UAT-11 | Scenario with optional vocabulary | Both | Optional components can be omitted without forcing the example construction |
| UAT-12 | Scenario with multiple supported arrangements | Both | Different selected orders remain distinct and are not normalized to one answer |
| UAT-13 | Repeated-token diagnostic fixture | Both/test-only | Ambiguous host is rejected/unresolved; no first-occurrence fallback is presented as correct |
| UAT-14 | Any Scenario | Guided | Hint 1, 2, and 3 can be opened/hidden independently; unavailable levels remain absent |
| UAT-15 | Any Scenario | Both | A previous result becomes stale after one Tile is edited; no old result is shown as current |

Exact Scenario IDs must be taken from the tracked Scenario dataset at implementation time. Do not invent or hard-code IDs in the test instructions. If no current Scenario exercises a case, use an isolated synthetic fixture only for software behavior and label it as such.

### 6.3 Issue classification and severity

| Category | Example | What it means |
|---|---|---|
| Software / Structural | Particle attached to wrong host; token lost after reorder; Tile mapping invalid | Program or construction-contract defect, not proof of Japanese error |
| Scenario / Content Quality | Context is unclear; a required/optional designation does not match the intended task | Scenario authoring/design issue, not automatically a language grade |
| Evaluation / Evidence | No approved evidence; result is UNVERIFIED; stale or conflicting evidence | Evidence/policy state, not a software claim that the sentence is wrong |
| Linguistic Review | Qualified reviewer finds a sentence unnatural or incorrect | Separate linguistic finding with reviewer provenance; never inferred from a software test |

| Severity | Definition | Acceptance treatment |
|---|---|---|
| P0 — Critical | Challenge answer/goal leak; diagnostics exposed without authorization; silent player-choice rewrite; production evidence or protected Submit path accidentally invoked; secret/player data exposure | Stop testing/deployment; block acceptance |
| P1 — Major | Incorrect/ambiguous particle host treated as resolved; mode parity failure; lost attempt; wrong state transition; reconstruction corruption; false language grade | Block acceptance until fixed and regression-tested |
| P2 — Moderate | Misleading progress/hint presentation, inaccessible control, confusing but non-destructive diagnostic, recoverable UI-state issue | Fix or explicitly defer with user approval and documented limitation |
| P3 — Minor | Cosmetic layout, wording, spacing, non-blocking visual inconsistency | May defer with tracked note |

A software test failure is not evidence that the Japanese sentence is linguistically wrong. Keep software defects, Scenario/content defects, evidence decisions, and linguistic review outcomes in separate issue records. Never promote a software test result into linguistic evidence.

## 7. Test evidence and acceptance record

For each validation run, preserve:
- exact source commit SHA and PR merge ref where applicable;
- focused test command, result, and count;
- full repository test command, result, and count;
- Python and relevant package versions;
- GitHub Actions run IDs and artifact IDs;
- local Test Lab execution record;
- deployment URL, selected branch, and deployed commit SHA only after B3 deployment is separately authorized;
- manual UAT case IDs, outcomes, issue IDs, and accepted limitations;
- evidence that public deployment contains no answer-bearing diagnostics;
- evidence that repeated-token ambiguity is blocked rather than treated as a valid host assignment.

Do not claim tests passed without actual CI output. Do not treat a local manual run as a full-suite result. Preserve a durable phase acceptance record in the repository, following the C2.5 convention.

## 8. Streamlit deployment strategy — B2 preparation and B3 publication only

The preferred first deployment is a dedicated test branch and entry point, not the default production application.

**B1 approval does not authorize deployment.** B2 preparation and B3 publication require separate explicit approvals.

Proposed configuration, subject to B2 review:
- Repository: hinoki-jp/fixed1
- Branch: phase-c2-6-streamlit-test-lab (or another branch recorded at implementation time)
- Main file: construction_test_app.py
- Data: tracked data/game_scenarios/n5_scenarios.json
- Runtime: existing repository Python/Streamlit dependency strategy; review dependency changes before deployment
- Persistence: none for player profiles, scores, or personal history
- Secrets: none expected for the initial player-facing harness
- Diagnostics: answer-bearing Tester Diagnostics omitted from public deployment unless a separate, real authentication/authorization design is approved and verified

Before B2 is considered ready, verify repository access/authorization in Streamlit Community Cloud and confirm exact repository, branch, and main file. Do not assume repository visibility or permissions. Never deploy the test branch as the production app.py application. Do not use a local ZIP as the deployed data source.

B2 may prepare and review configuration but must not publish. B3 may publish only after explicit approval naming the repository, branch, and entry point. A test deployment is not a production release. Keep it isolated, label it clearly as a test environment, and record the deployed commit SHA.

## 9. Implementation sequence after separate approvals

This sequence defines work boundaries; it does not authorize any step by itself.

### C2.6-B1 — Local Test Lab implementation

1. **B1.1 — Test harness skeleton:** add construction_test_app.py; load real Scenario data; initialize real repository/composer/builder/flow; no evaluation integration.
2. **B1.2 — Construction controls:** connect only supported immutable actions; validate session-state lifecycle.
3. **B1.3 — Mode-specific presentation:** implement Challenge Player View secrecy and Guided authored hints; verify distinct tile representations.
4. **B1.4 — Safe reconstruction preview:** show exact player attempt; fail closed for ambiguous occurrence/host mappings.
5. **B1.5 — Local tester diagnostics:** if required, keep answer-bearing diagnostics in a separate local-only process/configuration excluded from deployment.
6. **B1.6 — Test-only adapter fixture view:** only if needed, capture immutable Game-like facts for C2.5; preserve raw audit trail; block ambiguous host inputs; keep TEST_ONLY_UNVERIFIED; no C1 fallback or live Submit wiring.
7. **B1.7 — Automated and local manual test pass:** run the approved matrix and review local results with the user.

### C2.6-B2 — Deployment preparation (separate approval)

8. Verify Streamlit repository authorization, selected branch, entry point, dependency consistency, privacy settings, and public Player View data projection.
9. Verify the deployed artifact will exclude local-only diagnostics and answer-bearing payloads.
10. Produce a deployment-readiness record. Do not publish.

### C2.6-B3 — Deployment execution (separate approval)

11. Deploy only the approved repository/branch/entry point.
12. Verify a fresh unauthenticated session cannot access diagnostics or hidden Challenge content.
13. Record deployment URL and exact deployed commit SHA.

### C2.6-C — Manual UAT and acceptance

14. Conduct user-led Challenge and Guided UAT.
15. Fix approved-scope defects and add regression tests.
16. Rerun focused and full repository tests; prepare the acceptance record for explicit user review.

No step proceeds automatically if it exceeds its separately approved scope.

## 10. Explicit exclusions and protected boundaries

C2.6-A and the proposed C2.6-B Test Lab do not authorize:
- changing app.py, prototype_app.py, or prototype_app_v2.py;
- changing Sentence Engine, SentenceData, Scenario Schema v1, Scenario data, or the existing 17 Grammar IDs;
- using GiNZA Bunsetsu Chunks as Game Tile boundaries;
- changing C1 contracts, Hybrid v1, S5.0–S5.3 contract schemas, C2.5 trust policy, or production evidence policy; the narrowly scoped defensive implementation changes validated on PR #21 are referenced as regression evidence only and are not imported into this documentation branch;
- wiring C2.5 into live GamePlayFlow.submit() or replacing the C1 Submit path;
- creating a second simultaneous grading path in the live game;
- adding AI/API language evaluation, Dictionary/Vocabulary Engine work, login/player data, persistent scores, multiplayer, or player-history storage;
- promoting S4 Pilot or synthetic fixtures to production evidence;
- enabling a production Evidence Provider or changing the empty production allowlist;
- changing the game into a single-reference-answer exact-order quiz;
- adding speed scoring, lives, penalties, forced restarts, or automatic correction;
- adding arbitrary lexical alternatives or changing blueprint requirements without a separate Scenario/Game contract review;
- adding public answer-bearing diagnostics without a separate security design and authorization;
- migrating from Streamlit to React, FastAPI, Phaser, or another application architecture;
- deploying without separate B2/B3 approvals;
- merging PR #16–#21 or any other pull request.

Any such work requires a separate design decision and explicit authorization.

## 11. C2.6-A exit criteria — revised review checklist

**Checklist interpretation:** checked items below mean the design requirement is explicitly specified in this document. They do not mean that the corresponding runtime feature, UI, deployment artifact, or privacy test has been implemented or passed. In particular, the P0 Challenge Secrecy runtime checks remain open as stated in §4.3.

C2.6-A is ready for user re-review only when every item below is explicitly addressed in the document:

- [x] Challenge remains the primary mode; Guided remains supplemental.
- [x] The design requires an allowlisted Challenge Player View and prohibits public answer-bearing diagnostics by default.
- [x] The design prohibits granting Tester Diagnostics access through a public URL, query parameter, widget, or client-side state; runtime enforcement remains untested.
- [x] Repeated Token ID / Particle Host ambiguity is fail-closed; no first-occurrence fallback is accepted as valid.
- [x] Occurrence identity is distinguished from Token ID and Tile ID; current engine limitations are disclosed.
- [x] Multiple supported constructions, word orders, optional components, and alternatives are tested for preservation without asserting linguistic correctness.
- [x] Guided Hint 1/2/3, independent visibility, missing payloads, and approved-only Hint 3 are specified without changing Schema v1.
- [x] Context and Intent Scope Registry regression cases are independently enumerated, including digest, version, missing, incomplete, and wrong-Scenario cases.
- [x] Raw Game construction to GameLike input to AdapterTrace to Snapshot audit trail is specified; no surface parsing or guessed host.
- [x] Adapter result is bound to Snapshot digest; edits make previous results STALE.
- [x] Runtime/serializer failure preserves the immutable Game construction and never falls back to C1.
- [x] Punctuation boundaries include particle occurrences, reorder, repeated reconstruction, and Challenge/Guided parity.
- [x] Synthetic UI evaluation fixtures are isolated and visibly non-authoritative.
- [x] Game Tiles are explicitly not GiNZA Bunsetsu Chunks.
- [x] B1 local implementation, B2 deployment preparation, B3 deployment, and C UAT/acceptance have separate gates.
- [x] Software, Scenario/content, Evaluation/evidence, and Linguistic Review issues are separated.
- [x] Protected files, contracts, datasets, production allowlist, and non-authorizations remain explicit.
- [x] PR #21 regression evidence, exact CI references, current limitations, and the separate/unmerged source-baseline dependency are recorded without claiming those code changes are already in this branch.
- [x] P0 Challenge Secrecy is separated into design-specification closure and still-pending B1/B2/B3 runtime verification.
- [x] This revision changes documentation only and does not claim tests were run.

## 12. Next authorization gate

This revision is submitted for **C2.6-A re-review only**. It is not an acceptance declaration and does not authorize C2.6-B1.

After the user confirms that all review findings are closed, the user may separately authorize **C2.6-B1 — Local Streamlit Test Lab implementation**. B2 deployment preparation, B3 actual publication, and C2.6-C UAT/acceptance each remain separate gates.

Until the relevant separate approval:
- this PR remains documentation-only;
- no Streamlit app is created or deployed;
- no implementation work starts;
- no PR is merged.

**Current review posture:** Revision 3 is submitted for C2.6-A re-review only. PR #21 regression evidence improves the design/test baseline but does not close P0 runtime security, does not establish unrestricted multiple-valid-construction support, does not add Guided Hint payloads, and does not authorize B1.
