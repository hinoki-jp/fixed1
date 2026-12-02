# ECP-MC-3D — Engine Interoperability Research Prototype Authorization Package

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Predecessors:** ECP-MC-3A and ECP-MC-3B ACCEPTED_FOR_RESEARCH_ONLY; ECP-MC-3C implemented and CI-verified for isolated Research-only use  
**Design authority:** `docs/research/engine-interoperability-contract.md` (ECP-MC-2B), especially MC-29–MC-34 and O-03–O-06  
**Status:** ACCEPTED_FOR_RESEARCH_ONLY — IMPLEMENTED AND CI-VERIFIED

## เครื่องมือนี้ทำอะไรได้ และตัวอย่างการเชื่อมต่อ

**3D** มีหน้าที่ทำให้ Engine ต่างตัวแลกเปลี่ยนข้อมูลกันผ่านสัญญากลาง แทนการอ่านหรือแก้ฐานข้อมูลภายในของกันและกันโดยตรง

**ตัวอย่าง:** Engine A ส่ง Dialogue/Turn/Context Snapshot ออกมาเป็น Canonical Exchange Package จากนั้น Adapter ของ Engine B ตรวจว่าอ่าน contract version นี้ได้ รองรับ Entity type เหล่านี้หรือไม่ และรักษา Canonical ID, revision, relation และ provenance ได้ครบหรือไม่

ผลจากการตรวจอาจเป็น:
- `VALIDATE_ONLY: SUCCESS` — Package ผ่านการตรวจและยังไม่มีการเขียนข้อมูล
- `VALIDATE_ONLY: REJECTED` — พบข้อมูลอ้างอิงที่ขาด, ID ชนกัน, contract ไม่รองรับ หรือข้อมูลบางส่วนรักษาไว้ไม่ได้ พร้อมรายงานสาเหตุ
- `APPEND_AS_NEW: SUCCESS` — ใน In-memory research adapter สร้างข้อมูลปลายทางเป็นรายการใหม่ พร้อมเก็บ mapping กลับไปยังต้นทาง

**ผลลัพธ์ที่คาดหวังเมื่อใช้กับ Engine จริงในอนาคต:** Engine ปลายทางได้รับข้อมูลที่ตรวจสอบแล้วและรู้ที่มาของข้อมูลทุกชิ้น โดยไม่มีการเลื่อนสถานะ Review/Evaluation หรือเปลี่ยนข้อมูลต้นทางโดยเงียบ ๆ

**ข้อจำกัดสำคัญ:** ตัวอย่าง Engine A และ B ข้างต้นอธิบายรูปแบบการเชื่อมต่อ ส่วน implementation ปัจจุบันใช้ In-memory research adapters เท่านั้น ยังไม่มี Adapter ของ Engine ภายนอกหรือการเชื่อมผ่าน Network และการอนุญาต 3D ไม่ได้อนุญาตให้เชื่อมเข้ากับระบบเกมหรือฐานข้อมูล Production

## 1. Owner decision and purpose

The Project Owner instructed on 2026-12-02 to continue the next foundation milestone and stated that it is approved in principle. This package records the next staged milestone as **ECP-MC-3D — Engine Interoperability Research Prototype**.

This authorization is limited to the exact allowlist in Section 6 and the research-only behavior in this package. It does not authorize production integration, real external Engine connections, persistence, import into existing application/gameplay systems, merge, deployment, or ECP-MC-3E.

The purpose is to prove that accepted 3A Composition and 3B Dialogue/Context data can cross a versioned canonical exchange boundary without coupling consumers to source internals, losing identity/provenance, silently dropping unsupported information, or promoting review/evaluation status.

## 2. Preconditions

- 3A Composition Core is ACCEPTED_FOR_RESEARCH_ONLY.
- 3B Dialogue/Context Core is ACCEPTED_FOR_RESEARCH_ONLY.
- 3C is isolated and Research-only; its UI is not an Engine and must not become an implicit import/export endpoint.
- ECP-MC-2B Engine Interoperability Contract is the normative design baseline.
- O-03–O-06 are closed for design; runtime evidence is still required.
- Work remains on `study/japanese-example-corpus-pipeline`.

