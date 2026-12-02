# Token Autonomous Movement — Weighted Direction Design

**Status:** Approved direction-selection model; detailed runtime design, not yet implemented  
**Decision date:** 2026-12-02  
**Applies to:** World/Token Test Lab on `streamlit-gameplay-realtime-v3`, PR #30  
**Related canonical record:** [World / Token Gameplay — Canonical Rules and Change-Control Record](world-token-gameplay-invariants.md)  
**Related Test Lab:** [Streamlit Gameplay Test Lab](streamlit-gameplay-test-lab-v2.md)

## 1. Purpose

Define how a Word Token moves autonomously on the current bounded Cell-based World after the user confirmed Q31=B: the four cardinal directions do not need to have equal selection probabilities.

This design deliberately separates:
- selecting a direction;
- applying the selected direction to authoritative World state;
- handling Player-cell and World-boundary outcomes;
- Token Lifetime and replacement scheduling;
- movement timing; and
- visual interpolation.

The purpose is not to make Tokens pursue the Player. The Player remains responsible for walking to collect the moving Token.

## 2. Decision status and evidence

### 2.1 Confirmed by the user

- **Q31 = B:** direction selection uses unequal probabilities. The four directions are not required to be 25% each.
- Token movement remains autonomous and independent of Player position, Player input, and Player direction.
- Only Up, Down, Left, and Right are eligible directions. No diagonal movement.
- One movement event selects one direction and attempts at most one Cell of movement.
- Initial movement cadence remains one Cell movement event every 2 seconds for the current 5×5 prototype.
- The cadence is not a final speed decision for larger or future open Worlds.
- Q2=C remains in force: presentation may interpolate continuously, but authoritative position and gameplay outcomes remain Cell-based.
- Q5 remains in force: a selected destination outside the bounded World removes/despawns that Token; Scenario/Encounter supplies replacement according to its lifecycle rules.
- Q29=B remains in force: a selected destination equal to the Player's exact Cell blocks that movement event. The Token stays in its previous Cell, remains active, and keeps aging normally. No collection, despawn, or replacement request occurs.
- Player movement onto the Token's exact Cell remains the only walk-over collection action.
- A Token does not block Player movement.

### 2.2 Decisions made for the first 5×5 Test Lab profile

The user authorized the assistant to define a clear initial scope and recommended starting values after Q31=B. The following is the **proposed initial Test Lab profile**, not a permanent production balance rule:

- Each Token Encounter uses one preferred axis: vertical or horizontal.
- The preferred axis is selected uniformly at Encounter initialization using the injected seeded RNG, then remains fixed for that Encounter.
- The two directions along the preferred axis each receive **30%**.
- The two directions along the perpendicular axis each receive **20%**.
- Therefore, for a vertical-preferred Encounter: Up 30%, Down 30%, Left 20%, Right 20%.
- For a horizontal-preferred Encounter: Up 20%, Down 20%, Left 30%, Right 30%.
- All four directions remain possible. Opposite directions have equal probability, so this profile creates an axis preference without a constant north/south/east/west drift.
- The profile is fixed for the Encounter and is not changed while its Token is active.
- This profile applies only to the current bounded 5×5 Test Lab experiment. It is not a final value for larger Worlds, production Scenarios, or future 2D/3D movement.

Why this starting profile:
1. It satisfies Q31=B with visibly unequal per-direction probabilities.
2. Equal probabilities within each opposite pair avoid a persistent one-way compass drift.
3. Randomly choosing the preferred axis per Encounter avoids always privileging the same world axis across repeated test sessions.
4. The modest 60% / 40% axis split is a controlled experiment rather than an extreme directional bias.
5. It preserves the approved Q5 rule: a selected out-of-bounds destination still despawns the Token. The selector must not secretly avoid edges by filtering or renormalizing directions.

This is an initial experiment to collect evidence, not a claim that 30/20 is mathematically optimal for Q5. The Test Lab must record Q5 exits by direction, Token active duration, successful collections, Q29 blocked moves, and total movement events so the profile can be evaluated rather than guessed.

### 2.3 Still not decided

- Whether later Scenario/Difficulty systems should choose among multiple approved profiles.
- Whether larger Worlds should use a different profile or a different movement model.
- Whether future context or Player Intent should ever influence movement probabilities. This is not implied by the current decision.
- Final production balance values.

