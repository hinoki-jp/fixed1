# World / Token Gameplay — Canonical Rules and Change-Control Record

**Status:** Binding gameplay specification for the World/Token prototype  
**Applies to:** `streamlit-gameplay-realtime-v3`, PR #30, `gameplay_test_app.py`, `src/game/world_core.py`, `src/game/token_lifecycle.py`, and related tests  
**Purpose:** Prevent future implementation work from silently changing decisions already made by the user.

## 1. Non-negotiable gameplay loop

1. A Token represents a word supplied by the active Scenario.
2. **A Token must move autonomously. It must not chase, home in on, follow, or deliberately move toward the Player.** The previous implementation that moved Tokens toward the Player was not an approved interpretation.
3. The Player must move deliberately to the moving word Token; the Token must not deliver itself to the Player.
4. A Token is collected only when the Player enters the exact same Cell as that Token (walk-over collection).
5. The Token is not a wall, obstacle, enemy, or collision object. It does not block Player movement.
6. Both Player and Token movement are limited to the four cardinal directions: Up, Down, Left, Right. Diagonal movement is not supported.
7. Acquisition order records the order in which the Player collected words. It is not sentence/construction order.

## 2. Eight-cell spawn exclusion zone

At the moment a Token is spawned, all eight Cells immediately surrounding the Player must be excluded:

```
X X X
X P X
X X X
```

- `P` is the Player Cell.
- `X` represents the eight neighboring Cells (including diagonals).
- A Token may not spawn on the Player Cell or in any of these eight neighboring Cells.
- The check uses Chebyshev distance: `max(abs(dx), abs(dy)) <= 1`.
- Apply this rule during candidate selection in the lifecycle and at the World Core's Token-add boundary. Do not rely on the UI to filter unsafe positions.
- If no suitable Cell exists within the allowed attempts, do not force a spawn. Keep one Pending Spawn and retry according to the lifecycle rules.

**Important distinction:** This is a spawn-safety rule, not a permanent minimum-distance rule. Once a Token has spawned at a safe distance, the Player must be able to walk toward it. The Token may therefore become adjacent to the Player as the Player approaches. Do not reject or teleport that existing Token, and do not prevent the Player from taking the final step onto its Cell. Otherwise walk-over collection becomes impossible.

## 3. Token and Player movement

### Token — confirmed requirements
- Moves autonomously; it is not stationary.
- Must not target, chase, follow, or home in on the Player.
- At each movement event, choose a direction randomly from Up, Down, Left, Right. Movement is independent of Player position, Player direction, and Player input.
- The Token moves one grid Cell per movement event. No diagonal movement.
- **Initial default cadence: one Cell every 2 seconds** (0.5 Cell/second). This is half the previous prototype's one-Cell-per-second movement rate. It is a starting default for the current 5×5 board, not a final balance value for larger worlds.
- **World-boundary behavior is already decided by Q5 (2026-11-30):** when a Token leaves/falls out of the World, that Token disappears; a replacement Token is supplied according to the active Scenario. Do not bounce, wrap, reverse, or reroll the direction to keep the same Token alive. Replacement timing/selection must follow Scenario/Encounter rules and must not be invented from this answer alone.
- Player movement and Token movement are separate systems: Player input changes the Player Cell; the Token's own timed/random update changes the Token Cell. Their state updates must not be coupled by pursuit, attraction, or pathfinding.
- The current prototype is a bounded, discrete 5×5 grid: both entities occupy Cells. This is distinct from a future 2D/3D open space where entities may move freely through continuous or larger spatial coordinates. Do not merge these models or treat the current Cell movement as evidence that the future world is grid-bound.
- Does not block Player movement.
- Does not collect itself. Collection remains Player-driven: the Player must enter the exact Cell occupied by the Token.
- Merely being adjacent to a Token does not collect it.
- Token Lifetime may expire/remove it; expiration is separate from movement.

### Token — remaining technical detail to confirm
- The behavior when a random move would enter the Player's exact Cell is not yet specified. This is distinct from the already-decided World-exit rule. The World model currently rejects a live Token on the Player Cell, so the motion engine must not silently violate that invariant.
- The random choice is known to be among four cardinal directions; whether the distribution is uniform or weighted has not been explicitly recovered. Do not introduce weighting without approval.
- Q5 establishes that a Token leaving the World disappears and is replaced according to the Scenario. The precise scheduling point for that replacement must follow the existing Encounter/Scenario contract; do not assume immediate respawn unless that contract says so.
- Do not infer that it moves toward the Player from the old token_motion.py; that module was an assistant-authored implementation and is not evidence of user approval.

