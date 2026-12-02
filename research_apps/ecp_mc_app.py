"""Isolated ECP-MC 3C Streamlit research UI."""
from __future__ import annotations
import json, sys
from dataclasses import replace
from pathlib import Path
from uuid import uuid4
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, create_context_state,
    register_context_item, resolve_context_referent,
)
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.composition_operations import (
    create_group, create_workspace, move_punctuation, place_instance,
    place_punctuation, remove_instance, remove_punctuation, reorder,
    submit, switch_mode, ungroup,
)
from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session, record_submission,
)
from research.ecp_mc.fixture_loader import load_character_token_blueprint
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance

PILOT = ROOT / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json"
BLUEPRINT = ROOT / "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json"
PILOT_REF = "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json"
BLUEPRINT_REF = "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json"
DIMS = ("Grammar", "Naturalness", "Context", "Meaning")
TURN_REVISION = "ecp-mc-character-token-blueprint-0.1"

def load_sources():
    missing = [str(p.relative_to(ROOT)) for p in (PILOT, BLUEPRINT) if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing approved research fixtures: " + ", ".join(missing))
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))
    blueprints = load_character_token_blueprint(BLUEPRINT, PILOT)
    if pilot.get("release_status") != "AI_REVIEWED_RESEARCH_ONLY":
        raise ValueError("Pilot source status changed; fail-closed loading")
    index = {}
    for bp in blueprints:
        pat = bp.patterns[0]
        index[(bp.dialogue_id, bp.turn_id, pat["pattern_id"])] = bp
    return pilot, index

def get_dialogue(pilot, dialogue_id):
    return next(d for d in pilot["dialogues"] if d["dialogue_id"] == dialogue_id)

def get_turn(dialogue, turn_id):
    return next(t for t in dialogue["turns"] if t["turn_id"] == turn_id)

def get_pattern(turn, pattern_id=None):
    patterns = turn["candidate_patterns"]
    if pattern_id:
        found = next((p for p in patterns if p["pattern_id"] == pattern_id), None)
        if found:
            return found
    return next((p for p in patterns if p.get("relation") == "primary_draft"), patterns[0])

def make_session(dialogue, session_id, active_turn_id, active_pattern_id):
    session = create_dialogue_session(session_id, dialogue["dialogue_id"], dialogue.get("dialogue_version", "pilot-0.1"))
    for index, src_turn in enumerate(sorted(dialogue["turns"], key=lambda t: t["sequence_index"])):
        pat = get_pattern(src_turn, active_pattern_id if src_turn["turn_id"] == active_turn_id else None)
        segments = tuple(DialogueSegment(
            segment_id=s["segment_id"], sequence_index=i, text=s["text"],
            communicative_function=s.get("communicative_function"),
            source_refs=(PILOT_REF + "#" + pat["pattern_id"],),
            review_status=s.get("review_status", "NEEDS_REVIEW"),
        ) for i, s in enumerate(pat["utterance_segments"]))
        turn = DialogueTurn(
            turn_id=src_turn["turn_id"], sequence_index=index,
            speaker_id=src_turn["speaker_id"], addressee_id=src_turn.get("addressee_id"),
            segments=segments, turn_revision=TURN_REVISION,
            source_refs=(PILOT_REF, PILOT_REF + "#" + pat["pattern_id"]),
            provenance=(("ai_review_status", src_turn.get("ai_review_status", "AI_REVIEWED_RESEARCH_ONLY")),
                        ("human_review_status", src_turn.get("human_review_status", "NOT_PERFORMED")),
                        ("source_pattern_id", pat["pattern_id"])),
            reply_to_turn_ids=tuple(src_turn.get("reply_to_turn_ids", ())),
            depends_on_turn_ids=tuple(src_turn.get("depends_on_turn_ids", ())),
        )
        session = append_turn(session, turn, expected_revision=session.revision)
    return session

