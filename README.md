# ことばの使い方ラボ

แอป Streamlit สำหรับค้นคำญี่ปุ่นแบบวลี รูปเขียนอื่น reading และรูปผัน โดยเก็บตัวเชื่อมต่อของแต่ละพจนานุกรมแยกจากกัน

## ติดตั้งและเปิดใช้

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

สำหรับเครื่องพัฒนา ใช้ `JITENDEX_DB` ชี้ไปยังไฟล์ SQLite ได้ ส่วน Streamlit Cloud ให้ตั้ง `TURSO_DATABASE_URL` และ `TURSO_AUTH_TOKEN` เป็น Secrets ฝั่ง Server (ใช้ Read-only token); แอปจะเลือก Turso เมื่อมี URL และไม่ต้องบรรจุฐานข้อมูล Jitendex ลง GitHub

## วิธีค้นหา

- SudachiPy แยก token และสร้างวลีจากช่วง token (ไม่ลอง substring ทุกตำแหน่ง) เช่น `ごめんなさい、遅れました` จะค้นวลี `ごめんなさい` และ token รูปพื้นฐาน `遅れる`.
- หนึ่งข้อความใช้คำสั่ง SQLite แบบรวม โดยค้น `word IN (...) OR reading IN (...)` ผ่านดัชนี `idx_word` และ `idx_reading`; ไม่มีการวนอ่านทั้งตารางและไม่มี `LIKE` scan.
- วิธีนี้รองรับคำที่เก็บเป็น kanji แต่มี reading ตรงกับ kana ที่ป้อน เช่น `御免なさい` / `ご免なさい` มี reading `ごめんなさい`.
- `score` เป็นข้อความในฐานข้อมูล จึงเรียงด้วย `CAST(score AS REAL)` เพื่อป้องกัน TypeError.
- ตารางที่ใช้คือ `terms` พร้อมคอลัมน์ `id`, `word`, `reading`, `term_tags`, `entry_id`, `rules`, `score`, `part_of_speech`, `definitions`, `examples`, `attribution`, `forms`, `raw_entry_json`.

## ตัวเชื่อมต่อพจนานุกรม

`JitendexSQLiteAdapter` ใช้คำค้น phrase-aware จาก SudachiPy และอ่าน Jitendex ผ่าน SQLite ในเครื่องหรือ Turso ผ่าน `src/turso_sqlite_adapter.py`; Turso adapter อนุญาตเฉพาะ `SELECT` แบบ parameterized. Dictionary Lookup แสดงผลจาก Jitendex โดยตรงและไม่เรียก Gemini

## Dictionary Lookup

การค้นหาคงการวิเคราะห์ SudachiPy, phrase-aware lookup, Surface/Base Form, Reading, Forms/Aliases, การลดผลซ้ำ, รายละเอียด Entry และ CSV export จาก Jitendex ไว้ การแสดงผลจากพจนานุกรมไม่รอ Gemini.

## Game Results

Streamlit multipage UI มีหน้า `pages/2_Game_Results.py` แยกจาก Dictionary Lookup. หน้านี้อ่าน Play History ผ่าน Game Backend API, แสดงสถานะการประเมินและบันทึก, กรอง Scenario/วันที่/ข้อความ และ Export CSV. ต้องตั้ง `GAME_BACKEND_URL` และ `GAME_RESULTS_API_KEY` ใน server environment หรือ Streamlit Secrets; Game Backend ต้อง deploy แยกและใช้ Persistent Disk สำหรับ SQLite Play History.

## Sentence data model

`src/sentence_model.py` defines `SentenceData`, the shared record for sentence text and its learning data. It contains no Dictionary fields. It validates required fields, sentence type, grammar points, chunk text and offsets, and JSON-compatible metadata. `sentence_type` accepts `fixed`, `dynamic`, and `hybrid`; the latter two are data-model options for later workflows and do not add generators.

Create a record directly from the existing chunker result so its sentence, chunks, and strategy stay aligned:

```python
from src.chunking import JapaneseChunker
from src.sentence_model import SentenceData

chunked = JapaneseChunker("ginza").chunk("私は学生です。")
record = SentenceData.from_chunking_result(
    chunked,
    translation="ฉันเป็นนักเรียน",
    level="N5",
    grammar_points=["NはNです"],
    source="curated_example",
)
json_text = record.to_json()
same_record = SentenceData.from_json(json_text)
```

