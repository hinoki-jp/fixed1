"""Run E4.1.1 MRMP target-expression matching on a local pinned checkout.

Example (PowerShell):
  $env:MRMP_FINGERPRINT_KEY_HEX = "<64+ hex characters>"
  python scripts/research/run_mrmp_target_matching.py \
    --corpus-root "D:/data/multi-relational-multi-party-chat-corpus" \
    --target-expression-file "D:/private/target-expression.txt" \
    --output-dir "D:/private/mrmp-match-audit"

The target-expression file and HMAC key are runtime inputs and must not be
committed. Audit outputs contain no target text or raw source IDs.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Make the repository's src-layout importable when this script is launched directly.
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from research.ecp_mc.linguistic_integration.mrmp_target_matching import (
    MRMPMatcherProcess,
    MRMPTargetExpression,
    load_pinned_mrmp_dialogues,
    run_mrmp_corpus_matching,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", required=True, type=Path)
    parser.add_argument("--target-expression-file", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    key_hex = os.environ.get("MRMP_FINGERPRINT_KEY_HEX", "")
    try:
        fingerprint_key = bytes.fromhex(key_hex)
    except ValueError as exc:
        raise SystemExit("MRMP_FINGERPRINT_KEY_HEX must be valid hexadecimal") from exc
    if len(fingerprint_key) < 32:
        raise SystemExit("MRMP_FINGERPRINT_KEY_HEX must decode to at least 32 bytes")

    surface_form = args.target_expression_file.read_text(encoding="utf-8").rstrip("\r\n")
    target = MRMPTargetExpression.from_surface_form(surface_form)
    matcher = MRMPMatcherProcess.current()
    records = load_pinned_mrmp_dialogues(args.corpus_root)
    results = run_mrmp_corpus_matching(
        dialogue_records=records,
        target=target,
        matcher=matcher,
        fingerprint_key=fingerprint_key,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for result in results:
        output = args.output_dir / f"mrmp_{result.stratum.lower()}_matching_audit.json"
        output.write_text(result.to_audit_json() + "\n", encoding="utf-8")
        print(
            f"{result.stratum}: dialogues={result.dialogue_count}, "
            f"utterances_scanned={result.utterances_scanned}, "
            f"occurrences={result.total_hits}, "
            f"dialogues_with_occurrences={result.dialogues_with_hits}, "
            f"audit_sha256={result.audit_sha256}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
