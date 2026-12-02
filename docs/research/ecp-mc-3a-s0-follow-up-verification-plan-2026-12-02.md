# ECP-MC-3A-S0V1 — Unicode 18.0.0 Full-Conformance Verification Plan

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Status:** `PROPOSED — ATTEMPTED; BLOCKED BEFORE CANDIDATE INSTALLATION`  
**Prior gate:** ECP-MC-3A-S0 = `CLOSED_WITH_NO_GO`  
**Not an authorization for:** ECP-MC-3A implementation, dependency adoption, UI/runtime, or any protected game-system change.

---

## 1. Purpose

S0 established the normative target as Unicode 18.0.0 / UAX #29 Revision 49 and rejected the locally available `regex 2026.5.9` implementation for that target. S0 identified `regex 2026.11.30` as the next candidate worth verifying, but did not install that exact release or run the complete official Unicode test suite against it.

S0V1 is a narrowly bounded follow-up intended to answer one question only:

> Does the exact pinned Python package `regex==2026.11.30` pass all 853 cases in the pinned Unicode 18.0.0 GraphemeBreakTest using the research harness?

It does not select a library, approve a dependency, or authorize Composition Core.

## 2. Evidence baseline

- Normative specification: Unicode 18.0.0 / UAX #29 Revision 49.
- Official test-data filename/header: `GraphemeBreakTest-18.0.0.txt`.
- Expected cases: **853**.
- Pinned source: Unicode Consortium `unicodetools` repository, commit `013a5971c6dd7b2129a4048a58a0db38d289f2dd`, path `unicodetools/data/ucd/18.0.0/auxiliary/GraphemeBreakTest.txt`.
- Reported Git blob SHA-1: `75196cefa5ad20776d7737fc9f3a37c53c87c231`.
- Normative UAX: https://www.unicode.org/reports/tr29/tr29-49.html
- Versioned official data endpoint: https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt

The test-data file must not be replaced by a draft, latest/unversioned, or different Unicode-version file. Do not add the corpus file to this project repository.

## 3. Exact execution boundary

### Allowed for S0V1, if separately authorized

- Create and remove a disposable virtual environment outside the project environment.
- Install only the exact candidate package into that disposable environment: `regex==2026.11.30`.
- Retrieve the exact pinned Unicode 18.0.0 test-data bytes.
- Run the existing research-only EGC harness and its focused tests.
- Record environment, package version, test-data provenance/hash, command, and full results.
- Produce a verification report under `docs/research/` only if that report path is included in the final execution authorization.

### Explicitly excluded

- No project/global dependency or lockfile changes.
- No changes to `requirements.txt`, application entry points, game systems, Sentence Engine, Dictionary Engine, CTF, Player Data, or existing runtime.
- No Character Token runtime bank, Composition Core, Player-facing behavior, persistence, UI, import/export, or engine integration.
- No external corpus acquisition or import under ECP-1.
- No `jitendex.db`, CT-5, merge, or deploy.
- No automatic promotion from test pass to library approval or implementation authorization.

## 4. Required environment record

The verification report must record:

1. OS and architecture.
2. Python version and executable path.
3. Exact installed `regex` package version, confirmed at runtime through package metadata.
4. Any relevant runtime/platform details that affect reproducibility.
5. The exact Unicode test-data source commit/path.
6. File header, parsed case count, byte count, SHA-256 of the actual downloaded bytes, and reported upstream Git blob SHA-1.
7. Whether the test data was obtained from the versioned Unicode endpoint or the pinned Unicode Consortium mirror; explain any deviation.

Do not infer the Unicode data version solely from the package release date. Retain the upstream documentation/source evidence that states Unicode 18.0.0 support.

## 5. Required commands

Commands below are illustrative; use the platform-appropriate executable paths while preserving the exact package pin and recording the final commands.

### Create an isolated environment

```bash
python -m venv .venv-ecp-s0v1
```

### Install the exact candidate inside that environment

```bash
python -m pip install --disable-pip-version-check regex==2026.11.30
python -c "import importlib.metadata; print(importlib.metadata.version('regex'))"
```

The reported version must be exactly `2026.11.30`. If it differs, stop.

### Run focused harness tests

```bash
python -m unittest discover -s tests/research/ecp_mc -p "test_*.py" -v
```

### Run the full official Unicode 18.0.0 suite

```bash
python research_apps/ecp_mc_spikes/unicode_egc_spike.py \
  --grapheme-break-test PATH_TO_PINNED_GraphemeBreakTest.txt \
  --candidate "regex \X"
```

The hardened harness must reject an unexpected header or a case count other than 853 before segmentation begins. Its JSON output records SHA-256 and byte count of the exact file bytes, as well as pass/fail/skipped/total and the first failing cases.

## 6. Acceptance criteria

All criteria are mandatory:

| Criterion | Required result |
|---|---|
| Runtime package identity | Exactly `regex==2026.11.30` |
| Test-data header | `GraphemeBreakTest-18.0.0.txt` |
| Parsed official case count | 853 |
| Test-data provenance | Pinned Unicode 18.0.0 source; immutable commit/path recorded |
| Test-data integrity | SHA-256 and byte count recorded for actual bytes |
| Full conformance | **853 passed / 0 failed / 0 skipped** |
| Japanese-focused tests | All pass |
| Source preservation | No silent normalization or source rewrite |
| Dependency isolation | No project/global dependency changes |
| Scope | No runtime, UI, game or protected-system changes |

