"""Real-time Streamlit gameplay test lab for the 5x5 World prototype."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import random
import time
from uuid import uuid4

import streamlit as st

from src.game.scenario_repository import ScenarioRepository
from src.game.world_core import Cell, Direction, GridSize, WorldState
from src.game.token_lifecycle import (
    EncounterConfig, SpawnRuntimeState, SpawnSide,
    advance_spawn_runtime, move_player_in_runtime,
)
from src.game.motion_telemetry import build_motion_telemetry
from src.game.autonomous_token_motion import (
    TokenMotionConfig,
    advance_token_motion,
    direction_weights,
    start_token_motion,
)

DATASET = Path(__file__).resolve().parent / "data" / "game_scenarios" / "n5_scenarios.json"
GRID = GridSize(5, 5)
MAX_POSITION_ATTEMPTS = 5  # Internal placement safeguard; not a player setting.
TOKEN_MOTION_CONFIG = TokenMotionConfig(movement_interval_ticks=2)
DEFAULT_SPAWN_INTERVAL_SECONDS = 5
DEFAULT_TOKEN_LIFETIME_SECONDS = 30
SECOND = 1.0
DIRECTION_BY_DELTA = {
    (0, -1): Direction.UP, (0, 1): Direction.DOWN,
    (-1, 0): Direction.LEFT, (1, 0): Direction.RIGHT,
}


def _snapshot(runtime: SpawnRuntimeState) -> dict:
    world = runtime.world
    active = world.active_tokens[0] if world.active_tokens else None
    return {
        "player_cell": [world.player_cell.x, world.player_cell.y],
        "active_token": (
            {
                "token_id": active.token_id,
                "text": active.text,
                "cell": [active.cell.x, active.cell.y],
            }
            if active else None
        ),
        "inventory": [
            {"text": item.text, "acquisition_order": item.acquisition_order}
            for item in world.inventory
        ],
        "elapsed_since_spawn_seconds": runtime.ticks_since_spawn,
        "pending_spawn": runtime.pending_spawn,
        "active_token_age_seconds": runtime.active_token_age_ticks,
    }


def _record_event(action: str, **details) -> None:
    runtime = st.session_state.game_runtime
    events = st.session_state.game_events
    events.append({
        "sequence": len(events) + 1,
        "at": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "state": _snapshot(runtime),
        "details": details,
    })


def _make_config(spawn_seconds: int, lifetime_seconds: int) -> EncounterConfig:
    # The lifecycle engine currently counts logical ticks. This test adapter
    # advances exactly one logical tick per elapsed wall-clock second.
    return EncounterConfig(
        spawn_interval_ticks=spawn_seconds,
        token_lifetime_ticks=lifetime_seconds,
        max_position_attempts=MAX_POSITION_ATTEMPTS,
        spawn_sides=(SpawnSide.TOP, SpawnSide.BOTTOM),
    )


def _start_game(scenario_id: str, seed: int, config: EncounterConfig, word_texts: list[str]) -> None:
    runtime = SpawnRuntimeState(
        world=WorldState(grid=GRID, player_cell=Cell(2, 2))
    )
    rng = random.Random(seed)
    # Initial spawn is immediate: mark the first interval as due and run one
    # lifecycle update before rendering the first playable frame.
    initial = SpawnRuntimeState(
        world=runtime.world,
        ticks_since_spawn=config.spawn_interval_ticks,
    )
    result = advance_spawn_runtime(initial, config, word_texts[0], rng)
    st.session_state.game_runtime = result.state
    active_token_id = result.spawned_token.token_id if result.spawned_token else None
    st.session_state.game_motion = start_token_motion(rng, active_token_id)
    st.session_state.game_rng = rng
    st.session_state.game_word_cursor = 1 if result.spawned_token else 0
    st.session_state.game_events = []
    st.session_state.game_session_id = str(uuid4())
    st.session_state.game_last_update = time.monotonic()
    st.session_state.game_signature = (scenario_id, seed, config.spawn_interval_ticks, config.token_lifetime_ticks)
    _record_event(
        "game_started",
        initial_token=result.spawned_token.text if result.spawned_token else None,
        initial_token_id=result.spawned_token.token_id if result.spawned_token else None,
    )


def _scenario_player_view(scenario) -> dict:
    lines = []
    for line in scenario.data.get("dialogue", ()):
        if str(line.get("speaker", "")).strip().casefold() == "you":
            break
        lines.append({"speaker": line["speaker"], "text": line["text"]})
    return {
        "title": scenario.title,
        "setting": scenario.data["context"]["setting"],
        "description": scenario.data["context"]["description"],
        "dialogue": lines,
    }


def _advance_real_time(config: EncounterConfig, word_texts: list[str]) -> None:
    now = time.monotonic()
    previous = st.session_state.get("game_last_update", now)
    elapsed = max(0.0, now - previous)
    accumulated = st.session_state.get("game_accumulator", 0.0) + elapsed
    runtime = st.session_state.game_runtime
    motion_state = st.session_state.game_motion
    rng = st.session_state.game_rng
    cursor = st.session_state.game_word_cursor
    while accumulated >= SECOND:
        token_text = word_texts[cursor % len(word_texts)]
        tick = advance_spawn_runtime(runtime, config, token_text, rng)
        runtime = tick.state
        if tick.spawned_token:
            cursor += 1

        pre_motion_runtime = runtime
        motion = advance_token_motion(
            runtime, motion_state, TOKEN_MOTION_CONFIG, rng
        )
        runtime = motion.runtime
        motion_state = motion.state

        event_details = {
            "spawned_text": tick.spawned_token.text if tick.spawned_token else None,
            "spawned_token_id": tick.spawned_token.token_id if tick.spawned_token else None,
            "expired_token_id": tick.expired_token_id,
            "expired_token_age_seconds": (
                config.token_lifetime_ticks if tick.expired_token_id else None
            ),
            "motion_active_duration_seconds": (
                pre_motion_runtime.active_token_age_ticks
                if motion.token_id is not None else None
            ),
            "motion_outcome": motion.outcome.value,
            "motion_direction": motion.direction.value if motion.direction else None,
            "motion_token_id": motion.token_id,
            "motion_from_cell": (
                [motion.from_cell.x, motion.from_cell.y] if motion.from_cell else None
            ),
            "motion_to_cell": (
                [motion.to_cell.x, motion.to_cell.y] if motion.to_cell else None
            ),
            "preferred_axis": motion_state.preferred_axis.value,
            "movement_events": motion_state.movement_events,
        }
        st.session_state.game_events.append({
            "sequence": len(st.session_state.game_events) + 1,
            "at": datetime.now(timezone.utc).isoformat(),
            "action": "automatic_second",
            "state": _snapshot(runtime),
            "details": event_details,
        })
        accumulated -= SECOND
    st.session_state.game_runtime = runtime
    st.session_state.game_motion = motion_state
    st.session_state.game_word_cursor = cursor
    st.session_state.game_accumulator = accumulated
    st.session_state.game_last_update = now


def _render_game(scenario, config: EncounterConfig, word_texts: list[str], seed: int) -> None:
    _advance_real_time(config, word_texts)
    runtime: SpawnRuntimeState = st.session_state.game_runtime
    player = runtime.world.player_cell
    token = runtime.world.active_tokens[0] if runtime.world.active_tokens else None

    @st.fragment(run_every="250ms")
    def live_board():
        # The fragment is the real-time game loop. The engine advances in
        # one-second logical steps; the UI refreshes more frequently for a
        # responsive timer and movement display.
        _advance_real_time(config, word_texts)
        current: SpawnRuntimeState = st.session_state.game_runtime
        current_player = current.world.player_cell
        current_token = current.world.active_tokens[0] if current.world.active_tokens else None

        board_col, info_col = st.columns((1.15, 1), gap="medium")
        with board_col:
            st.markdown("#### World · 5 × 5")
            st.caption("Player moves by input; Token moves autonomously one Cell every 2 seconds. Walk onto its exact Cell to collect it.")
            for y in range(GRID.height):
                cells = st.columns(GRID.width, gap="small")
                for x in range(GRID.width):
                    cell = Cell(x, y)
                    is_player = cell == current_player
                    is_token = current_token is not None and cell == current_token.cell
                    if is_player:
                        label, kind = "🧍\nYOU", "primary"
                    elif is_token:
                        label, kind = f"🟨\n{current_token.text}", "secondary"
                    else:
                        label, kind = "·", "tertiary"
                    direction = DIRECTION_BY_DELTA.get((x - current_player.x, y - current_player.y))
                    clicked = cells[x].button(
                        label,
                        key=f"live-cell-{scenario.scenario_id}-{x}-{y}",
                        disabled=(direction is None),
                        type=kind,
                        use_container_width=True,
                    )
                    if clicked and direction is not None:
                        active_age_before_move = current.active_token_age_ticks
                        moved = move_player_in_runtime(current, direction)
                        st.session_state.game_runtime = moved.state
                        _record_event(
                            "player_move",
                            direction=direction.value,
                            collected=[item.text for item in moved.move.collected],
                            collected_texts=[item.text for item in moved.move.collected],
                            collected_token_ids=[item.token_id for item in moved.move.collected],
                            collected_active_duration_seconds=(
                                active_age_before_move if moved.move.collected else None
                            ),
                        )
                        st.rerun(scope="fragment")

            st.caption("🧍 Player　　🟨 Token　　· Empty cell")

        with info_col:
            active = current_token
            st.markdown("#### Encounter")
            m1, m2 = st.columns(2)
            m1.metric("Token Lifetime", f"{current.active_token_age_ticks}s / {config.token_lifetime_ticks}s" if active else "—")
            m2.metric("Next Spawn", f"{current.ticks_since_spawn}s / {config.spawn_interval_ticks}s")
            st.write(f"**Active Token:** {active.text if active else 'Waiting for spawn'}")
            if active:
                st.write(f"**Token position:** ({active.cell.x + 1}, {active.cell.y + 1})")
            st.write(f"**Player position:** ({current_player.x + 1}, {current_player.y + 1})")
            motion_state = st.session_state.game_motion
            weights = direction_weights(motion_state.preferred_axis)
            st.write(
                f"**Autonomous movement:** {motion_state.preferred_axis.value.title()} axis profile · "
                f"every {TOKEN_MOTION_CONFIG.movement_interval_ticks}s · "
                f"U/D/L/R {weights[0]}/{weights[1]}/{weights[2]}/{weights[3]}%"
            )
            if current.pending_spawn:
                st.info("A new Token is waiting for a safe spawn position.")

            st.markdown("#### Inventory")
            inventory = current.world.inventory
            if inventory:
                for item in inventory:
                    st.write(f"{item.acquisition_order}. **{item.text}**")
            else:
                st.caption("No words collected yet.")

            telemetry = build_motion_telemetry(st.session_state.game_events)
            st.markdown("#### Movement Telemetry")
            direction_counts = telemetry["direction_selection_counts"]
            m1, m2, m3 = st.columns(3)
            m1.metric("In-bounds moves", telemetry["in_bounds_moves"])
            m2.metric("Q29 blocked", telemetry["q29_blocked_moves"])
            m3.metric("Q5 exits", len(telemetry["q5_world_exits"]))
            m4, m5 = st.columns(2)
            m4.metric("Player collections", telemetry["player_walk_over_collections"])
            m5.metric("Direction selections", sum(direction_counts.values()))
            st.caption(
                "U/D/L/R selections: "
                f"{direction_counts['up']}/{direction_counts['down']}/"
                f"{direction_counts['left']}/{direction_counts['right']}"
            )

            if st.button("Restart Game", key="restart-live-game", use_container_width=True):
                _start_game(scenario.scenario_id, seed, config, word_texts)
                st.session_state.game_accumulator = 0.0
                st.rerun()

            export = {
                "schema_version": "world-gameplay-test-v2",
                "session_id": st.session_state.game_session_id,
                "scenario_id": scenario.scenario_id,
                "scenario_title": scenario.title,
                "random_seed": seed,
                "time_unit": "seconds",
                "test_config": {
                    "spawn_interval_seconds": config.spawn_interval_ticks,
                    "token_lifetime_seconds": config.token_lifetime_ticks,
                    "spawn_sides": [side.value for side in config.spawn_sides],
                    "token_movement_interval_seconds": TOKEN_MOTION_CONFIG.movement_interval_ticks,
                    "preferred_axis": st.session_state.game_motion.preferred_axis.value,
                    "direction_weights_up_down_left_right": list(
                        direction_weights(st.session_state.game_motion.preferred_axis)
                    ),
                },
                "events": list(st.session_state.game_events),
                "motion_telemetry": build_motion_telemetry(st.session_state.game_events),
                "final_state": _snapshot(current),
                "note": "Player-visible gameplay log. Hidden intent and evaluation evidence are excluded.",
            }
            st.download_button(
                "Download Gameplay Log (JSON)",
                data=json.dumps(export, ensure_ascii=False, indent=2),
                file_name="world-gameplay-test-log.json",
                mime="application/json",
                use_container_width=True,
            )

    live_board()


def main() -> None:
    st.set_page_config(
        page_title="ことばの使い方ラボ | Gameplay Test",
        page_icon="🇯🇵",
        layout="wide",
    )
    st.markdown("""
    <style>
    div[data-testid="stButton"] > button {
        border-radius: 0.45rem;
        min-height: 54px;
        padding: 0.1rem 0.15rem;
        white-space: pre-wrap;
        line-height: 1.05;
        font-weight: 750;
        font-size: 0.92rem;
    }
    div[data-testid="stButton"] > button:disabled {
        opacity: 1 !important;
        cursor: default !important;
    }
    div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"]:disabled {
        background: #1558a6 !important;
        border: 2px solid #8fc5ff !important;
        color: #ffffff !important;
    }
    div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"]:disabled {
        background: #ffd43b !important;
        border: 2px solid #8a5a00 !important;
        color: #17202a !important;
    }
    div[data-testid="stButton"] > button[data-testid="stBaseButton-tertiary"]:disabled {
        color: #64748b !important;
        opacity: 0.72 !important;
    }
    div[data-testid="stMetric"] {
        padding: 0.35rem 0.45rem;
        background: rgba(120, 140, 160, 0.10);
        border-radius: 0.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

    st.title("ことばの使い方ラボ")
    st.caption("World Gameplay Test · Real-time prototype")

    try:
        scenarios = ScenarioRepository(DATASET, require_ready=True).load()
    except (OSError, ValueError) as exc:
        st.error(f"Unable to load Scenarios: {exc}")
        st.stop()

    scenario_by_id = {item.scenario_id: item for item in scenarios}
    sidebar = st.sidebar
    sidebar.header("Game Settings")
    scenario_id = sidebar.selectbox(
        "Scenario",
        options=tuple(scenario_by_id),
        format_func=lambda value: scenario_by_id[value].title,
        key="live_scenario",
    )
    spawn_seconds = int(sidebar.number_input(
        "Spawn Interval (seconds)", min_value=1, max_value=120,
        value=DEFAULT_SPAWN_INTERVAL_SECONDS, step=1,
        help="Time between Token spawn attempts.",
    ))
    lifetime_seconds = int(sidebar.number_input(
        "Token Lifetime (seconds)", min_value=1, max_value=300,
        value=DEFAULT_TOKEN_LIFETIME_SECONDS, step=1,
    ))
    seed = 2026
    config = _make_config(spawn_seconds, lifetime_seconds)
    scenario = scenario_by_id[scenario_id]
    vocabulary = scenario.data.get("vocabulary", ())
    word_texts = [item["text"] for item in vocabulary if item.get("text")]
    if not word_texts:
        st.error("This Scenario has no vocabulary for Token spawning.")
        st.stop()

    view = _scenario_player_view(scenario)
    st.subheader(view["title"])
    st.caption(f"{view['setting']} · {view['description']}")
    if view["dialogue"]:
        with st.expander("Dialogue", expanded=False):
            for line in view["dialogue"]:
                st.write(f"**{line['speaker']}:** {line['text']}")

    signature = (scenario_id, seed, spawn_seconds, lifetime_seconds)
    if st.session_state.get("game_signature") != signature:
        _start_game(scenario_id, seed, config, word_texts)
        st.session_state.game_accumulator = 0.0

    _render_game(scenario, config, word_texts, seed)


if __name__ == "__main__":
    main()
