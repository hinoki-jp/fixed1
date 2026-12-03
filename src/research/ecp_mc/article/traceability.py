"""Deterministic Article traceability audit across source spans and derived hierarchy."""

from __future__ import annotations

import hashlib
import json

from ..grapheme_segmenter import segment_graphemes
from .models import (
    ArticleParagraph, ArticleSection, ArticleSentence, ClaimGraph, EvidenceLedger,
    PropositionValidationReport, ShortArticle, SourceSelection, TraceabilityAuditReport,
    TransformationRecord,
)


def _unique(values):
    return tuple(dict.fromkeys(values))


def audit_article_traceability(
    selection: SourceSelection,
    ledger: EvidenceLedger,
    claim_graph: ClaimGraph,
    proposition_report: PropositionValidationReport,
    sentences: tuple[ArticleSentence, ...],
    transformations: tuple[TransformationRecord, ...],
    paragraphs: tuple[ArticleParagraph, ...],
    sections: tuple[ArticleSection, ...],
    article: ShortArticle,
) -> TraceabilityAuditReport:
    """Audit exact source spans and every Claim/Evidence/Context link in the Article hierarchy."""
    issues: list[str] = []
    if ledger.selection_id != selection.selection_id or ledger.source_revision != selection.source_revision:
        issues.append("Evidence Ledger source identity/revision differs from SourceSelection")
    if (claim_graph.selection_id != selection.selection_id
            or claim_graph.source_revision != selection.source_revision
            or claim_graph.evidence_ledger_id != ledger.ledger_id):
        issues.append("ClaimGraph source identity/revision/Evidence Ledger reference differs")
    if (proposition_report.selection_id != selection.selection_id
            or proposition_report.evidence_ledger_id != ledger.ledger_id
            or proposition_report.claim_graph_id != claim_graph.graph_id
            or not proposition_report.valid):
        issues.append("O-08 proposition validation is missing, invalid or references another graph")
    if article.source_selection_id != selection.selection_id or article.source_revision != selection.source_revision:
        issues.append("ShortArticle source identity/revision differs from SourceSelection")

    fixture = json.loads(selection.source_snapshot_json)
    source_corpus = fixture.get("source_corpus", {})
    turn_revision_by_id = dict(selection.turn_revisions)
    source_segments = {}
    source_turn_origins = {}
    turn_order = {}
    for dialogue in fixture["dialogues"]:
        if dialogue["dialogue_id"] not in selection.dialogue_ids:
            continue
        for turn_index, turn in enumerate(dialogue["turns"]):
            turn_order[(dialogue["dialogue_id"], turn["turn_id"])] = turn_index
            source_turn_origins[(dialogue["dialogue_id"], turn["turn_id"])] = turn.get("provenance", {})
            for pattern in turn["candidate_patterns"]:
                cursor = 0
                for segment in pattern["utterance_segments"]:
                    start, end = cursor, cursor + len(segment["text"])
                    cursor = end
                    source_segments[(dialogue["dialogue_id"], turn["turn_id"],
                                     pattern["pattern_id"], segment["segment_id"])] = (
                        segment["text"], start, end, pattern["utterance"]
                    )
                if cursor != len(pattern["utterance"]):
                    issues.append(f"{pattern['pattern_id']}: fixture Segment offsets do not cover exact utterance")

    evidence_by_id = {row.evidence_id: row for row in ledger.records}
    claims_by_id = {row.claim_id: row for row in claim_graph.claims}
    sentences_by_id = {row.sentence_id: row for row in sentences}
    paragraphs_by_id = {row.paragraph_id: row for row in paragraphs}
    article_claim_ids = set(article.claim_ids)
    if article_claim_ids != set(claims_by_id):
        issues.append("Article Claim set differs from the complete validated ClaimGraph")
    if set(article.evidence_ids) - set(evidence_by_id):
        issues.append("Article references Evidence absent from Evidence Ledger")

    for evidence_id in article.evidence_ids:
        evidence = evidence_by_id.get(evidence_id)
        if evidence is None:
            continue
        if evidence.source_revision != selection.source_revision:
            issues.append(f"{evidence_id}: source revision differs from selected fixture")
        if evidence.review_status != "NEEDS_REVIEW" or evidence.source_review_status != selection.fixture_review_status:
            issues.append(f"{evidence_id}: Evidence/source review status differs from pinned fixture classification")
        evidence_provenance = json.loads(evidence.provenance_json)
        if (evidence_provenance.get("fixture_origin") != selection.fixture_origin
                or evidence_provenance.get("fixture_creator_agent", selection.fixture_creator_agent) != selection.fixture_creator_agent
                or evidence_provenance.get("original_references_status") != selection.original_references_status):
            issues.append(f"{evidence_id}: source provenance differs from pinned fixture classification")
        if evidence.evidence_kind == "UTTERANCE_SEGMENT":
            locator = json.loads(evidence.source_locator_json)
            if selection.fixture_origin == "EXTERNAL_CORPUS":
                source_origin = source_turn_origins.get(
                    (evidence.dialogue_id, locator.get("turn_id")), {}
                )
                if (
                    locator.get("turn_revision") != turn_revision_by_id.get(locator.get("turn_id"))
                    or locator.get("upstream_source_path") != source_origin.get("source_path")
                    or locator.get("upstream_source_git_blob_sha") != source_origin.get("source_git_blob_sha")
                    or locator.get("upstream_source_commit") != source_origin.get("source_commit")
                    or locator.get("upstream_utterance_id") != source_origin.get("utterance_id")
                    or evidence_provenance.get("source_corpus_revision")
                        != source_corpus.get("revision", {}).get("git_commit")
                    or evidence_provenance.get("source_license")
                        != source_corpus.get("license", {}).get("identifier")
                ):
                    issues.append(f"{evidence_id}: upstream MRMP record/license provenance does not match the pinned source")
            key = (evidence.dialogue_id, locator.get("turn_id"),
                   locator.get("pattern_id"), locator.get("segment_id"))
            source = source_segments.get(key)
            if source is None:
                issues.append(f"{evidence_id}: exact source Segment locator does not resolve")
                continue
            source_text, start, end, _ = source
            if (evidence.source_text, evidence.start_offset, evidence.end_offset) != (source_text, start, end):
                issues.append(f"{evidence_id}: exact source text/span differs from pinned fixture")
            if locator.get("coordinate_system") != "UNICODE_CODEPOINT":
                issues.append(f"{evidence_id}: unsupported source span coordinate system")
            if (locator.get("start_offset"), locator.get("end_offset")) != (start, end):
                issues.append(f"{evidence_id}: source locator offsets differ from pinned fixture")

    relation_pairs = {(row.claim_id, row.evidence_id) for row in claim_graph.relations}
    for claim_id in article.claim_ids:
        claim = claims_by_id.get(claim_id)
        if claim is None:
            continue
        for evidence_id in claim.evidence_ids:
            if evidence_id not in evidence_by_id or (claim_id, evidence_id) not in relation_pairs:
                issues.append(f"{claim_id}: Evidence relation {evidence_id} is missing")
        if claim.editorial_status != "NEEDS_REVIEW" or claim.is_inference:
            issues.append(f"{claim_id}: Claim review/inference status was promoted")

    transformation_by_output = {}
    for record in transformations:
        if (not record.deterministic or record.inference_used
                or record.editorial_status != "NEEDS_REVIEW"
                or record.transformation_type not in {
                    "DIRECT", "PARAPHRASE", "SYNTHESIS", "EDITORIAL_CONNECTIVE"
                }):
            issues.append(f"{record.transformation_id}: transformation determinism/inference/review status is invalid")
        for output_id in record.output_entity_ids:
            if output_id in transformation_by_output:
                issues.append(f"{output_id}: multiple TransformationRecords target one Sentence")
            transformation_by_output[output_id] = record

    for sentence in sentences:
        if sentence.source_revision != selection.source_revision:
            issues.append(f"{sentence.sentence_id}: source revision differs")
        claim_rows = [claims_by_id[value] for value in sentence.claim_ids if value in claims_by_id]
        if len(claim_rows) != len(sentence.claim_ids):
            issues.append(f"{sentence.sentence_id}: references an unknown Claim")
        expected_evidence = _unique(value for row in claim_rows for value in row.evidence_ids)
        expected_turns = _unique(row.source_turn_id for row in claim_rows)
        expected_segments = _unique(row.source_segment_id for row in claim_rows)
        expected_snapshots = _unique(value for row in claim_rows for value in row.canonical_context_snapshot_refs)
        expected_events = _unique(value for row in claim_rows for value in row.canonical_context_event_ids)
        expected_knowledge = _unique(value for row in claim_rows for value in row.participant_knowledge_refs)
        if sentence.evidence_ids != expected_evidence:
            issues.append(f"{sentence.sentence_id}: Evidence lineage differs from its Claims")
        if sentence.source_turn_ids != expected_turns or sentence.source_segment_ids != expected_segments:
            issues.append(f"{sentence.sentence_id}: source Turn/Segment lineage differs from its Claims")
        if sentence.canonical_context_snapshot_refs != expected_snapshots:
            issues.append(f"{sentence.sentence_id}: canonical Context Snapshot lineage differs")
        if sentence.canonical_context_event_ids != expected_events:
            issues.append(f"{sentence.sentence_id}: canonical Context Event lineage differs")
        if sentence.participant_knowledge_refs != expected_knowledge:
            issues.append(f"{sentence.sentence_id}: Participant Knowledge lineage differs")
        record = transformation_by_output.get(sentence.sentence_id)
        if record is None:
            issues.append(f"{sentence.sentence_id}: TransformationRecord is missing")
        elif (record.input_claim_ids != sentence.claim_ids
              or record.input_evidence_ids != sentence.evidence_ids
              or record.transformation_type != sentence.transformation_type):
            issues.append(f"{sentence.sentence_id}: TransformationRecord inputs/type differ")
        provenance = json.loads(sentence.provenance_json)
        slots = json.loads(record.slot_values_json) if record is not None else {}
        if provenance.get("slot_values") != slots:
            issues.append(f"{sentence.sentence_id}: transformation slot provenance differs")
        if record is not None and record.transformation_type == "DIRECT":
            exact_quote = slots.get("exact_quote")
            source_segment_id = slots.get("source_segment_id")
            exact_matches = []
            for evidence_id in sentence.evidence_ids:
                evidence = evidence_by_id.get(evidence_id)
                if evidence is None or evidence.evidence_kind != "UTTERANCE_SEGMENT":
                    continue
                locator = json.loads(evidence.source_locator_json)
                if evidence.source_text == exact_quote and locator.get("segment_id") == source_segment_id:
                    exact_matches.append(evidence_id)
            if not isinstance(exact_quote, str) or not exact_quote or not exact_matches:
                issues.append(f"{sentence.sentence_id}: DIRECT quote is not an exact cited source Segment")
        if record is not None and record.transformation_type == "EDITORIAL_CONNECTIVE":
            connector = slots.get("connector")
            sequence = slots.get("source_turn_order")
            if (connector not in {"そして", "その後", "一方", "また"}
                    or not isinstance(sequence, list) or len(sequence) != 2
                    or (sentence.dialogue_id, sequence[0]) not in turn_order
                    or (sentence.dialogue_id, sequence[1]) not in turn_order
                    or turn_order[(sentence.dialogue_id, sequence[0])]
                       >= turn_order[(sentence.dialogue_id, sequence[1])]
                    or sequence[1] not in sentence.source_turn_ids):
                issues.append(f"{sentence.sentence_id}: EDITORIAL_CONNECTIVE is not grounded in ordered source Turns")
        if (tuple(provenance.get("claim_ids", ())) != sentence.claim_ids
                or tuple(provenance.get("evidence_ids", ())) != sentence.evidence_ids
                or tuple(provenance.get("participant_knowledge_refs", ())) != sentence.participant_knowledge_refs
                or provenance.get("source_revision") != selection.source_revision):
            issues.append(f"{sentence.sentence_id}: serialized provenance differs from Sentence fields")
        if sentence.editorial_status != "NEEDS_REVIEW":
            issues.append(f"{sentence.sentence_id}: Sentence editorial status was promoted")

    for paragraph in paragraphs:
        rows = [sentences_by_id[value] for value in paragraph.sentence_ids if value in sentences_by_id]
        if len(rows) != len(paragraph.sentence_ids) or any(row.dialogue_id != paragraph.dialogue_id for row in rows):
            issues.append(f"{paragraph.paragraph_id}: Sentence membership/dialogue lineage is invalid")
            continue
        if paragraph.claim_ids != tuple(value for row in rows for value in row.claim_ids):
            issues.append(f"{paragraph.paragraph_id}: ordered Claim lineage differs from Sentences")
        if paragraph.evidence_ids != _unique(value for row in rows for value in row.evidence_ids):
            issues.append(f"{paragraph.paragraph_id}: Evidence lineage differs from Sentences")
        if paragraph.source_turn_ids != _unique(value for row in rows for value in row.source_turn_ids):
            issues.append(f"{paragraph.paragraph_id}: source Turn lineage differs from Sentences")
        if paragraph.source_segment_ids != _unique(value for row in rows for value in row.source_segment_ids):
            issues.append(f"{paragraph.paragraph_id}: source Segment lineage differs from Sentences")
        if paragraph.participant_knowledge_refs != _unique(
            value for row in rows for value in row.participant_knowledge_refs
        ):
            issues.append(f"{paragraph.paragraph_id}: Participant Knowledge lineage differs from Sentences")
        if paragraph.canonical_context_snapshot_refs != _unique(
            value for row in rows for value in row.canonical_context_snapshot_refs
        ):
            issues.append(f"{paragraph.paragraph_id}: canonical Context Snapshot lineage differs from Sentences")
        if paragraph.canonical_context_event_ids != _unique(
            value for row in rows for value in row.canonical_context_event_ids
        ):
            issues.append(f"{paragraph.paragraph_id}: canonical Context Event lineage differs from Sentences")
        if paragraph.editorial_status != "NEEDS_REVIEW":
            issues.append(f"{paragraph.paragraph_id}: Paragraph editorial status was promoted")

    for section in sections:
        rows = [paragraphs_by_id[value] for value in section.paragraph_ids if value in paragraphs_by_id]
        if len(rows) != len(section.paragraph_ids) or any(row.dialogue_id != section.dialogue_id for row in rows):
            issues.append(f"{section.section_id}: Paragraph membership/dialogue lineage is invalid")
            continue
        if section.claim_ids != tuple(value for row in rows for value in row.claim_ids):
            issues.append(f"{section.section_id}: ordered Claim lineage differs from Paragraphs")
        if section.sentence_ids != _unique(value for row in rows for value in row.sentence_ids):
            issues.append(f"{section.section_id}: Sentence lineage differs from Paragraphs")
        if section.transformation_ids != _unique(value for row in rows for value in row.transformation_ids):
            issues.append(f"{section.section_id}: Transformation lineage differs from Paragraphs")
        if section.evidence_ids != _unique(value for row in rows for value in row.evidence_ids):
            issues.append(f"{section.section_id}: Evidence lineage differs from Paragraphs")
        if section.source_turn_ids != _unique(value for row in rows for value in row.source_turn_ids):
            issues.append(f"{section.section_id}: source Turn lineage differs from Paragraphs")
        if section.source_segment_ids != _unique(value for row in rows for value in row.source_segment_ids):
            issues.append(f"{section.section_id}: source Segment lineage differs from Paragraphs")
        if section.participant_knowledge_refs != _unique(
            value for row in rows for value in row.participant_knowledge_refs
        ):
            issues.append(f"{section.section_id}: Participant Knowledge lineage differs from Paragraphs")
        if section.canonical_context_snapshot_refs != _unique(
            value for row in rows for value in row.canonical_context_snapshot_refs
        ):
            issues.append(f"{section.section_id}: canonical Context Snapshot lineage differs from Paragraphs")
        if section.canonical_context_event_ids != _unique(
            value for row in rows for value in row.canonical_context_event_ids
        ):
            issues.append(f"{section.section_id}: canonical Context Event lineage differs from Paragraphs")
        if section.editorial_status != "NEEDS_REVIEW":
            issues.append(f"{section.section_id}: Section editorial status was promoted")

    expected_body = "\n\n".join(f"{row.title}\n{row.text}" for row in sections)
    if tuple(row.section_id for row in sections) != article.section_ids:
        issues.append("Article Section order differs from Article Sections")
    if article.source_dialogue_ids != selection.dialogue_ids:
        issues.append("Article Dialogue scope differs from SourceSelection")
    if article.paragraph_ids != tuple(value for row in sections for value in row.paragraph_ids):
        issues.append("Article Paragraph lineage differs from Sections")
    if article.sentence_ids != _unique(value for row in sections for value in row.sentence_ids):
        issues.append("Article Sentence lineage differs from Sections")
    if article.transformation_ids != _unique(value for row in sections for value in row.transformation_ids):
        issues.append("Article Transformation lineage differs from Sections")
    if article.source_turn_ids != _unique(value for row in sections for value in row.source_turn_ids):
        issues.append("Article source Turn lineage differs from Sections")
    if article.source_segment_ids != _unique(value for row in sections for value in row.source_segment_ids):
        issues.append("Article source Segment lineage differs from Sections")
    if article.outline_context_snapshot_refs != _unique(
        value for row in sections for value in row.outline_context_snapshot_refs
    ):
        issues.append("Article Outline Context Snapshot lineage differs from Sections")
    if article.canonical_context_snapshot_refs != _unique(
        value for row in sections for value in row.canonical_context_snapshot_refs
    ):
        issues.append("Article canonical Context Snapshot lineage differs from Sections")
    if article.canonical_context_event_ids != _unique(
        value for row in sections for value in row.canonical_context_event_ids
    ):
        issues.append("Article canonical Context Event lineage differs from Sections")
    if article.body != expected_body:
        issues.append("Article body differs from exact ordered Section composition")
    if article.claim_ids != tuple(value for row in sections for value in row.claim_ids):
        issues.append("Article ordered Claim lineage differs from Sections")
    if article.evidence_ids != _unique(value for row in sections for value in row.evidence_ids):
        issues.append("Article Evidence lineage differs from Sections")
    if article.participant_knowledge_refs != _unique(
        value for row in sections for value in row.participant_knowledge_refs
    ):
        issues.append("Article Participant Knowledge lineage differs from Sections")
    if article.article_status != "REVIEW_REQUIRED" or article.human_review_status != "NOT_PERFORMED":
        issues.append("Article status incorrectly promotes review or approval")
    if article.cross_dialogue_synthesis or article.context_bridge_refs:
        issues.append("Article uses unapproved cross-Dialogue synthesis/Context Bridge")
    measured_body = len(segment_graphemes(article.body))
    if measured_body != article.measured_grapheme_clusters:
        issues.append("Article measured EGC count differs from its exact body")
    if measured_body > 400 or article.length_status != "PASS":
        issues.append("Article does not pass the 400-EGC Short Article Length Policy")
    article_provenance = json.loads(article.provenance_json)
    if (tuple(article_provenance.get("source_dialogue_ids", ())) != article.source_dialogue_ids
            or tuple(article_provenance.get("section_ids", ())) != article.section_ids
            or tuple(article_provenance.get("paragraph_ids", ())) != article.paragraph_ids
            or tuple(article_provenance.get("sentence_ids", ())) != article.sentence_ids
            or tuple(article_provenance.get("transformation_ids", ())) != article.transformation_ids
            or tuple(article_provenance.get("source_turn_ids", ())) != article.source_turn_ids
            or tuple(article_provenance.get("source_segment_ids", ())) != article.source_segment_ids):
        issues.append("Article serialized provenance differs from its hierarchy fields")

    issues_tuple = tuple(sorted(set(issues)))
    report_id = "3e-traceability-" + hashlib.sha256(
        (selection.selection_id + "\0" + article.article_id + "\0" + "\0".join(issues_tuple)).encode("utf-8")
    ).hexdigest()[:20]
    return TraceabilityAuditReport(
        report_id=report_id, selection_id=selection.selection_id, article_id=article.article_id,
        checked_sentence_ids=tuple(sorted(row.sentence_id for row in sentences)),
        checked_claim_ids=tuple(sorted(article.claim_ids)),
        checked_evidence_ids=tuple(sorted(article.evidence_ids)),
        issues=issues_tuple, valid=not issues_tuple,
    )