## 3. Implementation objective

Build an isolated, deterministic, in-memory exchange prototype with:

1. Versioned canonical exchange models and an adapter manifest.
2. Opaque issuer-namespaced canonical IDs, engine/adapter-scoped local IDs, revisioned mappings, and explicit scoped-instance descriptors.
3. Capability negotiation before operations; unsupported capabilities must be rejected before mutation.
4. Canonical exchange package creation, deterministic serialization, integrity checks, dependency closure, and explicit external/unresolved references.
5. Import validation with `VALIDATE_ONLY` as the default and `ABORT_WITH_REPORT` as the default conflict policy.
6. A narrowly scoped `APPEND_AS_NEW` path only for the disposable in-memory research adapter, to prove round-trip behavior. It must retain source identity/mapping and must never write to disk or a production Engine.
7. Adapter connect/disconnect/reconnect and staged replacement lifecycle, including unknown-outcome and recovery states.
8. Explicit validation, loss, unresolved-reference, migration and operation reports.
9. Tests for MC-29–MC-34 and O-03–O-06 invariants, including fault injection.

## 4. Initial supported data scope

The first prototype may exchange only research snapshots and records already owned by accepted ECP-MC-3A/3B modules:

- Composition workspace/submission snapshot, Character Token instances, punctuation instances, source Blueprint/item references, grouping/order and reconstruction provenance.
- Dialogue, Turn, Segment and immutable submission snapshot.
- Context Item, Status Event, Context Snapshot/Delta, participant-scoped knowledge relations.
- Context Bridge, Dialogue Thread/Branch, Reusable Knowledge Candidate and Pattern Review Evidence.
- Evaluation contract/status records, preserving each dimension and its exact review status.

The prototype must not assume that all of these types are writable by every adapter. Each adapter manifest must declare entity-type-specific read/write capabilities and preservation features. No new linguistic or factual claims may be created by exchange.

## 5. Mandatory invariants and default behavior

### Identity and provenance
- Canonical IDs are opaque and issuer/namespace-scoped; never derive them from visible text, grapheme, sentence content or hash-of-content alone.
- Local IDs are scoped by Engine and Adapter identity/version (or explicit epoch); they are never substituted for canonical IDs.
- Duplicate graphemes and duplicate-looking records remain distinct instances when their source identities differ.
- Character Token instance IDs remain scoped to their session + fixture revision; export includes scope and mapping to Blueprint/source item. Import may create new local instance IDs but must preserve source scoped IDs and provenance.
- Preserve revisions, relations, multiplicity, source references, review status and all four independent evaluation dimensions.
- Transfer must never promote AI_REVIEWED_RESEARCH_ONLY, NEEDS_REVIEW, UNVERIFIED, PROPOSED or other source states to APPROVED/CONFIRMED.

### Package and dependency closure
- Manifest declares package format, canonical contract, producer Engine/Adapter versions, export scope, included IDs, dependency closure, external references, provenance policy and integrity metadata.
- Required dependencies are included or export fails by default. Optional/external/unresolved references are distinguished.
- Partial export is explicitly marked PARTIAL and lists every omitted required reference; it must not be labelled complete.
- Source packages are immutable. Migration produces a separate package and report.

### Import and failures
- Default mode: `VALIDATE_ONLY`; it must be non-mutating.
- Default conflict behavior: `ABORT_WITH_REPORT`; no last-write-wins, overwrite, implicit merge, deduplication or identity aliasing.
- Only `APPEND_AS_NEW` may be exercised as a write path, and only against the disposable in-memory adapter used by tests. `MERGE`, `REPLACE_SCOPED`, delete, persistent writes and external side effects are unsupported and must be rejected explicitly.
- Every write-like operation has operation ID and idempotency key. Duplicate retries must reconcile or return the prior receipt, not create duplicates.
- Indeterminate outcomes are `UNKNOWN_OUTCOME`; non-idempotent retry is blocked pending reconciliation.
- Adapter replacement follows PREPARE → VALIDATE → STAGE → ACTIVATE → VERIFY → COMMIT → FINALIZE. The previous adapter remains active until verified commit. Failed verification retains the old adapter and mapping history.
- Disconnect does not delete packages, canonical identities, mappings or receipts.