def initialise():
    dialogue = get_dialogue(st.session_state.pilot, st.session_state.dialogue_id)
    turn = get_turn(dialogue, st.session_state.turn_id)
    pattern = get_pattern(turn, st.session_state.pattern_id)
    bp = st.session_state.blueprints[(dialogue["dialogue_id"], turn["turn_id"], pattern["pattern_id"])]
    session_id = uuid4().hex
    session = make_session(dialogue, session_id, turn["turn_id"], pattern["pattern_id"])
    inventory = replace(TokenInventory.from_blueprint(bp), session_id=session_id)
    st.session_state.dialogue_session = session
    st.session_state.workspace = create_workspace(inventory, mode="WORD_FIRST")
    st.session_state.active_pattern = pattern
    st.session_state.active_blueprint = bp
    st.session_state.initialized = True
    st.session_state.action_message = None

def mutate(fn, *args):
    ws = st.session_state.workspace
    try:
        st.session_state.workspace = fn(ws, *args, expected_revision=ws.revision)
        st.session_state.action_message = None
    except Exception as exc:
        st.session_state.action_message = type(exc).__name__ + ": " + str(exc)


def build_context_snapshot_for_turn(dialogue, active_turn_id):
    """Adapt explicit Pilot status evidence through the accepted 3B Context APIs."""
    policy_version = "draft-fixture-policy-v0.1"
    policy = ContextPolicy(policy_version=policy_version)
    state = create_context_state(
        dialogue["dialogue_id"], dialogue.get("dialogue_version", "pilot-0.1")
    )
    ordered_turns = sorted(dialogue["turns"], key=lambda t: t["sequence_index"])
    for source_turn in ordered_turns:
        if source_turn["turn_id"] == active_turn_id:
            break
        for update in source_turn.get("state_updates", []):
            evidence = update.get("status_evidence")
            if not isinstance(evidence, dict):
                raise ValueError("Pilot state update is missing explicit status_evidence")
            item_id = evidence.get("context_item_id") or update.get("context_item_id") or update.get("fact_id")
            source_turn_id = evidence.get("source_turn_id")
            pattern_id = evidence.get("source_pattern_id")
            segment_id = evidence.get("source_utterance_segment_id")
            if not all((item_id, source_turn_id, pattern_id, segment_id)):
                raise ValueError("Pilot Context provenance must explicitly identify Item, Turn, Pattern and Segment")
            source = next((t for t in dialogue["turns"] if t["turn_id"] == source_turn_id), None)
            if source is None:
                raise ValueError("Pilot Context evidence references an unknown source Turn")
            source_pattern = next((p for p in source["candidate_patterns"] if p["pattern_id"] == pattern_id), None)
            if source_pattern is None:
                raise ValueError("Pilot Context evidence references an unknown source Pattern")
            source_segment = next((s for s in source_pattern["utterance_segments"] if s["segment_id"] == segment_id), None)
            if source_segment is None:
                raise ValueError("Pilot Context evidence references an unknown source Segment")
            actor_ids = tuple(evidence.get("actor_participant_ids", ()))
            recipient_ids = tuple(evidence.get("recipient_participant_ids", ()))
            if len(actor_ids) != 1:
                raise ValueError("Pilot Context status evidence must identify exactly one actor")
            actor_id = actor_ids[0]
            recipient_id = recipient_ids[0] if recipient_ids else None
            evidence_ref = (f"pilot:{source_turn_id}:{pattern_id}:{segment_id}",)
            status = evidence.get("new_status")
            event_type = evidence.get("event_type")
            action_by_event = {
                "PROPOSAL_MADE": "PROPOSE",
                "QUESTION_RAISED": "QUESTION",
                "INFORMATION_PROVIDED": "ASSERT",
                "ACKNOWLEDGEMENT": "ASSERT",
                "CONSTRAINT_ASSERTED": "ASSERT",
                "PROPOSAL_ACCEPTED": "ACCEPT",
                "PROPOSAL_DECLINED": "ACCEPT",
                "QUESTION_ANSWERED": "ANSWER",
            }
            action = action_by_event.get(event_type)
            if action is None or not status:
                raise ValueError(f"Unsupported explicit Pilot Context event: {event_type!r}")
            current = next((item for item in state.items if item.context_item_id == item_id), None)
            if current is None:
                if action not in {"PROPOSE", "QUESTION", "ASSERT"} or evidence.get("previous_status") is not None:
                    raise ValueError("Pilot Context first event must explicitly establish a new Item")
                item_kind = {
                    "PROPOSAL": "PROPOSAL",
                    "UNRESOLVED_QUESTION": "QUESTION",
                    "QUESTION": "QUESTION",
                    "CONSTRAINT": "CONSTRAINT",
                }.get(update.get("type"), "FACT")
                speech_act = {
                    "PROPOSAL": "PROPOSAL",
                    "UNRESOLVED_QUESTION": "QUESTION",
                    "QUESTION": "QUESTION",
                }.get(update.get("type"), "INFORMATION")
                item = ContextItem(
                    context_item_id=item_id, dialogue_id=dialogue["dialogue_id"],
                    proposition_type=update.get("type", "OTHER"),
                    actor_id=actor_id, action=action.lower(),
                    target=str(update.get("fact_id") or item_id),
                    recipient_id=recipient_id, scope=dialogue["dialogue_id"],
                    evidence_refs=evidence_ref, status=status,
                    source_turn_id=source_turn_id, source_pattern_id=pattern_id,
                    source_segment_ids=(segment_id,), speech_act=speech_act,
                    status_scope=evidence.get("status_scope", "PARTICIPANT_SPECIFIC"),
                    review_status=evidence.get("review_status", "NEEDS_REVIEW"),
                    kind=item_kind,
                )
                event = ContextStatusEvent(
                    event_id=evidence["status_event_id"],
                    dialogue_id=dialogue["dialogue_id"], sequence_index=len(state.events),
                    context_item_id=item_id, actor_id=actor_id, action=action,
                    target_id=item.target, recipient_id=recipient_id,
                    scope=dialogue["dialogue_id"], evidence_refs=evidence_ref,
                    previous_status=None, new_status=status,
                    status_scope=evidence.get("status_scope", "PARTICIPANT_SPECIFIC"),
                    policy_version=evidence.get("policy_version", policy_version),
                    review_status=evidence.get("review_status", "NEEDS_REVIEW"),
                    source_turn_id=source_turn_id, source_pattern_id=pattern_id,
                    source_segment_ids=(segment_id,), source_segment_id=segment_id,
                    actor_participant_ids=actor_ids, recipient_participant_ids=recipient_ids,
                )
                state = register_context_item(state, item, event, expected_revision=state.revision)
            else:
                event = ContextStatusEvent(
                    event_id=evidence["status_event_id"],
                    dialogue_id=dialogue["dialogue_id"], sequence_index=len(state.events),
                    context_item_id=item_id, actor_id=actor_id, action=action,
                    target_id=current.target, recipient_id=recipient_id,
                    scope=dialogue["dialogue_id"], evidence_refs=evidence_ref,
                    acceptance_value=status if action == "ACCEPT" else None,
                    previous_status=evidence.get("previous_status"), new_status=status,
                    status_scope=evidence.get("status_scope", "PARTICIPANT_SPECIFIC"),
                    policy_version=evidence.get("policy_version", policy_version),
                    review_status=evidence.get("review_status", "NEEDS_REVIEW"),
                    source_turn_id=source_turn_id, source_pattern_id=pattern_id,
                    source_segment_ids=(segment_id,), source_segment_id=segment_id,
                    actor_participant_ids=actor_ids, recipient_participant_ids=recipient_ids,
                )
                state = append_context_event(
                    state, event, expected_revision=state.revision, policy=policy
                )
            if evidence.get("delivery_status") == "DELIVERED" and recipient_ids:
                delivery = ContextStatusEvent(
                    event_id=evidence["status_event_id"] + ":delivery",
                    dialogue_id=dialogue["dialogue_id"], sequence_index=len(state.events),
                    context_item_id=item_id, actor_id=actor_id, action="DELIVER",
                    target_id=current.target if current else item.target,
                    recipient_id=recipient_id, scope=dialogue["dialogue_id"],
                    evidence_refs=evidence_ref, policy_version=policy_version,
                    review_status="NEEDS_REVIEW",
                    source_turn_id=source_turn_id, source_pattern_id=pattern_id,
                    source_segment_ids=(segment_id,), source_segment_id=segment_id,
                    actor_participant_ids=actor_ids, recipient_participant_ids=recipient_ids,
                    delivery_status="DELIVERED",
                )
                state = append_context_event(
                    state, delivery, expected_revision=state.revision, policy=policy
                )
    return build_context_snapshot(state, policy)


