# Gameplay Phase 2B — Token Lifecycle & Spawn Runtime

## Purpose
Add a configurable lifecycle around the immutable World Core without changing World Core, Sentence Engine, Scenario Schema v1, C1/S5 contracts, dependencies, or UI.

## Implemented behavior
- One active Token maximum in the first prototype.
- The caller advances the scheduler in logical Encounter ticks; this module does not own a wall clock or Streamlit rerun loop.
- The first Token is requested when the configured Spawn Interval is reached.
- If the interval becomes due while a Token remains active, exactly one Pending Spawn is recorded. Missed intervals do not accumulate.
- When the active Token is collected, its age resets. A pending spawn can be fulfilled on the next logical tick.
- Token age advances in logical ticks. At configured expiry, the Token is removed and a replacement spawn is attempted immediately.
- If no eligible spawn cell exists, the request remains pending and is retried on a later tick.
- Spawn candidates come from a configured pair of opposite entry sides. The first side is selected randomly; candidate cells on that side are shuffled and tried up to the configured bound before the opposite side is attempted.
- A spawn cell cannot be the player's cell or an occupied Token cell. Tokens remain non-blocking.
- Word text is supplied by the caller (e.g. from the active Scenario); this module does not generate or evaluate vocabulary.

## Configuration contract
EncounterConfig requires explicit values for spawn_interval_ticks, token_lifetime_ticks, max_position_attempts, and spawn_sides (exactly two opposite SpawnSide values).

There are intentionally no default timing or spawn-side values. Exact tuning values and the prototype's opposite side pair have not been fixed. Test fixture values verify mechanics only and are not proposed production settings.

## Deliberate boundaries
- This is a scheduler/lifecycle module, not the complete Encounter coordinator.
- Token movement remains in token_motion.py; caller decides when to advance motion relative to lifecycle ticks.
- Player movement is delegated to World Core, preserving four-direction movement and walk-over collection.
- Current World Core has no blocked-cell or obstacle model. This module does not claim Q27 restricted-terrain escape-path safety is implemented. Token cells are not treated as obstacles.
- No 5x5 hard-coding: candidates derive from GridSize.
- No wall-clock timing, animation, UI, database, persistent score, or changes to app.py.

## Test note
Unit tests use explicit fixture values only; they are not approved gameplay tuning.