Do not infer any of these from Q31=B.

## 3. Recommended model

### 3.1 Direction probability profile

Represent the direction-selection distribution as four explicit values:

| Direction | Probability |
|---|---:|
| Up | configured value |
| Down | configured value |
| Left | configured value |
| Right | configured value |
| **Total** | **100%** |

Validation requirements proposed for the first implementation:
1. All four direction keys must be present exactly once.
2. Each value must be a finite, non-negative numeric value.
3. The sum must equal 100% within a documented numeric tolerance, or use integer basis points summing to 10,000 to avoid floating-point ambiguity.
4. Reject missing, duplicate, unknown, negative, non-finite, or invalid-total configurations at construction time.
5. Do not silently replace an invalid profile with equal 25% probabilities.
6. Do not hide a directional bias in a module-level constant.

**Recommended implementation representation:** integer basis points (10,000 = 100%). This makes validation exact and keeps the data independent from Python floating-point rounding. For example, 4,000 / 2,000 / 2,000 / 2,000 represents 40% / 20% / 20% / 20%. This is an illustration of the representation only, not an approved gameplay profile.

Whether a direction may intentionally receive zero probability remains to be confirmed. The safest initial policy is to require all four values to be greater than zero so all four cardinal directions remain possible; if the user later wants a direction disabled, that should be an explicit policy change and test case.

### 3.2 Profile ownership

For the current Test Lab, keep the movement profile in an explicit movement configuration object (proposed name: `TokenMotionConfig`), separate from the existing spawn/lifetime `EncounterConfig`.

Rationale:
- Direction selection is a movement responsibility, not a spawn-placement or Token-Lifetime responsibility.
- The existing `EncounterConfig` currently describes Spawn Interval, Token Lifetime, placement attempts, and spawn sides. Adding direction probabilities there would couple two independent systems.
- The current Scenario Schema must not be changed merely to introduce this Test Lab movement profile.
- A future Scenario/Difficulty system may provide or select a profile through an adapter, but that relationship is not approved or implemented by Q31 alone.

For now, require the caller/Test Lab adapter to provide a complete explicit profile. Do not silently assume Scenario or Difficulty controls it.

## 4. Direction selection and movement outcome pipeline

Each scheduled movement event should follow this order:

1. Confirm that an active Token exists and its movement interval has elapsed.
2. Read the active movement profile.
3. Use the injected random-number generator to select exactly one direction according to the configured probabilities.
4. Calculate the candidate destination exactly one Cell away from the Token's current Cell.
5. Classify the candidate against the authoritative World:
   - candidate outside World → apply Q5;
   - candidate equals Player Cell → apply Q29;
   - otherwise → move Token to candidate Cell.
6. Emit a typed movement outcome for the caller/adapter.
7. Do not ask the lifecycle engine to reset or extend Token Lifetime because of an ordinary move or a Q29-blocked move.
8. Advance the movement clock according to its own cadence; do not derive it from Player input or the Spawn Interval.

**Important:** select the direction from the complete configured four-direction distribution before applying the World outcome. Do not first remove directions that are currently blocked or out of bounds and then renormalize the remaining probabilities. Filtering candidates would silently change the user's configured distribution according to Token position and could suppress the already-approved Q5/Q29 outcomes.

## 5. Required outcomes

| Outcome | Authoritative state transition | Lifecycle consequence |
|---|---|---|
| In-bounds empty Cell | Token changes to the candidate Cell | No replacement |
| Player's exact Cell (Q29=B) | Reject this movement event; Token stays in its previous Cell | No despawn, collection, or replacement request; Lifetime continues |
| Outside World (Q5) | Remove/despawn the moving Token | Emit a World-exit cause for Scenario/Encounter replacement handling |
| Player walks onto Token Cell | Player moves into the Token Cell and collects it | Normal collection; distinct from Token movement |

A blocked Q29 event is not a collision that damages, consumes, or collects either entity. It only means that this one Token movement event does not change the Token's Cell.

A Q5 World-exit event is not a blocked move. Do not bounce, wrap, reverse, or reroll the same Token's direction to keep it alive.

## 6. Architecture boundaries

### 6.1 Proposed responsibilities