def context_before(dialogue, turn_id):
    snapshots = dialogue.get("context_snapshots", [])
    return next((s for s in snapshots if s.get("before_turn_id") == turn_id), snapshots[-1] if snapshots else None)

st.set_page_config(page_title="ECP-MC Research Lab", layout="wide")
st.title("ECP-MC · Composition Research Lab")
st.caption("เครื่องมือวิจัยแยกส่วนสำหรับตรวจสอบ 3A Composition Core และ 3B Dialogue/Context Core — ไม่ใช่เกมหรือระบบ Production")

if "pilot" not in st.session_state:
    try:
        st.session_state.pilot, st.session_state.blueprints = load_sources()
        d0 = st.session_state.pilot["dialogues"][0]
        t0 = sorted(d0["turns"], key=lambda t: t["sequence_index"])[0]
        st.session_state.dialogue_id = d0["dialogue_id"]
        st.session_state.turn_id = t0["turn_id"]
        st.session_state.pattern_id = get_pattern(t0)["pattern_id"]
        st.session_state.initialized = False
        initialise()
    except Exception as exc:
        st.error("โหลด Research Fixture ไม่สำเร็จ: " + type(exc).__name__ + ": " + str(exc))
        st.stop()

pilot = st.session_state.pilot
st.info("Pilot: AI_REVIEWED_RESEARCH_ONLY · Blueprint: APPROVED_FOR_RESEARCH_ONLY · Human Review: NOT_PERFORMED · ทั้ง 4 มิติ: Unverified · Unicode conformance: NOT_RUN")