### Unknown fields and versions
- Declare package, canonical schema, adapter contract, Engine, Adapter and migration-policy versions separately.
- Preserve unknown namespaced extensions opaquely only when safe and explicitly supported; otherwise emit a loss report or reject before mutation.
- Unsupported future major versions reject before mutation.
- Never claim loss-free or semantic equivalence unless all required preservation assertions pass.

## 6. Exact implementation file allowlist

Only the following paths are authorized for ECP-MC-3D implementation. Existing 3A/3B/3C files are read-only dependencies.

```
src/research/ecp_mc/
  exchange/
    __init__.py
    models.py
    manifest.py
    package.py
    serialization.py
    adapter.py
    registry.py
    operations.py
    reports.py

tests/research/ecp_mc/
  test_exchange_models.py
  test_exchange_manifest.py
  test_exchange_package.py
  test_exchange_serialization.py
  test_exchange_adapter.py
  test_exchange_registry.py
  test_exchange_operations.py
  test_mc_interoperability.py
  test_exchange_fault_recovery.py

.github/workflows/
  ecp-mc-3d-tests.yml

docs/research/
  ecp-mc-3d-interoperability-authorization-package-2026-12-02.md
  ecp-mc-3d-implementation-report-2026-12-02.md
```

No other path is implicitly authorized. If an essential implementation requires a new path, a changed existing Core API, a new dependency, or a change to this contract, stop and record a scope amendment before editing.

## 7. Architecture constraints

- Exchange logic is isolated under `src/research/ecp_mc/exchange/`; do not add it to Composition, Dialogue, Context or UI modules.
- Engine-specific behavior belongs behind an Adapter Protocol. The exchange package must not import private implementation details from another Engine.
- Initial adapters are test-only in-memory adapters. No production adapter, plugin loader, network transport, database adapter or filesystem persistence.
- 3A/3B APIs and records are consumed read-only. Do not duplicate composition, context lifecycle, dependency invalidation, referent resolution or evaluation logic.
- 3C UI is not modified and does not own exchange state.
- No global dependency changes. Reuse the existing research-only environment and pinned dependencies.
- No external corpus, Jitendex, `jitendex.db`, CT-5, Player Data, login, score persistence or gameplay integration.

## 8. Acceptance matrix

| ID | Required evidence |
|---|---|
| MC-29 | Manifest negotiation grants only compatible capabilities; incompatible write is rejected before mutation. |
| MC-30 | Disconnect preserves packages, canonical data, mappings and receipts; in-flight operation outcome is explicit. |
| MC-31 | Replacement is staged; old adapter remains active until verified commit; failed verification recovers without deleting mappings. |
| MC-32 | Canonical/local ID collisions are reported in validate-only; any attempted write aborts by default. |
| MC-33 | Export/import round trip through two in-memory adapters preserves the declared structural semantics, scoped IDs, multiplicity, mappings and provenance, or emits a precise loss report. |
| MC-34 | Unsupported fields/extensions are opaque-preserved only when declared safe; otherwise loss/rejection is explicit before mutation. |
| O-03 | Opaque issuer-namespaced canonical IDs and revisioned local mappings; no text-derived identity or silent alias. |
| O-04 | Staged replacement/reconnect, idempotency, UNKNOWN_OUTCOME reconciliation and fault recovery. |
| O-05 | Required dependency closure; missing required reference blocks complete export; partial export is explicit. |
| O-06 | Separate version domains, explicit migration reports, immutable source package and safe unknown-field handling. |

Additional tests must cover duplicate graphemes, scoped Character Token IDs, provenance, review/evaluation status non-promotion, idempotent retry, stale source revisions, malformed packages, checksum mismatch and adapter fault injection at every replacement stage.

