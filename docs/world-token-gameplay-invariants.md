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

### Token — confirmed interaction and remaining technical detail
- **Q29 = B (corrected by the user on 2026-12-02; supersedes the earlier mistaken record of C):** if an autonomous Token movement event selects the Player's exact current Cell as its destination, the Token does not enter that Cell. Cancel that movement event and keep the Token at its current Cell for that event. Do not despawn it, do not create a replacement, and do not award it to Inventory. This preserves the Token's remaining Lifetime and avoids removing a collectible merely because its random movement crossed the Player's Cell.
- This is distinct from Player walk-over collection: Player enters Token Cell → collect; Token's attempted move into Player Cell → movement is blocked for that event and Token remains where it was.
- **Q30 = C (confirmed 2026-12-02):** Scenario/Encounter controls when a replacement Token is supplied after a Token is removed through its Lifetime/other applicable lifecycle causes. Do not impose one universal immediate-respawn or fixed-Spawn-Interval rule. In the current fixed-sentence stage, replacement content must come from the sentence/Scenario already supplied by the game and be selected according to the existing Token-age/lifecycle rules; do not generate arbitrary vocabulary.
- Current-stage source boundary: the game currently supplies fixed sentences. Use those supplied sentences as the available language material and plan their integration with the intent/context processing path; do not describe the future context-based Scenario generator as already implemented.
- Future direction: a Scenario is intended to represent an in-game situation with context/context-based information. In that later system, newly available Tokens must also be derived in relation to the Player's intent together with the Scenario context. This requires further study and design; it is not part of the current fixed-sentence implementation.
- **Q31 is not confirmed as a technical requirement yet.** The earlier assistant interpretation of B as Scenario/Difficulty-weighted direction probabilities is withdrawn. In that earlier question, “weight” meant the probability assigned to each direction (for example, Up 40%, Down 20%, Left 20%, Right 20%); it did not mean movement speed or how quickly the Token walks. The user has said this framing is unclear, so do not implement or document weighted direction selection as approved. Reframe the question with a concrete example before deciding.
- Q5 remains the separately recorded World-exit rule: if a Token's selected destination is outside the bounded World, it despawns and replacement is Scenario-supplied. This concerns the Token, not the Player; Player movement beyond the World boundary is rejected and the Player remains at the edge.
- Do not infer that the Token moves toward the Player from the old token_motion.py; that module was an assistant-authored implementation and is not evidence of user approval.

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
7. If Token Motion selects the Player's exact Cell, that movement event is blocked: Token remains in its previous Cell, stays active, retains its Lifetime, and generates neither a despawn nor a replacement request. Test this separately from Player walk-over collection.
8. All eight neighboring Cells are rejected as spawn candidates.
9. The Player Cell is rejected as a spawn candidate.
10. Moving adjacent to an existing Token does not collect it.
11. Moving onto the exact Token Cell collects it.
12. Token does not block Player movement.
13. Player movement is cardinal only and respects World boundaries.
14. No safe candidate leaves exactly one Pending Spawn; it does not force an unsafe spawn.
15. At most one active Token and one Pending Spawn are maintained in the current prototype.
16. Lifetime expiry, World-exit despawn (Q5), and other approved removal causes remain distinct lifecycle causes. A blocked move into the Player's Cell (Q29) is not a removal cause and must not trigger replacement.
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

### 14.5 Decisions and remaining clarification
- Q29 = B: if a Token's randomly selected destination is the Player's exact Cell, block that movement event and retain the Token in its previous Cell. Do not despawn, collect, or request a replacement. This preserves the existing no-live-overlap invariant and the Token's remaining Lifetime.
- Q30 = C: Scenario/Encounter controls replacement timing for Tokens removed by Lifetime or other applicable lifecycle causes. At the current fixed-sentence stage, replacement material comes from the sentence already supplied by the game and is selected according to the existing age/lifecycle rules. The future context-based Scenario model should combine Scenario context with Player intent when determining new Token material; this is a future research/design task, not current functionality.
- Q31 is not yet confirmed. The assistant's previous reading of B as weighted direction probabilities was not understood/approved by the user and is withdrawn. “Weight” in that question meant probability per cardinal direction, not movement speed. No weighted movement requirement may be implemented until the question is reframed and answered.
- Q5 remains the source of truth for Token World-exit behavior. Player movement beyond the World boundary is rejected; the Player remains at the edge. Q28 was a duplicate and must not be asked again.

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