### Player
- Four cardinal directions only.
- One grid Cell per successful move.
- A move outside the World boundary is rejected without changing state.
- Moving adjacent to a Token does not collect it.
- Entering the exact Token Cell collects it and moves its identity/text into Inventory.
- Token does not block movement.

## 4. Spawn lifecycle

The lifecycle remains a separate, deterministic engine from the Streamlit UI.

- Spawn Interval is a time interval between spawn attempts; the UI adapter expresses it in seconds. The engine may retain logical ticks internally.
- Token Lifetime is the duration a live Token remains available; the UI adapter expresses it in seconds.
- The first test-lab Token appears immediately at game start. This is a test-lab startup behavior, not a reason to move Tokens.
- Prototype limit: at most one active Token.
- Prototype limit: at most one Pending Spawn.
- If a spawn becomes due while a Token is active, retain one Pending Spawn; do not create a second active Token.
- If the active Token expires, remove it and immediately attempt the pending replacement.
- If no safe Cell can be found, retain Pending Spawn and retry later. Never place a Token in an unsafe Cell just to satisfy the timer.
- Token text comes from the Scenario. Lifecycle code must not invent vocabulary or evaluate language.

## 5. Spawn side and position selection

- EncounterConfig owns explicit runtime settings; do not hide unapproved production defaults inside the engine.
- The configured spawn sides must be an opposite pair.
- The current Test Lab uses Top/Bottom only as a provisional test fixture. It is not a final product decision.
- **Q25 = A:** try suitable positions in the initially randomized direction/side first; retry positions there before randomizing a new direction/side.
- **Q26 = A:** if no suitable position is available, wait rather than forcing a spawn.
- Safety checks may always veto a candidate spawn.
- Spawn safety must preserve the Player's ability to move; it must remain valid as World dimensions grow.
- The number of position attempts is an internal tuning/safety setting, not a player-facing game setting. Do not present it as a player control or invent a final approved value.

## 6. Player movement safety — Q27

- **Primary choice B: Local Escape Path.** A spawn must not leave the Player trapped in a locally restricted area without a path to move out.
- **Additional future check C: World Connectivity.** Add broader connectivity analysis as the World becomes larger/more complex.
- Safety Gate runs before a candidate spawn is accepted and can reject it.
- The current prototype has no obstacle/blocked-cell model. Do not invent walls, hazards, or terrain to simulate this requirement.
- Token is not an obstacle and must not be included as a blocked Cell.
- Do not claim that the full Q27 restricted-terrain implementation is complete until a real blocked-cell model and corresponding tests exist.

## 7. Decision provenance and unresolved historical records

This section deliberately distinguishes directly retained user decisions from assistant-authored summaries. Never fill missing answers by guessing.

| Decision | Retained record | Implementation rule |
|---|---|---|
| Q18–Q24 | The original individual user replies are not fully present in the retrievable history. The retained project constraints say Player movement is four-directional, Token is non-blocking, and collection is by entering the exact Cell. | Preserve those confirmed rules. Do not claim a missing individual option/answer as user-approved. |
| Token movement correction | User corrected the prior interpretation: Token must move autonomously, but must not run toward/chase the Player; Player must go to the moving word and collect by exact-Cell walk-over. Both Player and Token are four-directional, without diagonals. | Autonomous non-pursuit movement is required. Exact route/direction selection/cadence are not recovered in the available source; do not guess. The prior pursuit module was assistant-authored and not evidence of user approval. |
| Eight-cell rule | User explicitly restated on 2026-12-01 that the eight Cells around the Player must not contain a Token. | Enforce at spawn selection. Preserve the ability to approach and collect an already-spawned Token. |
| Q25 | A | Retry suitable positions on the initially randomized side/direction before choosing another side/direction. |
| Q26 | A | Wait if no safe position exists; Safety Gate can veto unsafe spawn; preserve Player walkability and support larger Worlds. |
| Q27 | B primary; C additional for larger Worlds | Local Escape Path is primary; World Connectivity is an additional future/global check. |