`SentenceData.to_dict()` and `to_json()` export schema version 2; `from_dict()` and `from_json()` also migrate version 1 records by ignoring their legacy `vocabulary` field. New output never contains vocabulary. See [examples/n5_sentence.json](examples/n5_sentence.json) for a complete record.

## Sentence generator (Version 1)

`src/sentence_repository.py` reads sentence-only candidates from `data/sentences/n5_fixed.json`. `src/sentence_generator.py` applies request filters, selects unique candidates, chunks each selected sentence, and creates its final `SentenceData` through `SentenceData.from_chunking_result()`. The generator accepts a `SentenceSource` interface, so a future source can supply generated candidates without mixing API calls into the filtering and chunking flow. It does not perform Dictionary lookup.

```python
from src.sentence_generator import SentenceGenerator

generator = SentenceGenerator()
records = generator.generate(
    level="N5",
    grammar_points=["NはNです", "NのN"],
    sentence_type="fixed",
    count=1,
)
print(records[0].to_json())
```

The bundled dataset has one match for both requested grammar points. A possible result is `これは私の本です。`, with GiNZA chunks and source/metadata copied from the dataset. Every requested grammar point must be present on a candidate; level and sentence type are exact matches. `NoMatchingSentencesError` means zero candidates matched; `InsufficientSentencesError` reports when there are some matches but fewer unique sentences than requested. The generator raises instead of returning a partial list. Calls that have enough candidates sample without replacement.

## Sentence validator

`src/sentence_validator.py` checks existing records or accepts sentence fields and runs them through the existing chunker. Structural checks include JLPT levels `N1`–`N5`, the supported sentence types and chunking strategies, metadata JSON compatibility, chunk reconstruction and offsets. Unprocessed candidate records may have `chunks: []` with `chunk_strategy: null`; once chunks exist, a supported strategy is required. `ValidationResult` separates blocking `errors` from review `warnings` and serializes to the shape returned by `to_dict()`.

```python
from src.sentence_validator import SentenceValidator

result = SentenceValidator().process(
    "私は学生です。",
    level="N5",
    translation="ฉันเป็นนักเรียน",
    grammar_points=["NはNです"],
    source="manual",
)
if result.is_valid:
    print(result.sentence_data.to_json())
else:
    print(result.to_dict())
```

Grammar point labels currently preserve the 17 labels already present in the N5 dataset. Unregistered labels produce a warning for review; this is a naming check and does not prove grammatical correctness. Add new canonical labels to `GRAMMAR_POINT_CATALOG` deliberately. No external service is called.

## Japanese sentence chunking engine

`src/chunking.py` contains the first sentence-processing component for the future sentence-building feature. It does not add a game UI.

```python
from src.chunking import JapaneseChunker

result = JapaneseChunker("ginza").chunk("私は昨日学校で友達と昼ご飯を食べました。")
print([chunk.text for chunk in result.chunks])
print(result.reconstructed)
```

Strategies are selectable per request:

- `ginza`: GiNZA bunsetsu spans, preserving the linguistic analysis.
- `sudachi`: SudachiPy word tokens for a finer-grained comparison.
- `learning`: GiNZA spans plus a narrow rule that joins adjective `～く` to a following negative ending, such as `難しく` + `ないです`.

Each chunk stores `text`, trailing `punctuation`, and source character offsets. `reconstructed` joins these fields and must equal the input sentence. The analyzer is loaded lazily, so importing other app modules does not load the Japanese model.

## Sentence Builder Prototype v0.1

The experimental tile-selection prototype has a separate Streamlit entry point and does not replace `app.py`. Run it in the project environment with:

```powershell
streamlit run prototype_app.py
```

The prototype uses the existing N5 dataset and Sentence Generator, maps canonical game Grammar Point IDs to the original dataset labels, and keeps challenge/tile selection state in Streamlit Session State. Game tiles and exact-order answer evaluation are implemented under `src/game/`; SentenceData and the dataset remain unchanged.

### KanjiQuizBot ที่นำมาอ้างอิง