- **Token autonomous movement component** (proposed new module: `src/game/token_autonomous_motion.py`):
  - owns the direction probability profile and injected RNG selection;
  - selects one cardinal direction per due movement event;
  - calculates the one-Cell candidate;
  - returns an explicit outcome;
  - contains no Player-targeting, pursuit, pathfinding, or vocabulary-selection behavior.

- **World Core — `src/game/world_core.py`:**
  - remains the authority for valid Cells and immutable World transitions;
  - applies a legal in-bounds Token move;
  - rejects a Token destination equal to the Player Cell under Q29;
  - removes a Token that exits the bounded World under Q5, or exposes an equivalent explicit transition primitive;
  - preserves the invariant that a live Token cannot occupy the Player's Cell.

- **Token Lifecycle — `src/game/token_lifecycle.py`:**
  - continues to own Token Lifetime, Spawn Interval, Pending Spawn, expiry, and replacement coordination;
  - receives a distinct World-exit/despawn cause from movement;
  - does not treat Q29 blocked movement as Token removal;
  - selects replacement text only from the currently supplied fixed sentence under the current-stage rules and current game/Player status;
  - does not generate arbitrary vocabulary.

- **Streamlit adapter — `gameplay_test_app.py`:**
  - owns wall-clock accumulation and scheduling calls;
  - keeps movement cadence separate from Spawn Interval and Token Lifetime;
  - passes configuration and injected RNG/seed into the engine;
  - renders interpolation without changing authoritative Cell state;
  - does not implement movement rules inside UI callbacks or fragments.

- **Future Scenario + Player Intent path:**
  - may later supply contextual Token material and a suitable movement profile;
  - must consider both Scenario context and Player intent for future Token selection;
  - remains future design/research. Do not change Scenario Schema or claim this integration exists now.

### 6.2 Do not reuse the rejected pursuit behavior

The old Manhattan pursuit implementation was rejected and its old `token_motion.py` must not be restored. If a new movement module is introduced, it must implement only the autonomous weighted-direction contract above. It must not contain a path toward the Player or inspect Player position when selecting a direction.

World Core may inspect Player Cell only after direction selection to apply Q29's exact-Cell block rule. That post-selection safety outcome is not pursuit or Player-aware direction selection.

## 7. Timing and interpolation

- The current prototype movement interval remains 2 seconds per logical movement event.
- Movement timing is independent of:
  - Player input frequency;
  - Spawn Interval;
  - Token Lifetime; and
  - the number of Streamlit reruns.
- The adapter must accumulate elapsed wall-clock time and issue due movement events without losing elapsed time during reruns.
- If the app can accumulate more than one due event between renders, the adapter must process elapsed events deterministically and stop processing if the Token is removed or collected.
- Q2=C permits visual interpolation between authoritative Cell states. Interpolation is presentation only; it must never make an intermediate visual coordinate collectible or valid as a World Cell.
- A Q29-blocked event has no destination Cell transition to interpolate toward.
- Exact interpolation easing, animation duration, and how a Q5 exit is visually presented are implementation details to decide during runtime work; they must not alter the logical outcome.

## 8. Randomness and reproducibility

- Inject a `random.Random` instance or a narrow compatible RNG interface. Do not instantiate hidden global randomness inside the movement engine.
- The same seed + same initial state + same movement profile must produce the same sequence of selected directions and outcomes.
- Tests must assert exact selected direction/outcome with controlled RNG or deterministic stubs; statistical tests may supplement but must not replace deterministic contract tests.
- Production randomness must not depend on Player position, Player direction, Player input, or a shortest-path calculation.

## 9. Test plan required before runtime integration

### Configuration validation
1. Valid unequal profile is accepted.
2. Four values summing to the required total are accepted.
3. Missing direction is rejected.
4. Unknown/duplicate direction is rejected.
5. Negative, non-finite, or invalid-total values are rejected.
6. Invalid profile does not silently fall back to uniform probability.

### Direction selection
7. Injected RNG selects the expected direction deterministically.
8. One event selects exactly one cardinal direction.
9. Every direction is represented in the profile; no diagonal outcome can be produced.
10. The same seed/config/state reproduces the same sequence.
11. Direction selection is unchanged when Player position changes but Token position and RNG sequence are held constant.