with st.sidebar:
    st.header("เลือกบทสนทนา")
    dlabels = {d["dialogue_id"] + " · " + d["title"]: d["dialogue_id"] for d in pilot["dialogues"]}
    dlabel = st.selectbox("Dialogue", list(dlabels), index=list(dlabels.values()).index(st.session_state.dialogue_id), key="dialogue_picker")
    if dlabels[dlabel] != st.session_state.dialogue_id:
        st.session_state.dialogue_id = dlabels[dlabel]
        d = get_dialogue(pilot, st.session_state.dialogue_id)
        t = sorted(d["turns"], key=lambda x: x["sequence_index"])[0]
        st.session_state.turn_id, st.session_state.pattern_id = t["turn_id"], get_pattern(t)["pattern_id"]
        initialise()
        st.rerun()

dialogue = get_dialogue(pilot, st.session_state.dialogue_id)
turns = sorted(dialogue["turns"], key=lambda t: t["sequence_index"])
with st.sidebar:
    tlabels = {t["turn_id"] + " · " + t["speaker_id"] + " → " + str(t.get("addressee_id") or "—"): t["turn_id"] for t in turns}
    tlabel = st.selectbox("Turn", list(tlabels), index=list(tlabels.values()).index(st.session_state.turn_id), key="turn_picker")
    if tlabels[tlabel] != st.session_state.turn_id:
        st.session_state.turn_id = tlabels[tlabel]
        t = get_turn(dialogue, st.session_state.turn_id)
        st.session_state.pattern_id = get_pattern(t)["pattern_id"]
        initialise()
        st.rerun()

