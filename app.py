import json
import os

import pandas as pd
import streamlit as st

# Streamlit Cloud secrets stay server-side; environment variables take precedence.
for _secret_name in ("TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN"):
    if not os.environ.get(_secret_name, "").strip():
        try:
            _secret_value = st.secrets.get(_secret_name, "")
        except Exception:
            _secret_value = ""
        if _secret_value:
            os.environ[_secret_name] = str(_secret_value)

from src.dictionary import DATABASE_PATH
from src.translator import translate_and_explain


st.set_page_config(page_title="ことばの使い方ラボ", page_icon="📖", layout="wide")
st.title("📖 ことばの使い方ラボ")
st.subheader("Japanese Context & Practice Lab")

mode = st.radio("เลือกโหมด", ["ค้นหาใน Jitendex"], horizontal=True)

if mode == "ค้นหาใน Jitendex":
    st.write("ค้นหาคำศัพท์ วลี รูปสะกด และรูปผันจาก Jitendex")
    if not os.environ.get("TURSO_DATABASE_URL", "").strip() and not DATABASE_PATH.exists():
        st.error(f"ไม่พบฐานข้อมูล Jitendex: {DATABASE_PATH}")
    else:
        with st.form("dictionary_lookup"):
            japanese_text = st.text_area(
                "ข้อความภาษาญี่ปุ่น", placeholder="こんにちは", height=130
            )
            submitted = st.form_submit_button("ค้นหา", type="primary")

        if submitted:
            if not japanese_text.strip():
                st.warning("กรุณาป้อนข้อความภาษาญี่ปุ่นก่อน")
            else:
                try:
                    with st.spinner("กำลังค้นใน Jitendex…"):
                        st.session_state["dictionary_result"] = translate_and_explain(japanese_text.strip())
                        st.session_state["dictionary_source"] = japanese_text.strip()
                except Exception as error:
                    st.error("ค้นข้อมูลใน Jitendex ไม่สำเร็จ")
                    st.exception(error)

        result = st.session_state.get("dictionary_result")
        if result:
            st.divider()
            st.header("ผลการค้นหา")
            st.markdown("**ข้อความต้นฉบับ**")
            st.write(st.session_state.get("dictionary_source", ""))

            lookup_results = result.get("lookup_results", [])
            dictionary_data = result.get("dictionary_data", [])
            rows = []
            for item in dictionary_data:
                definitions = item.get("definitions")
                if isinstance(definitions, list):
                    definitions_text = "; ".join(str(value) for value in definitions)
                elif isinstance(definitions, dict):
                    definitions_text = json.dumps(definitions, ensure_ascii=False)
                else:
                    definitions_text = str(definitions or "")
                pos = item.get("part_of_speech")
                if isinstance(pos, list):
                    pos = ", ".join(str(value) for value in pos)
                rows.append({
                    "คำศัพท์": item.get("dictionary_word") or item.get("word", ""),
                    "คำอ่าน": item.get("reading", ""),
                    "ชนิดคำ": pos or "",
                    "ความหมายจาก Jitendex": definitions_text,
                    "Entry ID": item.get("entry_id", ""),
                })

            if not lookup_results:
                st.info("ไม่พบ entry ที่ตรงกับวลีหรือคำที่แยกได้ ลองตรวจรูปสะกด")
            else:
                st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
                st.subheader("รายละเอียด entry")
                for item in lookup_results:
                    for entry in item.get("entries", []):
                        title = (
                            f"{entry.get('word', '')} · {entry.get('reading', '')} · "
                            f"Entry {entry.get('entry_id', '')}"
                        )
                        with st.expander(title):
                            st.json(entry, expanded=True)

            st.download_button(
                "ดาวน์โหลดผลการค้นหา CSV",
                data=pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                file_name="jitendex_entries.csv",
                mime="text/csv",
                disabled=not bool(lookup_results),
            )

    st.caption("Dictionary: Jitendex · Tokenizer: SudachiPy")

# Game evaluation is a separate section below Dictionary Lookup.
# It calls the existing backend workflow; credentials remain server-side.
st.divider()
st.header("🎮 Game — แยกคำ / Evaluate")
st.caption("ส่วนนี้แยกจาก Dictionary Lookup และจะเรียก Jitendex บน Turso กับ Gemini เมื่อกดปุ่มเท่านั้น")

with st.form("game_translate_and_explain"):
    game_japanese_text = st.text_area(
        "ประโยคภาษาญี่ปุ่นสำหรับ Evaluate",
        placeholder="学校へ行きます。",
        height=100,
        key="game_evaluate_text",
    )
    game_evaluate_submitted = st.form_submit_button("แยกคำ / Evaluate", type="primary")

