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

### 2.2 Not decided by Q31

Q31 confirms unequal direction probabilities, but does **not** specify:
- exact percentages for Up, Down, Left, and Right;
- whether the profile changes by Scenario, Difficulty, Token identity, or game phase;
- whether a profile can change while a Token is already active; or
- production balance values for larger Worlds.

Do not infer those details from the letter B. This design proposes an explicit, configurable profile and keeps its exact values unresolved until separately approved.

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

## 11. Open decisions before final balance or broader Scenario integration

- Exact four direction percentages for the first Test Lab profile.
- Whether all four directions must always have a non-zero probability.
- Whether a profile is fixed for an Encounter, can vary by Difficulty, or can be supplied by Scenario.
- Whether the profile may change while a Token is active.
- How the 5×5 prototype should balance the increased chance of Q5 despawn when a selected direction points outside the World.
- How future Scenario context and Player intent may influence Token content and, separately, whether they should ever influence movement probabilities.

These are not reasons to delay the architecture-level design. They are explicit boundaries that prevent a developer from inventing balance values or future Scenario behavior.

## 12. Change status

This document records a design decision and proposed technical architecture only. It does **not** implement Token movement. At the time of writing:
- `src/game/world_core.py` still describes/implements stationary Tokens and Player movement/collection only;
- `src/game/token_lifecycle.py` still handles spawn/lifetime scheduling and contains no autonomous Token movement event;
- `gameplay_test_app.py` has no autonomous Token movement loop;
- no movement-profile schema, movement clock, or interpolation engine has been added.

Any later code implementation must update this status and the canonical change audit in the same work cycle.