### World outcomes
12. In-bounds candidate moves exactly one Cell.
13. Candidate equal to Player Cell is blocked; Token remains in its prior Cell and remains active.
14. Q29 block does not reset, pause, extend, or consume Token Lifetime.
15. Candidate outside World despawns the Token under Q5 and emits a distinct exit cause.
16. Q5 does not bounce, wrap, reverse, or reroll the same Token.
17. Player walk-over collection remains separate and unchanged.
18. Token remains non-blocking to Player movement.

### Clock and adapter
19. One due event occurs per 2-second interval at the current prototype default.
20. Movement clock is independent of Spawn Interval and Token Lifetime.
21. Streamlit reruns do not accelerate movement.
22. Multiple elapsed intervals are accounted for deterministically.
23. Interpolation never changes logical Cell, collision, or collection results.

### Regression / architecture
24. No pursuit/pathfinding code or dependency is introduced.
25. No Scenario Schema, Sentence Engine, SentenceData, C1/S5, Dictionary Engine, `app.py`, deployment target, or PR base changes are introduced.
26. Current one-active-Token / one-Pending-Spawn prototype limits remain intact.
27. Q5, Q29, Q30 replacement behavior remains distinguishable.

## 10. Implementation sequence

1. Add and unit-test the immutable direction probability profile and movement configuration.
2. Add a pure/deterministic direction selector using injected RNG.
3. Add World Core Token transition primitives for normal movement, Q29 blocked movement, and Q5 World exit.
4. Add a movement event/result contract with distinct outcomes; keep replacement scheduling outside the movement selector.
5. Add a separate movement clock to the runtime/adapter without merging it into Lifecycle clocks.
6. Integrate visual interpolation after authoritative movement tests pass.
7. Add Test Lab controls only if the user approves exposing the probability profile; do not add arbitrary tuning controls by default.
8. Run focused World/Token tests and the full applicable suite; record exact results in the canonical change audit.

Do not implement all stages as one opaque change. Each stage must preserve the existing PR/branch and receive a file-by-file change audit.

## 11. Remaining decisions before final balance or broader Scenario integration

The initial Test Lab profile is now defined in Section 2.2. The following remain open and must not be invented during implementation:

- Whether later Scenario/Difficulty systems should select from multiple profiles.
- Whether larger Worlds need a different profile or movement model.
- Whether future Scenario context or Player Intent should ever influence movement probabilities.
- Final production balance values after enough Test Lab evidence has been collected.

The first Test Lab implementation must use the Section 2.2 profile exactly, keep it fixed during an Encounter, and record Q5/Q29/collection outcomes. Do not add user-facing sliders or profile editors in this first implementation unless separately requested.

## 12. Change status

This document records a design decision and proposed technical architecture only. It does **not** implement Token movement. At the time of writing:
- `src/game/world_core.py` still describes/implements stationary Tokens and Player movement/collection only;
- `src/game/token_lifecycle.py` still handles spawn/lifetime scheduling and contains no autonomous Token movement event;
- `gameplay_test_app.py` has no autonomous Token movement loop;
- no movement-profile schema, movement clock, or interpolation engine has been added.

Any later code implementation must update this status and the canonical change audit in the same work cycle.


## 13. Initial 5×5 Test Lab profile scope — 2026-12-02

**Instruction source:** User agreed that the assistant should make a reasoned recommendation and define the boundaries clearly.

### 13.1 Initial profile

Use an axis-balanced, non-uniform profile:
- Select preferred axis (vertical or horizontal) uniformly once at Encounter initialization using the injected seeded RNG.
- Keep the selected axis fixed for the entire Encounter.
- Preferred-axis directions: 30% each.
- Perpendicular-axis directions: 20% each.
- Vertical profile: Up 30%, Down 30%, Left 20%, Right 20%.
- Horizontal profile: Up 20%, Down 20%, Left 30%, Right 30%.
- All four directions remain non-zero and possible.
- Opposite directions have equal probabilities. This avoids a fixed compass-direction drift.
- Do not change the profile while a Token is active.

### 13.2 Scope and rationale

This is a controlled first experiment for the bounded 5×5 Test Lab only. It is not a production balance decision and must not be copied automatically to larger Worlds or future 2D/3D movement.