Any failed case, skipped case, wrong version, wrong test-data header/count, unverified test-data provenance, or environment drift means **NO-GO**. Do not waive GB9c failures as “out of scope”.

## 7. Result interpretation

- **PASS FOR CANDIDATE VERIFICATION:** only if every criterion in Section 6 is satisfied.
- **NO-GO:** any criterion fails or cannot be evidenced.
- A candidate verification pass is not a final library selection. The Project Owner must review dependency maintenance, compatibility, licensing, runtime footprint and project integration risks separately.
- Only after a separate library decision may a separate ECP-MC-3A implementation authorization be considered.
- ECP-MC-3A remains blocked until both the verification evidence and explicit implementation authorization exist.

## 8. Current state and decision required

Current state remains:

- S0: `CLOSED_WITH_NO_GO`.
- `regex 2026.5.9`: rejected for Unicode 18.0.0.
- `regex 2026.11.30`: promising, not tested in the required full Python run.
- No library selected; no dependency approved.
- ECP-MC-3A: **MUST NOT START**.

This document is a prepared verification protocol. It is not evidence that S0V1 has run, and it is not an authorization to start ECP-MC-3A.



## 9. Proactive execution attempt — blocked by environment network

A disposable environment was created outside the repository and the exact installation command was attempted:

```bash
python -m venv /mnt/data/ecp_s0v1_venv
/mnt/data/ecp_s0v1_venv/bin/python -m pip install --disable-pip-version-check regex==2026.11.30
```

The package-index request failed repeatedly with DNS/network resolution errors (`Temporary failure in name resolution`). Pip consequently reported that it could not find a matching distribution; this is an environment-access failure and **must not** be interpreted as evidence that the release does not exist.

- The disposable environment was removed after the failed install.
- `regex==2026.11.30` was not installed.
- No official test-data file was downloaded in this attempt.
- No full 853-case conformance run was performed.
- No project dependency, source, application or protected file was changed by this attempt.

**S0V1 execution result: BLOCKED BEFORE CANDIDATE INSTALLATION — NOT RUN.** A network-enabled controlled environment or an owner-provided verified package artifact and test-data artifact is required to continue. All acceptance criteria in Section 6 remain unproven.


## 10. GitHub Actions execution configuration

The Project Owner approved using a GitHub-hosted ephemeral runner for S0V1. A manual-only workflow has been added:

- Workflow: `.github/workflows/ecp-mc-s0v1-unicode-egc.yml`
- Trigger: `workflow_dispatch` only; no push, pull-request, schedule, or automatic trigger.
- Runner: `ubuntu-latest`, with Python 3.13 configured for this job.
- Candidate: exact `regex==2026.11.30`, installed only in the runner environment with `--no-deps`.
- Test data: downloaded from the immutable Unicode Consortium `unicodetools` commit/path recorded in Section 2; Git blob SHA-1 is checked before parsing or execution.
- Gates: exact package version, exact test-data blob, Unicode 18.0.0 header, 853 parsed cases, focused research tests, and 853/853 full conformance with zero failures and zero skips.
- Evidence: candidate/runtime metadata, source provenance and hashes, focused test log, conformance JSON, stderr, and exit code are uploaded as a 30-day workflow artifact, including on failed runs where files exist.
- Permissions: workflow token is read-only for repository contents; checkout credentials are not persisted; third-party actions are pinned to commit SHAs.

The workflow file is configuration only. Its creation does not mean the workflow has been dispatched or that S0V1 has run. The GitHub Actions connector available for this session supports reading workflow runs and logs but does not expose a workflow-dispatch write operation. Therefore, the first run must be started by the repository owner from the Actions page using **Run workflow** on branch `study/japanese-example-corpus-pipeline`. Once a run exists, its status, job steps, logs, and artifact metadata can be inspected.

**Current S0V1 execution state remains: READY FOR MANUAL DISPATCH — NOT YET RUN.** No candidate conformance result is claimed.


## 11. Superseding execution result — 2026-12-02

The manual GitHub Actions run completed successfully. The exact evidence is recorded in [S0V1 Unicode 18.0.0 Verification Report](ecp-mc-3a-s0v1-unicode-egc-verification-report-2026-12-02.md).

- Run ID: `46882011642`; result: SUCCESS.
- Candidate: `regex==2026.11.30`; runtime Python `3.13.18`.
- Pinned test-data Git blob: expected and actual `75196cefa5ad20776d7737fc9f3a37c53c87c231`.
- Test-data SHA-256: `b0cf047ee94485bbdc846de2b902f5f8a815f6b674f9d04223cddadd91c9df31`; bytes: `137090`.
- Focused tests: 13 passed, 0 failed, 0 skipped.
- Official Unicode 18.0.0 conformance: **853 passed, 0 failed, 0 skipped**; exit code 0.
- Artifact ID: `15604055546`.

**Superseding status: S0V1 = PASS_FOR_CANDIDATE_VERIFICATION.** The candidate is selected for isolated ECP-MC research implementation at the exact pinned version. This is not permission to change global dependencies or protected runtime systems. It does not establish Japanese word segmentation or linguistic correctness. The implementation must retain a re-verification gate on any candidate/version/runtime change.