turn = get_turn(dialogue, st.session_state.turn_id)
with st.sidebar:
    plabels = {p["pattern_id"] + " · " + p.get("relation", "candidate"): p["pattern_id"] for p in turn["candidate_patterns"]}
    plabel = st.selectbox("Candidate Pattern", list(plabels), index=list(plabels.values()).index(st.session_state.pattern_id), key="pattern_picker")
    if plabels[plabel] != st.session_state.pattern_id:
        st.session_state.pattern_id = plabels[plabel]
        initialise()
        st.rerun()
    st.caption("Pattern relation ไม่ได้กำหนด REQUIRED / ALTERNATIVE / DECOY")
    if st.button("เริ่ม Session ใหม่ (Reset)", key="reset_session", use_container_width=True):
        sid = uuid4().hex
        st.session_state.dialogue_session = create_dialogue_session(sid, dialogue["dialogue_id"], dialogue.get("dialogue_version", "pilot-0.1"))
        st.session_state.workspace = None
        st.session_state.initialized = False
        st.session_state.action_message = None
    if not st.session_state.initialized:
        if st.button("เริ่มจาก Research Fixture", key="start_fixture", use_container_width=True):
            initialise()
            st.rerun()

if not st.session_state.initialized:
    st.warning("Session นี้ว่างอยู่หลัง Reset — กด เริ่มจาก Research Fixture เพื่อเริ่มรอบใหม่")
    st.stop()

workspace = st.session_state.workspace
session = st.session_state.dialogue_session
pattern = st.session_state.active_pattern
st.subheader(dialogue["title"] + " · " + turn["turn_id"])
st.write("**สถานการณ์:** " + dialogue.get("setting", "—"))
st.write("**เจตนาการสื่อสาร:** " + turn.get("communicative_intent", "—"))
st.write("**ผู้พูด:** " + turn["speaker_id"] + "　 **ผู้รับสาร:** " + str(turn.get("addressee_id") or "—"))
st.caption("reply_to=" + str(turn.get("reply_to_turn_ids", [])) + " · depends_on=" + str(turn.get("depends_on_turn_ids", [])))

with st.expander("Dialogue History (เรียงตามลำดับ Turn)", expanded=True):
    for item in turns:
        history_pattern = pattern if item["turn_id"] == turn["turn_id"] else get_pattern(item)
        st.markdown("**" + item["turn_id"] + "** · " + item["speaker_id"] + " → " + str(item.get("addressee_id") or "—"))
        st.write(item.get("communicative_intent", "—"))
        st.caption("Candidate Patterns: " + str(len(item["candidate_patterns"])) + " · Active history Pattern: " + history_pattern["pattern_id"])
        for segment in history_pattern["utterance_segments"]:
            st.caption("Segment " + segment["segment_id"] + " · " + segment["text"])

