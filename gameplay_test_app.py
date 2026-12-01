"""Streamlit 5x5 World Gameplay Test Lab.

This is a manual-step mechanics test harness, not the real-time production loop.
It uses native Streamlit controls and the engine-agnostic World/Token modules.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import random
from uuid import uuid4

import streamlit as st

from src.game.scenario_repository import ScenarioRepository
from src.game.world_core import Cell, Direction, GridSize, WorldState
from src.game.token_motion import move_tokens_toward_player
from src.game.token_lifecycle import (
    EncounterConfig,
    SpawnRuntimeState,
    SpawnSide,
    advance_spawn_runtime,
    move_player_in_runtime,
)

DATASET = Path(__file__).resolve().parent / "data" / "game_scenarios" / "n5_scenarios.json"
GRID = GridSize(5, 5)
DIRECTION_BY_DELTA = {
    (0, -1): Direction.UP,
    (0, 1): Direction.DOWN,
    (-1, 0): Direction.LEFT,
    (1, 0): Direction.RIGHT,
}


def _new_runtime() -> SpawnRuntimeState:
    return SpawnRuntimeState(
        world=WorldState(grid=GRID, player_cell=Cell(2, 2))
    )


def _snapshot(runtime: SpawnRuntimeState) -> dict:
    world = runtime.world
    active = world.active_tokens[0] if world.active_tokens else None
    return {
        "player_cell": [world.player_cell.x, world.player_cell.y],
        "active_token": (
            {"text": active.text, "cell": [active.cell.x, active.cell.y]}
            if active else None
        ),
        "inventory": [
            {"text": item.text, "acquisition_order": item.acquisition_order}
            for item in world.inventory
        ],
        "ticks_since_spawn": runtime.ticks_since_spawn,
        "pending_spawn": runtime.pending_spawn,
        "active_token_age_ticks": runtime.active_token_age_ticks,
    }


def _record_event(action: str, **details) -> None:
    runtime = st.session_state.world_runtime
    events = st.session_state.world_test_events
    events.append({
        "sequence": len(events) + 1,
        "at": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "state": _snapshot(runtime),
        "details": details,
    })


def _reset_run(scenario_id: str, seed: int) -> None:
    st.session_state.world_runtime = _new_runtime()
    st.session_state.world_word_cursor = 0
    st.session_state.world_rng = random.Random(seed)
    st.session_state.world_test_events = []
    st.session_state.world_test_session_id = str(uuid4())
    st.session_state.world_test_signature = (scenario_id, seed)
    _record_event("start", grid=[GRID.width, GRID.height], random_seed=seed)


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


def _build_export(scenario, config, seed: int) -> str:
    runtime = st.session_state.world_runtime
    payload = {
        "schema_version": "world-gameplay-test-v1",
        "session_id": st.session_state.world_test_session_id,
        "scenario_id": scenario.scenario_id,
        "scenario_title": scenario.title,
        "random_seed": seed,
        "test_config": {
            "spawn_interval_ticks": config.spawn_interval_ticks if config else None,
            "token_lifetime_ticks": config.token_lifetime_ticks if config else None,
            "max_position_attempts": config.max_position_attempts if config else None,
            "spawn_sides": [side.value for side in config.spawn_sides] if config else None,
        },
        "events": list(st.session_state.world_test_events),
        "final_state": _snapshot(runtime),
        "note": "Player-action log only. Hidden intent, accepted answers, and evaluation data are excluded.",
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main() -> None:
    st.set_page_config(
        page_title="ことばの使い方ラボ | World Test Lab",
        page_icon="🇯🇵",
        layout="wide",
    )
    st.markdown("""
    <style>
    div[data-testid="stButton"] > button {
        border-radius: 0.55rem;
        aspect-ratio: 1 / 1;
        min-height: 68px;
        padding: 0.15rem;
        white-space: pre-wrap;
        line-height: 1.15;
        font-weight: 650;
    }
    div[data-testid="stButton"] > button:disabled {
        opacity: 0.58;
    }
    div[data-testid="stMarkdownContainer"] h3 {
        margin-top: 0.55rem;
        margin-bottom: 0.4rem;
    }
    </style>
    """, unsafe_allow_html=True)

    st.title("ことばの使い方ラボ")
    st.caption("World Gameplay Test Lab · 5×5 Board · Manual-step prototype")
    st.info(
        "このテスト画面は、World / Token の動作を1操作ずつ確認するためのものです。"
        "リアルタイムアニメーションや Challenge / Guided の完成版ではありません。"
    )

    try:
        scenarios = ScenarioRepository(DATASET, require_ready=True).load()
    except (OSError, ValueError) as exc:
        st.error(f"โหลด Scenario ไม่สำเร็จ: {exc}")
        st.stop()

    scenario_by_id = {item.scenario_id: item for item in scenarios}
    sidebar = st.sidebar
    sidebar.header("Test Configuration")
    scenario_id = sidebar.selectbox(
        "Scenario",
        options=tuple(scenario_by_id),
        format_func=lambda value: scenario_by_id[value].title,
        key="world_test_scenario",
    )
    seed = int(sidebar.number_input(
        "Random seed", min_value=0, max_value=2_147_483_647,
        value=2026, step=1,
        help="ใช้ seed เดิมเพื่อทำซ้ำผลการสุ่มเดิม",
    ))
    sidebar.markdown("**ค่าด้านล่างเป็นค่าทดลองใน Test Lab เท่านั้น**")
    spawn_interval = int(sidebar.number_input(
        "Spawn Interval (ticks)", min_value=1, max_value=100,
        value=5, step=1,
    ))
    token_lifetime = int(sidebar.number_input(
        "Token Lifetime (ticks)", min_value=1, max_value=200,
        value=12, step=1,
    ))
    max_attempts = int(sidebar.number_input(
        "จำนวนครั้งลองตำแหน่งต่อด้าน", min_value=1, max_value=25,
        value=5, step=1,
    ))
    side_labels = ("ยังไม่เลือก", "ด้านบน–ด้านล่าง", "ด้านซ้าย–ด้านขวา")
    side_choice = sidebar.selectbox("คู่ด้านที่ใช้เกิด Token", side_labels, index=0)
    side_pairs = {
        "ด้านบน–ด้านล่าง": (SpawnSide.TOP, SpawnSide.BOTTOM),
        "ด้านซ้าย–ด้านขวา": (SpawnSide.LEFT, SpawnSide.RIGHT),
    }
    selected_sides = side_pairs.get(side_choice)
    config = (
        EncounterConfig(
            spawn_interval_ticks=spawn_interval,
            token_lifetime_ticks=token_lifetime,
            max_position_attempts=max_attempts,
            spawn_sides=selected_sides,
        )
        if selected_sides else None
    )

    scenario = scenario_by_id[scenario_id]
    signature = (scenario_id, seed)
    if st.session_state.get("world_test_signature") != signature:
        _reset_run(scenario_id, seed)

    vocabulary = scenario.data.get("vocabulary", ())
    word_texts = [item["text"] for item in vocabulary if item.get("text")]
    if not word_texts:
        st.error("Scenario นี้ไม่มี vocabulary สำหรับทดสอบ Token")
        st.stop()

    view = _scenario_player_view(scenario)
    st.subheader(view["title"])
    st.caption(f"สถานที่: {view['setting']}")
    st.write(view["description"])
    if view["dialogue"]:
        with st.expander("บทสนทนาที่ผู้เล่นเห็น", expanded=False):
            for line in view["dialogue"]:
                st.write(f"**{line['speaker']}:** {line['text']}")

    runtime: SpawnRuntimeState = st.session_state.world_runtime
    board_col, status_col = st.columns((1.2, 1), gap="large")

    with board_col:
        st.markdown("### กระดาน 5×5")
        st.caption("คลิกได้เฉพาะช่องติดกัน 4 ทิศ · เดินทับ Token เพื่อเก็บ")
        player = runtime.world.player_cell
        token = runtime.world.active_tokens[0] if runtime.world.active_tokens else None

        for y in range(GRID.height):
            cells = st.columns(GRID.width, gap="small")
            for x in range(GRID.width):
                cell = Cell(x, y)
                if cell == player:
                    label = "🧍\nPLAYER"
                elif token and cell == token.cell:
                    label = f"🟨\n{token.text}"
                else:
                    label = "·"
                dx, dy = x - player.x, y - player.y
                direction = DIRECTION_BY_DELTA.get((dx, dy))
                clicked = cells[x].button(
                    label,
                    key=f"world-cell-{scenario_id}-{x}-{y}",
                    disabled=direction is None,
                    use_container_width=True,
                )
                if clicked and direction is not None:
                    moved = move_player_in_runtime(runtime, direction)
                    st.session_state.world_runtime = moved.state
                    _record_event(
                        "player_move",
                        direction=direction.value,
                        collected=[item.text for item in moved.move.collected],
                    )
                    st.rerun()

        st.caption("🧍 ผู้เล่น　🟨 Token　· ช่องว่าง")

    with status_col:
        st.markdown("### Encounter Status")
        st.metric("ตำแหน่งผู้เล่น", f"({player.x + 1}, {player.y + 1})")
        st.write(f"**Token ที่ยังอยู่:** {token.text if token else 'ไม่มี'}")
        if token:
            st.write(f"ตำแหน่ง Token: ({token.cell.x + 1}, {token.cell.y + 1})")
            st.write(f"อายุ Token: {runtime.active_token_age_ticks} ticks")
        st.write(f"Spawn timer: {runtime.ticks_since_spawn} / {spawn_interval}")
        st.write(f"Pending Spawn: {'มี' if runtime.pending_spawn else 'ไม่มี'}")
        if not config:
            st.warning("เลือกคู่ด้านก่อน จึงจะทดสอบ Spawn ได้")

        st.markdown("### ควบคุมการจำลอง")
        if st.button(
            "เดิน Token เข้าหาผู้เล่น 1 ช่อง",
            disabled=token is None,
            use_container_width=True,
        ):
            updated_world = move_tokens_toward_player(runtime.world)
            st.session_state.world_runtime = SpawnRuntimeState(
                world=updated_world,
                ticks_since_spawn=runtime.ticks_since_spawn,
                pending_spawn=runtime.pending_spawn,
                active_token_age_ticks=runtime.active_token_age_ticks,
                next_token_number=runtime.next_token_number,
            )
            _record_event("token_move_step")
            st.rerun()

        if st.button(
            "เดินเวลา Encounter 1 Tick",
            disabled=config is None,
            type="primary",
            use_container_width=True,
        ):
            word_text = word_texts[
                st.session_state.world_word_cursor % len(word_texts)
            ]
            result = advance_spawn_runtime(
                runtime, config, word_text, st.session_state.world_rng
            )
            st.session_state.world_runtime = result.state
            if result.spawned_token:
                st.session_state.world_word_cursor += 1
            _record_event(
                "encounter_tick",
                spawned_text=result.spawned_token.text if result.spawned_token else None,
                expired_token_id=result.expired_token_id,
                attempted_sides=[side.value for side in result.attempted_sides],
                spawn_deferred=result.spawn_deferred,
            )
            st.rerun()

        if st.button("เริ่มทดสอบรอบใหม่", use_container_width=True):
            _reset_run(scenario_id, seed)
            st.rerun()

    st.markdown("### Inventory · ลำดับการเก็บ")
    inventory = runtime.world.inventory
    if inventory:
        inventory_cols = st.columns(min(4, len(inventory)))
        for index, item in enumerate(inventory):
            inventory_cols[index % len(inventory_cols)].write(
                f"{item.acquisition_order}. **{item.text}**"
            )
    else:
        st.caption("ยังไม่มีคำที่เก็บได้")

    st.markdown("### ส่งออกผลการทดสอบ")
    st.caption("ไฟล์นี้บันทึกเฉพาะการกระทำและสถานะที่ผู้เล่นมองเห็น ไม่บันทึกคำตอบหรือข้อมูลประเมินที่ซ่อนอยู่")
    export = _build_export(scenario, config, seed)
    st.download_button(
        "ดาวน์โหลด World Test Log (JSON)",
        data=export,
        file_name="world-gameplay-test-log.json",
        mime="application/json",
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