## 16. Historical decision record Q29–Q31 — 2026-12-02 (partially superseded)

**Source:** Direct user answers in the project conversation on 2026-12-02. This section preserves what was recorded at that time. The user's later correction supersedes the Q29=C interpretation, and the later clarification withdraws the assistant's interpretation of Q31=B as weighted direction probabilities. See Section 17 for the current binding rules.

### 16.1 Q29 = C — Token enters the Player's Cell

- If a Token's autonomous one-Cell movement selects the Player's exact current Cell, the Token disappears/despawns.
- The event requests a replacement Token supplied by the active Scenario.
- This is explicitly **not** a Player collection event. The Player did not move onto the Token's Cell, so no Inventory item is added and no acquisition-order entry is recorded.
- This outcome preserves the existing World invariant that a live Token cannot occupy the Player's Cell: the transition removes the Token instead of committing an overlapping live state.
- Keep this distinct from Player walk-over collection: Player enters Token Cell → collect; Token enters Player Cell → Token despawns and Scenario replacement is requested.
- The replacement timing is not specified by Q29; use Q30.

### 16.2 Q30 = C — Scenario/Encounter owns replacement timing

- For both a Token leaving the World (Q5) and a Token entering the Player's Cell (Q29), the active Scenario/Encounter decides when a replacement is supplied.
- Do not impose one universal timing rule such as immediate respawn or always waiting for the ordinary Spawn Interval.
- The lifecycle should receive/record a replacement request or explicit despawn outcome and defer scheduling to the Scenario/Encounter rule.
- The Scenario/Encounter must supply the replacement content. World Core and Token Motion must not generate vocabulary.
- The exact Scenario data shape/API for expressing replacement timing remains to be designed and reviewed before implementation.

### 16.3 Q31 = B — Scenario/Difficulty-weighted direction probability

- Direction choice remains limited to Up, Down, Left, and Right, one logical Cell per movement event.
- Probability is weighted according to the active Scenario/Difficulty; it is not required to be uniformly 25% per direction.
- The user identified A (uniform probability) as the baseline at the current level and selected B as the intended model, authorizing the design direction to move to B. A is therefore recorded as the superseded baseline, not a second concurrent requirement.
- This decision does not provide numeric weights, a weight schema, normalization rules, zero-weight handling, or fallback behavior. Those details must be explicit and reviewable Scenario/Difficulty configuration; do not invent values or embed unexplained constants.
- Injected randomness remains required so tests can deterministically verify the selected weighted distribution and edge cases.

### 16.4 Relationship to established rules

- Q29 does not change the Player-driven exact-Cell collection rule or the eight-cell spawn exclusion rule.
- Q29 does not make Token a wall, obstacle, enemy, or collision blocker.
- Q30 refines Q5: Q5 defines what happens to the departing Token and that Scenario supplies its replacement; Q30 assigns replacement scheduling to Scenario/Encounter.
- Q31 refines the previously unresolved direction distribution. It does not change cardinal-only movement, one-Cell movement events, non-pursuit autonomy, or the 2.0-second initial movement cadence.
- Q2 continues to govern presentation vs simulation: interpolation may be visual, while authoritative state transitions remain Cell-based.
- The current prototype's one-active-Token / one-pending-spawn limits remain the current test fixture unless a separate approved decision changes them.

### 16.5 Test requirements added by these decisions

1. Token destination equals Player Cell → Token is removed; no Inventory addition, no acquisition-order addition, and a Scenario replacement request/outcome is produced.
2. Player enters Token Cell → normal collection still occurs; do not conflate it with Q29.
3. Both Q5 World exit and Q29 Player-cell entry route through Scenario/Encounter replacement scheduling, without hard-coded global timing.
4. Scenario/Difficulty weights are used for direction selection; deterministic injected RNG supports reproducible tests.
5. Invalid/missing weights, all-zero weights, and unsupported direction keys are validated explicitly; the chosen fallback/error policy must be specified before implementation.
6. The selected direction still produces at most one cardinal Cell transition; no diagonal movement, pursuit, or Player-targeted pathfinding is introduced.

### 16.6 Historical change audit — 2026-12-02 (superseded in part by Section 17)

**Instruction source:** Direct user answers Q29=C, Q30=C, Q31=B, with clarification that A describes the current-level baseline and B is the intended direction to adopt.

