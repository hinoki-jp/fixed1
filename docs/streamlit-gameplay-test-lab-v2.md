# Streamlit Gameplay Test Lab — Real-time Prototype

## Deployment target and working agreement

- Ongoing Test Lab branch: `streamlit-gameplay-realtime-v3`
- Main file: `gameplay_test_app.py`
- Ongoing Draft PR: [#30](https://github.com/hinoki-jp/fixed1/pull/30)
- Runtime: Python 3.14.6
- Framework: native Streamlit widgets, Session State, and timed fragments
- Continue all Test Lab iterations on the same branch and PR. Do not create a new branch for each iteration.
- Streamlit Community Cloud should update the existing app from this branch when commits are pushed, provided the app remains configured to this branch and main file.
- Do not change `app.py`, deployment target, branch, or main file without explicit authorization.

## Binding gameplay rules

Read [World / Token Gameplay — Canonical Rules and Change-Control Record](world-token-gameplay-invariants.md) before every change to World, Player, Token, Encounter, spawning, or this UI.

- Tokens must move autonomously, but must not chase, follow, home in on, or deliberately move toward the Player. Q31=B confirms unequal probabilities among Up/Down/Left/Right; the initial 5×5 cadence is one Cell every 2 seconds. Exact percentages/profile ownership remain open; see [Token Autonomous Movement — Weighted Direction Design](token-autonomous-movement-design.md).
- The Player must move to the vocabulary Token.
- Collection occurs only when the Player enters the exact Token Cell.
- Tokens do not block Player movement.
- The Player moves in four cardinal directions only.
- At spawn time, the eight Cells surrounding the Player are excluded, as is the Player's own Cell.
- This eight-cell exclusion applies to spawn placement. An existing Token may become adjacent as the Player approaches it; do not move or reject that Token, and do not block the Player's final collection step.
- No safe spawn position means the spawn remains pending; never force an unsafe placement.
- The prototype supports one active Token and at most one pending spawn.

## Real-time behavior

- One Token spawns immediately when a new game starts.
- The board refreshes automatically. The gameplay adapter advances one logical lifecycle step per elapsed wall-clock second.
- Lifecycle updates control Spawn Interval, Token Lifetime, expiry, and pending replacement. Token autonomous movement is a separate runtime responsibility and is not currently implemented in this Test Lab.
- Spawn Interval and Token Lifetime are displayed in seconds. The adapter maps one engine tick to one elapsed second; the engine's internal tick-based contract remains unchanged.
- Initial Token Lifetime is 30 seconds and initial Spawn Interval is 5 seconds. These are Test Lab fixture values, not approved production balance values.
- The current Top/Bottom opposite spawn pair is provisional and is not a final product decision.
- The current player start Cell is the center of the 5×5 Test Lab board.

## Settings

The sidebar exposes:
- Scenario
- Spawn Interval (seconds)
- Token Lifetime (seconds)

Placement retry limits and internal tick terminology are hidden from the player-facing interface. Changing Scenario or either timing setting starts a fresh run.

## Visual behavior

- Player and Token cells use distinct high-contrast button styles.
- Disabled board cells retain full visual opacity.
- The board and status layout are compact and show Encounter timers and Inventory.

## Export and persistence

- JSON export records player-visible actions and state snapshots.
- It excludes hidden intent, accepted answers, and evaluation evidence.
- Logs remain in Streamlit Session State and are not durable across browser sessions or server restarts.

## Deliberate exclusions

- No changes to `app.py`.
- No merge into `main`.
- No Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, or Dictionary Engine changes.
- No login, database, cross-session persistence, telemetry, or persistent score.
- No obstacle model or claim that Q27 restricted-terrain safety is fully implemented.
- Current known gap: autonomous non-pursuit Token movement is required but not yet implemented; do not describe stationary Tokens as the intended design. This remains a World/Token gameplay test prototype, not the complete Challenge/Guided sentence-construction game.

## Token autonomous movement — clarified 2026-12-01

- At each movement event, choose a random cardinal direction: Up, Down, Left, or Right.
- Each movement event moves the Token by one Cell. Token movement is independent of Player position, direction, and input; no chasing, homing, following, attraction, or pathfinding.
- Initial default cadence: **one Cell every 2 seconds** (0.5 Cell/second), half the previous prototype rate of one Cell per second. This is a provisional 5×5 Test Lab default, not a final value for a larger world.
- Current Test Lab remains a bounded 5×5 discrete grid. A future 2D/3D open-world movement model is a separate system and must not be conflated with Cell-based movement.
- Player and Token have separate movement updates. Player walks to collect; collection still requires entering the exact Token Cell.
- World-exit behavior remains the separate Q5 rule: if a Token's selected destination is outside the bounded World, it despawns and a Scenario-supplied replacement is scheduled. Player movement beyond the World edge is rejected; the Player remains at the boundary.
- **Q29=B (corrected 2026-12-02):** if a Token's selected destination is the Player's exact Cell, block that Token movement event and keep the Token in its previous Cell. It does not despawn, get collected, enter Inventory, or request a replacement. Its Lifetime continues normally.
- **Q30=C:** Scenario/Encounter controls replacement timing while respecting current game/Player status. In the current fixed-sentence stage, replacement material comes from the sentence already supplied by the game and follows the existing age/lifecycle rules. Do not generate arbitrary vocabulary.
- The supplied fixed sentence is intended to work with the planned intent/context processing path; that integration is not implemented yet. Future Scenario design represents an in-game situation with context/context-based information, and future Token material must consider Player intent together with Scenario context. This is further study/design work, not current functionality.
- **Q31 is not confirmed:** the previous assistant interpretation of B as Scenario/Difficulty-weighted direction probabilities is withdrawn. “Weight” meant probability per cardinal direction, not movement speed, but the user has not approved that interpretation. Do not implement weighted direction selection until clarified.
- **Implementation status:** specification clarified; runtime autonomous movement is still not implemented.
## Mandatory change-audit rule — added 2026-12-01

Every code, test, documentation, configuration, data, or workflow addition/deletion/modification must be recorded during the same work cycle. The record must include exact file paths, operation type, before/after behavior, technical implementation details (interfaces, functions, state/data flow, timing and validation where relevant), dependencies/boundaries, reason, regression risks, tests actually run and results, and unresolved items. Deletions must include dependency/reference checks. Re-fetch or inspect the resulting diff after each change. Documentation-only updates must not be reported as runtime implementation.
## Recovered Token boundary rule and technical separation — 2026-12-02

### Historical decision (Q5, 2026-11-30)
- The user's direct answer was: **“C. หายไป แต่มี Token ทดแทนตาม Scenario”** when a Token leaves/falls out of the World.
- Therefore, when autonomous movement selects a destination outside the bounded 5×5 World, the current Token disappears/despawns. It does not bounce, wrap, reverse, or reroll to remain active. A replacement Token is supplied according to the Scenario.
- Q5 does not define exact replacement timing. Do not assume immediate respawn; use the Encounter/Scenario lifecycle contract.
- Q28 was a duplicate question and is withdrawn. Do not ask it again.

### Technical movement contract
- Token direction is independently randomized among Up/Down/Left/Right; one logical movement event changes one Cell.
- Initial default cadence: one Cell per 2.0 seconds (0.5 Cell/second), specific to the current 5×5 Test Lab.
- Q2=C: render continuous/interpolated movement while keeping logical position, collision, collection, and World validity Cell-based.
- Token movement, Spawn Interval, and Token Lifetime are separate update clocks. Do not merge their counters or make Token movement depend on Player input.
- World Core owns valid Cells and Token removal; Token Motion owns direction/destination/boundary outcome; Lifecycle owns expiry, pending spawn, and Scenario-supplied replacement; Streamlit adapter owns wall-clock accumulation and visual interpolation.
- Q29=B: a Token that selects the Player's exact Cell has that movement event blocked and remains in its previous Cell; no despawn, collection, or replacement request occurs.

### Current implementation status
- This section records recovered design requirements only. It does not claim autonomous Token movement or World-exit replacement is implemented in the Test Lab.
- The current v3 runtime still has no autonomous Token-motion engine; the previous pursuit implementation remains rejected.

### Change audit — 2026-12-02
- Modified `docs/streamlit-gameplay-test-lab-v2.md`: added exact Q5 source answer, clarified World-exit despawn/replacement semantics, recorded Q28 withdrawal, and separated movement/spawn/lifetime responsibilities.
- No runtime code, tests, configuration, dependencies, workflows, `app.py`, branch, or PR base changed.
- No tests run; documentation-only change.

## Historical Q29–Q31 record — 2026-12-02 (superseded where noted)

- The previous assistant update incorrectly recorded Q29=C and interpreted Q31=B as Scenario/Difficulty-weighted direction probabilities. The user's correction supersedes Q29=C; the Q31 interpretation is withdrawn pending clarification.
- **Current Q29=B:** block the Token movement event if its destination is the Player's exact Cell; keep Token in its previous Cell, active and aging normally. No despawn, collection, or replacement request.
- **Q30=C:** Scenario/Encounter controls replacement timing. Current fixed-sentence stage selects replacement material from the sentence already supplied by the game, following age/lifecycle rules and current Player/game status.
- Future Scenario direction: in-game situation + context/context-based information; future Token material must consider Player intent together with Scenario context. This is not implemented and needs further study.
- **Q31:** not confirmed. Do not implement weighted direction probabilities. In the prior question, “weight” meant the probability assigned to each cardinal direction, not movement speed; this explanation must be clarified with the user before deciding.
- Q5 World-exit behavior remains separate; Player cannot move beyond the World edge and remains at the boundary.
- Four cardinal directions, one Cell per movement event, autonomous non-pursuit movement, 2.0-second initial cadence, and Q2's Cell-authoritative/interpolated-presentation model remain unchanged.

### Change audit — 2026-12-02 correction

- Modified `docs/streamlit-gameplay-test-lab-v2.md`: replaced the incorrect Q29=C despawn behavior with Q29=B blocked movement; recorded Q30's current fixed-sentence replacement source and future context/Player-intent Scenario direction; withdrew the weighted-direction interpretation of Q31.
- No runtime code, tests, Scenario schema, data, dependencies, `app.py`, branch, deployment target, or PR base changed.
- Technical effect documented: candidate Token destination equals Player Cell → reject that movement event and retain Token's current Cell and Lifetime; no despawn/replacement/collection. Lifetime-based removal and Scenario-supplied replacement remain separate.
- Validation: re-fetch both documents and verify corrected Q29, Q30 source boundary, Q31 clarification, and removal of stale current-rule claims. No Python tests run; documentation-only.
- Remaining design work: replacement selection against current fixed-sentence material and game/Player status; future Scenario context + Player intent integration; Q31 clarification.



## Q31 confirmed — unequal direction probabilities and design status — 2026-12-02

**Supersedes:** earlier text in this document that described direction selection as unspecified or merely uniform/random without a probability profile. The historical records remain for provenance; this section is current.

- **Q31=B:** the Token does not have to choose Up, Down, Left, and Right with equal 25% probabilities. The probability of choosing each direction may differ.
- “Probability” here means the chance that a direction is selected for one movement event. It does not change the 2-second movement cadence, one-Cell distance, or autonomous/non-pursuit rule.
- Exact percentages and the factor that owns/changes the profile (fixed Encounter, Scenario, Difficulty, etc.) are not yet decided. Do not hard-code example values or infer Scenario/Difficulty weighting from Q31 alone.
- Initial 5×5 Test Lab profile: choose a preferred axis once per Encounter using the seeded RNG. The two directions on that axis are 30% each; the perpendicular pair are 20% each. Thus vertical profile = Up 30%, Down 30%, Left 20%, Right 20%; horizontal profile = Up 20%, Down 20%, Left 30%, Right 30%. Keep it fixed for the Encounter; all four directions remain possible and opposite directions are balanced.
- This is a bounded Test Lab experiment, not production balance for larger Worlds. Do not change profile mid-Encounter, tie it to Scenario/Difficulty, add UI sliders, or alter probabilities based on Player position or World boundaries.
- Record preferred axis/seed, direction counts, in-bounds moves, Q29 blocks, Q5 exits by direction/prior Cell, walk-over collections, and active duration for later balance review.
- - The detailed technical proposal is in [Token Autonomous Movement — Weighted Direction Design](token-autonomous-movement-design.md).
- Selection order: select one direction from the complete configured distribution first; then apply Q5 (outside World → despawn/replacement handling) or Q29 (Player Cell → block this movement event, retain Token and Lifetime), otherwise move one Cell. Do not filter blocked/out-of-bounds directions before selection and renormalize.
- Proposed configuration is a separate movement profile, not an extension of the existing Spawn/Lifetime `EncounterConfig`. Exact data representation and validation are described in the design document.
- **Runtime status remains unchanged:** `world_core.py` still has stationary Token behavior; `token_lifecycle.py` still has no autonomous movement event; `gameplay_test_app.py` has no Token movement loop. This is design/documentation, not implementation.
- Q5, Q29, Q30, the 2-second initial cadence, Q2 interpolation model, one-active-Token/one-pending-spawn limits, and all architecture boundaries remain in force.

### Change audit — Q31 confirmation, 2026-12-02

- Added `docs/token-autonomous-movement-design.md`: detailed design proposal for unequal direction probabilities, explicit profile validation, injected RNG, event ordering, World outcomes, timing, interpolation, responsibilities, tests, and unresolved balance decisions.
- Modified `docs/world-token-gameplay-invariants.md`: Section 18 records Q31=B as the current binding decision and supersedes the former “not confirmed” text in Section 17.3.
- Modified `docs/streamlit-gameplay-test-lab-v2.md`: added this Q31 decision and links the detailed design.
- No runtime code, tests, Scenario Schema, data, dependencies, `app.py`, deployment configuration, branch, main file, or PR base changed.
- No Python tests run; documentation-only.
- Remaining: select actual percentages and profile ownership/variation policy; then implement in staged, test-backed changes.


### Initial 5×5 movement profile scope — 2026-12-02

- This section aligns the Test Lab with the initial profile in the detailed design and canonical Section 19.
- The preferred axis is chosen once per Encounter with injected seeded randomness; the two directions on that axis have 30% each and the perpendicular directions have 20% each.
- Profile remains immutable during the Encounter. Q5/Q29 outcomes are applied after direction selection; no boundary/Player-aware filtering or renormalization.
- The profile is experimental for the current 5×5 Test Lab only. No runtime behavior has changed in this documentation update.
- Change audit: modified `docs/streamlit-gameplay-test-lab-v2.md` to add the initial profile, scope limits, and evidence to collect. No code/tests/UI/schema/dependencies changed; no Python tests run.


## Character Token Foundation — new architecture boundary — 2026-12-02

**Current binding status; supersedes contradictory historical wording above where applicable.**

A separate Character Token & Composition architecture has been approved for design/planning. Full documents:
- [Character Token & Composition Architecture Specification v1](character-token-composition-architecture-v1.md)
- [คำอธิบายสถาปัตยกรรมภาษาไทย](character-token-composition-architecture-notes-th.md)

This approval does **not** change the current Test Lab runtime:
- The current World Core still stores WordToken objects directly in WorldState and creates InventoryEntry records on exact-cell Player walk-over.
- Current Tokens are stationary in runtime; autonomous movement remains a separately documented requirement and is not implemented.
- Character Token, Character Definition, Character Instance, Character Occurrence, and World Pickup Entity are future distinct concepts. They must not be conflated with the existing WordToken class.
- The future design separates World Pickup Entity lifecycle from the Character Instance yielded on collection. It must be introduced through a new adapter/migration after compatibility review, not by silently changing World Core in this architecture-only step.
- The future Character Composition Workspace is separate from the World. Word-first and Sentence-first use one shared Composition Output Contract and one Construction integration boundary.
- Scenario-specific Required / Alternative / Decoy source classification is gameplay metadata, not language correctness or evaluation evidence.
- Punctuation is a separate Character Token category; ー remains a long-vowel mark, not punctuation.
- Unicode EGC segmentation, package/version, normalization comparison policy, and wire serialization must be specified and tested before runtime implementation.

**Q31 / initial movement profile correction:** the initial 5×5 profile is defined in Section 19 of the canonical invariants and the detailed movement design: choose a preferred axis once per Encounter using seeded RNG; preferred-axis directions 30% each and perpendicular directions 20% each. This supersedes earlier historical lines in this document that say percentages are undecided or Q31 is unconfirmed. Historical entries are retained only for provenance.

**Change audit — 2026-12-02**
- Modified this file by appending the current Character Token architecture boundary and explicit supersession of stale Q31 wording.
- No runtime code, tests, Scenario Schema, SentenceData, Construction, C1/S5, dependencies, app.py, deployment, branch, or PR base changed.
- No Python tests run; documentation-only.
- Remaining: CT-0 compatibility matrix; CT-1 Unicode and data contracts; later isolated implementation and tests.


## Current runtime implementation and telemetry — 2026-12-02

This section supersedes earlier historical statements in this document that described autonomous Token movement as unimplemented. Those earlier entries remain as provenance for the design stages.

### Implemented runtime

- `src/game/autonomous_token_motion.py` implements the approved 5×5 Test Lab movement profile: a seeded preferred axis is selected once per Encounter; preferred-axis directions use 30% each and perpendicular directions use 20% each.
- Direction selection uses injected `random.Random` and occurs before Q5/Q29 outcome checks. The engine returns typed outcomes: `WAITING`, `NO_ACTIVE_TOKEN`, `MOVED`, `BLOCKED_BY_PLAYER`, and `EXITED_WORLD`.
- Q29=B is implemented as a blocked movement event that retains the Token's previous Cell and Lifetime. Q5 remains a separate World-exit despawn that sets the lifecycle replacement request.
- `gameplay_test_app.py` advances lifecycle and movement on separate engine calls from an elapsed-wall-clock accumulator. Player collection remains exact-Cell walk-over.
- The current presentation is still Cell-snapped. Continuous visual interpolation is not implemented yet; it must remain presentation-only and must not alter logical Cell state, collision, collection, or World validity.

### Encounter telemetry

- Added `src/game/motion_telemetry.py` as a pure, read-only event-log aggregator.
- `gameplay_test_app.py` records stable Token IDs for active/spawned/expired/collected Tokens and supplies terminal active-duration metadata where lifecycle transitions clear the active Token.
- The Test Lab displays and exports preferred axis, direction selection counts (including Q29/Q5 outcomes), successful in-bounds moves, Q29 blocks, Q5 exits with direction/prior Cell, Player walk-over collections, and per-Token active duration/movement-event count.
- Telemetry is derived from the player-visible gameplay event log only. It does not expose hidden intent or evaluation evidence and does not modify World, Lifecycle, Scenario, or Language Evaluation state.

### Validation and change audit

- Baseline before this telemetry change: PR #30 head `19724d890151aa3803fe7afe09967db7f0f4fb9c`; Full Repository Test Suite run `46836503345` completed successfully with **507 tests passed**. This is baseline evidence, not validation of the telemetry commits.
- Added `src/game/motion_telemetry.py`: pure deterministic aggregation and strict input checks.
- Added `tests/test_character_autonomous_token_telemetry.py`: synthetic coverage for MOVED, Q29 block, Q5 exit, collection, expiry, empty logs, and malformed input.
- Modified `gameplay_test_app.py`: include Token IDs in snapshots/events, record terminal duration metadata, show telemetry metrics, and add the telemetry summary to JSON export.
- No changes to `app.py`, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5 contracts, Dictionary Engine, Player Data, deployment target, or PR base.
- New telemetry commits require focused and full CI validation before being treated as complete. Continuous visual interpolation remains the next movement-presentation task.


## Continuous Token movement presentation — 2026-12-02

The previous Cell-snapped presentation has been replaced in the Test Lab with a dedicated animated board.

- Added `src/game/token_motion_presentation.py` to derive a presentation frame from the latest movement event. It is read-only and matches stable Token IDs before animating.
- The board uses browser `requestAnimationFrame` to interpolate from the event's prior Cell to its destination Cell over 450 ms with smoothstep easing. The movement engine still advances one logical Cell every 2 seconds.
- A stable UTC event timestamp is used to calculate animation phase on every 250 ms fragment refresh, preventing each refresh from restarting the animation.
- Q29 blocked moves remain stationary. Q5 exits animate beyond the World boundary and fade; no logical World state is changed by the animation.
- Expired, collected, or replaced Token IDs suppress stale movement frames. Player collection continues to use exact logical Cell equality.
- The board is now a visual surface with Up/Down/Left/Right Player controls; these controls call the existing World movement function.

Focused tests: `tests/gameplay/test_token_motion_presentation.py` (9 tests).

Validation on commit `328c82012c0ac9db930def60f58ff0d24d14de78`:
- Full Repository: 511 passed — [run 46839163991](https://github.com/hinoki-jp/fixed1/actions/runs/46839163991).
- Character Token Foundation: 153 passed — [run 46839164053](https://github.com/hinoki-jp/fixed1/actions/runs/46839164053).
- Gameplay Test Lab: 30 passed, application compile passed — [run 46839164022](https://github.com/hinoki-jp/fixed1/actions/runs/46839164022).

Automated validation is complete. Manual verification of the deployed Streamlit rendering remains outstanding and is not inferred from CI.
