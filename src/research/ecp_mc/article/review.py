"""Structural/research-scope review gate; never performs or claims linguistic approval."""

from __future__ import annotations

import hashlib
import json

from ..grapheme_segmenter import segment_graphemes
from .models import (
    ArticleReviewReport, EditorialBrief, PropositionValidationReport,
    ShortArticle, SourceSelection, TraceabilityAuditReport, TransformationRecord,
)


def review_article_candidate(
    article: ShortArticle,
    selection: SourceSelection,
    brief: EditorialBrief,
    proposition_report: PropositionValidationReport,
    traceability_report: TraceabilityAuditReport,
    transformations: tuple[TransformationRecord, ...],
) -> ArticleReviewReport:
    issues: list[str] = []
    if article.source_selection_id != selection.selection_id or article.source_revision != selection.source_revision:
        issues.append("Article source selection/revision differs from SourceSelection")
    if article.brief_id != brief.brief_id or article.brief_revision != brief.revision:
        issues.append("Article Editorial Brief revision differs")
    if article.title != brief.topic:
        issues.append("Article title differs from the explicit Editorial Brief topic")
    if len(segment_graphemes(article.body)) != article.measured_grapheme_clusters:
        issues.append("Article EGC measurement differs from its exact body")
    if (article.length_policy_id, article.length_policy_version) != (
        "ECP-MC-SHORT-ARTICLE-LENGTH", "1.0"
    ):
        issues.append("Article does not pin Short Article Length Policy v1.0")
    if article.length_status != "PASS" or article.measured_grapheme_clusters > 400:
        issues.append("Article does not pass the 400 Unicode EGC length gate")
    if article.article_status != "REVIEW_REQUIRED":
        issues.append("Article status must remain REVIEW_REQUIRED")
    if article.fixture_origin != selection.fixture_origin or article.fixture_creator_agent != selection.fixture_creator_agent:
        issues.append("Article fixture origin/creator provenance differs")
    if article.original_references_status != selection.original_references_status:
        issues.append("Article original-reference disclosure differs")
    if article.eligibility_status != selection.eligibility_status or article.usage_scope != selection.usage_scope:
        issues.append("Article exceeds or changes the Project Owner-approved source scope")
    if article.fixture_review_status != selection.fixture_review_status:
        issues.append("Article source-approval/review status differs from SourceSelection")
    if selection.fixture_origin == "EXTERNAL_CORPUS":
        source_snapshot = json.loads(selection.source_snapshot_json)
        article_provenance = json.loads(article.provenance_json)
        if article_provenance.get("source_corpus") != source_snapshot.get("source_corpus"):
            issues.append("Article does not preserve the approved MRMP corpus/license attribution")
        if article_provenance.get("source_approval") != source_snapshot.get("project_scope_amendment"):
            issues.append("Article does not preserve the Project Owner MRMP source-approval provenance")
        if article_provenance.get("source_metadata_records") != source_snapshot.get("speaker_relationship_records"):
            issues.append("Article does not preserve the pinned MRMP speaker-relationship source metadata")
    if article.human_review_status != "NOT_PERFORMED":
        issues.append("Article Human Review status was promoted")
    if article.linguistic_dimensions != selection.linguistic_dimensions:
        issues.append("Article linguistic dimensions differ from the Unverified source baseline")
    if brief.target_language != "ja" or brief.inference_policy != "DISABLED":
        issues.append("Editorial Brief language/inference policy is outside the approved baseline")
    if (brief.length_policy_id, brief.length_policy_version) != (
        "ECP-MC-SHORT-ARTICLE-LENGTH", "1.0"
    ):
        issues.append("Editorial Brief does not pin Short Article Length Policy v1.0")
    if "HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE" not in brief.review_requirements:
        issues.append("Editorial Brief omits mandatory Human Review")
    if "LINGUISTIC_REVIEW_REQUIRED" not in brief.review_requirements:
        issues.append("Editorial Brief omits mandatory linguistic review")
    if not proposition_report.valid or proposition_report.claim_graph_id != article.claim_graph_id:
        issues.append("O-08 proposition validation is missing, invalid or mismatched")
    if not traceability_report.valid or traceability_report.article_id != article.article_id:
        issues.append("Traceability Audit is missing, invalid or mismatched")
    if not transformations:
        issues.append("Article has no TransformationRecords")
    for record in transformations:
        if not record.deterministic or record.inference_used:
            issues.append(f"{record.transformation_id}: nondeterministic/inferred transformation is prohibited")
        if record.editorial_status != "NEEDS_REVIEW":
            issues.append(f"{record.transformation_id}: Transformation review status was promoted")
    if article.cross_dialogue_synthesis or article.context_bridge_refs:
        issues.append("Cross-Dialogue synthesis/Context Bridge is not approved for this fixture")

    issues_tuple = tuple(sorted(set(issues)))
    required_reviews = tuple(
        item for item in brief.review_requirements
        if item in {"HUMAN_REVIEW_REQUIRED_BEFORE_RELEASE", "LINGUISTIC_REVIEW_REQUIRED"}
    )
    review_id = "3e-review-" + hashlib.sha256(
        (article.article_id + "\0" + brief.brief_id + "\0" + brief.revision +
         "\0" + "\0".join(issues_tuple)).encode("utf-8")
    ).hexdigest()[:20]
    return ArticleReviewReport(
        review_id=review_id,
        article_id=article.article_id,
        structural_status="PASS" if not issues_tuple else "BLOCKED",
        editorial_status="REVIEW_REQUIRED",
        human_review_status="NOT_PERFORMED",
        required_reviews=required_reviews,
        linguistic_dimensions=article.linguistic_dimensions,
        issues=issues_tuple,
    )
