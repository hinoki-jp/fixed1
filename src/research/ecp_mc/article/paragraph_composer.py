"""Deterministic composition of Article Sentences into one Outline Paragraph."""

from __future__ import annotations

import hashlib
import json

from .models import (
    ArticleParagraph, ArticleSentence, EditorialBrief, OutlineParagraph,
    SourceSelection, TransformationRecord,
)


class ParagraphCompositionError(ValueError):
    """The selected sentence set cannot safely fill the explicit Outline Paragraph."""


def _ordered_unique(values):
    return tuple(dict.fromkeys(values))


def compose_paragraph(
    outline_paragraph: OutlineParagraph,
    sentences: tuple[ArticleSentence, ...],
    transformations: tuple[TransformationRecord, ...],
    selection: SourceSelection,
    brief: EditorialBrief,
) -> ArticleParagraph:
    if brief.source_selection_id != selection.selection_id:
        raise ParagraphCompositionError("Editorial Brief and SourceSelection differ")
    if brief.source_dialogue_ids != selection.dialogue_ids:
        raise ParagraphCompositionError("Editorial Brief source Dialogue scope differs")
    if outline_paragraph.dialogue_id not in selection.dialogue_ids:
        raise ParagraphCompositionError("Outline Paragraph is outside explicit source scope")
    if not isinstance(sentences, tuple) or not sentences:
        raise ParagraphCompositionError("Paragraph requires an ordered immutable Sentence tuple")
    if not isinstance(transformations, tuple) or len(transformations) != len(sentences):
        raise ParagraphCompositionError("Each Article Sentence requires exactly one TransformationRecord")

    if any(row.dialogue_id != outline_paragraph.dialogue_id for row in sentences):
        raise ParagraphCompositionError("Paragraph cannot combine independent Dialogues")
    if any(row.source_revision != selection.source_revision for row in sentences):
        raise ParagraphCompositionError("Sentence source revision differs from selected fixture revision")
    if any(row.template_version != brief.template_version for row in sentences):
        raise ParagraphCompositionError("Sentence template version differs from Editorial Brief")

    sentence_ids = tuple(row.sentence_id for row in sentences)
    if len(sentence_ids) != len(set(sentence_ids)):
        raise ParagraphCompositionError("Article Sentence IDs must be unique")
    for sentence, record in zip(sentences, transformations):
        if record.output_entity_ids != (sentence.sentence_id,):
            raise ParagraphCompositionError("TransformationRecord does not point to its Article Sentence")
        if record.selection_id != selection.selection_id or record.source_revision != selection.source_revision:
            raise ParagraphCompositionError("TransformationRecord source scope/revision differs")
        if record.brief_id != brief.brief_id or record.brief_revision != brief.revision:
            raise ParagraphCompositionError("TransformationRecord Editorial Brief revision differs")
        if record.template_version != brief.template_version:
            raise ParagraphCompositionError("TransformationRecord template version differs")
        if record.input_claim_ids != sentence.claim_ids or record.input_evidence_ids != sentence.evidence_ids:
            raise ParagraphCompositionError("TransformationRecord Claim/Evidence lineage differs from Sentence")

    ordered_claim_ids = tuple(claim_id for row in sentences for claim_id in row.claim_ids)
    if ordered_claim_ids != outline_paragraph.claim_ids:
        raise ParagraphCompositionError(
            "Sentence Claim sequence must exactly fill the Outline Paragraph's ordered Claim slots"
        )
    if len(ordered_claim_ids) != len(set(ordered_claim_ids)):
        raise ParagraphCompositionError("A source Claim cannot be repeated within a Paragraph")

    text = "".join(row.text for row in sentences)
    if not text:
        raise ParagraphCompositionError("Paragraph text cannot be empty")

    claim_ids = ordered_claim_ids
    evidence_ids = _ordered_unique(value for row in sentences for value in row.evidence_ids)
    turn_ids = _ordered_unique(value for row in sentences for value in row.source_turn_ids)
    segment_ids = _ordered_unique(value for row in sentences for value in row.source_segment_ids)
    canonical_snapshots = _ordered_unique(
        value for row in sentences for value in row.canonical_context_snapshot_refs
    )
    canonical_events = _ordered_unique(
        value for row in sentences for value in row.canonical_context_event_ids
    )
    participant_knowledge_refs = _ordered_unique(
        value for row in sentences for value in row.participant_knowledge_refs
    )
    paragraph_id = "PARA:" + hashlib.sha256(
        (outline_paragraph.paragraph_id + "\0" + selection.source_revision + "\0" +
         brief.brief_id + "\0" + brief.revision + "\0" + brief.template_version)
        .encode("utf-8")
    ).hexdigest()[:20]
    provenance = {
        "outline_paragraph_id": outline_paragraph.paragraph_id,
        "selection_id": selection.selection_id,
        "source_revision": selection.source_revision,
        "brief_id": brief.brief_id,
        "brief_revision": brief.revision,
        "template_version": brief.template_version,
        "sentence_ids": sentence_ids,
        "transformation_ids": tuple(row.transformation_id for row in transformations),
        "claim_ids": claim_ids,
        "evidence_ids": evidence_ids,
        "source_turn_ids": turn_ids,
        "source_segment_ids": segment_ids,
        "outline_context_snapshot_refs": outline_paragraph.context_snapshot_refs,
        "canonical_context_snapshot_refs": canonical_snapshots,
        "canonical_context_event_ids": canonical_events,
        "participant_knowledge_refs": participant_knowledge_refs,
        "composition_method": "ORDERED_SENTENCE_CONCATENATION",
        "inference_used": False,
        "editorial_status": "NEEDS_REVIEW",
    }
    return ArticleParagraph(
        paragraph_id=paragraph_id,
        outline_paragraph_id=outline_paragraph.paragraph_id,
        dialogue_id=outline_paragraph.dialogue_id,
        text=text,
        sentence_ids=sentence_ids,
        transformation_ids=tuple(row.transformation_id for row in transformations),
        claim_ids=claim_ids,
        evidence_ids=evidence_ids,
        source_turn_ids=turn_ids,
        source_segment_ids=segment_ids,
        participant_knowledge_refs=participant_knowledge_refs,
        outline_context_snapshot_refs=outline_paragraph.context_snapshot_refs,
        canonical_context_snapshot_refs=canonical_snapshots,
        canonical_context_event_ids=canonical_events,
        source_revision=selection.source_revision,
        brief_id=brief.brief_id,
        brief_revision=brief.revision,
        template_version=brief.template_version,
        editorial_status="NEEDS_REVIEW",
        provenance_json=json.dumps(provenance, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    )