left, right = st.columns([1, 1.2])
with left:
    st.subheader("Character Token Pool")
    pool = [x for x in workspace.tokens if x.current_location == "SOURCE_POOL"]
    st.caption(str(len(workspace.tokens)) + " instances · duplicate graphemes retain distinct IDs")
    if pool:
        options = {x.grapheme + " · " + x.character_instance_id: x.character_instance_id for x in pool}
        chosen = st.selectbox("เลือก Character Token instance", list(options), key="token_pool_select")
        if st.button("เพิ่ม Token ต่อท้าย", key="place_token"):
            mutate(place_instance, options[chosen], len(workspace.ordered_instance_ids()))
            st.rerun()
    with st.expander("รายการ Token ทั้งหมด"):
        for x in workspace.tokens:
            st.write(x.grapheme + " · " + x.character_instance_id + " · " + x.current_location + " · " + x.source_role)

    st.subheader("Punctuation Pool (แยกจาก Character Tokens)")
    pp = [x for x in workspace.punctuation if x.current_location == "PUNCTUATION_POOL"]
    if pp:
        popts = {x.mark + " · " + x.punctuation_instance_id: x.punctuation_instance_id for x in pp}
        pchoice = st.selectbox("เลือกเครื่องหมาย", list(popts), key="punct_pool_select")
        ppos = st.number_input("ตำแหน่ง", min_value=0, max_value=len(workspace.ordered_instance_ids()), value=len(workspace.ordered_instance_ids()), key="punct_place_position")
        if st.button("วางเครื่องหมาย", key="place_punctuation"):
            mutate(place_punctuation, popts[pchoice], int(ppos))
            st.rerun()
    placed_p = [x for x in workspace.punctuation if x.current_location == "PUNCTUATION_SEQUENCE"]
    if placed_p:
        pmap = {x.mark + " · " + x.punctuation_instance_id: x.punctuation_instance_id for x in placed_p}
        pc = st.selectbox("เครื่องหมายที่วางแล้ว", list(pmap), key="placed_punct_select")
        pid = pmap[pc]
        current = next(x for x in placed_p if x.punctuation_instance_id == pid)
        pnew = st.number_input("ย้ายไปตำแหน่ง", min_value=0, max_value=len(workspace.ordered_instance_ids()), value=min(current.position, len(workspace.ordered_instance_ids())), key="punct_move_position")
        a, b = st.columns(2)
        if a.button("ย้าย", key="move_punctuation"):
            mutate(move_punctuation, pid, int(pnew))
            st.rerun()
        if b.button("นำออก", key="remove_punctuation"):
            mutate(remove_punctuation, pid)
            st.rerun()

