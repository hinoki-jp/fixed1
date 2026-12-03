"""Validation primitives for the source-neutral linguistic research contracts."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any


def require_non_empty_string(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def require_optional_string(value: Any, field: str) -> None:
    if value is not None:
        require_non_empty_string(value, field)


def require_positive_int(value: Any, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field} must be a positive integer")


def require_sha256(value: Any, field: str) -> None:
    if (not isinstance(value, str) or len(value) != 64
            or any(char not in "0123456789abcdef" for char in value)):
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")


def canonical_json_object(value: Any, field: str = "JSON object") -> str:
    """Serialize a JSON object deterministically for immutable model storage."""
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a JSON object")
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain JSON-compatible values") from exc


def require_canonical_json_object(value: Any, field: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a canonical JSON object string")
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{field} must contain valid JSON") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{field} must encode a JSON object")
    if canonical_json_object(parsed, field) != value:
        raise ValueError(f"{field} must use canonical JSON serialization")


def require_tuple(value: Any, field: str) -> None:
    if not isinstance(value, tuple):
        raise ValueError(f"{field} must be an immutable tuple")


def require_string_tuple(
    value: Any, field: str, *, allow_empty: bool = True, unique: bool = False
) -> None:
    require_tuple(value, field)
    if not allow_empty and not value:
        raise ValueError(f"{field} must not be empty")
    for item in value:
        require_non_empty_string(item, f"{field} item")
    if unique and len(value) != len(set(value)):
        raise ValueError(f"{field} items must be unique")


def require_timezone_aware_iso8601(value: Any, field: str) -> None:
    require_non_empty_string(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone")


def require_ordered_timestamps(started_at: str, completed_at: str | None) -> None:
    if completed_at is None:
        return
    require_timezone_aware_iso8601(completed_at, "completed_at")
    start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    end = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))
    if end < start:
        raise ValueError("completed_at cannot precede started_at")


def require_enum_string(value: Any, allowed: set[str] | frozenset[str], field: str) -> None:
    require_non_empty_string(value, field)
    if value not in allowed:
        raise ValueError(f"unsupported {field}: {value}")


def require_distinct_refs(values: tuple[Any, ...], field: str, key) -> None:
    require_tuple(values, field)
    keys = [key(item) for item in values]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{field} must not contain duplicate references")


def verify_sha256_text(text: str, digest: str, field: str = "content_sha256") -> None:
    require_sha256(digest, field)
    actual = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if actual != digest:
        raise ValueError(f"{field} does not match the UTF-8 content hash")


def validate_research_graph(
    request: Any,
    analysis_runs: tuple[Any, ...],
    findings: tuple[Any, ...],
    evidence_references: tuple[Any, ...],
    finding_relations: tuple[Any, ...] = (),
) -> None:
    """Validate exact cross-object references without coupling models to storage."""
    from .models import (
        EvidenceReference, FindingRelation, LinguisticAnalysisRun,
        LinguisticFinding, LinguisticResearchRequest, ResearchRequestRef,
    )

    if not isinstance(request, LinguisticResearchRequest):
        raise ValueError("request must be a LinguisticResearchRequest")
    for values, field in (
        (analysis_runs, "analysis_runs"),
        (findings, "findings"),
        (evidence_references, "evidence_references"),
        (finding_relations, "finding_relations"),
    ):
        require_tuple(values, field)
    if any(not isinstance(item, LinguisticAnalysisRun) for item in analysis_runs):
        raise ValueError("analysis_runs contains an invalid model")
    if any(not isinstance(item, LinguisticFinding) for item in findings):
        raise ValueError("findings contains an invalid model")
    if any(not isinstance(item, EvidenceReference) for item in evidence_references):
        raise ValueError("evidence_references contains an invalid model")
    if any(not isinstance(item, FindingRelation) for item in finding_relations):
        raise ValueError("finding_relations contains an invalid model")

    evidence_by_key = {}
    for item in evidence_references:
        key = (item.evidence_ref_id, item.revision)
        if key in evidence_by_key:
            raise ValueError("duplicate Evidence Reference identity and revision")
        evidence_by_key[key] = item

    request_input_ref_set = set(request.input_evidence_refs)
    for ref in request.input_evidence_refs:
        evidence = evidence_by_key.get((ref.evidence_ref_id, ref.revision))
        if evidence is None or evidence.content_sha256 != ref.content_sha256:
            raise ValueError("Request references missing or changed Evidence")

    run_by_key = {}
    for item in analysis_runs:
        key = (item.run_id, item.revision)
        if key in run_by_key:
            raise ValueError("duplicate Analysis Run identity and revision")
        run_by_key[key] = item
        if item.request_ref != ResearchRequestRef(request.request_id, request.revision):
            raise ValueError("Analysis Run references a different Request revision")
        for ref in item.input_evidence_refs:
            evidence = evidence_by_key.get((ref.evidence_ref_id, ref.revision))
            if evidence is None or evidence.content_sha256 != ref.content_sha256:
                raise ValueError("Analysis Run references missing or changed Evidence")
            if request.input_evidence_refs and ref not in request_input_ref_set:
                raise ValueError("Analysis Run uses Evidence outside the Request input scope")

    finding_by_key = {}
    for item in findings:
        key = (item.finding_id, item.revision)
        if key in finding_by_key:
            raise ValueError("duplicate Finding identity and revision")
        finding_by_key[key] = item
        if item.request_ref != ResearchRequestRef(request.request_id, request.revision):
            raise ValueError("Finding references a different Request revision")
        linked_runs = []
        for ref in item.analysis_run_refs:
            run = run_by_key.get((ref.run_id, ref.revision))
            if run is None:
                raise ValueError("Finding references a missing Analysis Run revision")
            if run.request_ref != item.request_ref:
                raise ValueError("Finding and Analysis Run belong to different Requests")
            if run.status == "FAILED":
                raise ValueError("Finding cannot rely on a failed Analysis Run")
            linked_runs.append(run)
        used_evidence = {
            (ref.evidence_ref_id, ref.revision, ref.content_sha256)
            for run in linked_runs for ref in run.input_evidence_refs
        }
        for relation in item.evidence_relations:
            ref = relation.evidence_ref
            evidence = evidence_by_key.get((ref.evidence_ref_id, ref.revision))
            if evidence is None or evidence.content_sha256 != ref.content_sha256:
                raise ValueError("Finding relation references missing or changed Evidence")
            if (ref.evidence_ref_id, ref.revision, ref.content_sha256) not in used_evidence:
                raise ValueError("Finding Evidence must be present in a linked Analysis Run")
        counterexample_keys = {
            (relation.evidence_ref.evidence_ref_id, relation.evidence_ref.revision)
            for relation in item.evidence_relations
            if relation.relation_type in {"COUNTEREXAMPLE", "REFUTES"}
        }
        if any(
            (ref.evidence_ref_id, ref.revision) not in counterexample_keys
            for ref in item.counterexample_refs
        ):
            raise ValueError("counterexample_refs require COUNTEREXAMPLE or REFUTES relations")

    for relation in finding_relations:
        source = (relation.source_finding_ref.finding_id, relation.source_finding_ref.revision)
        target = (relation.target_finding_ref.finding_id, relation.target_finding_ref.revision)
        if source not in finding_by_key or target not in finding_by_key:
            raise ValueError("FindingRelation references a missing Finding revision")