### Related high-level gameplay answers retained from Q1–Q10

These are retained as short answer records, but the full wording of every original question was not recovered. Token movement must follow the confirmed requirements in Section 3; missing trajectory details must not be invented:

| Question | Retained user choice | Safe interpretation boundary |
|---|---|---|
| Q1 | A: all four directions; begin testing with B | Retain the selected direction coverage and initial test scope. Both Player and Token use four cardinal directions only; no diagonals. |
| Q2 | C: hybrid of continuous animation and Cell-based calculation/collection | Render movement continuously/interpolated for presentation while authoritative position, collision, collection, and World validity remain Cell-based. This is a presentation-vs-simulation separation, not free movement in the current 5×5 World. |
| Q3 | B + C: small group of 2–3, adjustable by difficulty; start with A | Preserve as a staged/tunable design decision; do not hard-code a permanent token count beyond the prototype's explicit one-active-Token lifecycle constraint. |
| Q4 | Start with A, then consider B/C later | Staged implementation; no later stage is automatically authorized. |
| Q5 | **C — “หายไป แต่มี Token ทดแทนตาม Scenario”** (direct user answer, 2026-11-30 18:01:48 +07). Original question: what happens when a Token leaves/falls out of the World; options included disappearance, return in a later Wave, or disappearance plus Scenario replacement. | The Token instance that leaves the World is removed/despawned. A new Token's content/source comes from the active Scenario. Do not keep the same Token by bouncing/wrapping/rerolling. Exact replacement timing remains governed by Encounter/Scenario rules. |
| Q6 | C: use both Encounter Timer and Token Risk | Timers/risk may govern lifecycle; they do not authorize Token pursuit or movement. |
| Q7 | C: optional on/off; Challenge uses acquisition order and progressive construction without backward editing; Guided allows limited rearrangement through Inventory and can be enabled/disabled | This is a later construction/workflow rule, not a World movement rule. |
| Q8 | Not recovered | Do not guess. |
| Q9 | C: Hybrid Trigger; after enough collected words, consider evidence from selected words and context before adding them to Workspace | No immediate automatic insertion; preserve evidence/context gate. |
| Q10 | C: group according to evidence; a word the system does not understand is not automatically unsuitable; let the player decide where evidence is incomplete | Do not create a new word merely because the system has not understood an existing contextual word. |

Q11–Q17: the individual question wording and direct user answers were not recovered in the available history. Do not fill this gap from assistant-authored summaries.

Q18–Q24: the individual question wording and direct user answers were also not fully recovered. The retained user-confirmed constraints are four-direction Player movement, non-blocking Tokens, and exact-Cell walk-over collection. The correction on 2026-12-01 establishes that Tokens move autonomously without pursuing the Player; the Player moves to collect them.

If a missing historical decision becomes relevant to a later feature, retrieve the original conversation or its approved decision record first. Do not reconstruct missing answers from assistant summaries.

## 8. Known implementation regression being corrected

The previous Test Lab implementation introduced behavior that conflicts with this specification:

- `gameplay_test_app.py` called `move_tokens_toward_player()` every elapsed second.
- `src/game/token_motion.py` implemented Manhattan pathfinding toward the Player.
- `src/game/world_core.py` rejected only the Player's exact Cell at Token-add time, not the eight neighboring Cells.
- `src/game/token_lifecycle.py` likewise rejected only the Player's exact Cell during spawn selection.

These were implementation errors, not approved changes to the game design. The Token pursuit module must not be used by the gameplay runtime.

## 9. Required test coverage

Every future change touching World, Player, Token, Encounter, spawning, or gameplay UI must run tests proving:

1. Token movement is autonomous and independent of Player position/input; no pursuit/pathfinding dependency exists.
2. Each logical movement event selects one cardinal direction and changes the Token by at most one Cell.
3. The default logical movement interval is 2.0 seconds per Cell; no faster logical movement is allowed at the default.
4. Continuous visual interpolation does not alter the authoritative Cell or collection rules.
5. A move that exits the World removes the moving Token and emits a deterministic despawn/exit result; it does not bounce, wrap, or reroll to preserve that Token.
6. The exit/despawn result is handed to Encounter/Scenario replacement handling; replacement content is Scenario-supplied.
7. The unresolved Player-cell interaction is tested only after Q29 is decided; do not silently allow overlapping live state.
8. All eight neighboring Cells are rejected as spawn candidates.
9. The Player Cell is rejected as a spawn candidate.
10. Moving adjacent to an existing Token does not collect it.
11. Moving onto the exact Token Cell collects it.
12. Token does not block Player movement.
13. Player movement is cardinal only and respects World boundaries.
14. No safe candidate leaves exactly one Pending Spawn; it does not force an unsafe spawn.
15. At most one active Token and one Pending Spawn are maintained in the current prototype.
16. Expiration, World-exit despawn, and Scenario replacement remain distinct lifecycle causes and do not corrupt each other's state.
17. Q27 safety is not reported as implemented beyond the actual obstacle/connectivity model and tests available.

## 10. Mandatory pre-change checklist for every future instruction

Before changing code, tests, docs, settings, or deployment behavior:

- Read this document in full.
- Read the latest `docs/streamlit-gameplay-test-lab-v2.md`.
- Inspect the current code and tests on `streamlit-gameplay-realtime-v3`; never assume the branch still matches an earlier summary.
- Map the requested change to the relevant rule and test above.
- Preserve all unrelated architecture boundaries: do not edit `app.py`, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, or Dictionary Engine unless explicitly authorized.
- Do not create a new branch for Test Lab work. Continue on `streamlit-gameplay-realtime-v3` and PR #30.
- Do not merge PR #30 or change the deployment target/main file without explicit authorization.
- After editing, run focused gameplay tests and the repository's applicable full test suite/CI. Report actual results, not assumed results.
- Update this decision record whenever the user explicitly changes a rule. Record the source/date and explain which previous rule is superseded.
- **Mandatory technical change audit:** Every addition, deletion, or modification to code, tests, documentation, configuration, data, or workflow must be recorded in the relevant project document in the same work cycle. Each entry must state: date/source; exact file/path; operation (add/delete/modify); previous behavior/content; new behavior/content; technical mechanism (functions/classes/interfaces/state/data-flow/timing/validation affected); dependencies and architecture boundaries; reason; expected side effects/regression risks; tests run and exact outcomes; and any unresolved items. For deletion, record what was removed and confirm references/dependencies were checked. Never report an unrun test as passed.
- If the historical answer is unavailable or ambiguous, label it as unavailable; do not ask the user to repeat a settled decision and do not invent an answer.

## 11. Scope boundaries

This specification does not authorize changes to:
- `app.py`
- Sentence Engine or SentenceData
- Scenario Schema v1
- C1/S5 contracts
- Dictionary Engine
- Login, player database, persistent score, multiplayer, or cross-session persistence
- Obstacle/terrain mechanics that have not been designed
- Production balancing values for Spawn Interval, Token Lifetime, spawn-side pair, or position-attempt count

The Streamlit Test Lab remains a World/Token gameplay test surface, not the complete Challenge/Guided sentence-construction game.

## 12. Change record — 2026-12-01 (Token autonomous movement clarified)

**Source:** Direct user instruction in the project conversation on 2026-12-01.

### Added / clarified decisions
1. **Autonomous direction selection:** At each Token movement event, randomly select one of the four cardinal directions: Up, Down, Left, or Right.
2. **No Player coupling:** Token movement is independent of Player location, movement direction, input, or pursuit. The Player and Token are separate moving systems within the current World.
3. **Movement unit:** One Token movement event changes its position by one Cell, subject to the still-unconfirmed World-boundary rule.
4. **Initial cadence:** Set the intended default to one Cell per 2 seconds (0.5 Cell/second), i.e. half the previous prototype's one-Cell-per-second rate. This is an initial 5×5 Test Lab default, not a final tuning value for a larger environment.
5. **World-model separation:** The present prototype is a bounded 5×5 discrete Cell board. A future 2D/3D open-world model is a separate spatial model in which Player and Token may move freely through the environment. The current Cell-based implementation must not be mistaken for, or used to constrain, that future model.
6. **Unchanged collection rule:** Player must still enter the exact Cell occupied by the Token. Proximity does not collect; Token never moves toward the Player to deliver itself.