with right:
    st.subheader("Composition Workspace")
    st.write("Mode: " + workspace.mode + " · Revision: " + str(workspace.revision))
    mode = st.radio("Composition Mode", ["WORD_FIRST", "SENTENCE_FIRST"], index=0 if workspace.mode == "WORD_FIRST" else 1, horizontal=True, key="composition_mode")
    if mode != workspace.mode:
        mutate(switch_mode, mode)
        st.rerun()
    ids = workspace.ordered_instance_ids()
    token_map = workspace.token_map()
    refs = list(workspace.sentence_order) if workspace.mode == "SENTENCE_FIRST" else list(workspace.word_order)
    if workspace.mode == "SENTENCE_FIRST":
        st.write("ลำดับที่วาง: " + "　".join(token_map[i].grapheme + " · " + i for i in ids))
    else:
        visible = []
        for atom in workspace.word_order:
            if atom.startswith("token:"):
                i = atom.split(":", 1)[1]
                visible.append(token_map[i].grapheme + " · " + i)
            else:
                gid = atom.split(":", 1)[1]
                visible.append("Group " + gid + " [" + "".join(token_map[i].grapheme for i in workspace.group_map()[gid].member_instance_ids) + "]")
        st.write("ลำดับที่วาง: " + "　".join(visible))
    if refs:
        ref = st.selectbox("เลือกรายการเพื่อเลื่อนลำดับ", refs, key="reorder_select")
        a, b = st.columns(2)
        for col, label, offset, key in ((a, "เลื่อนขึ้น", -1, "move_up"), (b, "เลื่อนลง", 1, "move_down")):
            if col.button(label, key=key):
                new = list(refs)
                i = new.index(ref)
                j = i + offset
                if 0 <= j < len(new):
                    new[i], new[j] = new[j], new[i]
                    mutate(reorder, tuple(new))
                st.rerun()
    if workspace.mode == "WORD_FIRST":
        with st.expander("Word Group Operations (ไม่สร้าง Group อัตโนมัติ)"):
            if len(ids) >= 2:
                members = st.multiselect("เลือก Token ที่วางติดกันตามลำดับ", ids, format_func=lambda i: token_map[i].grapheme + " · " + i, key="group_members")
                if st.button("สร้าง Group", key="create_group"):
                    mutate(create_group, tuple(members))
                    st.rerun()
            if workspace.groups:
                gid = st.selectbox("Group ที่ต้องการแยก", [g.group_id for g in workspace.groups], key="ungroup_select")
                if st.button("Ungroup", key="ungroup"):
                    mutate(ungroup, gid)
                    st.rerun()
    if ids:
        remove_id = st.selectbox("เลือก Token เพื่อนำกลับ Pool", ids, format_func=lambda i: token_map[i].grapheme + " · " + i, key="remove_token_select")
        if st.button("นำ Token กลับ Pool", key="remove_token"):
            mutate(remove_instance, remove_id)
            st.rerun()
    result = reconstruct_utterance(workspace)
    st.markdown("### ผลการประกอบ (Core Reconstruction)")
    st.markdown("<div style='font-size:1.7rem;padding:.6rem;border:1px solid #888;border-radius:8px'>" + (result.assembled_utterance or "　") + "</div>", unsafe_allow_html=True)
    st.caption("Construction: " + workspace.construction_status + " · Submission: " + workspace.submission_status)
    with st.expander("Segment / Provenance Mapping"):
        for seg in pattern.get("segment_records", []):
            st.write(seg["segment_id"] + " · " + seg["source_text"] + " · " + str(seg.get("communicative_function")))
        st.json({
            "character_tokens": [{"character_instance_id": x["character_instance_id"], "source_item_id": x["source_item_id"], "source_role": x["source_role"], "provenance": x["provenance"]} for x in result.source_provenance],
            "punctuation_instances": list(result.punctuation_instances),
        })
    complete = all(x.current_location != "SOURCE_POOL" for x in workspace.tokens) and all(x.current_location == "PUNCTUATION_SEQUENCE" for x in workspace.punctuation)
    st.caption("Structural readiness = วางครบทุก Character Token และ Punctuation instance; ไม่ใช่การตัดสินความถูกต้องทางภาษา")
    if st.button("ส่ง Reconstruction เข้า Dialogue Session", key="submit_reconstruction"):
        try:
            candidate = submit(workspace, expected_revision=workspace.revision, structural_policy_passed=complete)
            if candidate.submission_status == "SUBMITTED":
                rr = reconstruct_utterance(candidate)
                updated_session = record_submission(
                    st.session_state.dialogue_session, rr, submission_id=uuid4().hex,
                    expected_revision=st.session_state.dialogue_session.revision)
                st.session_state.workspace = candidate
                st.session_state.dialogue_session = updated_session
                st.session_state.action_message = "บันทึก immutable submission แล้ว"
            else:
                st.session_state.workspace = candidate
                st.session_state.action_message = "ยังไม่ครบโครงสร้าง จึงคงเป็น DRAFT"
        except Exception as exc:
            st.session_state.action_message = type(exc).__name__ + ": " + str(exc)
        st.rerun()

if st.session_state.action_message:
    st.info(st.session_state.action_message)

st.divider()
st.subheader("Dialogue Session / Submission History")
st.write("Session ID: " + session.session_id + " · Session revision: " + str(session.revision))
st.write("Turns: " + str(len(session.turns)) + " · Submissions: " + str(len(session.submissions)) + " · Confirmations: " + str(len(session.learner_confirmation_events)))
for sub in session.submissions:
    with st.expander("Submission " + str(sub.sequence_index + 1) + " · " + sub.turn_id + " · " + sub.assembled_utterance):
        st.write("SHA-256: " + sub.snapshot_sha256)
        confirmed = any(e.submission_id == sub.submission_id for e in session.learner_confirmation_events)
        st.write("Learner confirmation: " + ("CONFIRMED" if confirmed else "NOT_CONFIRMED"))
        if not confirmed and st.button("ยืนยัน Submission นี้ในฐานะผู้ส่ง", key="confirm_" + sub.submission_id):
            try:
                st.session_state.dialogue_session = confirm_submission(
                    session, event_id=uuid4().hex, submission_id=sub.submission_id,
                    learner_id=sub.speaker_id, expected_revision=session.revision,
                    evidence_refs=("learner-confirmation:" + sub.submission_id,))
                st.session_state.action_message = "บันทึก Learner Confirmation แล้ว โดยไม่เปลี่ยน Context/Evaluation"
            except Exception as exc:
                st.session_state.action_message = type(exc).__name__ + ": " + str(exc)
            st.rerun()