**Files modified:**
- `docs/world-token-gameplay-invariants.md` — modified. Before: Q29 collision outcome, replacement scheduling, and direction distribution were listed as unresolved. After: records Token despawn on Player-cell destination, Scenario/Encounter-controlled replacement timing, and Scenario/Difficulty-weighted direction selection; updates test requirements and marks A as the superseded uniform baseline.
- `docs/streamlit-gameplay-test-lab-v2.md` — modified. Before: the same three decisions were unresolved or described as unspecified. After: records the confirmed decisions and their current prototype/implementation boundaries.

**Technical scope:** Documentation only. No Python function, class, method signature, runtime data structure, state transition implementation, timer, Streamlit fragment, UI control, or Scenario schema was changed. The document specifies the future transition contract: Token Motion emits a typed despawn outcome for either World exit or Player-cell destination; Token Lifecycle/Encounter delegates replacement scheduling to Scenario/Encounter; direction selection consumes Scenario/Difficulty weights through injected RNG.

**Architecture boundaries checked:** World Core remains responsible for valid Cell state and Token removal; Token Motion remains independent of Player steering and lifecycle timers; Token Lifecycle/Encounter remains responsible for expiry, pending spawn, and replacement coordination; Scenario supplies replacement content and timing policy; Streamlit remains an adapter. No changes to `app.py`, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, Dictionary Engine, dependencies, deployment settings, branch name, or PR base.

**Reason and expected effect:** Prevent three previously open decisions from being guessed differently by future implementers/reviewers. Make the rule distinction between Player collecting a Token and Token entering the Player's Cell explicit. Make Scenario/Difficulty control direction tendencies without inventing numeric balance values.

**Regression risks and mitigation:** Risks include accidentally awarding a Token on Q29, creating a live Token/Player overlap, hard-coding replacement timing, or implementing weighted movement with hidden/unvalidated constants. Mitigation: explicit transition/test requirements above; keep the current World invariant; require Scenario configuration validation and deterministic RNG tests before runtime work.

**Validation:** Re-fetched both updated documents from `streamlit-gameplay-realtime-v3` and inspected the changed sections. No Python tests were run because this work cycle changes documentation only. Runtime autonomous movement, Q29 despawn handling, Scenario replacement scheduling, and weighted direction selection remain unimplemented until the design is reviewed and the runtime work is explicitly undertaken.

**Remaining design work:** Define the Scenario/Encounter replacement timing schema/API; define direction weight representation, validation and fallback behavior; inspect current WorldState and lifecycle APIs before implementation; determine how the current single-active-Token/pending-spawn lifecycle represents both kinds of despawn request without losing or duplicating a pending Scenario replacement.


## 17. User correction and design clarification — 2026-12-02

**Source:** Direct user correction and explanatory follow-up in the project conversation on 2026-12-02. This section is the current source of truth wherever earlier entries conflict.

### 17.1 Q29 corrected from C to B

- The earlier answer Q29=C was a user correction of their own answer; it is not treated as a fault by either party. The corrected answer is **Q29=B**.
- If a Token's autonomous movement would enter the Player's exact Cell, that Token movement is blocked for that movement event. The Token remains in its previous Cell.
- The Token does not despawn, is not collected, does not enter Inventory, and does not request a replacement because of this blocked movement.
- The Token's Lifetime continues according to its own lifecycle clock; blocking a movement event does not reset, extend, or prematurely consume its Lifetime.
- Player boundary behavior is separate: the Player cannot move beyond the World boundary and remains at the edge. Do not confuse Player boundary blocking with Token World-exit behavior.

### 17.2 Q30 clarified — current fixed-sentence source and future Scenario/context design

- Q30=C remains accepted: Scenario/Encounter controls when replacement Tokens are supplied, subject to the lifecycle and current game state.
- **Current implementation stage:** the game uses fixed sentences supplied by the existing game data. When a Token disappears because its Lifetime expires (or another already-approved lifecycle cause applies), replacement Token material must be drawn from the sentence the game has already supplied, following the existing age/lifecycle rules. Do not generate arbitrary new vocabulary or treat a future Scenario generator as present functionality.
- The current fixed-sentence material is intended to be used together with the planned intent/context processing path. This integration is not yet implemented; it remains work to study and develop.
- **Future design direction:** Scenario represents an in-game situation and carries context/context-based information. New Token material in that future system must be determined using both the Scenario context and the Player's intent. This relationship is important and must not be dropped from future design. It requires further study before implementation.
- Replacement must always consider the current game/Player status. A Token becoming available again is not an unconditional reset: selection and timing must respect current lifecycle state, remaining sentence material, active Scenario, and relevant Player intent/context when those systems exist.
- The exact replacement-selection algorithm and API are not defined by this clarification. Do not invent them; design them collaboratively after inspecting current runtime and data structures.

