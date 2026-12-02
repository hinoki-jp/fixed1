"""Explicit Editorial Brief construction and scope validation."""

from __future__ import annotations

from .models import EditorialBrief, SourceSelection

LENGTH_POLICY_ID = "ECP-MC-SHORT-ARTICLE-LENGTH"
LENGTH_POLICY_VERSION = "1.0"
DEFAULT_TEMPLATE_VERSION = "ecp-mc-3e-templates-v0.1"


def create_editorial_brief(
    *,
    brief_id: str,
    revision: str,
    topic: str,
    purpose: str,
    target_audience: str,
    target_language: str,
    register: str,
    source_selection: SourceSelection,
    review_requirements: tuple[str, ...],
    target_level: str | None = None,
    inference_policy: str = "DISABLED",
    quotation_policy: str = "EXACT_SOURCE_SEGMENTS_ONLY",
    template_version: str = DEFAULT_TEMPLATE_VERSION,
) -> EditorialBrief:
    """Create a brief whose source scope is copied only from an explicit selection."""
    if not isinstance(source_selection, SourceSelection):
        raise TypeError("source_selection must be a validated SourceSelection")
    brief = EditorialBrief(
        brief_id=brief_id,
        revision=revision,
        topic=topic,
        purpose=purpose,
        target_audience=target_audience,
        target_language=target_language,
        register=register,
        target_level=target_level,
        source_selection_id=source_selection.selection_id,
        source_dialogue_ids=source_selection.dialogue_ids,
        inference_policy=inference_policy,
        quotation_policy=quotation_policy,
        review_requirements=tuple(review_requirements),
        length_policy_id=LENGTH_POLICY_ID,
        length_policy_version=LENGTH_POLICY_VERSION,
        template_version=template_version,
    )
    validate_editorial_brief(brief, source_selection)
    return brief


def validate_editorial_brief(
    brief: EditorialBrief,
    source_selection: SourceSelection,
) -> None:
    """Require exact source identity/scope agreement; never widen by topic similarity."""
    if not isinstance(brief, EditorialBrief) or not isinstance(source_selection, SourceSelection):
        raise TypeError("validated EditorialBrief and SourceSelection are required")
    if brief.source_selection_id != source_selection.selection_id:
        raise ValueError("EditorialBrief references a different SourceSelection")
    if brief.source_dialogue_ids != source_selection.dialogue_ids:
        raise ValueError("EditorialBrief source Dialogue scope differs from the explicit selection")
    if brief.inference_policy != "DISABLED":
        raise ValueError("inference must remain disabled in the initial 3E baseline")
    if brief.length_policy_id != LENGTH_POLICY_ID or brief.length_policy_version != LENGTH_POLICY_VERSION:
        raise ValueError("EditorialBrief must pin Short Article Length Policy v1.0")
