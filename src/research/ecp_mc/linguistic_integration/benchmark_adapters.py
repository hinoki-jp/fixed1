"""E3B pinned adapters for Japanese Grammar and Meaning benchmarks.

The adapters are deterministic local-file readers. They never download data,
score linguistic quality, promote source labels to project approval, or mutate
the E1/E2 contracts. Raw benchmark files remain outside this repository.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..linguistic_evaluation import (
    BenchmarkRef,
    ComponentEvidence,
    DimensionEligibility,
    DimensionInputProfile,
    EvaluationSubject,
    EvidenceRef,
    assess_dimension_eligibility,
    canonical_json_object,
)
from ..linguistic_research import EvidenceReference
from ..linguistic_research.validation import canonical_json_object as research_canonical_json_object


CC_BY_SA_4 = "CC BY-SA 4.0"
CC_BY_4 = "CC BY 4.0"
CC_BY_SA_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
CC_BY_URL = "https://creativecommons.org/licenses/by/4.0/"
INTERNAL_RESEARCH_ONLY = "INTERNAL_RESEARCH_ONLY"


@dataclass(frozen=True, slots=True)
class LicenseLayer:
    asset: str
    repository: str
    revision: str
    identifier: str
    url: str

    def as_dict(self) -> dict[str, str]:
        return {
            "asset": self.asset,
            "repository": self.repository,
            "revision": self.revision,
            "identifier": self.identifier,
            "url": self.url,
        }


@dataclass(frozen=True, slots=True)
class DocumentationRef:
    repository: str
    revision: str
    path: str
    git_blob_sha1: str


@dataclass(frozen=True, slots=True)
class BenchmarkFileSpec:
    benchmark_id: str
    version: str
    split: str
    dimension_id: str
    task_id: str
    repository: str
    source_revision: str
    source_path: str
    expected_git_blob_sha1: str
    license_layers: tuple[LicenseLayer, ...]
    documentation_refs: tuple[DocumentationRef, ...]
    rights_notes: tuple[str, ...] = ()
    source_tag: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "benchmark_id", "version", "split", "dimension_id", "task_id",
            "repository", "source_revision", "source_path",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if len(self.expected_git_blob_sha1) != 40 or any(
            ch not in "0123456789abcdef" for ch in self.expected_git_blob_sha1
        ):
            raise ValueError("expected_git_blob_sha1 must be a lowercase Git SHA-1")
        if not self.license_layers:
            raise ValueError("license_layers must preserve at least one rights layer")
        if self.dimension_id not in {"grammar", "meaning"}:
            raise ValueError("E3B benchmark adapters support Grammar or Meaning only")
        if self.source_tag is not None and not self.source_tag.strip():
            raise ValueError("source_tag must be non-empty when supplied")


@dataclass(frozen=True, slots=True)
class BenchmarkSample:
    sample_id: str
    target_unit: str
    evidence_references: tuple[EvidenceReference, ...]
    subject: EvaluationSubject
    eligibility: DimensionEligibility
    annotations_json: str
    supporting_evidence_references: tuple[EvidenceReference, ...] = ()


@dataclass(frozen=True, slots=True)
class BenchmarkImportResult:
    benchmark_ref: BenchmarkRef
    dimension_id: str
    samples: tuple[BenchmarkSample, ...]
    task_specification: EvidenceReference | None = None

    @property
    def sample_count(self) -> int:
        return len(self.samples)


JCOLA_REVISION = "736d9eef3af04bb17e4cf59adf01325973234ff9"
JBLIMP_REVISION = "87ea6d2c1b67e5305789f4815f3a06bd1ec37aa2"
JGLUE_REVISION = "c96c6af54200a404f31a3a4cd0b289786aa78809"
JGLUE_TAG_OBJECT = "b1dee90dfe95f970438c269f0e073c802e458c86"
YJ_CAPTIONS_REVISION = "2f2d6de87ce90b7ff1fd318efef17b1ce0e127db"

_JCOLA_DOCS = (
    DocumentationRef(
        "osekilab/JCoLA", JCOLA_REVISION, "README.md",
        "baa146dfd317e08b9ae629a7cf384f8dff798143",
    ),
    DocumentationRef(
        "osekilab/JCoLA", JCOLA_REVISION, "LICENSE",
        "cc3e2459dc5c46f1936b6e3b54137099063818e0",
    ),
)
_JBLIMP_DOCS = (
    DocumentationRef(
        "osekilab/JBLiMP", JBLIMP_REVISION, "README.md",
        "f506233843ab7ba967a55db976fd994529d2312e",
    ),
    DocumentationRef(
        "osekilab/JBLiMP", JBLIMP_REVISION, "LICENSE",
        "cc3e2459dc5c46f1936b6e3b54137099063818e0",
    ),
)
_JGLUE_DOCS = (
    DocumentationRef(
        "yahoojapan/JGLUE", JGLUE_REVISION, "README.md",
        "91ae312ed5f41ffc4052689c490a591858ca391d",
    ),
    DocumentationRef(
        "yahoojapan/JGLUE", JGLUE_REVISION, "LICENSE",
        "a73481c4be14b761eddf04cb18317cbc63416dc6",
    ),
    DocumentationRef(
        "yahoojapan/YJCaptions", YJ_CAPTIONS_REVISION, "README.md",
        "f7ec80944ef6df101747a4f41ebb804eb4ebac6f",
    ),
)

_JCOLA_LICENSES = (
    LicenseLayer(
        "JCoLA dataset repository", "osekilab/JCoLA", JCOLA_REVISION,
        CC_BY_SA_4, CC_BY_SA_URL,
    ),
)
_JCOLA_RIGHTS_NOTES = (
    "The dataset repository declares CC BY-SA 4.0.",
    "Sentence-level source bibliographies must be preserved; the repository license is not a substitute for item-level source analysis.",
    "The JCoLA publication has a separate publication license; do not conflate paper rights with dataset repository rights.",
)
_JBLIMP_LICENSES = (
    LicenseLayer(
        "JBLiMP validated dataset", "osekilab/JBLiMP", JBLIMP_REVISION,
        CC_BY_SA_4, CC_BY_SA_URL,
    ),
)
_JGLUE_LICENSES = (
    LicenseLayer(
        "JGLUE task data and annotations", "yahoojapan/JGLUE", JGLUE_REVISION,
        CC_BY_SA_4, CC_BY_SA_URL,
    ),
    LicenseLayer(
        "Underlying Japanese captions", "yahoojapan/YJCaptions",
        YJ_CAPTIONS_REVISION, CC_BY_4, CC_BY_URL,
    ),
)

JCOLA_FILE_SPECS: dict[str, BenchmarkFileSpec] = {
    "in_domain_train-v1.0": BenchmarkFileSpec(
        "JCoLA", "v1.0", "in_domain_train-v1.0", "grammar",
        "linguistic_acceptability", "osekilab/JCoLA", JCOLA_REVISION,
        "data/jcola-v1.0/in_domain_train-v1.0.json",
        "730a0b62390f3f2834df29cfbdb8e70fbe8de578",
        _JCOLA_LICENSES, _JCOLA_DOCS, _JCOLA_RIGHTS_NOTES,
    ),
    "in_domain_valid-v1.0": BenchmarkFileSpec(
        "JCoLA", "v1.0", "in_domain_valid-v1.0", "grammar",
        "linguistic_acceptability", "osekilab/JCoLA", JCOLA_REVISION,
        "data/jcola-v1.0/in_domain_valid-v1.0.json",
        "0dd6b07c3a5896e6de62b1447d74c41b5a2b9312",
        _JCOLA_LICENSES, _JCOLA_DOCS, _JCOLA_RIGHTS_NOTES,
    ),
    "out_of_domain_valid-v1.0": BenchmarkFileSpec(
        "JCoLA", "v1.0", "out_of_domain_valid-v1.0", "grammar",
        "linguistic_acceptability", "osekilab/JCoLA", JCOLA_REVISION,
        "data/jcola-v1.0/out_of_domain_valid-v1.0.json",
        "fa0f9a31f049f9c80ec8b24c437da6c1b16756cd",
        _JCOLA_LICENSES, _JCOLA_DOCS, _JCOLA_RIGHTS_NOTES,
    ),
    "out_of_domain_valid_annotated-v1.0": BenchmarkFileSpec(
        "JCoLA", "v1.0", "out_of_domain_valid_annotated-v1.0", "grammar",
        "linguistic_acceptability", "osekilab/JCoLA", JCOLA_REVISION,
        "data/jcola-v1.0/out_of_domain_valid_annotated-v1.0.json",
        "47c993b9e844d11132b9827d354b6393d0b91725",
        _JCOLA_LICENSES, _JCOLA_DOCS, _JCOLA_RIGHTS_NOTES + ("This is an annotated view of the out-of-domain validation records, not an independent split; do not double-count it with out_of_domain_valid-v1.0.",),
    ),
}

JBLIMP_FILE_SPEC = BenchmarkFileSpec(
    "JBLiMP", "validated-331-pairs", "validated", "grammar",
    "minimal_pair_acceptability", "osekilab/JBLiMP", JBLIMP_REVISION,
    "data/validated/validated_minimal_pairs.jsonl",
    "200aab6b1a013fb98def4c7bfcfc978b26a7797a",
    _JBLIMP_LICENSES, _JBLIMP_DOCS,
    (
        "The validated release contains 331 pairs; the raw collection contains 367 pairs and is not imported by this adapter.",
        "The authors report filtering pairs whose labels disagreed with the majority vote in their acceptability-judgment experiment.",
        "The source good/bad labels remain benchmark annotations and are not project Human Review or universal grammaticality guarantees.",
    ),
)

JGLUE_FILE_SPECS: dict[tuple[str, str], BenchmarkFileSpec] = {
    ("JSTS", "train"): BenchmarkFileSpec(
        "JGLUE-JSTS", "v1.2.0", "train", "meaning",
        "semantic_textual_similarity", "yahoojapan/JGLUE", JGLUE_REVISION,
        "datasets/jsts-v1.2/train-v1.2.json",
        "642d6e1b4de4d4429a651decc4d3b7c2eb09b34f",
        _JGLUE_LICENSES, _JGLUE_DOCS,
        (
            "The JGLUE v1.2.0 tag resolves to the pinned commit recorded here; the tag object is unsigned.",
            "The JGLUE README states that JSTS sentences are extracted from YJ Captions.",
            "Only train and valid files are present in the inspected v1.2.0 dataset paths; no test file is imported.",
        ),
        "v1.2.0",
    ),
    ("JSTS", "valid"): BenchmarkFileSpec(
        "JGLUE-JSTS", "v1.2.0", "valid", "meaning",
        "semantic_textual_similarity", "yahoojapan/JGLUE", JGLUE_REVISION,
        "datasets/jsts-v1.2/valid-v1.2.json",
        "8374a83973edc34788ecf0b3d52ae73048f518fe",
        _JGLUE_LICENSES, _JGLUE_DOCS,
        ("Only the official validation file is imported; no test file is inferred.",),
        "v1.2.0",
    ),
    ("JNLI", "train"): BenchmarkFileSpec(
        "JGLUE-JNLI", "v1.2.0", "train", "meaning",
        "natural_language_inference", "yahoojapan/JGLUE", JGLUE_REVISION,
        "datasets/jnli-v1.2/train-v1.2.json",
        "14d9948a80dc585cfd53eb358594b0722b937802",
        _JGLUE_LICENSES, _JGLUE_DOCS,
        (
            "The JGLUE README defines sentence1 as premise and sentence2 as hypothesis.",
            "The JGLUE README states that JNLI sentences are extracted from YJ Captions.",
            "Only train and valid files are imported; no test file is inferred.",
        ),
        "v1.2.0",
    ),
    ("JNLI", "valid"): BenchmarkFileSpec(
        "JGLUE-JNLI", "v1.2.0", "valid", "meaning",
        "natural_language_inference", "yahoojapan/JGLUE", JGLUE_REVISION,
        "datasets/jnli-v1.2/valid-v1.2.json",
        "bd1cf766540d75fb189a87a9a7c8e1a31e1565e0",
        _JGLUE_LICENSES, _JGLUE_DOCS,
        ("Only the official validation file is imported; no test file is inferred.",),
        "v1.2.0",
    ),
}


def git_blob_sha1(content: str) -> str:
    """Return the Git blob SHA-1 for exact UTF-8 file bytes."""
    raw = content.encode("utf-8")
    framed = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    return hashlib.sha1(framed).hexdigest()


def sha256_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def parse_jsonl(content: str) -> tuple[tuple[int, str, dict[str, Any]], ...]:
    """Parse JSON Lines without losing source line numbers or raw row strings."""
    if not isinstance(content, str) or not content:
        raise ValueError("benchmark file content must be non-empty UTF-8 text")
    rows: list[tuple[int, str, dict[str, Any]]] = []
    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            row = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON on line {line_number}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"JSONL line {line_number} must contain an object")
        rows.append((line_number, raw_line, row))
    if not rows:
        raise ValueError("benchmark JSONL contains no records")
    return tuple(rows)


def _verify_pinned_content(spec: BenchmarkFileSpec, content: str) -> None:
    actual = git_blob_sha1(content)
    if actual != spec.expected_git_blob_sha1:
        raise ValueError(
            f"{spec.benchmark_id}/{spec.split} source file does not match pinned Git blob: "
            f"expected {spec.expected_git_blob_sha1}, got {actual}"
        )


def _build_benchmark_ref(spec: BenchmarkFileSpec, content: str) -> BenchmarkRef:
    provenance = {
        "source_repository": spec.repository,
        "source_revision": f"git:{spec.source_revision}",
        "source_tag": spec.source_tag,
        "source_path": spec.source_path,
        "source_file_git_blob_sha1": spec.expected_git_blob_sha1,
        "source_locator": (
            f"https://github.com/{spec.repository}/blob/{spec.source_revision}/{spec.source_path}"
        ),
        "documentation_refs": [
            {
                "repository": item.repository,
                "revision": item.revision,
                "path": item.path,
                "git_blob_sha1": item.git_blob_sha1,
            }
            for item in spec.documentation_refs
        ],
        "license_layers": [item.as_dict() for item in spec.license_layers],
        "rights_notes": list(spec.rights_notes),
        "usage_scope": INTERNAL_RESEARCH_ONLY,
        "test_split_policy": "IMPORT_ONLY_EXACT_FILES_LISTED_IN_THE_PINNED_MANIFEST",
    }
    rights_basis = "; ".join(
        f"{item.asset}: {item.identifier}" for item in spec.license_layers
    )
    return BenchmarkRef(
        benchmark_id=spec.benchmark_id,
        version=spec.version,
        revision=spec.source_revision,
        split=spec.split,
        content_sha256=sha256_text(content),
        source_locator=(
            f"https://github.com/{spec.repository}/blob/{spec.source_revision}/{spec.source_path}"
        ),
        rights_basis=rights_basis,
        provenance_json=canonical_json_object(provenance),
    )


def _build_task_specification_reference(spec: BenchmarkFileSpec) -> EvidenceReference:
    """Create an explicitly derived task-summary reference tied to the pinned README."""
    descriptions = {
        "semantic_textual_similarity": (
            "Derived task summary: compare the semantic similarity of two Japanese sentences."
        ),
        "natural_language_inference": (
            "Derived task summary: classify the inference relation from a Japanese premise to a hypothesis."
        ),
    }
    summary = descriptions.get(spec.task_id)
    if summary is None:
        raise ValueError(f"no task specification summary for {spec.task_id}")
    readme = next(
        (
            item for item in spec.documentation_refs
            if item.repository == spec.repository and item.path == "README.md"
        ),
        None,
    )
    if readme is None:
        raise ValueError("a pinned source README is required for task specification evidence")
    locator = {
        "repository": readme.repository,
        "revision": readme.revision,
        "path": readme.path,
        "git_blob_sha1": readme.git_blob_sha1,
        "summary_is_verbatim_quote": False,
    }
    provenance = {
        "benchmark_id": spec.benchmark_id,
        "task_id": spec.task_id,
        "source_document": locator,
        "derivation": "Adapter-maintained concise task summary based on the pinned README",
        "summary_is_verbatim_quote": False,
        "usage_scope": INTERNAL_RESEARCH_ONLY,
        "project_review_status": "NOT_REVIEWED",
    }
    return EvidenceReference(
        evidence_ref_id=f"E3B:{spec.benchmark_id}:{spec.split}:TASK_SPEC",
        revision=1,
        source_id=f"{spec.benchmark_id}:TASK_SPEC",
        source_type="BENCHMARK_DOCUMENTATION",
        source_revision=f"git:{readme.revision}",
        evidence_kind="BENCHMARK_TASK_SPECIFICATION_SUMMARY",
        locator_scheme="GITHUB_README_DERIVED_SUMMARY",
        locator_json=research_canonical_json_object(locator),
        content_sha256=sha256_text(summary),
        provenance_json=research_canonical_json_object(provenance),
        excerpt_text=summary,
        language="en",
        media_type="text/plain",
        rights_basis=next(
            item.identifier for item in spec.license_layers
            if item.repository == spec.repository
        ),
        usage_scope=INTERNAL_RESEARCH_ONLY,
        extensions_json=research_canonical_json_object({
            "task_id": spec.task_id,
            "derived_summary": True,
            "not_verbatim_quote": True,
            "source_document_blob_sha1": readme.git_blob_sha1,
            "project_review_status": "NOT_REVIEWED",
        }),
    )


def _build_evidence_reference(
    *,
    spec: BenchmarkFileSpec,
    sample_id: str,
    side: str,
    excerpt_text: str,
    line_number: int,
    raw_line: str,
    source_record: dict[str, Any],
    annotation: dict[str, Any],
    evidence_kind: str,
) -> EvidenceReference:
    if not isinstance(excerpt_text, str) or not excerpt_text.strip():
        raise ValueError(f"{spec.benchmark_id} {sample_id} {side} text must be non-empty")
    row_sha256 = sha256_text(raw_line)
    evidence_id = f"{spec.benchmark_id}:{spec.split}:{sample_id}:{side}"
    locator = {
        "repository_path": spec.source_path,
        "line_number": line_number,
        "sample_id": sample_id,
        "field": side,
        "source_file_git_blob_sha1": spec.expected_git_blob_sha1,
    }
    provenance = {
        "benchmark_id": spec.benchmark_id,
        "benchmark_version": spec.version,
        "split": spec.split,
        "source_repository": spec.repository,
        "source_revision": f"git:{spec.source_revision}",
        "source_file_path": spec.source_path,
        "source_file_git_blob_sha1": spec.expected_git_blob_sha1,
        "source_row_number": line_number,
        "source_row_sha256": row_sha256,
        "source_locator": locator,
        "license_layers": [item.as_dict() for item in spec.license_layers],
        "rights_notes": list(spec.rights_notes),
        "usage_scope": INTERNAL_RESEARCH_ONLY,
        "project_review_status": "NOT_REVIEWED",
    }
    extensions = {
        "benchmark_id": spec.benchmark_id,
        "task_id": spec.task_id,
        "split": spec.split,
        "sample_id": sample_id,
        "side": side,
        "source_annotation": annotation,
        "source_record": source_record,
        "source_record_sha256": row_sha256,
        "project_review_status": "NOT_REVIEWED",
        "human_review_claimed_by_project": False,
    }
    rights_basis = "; ".join(
        f"{item.asset}: {item.identifier}" for item in spec.license_layers
    )
    return EvidenceReference(
        evidence_ref_id=evidence_id,
        revision=1,
        source_id=f"{spec.benchmark_id}:{spec.split}:{sample_id}",
        source_type="BENCHMARK_DATASET",
        source_revision=f"git:{spec.source_revision}",
        evidence_kind=evidence_kind,
        locator_scheme="GITHUB_JSONL_LINE_FIELD",
        locator_json=research_canonical_json_object(locator),
        content_sha256=sha256_text(excerpt_text),
        provenance_json=research_canonical_json_object(provenance),
        excerpt_text=excerpt_text,
        language="ja",
        media_type="text/plain",
        rights_basis=rights_basis,
        usage_scope=INTERNAL_RESEARCH_ONLY,
        extensions_json=research_canonical_json_object(extensions),
    )


def _build_sample(
    *,
    spec: BenchmarkFileSpec,
    sample_id: str,
    target_unit: str,
    evidence_references: tuple[EvidenceReference, ...],
    annotations: dict[str, Any],
    task_specification: EvidenceReference | None = None,
) -> BenchmarkSample:
    if not evidence_references:
        raise ValueError("a benchmark sample must contain evidence")
    e1_refs = tuple(
        EvidenceRef(item.evidence_ref_id, item.revision, item.content_sha256)
        for item in evidence_references
    )
    subject_id = f"E3B:{spec.benchmark_id}:{spec.split}:{sample_id}"
    subject = EvaluationSubject(
        subject_id=subject_id,
        revision=1,
        language="ja",
        target_unit=target_unit,
        target_evidence_refs=e1_refs,
        context_evidence_refs=(),
        scope_json=canonical_json_object({
            "benchmark_id": spec.benchmark_id,
            "benchmark_version": spec.version,
            "split": spec.split,
            "sample_id": sample_id,
            "task_id": spec.task_id,
            "source_annotations": annotations,
            "usage_scope": INTERNAL_RESEARCH_ONLY,
        }),
    )
    components = [
        ComponentEvidence("target_text", e1_refs),
        ComponentEvidence("language", e1_refs),
    ]
    supporting_refs: tuple[EvidenceReference, ...] = ()
    if spec.dimension_id == "meaning":
        if task_specification is None:
            raise ValueError("Meaning benchmark samples require pinned task specification evidence")
        task_ref = EvidenceRef(
            task_specification.evidence_ref_id,
            task_specification.revision,
            task_specification.content_sha256,
        )
        components.extend((
            ComponentEvidence("semantic_task", (task_ref,)),
            ComponentEvidence("comparison_proposition_or_representation", e1_refs),
        ))
        supporting_refs = (task_specification,)
    profile = DimensionInputProfile(tuple(components))
    eligibility = assess_dimension_eligibility(
        subject=subject,
        dimension_id=spec.dimension_id,
        profile=profile,
        eligibility_id=f"{subject_id}:ELIGIBILITY",
    )
    return BenchmarkSample(
        sample_id=sample_id,
        target_unit=target_unit,
        evidence_references=evidence_references,
        subject=subject,
        eligibility=eligibility,
        annotations_json=canonical_json_object(annotations),
        supporting_evidence_references=supporting_refs,
    )


def import_jcola_jsonl(content: str, split: str) -> BenchmarkImportResult:
    """Import one exact JCoLA v1.0 JSONL file pinned by repository commit and blob."""
    spec = JCOLA_FILE_SPECS.get(split)
    if spec is None:
        raise ValueError(f"unsupported JCoLA split: {split}")
    _verify_pinned_content(spec, content)
    rows = parse_jsonl(content)
    samples: list[BenchmarkSample] = []
    seen: set[str] = set()
    for line_number, raw_line, row in rows:
        required = {"uid", "source", "label", "diacritic", "sentence", "original"}
        missing = required - set(row)
        if missing:
            raise ValueError(f"JCoLA line {line_number} missing fields: {sorted(missing)}")
        uid = row["uid"]
        if isinstance(uid, bool) or not isinstance(uid, int):
            raise ValueError(f"JCoLA uid on line {line_number} must be an integer")
        sample_id = str(uid)
        if sample_id in seen:
            raise ValueError(f"duplicate JCoLA uid: {sample_id}")
        seen.add(sample_id)
        label = row["label"]
        if isinstance(label, bool) or label not in (0, 1):
            raise ValueError(f"JCoLA label for uid {sample_id} must be 0 or 1")
        if not isinstance(row["source"], str) or not row["source"].strip():
            raise ValueError(f"JCoLA source for uid {sample_id} must be non-empty")
        if not isinstance(row["original"], str) or not row["original"].strip():
            raise ValueError(f"JCoLA original for uid {sample_id} must be non-empty")
        annotations = {
            "label": label,
            "label_meaning": "UNACCEPTABLE" if label == 0 else "ACCEPTABLE",
            "diacritic": row["diacritic"],
            "source": row["source"],
            "original": row["original"],
            "translation": row.get("translation"),
            "gloss": row.get("gloss"),
            "phenomenon_flags": {
                key: value for key, value in row.items()
                if isinstance(value, bool)
            },
            "annotation_origin": "JCoLA source dataset",
        }
        evidence = _build_evidence_reference(
            spec=spec,
            sample_id=sample_id,
            side="sentence",
            excerpt_text=row["sentence"],
            line_number=line_number,
            raw_line=raw_line,
            source_record=row,
            annotation=annotations,
            evidence_kind="ACCEPTABILITY_JUDGMENT_SENTENCE",
        )
        samples.append(_build_sample(
            spec=spec,
            sample_id=sample_id,
            target_unit="sentence",
            evidence_references=(evidence,),
            annotations=annotations,
        ))
    return BenchmarkImportResult(_build_benchmark_ref(spec, content), "grammar", tuple(samples))


def import_jblimp_validated_jsonl(content: str) -> BenchmarkImportResult:
    """Import only JBLiMP's author-validated 331-pair JSONL release."""
    spec = JBLIMP_FILE_SPEC
    _verify_pinned_content(spec, content)
    rows = parse_jsonl(content)
    samples: list[BenchmarkSample] = []
    seen: set[str] = set()
    for line_number, raw_line, row in rows:
        required = {"ID", "good_sentence", "bad_sentence"}
        missing = required - set(row)
        if missing:
            raise ValueError(f"JBLiMP line {line_number} missing fields: {sorted(missing)}")
        pair_id = row["ID"]
        if isinstance(pair_id, bool) or not isinstance(pair_id, int):
            raise ValueError(f"JBLiMP ID on line {line_number} must be an integer")
        sample_id = str(pair_id)
        if sample_id in seen:
            raise ValueError(f"duplicate JBLiMP ID: {sample_id}")
        seen.add(sample_id)
        annotations = {
            "good_bad_source_roles": {"good_sentence": "GOOD", "bad_sentence": "BAD"},
            "type": row.get("type"),
            "phenomenon": row.get("phenomenon"),
            "phenomenon_2": row.get("phenomenon-2"),
            "paradigm": row.get("paradigm"),
            "source_validation_claim": (
                "The dataset README reports that the released 331 pairs were retained "
                "after comparison with majority votes from an acceptability-judgment experiment."
            ),
            "annotation_origin": "JBLiMP validated source dataset",
        }
        good = _build_evidence_reference(
            spec=spec,
            sample_id=sample_id,
            side="good_sentence",
            excerpt_text=row["good_sentence"],
            line_number=line_number,
            raw_line=raw_line,
            source_record=row,
            annotation=annotations,
            evidence_kind="MINIMAL_PAIR_GOOD_MEMBER",
        )
        bad = _build_evidence_reference(
            spec=spec,
            sample_id=sample_id,
            side="bad_sentence",
            excerpt_text=row["bad_sentence"],
            line_number=line_number,
            raw_line=raw_line,
            source_record=row,
            annotation=annotations,
            evidence_kind="MINIMAL_PAIR_BAD_MEMBER",
        )
        samples.append(_build_sample(
            spec=spec,
            sample_id=sample_id,
            target_unit="minimal_pair",
            evidence_references=(good, bad),
            annotations=annotations,
        ))
    return BenchmarkImportResult(_build_benchmark_ref(spec, content), "grammar", tuple(samples))