### 17.3 Q31 — previous interpretation withdrawn; ask a better-defined question

- The user said “อย่างอื่นตกลงตามเดิม” but also explained that the term “น้ำหนัก” and the assistant's explanation about Token walking/direction were not understood.
- The assistant had used “weight” to mean **probability assigned to each cardinal direction at a Token movement event** (e.g. Up 40%, Down 20%, Left 20%, Right 20%). It did not mean movement speed, walking rate, or distance per event.
- This meaning was not clear to the user. Therefore, the previous assertion that Q31=B approved Scenario/Difficulty-weighted direction probabilities is withdrawn pending clarification.
- Do not implement weighted directions or encode per-direction weights in Scenario/Difficulty until the user has agreed to a clearly explained question and example.
- The already-confirmed movement facts remain: autonomous Token movement, cardinal directions only, one Cell per movement event, no Player pursuit, and initial cadence one Cell every 2 seconds for the current 5×5 prototype. Q31 clarification does not change those facts.

### 17.4 Q5 and World boundary distinction retained

- Q5 remains the previously recovered answer for a Token whose selected destination lies outside the bounded World: that Token leaves/disappears and a Scenario-supplied replacement is scheduled according to the applicable Scenario/Encounter rule.
- The Player is not allowed to move outside the World; a Player move beyond the edge is rejected and the Player stays at the boundary.
- Q29=B does not alter Q5. Token-to-Player-cell movement is blocked; Token-to-outside-World remains the separate Q5 outcome unless the user later revises Q5 explicitly.

### 17.5 Change audit — 2026-12-02 correction

**Instruction source:** User corrected Q29 from C to B; retained Q30=C with detailed clarification of fixed-sentence replacement and future context/intent direction; challenged the unclear meaning of “weight” used to interpret Q31=B.

**Files modified:**
- `docs/world-token-gameplay-invariants.md` — modified. Previous current rule incorrectly said Token despawns when its movement selects the Player's Cell and requested a replacement. New rule blocks that movement event, leaves Token in its previous Cell, preserves its Lifetime, and triggers no collection/replacement. The document now distinguishes current fixed-sentence replacement from future context-based Scenario/Player-intent Token generation; marks Q31's weighted-direction interpretation as withdrawn pending clarification; and clarifies Player boundary behavior separately from Token World exit.
- `docs/streamlit-gameplay-test-lab-v2.md` — modified. Replaces Q29=C and weighted-direction assertions with the corrected B rule and Q31 clarification; adds the fixed-sentence current-stage source and future Scenario/context/intent direction.

**Technical scope:** Documentation only. No runtime function, class, signature, data structure, WorldState transition, Token Motion update, Lifecycle clock, Spawn Interval, Token Lifetime, Streamlit fragment, UI, Scenario schema, or tests were changed. The documented Q29 transition is: calculate candidate Cell → if candidate equals Player Cell, reject this Token move and retain current Cell/state; do not emit despawn or replacement. Q30 documents Lifecycle/Encounter replacement selection as dependent on current game/Player status and current fixed-sentence material, while preserving future Scenario-context + Player-intent integration as unimplemented research/design work.

**Architecture boundaries checked:** World Core remains authoritative for valid Cells and state transitions; Token Motion remains independent of Player steering; Token Lifecycle remains owner of Lifetime/expiry and pending replacement; current sentence data remains the source of Token material; future Scenario/context/intent logic is not falsely marked implemented. No changes to `app.py`, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, Dictionary Engine, dependencies, deployment settings, branch name, main file, or PR base.

**Reason and expected effect:** Restore the user's intended Token-lifetime preservation rule and prevent an accidental loss/replacement when a Token merely attempts to enter the Player's Cell. Preserve the distinction between the current fixed-sentence prototype and the future context-based, intent-aware Scenario system.

