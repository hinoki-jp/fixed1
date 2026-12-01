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
- Moves only in the four cardinal directions; no diagonal movement.
- Does not block Player movement.
- Does not collect itself. Collection remains Player-driven: the Player must enter the exact Cell occupied by the Token.
- Merely being adjacent to a Token does not collect it.
- Token Lifetime may expire/remove it; expiration is separate from movement.

### Token — unresolved source detail
- The exact autonomous route/trajectory, direction-selection algorithm, and movement cadence are not present in the conversation records currently retrievable.
- Do not infer that it moves toward the Player from the old token_motion.py; that module was an assistant-authored implementation and is not evidence of user approval.
- Do not invent a random walk, fixed lane, straight-line crossing, edge-to-edge path, speed, or animation cadence without source-backed approval.

### Player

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
| Q2 | C: hybrid of continuous animation and Cell-based calculation/collection | The original question wording is unavailable. Retain the hybrid presentation/calculation distinction; it does not authorize Token pursuit of the Player. Exact autonomous route and cadence still require the original detailed answer. |
| Q3 | B + C: small group of 2–3, adjustable by difficulty; start with A | Preserve as a staged/tunable design decision; do not hard-code a permanent token count beyond the prototype's explicit one-active-Token lifecycle constraint. |
| Q4 | Start with A, then consider B/C later | Staged implementation; no later stage is automatically authorized. |
| Q5 | C: replacement Token according to Scenario | Replacement word selection must be Scenario-supplied; lifecycle must not invent vocabulary. |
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

1. Token Cell is unchanged by elapsed-time updates.
2. No Token pursuit/pathfinding function is called by the gameplay app.
3. All eight neighboring Cells are rejected as spawn candidates.
4. The Player Cell is rejected as a spawn candidate.
5. A Token at a safe distance can remain stationary while the Player approaches.
6. Moving adjacent to an existing Token does not collect it.
7. Moving onto the exact Token Cell collects it.
8. Token does not block Player movement.
9. Player movement is cardinal only and respects World boundaries.
10. No safe candidate leaves exactly one Pending Spawn; it does not force an unsafe spawn.
11. At most one active Token and one Pending Spawn are maintained.
12. Expiration/replacement behavior remains deterministic and does not move Tokens.
13. Q27 safety is not reported as implemented beyond the actual obstacle/connectivity model and tests available.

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