### Superseded / refined text
- The earlier statement that the exact autonomous direction-selection rule and cadence were unrecovered is superseded by the user's 2026-12-01 instruction.
- The earlier statement that World-boundary behavior was unresolved is superseded by the recovered Q5 answer from 2026-11-30: the Token disappears when it leaves the World and is replaced according to Scenario.
- The earlier pursuit/pathfinding implementation remains explicitly rejected.

### Implementation impact
- This update changes the binding specification only. It does **not** claim runtime movement is implemented.
- gameplay_test_app.py currently advances lifecycle time but does not move an active Token autonomously.
- Before implementation, define and test boundary handling and ensure movement timing is independent from spawn/lifetime ticks where appropriate.
- Keep Token motion separate from advance_spawn_runtime() responsibilities unless the architecture is explicitly revised; lifecycle remains responsible for spawn, age, expiry, and pending replacement.
- Required future tests include: deterministic injected RNG; only cardinal one-Cell moves; no Player-targeting inputs; no movement faster than one Cell per 2 seconds at default; boundary safety; exact-Cell collection; Token non-blocking behavior; expiration and spawning remain unaffected by motion updates.
## 13. Mandatory technical change-audit protocol — added 2026-12-01

Every future implementation or documentation operation (add, delete, or modify) must have a traceable record in this canonical document or the directly relevant detailed project document during the same work cycle. The record must include all of the following:

1. Date and source of the instruction/decision.
2. Exact paths of every file changed.
3. Operation per file: added, deleted, or modified.
4. Before/after behavior or content, including the specific requirement being implemented or corrected.
5. Technical detail: affected functions, classes, method signatures, data structures, state transitions, timing units, event loop, interfaces, validation, and data flow, as applicable.
6. Architecture boundaries and dependencies checked; explicitly identify what was intentionally not changed.
7. Reason for the change and expected user-visible effect.
8. Regression risks and how they are mitigated.
9. Exact tests/commands executed and actual pass/fail/skip results. If tests were not run, state that plainly.
10. Remaining questions, assumptions, and work not yet implemented.

Deletion records must explain why the item was removed, what behavior it previously supplied, and how references/imports/tests/dependencies were checked. A documentation-only change must never be described as a runtime implementation. After each change, inspect the resulting diff or re-fetch the exact files to verify the recorded result. Preserve the existing Test Lab branch and PR workflow.
## 14. Technical movement contract — recovered and consolidated 2026-12-02

### 14.1 Terms and ownership
- In the historical Q&A, the user's Thai word **“คำ” means a Word Token** in the World. It does not mean a linguistic token/chunk from Sentence Engine or GiNZA.
- `Player` and `WordToken` are separate moving entities with separate update causes. Player position changes only from Player input. Token position changes only from its autonomous movement scheduler.
- Board coordinates are authoritative discrete `Cell` values. The current Test Lab is a bounded 5×5 grid. Future unrestricted 2D/3D spatial movement is a separate World model and must not inherit the current Cell constraint.

### 14.2 Logical movement and presentation
- At each Token movement event, obtain one direction from the four cardinal directions and calculate a one-Cell destination.
- The initial default movement interval is 2.0 seconds per one-Cell movement event (0.5 Cell/second). It is a 5×5 prototype default, not a universal speed for future Worlds.
- Q2=C retains a hybrid model: presentation may interpolate the Token sprite continuously between source and destination Cells, while simulation remains Cell-based. The authoritative logical Cell changes only through a valid movement event; collision, collection, boundary checks, and inventory updates use logical Cells, never interpolated pixel coordinates.
- Token motion scheduling must be independent of Spawn Interval and Token Lifetime scheduling. These are three separate clocks/causes: movement cadence, spawn cadence, and lifetime/expiry.
- Randomness must be injectable for deterministic unit tests. The movement function must not receive Player coordinates as a steering target or call pathfinding toward Player.

### 14.3 World-exit transition (Q5)
- If the selected one-Cell destination lies outside `GridSize`, the active Token exits the World and is removed from `WorldState.active_tokens`.
- The same Token identity must not be wrapped to the opposite edge, bounced, reversed, or retained by re-rolling another direction.
- The removal must produce an explicit movement outcome (for example, an exit/despawn identifier) so the Encounter/Scenario layer can request the replacement Token supplied by the Scenario.
- Replacement lexical text must be supplied by Scenario/Encounter input; World Core and Token Motion must not generate vocabulary.
- Q5 does not by itself specify whether replacement appears immediately, at the next Spawn Interval, or at a Scenario-defined event. That timing must use the existing lifecycle/Scenario rule and remains a separate clarification.

