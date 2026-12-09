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


