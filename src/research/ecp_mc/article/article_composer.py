"""Deterministic Short Article assembly and the v1.0 grapheme-length gate."""

from __future__ import annotations

import hashlib
import json

from ..grapheme_segmenter import segment_graphemes
from .models import (ArticleParagraph, ArticleSection, ArticleOutline, ArticleSentence, EditorialBrief,\n                    OutlineParagraph, OutlineSection, ShortArticle, SourceSelection, TransformationRecord)


class ArticleCompositionError(ValueError):
    """The selected Section set cannot safely fill the approved Article Outline."""


class ArticleLengthLimitExceeded(ArticleCompositionError):
    error_code = "LENGTH_LIMIT_EXCEEDED"

    def __init__(self, candidate: ShortArticle):
        self.candidate = candidate
        self.measured_length = candidate.measured_grapheme_clusters
        self.maximum_length = candidate.maximum_grapheme_clusters
        self.counting_unit = "UNICODE_EXTENDED_GRAPHEME_CLUSTER"
        self.policy_id = candidate.length_policy_id
        self.policy_version = candidate.length_policy_version
        super().__init__(
            f"LENGTH_LIMIT_EXCEEDED: measured {self.measured_length} Unicode extended grapheme clusters; "
            f"maximum {self.maximum_length}; policy {self.policy_id} v{self.policy_version}. "
            "The unmodified candidate is available as exception.candidate."
        )


def _ordered_unique(values):
    return tuple(dict.fromkeys(values))


