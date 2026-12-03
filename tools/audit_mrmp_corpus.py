#!/usr/bin/env python3
"""Deterministic corpus-wide structural audit for the pinned MRMP release."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SOURCE_REVISION = "e6e39cb896df88781c7a2e0451226a527c5f1e2e"
CORPUS_VERSION = "1.0.0"
EXPECTED_DIALOGUES = {"A_first_time": 477, "B_family": 483}
EXPECTED_SPEAKERS = 66
EXPECTED_SPEAKERS_BY_GROUP = {"A_first_time": 40, "B_family": 26}
ROOT_REL = Path("multi_relational_multi_party_chat_corpus")
DIALOGUE_REL = ROOT_REL / "dialogues"
EXPECTED_BLOBS = {
    "README.md": "e198a2938bab1276b43c60add71c1c09a70c00e5",
    "LICENSE": "7d4f96c54aa155a17387e64501c50b6a0469932c",
    "VERSION": "3eefcb9dd5b38e2c1dc061052455dd97bcd51e6c",
    str(ROOT_REL / "interlocutors.json"): "1f0e8e8425f995192e2150f8aa5686629c19fbb5",
}
DIALOGUE_REQUIRED = {"dialogue_id", "dialogue_type", "interlocutors", "relationship", "utterances", "evaluations"}
UTTERANCE_REQUIRED = {"utterance_id", "interlocutor_id", "text", "mention_to"}
EVALUATION_REQUIRED = {"interlocutor_id", "informativeness", "comprehension", "familiarity", "interest", "proactiveness", "satisfaction"}
INTERLOCUTOR_REQUIRED = {"interlocutor_id", "persona", "personality", "demographic_information", "text_chat_experience", "pair_information"}
DEMOGRAPHIC_REQUIRED = {"gender", "age", "education", "employment_status", "region_of_residence"}
CHAT_REQUIRED = {"age_of_first_chat", "frequency", "chatting_partners", "typical_chat_content"}
PAIR_REQUIRED = {"pair_flag", "relationship", "relationship_detail", "pair_interlocutor_id"}
PERSONALITY_PREFIXES = ("BigFive_", "KiSS18_", "ATQ_", "SMS_")

def blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def keys(value: Any) -> str:
    return ",".join(sorted(value)) if isinstance(value, dict) else "<not-object>"

def integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus-root", required=True, type=Path)
    parser.add_argument("--output-json", required=True, type=Path)
    parser.add_argument("--output-md", required=True, type=Path)
    args = parser.parse_args()
    root = args.corpus_root.resolve()
    issues: list[dict[str, str]] = []
    rows: list[dict[str, Any]] = []
    dialogue_schema, utterance_schema = Counter(), Counter()
    evaluation_schema, interlocutor_schema = Counter(), Counter()
    personality_schema = Counter()
    group_counts, type_counts = Counter(), Counter()
    participant_dist, relationship_dist = Counter(), Counter()
    utterance_dist, evaluation_dist = Counter(), Counter()
    referenced_speakers: set[str] = set()
    speakers_by_group: dict[str, set[str]] = defaultdict(set)
    total_utterances = total_bytes = verified_dialogue_blobs = 0

    def add(severity: str, code: str, path: str, detail: str) -> None:
        issues.append({"severity": severity, "code": code, "path": path, "detail": detail})

    def require(obj: Any, required: set[str], path: str, prefix: str) -> None:
        if not isinstance(obj, dict):
            add("ERROR", prefix + "_NOT_OBJECT", path, "Expected JSON object.")
            return
        missing = sorted(required - set(obj))
        if missing:
            add("ERROR", prefix + "_MISSING_KEYS", path, "Missing: " + ", ".join(missing))
        extra = sorted(set(obj) - required)
        if extra:
            add("WARNING", prefix + "_EXTRA_KEYS", path, "Additional: " + ", ".join(extra))

    try:
        revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        tree_sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD^{tree}"], text=True).strip()
    except Exception as exc:
        revision, tree_sha = "", ""
        add("ERROR", "GIT_METADATA_UNAVAILABLE", ".", str(exc))
    if revision != SOURCE_REVISION:
        add("ERROR", "SOURCE_REVISION_MISMATCH", ".", f"Expected {SOURCE_REVISION}; got {revision or '<unavailable>'}.")

    try:
        tree_listing = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-r", "--full-tree", "HEAD"], text=True)
        tree_blobs = {}
        for line in tree_listing.splitlines():
            metadata, path = line.split(chr(9), 1)
            mode, object_type, object_sha = metadata.split()
            if object_type == "blob":
                tree_blobs[path] = object_sha
    except Exception as exc:
        tree_blobs = {}
        add("ERROR", "GIT_TREE_CONTENTS_UNAVAILABLE", ".", str(exc))
    for rel, expected in EXPECTED_BLOBS.items():
        file = root / rel
        if not file.is_file():
            add("ERROR", "PINNED_ARTIFACT_MISSING", str(rel), "Required pinned artifact is missing.")
        elif blob_sha1(file.read_bytes()) != expected:
            add("ERROR", "PINNED_ARTIFACT_HASH_MISMATCH", str(rel), f"Expected {expected}; got {blob_sha1(file.read_bytes())}.")
    version_file = root / "VERSION"
    if not version_file.is_file() or version_file.read_text(encoding="utf-8").strip() != CORPUS_VERSION:
        add("ERROR", "CORPUS_VERSION_MISMATCH", "VERSION", f"Expected {CORPUS_VERSION}.")

    speaker_file = root / ROOT_REL / "interlocutors.json"
    speakers: dict[str, Any] = {}
    if speaker_file.is_file():
        try:
            speakers = json.loads(speaker_file.read_text(encoding="utf-8"))
            if not isinstance(speakers, dict):
                add("ERROR", "INTERLOCUTORS_ROOT_INVALID", str(speaker_file), "Expected object keyed by speaker ID.")
                speakers = {}
        except Exception as exc:
            add("ERROR", "INTERLOCUTORS_JSON_INVALID", str(speaker_file), str(exc))
    for sid, item in speakers.items():
        loc = f"{ROOT_REL}/interlocutors.json#{sid}"
        interlocutor_schema[keys(item)] += 1
        require(item, INTERLOCUTOR_REQUIRED, loc, "INTERLOCUTOR")
        if not isinstance(item, dict):
            continue
        if item.get("interlocutor_id") != sid:
            add("ERROR", "INTERLOCUTOR_ID_MISMATCH", loc, "Embedded interlocutor_id differs from dictionary key.")
        persona = item.get("persona")
        if not isinstance(persona, list) or not all(isinstance(x, str) and x.strip() for x in persona):
            add("ERROR", "PERSONA_INVALID", loc, "persona must be a list of non-empty strings.")
        elif len(persona) != 10:
            add("WARNING", "PERSONA_LENGTH_VARIANT", loc, f"Expected documented 10 sentences; found {len(persona)}.")
        personality = item.get("personality")
        if not isinstance(personality, dict):
            add("ERROR", "PERSONALITY_INVALID", loc, "personality must be an object.")
        else:
            personality_schema[keys(personality)] += 1
            if "IOS" not in personality or any(not any(k.startswith(p) for p in PERSONALITY_PREFIXES) for k in personality if k != "IOS"):
                add("ERROR", "PERSONALITY_SCHEMA_INVALID", loc, "Missing IOS or contains an undocumented metric key.")
            for metric, value in personality.items():
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    add("ERROR", "PERSONALITY_VALUE_INVALID", loc, f"{metric} must be numeric.")
                    continue
                if metric.startswith(("BigFive_", "ATQ_")) and not 1 <= value <= 7:
                    add("ERROR", "PERSONALITY_SCORE_OUT_OF_RANGE", loc, f"{metric} must be within 1..7.")
                elif metric.startswith(("KiSS18_", "SMS_")) and not 1 <= value <= 5:
                    add("ERROR", "PERSONALITY_SCORE_OUT_OF_RANGE", loc, f"{metric} must be within 1..5.")
                elif metric == "IOS" and not 1 <= value <= 7:
                    add("ERROR", "PERSONALITY_SCORE_OUT_OF_RANGE", loc, "IOS must be within 1..7.")
        demographic = item.get("demographic_information")
        require(demographic, DEMOGRAPHIC_REQUIRED, loc + ".demographic_information", "DEMOGRAPHIC")
        if isinstance(demographic, dict):
            allowed = {
                "gender": {"Male", "Female", "Other"},
                "age": {"-19", "20-29", "30-39", "40-49", "50-59", "60-69"},
                "education": {"High school graduate", "Two-year college", "Four-year college", "Postgraduate", "Other"},
                "employment_status": {"Employed", "Homemaker", "Student", "Retired", "Unable to work", "None"},
            }
            for field, values in allowed.items():
                if demographic.get(field) not in values:
                    add("ERROR", "DEMOGRAPHIC_VALUE_INVALID", loc, f"{field} has undocumented value {demographic.get(field)!r}.")
            if not isinstance(demographic.get("region_of_residence"), str) or not demographic["region_of_residence"].strip():
                add("ERROR", "DEMOGRAPHIC_REGION_INVALID", loc, "region_of_residence must be a non-empty prefecture string.")
        chat = item.get("text_chat_experience")
        require(chat, CHAT_REQUIRED, loc + ".text_chat_experience", "CHAT_EXPERIENCE")
        if isinstance(chat, dict):
            if chat.get("age_of_first_chat") not in {"-9", "10-19", "20-29", "30-39", "40-49", "50-59"}:
                add("ERROR", "CHAT_AGE_VALUE_INVALID", loc, f"Undocumented age_of_first_chat {chat.get('age_of_first_chat')!r}.")
            if chat.get("frequency") not in {"Every day", "Once every few days", "Once a week", "Less frequent than these"}:
                add("ERROR", "CHAT_FREQUENCY_INVALID", loc, f"Undocumented frequency {chat.get('frequency')!r}.")
            partners = chat.get("chatting_partners")
            if not isinstance(partners, list) or not all(x in {"Family", "Friend", "Colleague", "Other"} for x in partners):
                add("ERROR", "CHAT_PARTNERS_INVALID", loc, "chatting_partners must be a list of documented categories.")
            if not isinstance(chat.get("typical_chat_content"), str):
                add("ERROR", "CHAT_CONTENT_INVALID", loc, "typical_chat_content must be a string.")
        pair = item.get("pair_information")
        require(pair, PAIR_REQUIRED, loc + ".pair_information", "PAIR")
        if isinstance(pair, dict):
            pair_labels = pair.get("relationship")
            allowed_pair_labels = {"Frequent acquaintance", "Someone known for years", "Someone engaged in joint activities"}
            if not isinstance(pair_labels, list) or not all(x in allowed_pair_labels for x in pair_labels):
                add("ERROR", "PAIR_RELATIONSHIP_INVALID", loc, "pair_information.relationship must contain documented relationship labels.")
            if not isinstance(pair.get("relationship_detail"), str):
                add("ERROR", "PAIR_DETAIL_INVALID", loc, "relationship_detail must be a string.")
            if not isinstance(pair.get("pair_flag"), bool):
                add("ERROR", "PAIR_FLAG_INVALID", loc, "pair_flag must be boolean.")
            target = pair.get("pair_interlocutor_id")
            if pair.get("pair_flag") is True and (not isinstance(target, str) or not target):
                add("ERROR", "PAIR_TARGET_MISSING", loc, "pair_flag is true but pair_interlocutor_id is empty.")
            elif pair.get("pair_flag") is True and target not in speakers:
                add("ERROR", "PAIR_TARGET_UNKNOWN", loc, f"Unknown pair target {target!r}.")
            elif pair.get("pair_flag") is False and target not in (None, ""):
                add("WARNING", "PAIR_TARGET_WITHOUT_FLAG", loc, f"pair_flag false but target is {target!r}.")

    dialogue_files: list[tuple[str, Path]] = []
    for group in EXPECTED_DIALOGUES:
        folder = root / DIALOGUE_REL / group
        if not folder.is_dir():
            add("ERROR", "DIALOGUE_GROUP_MISSING", str(DIALOGUE_REL / group), "Group folder is missing.")
            continue
        dialogue_files.extend((group, p) for p in sorted(folder.glob("*.json")))
    discovered = Counter(g for g, _ in dialogue_files)
    known_dialogue_paths = {p.resolve() for _, p in dialogue_files}
    for extra in (root / DIALOGUE_REL).rglob("*.json"):
        if extra.resolve() not in known_dialogue_paths:
            add("ERROR", "UNCLASSIFIED_DIALOGUE_FILE", extra.relative_to(root).as_posix(), "JSON file is outside the two audited corpus groups.")
    for group, expected in EXPECTED_DIALOGUES.items():
        if discovered[group] != expected:
            add("ERROR", "DIALOGUE_GROUP_COUNT_MISMATCH", str(DIALOGUE_REL / group), f"Expected {expected}; found {discovered[group]}.")

    for group, file in dialogue_files:
        rel = file.relative_to(root).as_posix()
        raw = file.read_bytes()
        total_bytes += len(raw)
        sha = blob_sha1(raw)
        tree_sha_for_file = tree_blobs.get(rel)
        if tree_sha_for_file is None:
            add("ERROR", "DIALOGUE_MISSING_FROM_PINNED_TREE", rel, "Dialogue file is absent from the pinned Git tree.")
        elif sha != tree_sha_for_file:
            add("ERROR", "DIALOGUE_TREE_BLOB_MISMATCH", rel, f"Recomputed Git blob SHA-1 {sha} differs from tree SHA {tree_sha_for_file}.")
        else:
            verified_dialogue_blobs += 1
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            add("ERROR", "DIALOGUE_JSON_INVALID", rel, str(exc))
            continue
        require(data, DIALOGUE_REQUIRED, rel, "DIALOGUE")
        if not isinstance(data, dict):
            continue
        dialogue_schema[keys(data)] += 1
        did = data.get("dialogue_id")
        prefix, dtype = ("A", "First time") if group == "A_first_time" else ("B", "Family")
        if not isinstance(did, str) or not re.fullmatch(r"[AB]\d{5}", did):
            add("ERROR", "DIALOGUE_ID_INVALID", rel, f"Invalid ID {did!r}.")
        else:
            if did != file.stem:
                add("ERROR", "DIALOGUE_ID_FILENAME_MISMATCH", rel, "Embedded ID differs from filename.")
            if not did.startswith(prefix):
                add("ERROR", "DIALOGUE_ID_GROUP_MISMATCH", rel, f"Expected prefix {prefix}.")
        if data.get("dialogue_type") != dtype:
            add("ERROR", "DIALOGUE_TYPE_GROUP_MISMATCH", rel, f"Expected {dtype!r}; got {data.get('dialogue_type')!r}.")
        group_counts[group] += 1
        type_counts[str(data.get("dialogue_type"))] += 1

        participants = data.get("interlocutors")
        if not isinstance(participants, list) or not participants or not all(isinstance(x, str) and x.strip() for x in participants):
            add("ERROR", "PARTICIPANTS_INVALID", rel, "interlocutors must be a non-empty list of speaker IDs.")
            participants = []
        if len(participants) != len(set(participants)):
            add("ERROR", "PARTICIPANTS_DUPLICATED", rel, "Duplicate participant IDs.")
        participant_dist[len(participants)] += 1
        for sid in participants:
            referenced_speakers.add(sid)
            speakers_by_group[group].add(sid)
            if sid not in speakers:
                add("ERROR", "PARTICIPANT_METADATA_MISSING", rel, f"Speaker {sid!r} absent from interlocutors.json.")

        relationship = data.get("relationship")
        if not isinstance(relationship, list) or not all(isinstance(x, str) for x in relationship):
            add("ERROR", "RELATIONSHIP_INVALID", rel, "relationship must be a list of speaker IDs.")
            relationship = []
        relationship_dist[len(relationship)] += 1
        if len(relationship) != len(set(relationship)):
            add("ERROR", "RELATIONSHIP_DUPLICATED", rel, "Duplicate relationship IDs.")
        if not set(relationship).issubset(set(participants)):
            add("ERROR", "RELATIONSHIP_NON_PARTICIPANT", rel, "Relationship IDs must be dialogue participants.")

        utterances = data.get("utterances")
        if not isinstance(utterances, list) or not utterances:
            add("ERROR", "UTTERANCES_INVALID", rel, "utterances must be a non-empty list.")
            utterances = []
        utterance_dist[len(utterances)] += 1
        total_utterances += len(utterances)
        ids = []
        for i, utterance in enumerate(utterances):
            loc = f"{rel}#utterances[{i}]"
            require(utterance, UTTERANCE_REQUIRED, loc, "UTTERANCE")
            if not isinstance(utterance, dict):
                continue
            utterance_schema[keys(utterance)] += 1
            uid = utterance.get("utterance_id")
            if not integer(uid) or uid < 0:
                add("ERROR", "UTTERANCE_ID_INVALID", loc, f"Invalid utterance_id {uid!r}.")
            else:
                ids.append(uid)
            if utterance.get("interlocutor_id") not in participants:
                add("ERROR", "UTTERANCE_SPEAKER_NOT_PARTICIPANT", loc, "Utterance speaker is not in interlocutors.")
            text = utterance.get("text")
            if not isinstance(text, str) or not text.strip():
                add("ERROR", "UTTERANCE_TEXT_INVALID", loc, "text must be non-empty.")
            mentions = utterance.get("mention_to")
            if not isinstance(mentions, list) or not all(isinstance(x, str) for x in mentions):
                add("ERROR", "MENTION_TO_INVALID", loc, "mention_to must be a list of speaker IDs.")
            elif not set(mentions).issubset(set(participants)):
                add("ERROR", "MENTION_TO_UNKNOWN_PARTICIPANT", loc, "mention_to contains an unknown participant.")
        if ids and sorted(ids) != list(range(len(utterances))):
            add("ERROR", "UTTERANCE_IDS_NOT_CONTIGUOUS", rel, "utterance_id must be unique and contiguous from zero.")

        evaluations = data.get("evaluations")
        if not isinstance(evaluations, list):
            add("ERROR", "EVALUATIONS_INVALID", rel, "evaluations must be a list.")
            evaluations = []
        evaluation_dist[len(evaluations)] += 1
        eval_speakers = []
        for i, evaluation in enumerate(evaluations):
            loc = f"{rel}#evaluations[{i}]"
            require(evaluation, EVALUATION_REQUIRED, loc, "EVALUATION")
            if not isinstance(evaluation, dict):
                continue
            evaluation_schema[keys(evaluation)] += 1
            sid = evaluation.get("interlocutor_id")
            eval_speakers.append(sid)
            if sid not in participants:
                add("ERROR", "EVALUATION_SPEAKER_NOT_PARTICIPANT", loc, f"Unknown speaker {sid!r}.")
            for metric in EVALUATION_REQUIRED - {"interlocutor_id"}:
                score = evaluation.get(metric)
                if not integer(score) or not 1 <= score <= 5:
                    add("ERROR", "EVALUATION_SCORE_INVALID", loc, f"{metric} must be integer 1..5; got {score!r}.")
        if len(eval_speakers) != len(set(eval_speakers)):
            add("ERROR", "EVALUATION_DUPLICATE_SPEAKER", rel, "Duplicate evaluation speaker.")
        if set(eval_speakers) != set(participants):
            add("ERROR", "EVALUATION_COVERAGE_MISMATCH", rel, "Evaluation speakers do not match dialogue participants.")

        rows.append({
            "dialogue_id": did, "group": group, "dialogue_type": data.get("dialogue_type"),
            "path": rel, "git_blob_sha1": sha, "bytes": len(raw),
            "participants": len(participants), "relationships": len(relationship),
            "utterances": len(utterances), "evaluations": len(evaluations),
        })

    for sid in sorted(referenced_speakers - set(speakers)):
        add("ERROR", "SPEAKER_METADATA_UNRESOLVED", str(ROOT_REL / "interlocutors.json"), f"Referenced speaker {sid!r} missing.")
    for sid in sorted(set(speakers) - referenced_speakers):
        add("WARNING", "UNREFERENCED_SPEAKER_METADATA", str(ROOT_REL / "interlocutors.json"), f"Speaker {sid!r} unused.")
    if len(speakers) != EXPECTED_SPEAKERS:
        add("ERROR", "SPEAKER_COUNT_MISMATCH", str(ROOT_REL / "interlocutors.json"), f"Expected {EXPECTED_SPEAKERS}; found {len(speakers)}.")
    for group, expected in EXPECTED_SPEAKERS_BY_GROUP.items():
        actual = len(speakers_by_group[group])
        if actual != expected:
            add("ERROR", "GROUP_SPEAKER_COUNT_MISMATCH", group, f"Expected {expected} distinct speakers; found {actual}.")

    errors = sum(x["severity"] == "ERROR" for x in issues)
    warnings = sum(x["severity"] == "WARNING" for x in issues)
    report = {
        "audit_version": "mrmp-corpus-audit-v0.1",
        "source": {"repository": "https://github.com/nu-dialogue/multi-relational-multi-party-chat-corpus",
                   "revision_expected": SOURCE_REVISION, "revision_actual": revision, "tree_sha": tree_sha,
                   "corpus_version_expected": CORPUS_VERSION},
        "status": "PASS" if errors == 0 else "FAIL",
        "coverage": {"dialogue_files_discovered": len(dialogue_files), "dialogue_files_parsed": len(rows), "dialogue_git_blobs_verified_against_tree": verified_dialogue_blobs,
                     "dialogues_by_group": dict(group_counts), "dialogues_by_type": dict(type_counts),
                     "interlocutor_records": len(speakers), "speakers_referenced": len(referenced_speakers),
                     "distinct_speakers_by_group": {k: len(v) for k, v in speakers_by_group.items()},
                     "utterance_total": total_utterances, "dialogue_bytes_total": total_bytes},
        "schema_variants": {"dialogue_top_level": dict(dialogue_schema), "utterance": dict(utterance_schema),
                            "evaluation": dict(evaluation_schema), "interlocutor": dict(interlocutor_schema),
                            "interlocutor_personality": dict(personality_schema)},
        "distributions": {"participants_per_dialogue": dict(participant_dist),
                          "relationship_entries_per_dialogue": dict(relationship_dist),
                          "utterances_per_dialogue": {"min": min(utterance_dist, default=0),
                                                      "max": max(utterance_dist, default=0),
                                                      "frequency": dict(utterance_dist)},
                          "evaluations_per_dialogue": dict(evaluation_dist)},
        "dialogues": rows, "issues": issues, "summary": {"errors": errors, "warnings": warnings},
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# MRMP Corpus-wide Audit", "", f"- Status: **{report['status']}**",
             f"- Pinned revision: {SOURCE_REVISION}", f"- Git tree: {tree_sha}",
             f"- Dialogue files discovered/parsed: {len(dialogue_files)}/{len(rows)}",
             "- Groups: " + ", ".join(f"{k}={v}" for k, v in sorted(group_counts.items())),
             f"- Interlocutor records: {len(speakers)}", f"- Utterances: {total_utterances}",
             f"- Errors: {errors}; warnings: {warnings}", "", "## Schema variants", "",
             json.dumps(report["schema_variants"], ensure_ascii=False, indent=2), "",
             "## Distributions", "", json.dumps(report["distributions"], ensure_ascii=False, indent=2), "",
             "## Issues", ""]
    lines.extend([f"- **{x['severity']} {x['code']}** {x['path']} — {x['detail']}" for x in issues] or ["No issues detected."])
    lines.extend(["", "## Per-dialogue manifest", "", "| Dialogue | Group | Participants | Relationships | Utterances | Evaluations | Git blob SHA-1 |",
                  "|---|---|---:|---:|---:|---:|---|"])
    lines.extend(f"| {x['dialogue_id']} | {x['group']} | {x['participants']} | {x['relationships']} | {x['utterances']} | {x['evaluations']} | {x['git_blob_sha1']} |" for x in rows)
    args.output_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "coverage": report["coverage"], "schema_variants": report["schema_variants"], "distributions": report["distributions"], "summary": report["summary"], "issues": issues}, ensure_ascii=False))
    return 0 if errors == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
