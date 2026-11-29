"""Streamlit entry point for the experimental Sentence Builder v0.1."""
from __future__ import annotations

import streamlit as st

from src.game.answer_evaluator import AnswerEvaluator
from src.game.challenge_manager import ChallengeManager, NoAvailableChallengeError
from src.game.grammar_catalog import BY_DATASET_LABEL


def _load_next_challenge(grammar_label):
    manager: ChallengeManager = st.session_state.game_manager
    try:
        challenge = manager.next_challenge(grammar_label)
    except NoAvailableChallengeError as exc:
        st.session_state.current_challenge = None
        st.session_state.available_tile_ids = []
        st.session_state.selected_tile_ids = []
        st.session_state.evaluation = None
        st.session_state.session_message = str(exc)
        return

    st.session_state.current_challenge = challenge
    st.session_state.available_tile_ids = [tile.tile_id for tile in challenge.tile_set.shuffled_tiles]
    st.session_state.selected_tile_ids = []
    st.session_state.evaluation = None
    st.session_state.progress += 1
    st.session_state.session_message = ""


def _reset_answer():
    challenge = st.session_state.current_challenge
    if challenge is None:
        return
    st.session_state.available_tile_ids = [tile.tile_id for tile in challenge.tile_set.shuffled_tiles]
    st.session_state.selected_tile_ids = []
    st.session_state.evaluation = None


def _select_tile(tile_id):
    if tile_id in st.session_state.available_tile_ids and tile_id not in st.session_state.selected_tile_ids:
        st.session_state.available_tile_ids.remove(tile_id)
        st.session_state.selected_tile_ids.append(tile_id)
        st.session_state.evaluation = None


def _remove_selected_tile(tile_id):
    if tile_id in st.session_state.selected_tile_ids:
        st.session_state.selected_tile_ids.remove(tile_id)
        st.session_state.available_tile_ids.append(tile_id)
        st.session_state.evaluation = None


st.set_page_config(page_title="ことばの使い方ラボ | Sentence Builder", page_icon="🇯🇵", layout="centered")
st.title("ことばの使い方ラボ")
st.caption("Sentence Builder v0.1 · ทดลองเล่น")
st.markdown("**ระดับ JLPT: N5**")

if "game_manager" not in st.session_state:
    st.session_state.game_manager = ChallengeManager()
    st.session_state.current_challenge = None
    st.session_state.available_tile_ids = []
    st.session_state.selected_tile_ids = []
    st.session_state.evaluation = None
    st.session_state.progress = 0
    st.session_state.active_filter = "__not_initialized__"
    st.session_state.session_message = ""

manager: ChallengeManager = st.session_state.game_manager
filter_options = [None, *manager.available_grammar_labels()]


def _filter_label(value):
    if value is None:
        return "ทุก Grammar Point"
    point = BY_DATASET_LABEL.get(value)
    return f"{point.display_name} · {value}" if point else value


selected_filter = st.selectbox(
    "กรอง Grammar Point (ไม่เลือกก็ได้)",
    options=filter_options,
    format_func=_filter_label,
    key="grammar_point_filter",
)

if st.session_state.active_filter != selected_filter:
    manager.reset()
    st.session_state.active_filter = selected_filter
    st.session_state.progress = 0
    _load_next_challenge(selected_filter)
elif st.session_state.current_challenge is None and not st.session_state.session_message:
    _load_next_challenge(selected_filter)

challenge = st.session_state.current_challenge
if challenge is None:
    st.info(st.session_state.session_message or "ยังไม่มีโจทย์ที่ตรงกับตัวกรองนี้")
    if st.button("เริ่มชุดนี้ใหม่", use_container_width=True):
        manager.reset()
        st.session_state.progress = 0
        _load_next_challenge(selected_filter)
        st.rerun()
    st.stop()

sentence_data = challenge.sentence_data
tile_by_id = challenge.tile_set.tiles_by_id

st.write(f"โจทย์ที่ {st.session_state.progress}")
st.subheader("แปลประโยคนี้เป็นภาษาญี่ปุ่น")
st.markdown(f"### {sentence_data.translation}")

st.markdown("#### ประโยคของคุณ")
if not st.session_state.selected_tile_ids:
    st.caption("เลือก tiles ด้านล่างเพื่อประกอบประโยค")
else:
    selected_columns = st.columns(min(4, len(st.session_state.selected_tile_ids)))
    for index, tile_id in enumerate(tuple(st.session_state.selected_tile_ids)):
        tile = tile_by_id[tile_id]
        column = selected_columns[index % len(selected_columns)]
        if column.button(f"{tile.display_text}  ×", key=f"remove-{challenge.challenge_id}-{tile_id}",
                         use_container_width=True, help="กดเพื่อนำ tile ออก"):
            _remove_selected_tile(tile_id)
            st.rerun()

st.markdown("#### Tiles ที่เลือกได้")
available = [tile_by_id[tile_id] for tile_id in st.session_state.available_tile_ids]
if available:
    columns = st.columns(3)
    for index, tile in enumerate(available):
        column = columns[index % len(columns)]
        if column.button(tile.display_text, key=f"choose-{challenge.challenge_id}-{tile.tile_id}",
                         use_container_width=True):
            _select_tile(tile.tile_id)
            st.rerun()
else:
    st.caption("เลือก tiles ครบแล้ว")

action_columns = st.columns(3)
if action_columns[0].button("ล้างคำตอบ", use_container_width=True):
    _reset_answer()
    st.rerun()
if action_columns[1].button("ตรวจคำตอบ", type="primary", use_container_width=True):
    st.session_state.evaluation = AnswerEvaluator().evaluate(
        challenge.tile_set.answer_tile_ids,
        st.session_state.selected_tile_ids,
        tile_by_id,
    )
    st.rerun()
if action_columns[2].button("โจทย์ถัดไป", use_container_width=True):
    _load_next_challenge(selected_filter)
    st.rerun()

evaluation = st.session_state.evaluation
if evaluation is not None:
    if evaluation.is_correct:
        st.success("ถูกต้อง เยี่ยมมาก!")
    else:
        st.error("ยังไม่ถูก ลองตรวจลำดับ tiles และเครื่องหมายวรรคตอนอีกครั้ง")
    st.markdown(f"**ประโยคที่ถูกต้อง:** {sentence_data.sentence}")
    st.markdown(f"**คำแปล:** {sentence_data.translation}")
    st.markdown("**Grammar Points:** " + " · ".join(sentence_data.grammar_points))
