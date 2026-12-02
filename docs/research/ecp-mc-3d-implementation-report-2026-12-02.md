# ECP-MC-3D — Implementation and Verification Report

**Date:** 2026-12-03  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Authorization:** [ECP-MC-3D Interoperability Authorization Package](ecp-mc-3d-interoperability-authorization-package-2026-12-02.md)  
**Status at implementation commit:** IMPLEMENTED — REMOTE CI PENDING

## 1. Scope and change control

Implementation follows the exact ECP-MC-3D allowlist. Existing 3A/3B Core APIs, 3C UI, fixtures, application files and protected systems are read-only. No dependency file was changed. No production connection, persistent storage, merge or deployment was added.

## 2. Implemented components

- `models.py`: canonical entity/relation records, opaque canonical identity, revisioned local mappings, scoped-instance descriptors, dependency declarations, adapter manifests, package manifests and operation receipts.
- `manifest.py`: contract, entity-type, direction and capability negotiation; only requested supported capabilities are granted.
- `package.py`: selected-scope export, required dependency closure, explicit external/optional references and explicit PARTIAL package behavior.
- `serialization.py`: deterministic canonical JSON, SHA-256 integrity checksum and strict checksum verification on deserialization.
- `adapter.py`: Adapter protocol and disposable in-memory adapter; validate-only checks identity collisions, dangling required references, entity-type support, relations and declared preservation features. Unsupported extension preservation becomes an explicit loss report. APPEND_AS_NEW creates new local canonical identities and retains source identity/provenance/review status; idempotency keys prevent duplicate retries.
- `registry.py`: connect/disconnect/reconnect negotiation and staged PREPARE → VALIDATE → STAGE → ACTIVATE → VERIFY → COMMIT → FINALIZE replacement. The old adapter remains active on injected failure; a second live adapter cannot silently replace it.
- `operations.py`: VALIDATE_ONLY default, explicit APPEND_AS_NEW, rejection of MERGE/REPLACE_SCOPED/delete, operation receipts, UNKNOWN_OUTCOME and reconciliation.
- `reports.py`: structured validation and loss report records.

## 3. Local verification before repository commit

The implementation was first developed and tested in an isolated scratch workspace using CPython 3.13 and only the Python standard library.

Commands:

```bash
PYTHONPATH=src python -m unittest discover -s tests/research/ecp_mc -p 'test_*.py' -q
python -m compileall -q src/research/ecp_mc
```

The local scratch suite passed 26 focused tests. This is development evidence only; remote CI is the authoritative repository verification. The scratch suite included additional test modules that were consolidated into the repository's single authorized `test_mc_interoperability.py` file before commit. Do not treat the scratch test count as the repository test count.

## 4. Acceptance mapping

| Requirement | Implementation/test coverage |
|---|---|
| MC-29 | `manifest.py`; capability and operation tests in `test_mc_interoperability.py` |
| MC-30 | `registry.py`; disconnect/reconnect test |
| MC-31 | staged replacement and fault injection at each lifecycle stage |
| MC-32 | canonical ID collision reporting and non-mutating validate-only |
| MC-33 | deterministic package round-trip, scoped IDs, multiplicity and provenance |
| MC-34 | opaque extension preservation or explicit loss reporting |
| O-03 | opaque canonical IDs, separate scoped IDs and local mappings |
| O-04 | staged replacement, idempotency and unknown-outcome reconciliation |
| O-05 | required dependency closure and explicit partial export |
| O-06 | separate version fields, checksum verification and extension-loss reporting |

## 5. Deliberate limitations

- Adapters are disposable in-memory research fixtures only; no external Engine or network transport exists.
- Package JSON is a research serialization format, not a released interchange standard.
- MERGE, REPLACE_SCOPED, delete, persistent storage, destructive migration and automatic conflict resolution are unsupported.
- The prototype does not claim semantic equivalence of arbitrary engine payloads. It preserves declared generic record fields and reports unsupported extension preservation.
- No source, review or evaluation status is promoted during transfer.

## 6. Remote CI and final acceptance

The isolated 3D workflow runs the focused ECP-MC suite and full repository regression on the authorized branch and uploads environment/test logs as an artifact. Final acceptance is pending inspection of the actual workflow result. A passing focused suite alone does not close 3D if full regression or evidence checks fail.


## 7. Remote CI verification and acceptance closure — 2026-12-03

**Implementation/test commit:** `56d8b365caf23ddd9fb5515dd8a693a8f3a6f3ee`  
**Final status:** `ACCEPTED_FOR_RESEARCH_ONLY` for the isolated ECP-MC-3D prototype.

### Verified workflows

- **3D interoperability workflow:** [Run 46933063031](https://github.com/hinoki-jp/fixed1/actions/runs/46933063031) — PASS.
  - CPython 3.13.18.
  - Focused ECP-MC suite: **200 tests, 0 failures, 9 skips**. The 9 skips are the Streamlit UI tests intentionally not installed in this core-only job; those UI tests are verified separately below.
  - Full repository regression: **187 tests, 0 failures, 1 explicit optional GiNZA integration skip**.
  - Evidence artifact: [15636300268](https://github.com/hinoki-jp/fixed1/actions/runs/46933063031/artifacts/15636300268).

- **3A/3B Core regression:** [Run 46933063017](https://github.com/hinoki-jp/fixed1/actions/runs/46933063017) — both `test-core` and full repository regression PASS.

- **3C isolated UI regression:** [Run 46933063020](https://github.com/hinoki-jp/fixed1/actions/runs/46933063020) — PASS.
  - Focused ECP-MC + UI suite: **200 tests, 0 failures, 0 skips**.
  - Full repository regression: **187 tests, 0 failures, 1 explicit optional GiNZA integration skip**.
  - Evidence artifact: [15635935411](https://github.com/hinoki-jp/fixed1/actions/runs/46933063020/artifacts/15635935411).

### Final acceptance mapping

MC-29–MC-34 and O-03–O-06 are covered by the passing focused suite. In particular, the final suite includes:
- actual export from a source In-Memory Adapter and validate/import into a second target adapter, including relation remapping;
- source scoped-instance identity and duplicate grapheme multiplicity preservation;
- old local mappings retained as HISTORICAL when APPEND_AS_NEW creates a new destination identity;
- canonical ID collision abort before mutation;
- disconnect/reconnect with canonical records retained;
- fault injection at every staged adapter replacement phase, retaining the old active adapter;
- explicit partial-package rejection, required dependency closure and loss reports;
- versioned migration planning with immutable source package evidence.

### Acceptance boundary

This closes **3D Research-only prototype acceptance**, not production interoperability. No production adapter, external network, persistent store, MERGE, REPLACE_SCOPED, delete, automatic conflict resolution, migration execution, or 3E transformation is included. ECP-MC-3E remains separately gated.