**Regression risks and mitigation:** Risks include stale Q29=C text causing a future developer to despawn the Token; treating current fixed sentences as a generated Scenario; losing Player intent from future Token selection; and prematurely implementing weighted direction probabilities. Mitigation: mark Section 17 as the current source of truth, update Test Lab summary and PR body, and explicitly prohibit weighted-direction implementation until Q31 is clarified.

**Validation:** Re-fetch both updated documents and PR #30 after the edits; verify Q29=B, Q30=C, the current fixed-sentence/future intent-context distinction, Q31's withdrawn interpretation, and absence of stale current-rule claims. No Python tests are run because this is documentation-only. Runtime behavior remains unchanged.

**Remaining design work:** Clarify Q31 using a plain-language example; inspect current fixed-sentence and lifecycle selection flow; define how remaining words/tokens are selected by age while considering current game/Player status; study the future Scenario-context + Player-intent integration; preserve Q5 World-exit behavior unless separately revised.


## 18. Q31 confirmed — unequal cardinal direction probabilities and movement design — 2026-12-02

**Source:** User answered “B” after the assistant restated the choice in plain language: A = equal 25% probability for each direction; B = unequal probabilities between Up, Down, Left, and Right. The user explicitly asked that the design proceed on that basis with detailed documentation.

### 18.1 Current binding decision

- **Q31 = B: the four cardinal directions do not need equal selection probabilities.** Token direction selection uses an explicitly configured non-uniform probability distribution.
- This means probability of selecting a direction at a movement event. It does not mean movement speed, movement distance, movement interval, or a tendency to chase the Player.
- The existing movement constraints remain unchanged: autonomous, independent of Player position/input, cardinal-only, one Cell per movement event, initial 2-second cadence for the current 5×5 prototype, and Q2's Cell-authoritative/interpolated-presentation model.
- The user's answer confirms unequal probabilities, but does not itself specify exact percentages, which direction is more likely, whether probabilities vary by Scenario/Difficulty, or whether they can change during an active Token's lifetime. Do not invent these values or dependencies.

### 18.2 Design rule

- Use a complete four-direction probability profile for every movement event.
- Select one direction using injected randomness, then apply the candidate destination to the authoritative World.
- Do not filter out-of-bounds or Player-occupied directions before random selection and renormalize the remaining probabilities. The configured probability profile must remain the actual selection distribution; Q5 and Q29 are applied as outcomes after direction selection.
- Proposed configuration boundary: a separate immutable `TokenMotionConfig` / direction-probability profile, distinct from `EncounterConfig`'s Spawn Interval, Token Lifetime, spawn sides, and placement retry settings.
- Proposed representation: integer basis points totaling 10,000 (100%). This is a technical design recommendation, not an approved numeric gameplay profile.
- Reject invalid profiles explicitly; do not silently fall back to equal 25% probabilities.
- Whether each direction must have a non-zero probability remains open; the design recommends positive values for all four until the user decides otherwise.
- Scenario/Difficulty ownership is not assumed by this answer. A future adapter may connect Scenario/Difficulty to profiles only after a separate decision and schema review.

### 18.3 Outcome ordering and preservation of prior rules

1. Movement clock becomes due.
2. Select exactly one direction from the complete configured probability profile.
3. Calculate one-Cell candidate destination.
4. Candidate outside World → Q5: remove/despawn this Token and hand a World-exit cause to Lifecycle/Scenario replacement handling. Do not bounce, wrap, reverse, or reroll.
5. Candidate equals Player Cell → Q29=B: block this movement event; keep Token in its prior Cell; do not collect, despawn, or request replacement; Lifetime continues normally.
6. Otherwise move the Token one Cell.
7. Player entering the exact Token Cell remains the only walk-over collection path.

Direction selection must not inspect Player position or use pathfinding. World Core may compare the selected candidate with Player Cell only to apply Q29 after direction selection.

### 18.4 Architecture boundary

