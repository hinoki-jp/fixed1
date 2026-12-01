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

- Tokens must move autonomously, but must not chase, follow, home in on, or deliberately move toward the Player. The exact approved autonomous route and cadence must be recovered from the original Q&A before implementation.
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
- World-exit behavior is confirmed by Q5: the Token despawns when its selected destination is outside the World, and Scenario/Encounter supplies a replacement.
- If the selected destination is the Player's exact Cell (Q29=C), the Token despawns rather than being collected; Scenario/Encounter supplies a replacement. Player receives no Inventory item for this event.
- Replacement timing is controlled by Scenario/Encounter (Q30=C), not by a universal immediate-respawn or fixed-Spawn-Interval rule.
- Direction selection uses Scenario/Difficulty-weighted probabilities (Q31=B). Uniform 25% probabilities (A) are recorded as the previous/current-level baseline, superseded by B as the chosen design direction. Numeric weights and validation/fallback rules remain to be designed.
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
- Q29 is now decided: a Token that selects the Player's exact Cell despawns and triggers a Scenario replacement request; it is not collected. The existing WorldState no-overlap invariant can remain intact.

### Current implementation status
- This section records recovered design requirements only. It does not claim autonomous Token movement or World-exit replacement is implemented in the Test Lab.
- The current v3 runtime still has no autonomous Token-motion engine; the previous pursuit implementation remains rejected.

### Change audit — 2026-12-02
- Modified `docs/streamlit-gameplay-test-lab-v2.md`: added exact Q5 source answer, clarified World-exit despawn/replacement semantics, recorded Q28 withdrawal, and separated movement/spawn/lifetime responsibilities.
- No runtime code, tests, configuration, dependencies, workflows, `app.py`, branch, or PR base changed.
- No tests run; documentation-only change.

## Confirmed movement decisions Q29–Q31 — 2026-12-02

- **Q29 = C:** if autonomous Token movement selects the Player's exact Cell, the Token disappears/despawns and a replacement is requested from the active Scenario. This does not count as Player collection; do not add the word to Inventory or Acquisition Order. The Player still collects only by moving onto the Token's Cell.
- **Q30 = C:** Scenario/Encounter controls the replacement timing for both World exit (Q5) and Player-cell entry (Q29). Do not hard-code immediate replacement or a universal wait for Spawn Interval. The exact Scenario/Encounter timing representation remains to be designed.
- **Q31 = B:** direction probabilities are weighted by Scenario/Difficulty. A (uniform 25% each) describes the previous/current-level baseline; B is the selected target direction and supersedes A. Exact numeric weights, validation, normalization, and fallback behavior are not yet decided.
- These decisions preserve four cardinal directions, one Cell per movement event, autonomous non-pursuit movement, 2.0-second initial cadence, Cell-authoritative simulation, and interpolated presentation under Q2.

### Change audit — 2026-12-02

- **Modified** `docs/streamlit-gameplay-test-lab-v2.md`: replaced the unresolved boundary/collision/distribution notes with Q29=C, Q30=C, and Q31=B; clarified that Token-to-Player-cell movement despawns without collection; documented Scenario/Encounter replacement timing and weighted direction selection.
- **No runtime changes:** `gameplay_test_app.py`, World Core, Token Motion, Token Lifecycle, tests, Scenario data/schema, dependencies, deployment settings, `app.py`, branch, and PR base remain unchanged.
- **Technical effect:** documents the expected future event flow (movement destination → typed despawn outcome → Scenario/Encounter replacement request) and the weighted-RNG input boundary. It does not implement that flow.
- **Validation:** re-fetch both documents after the update and verify the new Q29–Q31 decisions and the absence of stale “unresolved” wording. No Python tests run; this is documentation-only.
- **Open implementation design:** Scenario replacement timing/API; direction-weight data model and validation/fallback policy; reconciliation with one active Token and one pending spawn.
