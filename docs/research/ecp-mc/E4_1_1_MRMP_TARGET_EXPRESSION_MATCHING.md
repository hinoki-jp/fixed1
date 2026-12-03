# E4.1.1 — MRMP Target Expression Matching Pipeline

**Status:** Deterministic pipeline, source-verifiable match traces, local full-corpus runner, and focused tests implemented. No corpus-wide result is claimed until a target expression is selected and the full pinned MRMP checkout is supplied at runtime.

## Scope

E4.1.1 fills the missing upstream step for E4.1: given one target expression, scan every utterance in the pinned MRMP corpus and produce a count for every dialogue, including zero-hit dialogues. First-time and Family are processed independently.

The pipeline does not evaluate Grammar, Naturalness, Context, or Meaning. It performs only the declared string-matching operation.

## Matching contract

Current matcher:

- Method ID: `MRMP_EXACT_SURFACE_SUBSTRING`
- Version: `1.0.0`
- Matching: exact, case-sensitive surface substring
- Unicode normalization: none
- Tokenization: none
- Overlap: overlapping occurrences are counted
- Offset unit: Python Unicode code points
- Count unit: occurrences per utterance, summed per dialogue

This is intentionally a narrow and reproducible baseline. It does not claim token-boundary matching, morphological equivalence, inflection handling, orthographic normalization, or semantic equivalence. For Japanese, substring matching can include matches inside a larger lexical item; that is a known limitation and must be considered when interpreting results. A future tokenizer/normalized matcher must use a new method ID/version and new process evidence rather than silently changing v1.0.0.

## Target expression evidence

`MRMPTargetExpression.from_surface_form(...)` builds an EvidenceRef whose SHA-256 is computed from the exact UTF-8 surface form. The target text is held in memory for matching but is not included in the result object representation or exported audit JSON. The evidence reference contains only an opaque content-derived ID, revision, and digest.

The caller supplies one expression per run. Multiple variants should be separate target specs and separate runs; do not silently combine variants.

## Full-corpus execution

The local runner first reads every dialogue path in `MRMP_PINNED_DIALOGUE_BLOBS` from a local checkout. Each file is:
1. decoded as strict UTF-8;
2. checked against the pinned Git blob SHA-1;
3. parsed by `MRMPDialogueRecord.from_raw_content`, which verifies the exact pinned source revision and artifact.

The corpus runner rejects missing, extra, or duplicate paths and produces two separate results:
- `FIRST_TIME`
- `FAMILY`

Each result must include one count for every dialogue in its complete stratum. The count is the number of exact surface occurrences across all utterances in that dialogue. Dialogues with no match explicitly receive count 0.

## Source-verifiable match traces

Each occurrence produces a trace with:
- source Git blob SHA-1;
- HMAC dialogue and utterance fingerprints;
- SHA-256 of the complete utterance text;
- start/end code-point offsets;
- SHA-256 of the matched target surface.

A trace can be rechecked against the original pinned source record using `verify_mrmp_match_trace`. The verifier checks source blob identity, HMAC pseudonyms, utterance content hash, target hash, offsets, and the exact source slice. Raw IDs and Japanese text are required only transiently by the verifier; they are not serialized into the trace.

## Privacy

- HMAC-SHA256 fingerprints use a secret runtime key of at least 32 bytes.
- The key must be held outside the repository and never printed, committed, or written to the audit artifact.
- Raw dialogue IDs are retained only in an internal in-memory count mapping needed to hand counts to the E4.1 adapter. That mapping is excluded from repr and from every provided export method.
- Audit JSON includes only pseudonymous fingerprints, counts, source blob hashes, text hashes, offsets, and evidence references.
- HMAC values are pseudonymous, not a promise of anonymization. Restrict access to the key and audit files.

## E4.1 integration

`build_mrmp_dispersion_from_match_result` passes the complete in-memory count map and the exact target/matcher evidence references to the existing E4.1 adapter. The adapter independently checks complete pinned stratum coverage and includes zero-hit dialogues. If a stratum has no hits, the matcher audit remains valid, but E4 dispersion is undefined and cannot be constructed.

## Local run

Use a local clone of the upstream MRMP repository checked out at the pinned revision. Do not add the raw corpus or target-expression file to this project repository.

PowerShell:

```powershell
$env:MRMP_FINGERPRINT_KEY_HEX = "<at least 64 hex characters>"
python scripts/research/run_mrmp_target_matching.py `
  --corpus-root "D:/data/multi-relational-multi-party-chat-corpus" `
  --target-expression-file "D:/private/target-expression.txt" `
  --output-dir "D:/private/mrmp-match-audit"
```

The target-expression file should contain one exact surface form. The runner writes one privacy-safe JSON audit file per stratum and prints only aggregate run counts and audit hashes.

## Rights and interpretation boundary

The previously documented MRMP rights metadata discrepancy remains unresolved. E4.1.1 does not change the profile rights status, authorize redistribution, or enable commercial use. The results are internal research artifacts under the current declared scope.

Occurrence counts and dialogue dispersion are descriptive corpus observations. They do not establish grammaticality, naturalness, register appropriateness, or broad Japanese usage. Human review and separate reference populations remain necessary.