if game_evaluate_submitted:
    if not game_japanese_text.strip():
        st.warning("กรุณาป้อนประโยคภาษาญี่ปุ่นก่อน")
    else:
        import uuid as _uuid
        from urllib.error import HTTPError as _HTTPError, URLError as _URLError
        from urllib.request import Request as _Request, urlopen as _urlopen

        _backend_url = os.environ.get("GAME_BACKEND_URL", "").strip()
        if not _backend_url:
            try:
                _backend_url = str(st.secrets.get(
                    "GAME_BACKEND_URL", "https://kotoba-backend-yz7b.onrender.com"
                )).strip()
            except Exception:
                _backend_url = "https://kotoba-backend-yz7b.onrender.com"
        _payload = {
            "request_id": _uuid.uuid4().hex,
            "segment_id": 1,
            "text": game_japanese_text.strip(),
        }
        _request = _Request(
            _backend_url.rstrip("/") + "/evaluate",
            data=json.dumps(_payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with st.spinner("กำลังค้น Jitendex บน Turso และให้ Gemini วิเคราะห์…"):
                with _urlopen(_request, timeout=60) as _response:
                    _result = json.loads(_response.read().decode("utf-8"))
            st.session_state["game_translate_explain_result"] = _result.get("result")
            st.session_state["game_translate_explain_error"] = ""
            st.session_state["game_translate_explain_source"] = game_japanese_text.strip()
        except _HTTPError as _error:
            try:
                _error_body = json.loads(_error.read().decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                _error_body = {}
            _error_detail = _error_body.get("error", {})
            st.session_state["game_translate_explain_error"] = str(
                _error_detail.get("message", "Backend ปฏิเสธคำขอ (HTTP %d)" % _error.code)
            )
            st.session_state.pop("game_translate_explain_result", None)
        except (_URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
            st.session_state["game_translate_explain_error"] = (
                "เชื่อมต่อ Backend หรืออ่านผลตอบกลับไม่ได้ กรุณาลองใหม่ภายหลัง"
            )
            st.session_state.pop("game_translate_explain_result", None)

if st.session_state.get("game_translate_explain_error"):
    st.error("Evaluate ไม่สำเร็จ: " + st.session_state["game_translate_explain_error"])

_game_result = st.session_state.get("game_translate_explain_result")
if isinstance(_game_result, dict):
    _analysis = _game_result.get("analysis", {})
    if isinstance(_analysis, dict):
        st.markdown("**ข้อความต้นฉบับ**")
        st.write(_analysis.get("original_text", st.session_state.get("game_translate_explain_source", "")))
        st.subheader("Translation")
        st.write(_analysis.get("translation", ""))
        st.subheader("ความหมายของประโยค")
        st.write(_analysis.get("sentence_meaning", ""))

        _vocabulary = _analysis.get("vocabulary", [])
        if _vocabulary:
            st.subheader("Vocabulary")
            st.dataframe(pd.DataFrame([
                {
                    "คำศัพท์": item.get("word", ""),
                    "คำอ่าน": item.get("reading", ""),
                    "ความหมายในประโยค": item.get("meaning_in_context", ""),
                    "ความหมายจาก Jitendex": "; ".join(item.get("dictionary_definitions", [])),
                    "Entry ID": item.get("entry_id", ""),
                }
                for item in _vocabulary if isinstance(item, dict)
            ]), width="stretch", hide_index=True)

        _grammar_points = _analysis.get("grammar_points", [])
        if _grammar_points:
            st.subheader("Grammar Points")
            for _point in _grammar_points:
                if isinstance(_point, dict):
                    st.markdown("**%s** — %s" % (
                        _point.get("pattern", ""), _point.get("explanation", "")
                    ))
                    if _point.get("example"):
                        st.caption(_point["example"])

        st.subheader("Nuance")
        st.write(_analysis.get("nuance", ""))

        _csv_columns = [
            "section", "original_text", "translation", "sentence_meaning",
            "word", "reading", "meaning_in_context", "dictionary_definitions", "entry_id",
            "grammar_pattern", "grammar_explanation", "grammar_example", "nuance",
        ]
        _csv_rows = [{
            "section": "summary",
            "original_text": _analysis.get("original_text", ""),
            "translation": _analysis.get("translation", ""),
            "sentence_meaning": _analysis.get("sentence_meaning", ""),
            "nuance": _analysis.get("nuance", ""),
        }]
        for _item in _vocabulary:
            if isinstance(_item, dict):
                _definitions = _item.get("dictionary_definitions", [])
                _csv_rows.append({
                    "section": "vocabulary",
                    "word": _item.get("word", ""),
                    "reading": _item.get("reading", ""),
                    "meaning_in_context": _item.get("meaning_in_context", ""),
                    "dictionary_definitions": "; ".join(str(value) for value in _definitions)
                        if isinstance(_definitions, list) else str(_definitions or ""),
                    "entry_id": _item.get("entry_id", ""),
                })
        for _point in _grammar_points:
            if isinstance(_point, dict):
                _csv_rows.append({
                    "section": "grammar",
                    "grammar_pattern": _point.get("pattern", ""),
                    "grammar_explanation": _point.get("explanation", ""),
                    "grammar_example": _point.get("example", ""),
                })
        st.download_button(
            "Download as CSV",
            data=pd.DataFrame(_csv_rows, columns=_csv_columns).to_csv(index=False).encode("utf-8-sig"),
            file_name="game_translate_explain.csv",
            mime="text/csv",
            key="download_game_translate_explain_csv",
        )