The 60% / 40% axis split gives Q31=B a meaningful but moderate effect. Randomly choosing the preferred axis per Encounter avoids a permanent global preference for vertical or horizontal movement. Equal opposite-direction weights avoid a constant directional drift along one compass direction.

This is not claimed to minimize Q5 exits mathematically. Q5 remains authoritative: after direction selection, an out-of-bounds candidate despawns the Token. Do not filter or renormalize directions to avoid an exit.

### 13.3 Required evidence collection

For each Encounter/Test Lab run, record enough aggregate telemetry to evaluate the profile:
- selected direction counts;
- successful in-bounds movement counts;
- Q29 blocked movement counts;
- Q5 exits, including exit direction and Token Cell before exit;
- Player walk-over collections;
- Token active duration and number of movement events before removal/collection/expiry;
- selected preferred axis and deterministic seed (where available).

Use these observations to assess whether the profile causes undesirable early exits or makes Tokens too difficult/easy to collect. Do not expose telemetry containing hidden intent/evaluation evidence in the player-facing JSON export.

### 13.4 Implementation constraints

- Preferred axis is selected once per Encounter, not once per movement event.
- The profile is immutable during the Encounter.
- The same seed and initial state must reproduce preferred axis and movement sequence.
- Keep profile configuration separate from Spawn/Lifetime `EncounterConfig`.
- No Scenario Schema, Difficulty model, Player Intent, or Dictionary dependency is added.
- No sliders or arbitrary profile controls in the first Test Lab implementation.
- The movement selector still selects from the full four-direction profile before Q5/Q29 outcome handling.

### 13.5 Change audit — 2026-12-02

- Modified `docs/token-autonomous-movement-design.md`: replaced unresolved initial percentage/profile scope with the bounded 5×5 starting experiment; documented 30/30/20/20 or 20/20/30/30 according to an Encounter-seeded preferred axis; fixed the profile for the Encounter; added rationale, telemetry requirements, and explicit non-goals.
- No runtime code, tests, Scenario Schema, UI, dependencies, or deployment settings changed.
- No Python tests run; documentation-only.
- Remaining: implement the exact profile selection/configuration contract and telemetry in staged runtime work, then evaluate measured Q5 exit and collection rates before changing balance.


## 14. Future Character Token architecture boundary — 2026-12-02

The project has approved a separate Character Token & Composition architecture for design/planning. See:
- [Character Token & Composition Architecture Specification v1](character-token-composition-architecture-v1.md)
- [Thai explanatory notes](character-token-composition-architecture-notes-th.md)

This movement document describes the current Test Lab's WordToken runtime and the autonomous movement requirement for that prototype. It does not define the future Character Instance model.

For future integration, distinguish:
- **World Pickup Entity:** the spatial object whose Cell, movement, lifetime, and collection are governed by World/Token runtime.
- **Character Instance:** the uniquely identified acquired character yielded by a successful pickup.
- **Character Definition:** the reusable grapheme definition referenced by the acquired instance.

The current implementation still represents the pickup and acquired inventory item using WordToken/InventoryEntry directly. Do not claim this future separation is implemented. Do not change movement, lifecycle, or World Core as a side effect of adding the Character Token architecture. A later CT-6 integration must specify the conversion contract and test Q5/Q29/Q30 lifecycle compatibility.

**Change audit — 2026-12-02**
- Appended the future Character Token boundary to distinguish this WordToken movement design from the new architecture.
- No runtime code, tests, dependencies, UI, Scenario Schema, SentenceData, Construction, C1/S5, app.py, or deployment settings changed.
- No Python tests run; documentation-only.
- Remaining: implement movement in its separately scoped runtime phase; design Pickup-to-Character-Instance adapter at CT-6.


## 14. Runtime implementation status — 2026-12-02

This section supersedes the historical pre-implementation status in Section 12 while preserving it as a record of the design stage.

### 14.1 Delivered

