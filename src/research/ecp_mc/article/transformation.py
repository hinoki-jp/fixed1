"""Finite, versioned Japanese article templates for the approved Pilot Fixture."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import (
    ArticleSentence, ClaimGraph, ClaimRecord, ConflictReport, EvidenceLedger,
    EditorialBrief, SourceSelection, TransformationRecord,
)

# The v0.1 registry is finite and source-profile-specific; unknown values fail closed.
TEMPLATE_VERSION = "ecp-mc-3e-templates-v0.1"


class UnsupportedTransformationError(ValueError):
    """A source proposition cannot be safely expressed by the finite template set."""

    error_code = "UNSUPPORTED_TRANSFORMATION"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _claim(
    graph: ClaimGraph,
    dialogue_id: str,
    context_item_id: str,
    status: str,
    turn_id: str,
) -> ClaimRecord:
    matches = [
        row for row in graph.claims
        if row.dialogue_id == dialogue_id
        and row.context_item_id == context_item_id
        and row.status == status
        and row.source_turn_id == turn_id
    ]
    if len(matches) != 1:
        raise UnsupportedTransformationError(
            f"{dialogue_id}: expected exactly one {context_item_id}/{status} Claim in {turn_id}; found {len(matches)}"
        )
    return matches[0]


def _attrs(claim: ClaimRecord) -> dict[str, Any]:
    return json.loads(claim.attributes_json)


def _require(condition: bool, detail: str) -> None:
    if not condition:
        raise UnsupportedTransformationError(detail)


def _finding(
    report: ConflictReport,
    finding_type: str,
    dialogue_id: str,
    context_item_id: str | None = None,
):
    matches = [
        row for row in report.findings
        if row.finding_type == finding_type
        and (row.dialogue_id == dialogue_id or row.dialogue_id == "MULTIPLE")
        and (context_item_id is None or row.context_item_id == context_item_id)
    ]
    if len(matches) != 1:
        raise UnsupportedTransformationError(
            f"{dialogue_id}: required review finding {finding_type}/{context_item_id} is missing or ambiguous"
        )
    return matches[0]


def _segment_text(ledger: EvidenceLedger, claim: ClaimRecord) -> str:
    evidence_id = f"EV:SEGMENT:{claim.dialogue_id}:{claim.source_segment_id}"
    try:
        record = ledger.get(evidence_id)
    except KeyError as exc:
        raise UnsupportedTransformationError(f"{claim.claim_id}: exact source Segment evidence is missing") from exc
    if record.evidence_kind != "UTTERANCE_SEGMENT" or not record.source_text:
        raise UnsupportedTransformationError(f"{claim.claim_id}: source Segment is not exact text evidence")
    return record.source_text


def _ordered_unique(values):
    return tuple(dict.fromkeys(values))


def _make_sentence(
    *,
    dialogue_id: str,
    text: str,
    claims: tuple[ClaimRecord, ...],
    selection: SourceSelection,
    brief: EditorialBrief,
    template_id: str,
    transformation_type: str,
    slot_values: dict[str, Any],
    ledger_id: str,
    graph_id: str,
) -> tuple[ArticleSentence, TransformationRecord]:
    claim_ids = tuple(row.claim_id for row in claims)
    evidence_ids = _ordered_unique(value for row in claims for value in row.evidence_ids)
    turn_ids = _ordered_unique(row.source_turn_id for row in claims)
    segment_ids = _ordered_unique(row.source_segment_id for row in claims)
    snapshot_refs = _ordered_unique(
        value for row in claims for value in row.canonical_context_snapshot_refs
    )
    event_ids = _ordered_unique(
        value for row in claims for value in row.canonical_context_event_ids
    )
    participant_knowledge_refs = _ordered_unique(
        value for row in claims for value in row.participant_knowledge_refs
    )
    sentence_id = "SEN:" + hashlib.sha256(
        (selection.selection_id + "\0" + dialogue_id + "\0" + template_id + "\0" +
         selection.source_revision).encode("utf-8")
    ).hexdigest()[:20]
    transformation_id = "TR:" + hashlib.sha256(
        (sentence_id + "\0" + "\0".join(claim_ids) + "\0" + brief.brief_id + "\0" + brief.revision)
        .encode("utf-8")
    ).hexdigest()[:20]
    revisions = {
        "source_revision": selection.source_revision,
        "selection_id": selection.selection_id,
        "evidence_ledger_id": ledger_id,
        "claim_graph_id": graph_id,
        "brief_id": brief.brief_id,
        "brief_revision": brief.revision,
        "length_policy_id": brief.length_policy_id,
        "length_policy_version": brief.length_policy_version,
        "template_version": brief.template_version,
    }
    # The exact graph/ledger IDs are supplied by the source Claim records' immutable references.
    provenance = {
        "selection_id": selection.selection_id,
        "source_revision": selection.source_revision,
        "fixture_origin": selection.fixture_origin,
        "fixture_creator_agent": selection.fixture_creator_agent,
        "original_references_status": selection.original_references_status,
        "human_review_status": "NOT_PERFORMED",
        "claim_ids": claim_ids,
        "evidence_ids": evidence_ids,
        "participant_knowledge_refs": participant_knowledge_refs,
        "canonical_context_snapshot_refs": snapshot_refs,
        "canonical_context_event_ids": event_ids,
        "template_id": template_id,
        "template_version": brief.template_version,
        "transformation_type": transformation_type,
        "slot_values": slot_values,
        "inference_used": False,
        "evidence_ledger_id": ledger_id,
        "claim_graph_id": graph_id,
        "brief_id": brief.brief_id,
        "brief_revision": brief.revision,
    }
    sentence = ArticleSentence(
        sentence_id=sentence_id,
        dialogue_id=dialogue_id,
        text=text,
        claim_ids=claim_ids,
        evidence_ids=evidence_ids,
        source_turn_ids=turn_ids,
        source_segment_ids=segment_ids,
        participant_knowledge_refs=participant_knowledge_refs,
        canonical_context_snapshot_refs=snapshot_refs,
        canonical_context_event_ids=event_ids,
        transformation_type=transformation_type,
        template_id=template_id,
        template_version=brief.template_version,
        source_revision=selection.source_revision,
        editorial_status="NEEDS_REVIEW",
        provenance_json=_json(provenance),
    )
    record = TransformationRecord(
        transformation_id=transformation_id,
        selection_id=selection.selection_id,
        source_revision=selection.source_revision,
        brief_id=brief.brief_id,
        brief_revision=brief.revision,
        transformation_type=transformation_type,
        template_id=template_id,
        template_version=brief.template_version,
        input_claim_ids=claim_ids,
        input_evidence_ids=evidence_ids,
        output_entity_ids=(sentence_id,),
        slot_values_json=_json(slot_values),
        input_revisions_json=_json(revisions),
        deterministic=True,
        inference_used=False,
        editorial_status="NEEDS_REVIEW",
    )
    return sentence, record


def transform_dialogue(
    dialogue_id: str,
    selection: SourceSelection,
    brief: EditorialBrief,
    ledger: EvidenceLedger,
    graph: ClaimGraph,
    conflict_report: ConflictReport,
) -> tuple[tuple[ArticleSentence, ...], tuple[TransformationRecord, ...]]:
    """Transform one approved source Dialogue using finite source-checked templates."""
    if dialogue_id not in selection.dialogue_ids:
        raise UnsupportedTransformationError(f"{dialogue_id}: Dialogue is outside the explicit source scope")
    if brief.source_selection_id != selection.selection_id or brief.source_dialogue_ids != selection.dialogue_ids:
        raise UnsupportedTransformationError("Editorial Brief and SourceSelection scope differ")
    if brief.template_version != TEMPLATE_VERSION:
        raise UnsupportedTransformationError(
            f"Unsupported template version {brief.template_version}; expected {TEMPLATE_VERSION}"
        )
    if brief.target_language != "ja":
        raise UnsupportedTransformationError("the approved finite templates are Japanese-only")
    if (brief.length_policy_id, brief.length_policy_version) != ("ECP-MC-SHORT-ARTICLE-LENGTH", "1.0"):
        raise UnsupportedTransformationError("Editorial Brief must pin Short Article Length Policy v1.0")
    if brief.inference_policy != "DISABLED":
        raise UnsupportedTransformationError("inference is disabled in the initial 3E baseline")
    if brief.quotation_policy != "EXACT_SOURCE_SEGMENTS_ONLY":
        raise UnsupportedTransformationError("unsupported quotation policy in the initial 3E baseline")
    if graph.selection_id != selection.selection_id or ledger.selection_id != selection.selection_id:
        raise UnsupportedTransformationError("Evidence/Claim graph source scope differs from selection")
    if conflict_report.selection_id != selection.selection_id or conflict_report.composition_blocked:
        raise UnsupportedTransformationError("blocking or mismatched ConflictReport prevents composition")

    if conflict_report.claim_graph_id != graph.graph_id:
        raise UnsupportedTransformationError("ConflictReport references a different ClaimGraph")

    def make_sentence(**kwargs):
        # Call sites remain declarative; shared immutable inputs are injected exactly once.
        kwargs.pop("selection", None)
        kwargs.pop("brief", None)
        return _make_sentence(
            selection=selection, brief=brief,
            ledger_id=ledger.ledger_id, graph_id=graph.graph_id,
            **kwargs,
        )

    output: list[ArticleSentence] = []
    transformations: list[TransformationRecord] = []

    if dialogue_id == "MC-D01":
        proposal = _claim(graph, dialogue_id, "plan-proposal-1", "PROPOSED", "D01-T01")
        accepted = _claim(graph, dialogue_id, "plan-proposal-1", "ACCEPTED", "D01-T02")
        question = _claim(graph, dialogue_id, "meeting-time-question-1", "QUESTIONED", "D01-T02")
        answer = _claim(graph, dialogue_id, "meeting-time-question-1", "ANSWERED", "D01-T03")
        time_proposal = _claim(graph, dialogue_id, "meeting-time-1", "PROPOSED", "D01-T03")
        p, a, q, ans, tp = map(_attrs, (proposal, accepted, question, answer, time_proposal))
        _require(p.get("activity") == "go to the library" and p.get("day") == "tomorrow",
                 "D01 invitation slots are not supported by the approved template")
        _require(a.get("accepted_by_participant_ids") == ["B"], "D01 acceptance attribution is not exact")
        _require(q.get("subject") == "time", "D01 question subject is unsupported")
        _require(ans.get("response_context_item_id") == "meeting-time-1",
                 "D01 answer is not linked to the meeting-time proposal")
        _require(tp.get("time") == "10:00" and tp.get("day_part") == "morning",
                 "D01 time slot is unsupported")
        unresolved = _finding(conflict_report, "UNCONFIRMED_PROPOSAL", dialogue_id, "meeting-time-1")
        _require(time_proposal.canonical_context_item_id == "meeting-time-1"
                 and time_proposal.status == "PROPOSED",
                 "D01 time proposal is not preserved as PROPOSED")
        slots1 = {"speaker": "A", "addressee": "B", "day_source": p["day"],
                  "day_ja": "明日", "activity_source": p["activity"],
                  "invitation_phrase_ja": "図書館へ行かないか"}
        rows = [
            make_sentence(
                dialogue_id=dialogue_id,
                text="AはBに、明日図書館へ行かないかと誘いました。",
                claims=(proposal,), selection=selection, brief=brief,
                template_id="MC-D01-SENTENCE-01", transformation_type="PARAPHRASE",
                slot_values=slots1,
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text="Bはその誘いを受け入れ、行く時間を尋ねました。",
                claims=(accepted, question), selection=selection, brief=brief,
                template_id="MC-D01-SENTENCE-02", transformation_type="SYNTHESIS",
                slot_values={"accepted_by": "B", "question_subject": q["subject"]},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text="Aは午前10時を提案しましたが、時間はまだ確定していません。",
                claims=(answer, time_proposal), selection=selection, brief=brief,
                template_id="MC-D01-SENTENCE-03", transformation_type="SYNTHESIS",
                slot_values={"answer_claim": answer.claim_id, "time_source": tp["time"],
                             "time_ja": "午前10時", "final_status": "PROPOSED",
                             "limitation_finding": unresolved.finding_id},
            ),
        ]
    elif dialogue_id == "MC-D02":
        question = _claim(graph, dialogue_id, "station-location-question", "QUESTIONED", "D02-T01")
        answer = _claim(graph, dialogue_id, "station-location-question", "ANSWERED", "D02-T02")
        direction = _claim(graph, dialogue_id, "station-direction", "ASSERTED", "D02-T02")
        acknowledgement = _claim(graph, dialogue_id, "directions-acknowledged", "ASSERTED", "D02-T03")
        q, ans, d, ack = map(_attrs, (question, answer, direction, acknowledgement))
        _require(q.get("subject") == "station location", "D02 location question slot is unsupported")
        _require(ans.get("response_context_item_id") == "station-direction",
                 "D02 answer is not linked to the direction information")
        _require(d.get("direction") == "go straight along this road",
                 "D02 direction slot is unsupported")
        _require(acknowledgement.context_projection_type == "PARTICIPANT_ACKNOWLEDGEMENT"
                 and acknowledgement.canonical_context_item_id == "station-direction",
                 "D02 acknowledgement is not linked to the prior delivered direction")
        accuracy = _finding(conflict_report, "FACTUAL_ACCURACY_UNVERIFIED", dialogue_id)
        rows = [
            make_sentence(
                dialogue_id=dialogue_id,
                text="Aは駅の場所を尋ねました。",
                claims=(question,), selection=selection, brief=brief,
                template_id="MC-D02-SENTENCE-01", transformation_type="PARAPHRASE",
                slot_values={"speaker": "A", "subject_source": q["subject"], "subject_ja": "駅の場所"},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text="Bはこの道をまっすぐ進むように案内しました。",
                claims=(answer, direction), selection=selection, brief=brief,
                template_id="MC-D02-SENTENCE-02", transformation_type="SYNTHESIS",
                slot_values={"speaker": "B", "direction_source": d["direction"],
                             "direction_ja": "この道をまっすぐ進む",
                             "accuracy_status": accuracy.status},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text="Aはその案内に礼を述べました。",
                claims=(acknowledgement,), selection=selection, brief=brief,
                template_id="MC-D02-SENTENCE-03", transformation_type="PARAPHRASE",
                slot_values={"speaker": "A", "acknowledgement_type": ack["type"],
                             "canonical_context_item_id": acknowledgement.canonical_context_item_id},
            ),
        ]
    elif dialogue_id == "MC-D03":
        proposal = _claim(graph, dialogue_id, "soccer-plan-proposal", "PROPOSED", "D03-T01")
        declined = _claim(graph, dialogue_id, "soccer-plan-proposal", "DECLINED", "D03-T02")
        constraint = _claim(graph, dialogue_id, "saturday-unsuitable", "ASSERTED", "D03-T02")
        alternative = _claim(graph, dialogue_id, "sunday-alternative", "PROPOSED", "D03-T02")
        accepted = _claim(graph, dialogue_id, "sunday-alternative", "ACCEPTED", "D03-T03")
        p, d, c, alt, acc = map(_attrs, (proposal, declined, constraint, alternative, accepted))
        _require(p.get("day") == "Saturday" and p.get("place") == "park"
                 and p.get("activity") == "play soccer",
                 "D03 original proposal slots are unsupported")
        _require(d.get("declined_by_participant_ids") == ["B"],
                 "D03 decline attribution is not exact")
        _require(c.get("day") == "Saturday"
                 and constraint.context_projection_type == "CONTEXT_QUALIFICATION",
                 "D03 Saturday constraint is not preserved as a proposal qualification")
        _require(alt.get("day") == "Sunday" and acc.get("accepted_by_participant_ids") == ["A"]
                 and acc.get("day") == "Sunday",
                 "D03 Sunday alternative/acceptance slots are unsupported")
        quote = _segment_text(ledger, constraint)
        alternative_text = _segment_text(ledger, alternative)
        _require(quote == "すみません、土曜日はちょっと…。",
                 "D03 quote no longer matches the exact source Segment")
        _require(alternative_text == "日曜日なら大丈夫です。",
                 "D03 alternative wording no longer matches the exact source Segment")
        _require(alternative.source_turn_id == "D03-T02" and accepted.source_turn_id == "D03-T03",
                 "D03 turn order does not support the approved editorial connective")
        rows = [
            make_sentence(
                dialogue_id=dialogue_id,
                text="AはBに、土曜日に公園でサッカーをしないかと提案しました。",
                claims=(proposal,), selection=selection, brief=brief,
                template_id="MC-D03-SENTENCE-01", transformation_type="PARAPHRASE",
                slot_values={"speaker": "A", "addressee": "B", "day_source": p["day"],
                             "day_ja": "土曜日", "place_source": p["place"], "place_ja": "公園",
                             "activity_source": p["activity"], "activity_invitation_ja": "サッカーをしないか"},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text=f"Bは「{quote}」と述べました。",
                claims=(declined, constraint), selection=selection, brief=brief,
                template_id="MC-D03-SENTENCE-02", transformation_type="DIRECT",
                slot_values={"speaker": "B", "exact_quote": quote,
                             "source_segment_id": constraint.source_segment_id,
                             "speech_act": "DECLINE"},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text=f"Bは「{alternative_text}」と代案を示しました。",
                claims=(alternative,), selection=selection, brief=brief,
                template_id="MC-D03-SENTENCE-03", transformation_type="DIRECT",
                slot_values={"speaker": "B", "exact_quote": alternative_text,
                             "source_segment_id": alternative.source_segment_id,
                             "speech_act": "ALTERNATIVE_PROPOSAL"},
            ),
            make_sentence(
                dialogue_id=dialogue_id,
                text="そして、Aは日曜日にすることに同意しました。",
                claims=(accepted,), selection=selection, brief=brief,
                template_id="MC-D03-SENTENCE-04", transformation_type="EDITORIAL_CONNECTIVE",
                slot_values={"connector": "そして",
                             "source_turn_order": [alternative.source_turn_id, accepted.source_turn_id],
                             "accepted_by": "A", "accepted_day": acc["day"]},
            ),
        ]
    elif selection.fixture_origin == "EXTERNAL_CORPUS":
        fixture = json.loads(selection.source_snapshot_json)
        dialogue = next(
            (row for row in fixture["dialogues"] if row["dialogue_id"] == dialogue_id),
            None,
        )
        if dialogue is None:
            raise UnsupportedTransformationError(f"{dialogue_id}: pinned MRMP source Dialogue is missing")
        claims_by_event = {row.status_event_id: row for row in graph.claims}
        rows = []
        for turn in dialogue["turns"]:
            for update in turn["state_updates"]:
                status_evidence = update["status_evidence"]
                event_id = status_evidence["status_event_id"]
                claim = claims_by_event.get(event_id)
                _require(claim is not None, f"{event_id}: MRMP source observation Claim is missing")
                _require(
                    claim.claim_type == "INFORMATION" and claim.status == "ASSERTED",
                    f"{event_id}: MRMP utterance observation is not an exact asserted source record",
                )
                attributes = _attrs(claim)
                exact_text = _segment_text(ledger, claim)
                speaker_id = attributes.get("speaker_id")
                utterance_id = attributes.get("utterance_id")
                _require(
                    speaker_id == turn["speaker_id"]
                    and isinstance(utterance_id, int)
                    and attributes.get("source_record_path")
                    and attributes.get("source_record_blob_sha"),
                    f"{event_id}: MRMP source utterance identity/provenance is incomplete",
                )
                rows.append(make_sentence(
                    dialogue_id=dialogue_id,
                    text=f"{speaker_id}は「{exact_text}」と発話しました。",
                    claims=(claim,),
                    template_id=f"MRMP-{dialogue_id}-U{utterance_id:04d}-EXACT-UTTERANCE-OBSERVATION-V1",
                    transformation_type="DIRECT",
                    slot_values={
                        "speaker_id": speaker_id,
                        "utterance_id": utterance_id,
                        "exact_source_utterance": exact_text,
                        "exact_quote": exact_text,
                        "source_segment_id": claim.source_segment_id,
                        "source_record_path": attributes["source_record_path"],
                        "source_record_blob_sha": attributes["source_record_blob_sha"],
                        "mention_to": attributes.get("mention_to", []),
                        "no_semantic_inference": True,
                    },
                ))
        _require(bool(rows), f"{dialogue_id}: no selected MRMP utterances can be transformed")
    else:
        raise UnsupportedTransformationError(f"{dialogue_id}: no approved deterministic template exists")

    for sentence, transformation in rows:
        output.append(sentence)
        transformations.append(transformation)
    return tuple(output), tuple(transformations)
