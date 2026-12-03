#!/usr/bin/env python3
"""Run E2 Context readiness over every utterance in the pinned MRMP corpus.

The report contains structural readiness metadata only. It does not export
utterance text, speaker demographics, persona data, or linguistic scores.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from research.ecp_mc.linguistic_evaluation.dimensions import DIMENSION_CONTRACT_VERSION
from research.ecp_mc.linguistic_evaluation.models import EVALUATION_CONTRACT_VERSION
from research.ecp_mc.linguistic_integration.mrmp_context_bridge import (
    CONTEXT_WINDOW_POLICY,
    iter_mrmp_context_readiness,
)
from research.ecp_mc.linguistic_research import (
    build_mrmp_evidence_references,
)
from research.ecp_mc.linguistic_research.mrmp_adapter import (
    MRMP_CORPUS_VERSION,
    MRMP_DIALOGUE_BASE,
    MRMP_INTERLOCUTORS_PATH,
    MRMP_LICENSE_PATH,
    MRMP_SOURCE_REVISION,
    MRMPLicenseEvidence,
    MRMPDialogueRecord,
    MRMPInterlocutorRecord,
    MRMPSourceBundle,
)


EXPECTED_DIALOGUES = 960
EXPECTED_UTTERANCES = 100680
EXPECTED_INTERLOCUTORS = 66


def load_pinned_bundle(corpus_root: Path) -> MRMPSourceBundle:
    root = corpus_root.resolve()
    dialogues = []
    for group in ("A_first_time", "B_family"):
        folder = root / MRMP_DIALOGUE_BASE / group
        if not folder.is_dir():
            raise FileNotFoundError(f"MRMP dialogue group is missing: {folder}")
        for source_file in sorted(folder.glob("*.json")):
            dialogues.append(MRMPDialogueRecord.from_raw_content(
                raw_content=source_file.read_text(encoding="utf-8"),
                source_revision=MRMP_SOURCE_REVISION,
                source_path=source_file.relative_to(root).as_posix(),
            ))

    interlocutor_path = root / MRMP_INTERLOCUTORS_PATH
    interlocutors_raw = interlocutor_path.read_text(encoding="utf-8")
    interlocutor_payload = json.loads(interlocutors_raw)
    if not isinstance(interlocutor_payload, dict):
        raise ValueError("MRMP interlocutors.json must contain an object")
    interlocutors = tuple(
        MRMPInterlocutorRecord.from_raw_content(
            raw_content=interlocutors_raw,
            interlocutor_id=speaker_id,
            source_revision=MRMP_SOURCE_REVISION,
        )
        for speaker_id in sorted(interlocutor_payload)
    )
    license_raw = (root / MRMP_LICENSE_PATH).read_text(encoding="utf-8")
    license_evidence = MRMPLicenseEvidence.from_raw_content(
        raw_content=license_raw,
        source_revision=MRMP_SOURCE_REVISION,
    )
    return MRMPSourceBundle(
        dialogues=tuple(dialogues),
        interlocutors=interlocutors,
        license_evidence=license_evidence,
    )


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus-root", required=True, type=Path)
    parser.add_argument("--output-json", required=True, type=Path)
    parser.add_argument("--output-md", required=True, type=Path)
    parser.add_argument("--output-jsonl", required=True, type=Path)
    args = parser.parse_args()

    bundle = load_pinned_bundle(args.corpus_root)
    dialogue_count = len(bundle.dialogues)
    interlocutor_count = len(bundle.interlocutors)
    utterance_count = sum(
        len(json.loads(item.payload_json)["utterances"])
        for item in bundle.dialogues
    )
    if dialogue_count != EXPECTED_DIALOGUES:
        raise ValueError(f"expected {EXPECTED_DIALOGUES} dialogues; got {dialogue_count}")
    if interlocutor_count != EXPECTED_INTERLOCUTORS:
        raise ValueError(
            f"expected {EXPECTED_INTERLOCUTORS} interlocutors; got {interlocutor_count}"
        )
    if utterance_count != EXPECTED_UTTERANCES:
        raise ValueError(f"expected {EXPECTED_UTTERANCES} utterances; got {utterance_count}")

    evidence = build_mrmp_evidence_references(bundle)
    utterance_evidence_count = sum(
        item.evidence_kind == "UTTERANCE" for item in evidence
    )
    if utterance_evidence_count != EXPECTED_UTTERANCES:
        raise ValueError(
            f"expected {EXPECTED_UTTERANCES} utterance EvidenceReferences; "
            f"got {utterance_evidence_count}"
        )

    eligible = 0
    not_eligible = 0
    explicit_listener_count = 0
    with_prior_context_count = 0
    future_turn_leakage_count = 0
    missing_component_counts: Counter[str] = Counter()
    decisions_by_group: dict[str, Counter[str]] = defaultdict(Counter)
    decisions_by_dialogue_type: dict[str, Counter[str]] = defaultdict(Counter)
    jsonl_path = args.output_jsonl
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    with jsonl_path.open("w", encoding="utf-8", newline="\n") as output:
        for item in iter_mrmp_context_readiness(bundle, evidence):
            decision = item.eligibility.decision
            group = "A_first_time" if item.dialogue_id.startswith("A") else "B_family"
            scope = json.loads(item.subject.scope_json)
            dialogue_type = str(scope.get("dialogue_type") or "MISSING")
            decisions_by_group[group][decision] += 1
            decisions_by_dialogue_type[dialogue_type][decision] += 1

            if item.listener_ids:
                explicit_listener_count += 1
            if item.context_evidence_ids:
                with_prior_context_count += 1

            for evidence_id in item.context_evidence_ids:
                parts = evidence_id.split(":")
                if (
                    len(parts) != 4
                    or parts[0] != "MRMP"
                    or parts[1] != item.dialogue_id
                    or parts[2] != "UTT"
                ):
                    future_turn_leakage_count += 1
                    continue
                try:
                    context_utterance_id = int(parts[3])
                except ValueError:
                    future_turn_leakage_count += 1
                    continue
                if context_utterance_id >= item.utterance_id:
                    future_turn_leakage_count += 1

            if decision == "ELIGIBLE":
                eligible += 1
            elif decision == "NOT_ELIGIBLE":
                not_eligible += 1
                missing_component_counts.update(item.eligibility.missing_components)
            else:
                raise ValueError(f"unexpected E2 Context decision: {decision}")

            context_ids = item.context_evidence_ids
            record = {
                "subject_id": item.subject.subject_id,
                "eligibility_id": item.eligibility.eligibility_id,
                "dialogue_id": item.dialogue_id,
                "utterance_id": item.utterance_id,
                "dimension_id": "context",
                "decision": decision,
                "missing_components": list(item.eligibility.missing_components),
                "available_components": list(item.eligibility.available_components),
                "explicit_listener_present": bool(item.listener_ids),
                "context_window_policy": CONTEXT_WINDOW_POLICY,
                "context_evidence_count": len(context_ids),
                "context_first_evidence_id": context_ids[0] if context_ids else None,
                "context_last_evidence_id": context_ids[-1] if context_ids else None,
                "target_evidence_id": item.target_evidence.evidence_ref_id,
                "future_turns_included": False,
                "source_revision": MRMP_SOURCE_REVISION,
                "project_review_status": "NOT_REVIEWED",
            }
            output.write(json.dumps(
                record, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ) + "\n")

    total_readiness = eligible + not_eligible
    if total_readiness != EXPECTED_UTTERANCES:
        raise ValueError(
            f"expected {EXPECTED_UTTERANCES} readiness records; got {total_readiness}"
        )
    if future_turn_leakage_count:
        raise ValueError(
            f"future or cross-dialogue context references detected: {future_turn_leakage_count}"
        )

    report = {
        "audit_status": "PASS",
        "source": {
            "repository": "https://github.com/nu-dialogue/multi-relational-multi-party-chat-corpus",
            "revision": MRMP_SOURCE_REVISION,
            "corpus_version": MRMP_CORPUS_VERSION,
            "license": "CC BY-SA 4.0",
            "usage_scope": "INTERNAL_RESEARCH_ONLY",
        },
        "contracts": {
            "e1_contract_version": EVALUATION_CONTRACT_VERSION,
            "e2_dimension_contract_version": DIMENSION_CONTRACT_VERSION,
        },
        "scope": {
            "dimension_id": "context",
            "dialogue_count": dialogue_count,
            "interlocutor_count": interlocutor_count,
            "utterance_count": utterance_count,
            "utterance_evidence_reference_count": utterance_evidence_count,
            "context_readiness_record_count": total_readiness,
            "context_window_policy": CONTEXT_WINDOW_POLICY,
            "future_turns_included": False,
            "project_review_status": "NOT_REVIEWED",
            "dimension_evaluation_created_count": 0,
        },
        "results": {
            "eligible_count": eligible,
            "not_eligible_count": not_eligible,
            "explicit_listener_count": explicit_listener_count,
            "with_prior_context_count": with_prior_context_count,
            "missing_component_counts": dict(sorted(missing_component_counts.items())),
            "decisions_by_group": {
                key: dict(sorted(value.items()))
                for key, value in sorted(decisions_by_group.items())
            },
            "decisions_by_dialogue_type": {
                key: dict(sorted(value.items()))
                for key, value in sorted(decisions_by_dialogue_type.items())
            },
            "future_turn_leakage_count": future_turn_leakage_count,
        },
        "artifacts": {
            "per_utterance_readiness_jsonl": jsonl_path.name,
            "contains_utterance_text": False,
            "contains_speaker_demographics": False,
        },
        "limitations": [
            "ELIGIBLE is E2 component readiness only, not Context quality or pragmatic correctness.",
            "NOT_ELIGIBLE is not a negative linguistic judgment.",
            "listener_identity is populated only from explicit source mention_to metadata.",
            "dialogue_type is used only as a broad source-provided situation category; no topic is inferred.",
            "No Human Review or Linguistic Review is claimed.",
        ],
    }
    write_json(args.output_json, report)

    lines = [
        "# MRMP Full-corpus E2 Context Readiness Audit",
        "",
        f"- Status: {report['audit_status']}",
        f"- Source revision: {MRMP_SOURCE_REVISION}",
        f"- Dialogues: {dialogue_count:,}",
        f"- Interlocutors: {interlocutor_count:,}",
        f"- Utterances: {utterance_count:,}",
        f"- E2 Context readiness records: {total_readiness:,}",
        f"- ELIGIBLE: {eligible:,}",
        f"- NOT_ELIGIBLE: {not_eligible:,}",
        f"- Explicit listener present: {explicit_listener_count:,}",
        f"- Prior context present: {with_prior_context_count:,}",
        f"- Future-turn leakage: {future_turn_leakage_count}",
        "",
        "## Missing required components",
        "",
        "| Component | Count |",
        "|---|---:|",
    ]
    lines.extend(
        f"| {component} | {count:,} |"
        for component, count in sorted(missing_component_counts.items())
    )
    lines.extend((
        "",
        "## Decision by dialogue group",
        "",
        "| Group | ELIGIBLE | NOT_ELIGIBLE |",
        "|---|---:|---:|",
    ))
    for group, counts in sorted(decisions_by_group.items()):
        lines.append(
            f"| {group} | {counts.get('ELIGIBLE', 0):,} | "
            f"{counts.get('NOT_ELIGIBLE', 0):,} |"
        )
    lines.extend((
        "",
        "## Interpretation boundary",
        "",
        "E2 readiness is not a Context quality judgment. NOT_ELIGIBLE is not a negative linguistic result. No DimensionEvaluation, Human Review, or Linguistic Review is created by this audit.",
        "",
        "Per-utterance structural readiness records are in the companion JSONL artifact. The artifact contains IDs and component availability only; it does not include utterance text or demographic/persona data.",
        "",
    ))
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "audit_status": "PASS",
        "dialogues": dialogue_count,
        "interlocutors": interlocutor_count,
        "utterances": utterance_count,
        "eligible": eligible,
        "not_eligible": not_eligible,
        "explicit_listener_count": explicit_listener_count,
        "with_prior_context_count": with_prior_context_count,
        "missing_component_counts": dict(sorted(missing_component_counts.items())),
        "decisions_by_group": {
            key: dict(sorted(value.items()))
            for key, value in sorted(decisions_by_group.items())
        },
        "decisions_by_dialogue_type": {
            key: dict(sorted(value.items()))
            for key, value in sorted(decisions_by_dialogue_type.items())
        },
        "future_turn_leakage": future_turn_leakage_count,
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
