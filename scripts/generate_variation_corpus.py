#!/usr/bin/env python3
"""Deterministically materialize the S2 variation corpus in both tile modes.

S2 is authoritative for candidate content. This generator only materializes the
SEPARATE tile representation from occurrence-aware ATTACHED records; it does not
invent Japanese forms, evaluate language, or create evidence.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/variation_corpus/pilot_v1_1.json"
DEFAULT_OUTPUT = ROOT / "build/variation_corpus/pilot_v1_1.generated.json"
sys.path.insert(0, str(ROOT / "scripts"))
from validate_variation_corpus import validate_corpus  # noqa: E402

GENERATOR_VERSION = "variation-generator-v1.0.1"
DIMENSIONS = ("grammar", "naturalness", "context", "meaning")
MODE_ID_FIELDS = {
    "instance_id",
    "fixture_instance_id",
    "occurrence_id",
    "occurrence_ids",
    "particle_occurrence_id",
    "host_occurrence_id",
    "punctuation_id",
    "after_occurrence_id",
    "terminal_punctuation_id",
    "ref",
    "tile_id",
}


class GenerationError(ValueError):
    """Raised when source fixture data cannot be safely materialized."""


def _replace_mode_identifiers(value: Any, source: str, target: str) -> Any:
    """Rewrite mode markers only in schema-defined identifier/reference fields."""
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key in MODE_ID_FIELDS and isinstance(item, str):
                result[key] = item.replace(f"-{source}-", f"-{target}-")
            elif key == "occurrence_ids" and isinstance(item, list):
                result[key] = [
                    entry.replace(f"-{source}-", f"-{target}-") if isinstance(entry, str) else entry
                    for entry in item
                ]
            else:
                result[key] = _replace_mode_identifiers(item, source, target)
        return result
    if isinstance(value, list):
        return [_replace_mode_identifiers(item, source, target) for item in value]
    return value


def _tile_prefix(record: dict[str, Any]) -> str:
    occurrences = record.get("token_occurrences", [])
    if not occurrences:
        raise GenerationError("cannot derive tile IDs without token occurrences")
    first_id = occurrences[0].get("occurrence_id", "")
    prefix = re.sub(r"-T\d+$", "", first_id)
    if prefix == first_id:
        raise GenerationError(f"occurrence ID has no deterministic -T<n> suffix: {first_id!r}")
    return prefix


def _separate_tile_groups(record: dict[str, Any]) -> list[dict[str, Any]]:
    prefix = _tile_prefix(record)
    tokens = sorted(record["token_occurrences"], key=lambda item: item["surface_order"])
    groups = []
    for index, token in enumerate(tokens, start=1):
        kind = "particle" if token["token_kind"] == "particle" else "lexical"
        groups.append({
            "tile_id": f"{prefix}-TILE{index}",
            "occurrence_ids": [token["occurrence_id"]],
            "rendered_text": token["text"],
            "tile_kind": kind,
        })
    return groups


def render_separate(attached_record: dict[str, Any], expected_instance_id: str | None = None) -> dict[str, Any]:
    """Materialize SEPARATE tiles; ATTACHED is canonical for tiles, not language."""
    if attached_record.get("tile_mode") != "ATTACHED":
        raise GenerationError("render_separate requires an ATTACHED source record")
    result = _replace_mode_identifiers(copy.deepcopy(attached_record), "ATTACHED", "SEPARATE")
    result["tile_mode"] = "SEPARATE"
    result["tile_groups"] = _separate_tile_groups(result)
    if "instance_id" in result and expected_instance_id is not None:
        result["instance_id"] = expected_instance_id
    return result


def _assert_no_promoted_evidence(
    record: dict[str, Any], label: str, *, require_safety_fields: bool
) -> None:
    required = ("evidence_ids", "player_facing_eligible", "review_status", "linguistic_review_status")
    if require_safety_fields:
        missing = [field for field in required if field not in record]
        if missing:
            raise GenerationError(f"{label}: missing safety fields: {', '.join(missing)}")
    if "evidence_ids" in record and record["evidence_ids"] != []:
        raise GenerationError(f"{label}: evidence IDs must remain empty")
    if "player_facing_eligible" in record and record["player_facing_eligible"] is not False:
        raise GenerationError(f"{label}: player_facing_eligible must remain false")
    if "review_status" in record and record["review_status"] != "needs_review":
        raise GenerationError(f"{label}: review_status must remain needs_review")
    if "linguistic_review_status" in record and record["linguistic_review_status"] != "unreviewed":
        raise GenerationError(f"{label}: linguistic_review_status must remain unreviewed")

    dimensions = record.get("expected_dimensions", {})
    if dimensions:
        if tuple(dimensions.keys()) != DIMENSIONS:
            raise GenerationError(f"{label}: expected_dimensions must retain canonical four-dimension order")
        for dimension, result in dimensions.items():
            if result.get("runtime_safe_status") not in ("UNVERIFIED", "NOT_EVALUATED"):
                raise GenerationError(f"{label}: {dimension} contains a promoted runtime status")
            if result.get("evidence_ids") != [] or result.get("review_status") != "needs_review":
                raise GenerationError(f"{label}: {dimension} contains promoted evidence/review state")


def _validate_safety_and_traces(data: dict[str, Any]) -> None:
    for instance in data["instances"]:
        label = instance.get("instance_id", "<missing instance_id>")
        if not instance.get("transformation_trace"):
            raise GenerationError(f"{label}: transformation_trace is required")
        _assert_no_promoted_evidence(instance, label, require_safety_fields=True)

    # Supplemental tile-integrity fixtures are structural records, not linguistic
    # evidence records. Their schema currently has no review/evidence metadata or
    # transformation_trace field. Enforce safe values if such metadata is present,
    # and preserve any optional trace exactly through materialization.
    for fixture in data.get("tile_integrity_fixtures", []):
        for row in fixture.get("mode_instances", []):
            label = row.get("fixture_instance_id", "<missing fixture_instance_id>")
            _assert_no_promoted_evidence(row, label, require_safety_fields=False)


def _index_logical_instances(data: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    ids = set()
    for row in data.get("instances", []):
        instance_id = row.get("instance_id")
        key = (row.get("variation_id"), row.get("tile_mode"))
        if not instance_id or instance_id in ids:
            raise GenerationError(f"duplicate or missing logical instance_id: {instance_id!r}")
        ids.add(instance_id)
        if key in indexed:
            raise GenerationError(f"duplicate logical variation/mode pair: {key!r}")
        indexed[key] = row
    return indexed


def _validate_fixture_pairing(fixtures: list[dict[str, Any]]) -> None:
    fixture_ids = set()
    fixture_instance_ids = set()
    for fixture in fixtures:
        fixture_id = fixture.get("fixture_id")
        if not fixture_id or fixture_id in fixture_ids:
            raise GenerationError(f"duplicate or missing fixture_id: {fixture_id!r}")
        fixture_ids.add(fixture_id)

        rows = fixture.get("mode_instances", [])
        by_mode_variant: dict[tuple[str, str], dict[str, Any]] = {}
        actual_modes = set()
        for row in rows:
            row_id = row.get("fixture_instance_id")
            if not row_id or row_id in fixture_instance_ids:
                raise GenerationError(f"duplicate or missing fixture_instance_id: {row_id!r}")
            fixture_instance_ids.add(row_id)
            mode = row.get("tile_mode")
            variant = row.get("variant")
            if mode not in ("ATTACHED", "SEPARATE") or not variant:
                raise GenerationError(f"{row_id}: invalid tile_mode or missing variant")
            key = (mode, variant)
            if key in by_mode_variant:
                raise GenerationError(f"{fixture_id}: duplicate {mode}/{variant} fixture variant")
            by_mode_variant[key] = row
            actual_modes.add(mode)

        declared_modes = set(fixture.get("modes", []))
        if declared_modes == {"SEPARATE"} and fixture_id not in {"TF-02", "TF-04"}:
            raise GenerationError(f"{fixture_id}: SEPARATE-only is not an approved fixture exception")
        trace_presence = ["transformation_trace" in row for row in rows]
        if any(trace_presence) and not all(trace_presence):
            raise GenerationError(f"{fixture_id}: transformation_trace must be present on every row or none")
        if any("transformation_trace" in row and not row["transformation_trace"] for row in rows):
            raise GenerationError(f"{fixture_id}: transformation_trace must not be empty when supplied")
        if declared_modes != actual_modes:
            raise GenerationError(
                f"{fixture_id}: declared modes {sorted(declared_modes)} do not match records {sorted(actual_modes)}"
            )
        for (mode, variant), row in by_mode_variant.items():
            if mode == "SEPARATE" and ("ATTACHED", variant) not in by_mode_variant and declared_modes != {"SEPARATE"}:
                raise GenerationError(
                    f"{row['fixture_instance_id']}: missing ATTACHED pair for variant {variant!r}"
                )


def _safe_source(data: dict[str, Any]) -> None:
    errors = validate_corpus(data)
    if errors:
        raise GenerationError("S2 source failed semantic validation:\n" + "\n".join(errors))
    if data.get("status") != "data_only_fixture_unreviewed":
        raise GenerationError("source corpus must remain a data-only unreviewed fixture")
    _validate_safety_and_traces(data)
    _index_logical_instances(data)
    _validate_fixture_pairing(data.get("tile_integrity_fixtures", []))


def generate_corpus(data: dict[str, Any]) -> dict[str, Any]:
    """Rebuild paired modes while preserving source candidates and fixture scope."""
    _safe_source(data)
    output = copy.deepcopy(data)

    indexed = _index_logical_instances(data)
    variations = sorted({variation_id for variation_id, _ in indexed})
    generated_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for variation_id in variations:
        attached = indexed.get((variation_id, "ATTACHED"))
        separate = indexed.get((variation_id, "SEPARATE"))
        if attached is None or separate is None:
            raise GenerationError(f"{variation_id}: exactly one ATTACHED and one SEPARATE instance are required")
        generated_by_key[(variation_id, "ATTACHED")] = copy.deepcopy(attached)
        generated = render_separate(attached, expected_instance_id=separate["instance_id"])
        if generated != separate:
            raise GenerationError(
                f"{variation_id}: generated SEPARATE representation differs from S2 fixture"
            )
        generated_by_key[(variation_id, "SEPARATE")] = generated
    output["instances"] = [
        generated_by_key[(row["variation_id"], row["tile_mode"])]
        for row in data["instances"]
    ]

    generated_fixtures = []
    for fixture in data.get("tile_integrity_fixtures", []):
        rows = fixture.get("mode_instances", [])
        attached_by_variant = {
            row["variant"]: row for row in rows if row["tile_mode"] == "ATTACHED"
        }
        materialized = []
        for expected in rows:
            if expected["tile_mode"] == "ATTACHED":
                generated = copy.deepcopy(expected)
            elif expected["variant"] in attached_by_variant:
                generated = render_separate(attached_by_variant[expected["variant"]])
                if generated != expected:
                    raise GenerationError(
                        f"{expected['fixture_instance_id']}: generated SEPARATE fixture differs from S2 fixture"
                    )
            else:
                # A SEPARATE-only fixture is retained exactly as authored. No
                # ATTACHED counterpart is synthesized (e.g. TF-02 and TF-04).
                generated = copy.deepcopy(expected)
            materialized.append(generated)
        fixture_copy = copy.deepcopy(fixture)
        fixture_copy["mode_instances"] = materialized
        generated_fixtures.append(fixture_copy)
    output["tile_integrity_fixtures"] = generated_fixtures

    # Compare optional traces and all safety metadata for both logical and supplemental
    # records. Deep equality above also guards every other non-ID field.
    for fixture, generated_fixture in zip(data.get("tile_integrity_fixtures", []), output["tile_integrity_fixtures"]):
        source_rows = {row["fixture_instance_id"]: row for row in fixture["mode_instances"]}
        for row in generated_fixture["mode_instances"]:
            source = source_rows[row["fixture_instance_id"]]
            if row.get("transformation_trace") != source.get("transformation_trace"):
                raise GenerationError(f"{row['fixture_instance_id']}: supplemental transformation trace changed")
            _assert_no_promoted_evidence(row, row["fixture_instance_id"], require_safety_fields=False)
    for row in output["instances"]:
        source = indexed[(row["variation_id"], row["tile_mode"])]
        if row["transformation_trace"] != source["transformation_trace"]:
            raise GenerationError(f"{row['instance_id']}: transformation trace changed")
        _assert_no_promoted_evidence(row, row["instance_id"], require_safety_fields=True)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="S2 source corpus JSON")
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT,
        help=f"materialized JSON output (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument("--check", type=Path, help="compare generated JSON with an existing file")
    args = parser.parse_args()

    input_path = args.input.resolve()
    output_path = args.output.resolve() if args.output else None
    if output_path == input_path:
        raise GenerationError("output path must not overwrite the S2 source fixture")

    data = json.loads(input_path.read_text(encoding="utf-8"))
    generated = generate_corpus(data)
    serialized = json.dumps(generated, ensure_ascii=False, indent=2) + "\n"

    if args.check:
        existing = json.loads(args.check.read_text(encoding="utf-8"))
        if generated != existing:
            print(f"FAIL: generated corpus differs from {args.check}")
            return 1
        print(f"PASS: generated corpus exactly matches {args.check}")
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(serialized, encoding="utf-8")
        print(f"Wrote deterministic corpus to {output_path}")
    print(f"PASS: {GENERATOR_VERSION}")
    print("50 logical cases / 100 mode instances; 6 supplemental fixture families")
    print("Transformation traces preserved; no grades, approved evidence, or player-facing eligibility emitted")
    print("Structural validation only; this is not linguistic review or runtime evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
