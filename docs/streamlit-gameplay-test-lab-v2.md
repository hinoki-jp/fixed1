# Streamlit Cloud Gameplay Test Lab v2

## Deployment target

- Branch: streamlit-cloud-test-lab-v2
- Main file: gameplay_test_app.py
- Runtime: Python 3.14.6
- Framework: native Streamlit widgets and Session State
- This is a new test surface; it does not replace app.py and does not merge into main.

## What this test app exercises

- A fixed 5×5 visual board made from native Streamlit buttons.
- Player movement by clicking only one of the four cardinally adjacent Cells.
- Token movement toward the player by one cardinal Cell per explicit manual action.
- The Token stops in the existing eight-neighbor stop zone.
- Collection happens only when the player walks onto the exact Token Cell.
- Inventory records acquisition order, independently from any sentence-construction order.
- Encounter ticks advance Spawn Interval, Pending Spawn, and Token lifetime.
- Expiry attempts an immediate replacement; an unavailable placement remains pending.
- Scenario word text comes from the selected Scenario's vocabulary. The app displays only player-facing context and vocabulary text; it does not reveal communicative intent, accepted answers, or evaluation evidence.

## Important manual-step behavior

This version intentionally separates:
1. "เดิน Token เข้าหาผู้เล่น 1 ช่อง" — advances Token position only.
2. "เดินเวลา Encounter 1 Tick" — advances lifecycle time, spawn scheduling, and Token age only.
3. Clicking an adjacent board Cell — moves the player and may collect a Token.

The app does not run a wall-clock loop or animation. This keeps reruns deterministic and avoids inventing an unapproved movement cadence. It is a mechanics test harness, not the final real-time game loop.

## Test-only tuning controls

The sidebar requires the tester to choose one opposite pair of spawn sides. The current project decision specifies two opposite sides for the first prototype but does not fix which pair. The tester may choose top/bottom or left/right for a test run.

Spawn Interval, Token Lifetime, and max attempts have visible adjustable fixture values. These are test inputs only, not approved gameplay balance values. Do not copy them into production Scenario defaults without a separate design decision.

## Suggested test sequence

1. Choose a Scenario and a pair of opposite spawn sides.
2. Note the player starting at the center of the 5×5 board.
3. Advance Encounter ticks until a Token appears on a configured edge.
4. Advance Token movement one cell at a time. Confirm every step is horizontal or vertical.
5. Let the Token approach until it stops in the eight-neighbor zone.
6. Move the player using only adjacent board Cells. Passing near the Token must not collect it.
7. Walk onto the exact Token Cell and confirm the word enters Inventory.
8. Confirm Inventory acquisition order increments and is not inferred as sentence order.
9. Allow the next Spawn Interval to become due while a Token is active. Confirm one Pending Spawn only.
10. Allow a Token to expire and confirm immediate replacement is attempted.
11. Download the JSON log before closing the browser tab.

## Export and persistence

The JSON file contains player-visible actions and state snapshots only. It excludes hidden Scenario intent, accepted answers, and evaluation data. The log is held in Streamlit Session State until downloaded; it is not a durable database and does not persist across browser sessions or server restarts.

## Deliberate exclusions

- No changes to app.py.
- No merge into main.
- No Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, or Dictionary Engine changes.
- No login, database, cross-session persistence, telemetry, or persistent score.
- No obstacle model or claim that Q27 restricted-terrain escape-path safety is implemented.
- No automatic real-time Token movement, animation, or Challenge/Guided language-construction workflow.