def compose_short_article(
    outline: ArticleOutline,
    sections: tuple[ArticleSection, ...],
    selection: SourceSelection,
    brief: EditorialBrief,
) -> ShortArticle:
    if brief.source_selection_id != selection.selection_id:
        raise ArticleCompositionError("Editorial Brief and SourceSelection differ")
    if brief.source_dialogue_ids != selection.dialogue_ids:
        raise ArticleCompositionError("Editorial Brief source Dialogue scope differs")
    if outline.selection_id != selection.selection_id:
        raise ArticleCompositionError("Article Outline and SourceSelection differ")
    if outline.source_dialogue_ids != selection.dialogue_ids:
        raise ArticleCompositionError("Article Outline source Dialogue scope differs")
    if outline.cross_dialogue_synthesis or outline.context_bridge_refs:
        raise ArticleCompositionError("unapproved cross-Dialogue synthesis/Context Bridge is disabled")
    if brief.template_version != "ecp-mc-3e-templates-v0.1":
        raise ArticleCompositionError("Short Article requires the approved finite template version")
    if brief.inference_policy != "DISABLED":
        raise ArticleCompositionError("inference is disabled in the initial 3E baseline")
    if (brief.length_policy_id, brief.length_policy_version) != ("ECP-MC-SHORT-ARTICLE-LENGTH", "1.0"):
        raise ArticleCompositionError("Editorial Brief must pin Short Article Length Policy v1.0")
    if not isinstance(sections, tuple) or len(sections) != len(outline.sections):
        raise ArticleCompositionError("Sections must exactly fill the ordered Article Outline")

    expected = outline.sections
    for index, (section, outline_section) in enumerate(zip(sections, expected)):
        if section.outline_section_id != outline_section.section_id:
            raise ArticleCompositionError("Article Sections must fill Outline Section slots in declared order")
        if (section.dialogue_id, section.title, section.order_index) != (
            outline_section.dialogue_id, outline_section.title, index
        ):
            raise ArticleCompositionError("Article Section dialogue/title/order differs from Outline")
        if section.source_revision != selection.source_revision:
            raise ArticleCompositionError("Article Section source revision differs from SourceSelection")
        if (section.brief_id, section.brief_revision, section.template_version) != (
            brief.brief_id, brief.revision, brief.template_version
        ):
            raise ArticleCompositionError("Article Section Editorial Brief/template revision differs")

    section_ids = tuple(row.section_id for row in sections)
    if len(section_ids) != len(set(section_ids)):
        raise ArticleCompositionError("Article Section IDs must be unique")
    claim_ids = tuple(value for row in sections for value in row.claim_ids)
    if len(claim_ids) != len(set(claim_ids)):
        raise ArticleCompositionError("A source Claim cannot be repeated across Article Sections")

    # Section titles are explicit Section text; Article title is metadata and is not part of the body.
    body = "\n\n".join(f"{row.title}\n{row.text}" for row in sections)
    try:
        measured = len(segment_graphemes(body))
    except Exception as exc:
        raise ArticleCompositionError("Pinned Unicode EGC segmentation failed; Article composition is blocked") from exc
    length_status = "PASS" if measured <= 400 else "LENGTH_LIMIT_EXCEEDED"

    paragraph_ids = tuple(value for row in sections for value in row.paragraph_ids)
    sentence_ids = tuple(value for row in sections for value in row.sentence_ids)
    transformation_ids = tuple(value for row in sections for value in row.transformation_ids)
    evidence_ids = _ordered_unique(value for row in sections for value in row.evidence_ids)
    turn_ids = _ordered_unique(value for row in sections for value in row.source_turn_ids)
    segment_ids = _ordered_unique(value for row in sections for value in row.source_segment_ids)
    participant_knowledge_refs = _ordered_unique(
        value for row in sections for value in row.participant_knowledge_refs
    )
    outline_snapshots = _ordered_unique(
        value for row in sections for value in row.outline_context_snapshot_refs
    )
    canonical_snapshots = _ordered_unique(
        value for row in sections for value in row.canonical_context_snapshot_refs
    )
    canonical_events = _ordered_unique(
        value for row in sections for value in row.canonical_context_event_ids
    )
    article_id = "ART:" + hashlib.sha256(
        (outline.outline_id + "\0" + selection.source_revision + "\0" +
         brief.brief_id + "\0" + brief.revision + "\0" + brief.template_version +
         "\0" + brief.length_policy_id + "\0" + brief.length_policy_version +
         "\0".join(section_ids)).encode("utf-8")
    ).hexdigest()[:20]
    provenance = {
        "outline_id": outline.outline_id,
        "source_selection_id": selection.selection_id,
        "claim_graph_id": outline.claim_graph_id,
        "source_revision": selection.source_revision,
        "source_dialogue_ids": selection.dialogue_ids,
        "fixture_origin": selection.fixture_origin,
        "fixture_creator_agent": selection.fixture_creator_agent,
        "original_references_status": selection.original_references_status,
        "eligibility_status": selection.eligibility_status,
        "usage_scope": selection.usage_scope,
        "fixture_review_status": selection.fixture_review_status,
        "human_review_status": selection.human_review_status,
        "linguistic_dimensions": selection.linguistic_dimensions,
        "brief_id": brief.brief_id,
        "brief_revision": brief.revision,
        "template_version": brief.template_version,
        "length_policy_id": brief.length_policy_id,
        "length_policy_version": brief.length_policy_version,
        "measured_grapheme_clusters": measured,
        "maximum_grapheme_clusters": 400,
        "length_status": length_status,
        "section_ids": section_ids,
        "paragraph_ids": paragraph_ids,
        "sentence_ids": sentence_ids,
        "transformation_ids": transformation_ids,
        "claim_ids": claim_ids,
        "evidence_ids": evidence_ids,
        "source_turn_ids": turn_ids,
        "source_segment_ids": segment_ids,
        "participant_knowledge_refs": participant_knowledge_refs,
        "outline_context_snapshot_refs": outline_snapshots,
        "canonical_context_snapshot_refs": canonical_snapshots,
        "canonical_context_event_ids": canonical_events,
        "cross_dialogue_synthesis": False,
        "context_bridge_refs": (),
        "article_status": "REVIEW_REQUIRED",
    }
    candidate = ShortArticle(
        article_id=article_id,
        outline_id=outline.outline_id,
        source_selection_id=selection.selection_id,
        claim_graph_id=outline.claim_graph_id,
        title=outline.article_title,
        body=body,
        source_dialogue_ids=selection.dialogue_ids,
        section_ids=section_ids,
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
        length_policy_id=brief.length_policy_id,
        length_policy_version=brief.length_policy_version,
        measured_grapheme_clusters=measured,
        maximum_grapheme_clusters=400,
        length_status=length_status,
        article_status="REVIEW_REQUIRED",
        fixture_origin=selection.fixture_origin,
        fixture_creator_agent=selection.fixture_creator_agent,
        original_references_status=selection.original_references_status,
        eligibility_status=selection.eligibility_status,
        usage_scope=selection.usage_scope,
        fixture_review_status=selection.fixture_review_status,
        human_review_status=selection.human_review_status,
        linguistic_dimensions=selection.linguistic_dimensions,
        cross_dialogue_synthesis=False,
        context_bridge_refs=(),
        provenance_json=json.dumps(provenance, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    )
    if measured > 400:
        raise ArticleLengthLimitExceeded(candidate)
    return candidate


# Paragraph and Section composition live in this allowlisted Composer module.

class ParagraphCompositionError(ValueError):
    """The selected sentence set cannot safely fill the explicit Outline Paragraph."""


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


class SectionCompositionError(ValueError):
    """The selected Paragraph set cannot safely fill the explicit Outline Section."""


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
