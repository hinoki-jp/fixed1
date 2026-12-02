# ECP-MC-3A — Composition Core Implementation and Acceptance Report

**Date:** 2026-12-02  
**Status:** ACCEPTED FOR RESEARCH-ONLY USE — 3B HANDOFF READY  
**Research branch:** `study/japanese-example-corpus-pipeline`  
**Latest fully tested code commit:** `5fd832565a189233e8e16a2f4f22c734d6ecd539`

## เครื่องมือนี้ทำอะไรได้ และตัวอย่างผลลัพธ์

**3A Composition Core** คือเครื่องมือสำหรับนำ Character Token ที่มีอยู่แล้วมาจัดเรียงเป็นคำหรือประโยค โดยรักษาตัวตนของ Token แต่ละชิ้นไว้ ไม่ใช่ระบบตัดคำ ไม่ใช่ Dictionary และไม่ใช่ระบบตรวจไวยากรณ์

**ตัวอย่างจาก Pilot ที่ใช้ทดสอบจริง**

ข้อมูลต้นทางมี Pattern:

`明日、図書館へ行きませんか。`

3A สามารถโหลด Blueprint ของ Pattern นี้เป็น Character Token instances และเครื่องหมายวรรคตอนที่แยกเป็นคนละรายการ จากนั้นให้จัดเรียงผ่าน Word-first หรือ Sentence-first และสร้างผลลัพธ์มาตรฐานเดียวกันได้:

`明日、図書館へ行きませんか。`

ผลตรวจจาก Blueprint จริงครอบคลุม 13 Candidate Patterns, 15 Utterance Segments, 177 Character Token instances และเครื่องหมายวรรคตอนแยก 24 instances โดยการประกอบกลับตรงกับต้นฉบับครบทั้ง 13 Patterns ทั้งนี้เป็นการยืนยันความถูกต้องของการแบ่งและประกอบตาม Blueprint ไม่ใช่การรับรองว่าประโยคเหล่านั้นถูกไวยากรณ์หรือเป็นคำตอบที่อนุมัติแล้ว

**เมื่อนำไปเชื่อมกับเครื่องมืออื่น**

- **3A → 3B Dialogue Session:** ส่ง ReconstructionResult ที่ประกอบเสร็จแล้วเข้า Dialogue Session เพื่อบันทึกเป็น Submission ของ Turn นั้น พร้อม Speaker, Segment, revision และ provenance จากนั้น 3B สามารถแสดง Submission ใน Dialogue History ได้
- **3A → 3C Research UI:** หน้า Streamlit เรียก API ของ 3A เพื่อให้ผู้ทดลองเลือก Token, จัดกลุ่ม, วางเครื่องหมายวรรคตอน สลับโหมด และดูประโยคที่ประกอบได้ โดย UI ไม่เขียนกติกาการประกอบซ้ำเอง
- **3A/3B → 3D Exchange:** ส่ง Snapshot และข้อมูลที่เกี่ยวข้องออกเป็น Canonical Exchange Package เพื่อให้ Adapter อีกฝั่งตรวจสอบและรับข้อมูลได้ โดยไม่ทำให้ ID และ provenance สูญหาย

**ผลลัพธ์ที่คาดหวังเมื่อเชื่อมครบ:** ผู้ทดลองเริ่มจาก Token instances ใน Blueprint จัดเรียงจนได้ข้อความญี่ปุ่น ส่งผลการประกอบเข้า Dialogue Session และเปิดดูย้อนหลังได้ โดยยังตรวจกลับได้ว่าแต่ละส่วนมาจาก Token, Pattern และ Segment ใด

**ขอบเขตที่ต้องไม่เข้าใจผิด:** ตัวอย่างข้างต้นเป็นการจัดเรียงจาก Blueprint ที่เตรียมไว้แล้ว ไม่ใช่การรับประโยคใด ๆ แล้วแบ่งเป็น Token อัตโนมัติ และไม่ใช่การสุ่ม Token ลงกระดานเกมหรือระบบ CTF การเชื่อมกับระบบเกมจริงยังไม่ได้รับอนุมัติในขอบเขตนี้