[KanjiQuizBot](https://github.com/darkgray1981/kanjiquizbot) เป็นบอต Discord ที่ใช้ deck JSON ซึ่งมี `description`, `deck`, `question`, และ `answers`; เล่น deck ด้วย `kq!quiz` และมีโหมด English word scramble ที่ปรับระดับความยาก. README ของโครงการไม่ได้ระบุคลังคำญี่ปุ่นตาม JLPT หรือการสุ่มคำศัพท์แบบระดับ 1–5 ดังนั้นแอปนี้นำโครงสร้างคำถาม/คำตอบและแนวคิด quiz มาใช้ ส่วนคำและคำอ่านมาจาก Jitendex ในเครื่อง.

ข้อสังเกต: Kotoba API ที่เอาออกคือบริการ `ja.kotoba.lt` ซึ่งเป็นพจนานุกรมญี่ปุ่น–ลิทัวเนีย; เป็นคนละอย่างกับแหล่งข้อมูล KotobaWeb ที่คุณยกมา.

## แหล่งข้อมูลและใบอนุญาต

- Jitendex: [เงื่อนไขและเครดิต](https://jitendex.org/pages/legal.html). ไฟล์ Jitendex แจกภายใต้ CC BY-SA 4.0 และมี attribution ของ JMdict/EDRDG และข้อมูลประกอบอื่นตามที่หน้า legal ระบุ.
- JMdict/EDICT: [EDRDG license](https://www.edrdg.org/edrdg/licence.html) ระบุ CC BY-SA 4.0, attribution, share-alike สำหรับงานดัดแปลง และข้อกำหนดให้อัปเดตข้อมูลสม่ำเสมอ.
- JMdictDB: [โครงการและการเข้าถึง](https://www.edrdg.org/~smg/) อธิบายว่าเป็น PostgreSQL, Python API และเว็บจัดการ JMdict/EDICT; [คู่มือ schema](https://www.edrdg.org/jmwsgi/web/doc/index.html). source code JMdictDB เป็น GPL; data dictionary มีเงื่อนไข EDRDG แยกต่างหาก.
- KanjiQuizBot: [โค้ดและ README](https://github.com/darkgray1981/kanjiquizbot) ระบุรูปแบบ quiz deck JSON, คำสั่ง quiz, และระดับของ English word scramble. โครงการเผยแพร่ภายใต้ Unlicense ตามหน้า repository.

## ข้อจำกัด

การค้น SQLite ใช้ดัชนี exact-match ของ `word` และ `reading`; จะไม่พบ alias ที่มีเฉพาะใน `forms` แต่ไม่มีแถว `word`/`reading` ของตัวเอง. ฐานข้อมูล Jitendex ใน fixed1 เก็บรูปเขียน alternative เป็นแถวแยกและเก็บ reading `ごめんなさい` จึงค้น kana ผ่านดัชนี reading ได้. ระดับ Quiz เป็นการประมาณภายในแอป ไม่ใช่รายการระดับ JLPT ทางการ.

## ทดสอบ

รัน `python -m unittest discover -s tests`. ชุดทดสอบ GiNZA จริงจะข้ามโดยแจ้งเหตุผลหากไม่พบ GiNZA หรือโมเดล `ja_ginza`; การทดสอบ Dictionary สร้าง SQLite ชั่วคราวตาม schema ของ Jitendex และไม่แก้ฐานข้อมูลผู้ใช้.


## Streamlit deployment secrets

ตั้งค่าผ่าน Streamlit Cloud → App settings → Secrets โดยไม่ commit ค่าจริงลง Repository:

```toml
TURSO_DATABASE_URL = "libsql://<database-host>"
TURSO_AUTH_TOKEN = "<read-only-token>"
GAME_BACKEND_URL = "https://<game-backend-host>"
GAME_RESULTS_API_KEY = "<server-shared-secret>"
```

Dictionary Lookup ไม่ต้องใช้ Gemini. `GEMINI_API_KEY` และ `GEMINI_TIMEOUT_SECONDS` เป็นการตั้งค่าของ Game Backend เท่านั้น และต้องเก็บไว้ฝั่ง Backend. หาก Turso Secrets ไม่มี แอปพัฒนาในเครื่องจะใช้ SQLite path ที่ `JITENDEX_DB` กำหนด; อย่าเพิ่มไฟล์ Jitendex ขนาดใหญ่ลง Git.