- Proposed new component: `src/game/token_autonomous_motion.py`, owning probability profile validation, injected-RNG direction selection, and typed movement outcomes. This is a proposed new name; do not restore the rejected Manhattan pursuit implementation formerly associated with `token_motion.py`.
- `src/game/world_core.py` remains authoritative for legal Cell transitions, Q29 blocked movement, Q5 World exit, and the live-Token/Player non-overlap invariant.
- `src/game/token_lifecycle.py` remains responsible for Lifetime, Spawn Interval, Pending Spawn, expiry, and Scenario-supplied replacement. Q29 blocked movement is not a lifecycle removal cause.
- `gameplay_test_app.py` remains the adapter for wall-clock accumulation and visual interpolation; movement clock stays separate from Spawn Interval and Token Lifetime.
- Current fixed-sentence material remains the source of replacement word content. Future Scenario context + Player intent integration remains unimplemented research/design work.
- No Scenario Schema, Sentence Engine, SentenceData, C1/S5, Dictionary Engine, or Player Data change is authorized by Q31.

### 18.5 Implementation status

This is a design/documentation decision only. The current runtime still has stationary Token behavior in `world_core.py`, no autonomous movement component, and no Token movement clock in the Streamlit adapter. Do not describe the runtime as moving until code and tests prove it.

### 18.6 Change audit — 2026-12-02

**Instruction source:** User confirmed Q31=B (unequal probabilities) and instructed that the design and detailed documentation proceed on that basis.

**Files modified/added:**
- Added `docs/token-autonomous-movement-design.md`: detailed design for probability representation, configuration ownership, selection/outcome ordering, Q5/Q29 interactions, module boundaries, timing/interpolation, injected randomness, test matrix, implementation sequence, and unresolved balance decisions.
- Modified `docs/world-token-gameplay-invariants.md`: added this Section 18 as the current authoritative Q31 decision, superseding Section 17.3's former “withdrawn pending clarification” status and any older unresolved Q31 statements.
- Modified `docs/streamlit-gameplay-test-lab-v2.md`: aligned the Test Lab binding rules and current implementation status with Q31=B and linked the detailed movement design.

**Technical scope:** Documentation only. No Python module, class, function, signature, data structure, state transition, timer, RNG behavior, Streamlit fragment, UI control, Scenario data/schema, test, dependency, or deployment setting was changed.

**Architecture boundaries checked:** World Core, autonomous movement, Lifecycle/Encounter, Streamlit adapter, and future Scenario/context + Player-intent responsibilities are separately documented. The rejected pursuit implementation is not restored. No changes to `app.py`, Sentence Engine, SentenceData, Scenario Schema, C1/S5, Dictionary Engine, Player Data, branch name, PR base, deployment target, or main file.

**Reason and expected effect:** Turn the user's now-clear Q31=B choice into a precise implementation contract while preventing developers from guessing numeric probabilities or coupling movement to Player position, spawn timing, or Token Lifetime.

**Regression risks and mitigation:** Risks include treating unequal probabilities as movement speed, silently applying hidden percentages, changing the distribution by filtering boundary/Player cells before selection, conflating Q5 despawn with Q29 block, merging movement and lifecycle clocks, or accidentally restoring pursuit. Mitigation: explicit profile validation, fixed selection/outcome order, distinct outcome contracts, deterministic RNG tests, and the new design document.

**Validation:** Re-fetched the existing runtime files and confirmed that `world_core.py` still implements stationary Tokens and `token_lifecycle.py` has no autonomous movement loop. Documentation updates must be re-fetched and checked after commit. No Python tests are run because this cycle is documentation-only; no runtime behavior changed.

**Remaining decisions/work:** Choose exact probability percentages; confirm whether zero-probability directions are allowed; decide whether the profile is fixed per Encounter or varies by Scenario/Difficulty; decide whether it can change while a Token is active; then implement the movement component, World transitions, independent movement clock, interpolation, and tests in staged commits.


## 19. Initial 5×5 Test Lab movement profile scope — 2026-12-02

**Source:** User authorized a reasoned recommendation and asked for the boundaries to be made clear.

### 19.1 Initial profile for the current Test Lab

- Choose one preferred axis (vertical or horizontal) uniformly at Encounter initialization using the injected seeded RNG.
- Keep that preferred axis fixed for the entire Encounter; do not change it while the Token is active.
- The two directions on the preferred axis each have 30% probability.
- The two directions on the perpendicular axis each have 20% probability.
- Vertical-preferred profile: Up 30%, Down 30%, Left 20%, Right 20%.
- Horizontal-preferred profile: Up 20%, Down 20%, Left 30%, Right 30%.
- All four directions remain possible. Opposite directions have equal probabilities, so there is no persistent north/south/east/west drift.
- The profile is separate from Spawn/Lifetime `EncounterConfig`.

