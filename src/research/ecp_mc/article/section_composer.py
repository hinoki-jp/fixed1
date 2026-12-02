"""Deterministic composition of ordered Paragraphs into one Outline Section."""

from __future__ import annotations

import hashlib
import json

from .models import ArticleParagraph, ArticleSection, EditorialBrief, OutlineSection, SourceSelection


class SectionCompositionError(ValueError):
    """The selected Paragraph set cannot safely fill the explicit Outline Section."""


def _ordered_unique(values):
    return tuple(dict.fromkeys(values))


def compose_section(
    outline_section: OutlineSection,
    paragraphs: tuple[ArticleParagraph, ...],
    selection: SourceSelection,
    brief: EditorialBrief,
) -> ArticleSection:
    if brief.source_selection_id != selection.selection_id:
        raise SectionCompositionError("Editorial Brief and SourceSelection differ")
    if brief.source_dialogue_ids != selection.dialogue_ids:
        raise SectionCompositionError("Editorial Brief source Dialogue scope differs")
    if outline_section.dialogue_id not in selection.dialogue_ids:
        raise SectionCompositionError("Outline Section is outside explicit source scope")
    if not isinstance(paragraphs, tuple) or not paragraphs:
        raise SectionCompositionError("Section requires an ordered immutable Paragraph tuple")
    if len(paragraphs) != len(outline_section.paragraphs):
        raise SectionCompositionError("Paragraph count must exactly fill the Outline Section slots")
    if any(row.dialogue_id != outline_section.dialogue_id for row in paragraphs):
        raise SectionCompositionError("Section cannot combine independent Dialogues")

    expected_ids = tuple(row.paragraph_id for row in outline_section.paragraphs)
    actual_outline_ids = tuple(row.outline_paragraph_id for row in paragraphs)
    if actual_outline_ids != expected_ids:
        raise SectionCompositionError("Paragraphs must fill Outline Paragraph slots in declared order")
    if any(row.source_revision != selection.source_revision for row in paragraphs):
        raise SectionCompositionError("Paragraph source revision differs from selected fixture revision")
    if any((row.brief_id, row.brief_revision, row.template_version) !=
           (brief.brief_id, brief.revision, brief.template_version) for row in paragraphs):
        raise SectionCompositionError("Paragraph Editorial Brief/template revision differs")

    paragraph_ids = tuple(row.paragraph_id for row in paragraphs)
    sentence_ids = _ordered_unique(value for row in paragraphs for value in row.sentence_ids)
    transformation_ids = _ordered_unique(value for row in paragraphs for value in row.transformation_ids)
    if len(paragraph_ids) != len(set(paragraph_ids)):
        raise SectionCompositionError("Article Paragraph IDs must be unique")
    text = "\n".join(row.text for row in paragraphs)
    if not text:
        raise SectionCompositionError("Section text cannot be empty")

    claim_ids = tuple(value for row in paragraphs for value in row.claim_ids)
    if len(claim_ids) != len(set(claim_ids)):
        raise SectionCompositionError("A source Claim cannot be repeated within a Section")
    evidence_ids = _ordered_unique(value for row in paragraphs for value in row.evidence_ids)
    turn_ids = _ordered_unique(value for row in paragraphs for value in row.source_turn_ids)
    segment_ids = _ordered_unique(value for row in paragraphs for value in row.source_segment_ids)
    outline_snapshots = _ordered_unique(
        value for row in paragraphs for value in row.outline_context_snapshot_refs
    )
    canonical_snapshots = _ordered_unique(
        value for row in paragraphs for value in row.canonical_context_snapshot_refs
    )
    canonical_events = _ordered_unique(
        value for row in paragraphs for value in row.canonical_context_event_ids
    )
    participant_knowledge_refs = _ordered_unique(
        value for row in paragraphs for value in row.participant_knowledge_refs
    )
    section_id = "SEC:" + hashlib.sha256(
        (outline_section.section_id + "\0" + selection.source_revision + "\0" +
         brief.brief_id + "\0" + brief.revision + "\0" + brief.template_version)
        .encode("utf-8")
    ).hexdigest()[:20]
    provenance = {
        "outline_section_id": outline_section.section_id,
        "selection_id": selection.selection_id,
        "source_revision": selection.source_revision,
        "brief_id": brief.brief_id,
        "brief_revision": brief.revision,
        "template_version": brief.template_version,
        "paragraph_ids": paragraph_ids,
        "sentence_ids": sentence_ids,
        "transformation_ids": transformation_ids,
        "claim_ids": claim_ids,
        "evidence_ids": evidence_ids,
        "source_turn_ids": turn_ids,
        "source_segment_ids": segment_ids,
        "outline_context_snapshot_refs": outline_snapshots,
        "canonical_context_snapshot_refs": canonical_snapshots,
        "canonical_context_event_ids": canonical_events,
        "participant_knowledge_refs": participant_knowledge_refs,
        "composition_method": "ORDERED_PARAGRAPH_JOIN",
        "cross_dialogue_synthesis": False,
        "editorial_status": "NEEDS_REVIEW",
    }
    return ArticleSection(
        section_id=section_id,
        outline_section_id=outline_section.section_id,
        dialogue_id=outline_section.dialogue_id,
        title=outline_section.title,
        order_index=outline_section.order_index,
        text=text,
        paragraph_ids=paragraph_ids,
        sentence_ids=sentence_ids,
        transformation_ids=transformation_ids,
        claim_ids=claim_ids,
        evidence_ids=evidence_ids,
        source_turn_ids=turn_ids,
        source_segment_ids=segment_ids,
        participant_knowledge_refs=participant_knowledge_refs,
        outline_context_snapshot_refs=outline_snapshots,
        canonical_context_snapshot_refs=canonical_snapshots,
        canonical_context_event_ids=canonical_events,
        source_revision=selection.source_revision,
        brief_id=brief.brief_id,
        brief_revision=brief.revision,
        template_version=brief.template_version,
        editorial_status="NEEDS_REVIEW",
        provenance_json=json.dumps(provenance, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    )