st.divider()
st.subheader("Context Continuity (3B Context Engine Snapshot)")
try:
    context_snapshot = build_context_snapshot_for_turn(dialogue, turn["turn_id"])
    st.session_state.context_snapshot = context_snapshot
    speaker_knowledge = [
        row for row in context_snapshot.participant_knowledge
        if row.participant_id == turn["speaker_id"]
    ]
    accessible_ids = tuple(sorted(
        row.context_item_id for row in speaker_knowledge
        if row.delivery_status == "DELIVERED"
    ))
    st.write("Snapshot ID: " + context_snapshot.snapshot_id + " · Policy: " + context_snapshot.policy_version)
    st.write("Accessible to current speaker (explicit delivery only): " + (", ".join(accessible_ids) if accessible_ids else "ไม่มีรายการที่ส่งถึงผู้พูดก่อน Turn นี้"))
    if context_snapshot.items:
        st.dataframe([{
            "Context Item ID": item.context_item_id,
            "Lifecycle": item.status,
            "Staleness": item.staleness_status,
            "Origin Turn": item.source_turn_id,
            "Origin Pattern": item.source_pattern_id,
            "Origin Segments": ", ".join(item.source_segment_ids),
            "Review": item.review_status,
        } for item in context_snapshot.items], use_container_width=True, hide_index=True)
    else:
        st.caption("Snapshot นี้ยังไม่มี Context Items ก่อน Turn ปัจจุบัน")
    if speaker_knowledge:
        st.caption("Participant Knowledge ของผู้พูด (แยก Delivery / Acknowledgement / Knowledge / Belief / Acceptance):")
        st.dataframe([{
            "Context Item": row.context_item_id,
            "Delivery": row.delivery_status,
            "Acknowledgement": row.acknowledgement_status,
            "Knowledge": row.knowledge_status,
            "Belief": row.belief_status,
            "Acceptance": row.acceptance_status,
        } for row in speaker_knowledge], use_container_width=True, hide_index=True)
    referent_ids = tuple(sorted({item.referent_id for item in context_snapshot.items if item.referent_id}))
    if referent_ids:
        st.caption("Referent resolution (3B Core; explicit accessible Context Item IDs only):")
        for referent_id in referent_ids:
            resolution = resolve_context_referent(
                context_snapshot, referent_id,
                accessible_context_item_ids=accessible_ids,
            )
            st.write(referent_id + " · " + resolution.status + " · " + str(resolution.resolved_value or ""))
    else:
        st.caption("Pilot นี้ไม่มี explicit referent_id ใน Context Items ก่อน Turn นี้; จึงไม่อนุมาน referent จาก Transcript และไม่สร้างผลลัพธ์แทนข้อมูลที่ไม่มี")
    st.caption("Context snapshot ถูกสร้างด้วย 3B Context Engine จาก status evidence และ Turn/Pattern/Segment provenance ที่ระบุใน Pilot; review ยังคง NEEDS_REVIEW และไม่มีการ promote สถานะ")
except Exception as exc:
    st.error("สร้าง Context Engine snapshot ไม่สำเร็จ: " + type(exc).__name__ + ": " + str(exc))

st.subheader("Four Independent Linguistic Dimensions")
ev = pattern.get("evaluation_status", {})
cols = st.columns(4)
for col, dim in zip(cols, DIMS):
    col.metric(dim, ev.get(dim, "Unverified"))
st.caption("ทั้งสี่มิติแยกจากกันและคง Unverified; UI ไม่มีคำสั่งแก้สถานะหรืออนุมัติเนื้อหา")
st.caption("Sources: " + PILOT_REF + " · " + BLUEPRINT_REF)
