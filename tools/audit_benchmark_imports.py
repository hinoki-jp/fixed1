#!/usr/bin/env python3
"""Audit pinned Japanese benchmark imports without retaining raw corpus files.

The script reads exact local checkouts fetched by CI, verifies source and
documentation Git blob identities, runs E3B adapters, and writes aggregate
metadata only. It does not export sentence text or create linguistic scores.
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from research.ecp_mc.linguistic_integration.benchmark_adapters import (
    JCOLA_FILE_SPECS,
    JBLIMP_FILE_SPEC,
    JGLUE_FILE_SPECS,
    git_blob_sha1,
    import_jblimp_validated_jsonl,
    import_jcola_jsonl,
    import_jglue_jsonl,
)


EXPECTED_COUNTS = {
    "jcola": {
        "in_domain_train-v1.0": 6919,
        "in_domain_valid-v1.0": 865,
        "out_of_domain_valid-v1.0": 685,
        "out_of_domain_valid_annotated-v1.0": 685,
    },
    "jblimp_validated": 331,
    "jglue": {
        ("JSTS", "train"): 12451,
        ("JSTS", "valid"): 1457,
        ("JNLI", "train"): 20073,
        ("JNLI", "valid"): 2434,
    },
}


def require_revision(root: Path, expected: str, repository: str) -> str:
    actual = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != expected:
        raise ValueError(
            f"{repository} checkout revision mismatch: expected {expected}, got {actual}"
        )
    return actual


def verify_documentation_refs(roots: dict[str, Path], specs) -> list[dict[str, str]]:
    verified: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for spec in specs:
        for ref in spec.documentation_refs:
            key = (ref.repository, ref.revision, ref.path, ref.git_blob_sha1)
            if key in verified:
                continue
            root = roots[ref.repository]
            raw = (root / ref.path).read_bytes()
            actual = git_blob_sha1(raw.decode("utf-8"))
            if actual != ref.git_blob_sha1:
                raise ValueError(
                    f"documentation blob mismatch for {ref.repository}/{ref.path}: "
                    f"expected {ref.git_blob_sha1}, got {actual}"
                )
            verified[key] = {
                "repository": ref.repository,
                "revision": ref.revision,
                "path": ref.path,
                "git_blob_sha1": actual,
            }
    return [verified[key] for key in sorted(verified)]


def read_pinned_file(root: Path, relative_path: str) -> str:
    return (root / relative_path).read_bytes().decode("utf-8")


def count_eligibility(result) -> dict[str, int]:
    counts = Counter(item.eligibility.decision for item in result.samples)
    return {
        "ELIGIBLE": counts.get("ELIGIBLE", 0),
        "NOT_ELIGIBLE": counts.get("NOT_ELIGIBLE", 0),
        "OUT_OF_SCOPE": counts.get("OUT_OF_SCOPE", 0),
    }


def count_evidence(result) -> int:
    return sum(len(sample.evidence_references) for sample in result.samples)


def count_supporting_evidence(result) -> int:
    return sum(len(sample.supporting_evidence_references) for sample in result.samples)


def assert_all_project_reviews_unreviewed(results) -> int:
    checked = 0
    for result in results:
        for sample in result.samples:
            for evidence in (
                *sample.evidence_references,
                *sample.supporting_evidence_references,
            ):
                extensions = json.loads(evidence.extensions_json)
                if extensions.get("project_review_status") != "NOT_REVIEWED":
                    raise ValueError(
                        f"project review status was changed for {evidence.evidence_ref_id}"
                    )
                if extensions.get("human_review_claimed_by_project") is True:
                    raise ValueError(
                        f"adapter made a false Human Review claim for {evidence.evidence_ref_id}"
                    )
                checked += 1
    return checked


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jcola-root", required=True, type=Path)
    parser.add_argument("--jblimp-root", required=True, type=Path)
    parser.add_argument("--jglue-root", required=True, type=Path)
    parser.add_argument("--yjcaptions-root", required=True, type=Path)
    parser.add_argument("--output-json", required=True, type=Path)
    parser.add_argument("--output-md", required=True, type=Path)
    parser.add_argument("--output-jsonl", required=True, type=Path)
    args = parser.parse_args()

    roots = {
        "osekilab/JCoLA": args.jcola_root.resolve(),
        "osekilab/JBLiMP": args.jblimp_root.resolve(),
        "yahoojapan/JGLUE": args.jglue_root.resolve(),
        "yahoojapan/YJCaptions": args.yjcaptions_root.resolve(),
    }
    expected_revisions = {
        "osekilab/JCoLA": next(iter(JCOLA_FILE_SPECS.values())).source_revision,
        "osekilab/JBLiMP": JBLIMP_FILE_SPEC.source_revision,
        "yahoojapan/JGLUE": JGLUE_FILE_SPECS[("JSTS", "train")].source_revision,
        "yahoojapan/YJCaptions": next(
            ref.revision
            for ref in JGLUE_FILE_SPECS[("JSTS", "train")].documentation_refs
            if ref.repository == "yahoojapan/YJCaptions"
        ),
    }
    verified_revisions = {
        repository: require_revision(root, expected_revisions[repository], repository)
        for repository, root in roots.items()
    }

    all_specs = (
        *JCOLA_FILE_SPECS.values(),
        JBLIMP_FILE_SPEC,
        *JGLUE_FILE_SPECS.values(),
    )
    verified_docs = verify_documentation_refs(roots, all_specs)
    yj_readme = (roots["yahoojapan/YJCaptions"] / "README.md").read_text(encoding="utf-8")
    if "Creative Commons Attribution 4.0 License" not in yj_readme:
        raise ValueError("YJ Captions README no longer states CC BY 4.0")
    for repository in ("osekilab/JCoLA", "osekilab/JBLiMP", "yahoojapan/JGLUE"):
        license_text = (roots[repository] / "LICENSE").read_text(encoding="utf-8")
        if "Attribution-ShareAlike 4.0 International" not in license_text:
            raise ValueError(f"{repository} LICENSE does not contain the CC BY-SA 4.0 marker")

    jcola_results = {}
    for split, spec in JCOLA_FILE_SPECS.items():
        result = import_jcola_jsonl(read_pinned_file(roots[spec.repository], spec.source_path), split)
        expected = EXPECTED_COUNTS["jcola"][split]
        if result.sample_count != expected:
            raise ValueError(
                f"JCoLA {split} count mismatch: expected {expected}, got {result.sample_count}"
            )
        jcola_results[split] = result

    primary_jcola_splits = (
        "in_domain_train-v1.0",
        "in_domain_valid-v1.0",
        "out_of_domain_valid_annotated-v1.0",
    )
    jcola_primary = [jcola_results[split] for split in primary_jcola_splits]
    jcola_unannotated = jcola_results["out_of_domain_valid-v1.0"]
    jcola_annotated = jcola_results["out_of_domain_valid_annotated-v1.0"]
    unannotated_ids = {item.sample_id for item in jcola_unannotated.samples}
    annotated_ids = {item.sample_id for item in jcola_annotated.samples}
    if unannotated_ids != annotated_ids:
        raise ValueError("JCoLA annotated out-of-domain view does not match its base validation IDs")
    primary_jcola_ids = [
        {item.sample_id for item in result.samples}
        for result in jcola_primary
    ]
    if any(
        primary_jcola_ids[i] & primary_jcola_ids[j]
        for i in range(len(primary_jcola_ids))
        for j in range(i + 1, len(primary_jcola_ids))
    ):
        raise ValueError("JCoLA primary splits contain overlapping sample IDs")

    jblimp_content = read_pinned_file(
        roots[JBLIMP_FILE_SPEC.repository], JBLIMP_FILE_SPEC.source_path
    )
    jblimp_result = import_jblimp_validated_jsonl(jblimp_content)
    if jblimp_result.sample_count != EXPECTED_COUNTS["jblimp_validated"]:
        raise ValueError(
            f"JBLiMP validated count mismatch: expected "
            f"{EXPECTED_COUNTS['jblimp_validated']}, got {jblimp_result.sample_count}"
        )

    jglue_results = {}
    for (task, split), spec in JGLUE_FILE_SPECS.items():
        result = import_jglue_jsonl(
            read_pinned_file(roots[spec.repository], spec.source_path), task, split
        )
        expected = EXPECTED_COUNTS["jglue"][(task, split)]
        if result.sample_count != expected:
            raise ValueError(
                f"JGLUE {task}/{split} count mismatch: expected {expected}, got {result.sample_count}"
            )
        jglue_results[(task, split)] = result

    jcola_primary_samples = [sample for result in jcola_primary for sample in result.samples]
    jcola_label_counts = Counter(
        json.loads(sample.annotations_json)["label"] for sample in jcola_primary_samples
    )
    jcola_phenomena = Counter()
    for sample in jcola_primary_samples:
        jcola_phenomena.update(
            key for key, value in json.loads(sample.annotations_json)["phenomenon_flags"].items()
            if value is True
        )

    jblimp_phenomena = Counter(
        json.loads(sample.annotations_json).get("phenomenon") or "UNSPECIFIED"
        for sample in jblimp_result.samples
    )
    jsts_samples = [
        sample
        for key, result in jglue_results.items()
        if key[0] == "JSTS"
        for sample in result.samples
    ]
    jsts_scores = [
        float(json.loads(sample.annotations_json)["label"])
        for sample in jsts_samples
    ]
    jnli_samples = [
        sample
        for key, result in jglue_results.items()
        if key[0] == "JNLI"
        for sample in result.samples
    ]
    jnli_labels = Counter(
        json.loads(sample.annotations_json)["label"] for sample in jnli_samples
    )

    primary_results = (
        *jcola_primary,
        jblimp_result,
        *jglue_results.values(),
    )
    all_results_for_review_check = (
        *jcola_results.values(),
        jblimp_result,
        *jglue_results.values(),
    )
    review_evidence_checked = assert_all_project_reviews_unreviewed(
        all_results_for_review_check
    )

    primary_sample_count = (
        sum(result.sample_count for result in jcola_primary)
        + jblimp_result.sample_count
        + sum(result.sample_count for result in jglue_results.values())
    )
    primary_evidence_count = (
        sum(count_evidence(result) for result in jcola_primary)
        + count_evidence(jblimp_result)
        + sum(count_evidence(result) for result in jglue_results.values())
    )
    primary_task_specification_citation_count = sum(
        count_supporting_evidence(result)
        for result in jglue_results.values()
    )
    unique_task_specification_ids = {
        result.task_specification.evidence_ref_id
        for result in jglue_results.values()
        if result.task_specification is not None
    }
    eligibility_counts = Counter()
    for result in primary_results:
        eligibility_counts.update(
            item.eligibility.decision for item in result.samples
        )
    if eligibility_counts.get("ELIGIBLE", 0) != primary_sample_count:
        raise ValueError("one or more benchmark samples failed E2 readiness")
    if eligibility_counts.get("NOT_ELIGIBLE", 0) or eligibility_counts.get("OUT_OF_SCOPE", 0):
        raise ValueError("unexpected non-eligible benchmark sample in the pinned adapter audit")

    jcola_test_paths = (
        roots["osekilab/JCoLA"] / "data/jcola-v1.0/in_domain_test-v1.0.json",
        roots["osekilab/JCoLA"] / "data/jcola-v1.0/out_of_domain_test-v1.0.json",
    )
    jglue_test_paths = (
        roots["yahoojapan/JGLUE"] / "datasets/jsts-v1.2/test-v1.2.json",
        roots["yahoojapan/JGLUE"] / "datasets/jnli-v1.2/test-v1.2.json",
    )
    if any(path.exists() for path in (*jcola_test_paths, *jglue_test_paths)):
        raise ValueError("a test split appeared at a pinned revision; update the manifest and review before import")

    def safe_annotation_index(benchmark_id: str, annotations_json: str) -> dict[str, Any]:
        annotations = json.loads(annotations_json)
        if benchmark_id == "JCoLA":
            keys = ("label", "label_meaning", "diacritic", "source", "phenomenon_flags")
        elif benchmark_id == "JBLiMP":
            keys = (
                "good_bad_source_roles", "type", "phenomenon",
                "phenomenon_2", "paradigm", "annotation_origin",
            )
        else:
            keys = (
                "label", "label_scale", "label_meaning", "task",
                "sentence1_role", "sentence2_role", "yjcaptions_id",
                "annotation_origin",
            )
        return {key: annotations[key] for key in keys if key in annotations}

    args.output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.output_jsonl.open("w", encoding="utf-8", newline="\n") as index_file:
        for result in primary_results:
            benchmark = result.benchmark_ref
            benchmark_meta = {
                "benchmark_id": benchmark.benchmark_id,
                "version": benchmark.version,
                "revision": benchmark.revision,
                "split": benchmark.split,
                "content_sha256": benchmark.content_sha256,
                "source_locator": benchmark.source_locator,
                "rights_basis": benchmark.rights_basis,
            }
            for sample in result.samples:
                evidence_items = []
                for evidence in sample.evidence_references:
                    evidence_items.append({
                        "evidence_ref_id": evidence.evidence_ref_id,
                        "revision": evidence.revision,
                        "content_sha256": evidence.content_sha256,
                        "evidence_kind": evidence.evidence_kind,
                        "locator_json": evidence.locator_json,
                        "provenance_json": evidence.provenance_json,
                    })
                supporting_items = []
                for evidence in sample.supporting_evidence_references:
                    supporting_items.append({
                        "evidence_ref_id": evidence.evidence_ref_id,
                        "revision": evidence.revision,
                        "content_sha256": evidence.content_sha256,
                        "evidence_kind": evidence.evidence_kind,
                        "locator_json": evidence.locator_json,
                        "provenance_json": evidence.provenance_json,
                    })
                index_record = {
                    "benchmark": benchmark_meta,
                    "sample_id": sample.sample_id,
                    "dimension_id": result.dimension_id,
                    "target_unit": sample.target_unit,
                    "subject_id": sample.subject.subject_id,
                    "subject_revision": sample.subject.revision,
                    "target_evidence_refs": [
                        {
                            "evidence_id": item.evidence_id,
                            "revision": item.revision,
                            "content_sha256": item.content_sha256,
                        }
                        for item in sample.subject.target_evidence_refs
                    ],
                    "evidence_references": evidence_items,
                    "supporting_evidence_references": supporting_items,
                    "eligibility": {
                        "eligibility_id": sample.eligibility.eligibility_id,
                        "decision": sample.eligibility.decision,
                        "missing_components": list(sample.eligibility.missing_components),
                        "available_components": list(sample.eligibility.available_components),
                        "evidence_refs": [
                            {
                                "evidence_id": item.evidence_id,
                                "revision": item.revision,
                                "content_sha256": item.content_sha256,
                            }
                            for item in sample.eligibility.evidence_refs
                        ],
                    },
                    "source_annotations": safe_annotation_index(
                        benchmark.benchmark_id, sample.annotations_json
                    ),
                    "project_review_status": "NOT_REVIEWED",
                    "source_label_is_project_gold": False,
                    "contains_source_sentence_text": False,
                }
                index_file.write(json.dumps(
                    index_record, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                ) + "\n")

    report = {
        "audit_status": "PASS",
        "scope": "E3B_PINNED_BENCHMARK_IMPORT_AND_E1_E2_READINESS",
        "source_revisions": verified_revisions,
        "verified_documentation_refs": verified_docs,
        "dataset_results": {
            "JCoLA": {
                "dimension": "grammar",
                "version": "v1.0",
                "primary_splits": {
                    split: {
                        "sample_count": jcola_results[split].sample_count,
                        "evidence_reference_count": count_evidence(jcola_results[split]),
                        "e2_eligible_count": count_eligibility(jcola_results[split])["ELIGIBLE"],
                        "source_file_git_blob_sha1": JCOLA_FILE_SPECS[split].expected_git_blob_sha1,
                        "benchmark_content_sha256": jcola_results[split].benchmark_ref.content_sha256,
                    }
                    for split in primary_jcola_splits
                },
                "comparison_only_split": {
                    "split": "out_of_domain_valid-v1.0",
                    "sample_count": jcola_unannotated.sample_count,
                    "same_ids_as_annotated_view": True,
                    "included_in_primary_aggregate": False,
                },
                "primary_unique_sample_count": sum(x.sample_count for x in jcola_primary),
                "label_counts": dict(sorted(jcola_label_counts.items())),
                "phenomenon_flag_counts": dict(sorted(jcola_phenomena.items())),
                "test_split_status": "NOT_PRESENT_AT_PINNED_REPOSITORY_REVISION",
            },
            "JBLiMP": {
                "dimension": "grammar",
                "version": JBLIMP_FILE_SPEC.version,
                "split": JBLIMP_FILE_SPEC.split,
                "sample_count": jblimp_result.sample_count,
                "minimal_pair_evidence_reference_count": count_evidence(jblimp_result),
                "e2_eligible_count": count_eligibility(jblimp_result)["ELIGIBLE"],
                "phenomenon_counts": dict(sorted(jblimp_phenomena.items())),
                "source_validation_claim": "AUTHOR_REPORTED_HUMAN_VALIDATION_EXPERIMENT",
                "project_review_status": "NOT_REVIEWED",
                "raw_367_pair_collection_imported": False,
            },
            "JGLUE": {
                "version": "v1.2.0",
                "upstream_sentence_source": "YJ Captions",
                "license_layers": ["CC BY-SA 4.0", "CC BY 4.0"],
                "tasks": {
                    f"{task}_{split}": {
                        "sample_count": result.sample_count,
                        "evidence_reference_count": count_evidence(result),
                        "task_specification_evidence_reference_count": (
                            1 if result.task_specification is not None else 0
                        ),
                        "e2_eligible_count": count_eligibility(result)["ELIGIBLE"],
                        "source_file_git_blob_sha1": JGLUE_FILE_SPECS[(task, split)].expected_git_blob_sha1,
                        "benchmark_content_sha256": result.benchmark_ref.content_sha256,
                    }
                    for (task, split), result in sorted(jglue_results.items())
                },
                "JSTS_label_summary": {
                    "count": len(jsts_scores),
                    "minimum": min(jsts_scores),
                    "maximum": max(jsts_scores),
                    "mean": round(statistics.mean(jsts_scores), 6),
                },
                "JNLI_label_counts": dict(sorted(jnli_labels.items())),
                "test_split_status": "NOT_PRESENT_AT_PINNED_REPOSITORY_REVISION",
            },
        },
        "aggregate": {
            "primary_unique_sample_count": primary_sample_count,
            "primary_evidence_reference_count": primary_evidence_count,
            "meaning_task_specification_evidence_reference_count": len(unique_task_specification_ids),
            "meaning_sample_task_specification_citation_count": primary_task_specification_citation_count,
            "e2_readiness_record_count": primary_sample_count,
            "e2_eligible_count": eligibility_counts.get("ELIGIBLE", 0),
            "e2_not_eligible_count": eligibility_counts.get("NOT_ELIGIBLE", 0),
            "project_evidence_reference_occurrences_checked_not_reviewed": review_evidence_checked,
            "dimension_evaluation_created_count": 0,
        },
        "artifacts": {
            "per_sample_readiness_index_jsonl": args.output_jsonl.name,
            "index_contains_source_sentence_text": False,
        },
        "naturalness": {
            "dataset_imported": False,
            "status": "RESEARCH_GAP_REMAINS",
            "reason": (
                "These Grammar and Meaning benchmarks do not supply the E2 Naturalness "
                "comparison population and comparable reference basis."
            ),
        },
        "interpretation_limits": [
            "E2 ELIGIBLE means required input components are present; it is not a linguistic quality score.",
            "Source benchmark labels remain source annotations and are not project Gold Evidence.",
            "No project Human Review or Linguistic Review is claimed.",
            "No test split is inferred where the pinned repository does not contain one.",
            "The annotated JCoLA out-of-domain file is a view of the same records, not an independent split.",
            "Raw source files are fetched only into the CI runner's temporary directory and are not committed.",
        ],
    }

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# E3B Pinned Benchmark Import Audit",
        "",
        f"- Status: {report['audit_status']}",
        f"- Primary unique samples: {primary_sample_count:,}",
        f"- EvidenceReferences: {primary_evidence_count:,}",
        f"- E2 readiness records: {primary_sample_count:,}",
        f"- E2 ELIGIBLE: {eligibility_counts.get('ELIGIBLE', 0):,}",
        f"- Project review status: NOT_REVIEWED",
        "",
        "| Dataset / task | Split | Samples | Evidence refs | E2 ELIGIBLE |",
        "|---|---|---:|---:|---:|",
    ]
    for split in primary_jcola_splits:
        result = jcola_results[split]
        lines.append(
            f"| JCoLA | {split} | {result.sample_count:,} | "
            f"{count_evidence(result):,} | {count_eligibility(result)['ELIGIBLE']:,} |"
        )
    lines.append(
        f"| JBLiMP | validated | {jblimp_result.sample_count:,} | "
        f"{count_evidence(jblimp_result):,} | {count_eligibility(jblimp_result)['ELIGIBLE']:,} |"
    )
    for (task, split), result in sorted(jglue_results.items()):
        lines.append(
            f"| JGLUE {task} | {split} | {result.sample_count:,} | "
            f"{count_evidence(result):,} | {count_eligibility(result)['ELIGIBLE']:,} |"
        )
    lines.extend((
        "",
        "The unannotated JCoLA out-of-domain validation file was checked against the annotated view and excluded from the primary aggregate to prevent duplicate counting.",
        "",
        "No benchmark test split was imported. No DimensionEvaluation or project Human Review approval was created.",
        "",
        "Naturalness remains a separate evidence gap; none of these imports is treated as a Naturalness reference population.",
        "",
    ))
    args.output_md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "audit_status": "PASS",
        "primary_unique_samples": primary_sample_count,
        "evidence_references": primary_evidence_count,
        "e2_eligible": eligibility_counts.get("ELIGIBLE", 0),
        "unique_task_specification_refs": len(unique_task_specification_ids),
        "task_specification_sample_citations": primary_task_specification_citation_count,
        "jcola": sum(result.sample_count for result in jcola_primary),
        "jblimp": jblimp_result.sample_count,
        "jsts": len(jsts_samples),
        "jnli": len(jnli_samples),
        "documentation_refs_verified": len(verified_docs),
        "project_review_status": "NOT_REVIEWED",
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
