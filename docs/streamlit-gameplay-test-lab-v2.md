# Streamlit Gameplay Test Lab — Real-time Prototype

## Deployment target

- Branch: `streamlit-gameplay-realtime-v3`
- Main file: `gameplay_test_app.py`
- Runtime: Python 3.14.6
- Framework: native Streamlit widgets, Session State, and timed fragments
- This is a separate test branch. It does not replace `app.py`, overwrite the earlier deployment branch, or merge into `main`.

## Real-time behavior

- The game starts with one Token already spawned on the board.
- The board refreshes automatically. The gameplay adapter advances one logical lifecycle step per elapsed wall-clock second.
- Token movement toward the player advances automatically by one cardinal cell per second and stops in the existing eight-neighbor stop zone.
- Token lifetime and Spawn Interval are configured and displayed in seconds. The adapter currently maps one engine tick to one elapsed second; the engine's internal tick-based contract is unchanged.
- The initial Token Lifetime is 30 seconds. The initial Spawn Interval is 5 seconds (a test fixture value, not an approved production balance value).
- The first test fixture uses the Top/Bottom opposite spawn pair. The existing project decision says the first prototype uses two opposite sides but has not permanently selected which pair; this is a test-lab default only.
- A single active Token and at most one pending spawn remain enforced by the existing lifecycle engine.
- Collection still requires the player to walk onto the exact Token cell. The player moves in four cardinal directions only.

## Settings

The sidebar exposes only player-comprehensible settings:
- Scenario
- Spawn Interval (seconds)
- Token Lifetime (seconds)

Placement retry limits and internal tick terminology are hidden from the player-facing test interface. Changing Scenario or either timing setting starts a fresh run so the active runtime uses the selected values.

## Visual behavior

- Player and Token cells use distinct high-contrast button styles.
- Disabled board cells retain full visual opacity so the Player and Token are not washed out.
- Board controls use compact square cells intended to fit alongside Encounter status and Inventory.

## Export and persistence

The JSON export records player-visible actions and state snapshots. It excludes hidden intent, accepted answers, and evaluation evidence. Logs remain in Streamlit Session State and are not durable across browser sessions or server restarts.

## Deliberate exclusions

- No changes to `app.py`.
- No merge into `main`.
- No Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, or Dictionary Engine changes.
- No login, database, cross-session persistence, telemetry, or persistent score.
- No obstacle model or claim that Q27 restricted-terrain escape-path safety is implemented.
- This remains a World/Token gameplay test prototype, not the completed Challenge/Guided sentence-construction game.
