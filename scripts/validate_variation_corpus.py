#!/usr/bin/env python3
"""Preparation-time semantic validator for the S2 data-only variation corpus.

This validator is deliberately separate from JSON Schema and from runtime evaluation.
It checks cross-record references and representation integrity; it does not judge Japanese.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data/variation_corpus/pilot_v1_1.json"
DIMENSIONS = ("grammar", "naturalness", "context", "meaning")


def _fail(errors: list[str], where: str, message: str) -> None:
    errors.append(f"{where}: {message}")


def _validate_representation(record: dict[str, Any], label: str, errors: list[str], *, offsets: bool) -> None:
    tokens = record.get("token_occurrences", [])
    punctuation = record.get("punctuation", [])
    token_by_id = {x.get("occurrence_id"): x for x in tokens}
    punctuation_by_id = {x.get("punctuation_id"): x for x in punctuation}
    if len(token_by_id) != len(tokens) or None in token_by_id:
        _fail(errors, label, "token occurrence IDs must be present and unique")
    if len(punctuation_by_id) != len(punctuation) or None in punctuation_by_id:
        _fail(errors, label, "punctuation IDs must be present and unique")

    surface = record.get("surface_text")
    for token in tokens:
        oid = token.get("occurrence_id", "<missing>")
        if token.get("token_kind") not in ("lexical", "particle"):
            _fail(errors, label, f"{oid}: unsupported token_kind")
        if offsets and "start" in token and "end" in token:
            start, end = token["start"], token["end"]
            if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end < start:
                _fail(errors, label, f"{oid}: invalid token offsets")
            elif surface[start:end] != token.get("text"):
                _fail(errors, label, f"{oid}: offsets do not select token text")

    for punctuation_item in punctuation:
        after_id = punctuation_item.get("after_occurrence_id")
        if after_id not in token_by_id:
            _fail(errors, label, f"punctuation {punctuation_item.get('punctuation_id')} references unknown after_occurrence_id {after_id!r}")

    for assignment in record.get("particle_assignments", []):
        pid = assignment.get("particle_occurrence_id")
        particle = token_by_id.get(pid)
        if particle is None or particle.get("token_kind") != "particle":
            _fail(errors, label, f"particle occurrence {pid!r} must reference a particle token")
        elif particle.get("text") != assignment.get("particle"):
            _fail(errors, label, f"particle text mismatch for {pid}")
        state = assignment.get("assignment_status")
        host_id = assignment.get("host_occurrence_id")
        host_text = assignment.get("host_text")
        if state == "unresolved":
            if host_id is not None or host_text is not None:
                _fail(errors, label, f"unresolved assignment {pid} must retain null host fields")
        elif state in ("explicit", "wrong_host", "duplicate"):
            host = token_by_id.get(host_id)
            if host is None or host.get("token_kind") != "lexical":
                _fail(errors, label, f"{state} assignment {pid} must reference an existing lexical host")
            elif host.get("text") != host_text:
                _fail(errors, label, f"host text mismatch for {pid}")
        else:
            _fail(errors, label, f"unsupported assignment_status {state!r}")

    expected_refs = set(token_by_id) | set(punctuation_by_id)
    ordered_refs = []
    rebuilt = []
    for item in record.get("surface_order", []):
        kind, ref = item.get("kind"), item.get("ref")
        if kind == "token_occurrence" and ref in token_by_id:
            rebuilt.append(token_by_id[ref].get("text", ""))
        elif kind == "punctuation" and ref in punctuation_by_id:
            rebuilt.append(punctuation_by_id[ref].get("mark", ""))
        else:
            _fail(errors, label, f"surface_order contains invalid reference {kind}:{ref}")
        ordered_refs.append(ref)
    if len(ordered_refs) != len(set(ordered_refs)) or set(ordered_refs) != expected_refs:
        _fail(errors, label, "surface_order must contain every token and punctuation reference exactly once")
    if "".join(rebuilt) != surface:
        _fail(errors, label, "surface_order reconstruction differs from surface_text")

    tile_members = [oid for group in record.get("tile_groups", []) for oid in group.get("occurrence_ids", [])]
    if len(tile_members) != len(set(tile_members)) or set(tile_members) != set(token_by_id):
        _fail(errors, label, "tile_groups must cover each token occurrence exactly once")
    for group in record.get("tile_groups", []):
        members = group.get("occurrence_ids", [])
        if any(oid not in token_by_id for oid in members):
            _fail(errors, label, f"tile {group.get('tile_id')} references an unknown occurrence")
        elif "".join(token_by_id[oid].get("text", "") for oid in members) != group.get("rendered_text"):
            _fail(errors, label, f"tile {group.get('tile_id')} rendered_text does not match its occurrences")

    segment_members = [oid for segment in record.get("sentence_segments", []) for oid in segment.get("occurrence_ids", [])]
    if len(segment_members) != len(set(segment_members)) or set(segment_members) != set(token_by_id):
        _fail(errors, label, "sentence segments must partition all token occurrences exactly once")
    for segment in record.get("sentence_segments", []):
        if any(oid not in token_by_id for oid in segment.get("occurrence_ids", [])):
            _fail(errors, label, "sentence segment references an unknown token occurrence")
        terminal = segment.get("terminal_punctuation_id")
        if terminal is not None and terminal not in punctuation_by_id:
            _fail(errors, label, f"sentence segment references unknown terminal punctuation {terminal}")


def validate_corpus(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    logical = data.get("logical_cases", [])
    instances = data.get("instances", [])
    fixtures = data.get("tile_integrity_fixtures", [])
    if len(logical) != 50 or len({x.get("variation_id") for x in logical}) != 50:
        _fail(errors, "logical_cases", "expected 50 unique logical cases")
    if len(instances) != 100 or len({x.get("instance_id") for x in instances}) != 100:
        _fail(errors, "instances", "expected 100 unique mode-specific instances")
    modes = Counter(x.get("tile_mode") for x in instances)
    if modes != Counter({"ATTACHED": 50, "SEPARATE": 50}):
        _fail(errors, "instances", f"unexpected tile mode counts: {dict(modes)}")
    if len(fixtures) != 6 or sum(len(x.get("mode_instances", [])) for x in fixtures) != 12:
        _fail(errors, "tile_integrity_fixtures", "expected six fixture families and 12 fixture instances")

    logical_ids = {x.get("variation_id") for x in logical}
    context_ids = {x.get("context_id") for x in data.get("context_profiles", [])}
    intent_ids = {x.get("intent_id") for x in data.get("intent_profiles", [])}
    by_variation: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for instance in instances:
        label = instance.get("instance_id", "<missing instance>")
        by_variation[instance.get("variation_id")].append(instance)
        if instance.get("variation_id") not in logical_ids:
            _fail(errors, label, "variation_id has no logical case")
        if instance.get("context_id") not in context_ids or instance.get("intent_id") not in intent_ids:
            _fail(errors, label, "context_id or intent_id does not resolve")
        if tuple(instance.get("expected_dimensions", {}).keys()) != DIMENSIONS:
            if set(instance.get("expected_dimensions", {})) != set(DIMENSIONS):
                _fail(errors, label, "expected_dimensions must contain exactly four canonical dimensions")
        for dimension in DIMENSIONS:
            result = instance.get("expected_dimensions", {}).get(dimension, {})
            if result.get("runtime_safe_status") not in ("UNVERIFIED", "NOT_EVALUATED"):
                _fail(errors, label, f"{dimension} has unsafe runtime status")
            if result.get("review_status") != "needs_review" or result.get("evidence_ids") != []:
                _fail(errors, label, f"{dimension} is not in unreviewed/no-evidence state")
        if instance.get("review_status") != "needs_review" or instance.get("linguistic_review_status") != "unreviewed":
            _fail(errors, label, "instance must remain unreviewed")
        if instance.get("evidence_ids") != [] or instance.get("player_facing_eligible") is not False:
            _fail(errors, label, "instance must remain evidence-free and non-player-facing")
        _validate_representation(instance, label, errors, offsets=True)

    for variation_id, pair in by_variation.items():
        if len(pair) != 2 or {x.get("tile_mode") for x in pair} != {"ATTACHED", "SEPARATE"}:
            _fail(errors, variation_id or "<missing>", "must have exactly one instance in each tile mode")
            continue
        a, b = pair
        def token_sig(x):
            return [(t.get("text"), t.get("lexical_key"), t.get("token_kind"), t.get("surface_order")) for t in x["token_occurrences"]]
        def particle_sig(x):
            return [(p.get("particle"), p.get("assignment_status"),
                     p.get("host_text"),
                     next((t.get("text") for t in x["token_occurrences"] if t.get("occurrence_id") == p.get("particle_occurrence_id")), None),
                     next((t.get("text") for t in x["token_occurrences"] if t.get("occurrence_id") == p.get("host_occurrence_id")), None))
                    for p in x["particle_assignments"]]
        if a.get("surface_text") != b.get("surface_text") or token_sig(a) != token_sig(b) or particle_sig(a) != particle_sig(b):
            _fail(errors, variation_id, "ATTACHED/SEPARATE lexical and particle representation is not equivalent")

    expected_im_states = {
        "IM-01": "INCOMPLETE", "IM-02": "COMPLETE", "IM-03": "COMPLETE",
        "IM-04": "INCOMPLETE", "IM-05": "COMPLETE_UNVERIFIED",
        "IM-06": "COMPLETE_UNVERIFIED", "IM-07": "COMPLETE_UNVERIFIED",
        "IM-08": "COMPLETE_UNVERIFIED",
    }
    for variation_id, expected_state in expected_im_states.items():
        rows = by_variation.get(variation_id, [])
        if len(rows) != 2 or any(row.get("construction_state") != expected_state for row in rows):
            _fail(errors, variation_id, f"both modes must retain construction_state {expected_state}")

    fixture_ids = set()
    fixture_instance_ids = set()
    for fixture in fixtures:
        fid = fixture.get("fixture_id")
        if fid in fixture_ids:
            _fail(errors, str(fid), "duplicate fixture ID")
        fixture_ids.add(fid)
        for item in fixture.get("mode_instances", []):
            label = item.get("fixture_instance_id", "<missing fixture instance>")
            if label in fixture_instance_ids:
                _fail(errors, label, "duplicate fixture instance ID")
            fixture_instance_ids.add(label)
            _validate_representation(item, label, errors, offsets=False)

    tf06 = next((x for x in fixtures if x.get("fixture_id") == "TF-06"), None)
    if tf06 is None:
        _fail(errors, "TF-06", "fixture is missing")
    else:
        variants = {x.get("variant"): x for x in tf06.get("mode_instances", [])}
        if set(variants) != {"COMMA_AFTER_TIME", "COMMA_AFTER_PARTICLE"} or len(tf06.get("mode_instances", [])) != 4:
            _fail(errors, "TF-06", "expected both comma variants in both tile modes")
        else:
            for variant, record in variants.items():
                # A representative of each variant must have the intended particle-host relation.
                assignment = record.get("particle_assignments", [{}])[0] if record.get("particle_assignments") else {}
                if (assignment.get("particle") != "に" or assignment.get("host_text") != "学校"
                    or assignment.get("assignment_status") != "explicit"):
                    _fail(errors, record.get("fixture_instance_id", "TF-06"), "expected explicit に -> 学校 assignment")
            for mode in ("ATTACHED", "SEPARATE"):
                after_time = next((x for x in tf06["mode_instances"] if x.get("tile_mode") == mode and x.get("variant") == "COMMA_AFTER_TIME"), None)
                after_particle = next((x for x in tf06["mode_instances"] if x.get("tile_mode") == mode and x.get("variant") == "COMMA_AFTER_PARTICLE"), None)
                if not after_time or not after_particle:
                    _fail(errors, "TF-06", f"missing {mode} comma variant")
                    continue
                seq_a = [(t.get("text"), t.get("token_kind")) for t in after_time["token_occurrences"]]
                seq_b = [(t.get("text"), t.get("token_kind")) for t in after_particle["token_occurrences"]]
                commas_a = [p.get("after_occurrence_id", "").rsplit("-T", 1)[-1] for p in after_time["punctuation"] if p.get("kind") == "comma"]
                commas_b = [p.get("after_occurrence_id", "").rsplit("-T", 1)[-1] for p in after_particle["punctuation"] if p.get("kind") == "comma"]
                if seq_a != seq_b or commas_a == commas_b:
                    _fail(errors, "TF-06", f"{mode} must change comma position only, not lexical/particle order")

    safety = data.get("safety_contract", {})
    if safety.get("player_facing_eligible") is not False or safety.get("c1_contract_modified") is not False:
        _fail(errors, "safety_contract", "player-facing eligibility and C1 contract flags must remain false")
    if safety.get("all_expected_outcomes_are_provisional") is not True:
        _fail(errors, "safety_contract", "all expected outcomes must remain provisional")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DATA
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_corpus(data)
    if errors:
        print("\n".join(errors))
        print(f"FAILED: {len(errors)} semantic validation error(s)")
        return 1
    print("PASS: S2 semantic / referential integrity validation")
    print("50 logical cases; 100 instances (50 ATTACHED / 50 SEPARATE)")
    print("6 supplemental fixture families; 12 fixture instances")
    print("Occurrence references, particle-host assignments, surface reconstruction, tile coverage, segments, mode parity, and safety contract verified")
    print("This is structural validation only; it is not linguistic review or runtime evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
