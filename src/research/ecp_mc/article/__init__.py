"""Deterministic, internal Research-only Dialogue-to-Article foundation (ECP-MC-3E)."""

from .article_composer import (
    ArticleCompositionBundle,
    build_article_candidate,
    compose_paragraph,
    compose_section,
    compose_short_article,
)
from .dependency_tracker import (
    ArticleDependencyGraph,
    ArticleStalenessReport,
    SourceRevisionChange,
    build_article_dependency_graph,
    invalidate_article_dependencies,
)
from .editorial_brief import create_editorial_brief, validate_editorial_brief
from .models import (
    ArticleReviewReport,
    EditorialBrief,
    ShortArticle,
    SourceAttribution,
    SourceSelection,
    TraceabilityAuditReport,
)
from .review import review_article_candidate
from .source_selection import load_mrmp_source_selection, load_source_selection
from .traceability import audit_article_traceability

__all__ = [
    "ArticleCompositionBundle",
    "ArticleDependencyGraph",
    "ArticleReviewReport",
    "ArticleStalenessReport",
    "EditorialBrief",
    "ShortArticle",
    "SourceAttribution",
    "SourceRevisionChange",
    "SourceSelection",
    "TraceabilityAuditReport",
    "audit_article_traceability",
    "build_article_candidate",
    "build_article_dependency_graph",
    "compose_paragraph",
    "compose_section",
    "compose_short_article",
    "create_editorial_brief",
    "invalidate_article_dependencies",
    "load_mrmp_source_selection",
    "load_source_selection",
    "review_article_candidate",
    "validate_editorial_brief",
]