## 1. Acceptance summary

ECP-MC-3A Composition Core has passed its current implementation and source-level acceptance review for isolated research use.

- Latest CI: [Run #40](https://github.com/hinoki-jp/fixed1/actions/runs/46890153141)
- Tested commit: `5fd832565a189233e8e16a2f4f22c734d6ecd539`
- Runtime: Python 3.13.18, Ubuntu Linux
- Research dependency: exact `regex==2026.11.30`
- `compileall`: PASS
- Test suite: **58 passed, 0 failed, 0 skipped**
- Artifact: `ecp-mc-3a-core-test-evidence`
- Artifact SHA-256: `a630b6d30930d31dc25232b5dfccfe09907017d641aaa7fd4c77b57d3d8965b5`
- Artifact was downloaded and its test log inspected.

This is a research-only acceptance. It is not approval for production/runtime/player-facing use, linguistic correctness, or integration with protected game systems.

## 2. Implemented Composition Core

The isolated package is under `src/research/ecp_mc/` and includes:

- Research fixture loading and structural validation
- Version-pinned Unicode EGC segmentation through `regex==2026.11.30`
- Character Token inventory with distinct instance identity
- Separate Punctuation instances and explicit placement lifecycle
- Immutable Composition Workspace with revision preconditions
- Word-first grouping and Sentence-first linear construction
- Explicit Group/Ungroup and mode switching without inferred boundaries
- Atomic operations and last-valid-snapshot preservation
- Shared normalized reconstruction output with Turn, Speaker, Pattern, Segment and provenance metadata

Character Token instance identity is distinct from visible grapheme value. Duplicate graphemes remain separate instances. Source roles remain task-scoped and are never inferred from Pattern labels.

The research dependency is isolated in `requirements-ecp-mc-research.txt`; no global or production requirements were changed.

## 3. Actual Pilot and Character Token Blueprint integration

The initial test harness used a synthetic fixture. Source-level review found that this did not prove compatibility with the actual approved research Blueprint. A dedicated adapter was therefore added:

`load_character_token_blueprint(blueprint_path, pilot_path)`

It joins the approved Character Token Blueprint to the Pilot using explicit Pattern, Turn and Dialogue IDs. It does not infer source roles or segment boundaries.

The latest integration test verifies:

| Source artifact | Verified result |
|---|---:|
| Candidate Patterns | 13 |
| Utterance Segments | 15 |
| Character Token instances | 177 |
| Separate punctuation instances | 24 |
| Multi-segment Patterns | 2 |
| Pattern reconstruction | Exact for all 13 |

The adapter additionally verifies:
- Each ordered element matches the selected EGC segmentation policy without normalization.
- Character and punctuation IDs are preserved from the source Blueprint.
- Each element's Segment provenance matches the Segment that contains it.
- Global Pattern sequence indices and segment-local UTF-16 offsets match the source data.
- Segment IDs, order, text and communicative functions are retained from the Pilot.
- Source Blueprint and Pilot bytes are content-addressed into the fixture revision.
- Original source role `UNASSIGNED_PENDING_ROLE_REVIEW` is retained as provenance while the operational role remains `UNASSIGNED`.

The source Blueprint's original Intl.Segmenter runtime Unicode version remains unknown. The adapter revalidates its exact Japanese source sequences using the selected pinned research segmentation policy; this does not retroactively certify the original generator.

## 4. Unicode evidence

S0V1 independently verified the exact candidate `regex==2026.11.30` against the pinned official Unicode 18.0.0 GraphemeBreakTest data:

- 853 passed
- 0 failed
- 0 skipped
- Exact source commit, Git blob SHA, byte count and SHA-256 were recorded in the S0V1 evidence artifact.

The 3A suite also tests Japanese combining marks, half-width kana, punctuation boundaries, duplicate grapheme values, malformed surrogate handling, and exact no-normalization behavior.

The official 853-case conformance result is separate from the 58-test Composition Core run.

## 5. Latest CI evidence and correction history

- First run `46884624647`: 50 passed, 1 error. The serializer omitted the `patterns` key. Corrected.
- Corrected run `46885368214`: 51/51 passed.
- Model-boundary review found that direct `CharacterTokenInstance` construction did not enforce exactly one EGC. The model was hardened and regression tests added.
- The first new regression run exposed an incorrectly escaped test literal; corrected.
- Actual Blueprint integration then exposed two source-fixture assumptions:
  - The source includes an explicit ellipsis `…`, which must be preserved as punctuation under O-14.
  - UTF-16 offsets are segment-local, not utterance-global.
- The validator/adapter were corrected to preserve the source ellipsis and verify offsets relative to each explicit Segment.
- Latest Run #40 passed **58/58** after these corrections.

Intermediate failed runs were retained in GitHub Actions; the final acceptance is based on Run #40 and its artifact, not on the earlier runs.

## 6. Acceptance matrix

| Acceptance area | Evidence | Result |
|---|---|---|
| MC-01 character-by-character construction | placement and reconstruction tests | PASS |
| MC-02 explicit grouping | Group/Ungroup identity and order tests | PASS |
| MC-03 Sentence-first construction | Sentence-first workspace and integration tests | PASS |
| MC-04 normalized output parity | Word-first/Sentence-first parity test | PASS |
| MC-05 separate punctuation | explicit placement, move/remove and reconstruction tests | PASS |
| MC-06 duplicate grapheme identity | duplicate instance tests and actual Blueprint | PASS |
| MC-07 Required/Alternative/Decoy scope | explicit positive role tests; no inference from labels | PASS |
| MC-41–43 identity, location, Group/Ungroup | workspace validator and operation tests | PASS |
| MC-44–45 output parity and mode switching | parity and punctuation round-trip tests | PASS |
| MC-46 incomplete submission | draft retained; no Wrong verdict | PASS |
| MC-47 submitted revision immutability | submitted workspace snapshot and provenance remain unchanged after learner confirmation | 3A boundary PASS; session-history collection is 3B |
| MC-48 stale revision rejection | stale operation and stale learner-confirmation tests | PASS |
| MC-49 failed operation atomicity | failed operation leaves last valid snapshot unchanged | PASS |
| MC-50 Unicode EGC policy | S0V1 official 853/853 plus 3A EGC tests | PASS |
| MC-51 multi-segment provenance | all 13 actual Patterns; all 15 Segments; exact reconstruction; stable IDs/functions/Turn identity | PASS |

### MC-47 boundary

Composition Core supplies immutable submitted Workspace revisions and provenance. The Dialogue Session's transient history collection and the rule that learner confirmation does not promote Context Items belong to ECP-MC-3B. 3A does not create a persistence layer or Context Engine.

## 7. Remaining limitations

- Cross-platform runtime behavior has not been verified; CI evidence is Linux CPython 3.13.18.
- Human linguistic review has not been performed.
- Grammar, Naturalness, Context and Meaning remain **Unverified** for all Pilot candidate content.
- Source roles in the approved Blueprint remain unassigned.
- AI_REVIEWED_RESEARCH_ONLY is not Human Review, linguistic approval, an Accepted Answer, or player-facing approval.
- D02 direction content remains dialogue-response research; route accuracy is Unverified.
- No external corpus has been imported or acquired.

## 8. Scope exclusions

No changes were made to `app.py`, `gameplay_test_app.py`, `prototype_app.py`, `src/game/`, Sentence Engine, Dictionary Engine, Scenario v1, SentenceData v2, CTF, Player Data or existing gameplay modules.

No `jitendex.db`, CT-5, global requirements change, persistent player data, login, score persistence, multiplayer, production UI/runtime connection, merge, deploy, force-push or history rewrite.

The test workflow is present on `main` only to enable manual dispatch. Its default-branch addition was limited to that one workflow file. Research code remains on the research branch.

## 9. Handoff

ECP-MC-3A is accepted for research-only use. ECP-MC-3B may begin under the existing allowlist and acceptance gate in the authorization package. 3B must consume Composition Core APIs and must not duplicate token construction, grouping, mode switching or reconstruction logic.
