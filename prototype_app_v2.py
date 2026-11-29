"""Playable Streamlit loop for Game Engine v0.2 (no Sentence Engine imports)."""
from __future__ import annotations

import streamlit as st

from src.game.language_evaluation import EvaluationStatus, MatchType
from src.game.play_flow import GamePlayFlow, GamePlayState
from src.game.scenario_repository import ScenarioRepository
from src.game.sentence_reconstructor import SentenceReconstructor


@st.cache_resource
def _get_flow() -> GamePlayFlow:
    return GamePlayFlow()


st.set_page_config(page_title="ことばの使い方ラボ | Game v0.2", page_icon="🇯🇵", layout="wide")
st.title("ことばの使い方ラボ")
st.caption("ประลองสร้างประโยคภาษาญี่ปุ่น · Game Engine v0.2")

flow = _get_flow()
scenarios = ScenarioRepository().load()
scenario_by_id = {item.scenario_id: item for item in scenarios}

select_col, mode_col = st.columns((3, 2))
scenario_id = select_col.selectbox(
    "เลือกสถานการณ์",
    options=tuple(scenario_by_id),
    format_func=lambda key: f"{scenario_by_id[key].title} · {key}",
    key="game_v2_scenario_id",
)
mode = mode_col.selectbox(
    "โหมด",
    options=("challenge", "guided"),
    format_func=lambda value: "Challenge" if value == "challenge" else "Guided",
    key="game_v2_mode",
)

signature = (scenario_id, mode)
if st.session_state.get("game_v2_signature") != signature:
    st.session_state.game_v2_play = flow.start(scenario_id, mode)
    st.session_state.game_v2_signature = signature

play: GamePlayState = st.session_state.game_v2_play
scenario = play.scenario
st.subheader(scenario.title)
st.markdown(f"**สถานที่:** {scenario.data['context']['setting']}")
st.write(scenario.data["context"]["description"])

with st.expander("บทสนทนา", expanded=True):
    for line in scenario.data["dialogue"]:
        st.markdown(f"**{line['speaker']}:** {line['text']}")
st.info(f"สิ่งที่ต้องการสื่อ: {scenario.data['communicative_intent']['goal']}")

st.markdown("### ประโยคที่คุณกำลังประกอบ")
current_reconstruction = SentenceReconstructor().reconstruct(play.session, scenario)
st.markdown(f"#### {current_reconstruction.surface_text or 'เลือก Tile เพื่อเริ่มสร้างประโยค'}")
if current_reconstruction.warnings:
    for warning in current_reconstruction.warnings:
        st.caption(warning)

st.markdown("### Tile ที่เลือก")
selected_ids = play.session.selected_tile_ids
tiles_by_id = play.session.tile_bank.tiles_by_id
if not selected_ids:
    st.caption("ยังไม่มี Tile ที่เลือก")
for index, tile_id in enumerate(selected_ids):
    tile = tiles_by_id[tile_id]
    row = st.columns((5, 1, 1, 1))
    row[0].write(f"{index + 1}. {tile.display_text}")
    if row[1].button("↑", key=f"v2-up-{index}-{tile_id}", disabled=index == 0, help="เลื่อนไปก่อนหน้า"):
        st.session_state.game_v2_play = flow.reorder_tile(play, tile_id, index - 1)
        st.rerun()
    if row[2].button("↓", key=f"v2-down-{index}-{tile_id}", disabled=index == len(selected_ids) - 1,
                     help="เลื่อนไปถัดไป"):
        st.session_state.game_v2_play = flow.reorder_tile(play, tile_id, index + 1)
        st.rerun()
    if row[3].button("นำออก", key=f"v2-remove-{index}-{tile_id}"):
        st.session_state.game_v2_play = flow.remove_tile(play, tile_id)
        st.rerun()

available_tiles = [tile for tile in play.session.tile_bank.tiles if tile.tile_id not in selected_ids]
st.markdown("### Tile ที่เลือกได้")
if not available_tiles:
    st.caption("เลือก Tile ใน Bank ครบแล้ว")
else:
    for start in range(0, len(available_tiles), 4):
        row_tiles = available_tiles[start:start + 4]
        columns = st.columns(4)
        for offset, tile in enumerate(row_tiles):
            column = columns[offset]
            if tile.kind == "particle" and len(tile.slot_ids) > 1:
                slot_id = column.selectbox(
                    f"กำหนด Slot สำหรับ {tile.display_text}",
                    options=tile.slot_ids,
                    key=f"v2-slot-{tile.tile_id}",
                )
            else:
                slot_id = None
            if column.button(tile.display_text, key=f"v2-select-{tile.tile_id}", use_container_width=True):
                st.session_state.game_v2_play = flow.select_tile(play, tile.tile_id, slot_id=slot_id)
                st.rerun()

actions = st.columns(3)
if actions[0].button("ล้างประโยค", use_container_width=True):
    st.session_state.game_v2_play = flow.clear(play)
    st.rerun()
if actions[1].button("ตรวจความครบ", use_container_width=True):
    checked, _ = flow.check_completion(play)
    st.session_state.game_v2_play = checked
    st.rerun()
if actions[2].button("Submit", type="primary", use_container_width=True):
    st.session_state.game_v2_play = flow.submit(play)
    st.rerun()

play = st.session_state.game_v2_play
if play.last_progress is not None:
    progress = play.last_progress
    if progress.is_complete:
        st.info("องค์ประกอบที่จำเป็นครบแล้ว การตรวจนี้บอกเฉพาะความครบของ Tile")
    else:
        st.info("ยังขาดองค์ประกอบบางส่วน นี่เป็นเพียงข้อมูลช่วยตรวจความครบ ไม่ใช่ผลตัดสินภาษา")
        if progress.missing_token_ids:
            st.write("คำศัพท์ที่ยังขาด: " + "、".join(progress.missing_token_ids))
        if progress.missing_particle_slot_ids:
            st.write("Slot คำช่วยที่ยังขาด: " + "、".join(progress.missing_particle_slot_ids))

if play.evaluation is not None:
    st.markdown("### ผลแยกตามมิติ")
    labels = {
        "grammar": "ไวยากรณ์",
        "naturalness": "ความเป็นธรรมชาติ",
        "context": "ความเหมาะสมกับบริบท",
        "meaning": "ความหมาย",
    }
    status_labels = {
        EvaluationStatus.GOOD: "มีหลักฐานรองรับ",
        EvaluationStatus.ACCEPTABLE: "มีหลักฐานว่าใช้ได้",
        EvaluationStatus.NEEDS_IMPROVEMENT: "หลักฐานชี้ว่ามิตินี้ควรปรับ",
        EvaluationStatus.UNVERIFIED: "ยังไม่มีหลักฐานพอสำหรับมิตินี้",
    }
    columns = st.columns(2)
    for index, dimension in enumerate(play.evaluation.dimensions.values()):
        with columns[index % 2]:
            st.markdown(f"**{labels[dimension.dimension]}**")
            st.write(status_labels[dimension.status])
            if dimension.explanation:
                st.caption(dimension.explanation)
    if play.evaluation.match_type == MatchType.NO_MATCH:
        st.info("ยังไม่มีข้อมูลอ้างอิงที่อนุมัติสำหรับโครงสร้างนี้ จึงยังสรุปผลรายมิติไม่ได้")
    elif play.evaluation.match_type == MatchType.UNVERIFIED_MATCH:
        st.info("คำตอบนี้ยังไม่มีหลักฐานที่ผ่านการอนุมัติ จึงยังสรุปผลรายมิติไม่ได้")
