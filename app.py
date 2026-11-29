import json

import pandas as pd
import streamlit as st

from src.dictionary import DATABASE_PATH
from src.quiz import LEVEL_LABELS, QuizPoolError, generate_vocabulary_quiz
from src.translator import translate_and_explain


st.set_page_config(page_title="ことばの使い方ラボ", page_icon="📖", layout="wide")
st.title("📖 ことばの使い方ラボ")
st.subheader("Japanese Context & Practice Lab")

mode = st.radio("เลือกโหมด", ["ค้นหาใน Jitendex", "สุ่ม Quiz"], horizontal=True)

if mode == "ค้นหาใน Jitendex":
    st.write("ค้นหาคำศัพท์ วลี รูปสะกด และรูปผันจาก Jitendex")
    if not DATABASE_PATH.exists():
        st.error(f"ไม่พบฐานข้อมูล Jitendex: {DATABASE_PATH}")
    else:
        with st.form("dictionary_lookup"):
            japanese_text = st.text_area(
                "ข้อความภาษาญี่ปุ่น", placeholder="例：何時間も海を眺めた。", height=130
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
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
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

else:
    st.write("สุ่มคำศัพท์จาก Jitendex แล้วเลือกคำอ่านที่ถูกต้อง")
    st.caption("ระดับ 1–5 เป็นความยากโดยประมาณจากป้ายความถี่และรูปคำ ไม่ใช่ระดับ JLPT")

    with st.form("quiz_setup"):
        level = st.selectbox(
            "ระดับความยาก",
            options=list(LEVEL_LABELS),
            format_func=lambda value: f"ระดับ {value} — {LEVEL_LABELS[value]}",
        )
        question_count = st.number_input("จำนวนคำถาม", min_value=1, max_value=5, value=3, step=1)
        start_quiz = st.form_submit_button("สุ่มคำถาม", type="primary")

    if start_quiz:
        try:
            st.session_state["quiz_questions"] = generate_vocabulary_quiz(int(level), int(question_count))
            st.session_state["quiz_level"] = int(level)
            st.session_state["quiz_run_id"] = st.session_state.get("quiz_run_id", 0) + 1
            st.session_state["quiz_submission"] = None
        except QuizPoolError as error:
            st.session_state["quiz_questions"] = []
            st.session_state["quiz_submission"] = None
            st.warning(str(error))
        except Exception as error:
            st.error("สร้าง Quiz จาก Jitendex ไม่สำเร็จ")
            st.exception(error)

    questions = st.session_state.get("quiz_questions", [])
    if questions:
        st.markdown(f"**ระดับ {st.session_state.get('quiz_level')} · {len(questions)} ข้อ**")
        run_id = st.session_state.get("quiz_run_id", 0)
        with st.form("quiz_answers"):
            selected_answers = []
            for number, question in enumerate(questions, start=1):
                st.markdown(f"**{number}. {question['question']}**")
                selected_answers.append(st.radio(
                    "เลือกคำตอบ",
                    question["choices"],
                    index=None,
                    key=f"quiz_{run_id}_{number}",
                    label_visibility="collapsed",
                ))
            submit_answers = st.form_submit_button("ตรวจคำตอบ")

        if submit_answers:
            st.session_state["quiz_submission"] = selected_answers

        submitted_answers = st.session_state.get("quiz_submission")
        if submitted_answers is not None:
            correct_count = sum(
                answer == question["reading"]
                for answer, question in zip(submitted_answers, questions)
            )
            st.subheader(f"คะแนน {correct_count} / {len(questions)}")
            for number, (answer, question) in enumerate(zip(submitted_answers, questions), start=1):
                if answer == question["reading"]:
                    st.success(f"ข้อ {number}: ถูก — {question['word']} อ่านว่า {question['reading']}")
                else:
                    st.error(f"ข้อ {number}: คำตอบคือ {question['reading']} ({question['word']})")
                if question.get("definition"):
                    st.caption(question["definition"])

    st.caption("Quiz อ้างอิงรูปแบบ question/answers ของ KanjiQuizBot และใช้ข้อมูลคำจาก Jitendex ในเครื่อง")
