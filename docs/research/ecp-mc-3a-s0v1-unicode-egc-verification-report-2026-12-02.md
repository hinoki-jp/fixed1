# ECP-MC-3A-S0V1 — Unicode 18.0.0 Full-Conformance Verification Report

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Workflow run:** [46882011642](https://github.com/hinoki-jp/fixed1/actions/runs/46882011642)  
**Artifact:** [ecp-mc-s0v1-unicode-egc-evidence](https://github.com/hinoki-jp/fixed1/actions/runs/46882011642/artifacts/15604055546)  
**Decision:** `PASS_FOR_CANDIDATE_VERIFICATION`  
**Scope:** isolated verification only; no project dependency or runtime changes.

## 1. Executive result

The exact candidate `regex==2026.11.30` passed the complete pinned Unicode 18.0.0 GraphemeBreakTest suite:

- Official cases: **853**
- Passed: **853**
- Failed: **0**
- Skipped: **0**
- Exit code: **0**
- Focused harness/Japanese tests: **13 passed, 0 failed, 0 skipped**

This satisfies the S0V1 candidate-verification gate. It does not, by itself, prove the entire Composition Core or authorize deployment.

## 2. Execution environment

Evidence from the runner artifact:

- OS/platform: `Linux-7.0.0-1020-azure-x86_64-with-glibc2.43`
- Python: `3.13.18`
- Executable: `/opt/hostedtoolcache/Python/3.13.18/x64/bin/python`
- Candidate package: `regex==2026.11.30`
- Installation: runner-local, exact pin, `--no-deps`
- Workflow: manual `workflow_dispatch`; workflow token contents permission read-only; checkout credentials not persisted.

## 3. Test-data provenance and integrity

- Unicode target: **18.0.0**
- UAX #29 revision: **49**
- Header: `GraphemeBreakTest-18.0.0.txt`
- Parsed official cases: **853**
- Source repository: `unicode-org/unicodetools`
- Immutable source commit: `013a5971c6dd7b2129a4048a58a0db38d289f2dd`
- Source path: `unicodetools/data/ucd/18.0.0/auxiliary/GraphemeBreakTest.txt`
- Expected Git blob SHA-1: `75196cefa5ad20776d7737fc9f3a37c53c87c231`
- Actual Git blob SHA-1: `75196cefa5ad20776d7737fc9f3a37c53c87c231`
- Byte count: **137090**
- SHA-256: `b0cf047ee94485bbdc846de2b902f5f8a815f6b674f9d04223cddadd91c9df31`

The workflow retrieved the immutable Unicode Consortium mirror copy because the verification plan pins that source. It verified the Git blob before parsing and execution. No test corpus was added to the repository.

## 4. Exact test evidence

### Focused tests

Command:
```bash
python -m unittest discover -s tests/research/ecp_mc -p "test_*.py" -v
```

Result: **13 tests passed**. Coverage includes Japanese kana/kanji, combining dakuten/handakuten without normalization, half-width kana, duplicate grapheme values, punctuation boundaries, empty input, surrogate preservation, parser behavior, byte hash/header/case-count checks and rejection of wrong headers/counts.

### Full conformance

Command:
```bash
python research_apps/ecp_mc_spikes/unicode_egc_spike.py \
  --grapheme-break-test GraphemeBreakTest-18.0.0.txt \
  --candidate "regex \\X"
```

Recorded JSON result:
```json
{
  "candidate": "regex \\X",
  "passed": 853,
  "failed": 0,
  "skipped": 0,
  "total": 853,
  "first_failures": []
}
```

The workflow separately asserted exact counts and exit code zero. The artifact contains the runtime record, provenance record, focused log, conformance JSON, empty stderr and exit-code file.

## 5. Candidate selection review

**Selected for the isolated ECP-MC research implementation: `regex==2026.11.30`.**

Reasons:
1. Exact release passed all 853 official Unicode 18.0.0 conformance cases in the project's harness.
2. The upstream release documentation states Unicode 18.0.0 support.
3. The release changelog records the prior GB9c regression and its fix before this candidate release.
4. PyPI metadata declares Python `>=3.11` and classifiers for CPython 3.11–3.15. The verified runner used CPython 3.13.18.

Trade-offs and controls:
- PyPI reports one maintainer and no provenance attestation for this release's files. This is a supply-chain limitation, not a conformance failure.
- PyPI's license expression is `Apache-2.0 AND CNRI-Python`; the upstream release includes the combined license text in `LICENSE.txt`. Preserve that license and notices when distributing the dependency. This report is not legal advice.
- Keep the package pinned exactly in the isolated research dependency declaration; do not float to latest.
- Re-run the full Unicode suite when changing the package version, Python major/minor baseline, or segmentation implementation.
- Do not infer machine-readable Unicode version from the package runtime: the harness reports `unicode_version: null`; conformance is established by this exact pinned suite result plus upstream documentation.

PyICU was not installed in this run and was not compared. It is not necessary to block this candidate because the exact candidate met the mandatory 853-case gate. A future replacement must pass the same gate.

## 6. Acceptance matrix

| S0V1 criterion | Result | Evidence |
|---|---|---|
| Exact package identity | PASS | runtime metadata: 2026.11.30 |
| Python/runtime record | PASS | candidate-version.txt |
| Unicode header | PASS | conformance.json |
| 853 parsed cases | PASS | conformance.json |
| Immutable source provenance | PASS | test-data-provenance.txt |
| Git blob integrity | PASS | expected = actual SHA-1 |
| Byte count and SHA-256 | PASS | test-data-provenance.txt |
| Full conformance | PASS | 853/853, zero failures/skips |
| Focused tests | PASS | 13/13 |
| Dependency isolation | PASS | runner-local `--no-deps`; no project dependency changes |
| No protected-system changes | PASS | workflow only checked out and tested authorized branch |
| Candidate maintenance/license review | PASS WITH NOTED RISKS | PyPI metadata and upstream LICENSE.txt reviewed |

## 7. Limitations

- One Linux x86-64 / CPython 3.13.18 environment was exercised. Windows/macOS runtime compatibility is supported by published wheels/classifiers but has not been independently executed in this project.
- No PyICU comparison was performed.
- No runtime integration or performance benchmark was performed.
- The result verifies the candidate's grapheme boundaries against the pinned Unicode conformance corpus; it does not validate linguistic segmentation, Japanese word boundaries, punctuation semantics, or any linguistic correctness.
- Human linguistic review remains not performed. Grammar, Naturalness, Context and Meaning remain Unverified where applicable.

## 8. Decision

**S0V1: PASS FOR CANDIDATE VERIFICATION.**  
**EGC candidate decision: `regex==2026.11.30` selected for isolated research implementation, with exact version pin and re-verification gate.**

This selection does not authorize global dependency changes, protected systems, production runtime, merge or deploy. ECP-MC-3A must continue only inside its approved research allowlist and must pass its own acceptance matrix before ECP-MC-3B.
