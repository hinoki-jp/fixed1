import os
import json
from urllib.error import URLError
from urllib.parse import urlencode

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from src.game_results_client import GameResultsClient


st.set_page_config(page_title="Game Results", page_icon="🎮", layout="wide")
st.title("🎮 Game Results")
st.caption("ประวัติการสร้างประโยคและผลประเมินจาก Play History")

def _server_setting(name, default=""):
    try:
        secret_value = st.secrets.get(name, "")
    except StreamlitSecretNotFoundError:
        secret_value = ""
    return str(secret_value or os.environ.get(name, default)).strip()


backend_url = _server_setting("GAME_BACKEND_URL", "http://127.0.0.1:8765")
scenario_id = st.text_input("Scenario ID (optional)").strip()
limit = st.slider("จำนวนรายการ", min_value=10, max_value=500, value=100, step=10)
date_from = st.date_input("ตั้งแต่วันที่", value=None)
date_to = st.date_input("ถึงวันที่", value=None)

query = {"limit": limit}
if scenario_id:
    query["scenario_id"] = scenario_id
if date_from is not None:
    query["since"] = date_from.isoformat()
if date_to is not None:
    query["until"] = date_to.isoformat()
query_string = urlencode(query)
api_key = _server_setting("GAME_RESULTS_API_KEY")
client = GameResultsClient(backend_url, api_key)

if st.button("โหลดประวัติ", type="primary") or "game_results_rows" not in st.session_state:
    try:
        st.session_state.game_results_rows = client.list_results(query_string)
        st.session_state.game_results_error = ""
    except (URLError, TimeoutError, ValueError) as error:
        st.session_state.game_results_rows = []
        st.session_state.game_results_error = str(error)

if st.session_state.get("game_results_error"):
    st.error("Backend หรือ Play History ยังไม่พร้อมใช้งาน")
    st.caption(st.session_state.game_results_error)

rows = st.session_state.get("game_results_rows", [])
if rows:
    search = st.text_input("ค้นหาประโยคหรือ Session ID").strip().casefold()
    filtered = [row for row in rows if not search or search in str(row.get("constructed_sentence", "")).casefold()
                or search in str(row.get("session_id", "")).casefold()]
    table = []
    for row in filtered:
        evaluation = row.get("evaluation") or {}
        dimensions = evaluation.get("dimensions", {}) if isinstance(evaluation, dict) else {}
        table.append({
            "เวลา": row.get("created_at", ""), "Scenario": row.get("scenario_id", ""),
            "ประโยค": row.get("constructed_sentence", ""),
            "สถานะ": row.get("processing_status", ""),
            "การบันทึก": row.get("persistence_status", ""),
            "ผลภาษา": evaluation.get("evaluation_status", "") if isinstance(evaluation, dict) else "",
            "Grammar": dimensions.get("grammar", {}).get("status", ""),
            "Naturalness": dimensions.get("naturalness", {}).get("status", ""),
            "Context": dimensions.get("context", {}).get("status", ""),
            "Meaning": dimensions.get("meaning", {}).get("status", ""),
        })
    st.dataframe(pd.DataFrame(table), hide_index=True)
    with st.expander("รายละเอียดผลที่เลือก"):
        selected = st.selectbox("Play ID", [row.get("play_id", "") for row in filtered])
        record = next(row for row in filtered if row.get("play_id") == selected)
        prompt_snapshot = record.get("prompt_snapshot", "")
        try:
            prompt_snapshot = json.loads(prompt_snapshot) if isinstance(prompt_snapshot, str) else prompt_snapshot
        except json.JSONDecodeError:
            pass
        if isinstance(prompt_snapshot, dict):
            st.write("Situation:", prompt_snapshot.get("situation", ""))
            st.write("Prompt:", prompt_snapshot.get("prompt", ""))
        else:
            st.write("Prompt/Situation:", prompt_snapshot)
        st.write("ประโยค:", record.get("constructed_sentence", ""))
        st.write("Processing Status:", record.get("processing_status", ""))
        st.write("Persistence Status:", record.get("persistence_status", ""))
        st.json(record.get("evaluation") or {"error": record.get("error")})
        st.write("Tatoeba references:")
        st.json(record.get("source_refs", []))
        st.write("Jitendex entry references:")
        st.json(record.get("jitendex_refs", []))
    try:
        csv_data = client.export_csv(query_string)
        st.download_button("Export CSV", data=csv_data, file_name="game_results.csv", mime="text/csv")
    except (URLError, TimeoutError):
        st.info("CSV Export ยังไม่พร้อมใช้งาน")
elif not st.session_state.get("game_results_error"):
    st.info("ยังไม่มี Play History ที่ตรงกับตัวกรอง")