- Runtime module: `src/game/autonomous_token_motion.py`.
- Immutable `TokenMotionConfig` and `TokenMotionState`; seeded preferred-axis selection once per Encounter.
- Initial Test Lab profile: vertical preference = Up 30%, Down 30%, Left 20%, Right 20%; horizontal preference = Up 20%, Down 20%, Left 30%, Right 30%.
- Injected RNG samples from the complete four-direction distribution before applying World outcomes.
- Typed outcomes distinguish waiting, no active Token, normal movement, Q29 Player-cell block, and Q5 World exit.
- `gameplay_test_app.py` connects movement to the real-time accumulator while keeping movement and Lifecycle as separate engine calls.
- Added pure Encounter telemetry in `src/game/motion_telemetry.py`, with focused tests in `tests/test_character_autonomous_token_telemetry.py`.

### 14.2 Remaining

- Continuous visual interpolation is not yet implemented. The Streamlit board currently renders authoritative Cell positions directly.
- Run and inspect focused telemetry/movement tests and the full repository suite on the updated PR head.
- Validate the Test Lab manually in the target Streamlit deployment after CI; deployment validation is not implied by GitHub Actions success.

### 14.3 Change boundary

Telemetry is a read-only summary of the player-visible event log. It records direction selections, in-bounds moves, Q29 blocks, Q5 exits (direction and prior Cell), walk-over collections, and per-Token active duration/movement-event count. It does not mutate simulation state or include hidden intent/evaluation evidence.

The baseline PR #30 head before telemetry was `19724d890151aa3803fe7afe09967db7f0f4fb9c`; Full Repository workflow `46836503345` passed **507 tests**. This baseline must not be presented as post-telemetry validation.


## 15. Continuous visual interpolation delivered — 2026-12-02

This section supersedes Section 14.2's earlier statement that continuous interpolation remained outstanding.

### 15.1 Presentation contract

- Added `src/game/token_motion_presentation.py` as a pure adapter from the latest movement event to a short-lived animation descriptor.
- The authoritative Token position remains the discrete `WorldState` Cell. The presentation adapter never writes to World, Token Lifecycle, Token Motion, collision, collection, or spawn state.
- The Test Lab renders the 5×5 board in a sandboxed Streamlit HTML component. Browser `requestAnimationFrame` interpolates the visual marker between the event's `motion_from_cell` and `motion_to_cell`.
- Animation duration is 450 ms with smoothstep easing. The logical movement cadence remains one Cell every 2 seconds.
- The animation uses the event's UTC timestamp as its stable start time. A 250 ms Streamlit fragment refresh recomputes the same absolute animation phase instead of restarting movement from zero.

### 15.2 Outcome-specific behavior

- `MOVED`: animate the same active Token ID from its prior Cell to its new Cell.
- `BLOCKED_BY_PLAYER` (Q29): do not animate; the Token remains at its authoritative prior Cell.
- `EXITED_WORLD` (Q5): animate the visual marker one Cell beyond the World boundary while fading it out. The Token has already been removed by the authoritative World transition.
- If a Token is collected, expired, or replaced, stale animation metadata is ignored by matching the active Token ID. An exit animation is shown only when no replacement Token is active.
- Player collection remains exact-Cell walk-over. Intermediate visual coordinates never become collectible or valid World Cells.

### 15.3 Test Lab controls

- The board is now a dedicated visual surface; Player movement is exposed through Up/Down/Left/Right controls beside it. The controls still call the existing `move_player_in_runtime` operation and preserve boundary disabling and exact-Cell collection semantics.
- Added `tests/gameplay/test_token_motion_presentation.py` with nine deterministic tests covering normal movement, completed animation, stale Token IDs, Q29, Q5, empty events, timezone validation, coordinate validation, and clock validation.

### 15.4 Validation on exact PR head

Commit: `328c82012c0ac9db930def60f58ff0d24d14de78`.

- Full Repository Test Suite: **511 tests passed** — [run 46839163991](https://github.com/hinoki-jp/fixed1/actions/runs/46839163991).
- Character Token Foundation: **153 tests passed** — [run 46839164053](https://github.com/hinoki-jp/fixed1/actions/runs/46839164053).
- Streamlit Gameplay Test Lab: **30 tests passed** — [run 46839164022](https://github.com/hinoki-jp/fixed1/actions/runs/46839164022); application compile check passed.
- All three workflows completed successfully on the exact commit above.

### 15.5 Remaining verification boundary

The implementation and automated validation are complete. A manual visual check in the target Streamlit deployment is still required to confirm browser rendering, responsive sizing, and animation smoothness in the deployed environment. Do not describe that deployment check as complete until it has actually been performed.
