"""Playable Streamlit loop for Game Engine v0.2 (no Sentence Engine imports)."""
from __future__ import annotations

from src.game.game_session import GameSessionError
from src.game.language_evaluation import EvaluationStatus, MatchType
from src.game.play_flow import GamePlayFlow, GamePlayState, PlayFlowError


UNVERIFIED_EXPLANATION = "ยังไม่มีหลักฐานพอที่จะประเมินมิตินี้"
EXPLANATION_TRANSLATIONS = {
    "Exact approved Accepted Answer match under the Hybrid v1 policy.":
        "โครงสร้างตรงกับคำตอบอ้างอิงที่ผ่านการอนุมัติ",
    "Scenario evidence for this dimension is unverified.":
        "ข้อมูลอ้างอิงของสถานการณ์ยังไม่ยืนยันในมิตินี้",
    "Construction is incomplete; no language judgment was made.":
        "ประโยคยังประกอบไม่ครบ จึงยังไม่มีการประเมินภาษา",
    "This answer is not approved evidence and cannot support a language judgment.":
        "คำตอบนี้ยังไม่มีหลักฐานที่ผ่านการอนุมัติ",
    "No applicable approved evidence is available for this construction.":
        "ยังไม่มีข้อมูลอ้างอิงที่อนุมัติสำหรับโครงสร้างนี้",
}
NEUTRAL_ACTION_ERROR = "ทำรายการนี้ไม่ได้ ลองตรวจการเลือก Tile หรือ Slot แล้วลองอีกครั้ง"


def visible_dialogue_lines(dialogue, *, mode: str, show_hint: bool = False) -> tuple[dict, ...]:
    """Return dialogue visible in a mode, withholding Guided text until Hint 1."""
    if mode not in ("challenge", "guided"):
        raise ValueError("mode must be 'challenge' or 'guided'")
    lines = tuple(dialogue)
    if mode == "guided":
        return lines if show_hint else ()
    visible = []
    for line in lines:
        if str(line.get("speaker", "")).strip().casefold() == "you":
            break
        visible.append(line)
    return tuple(visible)


def guided_hint_data(scenario, level: int) -> dict:
    """Read optional Guided hint content from existing Scenario fields only."""
    data = scenario.data if hasattr(scenario, "data") else scenario
    if level == 1:
        return {
            "dialogue": tuple(data.get("dialogue", ())),
            "goal": data.get("communicative_intent", {}).get("goal", ""),
        }
    if level == 2:
        vocabulary = {item["token_id"]: item["text"] for item in data.get("vocabulary", ())}
        slots = tuple(
            {
                "token_text": vocabulary.get(slot["token_id"], ""),
                "allowed_particles": tuple(slot.get("allowed_particles", ())),
                "required": slot.get("required", False),
            }
            for slot in data.get("particle_slots", ())
            if vocabulary.get(slot["token_id"])
        )
        grammar = data.get("evaluation", {}).get("grammar", {})
        return {
            "grammar_notes": tuple(grammar.get("notes", ())),
            "scenario_guidance": tuple(item.get("message", "") for item in data.get("feedback", ())
                                        if item.get("message")),
            "particle_slots": slots,
        }
    if level == 3:
        return {
            "examples": tuple(
                item["text"] for item in data.get("accepted_answers", ())
                if item.get("evaluation_status") == "verified" and item.get("review_status") == "approved"
            ),
        }
    raise ValueError("Hint level must be 1, 2, or 3")


def hint_has_content(content: dict) -> bool:
    """Hide a Hint action when its Scenario contains no content for that level."""
    return any(bool(value) for value in content.values())


def guided_missing_display_names(play: GamePlayState, progress) -> tuple[str, ...]:
    """Resolve Guided diagnostics to visible Tile text, never internal IDs."""
    tiles = play.session.tile_bank.tiles
    labels = []
    for token_id in progress.missing_token_ids:
        options = [tile for tile in tiles if tile.kind == "guided" and tile.token_id == token_id]
        if options:
            tile = min(options, key=lambda item: (len(item.particle_choices), item.display_text))
            labels.append(tile.display_text)
    for slot_id in progress.missing_particle_slot_ids:
        options = [tile for tile in tiles if tile.kind == "guided"
                   and any(choice.slot_id == slot_id for choice in tile.particle_choices)]
        if options:
            tile = min(options, key=lambda item: item.display_text)
            labels.append(tile.display_text)
    return tuple(dict.fromkeys(labels))