## 9. Test and evidence protocol

The milestone is not accepted merely because code or tests exist. The final report must include:
- Exact added/modified/deleted file comparison against the approved baseline.
- Commands actually run and Python/dependency versions.
- Focused ECP-MC-3D tests: total/passed/failed/skipped.
- Existing 3A/3B regression and full repository regression results.
- Acceptance matrix mapping every MC-29–MC-34 and O-03–O-06 requirement to test/evidence.
- CI run URLs and downloadable evidence artifacts.
- Fault-injection results and recovery behavior.
- Known limitations, unsupported operations, and all remaining Unverified items.

Use a branch-scoped, read-only-permission workflow. Do not add a workflow to `main`, merge, deploy or publish.

## 10. Explicit non-goals and stop conditions

Not included:
- Production Engine adapters, real network connections, external services or plugin loading.
- Import/export to Sentence Engine, Dictionary Engine, Game Engine, Player Data or any production database.
- Persistent package storage, filesystem save/load workflows, cloud sync or analytics.
- `MERGE`, `REPLACE_SCOPED`, delete, automatic conflict resolution or destructive migration.
- ECP-MC-3E Dialogue-to-Article transformation.
- External corpus acquisition/import or source/license gate bypass.
- Any change to `app.py`, `gameplay_test_app.py`, `prototype_app.py`, Gameplay Test Lab, SentenceData v2, Sentence Engine, Dictionary Engine, Scenario v1 or existing gameplay modules.
- Merge/deployment or production integration.

Stop and return to the Project Owner if the allowlist is insufficient, a 3A/3B API change appears necessary, a new dependency is required, preservation cannot be demonstrated, or a test would require promoting review/evaluation/source status.

## 11. Authorization record

**Owner instruction (2026-12-02):** proceed with the next foundation milestone; approval is granted in principle.

**Scope interpretation:** this package defines that next milestone as ECP-MC-3D, the dependency-appropriate foundation for future Engine exchange. The authorization covers only the exact allowlist and research-only constraints above. ECP-MC-3D implementation may begin after this package is committed and the repository baseline is rechecked. No 3E or production integration authorization is implied.

**Current implementation status:** NOT STARTED.  
**Current acceptance status:** NOT EVALUATED.


## 12. Final implementation and acceptance closure — 2026-12-03

**Status:** `ACCEPTED_FOR_RESEARCH_ONLY`.

- Implementation/test commit: `56d8b365caf23ddd9fb5515dd8a693a8f3a6f3ee`
- 3D isolated workflow: [Run 46933063031](https://github.com/hinoki-jp/fixed1/actions/runs/46933063031) — PASS; focused suite 200 tests, 0 failures, 9 expected UI skips; full repository regression 187 tests, 0 failures, 1 optional GiNZA skip.
- 3A/3B Core regression: [Run 46933063017](https://github.com/hinoki-jp/fixed1/actions/runs/46933063017) — PASS.
- 3C UI regression: [Run 46933063020](https://github.com/hinoki-jp/fixed1/actions/runs/46933063020) — PASS; focused suite 200 tests, 0 failures, 0 skips; full repository regression 187 tests, 0 failures, 1 optional GiNZA skip.
- 3D evidence artifact: [15636300268](https://github.com/hinoki-jp/fixed1/actions/runs/46933063031/artifacts/15636300268).
- Detailed results and MC-29–MC-34 / O-03–O-06 evidence mapping: [ECP-MC-3D Implementation Report](ecp-mc-3d-implementation-report-2026-12-02.md).

Acceptance includes two-adapter transfer, relation remapping, scoped instance identity and multiplicity, historical mapping retention, collision abort, dependency closure/partial package rejection, explicit loss reporting, idempotent retry, unknown-outcome reconciliation, disconnect/reconnect, staged replacement fault recovery and versioned immutable-source migration planning.

This closes only the isolated research prototype. It does not authorize real Engine adapters, network connections, persistence, MERGE, REPLACE_SCOPED, delete, migration execution, production integration, merge/deploy or ECP-MC-3E.
