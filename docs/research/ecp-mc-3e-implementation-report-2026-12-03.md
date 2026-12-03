# ECP-MC-3E Implementation Report — 2026-12-03

**Repository:** \`hinoki-jp/fixed1\`  
**Branch:** \`study/japanese-example-corpus-pipeline\`  
**Implementation commit verified:** \`940bc74d44b44a652351978bcf080215e8befad3\`  
**Authorization:** Project Owner approval recorded 2026-12-03  
**Implementation scope:** Exact allowlist in \`ecp-mc-3e-article-transformation-authorization-package-2026-12-03.md\`  
**Status:** \`IMPLEMENTED — CI VERIFIED — ACCEPTANCE SIGN-OFF PARTIAL\`

## 1. Executive result

ECP-MC-3E now has a working, deterministic, in-memory Research-only pipeline that transforms the explicitly selected Pilot Dialogues into a Short Article candidate.

The pipeline does not concatenate raw dialogue transcripts. It uses finite, versioned Japanese sentence templates, explicit Claim/Evidence relations, 3B Context records, Conflict Analysis, proposition validation, Outline slots, source-span provenance, dependency tracking, exact traceability and a structural review gate.

The implementation is **not yet accepted as complete**. The original Pilot Fixture v0.1 remains immutable. A Project Owner-approved derived test manifest now describes Delta derivation from real canonical 3B snapshots and a test-only 2A `REFERENCE_ONLY` Bridge that carries no Context Items and asserts no cross-Dialogue continuity. The Article model and Dependency Adapter now carry explicit Delta/Bridge revisions; focused tests use existing 2A/3B APIs to verify selective stale propagation. The new 3E workflow and 3A/3B/3C/3D regression workflows have completed successfully on commit `940bc74d44b44a652351978bcf080215e8befad3`; the new focused Delta/REFERENCE_ONLY Bridge test is verified. The Bridge test validates reference/dependency plumbing only; a reviewed Bridge carrying selected Context Items remains unproven. The current finite-template Pilot exercises all four types—DIRECT, PARAPHRASE, SYNTHESIS and EDITORIAL_CONNECTIVE—with exact quote or source-turn-order provenance. Human Review and Linguistic Review have not been performed. MC-40 remains a separate deferred compatibility gate.

## 2. Verified CI evidence

Runtime and test-code changes are on code head `940bc74d44b44a652351978bcf080215e8befad3`. The documentation-only head `88e8259c8858e2f60c1a4b3da96dea53a366ce02` and the subsequent documentation-only head `3109b5644e67168732f3b5e83af0a5fca24ce544` both re-ran the 3E and 3A/3B workflows successfully; no runtime or test code changed after the verified code head.

| Verification | Result | Workflow run / tested head |
|---|---:|---|
| Focused Article Dependency tests | 16 tests, 0 failures | [3E run #47058403428](https://github.com/hinoki-jp/fixed1/actions/runs/47058403428) on docs head `3109b564` |
| ECP-MC Research Core (3E workflow) | 321 tests, 0 failures, 9 expected skips | [3E run #47058403428](https://github.com/hinoki-jp/fixed1/actions/runs/47058403428) |
| Full repository regression | 187 tests, 0 failures, 1 optional GiNZA skip | [3E run #47058403428](https://github.com/hinoki-jp/fixed1/actions/runs/47058403428) |
| 3A/3B Research Core regression | 321 tests, 0 failures, 9 expected skips | [3A/3B run #47058403343](https://github.com/hinoki-jp/fixed1/actions/runs/47058403343) |
| 3C isolated Streamlit UI regression | 321 tests, 0 failures | [3C run #47057236225](https://github.com/hinoki-jp/fixed1/actions/runs/47057236225) on code head `940bc74` |
| 3D isolated interoperability regression | 320 tests, 0 failures, 9 expected skips | [3D run #47056310505](https://github.com/hinoki-jp/fixed1/actions/runs/47056310505) on code head `9a6db55` |

The isolated 3D workflow passed on the preceding code head; no 3D implementation files changed afterward, and the latest 321-test Research Core reran `test_mc_interoperability.py`. The 3C workflow also ran full repository regression: 187 tests, 0 failures and 1 optional GiNZA skip.

## 3. Implemented pipeline and engine contracts

### 3.1 Source Selection

- **ทำอะไรได้:** รับ Dialogue IDs ที่ระบุชัดเจน และโหลด fixture snapshot, source revision, provenance, use-scope และ review classification
- **ตัวอย่างผลลัพธ์:** \`("MC-D01", "MC-D02", "MC-D03")\` → immutable \`SourceSelection\` ที่ระบุ source revision และ internal Research-only eligibility
- **เชื่อมกับ:** Approved Pilot Fixture → Source Selection → Evidence Ledger / Claim Graph / Editorial Brief
- **ข้อจำกัด:** ใช้เฉพาะ fixture ที่ Project Owner ยอมรับสำหรับ Internal Research-only; ไม่อนุญาตให้นำไปใช้ภายนอกหรือเผยแพร่

### 3.2 Evidence Ledger

- **ทำอะไรได้:** เก็บ exact utterance Segment, source Turn, source offsets, Context Snapshot/Event และ Participant Knowledge references พร้อม evidence IDs และ provenance
- **ตัวอย่างผลลัพธ์:** Dialogue Turn/Segment → \`EvidenceRecord\` ที่มี source text, locator, revision และ review status
- **เชื่อมกับ:** Source Selection + 3B Context Engine APIs → Evidence Ledger → Claim Graph / Traceability Audit
- **ข้อจำกัด:** Evidence เป็นหลักฐานที่อ้างกลับได้ ไม่ใช่การยืนยันว่าข้อเท็จจริงภายนอกถูกต้อง

### 3.3 Claim Graph and Proposition Validation

- **ทำอะไรได้:** สร้าง Claim records และ explicit Claim-to-Evidence relations; ตรวจ proposition, attribution, status และการใช้ evidence
- **ตัวอย่างผลลัพธ์:** Source Turn + Evidence IDs → Claim ที่ยังรักษา status เช่น \`PROPOSED\`, \`ACCEPTED\`, \`DECLINED\`, \`QUESTIONED\`, \`ANSWERED\`
- **เชื่อมกับ:** Evidence Ledger → Claim Graph → Conflict Analyzer / Proposition Validator / Outline
- **ข้อจำกัด:** ไม่สร้าง inference ใน baseline นี้; unsupported claim หรือ status promotion ต้องถูกปฏิเสธหรือทำให้ validation ไม่ผ่าน

### 3.4 Context and Conflict Analysis

- **ทำอะไรได้:** ใช้ 3B Context Engine จริงเพื่อสร้าง canonical Context snapshots/events; วิเคราะห์ unconfirmed proposals, factual accuracy limits, status mismatches และ independent Dialogues ที่ไม่มี approved bridge
- **ตัวอย่างผลลัพธ์:** \`MC-D01\` มีเวลา \`10:00\` เป็น \`PROPOSED\` จึงถูกเขียนว่าเวลายังไม่ยืนยัน; \`MC-D02\` ระบุคำแนะนำเส้นทางโดยไม่อ้างว่าเส้นทางถูกต้องภายนอก
- **เชื่อมกับ:** 3B Context APIs → Evidence Ledger / Claim Graph → Conflict Report → Outline / Transformer
- **ข้อจำกัด:** Conflict ที่ block composition จะหยุดการสร้าง Sentence; Pilot Fixture ยังไม่มี Context Bridge/Delta cases สำหรับยืนยัน behavior เหล่านั้น

### 3.5 Outline and Sentence Transformation

- **ทำอะไรได้:** สร้าง Outline slots จาก Claims และแปลงแต่ละ Dialogue ด้วย finite, versioned templates ที่ตรวจ source slots ก่อนสร้าง ArticleSentence และ TransformationRecord
- **ตัวอย่างผลลัพธ์:** \`MC-D01\` → \`AはBに、明日図書館へ行かないかと誘いました。\`; \`Bはその誘いを受け入れ、行く時間を尋ねました。\`; \`Aは午前10時を提案しましたが、時間はまだ確定していません。\`
- **เชื่อมกับ:** Claim Graph + Conflict Report + Editorial Brief → Outline → \`transform_dialogue\` → ArticleSentence / TransformationRecord
- **ข้อจำกัด:** Template set เป็น Pilot-specific; unknown template, unknown slot, unsupported language, mismatched source scope หรือ blocking Conflict จะ fail closed. Pilot now exercises DIRECT, PARAPHRASE, SYNTHESIS and EDITORIAL_CONNECTIVE; this does not imply general-purpose coverage beyond these finite templates.

### 3.6 Paragraph, Section and Short Article Composition

- **ทำอะไรได้:** รวม ArticleSentence ตาม Outline Paragraph slots, รวม Paragraphs ภายใน Dialogue เป็น Section และประกอบ Sections ที่เลือกเป็น Short Article
- **ตัวอย่างผลลัพธ์:** 3 Dialogues → 10 Article Sentences → 3 Paragraphs → 3 Sections → 1 Short Article; Dialogue แต่ละชุดยังแยกเป็น Section ของตนเอง
- **เชื่อมกับ:** Outline + ArticleSentence + TransformationRecord → functions ภายใน allowlisted \`article_composer.py\` → ArticleParagraph / ArticleSection / ShortArticle
- **ข้อจำกัด:** in-memory only; no UI, persistent storage, publishing, player-facing delivery or external API

### 3.7 Short Article Length Gate

- **ทำอะไรได้:** วัด plain-text Short Article body ด้วย pinned Unicode Extended Grapheme Cluster segmenter
- **ตัวอย่างผลลัพธ์:** 400 EGC → PASS; 401 EGC → \`LENGTH_LIMIT_EXCEEDED\` โดยไม่ตัดเนื้อหาเงียบ ๆ
- **เชื่อมกับ:** Short Article Composer → EGC segmenter → ShortArticle candidate / explicit length error
- **ข้อจำกัด:** Length PASS ไม่ได้แปลว่า factual, linguistic, editorial หรือ publication approval

### 3.8 Dependency and Stale Propagation

- **ทำอะไรได้:** ใช้ Article Adapter เรียก Existing \`research.ecp_mc.dependency_tracker\`; เชื่อม Source Revision/Turn/Segment/Context Item/Snapshot/Event/Participant Knowledge → Evidence → Claim → Transformation → Sentence → Paragraph → Section → Article
- **ตัวอย่างผลลัพธ์:** เปลี่ยน \`D01-T01\` พร้อม old/new revision → เฉพาะ dependency descendants ของ D01 ถูกกำหนด \`STALE_REVIEW_REQUIRED\`; D02/D03 ที่ไม่พึ่งพาข้อมูลดังกล่าวยัง \`FRESH\`
- **เชื่อมกับ:** Article Dependency Adapter → Existing Dependency Tracker → Invalidation Record + ArticleStalenessReport
- **ข้อจำกัด:** ทุก source change ต้องมี old/new revision record; ไม่อนุญาตให้ตั้ง \`impact_known=True\` เพื่อข้าม review. Context Delta และ test-only REFERENCE_ONLY Bridge มี dependency nodes ที่ CI-verified แล้ว; reviewed content-carrying Bridge remains untested


### 3.9 Context Delta / Context Bridge Lineage Adapter

- **ทำอะไรได้:** Article model รับ `ContextLineageDependency` ที่ระบุชนิด, ID, revision และ Evidence IDs ที่พึ่งพา; Dependency Adapter สร้าง source node สำหรับ `CONTEXT_DELTA` และ `CONTEXT_BRIDGE`
- **ตัวอย่างผลลัพธ์:** Delta ที่คำนวณจาก canonical 3B snapshots ซึ่ง project จาก source snapshots `MC-D01-S00 → MC-D01-S01` และผูกกับ Evidence ที่เกี่ยวข้องของ Turn แรกใน MC-D01 เมื่อเปลี่ยน Delta revision จะทำให้ Evidence/Claim และ Article descendants ที่พึ่งพา Delta เป็น `STALE_REVIEW_REQUIRED`; sentence branches ของ MC-D02/MC-D03 ที่ไม่เกี่ยวข้องยัง `FRESH`
- **Bridge test:** 2A `create_context_bridge` สร้าง `REFERENCE_ONLY` Bridge ระหว่าง canonical snapshots ที่ได้จาก 3B; ไม่มี selected Context Items, knowledge transfer เป็น `NONE`, ไม่อ้าง event continuity; เมื่อ Bridge revision เปลี่ยน Article metadata dependency จะเป็น `STALE_REVIEW_REQUIRED` โดยไม่มี Claim/Evidence ถูกทำให้ stale
- **เชื่อมกับ:** 3B Context projection → 2A `ContextDelta` / `ContextBridge` APIs → 3E `ContextLineageDependency` (`reference_only=True` สำหรับ Bridge ที่ไม่มี Evidence IDs) → Article Dependency Adapter → Existing Dependency Tracker
- **สถานะหลักฐาน:** CI ผ่านบน commit `940bc74d44b44a652351978bcf080215e8befad3`; focused test 16/16 ผ่าน และ ECP-MC Research Core 321 tests, 0 failures, 9 expected skips. Manifest `multi-sentence-context-lineage-adapter-v0.1.json` เป็น derived test metadata ที่ pin Pilot v0.1; ไม่แก้ไข source fixture และไม่ใช่ Dialogue corpus ใหม่
- **ข้อจำกัด:** ยังไม่มี reviewed Bridge ที่ถ่ายโอน Context Items จากต้นทางไปปลายทาง และยังไม่มีหลักฐานให้ใช้ Bridge นี้เพื่อเขียน narrative continuity ข้าม Dialogue

### 3.10 Traceability Audit

- **ทำอะไรได้:** ตรวจ exact source spans, offsets, source revisions, Claim/Evidence relations, transformation inputs, provenance และลำดับ Sentence/Paragraph/Section/Article
- **ตัวอย่างผลลัพธ์:** valid source span + complete lineage → \`TraceabilityAuditReport.valid=True\`; tampered offset, provenance หรือ Article body → report ไม่ผ่าน
- **เชื่อมกับ:** Source Selection + Evidence Ledger + Claim Graph + derived Article hierarchy → \`traceability.py\` → TraceabilityAuditReport → Review Gate
- **ข้อจำกัด:** Traceability proves source linkage and internal structural consistency; it does not prove external factual accuracy or linguistic quality

### 3.11 Structural Review Gate

- **ทำอะไรได้:** ตรวจ length policy, target language, inference policy, source eligibility, provenance, required Human/Linguistic reviews และสถานะของ Article
- **ตัวอย่างผลลัพธ์:** Structural status \`PASS\`, while editorial status remains \`REVIEW_REQUIRED\`; Human Review remains \`NOT_PERFORMED\`; Grammar/Naturalness/Context/Meaning remain \`Unverified\`
- **เชื่อมกับ:** ShortArticle + PropositionValidationReport + TraceabilityAuditReport + TransformationRecords → \`review.py\` → ArticleReviewReport
- **ข้อจำกัด:** ไม่ได้ทำ Human Review หรือ Linguistic Review และไม่อนุมัติการเผยแพร่

## 4. End-to-end integration result

\`\`\`text
Approved Pilot Fixture
  → SourceSelection
  → EvidenceLedger (including real 3B Context Engine records)
  → ClaimGraph + ConflictReport
  → PropositionValidation
  → EditorialBrief + Outline
  → finite-template Sentence Transformation
  → Paragraph / Section / ShortArticle composition
  → Article Dependency Graph
  → Traceability Audit
  → Structural Review Gate
  → ArticleCompositionBundle (in-memory, REVIEW_REQUIRED)
\`\`\`

The returned \`ArticleCompositionBundle\` contains the selected source, Editorial Brief, Evidence Ledger, Claim Graph, Conflict Report, proposition report, Outline, Sentence/Transformation records, Paragraphs, Sections, Short Article, dependency graph, traceability report and structural review report.

## 5. Acceptance matrix

| Acceptance | Status | Evidence / limitation |
|---|---|---|
| MC-26 Paragraph from multiple Turns with exact source traceability | PASS | \`test_article_composer.py\`, \`test_traceability.py\`, \`test_article_integration.py\` |
| MC-27 multi-Paragraph/Section/Article with Context and Participant Knowledge lineage | PARTIAL | Existing integration verifies canonical Context snapshots/events and Participant Knowledge; new 2A REFERENCE_ONLY Bridge test is CI-verified but carries no Context Items and does not prove Context transfer or continuity |
| MC-28 unsupported/inferred claims rejected or fail closed | PASS for no-inference baseline | \`test_transformation.py\`, \`test_article_integration.py\`, \`test_proposition_validator.py\`; inference is disabled, not generated |
| MC-35 independent Dialogues do not become one false conversation | PASS | \`test_article_integration.py\`; one Dialogue per Section, no Context Bridge |
| MC-36 proposals are not silently promoted to accepted/confirmed | PASS | \`test_article_integration.py\`; proposed time remains explicitly unconfirmed |
| MC-37 conflicting source status remains visible and blocks composition | PASS | \`test_article_integration.py\`, \`test_conflict_analyzer.py\`; contested status mismatch blocks transformation |
| MC-38 source revision invalidates only affected descendants and records revisions | PARTIAL | CI-verified \`test_article_dependency.py\`; Turn, Snapshot, Participant Knowledge, Context Delta and test-only REFERENCE_ONLY Bridge revision changes tested. Content-carrying Bridge lineage remains untested |
| MC-39 language target/register are separate from factual traceability and linguistic approval | PASS for metadata/status separation | \`test_article_integration.py\`, \`test_article_review.py\`; all linguistic dimensions remain Unverified |

### Additional invariant checks

- Deterministic repeatability and stable IDs: PASS
- Unknown template / unknown slot / unsupported language fail closed: PASS
- Exact source span and offset audit: PASS
- Raw transcript concatenation is not used as Article body: PASS
- Claim-to-Evidence relations and no scalar confidence: PASS
- O-08 proposition validation and status preservation: PASS
- Source review status and Project Owner internal-use classification are not promoted: PASS
- Fixture snapshot remains unchanged during composition: PASS
- Old/new revision records required; missing/mismatched revisions rejected: PASS
- Segment, Context Item/Event/Snapshot, Participant Knowledge, Context Delta and test-only REFERENCE_ONLY Bridge stale propagation: PASS
- Human Review and Linguistic Review: NOT PERFORMED — correctly remain required
- DIRECT and EDITORIAL_CONNECTIVE template examples: PASS; finite Pilot examples only
- Context Delta/REFERENCE_ONLY Bridge invalidation: PASS in CI; reviewed Context-carrying Bridge and cross-Dialogue continuity remain NOT TESTED

## 6. Current boundaries and remaining work

1. Do not mark ECP-MC-3E accepted as complete until remaining acceptance gaps are resolved or explicitly waived by the Project Owner.
2. Re-run CI after any further code changes; the current focused and regression logs have been inspected and pass.
3. Complete MC-27/MC-38 coverage for a reviewed Context Bridge carrying selected Context Items only when an actual approved source relationship and review evidence exist.
4. Keep all Article candidates Research-only and REVIEW_REQUIRED until Human and Linguistic Review actually occur.
5. MC-40 remains a separate Article Exchange Compatibility Gate with 3D; do not implement exchange serialization or alter 3D under this report.
6. No persistence, database, UI, network, external API, external corpus, cloud sync, publication, download/export, player/game integration, merge or deployment.

## 7. File-scope verification

GitHub Compare from the prior accepted 3E implementation commit `19bda322127ad3d40ecf3b8910956f94a61a8978` to the verified code head `940bc74d44b44a652351978bcf080215e8befad3` reports exactly seven changed paths:
- `.github/workflows/ecp-mc-3e-tests.yml`
- `docs/research/ecp-mc-3e-article-transformation-authorization-package-2026-12-03.md`
- `docs/research/ecp-mc-3e-implementation-report-2026-12-03.md`
- `docs/research/fixtures/multi-sentence-context-lineage-adapter-v0.1.json`
- `src/research/ecp_mc/article/dependency_tracker.py`
- `src/research/ecp_mc/article/models.py`
- `tests/research/ecp_mc/test_article_dependency.py`

The original Pilot Fixture v0.1 remains at Git blob SHA `8f07eae66bceda0d31cad9b5cc6981acce4a7745`; it was not modified. No 3A/3B/3C/3D implementation files were changed. Paragraph and Section composition remain functions inside `article_composer.py`.

## 8. Final implementation disposition

\`IMPLEMENTED — CI VERIFIED — ACCEPTANCE SIGN-OFF PARTIAL\`

This is an internal Research foundation, not a production Article Engine, not a human-approved article and not a publishable content pipeline.
