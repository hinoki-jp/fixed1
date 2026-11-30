"""Local-only Streamlit construction Test Lab for C2.6-B1."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from src.game.game_session import GameSessionError
from src.game.play_flow import GamePlayFlow, GamePlayState, PlayFlowError
from src.game.scenario_model import GameScenario
from src.game.scenario_repository import ScenarioRepository
from src.game.sentence_reconstructor import ReconstructionResult, SentenceReconstructor

DATASET = Path(__file__).resolve().parent / "data" / "game_scenarios" / "n5_scenarios.json"
NEUTRAL_ACTION_ERROR = "ทำรายการนี้ไม่ได้ ลองตรวจการเลือก Tile หรือ Slot แล้วลองอีกครั้ง"
CHALLENGE_PLAYER_FIELDS = frozenset({"title", "setting", "description", "dialogue"})


def challenge_player_projection(scenario: GameScenario | Mapping[str, Any]) -> dict[str, Any]:
    """Return the complete allowlisted Challenge view; never include intent or answers."""
    data = scenario.data if isinstance(scenario, GameScenario) else scenario
    visible_dialogue = []
    for line in data.get("dialogue", ()):
        if str(line.get("speaker", "")).strip().casefold() == "you":
            break
        visible_dialogue.append({"speaker": line["speaker"], "text": line["text"]})
    return {
        "title": data["identity"]["title"],
        "setting": data["context"]["setting"],
        "description": data["context"]["description"],
        "dialogue": tuple(visible_dialogue),
    }


def guided_hint_payload(scenario: GameScenario | Mapping[str, Any], level: int) -> dict[str, Any]:
    """Read Guided hints only from explicit Scenario v1 fields."""
    data = scenario.data if isinstance(scenario, GameScenario) else scenario
    if level == 1:
        return {
            "dialogue": tuple({"speaker": x["speaker"], "text": x["text"]} for x in data.get("dialogue", ())),
            "goal": data.get("communicative_intent", {}).get("goal", ""),
        }
    if level == 2:
        vocabulary = {x["token_id"]: x["text"] for x in data.get("vocabulary", ())}
        return {
            "grammar_notes": tuple(data.get("evaluation", {}).get("grammar", {}).get("notes", ())),
            "scenario_guidance": tuple(x["message"] for x in data.get("feedback", ()) if x.get("message")),
            "particle_slots": tuple({
                "token_text": vocabulary.get(slot["token_id"], ""),
                "allowed_particles": tuple(slot.get("allowed_particles", ())),
                "required": bool(slot.get("required", False)),
            } for slot in data.get("particle_slots", ()) if vocabulary.get(slot["token_id"])),
        }
    if level == 3:
        return {"examples": tuple(
            x["text"] for x in data.get("accepted_answers", ())
            if x.get("evaluation_status") == "verified" and x.get("review_status") == "approved"
        )}
    raise ValueError("Hint level must be 1, 2, or 3")


def hint_has_content(payload: Mapping[str, Any]) -> bool:
    return any(bool(value) for value in payload.values())


def challenge_missing_count(progress: Any) -> int:
    return len(progress.missing_token_ids) + len(progress.missing_particle_slot_ids)


def guided_missing_labels(play: GamePlayState, progress: Any) -> tuple[str, ...]:
    """Resolve Guided progress to display labels, never internal IDs."""
    tiles = play.session.tile_bank.tiles
    labels: list[str] = []
    for token_id in progress.missing_token_ids:
        options = [x for x in tiles if x.kind == "guided" and x.token_id == token_id]
        if options:
            labels.append(min(options, key=lambda x: (len(x.particle_choices), x.display_text)).display_text)
    for slot_id in progress.missing_particle_slot_ids:
        options = [x for x in tiles if x.kind == "guided" and any(c.slot_id == slot_id for c in x.particle_choices)]
        if options:
            labels.append(min(options, key=lambda x: x.display_text).display_text)
    return tuple(dict.fromkeys(labels))


def preview_is_safe(result: ReconstructionResult) -> bool:
    """Do not present ambiguous or orphaned particle mapping as a resolved preview."""
    unsafe = ("ambiguous host", "has no selected Token")
    return not any(fragment in warning for warning in result.warnings for fragment in unsafe)


def particle_slot_options(tile: Any) -> dict[str, str]:
    """Map opaque internal slot IDs to harmless player-facing option labels."""
    return {f"ตัวเลือก {index + 1}": slot_id for index, slot_id in enumerate(tile.slot_ids)}


def perform_action(action, report_error) -> tuple[bool, Any | None]:
    try:
        return True, action()
    except (GameSessionError, PlayFlowError, ValueError):
        report_error(NEUTRAL_ACTION_ERROR)
        return False, None


def _render_hints(st, scenario: GameScenario) -> None:
    hints = dict(st.session_state.get("c26_b1_hints", {1: False, 2: False, 3: False}))
    columns = st.columns(3)
    captions = {1: "บริบทและบทสนทนา", 2: "Grammar / Particle", 3: "ตัวอย่างที่อนุมัติ"}
    for level, column in zip((1, 2, 3), columns):
        payload = guided_hint_payload(scenario, level)
        if not hint_has_content(payload):
            continue
        opened = hints.get(level, False)
        if column.button("ซ่อน" if opened else f"Hint {level}: {captions[level]}", key=f"c26-b1-hint-{level}"):
            hints[level] = not opened
            st.session_state.c26_b1_hints = hints
            st.rerun()
    st.session_state.c26_b1_hints = hints
    if hints.get(1):
        payload = guided_hint_payload(scenario, 1)
        st.markdown("#### บทสนทนา")
        for line in payload["dialogue"]:
            st.markdown(f"**{line['speaker']}:** {line['text']}")
        if payload["goal"]:
            st.info(f"สิ่งที่ต้องการสื่อ: {payload['goal']}")
    if hints.get(2):
        payload = guided_hint_payload(scenario, 2)
        if payload["grammar_notes"]:
            st.markdown("#### Grammar notes · ข้อมูลจาก Scenario")
            for note in payload["grammar_notes"]:
                st.write(note)
        if payload["scenario_guidance"]:
            st.markdown("#### Particle guidance · ข้อมูลจาก Scenario")
            for note in payload["scenario_guidance"]:
                st.write(note)
        if payload["particle_slots"]:
            st.markdown("#### Particle ที่ผูกกับคำ")
            for slot in payload["particle_slots"]:
                requirement = "จำเป็น" if slot["required"] else "ตัวเลือก"
                st.write(f"{slot['token_text']}: {' / '.join(slot['allowed_particles'])} · {requirement}")
    if hints.get(3):
        examples = guided_hint_payload(scenario, 3)["examples"]
        if examples:
            st.markdown("#### ตัวอย่างจาก Scenario · ไม่ใช่คำตอบเดียว")
            for example in examples:
                st.write(example)


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="ことばの使い方ラボ | C2.6 Local Test Lab", page_icon="🇯🇵", layout="wide")
    st.title("ことばの使い方ラボ")
    st.caption("C2.6-B1 · Local Construction Test Lab · ยังไม่ใช่ระบบ Production")
    st.warning("พื้นที่ทดสอบในเครื่องเท่านั้น · ไม่มี Submit หรือการประเมินภาษาในขั้นตอนนี้")

    if "c26_b1_flow" not in st.session_state:
        st.session_state.c26_b1_flow = GamePlayFlow(
            scenario_repository=ScenarioRepository(DATASET, require_ready=True)
        )
    flow: GamePlayFlow = st.session_state.c26_b1_flow
    try:
        scenarios = flow.scenario_repository.load()
    except (OSError, ValueError):
        st.error("โหลดสถานการณ์ไม่สำเร็จ กรุณาตรวจชุดข้อมูลใน Repository")
        st.stop()
    scenario_by_id = {x.scenario_id: x for x in scenarios}
    selector, mode_selector = st.columns((3, 2))
    scenario_id = selector.selectbox(
        "เลือกสถานการณ์", options=tuple(scenario_by_id),
        format_func=lambda key: scenario_by_id[key].title, key="c26_b1_scenario",
    )
    mode = mode_selector.selectbox(
        "โหมด", options=("challenge", "guided"),
        format_func=lambda value: "Challenge" if value == "challenge" else "Guided",
        key="c26_b1_mode",
    )
    signature = (scenario_id, mode)
    if st.session_state.get("c26_b1_signature") != signature:
        ok, play = perform_action(lambda: flow.start(scenario_id, mode), st.warning)
        if not ok:
            st.stop()
        st.session_state.c26_b1_play = play
        st.session_state.c26_b1_signature = signature
        st.session_state.c26_b1_hints = {1: False, 2: False, 3: False}

    play: GamePlayState = st.session_state.c26_b1_play
    scenario = play.scenario
    if mode == "challenge":
        # Render only the allowlisted projection, never the raw Scenario object.
        view = challenge_player_projection(scenario)
        st.subheader(view["title"])
        st.markdown(f"**สถานที่:** {view['setting']}")
        st.write(view["description"])
        st.markdown("### บทสนทนา")
        for line in view["dialogue"]:
            st.markdown(f"**{line['speaker']}:** {line['text']}")
    else:
        st.subheader(scenario.title)
        st.markdown(f"**สถานที่:** {scenario.data['context']['setting']}")
        st.write(scenario.data["context"]["description"])
        _render_hints(st, scenario)

    reconstruction = SentenceReconstructor().reconstruct(play.session, scenario)
    st.markdown("### ประโยคที่กำลังประกอบ")
    if preview_is_safe(reconstruction):
        st.markdown(f"#### {reconstruction.surface_text or 'เลือก Tile เพื่อเริ่มสร้างประโยค'}")
    else:
        st.info("ยังแสดงตัวอย่างประโยคไม่ได้ เพราะความสัมพันธ์ของคำช่วยกับคำยังไม่ชัดเจน การเลือกของคุณยังคงอยู่")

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
            if column.button(label, key=f"c26-b1-{action_name}-{tile_id}", disabled=disabled):
                if action_name == "up":
                    operation = lambda: flow.reorder_tile(play, tile_id, index - 1)
                elif action_name == "down":
                    operation = lambda: flow.reorder_tile(play, tile_id, index + 1)
                else:
                    operation = lambda: flow.remove_tile(play, tile_id)
                ok, updated = perform_action(operation, st.warning)
                if ok:
                    st.session_state.c26_b1_play = updated
                    st.rerun()

    available = [x for x in play.session.tile_bank.tiles if x.tile_id not in selected_ids]
    st.markdown("### Tile ที่เลือกได้")
    for start in range(0, len(available), 4):
        columns = st.columns(4)
        for offset, tile in enumerate(available[start:start + 4]):
            column = columns[offset]
            slot_id = None
            if tile.kind == "particle" and len(tile.slot_ids) > 1:
                slot_options = particle_slot_options(tile)
                selected_label = column.selectbox(
                    f"กำหนด Slot สำหรับ {tile.display_text}", options=tuple(slot_options),
                    key=f"c26-b1-slot-{tile.tile_id}",
                )
                slot_id = slot_options[selected_label]
            if column.button(tile.display_text, key=f"c26-b1-select-{tile.tile_id}", use_container_width=True):
                ok, updated = perform_action(
                    lambda: flow.select_tile(play, tile.tile_id, slot_id=slot_id), st.warning
                )
                if ok:
                    st.session_state.c26_b1_play = updated
                    st.rerun()

    controls = st.columns(2)
    if controls[0].button("ล้างประโยค", use_container_width=True):
        ok, updated = perform_action(lambda: flow.clear(play), st.warning)
        if ok:
            st.session_state.c26_b1_play = updated
            st.rerun()
    if controls[1].button("ตรวจความครบ", use_container_width=True):
        ok, checked = perform_action(lambda: flow.check_completion(play), st.warning)
        if ok:
            st.session_state.c26_b1_play = checked[0]
            st.rerun()

    play = st.session_state.c26_b1_play
    if play.last_progress is not None:
        progress = play.last_progress
        if progress.is_complete:
            st.success("องค์ประกอบที่จำเป็นครบแล้ว · นี่ไม่ใช่ผลตัดสินความถูกต้องทางภาษา")
        else:
            st.info("ยังประกอบไม่ครบ · สามารถแก้ไขต่อได้โดยไม่ต้องเริ่มใหม่")
            if mode == "challenge":
                st.write(f"องค์ประกอบที่ยังขาด: {challenge_missing_count(progress)} รายการ")
            else:
                labels = guided_missing_labels(play, progress)
                if labels:
                    st.write("องค์ประกอบที่ยังขาด: " + "、".join(labels))


if __name__ == "__main__":
    main()