def challenge_missing_count(progress) -> int:
    """Challenge diagnostics reveal only the number of missing elements."""
    return len(progress.missing_token_ids) + len(progress.missing_particle_slot_ids)


def translated_explanation(explanation: str) -> str:
    return EXPLANATION_TRANSLATIONS.get(explanation, UNVERIFIED_EXPLANATION)


def perform_action(action, report_error) -> tuple[bool, object | None]:
    """Run a UI action and show a neutral message for expected engine errors."""
    try:
        return True, action()
    except (GameSessionError, PlayFlowError, ValueError):
        report_error(NEUTRAL_ACTION_ERROR)
        return False, None


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="ことばの使い方ラボ | Game v0.2", page_icon="🇯🇵", layout="wide")
    st.title("ことばの使い方ラボ")
    st.caption("ประลองสร้างประโยคภาษาญี่ปุ่น · Game Engine v0.2")

    # Keep one flow and its ScenarioRepository in this browser session.
    if "game_v2_flow" not in st.session_state:
        st.session_state.game_v2_flow = GamePlayFlow()
    flow: GamePlayFlow = st.session_state.game_v2_flow
    try:
        scenarios = flow.scenario_repository.load()
    except ValueError:
        st.error("โหลดสถานการณ์ไม่สำเร็จ กรุณาลองใหม่ภายหลัง")
        st.stop()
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
        ok, new_play = perform_action(lambda: flow.start(scenario_id, mode), st.warning)
        if not ok:
            st.stop()
        st.session_state.game_v2_play = new_play
        st.session_state.game_v2_signature = signature
        st.session_state.game_v2_hints = {1: False, 2: False, 3: False}

    play: GamePlayState = st.session_state.game_v2_play
    scenario = play.scenario
    st.subheader(scenario.title)
    st.markdown(f"**สถานที่:** {scenario.data['context']['setting']}")
    st.write(scenario.data["context"]["description"])

    if mode == "challenge":
        st.markdown("### บทสนทนา")
        for line in visible_dialogue_lines(scenario.data["dialogue"], mode="challenge"):
            st.markdown(f"**{line['speaker']}:** {line['text']}")
        st.info(f"สิ่งที่ต้องการสื่อ: {scenario.data['communicative_intent']['goal']}")
    else:
        hints = st.session_state.get("game_v2_hints", {1: False, 2: False, 3: False})
        hint_columns = st.columns(3)
        for level, column, caption in (
            (1, hint_columns[0], "Scenario"),
            (2, hint_columns[1], "Grammar / Particle"),
            (3, hint_columns[2], "ตัวอย่าง"),
        ):
            content = guided_hint_data(scenario, level)
            if not hint_has_content(content):
                continue
            is_open = hints.get(level, False)
            if column.button("ซ่อน" if is_open else f"Hint {level}: {caption}", key=f"v2-hint-{level}"):
                updated_hints = dict(hints)
                updated_hints[level] = not is_open
                st.session_state.game_v2_hints = updated_hints
                st.rerun()

        if hints.get(1, False):
            content = guided_hint_data(scenario, 1)
            st.markdown("#### บทสนทนา")
            for line in visible_dialogue_lines(content["dialogue"], mode="guided", show_hint=True):
                st.markdown(f"**{line['speaker']}:** {line['text']}")
            if content["goal"]:
                st.info(f"สิ่งที่ต้องการสื่อ: {content['goal']}")

        if hints.get(2, False):
            content = guided_hint_data(scenario, 2)
            if content["grammar_notes"]:
                st.markdown("#### Grammar notes · ข้อมูลจาก Scenario")
                for note in content["grammar_notes"]:
                    st.write(note)
            if content["scenario_guidance"]:
                st.markdown("#### Particle guidance · ข้อมูลจาก Scenario")
                for message in content["scenario_guidance"]:
                    st.write(message)
            if content["particle_slots"]:
                st.markdown("#### Particle ที่ผูกกับคำ")
                for slot in content["particle_slots"]:
                    requirement = "จำเป็น" if slot["required"] else "ตัวเลือก"
                    particles = " / ".join(slot["allowed_particles"])
                    st.write(f"{slot['token_text']}: {particles} · {requirement}")

        if hints.get(3, False):
            examples = guided_hint_data(scenario, 3)["examples"]
            if examples:
                st.markdown("#### ตัวอย่างจาก Scenario · เป็นแนวทาง ไม่ใช่คำตอบเดียว")
                for example in examples:
                    st.write(example)

    st.markdown("### ประโยคที่คุณกำลังประกอบ")
    from src.game.sentence_reconstructor import SentenceReconstructor
    current_reconstruction = SentenceReconstructor().reconstruct(play.session, scenario)
    st.markdown(f"#### {current_reconstruction.surface_text or 'เลือก Tile เพื่อเริ่มสร้างประโยค'}")
    # Reconstruction warnings can contain internal tile IDs; keep them out of the UI.

    st.markdown("### Tile ที่เลือก")
    selected_ids = play.session.selected_tile_ids
    tiles_by_id = play.session.tile_bank.tiles_by_id
    if not selected_ids:
        st.caption("ยังไม่มี Tile ที่เลือก")
    for index, tile_id in enumerate(selected_ids):
        tile = tiles_by_id[tile_id]
        row = st.columns((5, 1, 1, 1))
        row[0].write(f"{index + 1}. {tile.display_text}")
        actions = (
            (row[1], "↑", index == 0, "up"),
            (row[2], "↓", index == len(selected_ids) - 1, "down"),
            (row[3], "นำออก", False, "remove"),
        )
        for column, label, disabled, action_name in actions:
            if column.button(label, key=f"v2-{action_name}-{index}-{tile_id}", disabled=disabled):
                if action_name == "up":
                    operation = lambda: flow.reorder_tile(play, tile_id, index - 1)
                elif action_name == "down":
                    operation = lambda: flow.reorder_tile(play, tile_id, index + 1)
                else:
                    operation = lambda: flow.remove_tile(play, tile_id)
                ok, updated = perform_action(operation, st.warning)
                if ok:
                    st.session_state.game_v2_play = updated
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
                    ok, updated = perform_action(
                        lambda: flow.select_tile(play, tile.tile_id, slot_id=slot_id), st.warning,
                    )
                    if ok:
                        st.session_state.game_v2_play = updated
                        st.rerun()

    controls = st.columns(3)
    if controls[0].button("ล้างประโยค", use_container_width=True):
        ok, updated = perform_action(lambda: flow.clear(play), st.warning)
        if ok:
            st.session_state.game_v2_play = updated
            st.rerun()
    if controls[1].button("ตรวจความครบ", use_container_width=True):
        ok, checked = perform_action(lambda: flow.check_completion(play), st.warning)
        if ok:
            st.session_state.game_v2_play = checked[0]
            st.rerun()
    if controls[2].button("Submit", type="primary", use_container_width=True):
        ok, submitted = perform_action(lambda: flow.submit(play), st.warning)
        if ok:
            st.session_state.game_v2_play = submitted
            st.rerun()

    play = st.session_state.game_v2_play
    if play.last_progress is not None:
        progress = play.last_progress
        if progress.is_complete:
            st.info("องค์ประกอบที่จำเป็นครบแล้ว การตรวจนี้บอกเฉพาะความครบของ Tile")
        else:
            st.info("ยังขาดองค์ประกอบบางส่วน นี่เป็นเพียงข้อมูลช่วยตรวจความครบ ไม่ใช่ผลตัดสินภาษา")
            if mode == "challenge":
                missing_count = challenge_missing_count(progress)
                st.write(f"องค์ประกอบที่ยังขาด: {missing_count} รายการ")
            else:
                missing_names = guided_missing_display_names(play, progress)
                if missing_names:
                    st.write("องค์ประกอบที่ยังขาด: " + "、".join(missing_names))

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
                st.caption(translated_explanation(dimension.explanation))
        if play.evaluation.match_type == MatchType.NO_MATCH:
            st.info("ยังไม่มีข้อมูลอ้างอิงที่อนุมัติสำหรับโครงสร้างนี้ จึงยังสรุปผลรายมิติไม่ได้")
        elif play.evaluation.match_type == MatchType.UNVERIFIED_MATCH:
            st.info("คำตอบนี้ยังไม่มีหลักฐานที่ผ่านการอนุมัติ จึงยังสรุปผลรายมิติไม่ได้")


if __name__ == "__main__":
    main()
