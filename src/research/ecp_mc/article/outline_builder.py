"""Deterministic Article outline with strict independent-Dialogue boundaries."""

from __future__ import annotations
import hashlib
import json
from .models import ArticleOutline, ClaimGraph, ConflictReport, EditorialBrief, OutlineParagraph, OutlineSection, SourceSelection


class OutlineBuildError(ValueError):
    pass


def build_outline(
    selection: SourceSelection,
    brief: EditorialBrief,
    graph: ClaimGraph,
    conflict_report: ConflictReport,
) -> ArticleOutline:
    if brief.source_selection_id != selection.selection_id or brief.source_dialogue_ids != selection.dialogue_ids:
        raise OutlineBuildError("Editorial Brief does not match explicit SourceSelection")
    if graph.selection_id != selection.selection_id or conflict_report.selection_id != selection.selection_id:
        raise OutlineBuildError("ClaimGraph/ConflictReport does not match selected source")
    if conflict_report.claim_graph_id != graph.graph_id:
        raise OutlineBuildError("ConflictReport references a different ClaimGraph")
    if conflict_report.composition_blocked:
        raise OutlineBuildError("blocking Context/Claim findings prevent outline construction")

    fixture = json.loads(selection.source_snapshot_json)
    dialogues = {row["dialogue_id"]: row for row in fixture["dialogues"]}
    claims_by_event = {row.status_event_id: row for row in graph.claims}
    sections = []
    for order_index, dialogue_id in enumerate(selection.dialogue_ids):
        dialogue = dialogues[dialogue_id]
        turn_ids = tuple(turn["turn_id"] for turn in dialogue["turns"])
        claim_ids = []
        for turn in dialogue["turns"]:
            for update in turn["state_updates"]:
                event_id = update["status_evidence"]["status_event_id"]
                claim = claims_by_event.get(event_id)
                if claim is None:
                    raise OutlineBuildError(f"{event_id}: source Claim is missing")
                claim_ids.append(claim.claim_id)
        if not claim_ids:
            raise OutlineBuildError(f"{dialogue_id}: no source Claims are available")
        snapshot_refs = tuple((row["context_snapshot_id"], row["snapshot_revision"])
                              for row in dialogue["context_snapshots"])
        paragraph = OutlineParagraph(
            paragraph_id=f"PAR:{selection.selection_id}:{dialogue_id}",
            dialogue_id=dialogue_id, turn_ids=turn_ids,
            claim_ids=tuple(claim_ids), context_snapshot_refs=snapshot_refs,
        )
        sections.append(OutlineSection(
            section_id=f"SEC:{selection.selection_id}:{dialogue_id}",
            dialogue_id=dialogue_id, title=dialogue["title"],
            order_index=order_index, paragraphs=(paragraph,),
        ))
    sections_tuple = tuple(sections)
    outline_id = "3e-outline-" + hashlib.sha256(
        (selection.selection_id + "\0" + brief.brief_id + "\0" +
         "\0".join(row.section_id for row in sections_tuple)).encode("utf-8")
    ).hexdigest()[:20]
    return ArticleOutline(
        outline_id=outline_id, selection_id=selection.selection_id,
        claim_graph_id=graph.graph_id, article_title=brief.topic,
        source_dialogue_ids=selection.dialogue_ids, sections=sections_tuple,
    )