def import_jglue_jsonl(content: str, task: str, split: str) -> BenchmarkImportResult:
    """Import a pinned JGLUE v1.2.0 JSTS or JNLI train/valid JSONL file."""
    task_key = task.upper()
    spec = JGLUE_FILE_SPECS.get((task_key, split))
    if spec is None:
        raise ValueError(f"unsupported JGLUE task/split: {task}/{split}")
    _verify_pinned_content(spec, content)
    rows = parse_jsonl(content)
    task_specification = _build_task_specification_reference(spec)
    samples: list[BenchmarkSample] = []
    seen: set[str] = set()
    for line_number, raw_line, row in rows:
        required = {"sentence_pair_id", "yjcaptions_id", "sentence1", "sentence2", "label"}
        missing = required - set(row)
        if missing:
            raise ValueError(f"{task_key} line {line_number} missing fields: {sorted(missing)}")
        pair_id = row["sentence_pair_id"]
        if not isinstance(pair_id, str) or not pair_id.strip():
            raise ValueError(f"{task_key} sentence_pair_id on line {line_number} must be non-empty")
        if pair_id in seen:
            raise ValueError(f"duplicate {task_key} sentence_pair_id: {pair_id}")
        seen.add(pair_id)
        yjcaptions_id = row["yjcaptions_id"]
        if not isinstance(yjcaptions_id, str) or not yjcaptions_id.strip():
            raise ValueError(f"{task_key} yjcaptions_id for pair {pair_id} must be non-empty")
        if task_key == "JSTS":
            label = row["label"]
            if isinstance(label, bool) or not isinstance(label, (int, float)):
                raise ValueError(f"JSTS label for pair {pair_id} must be numeric")
            if not math.isfinite(float(label)) or not 0 <= float(label) <= 5:
                raise ValueError(f"JSTS label for pair {pair_id} must be within 0..5")
            annotations = {
                "label": label,
                "label_scale": "0..5",
                "label_meaning": "5 equivalent meaning; 0 completely different meaning",
                "task": "semantic_textual_similarity",
                "yjcaptions_id": yjcaptions_id,
                "annotation_origin": "JGLUE JSTS source dataset",
            }
            kind1, kind2 = "SEMANTIC_SIMILARITY_SENTENCE_1", "SEMANTIC_SIMILARITY_SENTENCE_2"
        else:
            label = row["label"]
            if label not in {"entailment", "contradiction", "neutral"}:
                raise ValueError(f"JNLI label for pair {pair_id} is unsupported: {label!r}")
            annotations = {
                "label": label,
                "sentence1_role": "premise",
                "sentence2_role": "hypothesis",
                "task": "natural_language_inference",
                "yjcaptions_id": yjcaptions_id,
                "annotation_origin": "JGLUE JNLI source dataset",
            }
            kind1, kind2 = "NLI_PREMISE", "NLI_HYPOTHESIS"
        first = _build_evidence_reference(
            spec=spec,
            sample_id=pair_id,
            side="sentence1",
            excerpt_text=row["sentence1"],
            line_number=line_number,
            raw_line=raw_line,
            source_record=row,
            annotation=annotations,
            evidence_kind=kind1,
        )
        second = _build_evidence_reference(
            spec=spec,
            sample_id=pair_id,
            side="sentence2",
            excerpt_text=row["sentence2"],
            line_number=line_number,
            raw_line=raw_line,
            source_record=row,
            annotation=annotations,
            evidence_kind=kind2,
        )
        samples.append(_build_sample(
            spec=spec,
            sample_id=pair_id,
            target_unit="sentence_pair",
            evidence_references=(first, second),
            annotations=annotations,
            task_specification=task_specification,
        ))
    return BenchmarkImportResult(
        _build_benchmark_ref(spec, content),
        "meaning",
        tuple(samples),
        task_specification,
    )


def import_jcola_file(path: str | Path, split: str) -> BenchmarkImportResult:
    return import_jcola_jsonl(Path(path).read_bytes().decode("utf-8"), split)


def import_jblimp_validated_file(path: str | Path) -> BenchmarkImportResult:
    return import_jblimp_validated_jsonl(Path(path).read_bytes().decode("utf-8"))


def import_jglue_file(path: str | Path, task: str, split: str) -> BenchmarkImportResult:
    return import_jglue_jsonl(Path(path).read_bytes().decode("utf-8"), task, split)