### 19.2 Scope and rationale

This is the initial controlled experiment for the bounded 5×5 Test Lab only. It is not a production balance decision and must not be automatically reused for larger Worlds or future 2D/3D movement.

The 60% / 40% axis split makes Q31=B observable while remaining moderate. Choosing the preferred axis once per Encounter avoids always favoring the same global axis across repeated test runs. Equal probabilities for opposite directions avoid a constant one-way compass drift.

This profile is not claimed to mathematically minimize Q5 exits. Q5 remains authoritative: select a direction from the full distribution first; if the candidate is outside World, despawn that Token and pass the World-exit cause to Lifecycle/Scenario. Never filter or renormalize directions to avoid the boundary.

### 19.3 Required Test Lab evidence

Record per Encounter:
- preferred axis and deterministic seed (where available);
- selected direction counts;
- successful in-bounds moves;
- Q29 blocked moves;
- Q5 exits, including direction and prior Token Cell;
- Player walk-over collections;
- Token active duration and number of movement events before removal/collection/expiry.

Use this evidence to assess early exits and collection difficulty before changing the profile. Do not expose hidden intent/evaluation evidence in player-facing exports.

### 19.4 Explicit boundaries

- Fixed profile for one Encounter; no mid-Encounter changes.
- No Scenario/Difficulty ownership or automatic profile switching in this first implementation.
- No Player-position-aware weighting, pursuit, pathfinding, boundary avoidance, filtering, or probability renormalization.
- No user-facing sliders or arbitrary profile editor in the first Test Lab implementation.
- No changes to Scenario Schema, Sentence Engine, SentenceData, C1/S5, Dictionary Engine, Player Data, or future Player Intent integration.
- The profile and its selection must be deterministic under the same seed and initial state.

### 19.5 Change audit — 2026-12-02

- Modified `docs/token-autonomous-movement-design.md`: defined the first 5×5 profile as 30/30/20/20 on a preferred axis selected once per Encounter, with the perpendicular axis at 20/20; documented evidence collection and non-goals.
- Modified `docs/world-token-gameplay-invariants.md`: added this Section 19 as the bounded initial profile rule, retaining Section 18 as the Q31 decision and the source of the general weighted-direction contract.
- The Test Lab summary is aligned in `docs/streamlit-gameplay-test-lab-v2.md`.
- Documentation only. No runtime code, tests, UI, Scenario Schema, dependencies, or deployment configuration changed.
- No Python tests run.
- Remaining: implement the immutable profile, Encounter-seeded axis selection, movement outcomes, and telemetry in staged commits; evaluate observed Q5 exit and collection rates before any balance revision.


## 20. Character Token & Composition architecture boundary — 2026-12-02

A new Character Token & Composition Architecture Specification v1 has been added for future design and staged implementation:
- [English Specification](character-token-composition-architecture-v1.md)
- [Thai explanatory notes](character-token-composition-architecture-notes-th.md)

### 20.1 Current World Core versus future model

The current runtime remains unchanged. The inspected implementation in src/game/world_core.py defines WordToken(token_id, text, cell), stores WordToken in WorldState.active_tokens, and creates InventoryEntry(token_id, text, acquisition_order) when Player enters the exact Token Cell. The current implementation is stationary; no autonomous Token movement event is implemented in world_core.py or token_lifecycle.py.

The future Character Token model MUST distinguish:
1. World Pickup Entity — temporary spatial/gameplay object with location and lifecycle.
2. Character Definition — reusable visible grapheme definition.
3. Character Instance — uniquely identified acquired character.
4. Character Occurrence — use of one acquired instance in one composition.

Do not retrofit these concepts into current WordToken/InventoryEntry runtime as part of the architecture document update. Any future integration requires an explicit adapter/migration and regression tests.

### 20.2 Protected boundaries

- World movement/lifecycle design continues independently; the new architecture does not redefine Q5, Q29, Q30, Q31, the 5×5 profile, or Token movement cadence.
- Character Composition occurs in a separate Workspace, not in World.
- Required / Alternative / Decoy belongs to Scenario/Encounter-specific source records, not reusable Character Definitions.
- Character Composition does not infer words, grammatical roles, particle hosts, or correctness.
- Text Span is player-authored grouping, not Lexical Occurrence or GiNZA Chunk.
- Both composition modes share one output contract and a future explicit Construction adapter.
- Sentence Engine, SentenceData, Scenario Schema v1, Construction contracts, C1/S5, Dictionary Engine, Player Data, protected app.py, deployment target, and Streamlit main file remain unchanged.

