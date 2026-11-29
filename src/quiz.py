"""Small, local vocabulary quizzes built from indexed Jitendex row IDs."""
from __future__ import annotations

import random
import re
import sqlite3
from pathlib import Path

from src.dictionary import DATABASE_PATH, katakana_to_hiragana, parse_json_field


class QuizPoolError(ValueError):
    """Raised when the selected quiz band has too few suitable words."""


LEVEL_LABELS = {
    1: "คำที่ทำเครื่องหมายว่าพบบ่อย",
    2: "คำสั้นและคำที่มีคะแนนความถี่",
    3: "คำความยาวปานกลาง",
    4: "คำยาวหรือคำประสม",
    5: "คำท้าทายที่มีคะแนนความถี่ต่ำ",
}

_COLUMNS = "id, word, reading, score, part_of_speech, term_tags, definitions, entry_id"
_POS_WORDS = ("noun", "verb", "adjective", "adverb", "expression")
_EXCLUDED_TAGS = ("old kanji form", "obsolete reading", "archaic")
_JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def _text_list(value):
    parsed = parse_json_field(value)
    if isinstance(parsed, str):
        return [parsed]
    if isinstance(parsed, (list, tuple)):
        return [str(item) for item in parsed if item]
    return []


def _score(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _level_for(row):
    word = row["word"] or ""
    tags = str(row["term_tags"] or "").casefold().replace("\u00a0", " ")
    score = _score(row["score"])
    if score >= 100 or "★" in tags or "priority form" in tags:
        return 1
    if score < 0:
        return 5
    if len(word) <= 3:
        return 2
    if len(word) <= 5:
        return 3
    return 4


def _usable_entry(row):
    word = row["word"] or ""
    reading = row["reading"] or ""
    tags = str(row["term_tags"] or "").casefold().replace("\u00a0", " ")
    pos = " ".join(_text_list(row["part_of_speech"])).casefold()
    definitions = _text_list(row["definitions"])
    return (
        bool(row["entry_id"])
        and bool(_JAPANESE.search(word))
        and bool(_JAPANESE.search(reading))
        and bool(definitions)
        and any(pos_word in pos for pos_word in _POS_WORDS)
        and not any(tag in tags for tag in _EXCLUDED_TAGS)
    )


def _fetch_random_id_batch(connection, max_id, rng, batch_size=850):
    ids = rng.sample(range(1, max_id + 1), min(batch_size, max_id))
    placeholders = ",".join("?" for _ in ids)
    rows = connection.execute(
        f"SELECT {_COLUMNS} FROM terms WHERE id IN ({placeholders})",
        ids,
    ).fetchall()
    return rows


def generate_vocabulary_quiz(level, question_count, database_path=DATABASE_PATH, rng=None):
    """Pick 1–5 random reading questions without scanning the terms table.

    Sampling uses random primary-key IDs followed by one indexed `IN` query per
    batch. It does not use `ORDER BY RANDOM()` or walk the database rows.
    """
    if level not in LEVEL_LABELS:
        raise ValueError("ระดับ quiz ต้องอยู่ระหว่าง 1 ถึง 5")
    if not 1 <= question_count <= 5:
        raise ValueError("จำนวนคำถามต้องอยู่ระหว่าง 1 ถึง 5")

    rng = rng or random.SystemRandom()
    path = Path(database_path)
    if not path.exists():
        raise QuizPoolError(f"ไม่พบฐานข้อมูล Jitendex: {path}")

    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        max_id = connection.execute("SELECT MAX(id) FROM terms").fetchone()[0]
        if not max_id:
            raise QuizPoolError("ฐานข้อมูลไม่มีคำศัพท์")

        eligible_by_entry = {}
        for _ in range(4):
            for row in _fetch_random_id_batch(connection, max_id, rng):
                if not _usable_entry(row) or _level_for(row) != level:
                    continue
                key = str(row["entry_id"])
                previous = eligible_by_entry.get(key)
                if previous is None or _score(row["score"]) > _score(previous["score"]):
                    eligible_by_entry[key] = dict(row)

            by_reading = {}
            for row in eligible_by_entry.values():
                reading = katakana_to_hiragana(row["reading"])
                by_reading.setdefault(reading, row)
            if len(by_reading) >= max(4, question_count):
                break

        by_reading = {}
        for row in eligible_by_entry.values():
            reading = katakana_to_hiragana(row["reading"])
            by_reading.setdefault(reading, row)
        pool = list(by_reading.items())
        if len(pool) < max(4, question_count):
            raise QuizPoolError(
                f"ระดับ {level} มีคำที่เหมาะสำหรับ quiz ไม่พอ ลองเลือกระดับอื่นหรือทำจำนวนน้อยลง"
            )

        selected = rng.sample(pool, question_count)
        questions = []
        for correct_reading, entry in selected:
            distractors = [reading for reading, _ in pool if reading != correct_reading]
            choices = rng.sample(distractors, 3) + [correct_reading]
            rng.shuffle(choices)
            definitions = _text_list(entry["definitions"])
            questions.append({
                # Same compact deck shape used by KanjiQuizBot: a question and
                # one or more accepted answers, with choices added by this app.
                "question": f"คำอ่านของ {entry['word']} คืออะไร?",
                "answers": [correct_reading],
                "choices": choices,
                "word": entry["word"],
                "reading": correct_reading,
                "definition": definitions[0] if definitions else "",
                "entry_id": entry["entry_id"],
            })
        return questions
    finally:
        connection.close()