### 14.4 State and API separation required for implementation
- World Core owns immutable World state, valid Cell coordinates, Player walk-over collection, and adding/removing Token instances. It must not own timers or random scheduling.
- Token Motion owns direction selection, one-Cell destination calculation, World-boundary exit detection, and a typed movement result. It must not own Spawn Interval, Token Lifetime, Scenario word selection, or Player pursuit.
- Token Lifecycle owns Spawn Interval, Token Lifetime, Pending Spawn, expiry, and requesting Scenario-provided replacement content. It consumes Token Motion's explicit exit outcome without conflating World exit with lifetime expiry.
- Streamlit adapter owns elapsed wall-clock accumulation and presentation interpolation. It translates the 2.0-second default into movement events without changing the engine's deterministic logical contract.
- Do not call `advance_spawn_runtime()` as a substitute for Token movement. Do not move Tokens inside `move_player()` or make Token motion depend on Player input.

### 14.5 Outstanding decisions (do not silently implement)
- Q29: behavior if the Token's randomly selected destination is the Player's exact Cell. Current `WorldState` rejects a live Token on the Player Cell; the intended gameplay outcome must be explicitly selected.
- Replacement timing after Q5 World-exit despawn: immediate Scenario replacement vs Encounter Spawn Interval/Scenario event. Preserve the existing lifecycle contract until clarified.
- Random direction distribution: equal probability vs weighted probability. Do not introduce weights without approval.
- Do not ask Q28 again. Q5 is the source of truth for World-exit behavior.

## 15. Retrospective recovery and provenance — 2026-12-02

### Direct user evidence recovered
- 2026-11-30 18:01:48 +07, Q5: **“C. หายไป แต่มี Token ทดแทนตาม Scenario”**. The original question concerned a Token leaving/falling out of the World. This resolves the edge-exit behavior; Q28 is withdrawn as a duplicate question.
- 2026-11-30 18:01:48 +07, Q6: **“C. ใช้ทั้งสองอย่าง”** — Encounter Timer and Token Risk are both used. This does not itself define exact numeric timing values.
- 2026-12-01 14:35:45 +07: user confirmed four-direction movement for Player and Token, no diagonals, and clarified that “คำ” means Token.
- 2026-12-01 16:45:03 +07: Token moves autonomously by random Up/Down/Left/Right selection on the 5×5 board; default cadence is half the prior speed; future unrestricted 2D/3D movement is a separate model.

### Historical-source reconciliation performed
- Searched retrievable prior-conversation context for Q28, Q18–Q27, Token boundary behavior, and Thai phrases related to Token disappearance/exit/replacement.
- Inspected GitHub PRs #23–#30, their changed-file lists, PR #24's `docs/gameplay-vertical-slice-2d-design.md`, PR #23's `docs/communication-driven-gameplay-principles.md`, and PR #30's current branch documents/code.
- PR #24's detailed design identifies unresolved design topics including Token entry paths, Cell-vs-continuous movement, Token count/Wave interval, Timer/Resource/Penalty, and Inventory/Workspace layout. Q2 and Q5 now resolve two of those points at the historical decision level.
- GitHub PR conversation comments #23–#30 contained no additional user comments; the prior Q5 answer was recovered from conversation history, not inferred from GitHub code.
- Where the original full question wording was not available, this record preserves the recovered direct answer and marks interpretation boundaries instead of inventing detail.

### Files changed in this recovery cycle
- `docs/world-token-gameplay-invariants.md` — modified: corrected boundary rule/provenance, replaced stationary-token test expectations with autonomous-motion requirements, added technical movement contract, and recorded source recovery.
- `docs/streamlit-gameplay-test-lab-v2.md` — modified: add Q5 exit behavior and distinguish movement/despawn/replacement; record that runtime motion remains unimplemented until Q29 collision and timing details are resolved.

### Validation
- Documentation was re-fetched from the target branch after update and checked for the recovered Q5 rule, Q28 withdrawal, technical movement contract, and change-audit entry.
- No Python tests were run in this documentation-only recovery cycle.
- Runtime code, tests, dependencies, workflow, `app.py`, deployment configuration, branch name, and PR base were not changed.