### 20.3 Change audit — 2026-12-02

- Added this Section 20 to record the new architecture boundary and distinguish current WordToken runtime facts from future Character Token concepts.
- No runtime code, tests, dependencies, Scenario Schema, SentenceData, Construction, C1/S5, app.py, or deployment configuration changed.
- No Python tests run; documentation-only.
- Remaining: CT-0 compatibility review; CT-1 Unicode policy and contracts; isolated implementation only after its tests and review are ready.


## 21. Runtime delivery record — 2026-12-02

This section supersedes earlier historical implementation-status statements that said autonomous Token movement was still absent. Those statements describe the state before the runtime implementation and are retained for provenance.

### 21.1 Current binding runtime behavior

- `src/game/autonomous_token_motion.py` implements independent cardinal Token movement using the approved 30/30/20/20 preferred-axis profile, with the preferred axis chosen once per Encounter through injected seeded randomness.
- The engine selects from all four directions first, then applies the selected destination to Q5/Q29/normal-move outcomes. It does not inspect Player position for steering, filter directions, renormalize probabilities, chase, or pathfind.
- Q29=B remains a blocked movement event: retain the prior Token Cell and continue Lifetime normally; no despawn, collection, or replacement request.
- Q5 remains a World-exit despawn with a separate pending replacement request. It is not a Q29 collision.
- `gameplay_test_app.py` connects the movement engine to an elapsed-wall-clock accumulator and keeps movement calls separate from Lifecycle calls.
- The current board presentation remains Cell-snapped. Continuous interpolation is still outstanding and must not alter authoritative Cell-based simulation.

### 21.2 Telemetry delivery

- `src/game/motion_telemetry.py` aggregates the event log without mutating game state.
- The Test Lab displays and exports direction counts, successful moves, Q29 blocks, Q5 exits by direction/prior Cell, walk-over collections, and per-Token active duration and movement-event count.
- Token identity and terminal-duration metadata are captured at spawn, movement, expiry, and collection boundaries so terminal events are not lost when the active Token is removed from the current World snapshot.
- Telemetry remains separate from Scenario generation, Player Intent, Language Evaluation, and hidden evaluation evidence.

### 21.3 Validation boundary

- Pre-telemetry baseline: PR #30 head `19724d890151aa3803fe7afe09967db7f0f4fb9c`; Full Repository workflow `46836503345` passed **507 tests**.
- The telemetry change adds one pure aggregator, one focused test module, and a Test Lab adapter/export update. Its own CI result must be checked separately.
- No change to `app.py`, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, Dictionary Engine, Player Data, deployment target, or PR base is part of this telemetry slice.


## 22. Continuous Token presentation invariants — 2026-12-02

- `src/game/token_motion_presentation.py` derives a transient animation descriptor from the movement event log; it has no authority to change World or Lifecycle state.
- The authoritative Token position remains an integer Cell in `WorldState`. The browser animates only the visual marker between Cells over 450 ms; the logical cadence remains 2 seconds per movement event.
- The event timestamp is the stable animation origin across 250 ms Streamlit fragment refreshes. Refresh frequency does not change movement selection, movement cadence, or World outcomes.
- MOVED animates from the recorded prior Cell to destination Cell only when the same Token ID is still active.
- Q29 BLOCKED_BY_PLAYER has no animation and retains the previous Cell.
- Q5 EXITED_WORLD may animate the marker beyond the boundary and fade it out only when no replacement Token is active. The World removal is already authoritative before the visual exit.
- A collected, expired, or replaced Token cannot continue an obsolete animation. Intermediate visual coordinates are never collision or collection coordinates.
- Player movement controls call the existing `move_player_in_runtime`; collection still requires exact equality with the Token's logical Cell.
- Test Lab visual rendering uses a separate Streamlit HTML component. No movement logic was added to the browser layer.
- Automated validation on `328c82012c0ac9db930def60f58ff0d24d14de78`: Full Repository 511 passed (run 46839163991), Character Token Foundation 153 passed (run 46839164053), Gameplay Test Lab 30 passed (run 46839164022).
- Manual browser verification on the target Streamlit deployment remains a separate required check.
