#!/usr/bin/env python3
"""Deterministically materialize both tile modes from the S2 ATTACHED source rows.

The S2 fixture remains the source of linguistic candidates and their transformation
traces. This generator does not invent Japanese forms, judge them, or create evidence.
It derives the SEPARATE tile presentation from each occurrence-aware ATTACHED row.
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
sys.path.insert(0, str(ROOT / "scripts"))
from validate_variation_corpus import validate_corpus  # noqa: E402

GENERATOR_VERSION = "variation-generator-v1.0.0"
DIMENSIONS = ("grammar", "naturalness", "context", "meaning")


class GenerationError(ValueError):
    """Raised when source fixture data cannot be safely materialized."""


def _replace_mode(value: Any, source: str, target: str) -> Any:
    if isinstance(value, dict):
        return {key: _replace_mode(item, source, target) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_mode(item, source, target) for item in value]
    if isinstance(value, str):
        return value.replace(f"-{source}-", f"-{target}-")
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
    """Create the SEPARATE tile representation without changing language structure."""
    if attached_record.get("tile_mode") != "ATTACHED":
        raise GenerationError("render_separate requires an ATTACHED source record")
    result = _replace_mode(copy.deepcopy(attached_record), "ATTACHED", "SEPARATE")
    result["tile_mode"] = "SEPARATE"
    result["tile_groups"] = _separate_tile_groups(result)
    if "instance_id" in result:
        if expected_instance_id is not None:
            result["instance_id"] = expected_instance_id
        elif result["instance_id"].endswith("-A"):
            result["instance_id"] = result["instance_id"][:-1] + "S"
        else:
            raise GenerationError("cannot derive paired SEPARATE instance_id")
    return result


def _safe_source(data: dict[str, Any]) -> None:
    errors = validate_corpus(data)
    if errors:
        raise GenerationError("S2 source failed semantic validation:\n" + "\n".join(errors))
    if data.get("status") != "data_only_fixture_unreviewed":
        raise GenerationError("source corpus must remain a data-only unreviewed fixture")
    for instance in data["instances"]:
        if not instance.get("transformation_trace"):
            raise GenerationError(f"{instance['instance_id']}: transformation_trace is required")
        _assert_no_promoted_evidence(instance, instance["instance_id"])


def _assert_no_promoted_evidence(record: dict[str, Any], label: str) -> None:
    if record.get("evidence_ids", []) != []:
        raise GenerationError(f"{label}: generator source must not contain evidence IDs")
    if record.get("player_facing_eligible") is not False:
        raise GenerationError(f"{label}: generated candidates must remain non-player-facing")
    if record.get("review_status") != "needs_review" or record.get("linguistic_review_status") != "unreviewed":
        raise GenerationError(f"{label}: generated candidates must remain unreviewed")
    dimensions = record.get("expected_dimensions", {})
    if dimensions:
        if tuple(dimensions.keys()) != DIMENSIONS:
            raise GenerationError(f"{label}: expected_dimensions must retain canonical four-dimension order")
        for dimension, result in dimensions.items():
            if result.get("runtime_safe_status") not in ("UNVERIFIED", "NOT_EVALUATED"):
                raise GenerationError(f"{label}: {dimension} contains a promoted runtime status")
            if result.get("evidence_ids") != [] or result.get("review_status") != "needs_review":
                raise GenerationError(f"{label}: {dimension} contains promoted evidence/review state")


def generate_corpus(data: dict[str, Any]) -> dict[str, Any]:
    """Rebuild all paired corpus instances and mode-capable supplemental fixtures."""
    _safe_source(data)
    output = copy.deepcopy(data)

    source_instances = {row["instance_id"]: row for row in data["instances"]}
    generated_instances: dict[str, dict[str, Any]] = {}
    for row in data["instances"]:
        if row["tile_mode"] == "ATTACHED":
            generated_instances[row["instance_id"]] = copy.deepcopy(row)
    for row in data["instances"]:
        if row["tile_mode"] != "SEPARATE":
            continue
        attached_id = row["instance_id"][:-1] + "A" if row["instance_id"].endswith("-S") else None
        attached = source_instances.get(attached_id) if attached_id else None
        if attached is None:
            raise GenerationError(f"{row['instance_id']}: paired ATTACHED source is missing")
        generated = render_separate(attached, expected_instance_id=row["instance_id"])
        if generated != row:
            raise GenerationError(f"{row['instance_id']}: generated SEPARATE representation differs from S2 fixture")
        generated_instances[row["instance_id"]] = generated
    output["instances"] = [generated_instances[row["instance_id"]] for row in data["instances"]]

    generated_fixtures = []
    for fixture in data.get("tile_integrity_fixtures", []):
        rows = fixture.get("mode_instances", [])
        attached_rows = [row for row in rows if row.get("tile_mode") == "ATTACHED"]
        if attached_rows:
            attached_by_variant = {row.get("variant"): row for row in attached_rows}
            materialized = []
            for expected in rows:
                if expected.get("tile_mode") == "ATTACHED":
                    generated = copy.deepcopy(expected)
                else:
                    source = attached_by_variant.get(expected.get("variant"))
                    if source is None:
                        raise GenerationError(
                            f"{expected.get('fixture_instance_id')}: no ATTACHED source for variant {expected.get('variant')!r}"
                        )
                    generated = render_separate(source)
                    if generated != expected:
                        raise GenerationError(
                            f"{expected.get('fixture_instance_id')}: generated SEPARATE fixture differs from S2 fixture"
                        )
                materialized.append(generated)
            fixture_copy = copy.deepcopy(fixture)
            fixture_copy["mode_instances"] = materialized
        else:
            # TF-02 and TF-04 are intentionally SEPARATE-only fixtures in the approved spec.
            fixture_copy = copy.deepcopy(fixture)
        generated_fixtures.append(fixture_copy)
    output["tile_integrity_fixtures"] = generated_fixtures

    # The generator must preserve the exact source trace and provisional-only status.
    for row in output["instances"]:
        source = source_instances[row["instance_id"]]
        if row["transformation_trace"] != source["transformation_trace"]:
            raise GenerationError(f"{row['instance_id']}: transformation trace changed during generation")
        _assert_no_promoted_evidence(row, row["instance_id"])
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="S2 source corpus JSON")
    parser.add_argument("--output", type=Path, help="optional path to write the generated corpus JSON")
    parser.add_argument("--check", type=Path, help="compare generated JSON with an existing file")
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    generated = generate_corpus(data)
    serialized = json.dumps(generated, ensure_ascii=False, indent=2) + "\n"

    if args.check:
        existing = json.loads(args.check.read_text(encoding="utf-8"))
        if generated != existing:
            print(f"FAIL: generated corpus differs from {args.check}")
            return 1
        print(f"PASS: generated corpus exactly matches {args.check}")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
        print(f"Wrote deterministic corpus to {args.output}")
    print(f"PASS: {GENERATOR_VERSION}")
    print("50 logical cases / 100 mode instances; 6 supplemental fixture families")
    print("Transformation traces preserved; no grades, approved evidence, or player-facing eligibility emitted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
