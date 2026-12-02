# ECP-MC Review Gate Decision Register

**สถานะปัจจุบัน (2026-12-02):** RG-01 และ RG-04–RG-09 APPROVED; RG-02 = AI_REVIEWED_RESEARCH_ONLY; RG-03 = APPROVED_FOR_RESEARCH_ONLY; MC-1 / MC-2A/B/C/D = APPROVED_WITH_CONDITIONS  
**ความคืบหน้า:** Project Owner อนุมัติ MC Design Baseline แบบมีเงื่อนไข และ Blueprint เฉพาะ research-only use เมื่อ 2026-12-02; ไม่ใช่ Human Review, runtime approval หรือ implementation authorization
**Workstream:** ECP Multi-Sentence Composition  
**Branch:** `study/japanese-example-corpus-pipeline`  
**ใช้ร่วมกับ:** MC-1 Test Contract, Pilot Fixture v0.1, MC-2A/B/C/D, Cross-Contract Consistency Review

---

## 1. วัตถุประสงค์

เอกสารนี้รวบรวมคำถามที่ยังเปิดอยู่ก่อน ECP-MC-3 พร้อมค่าเริ่มต้นที่เสนอ เหตุผล ผลกระทบ และสิ่งที่ต้องตรวจให้เสร็จ เพื่อไม่ให้ประเด็นที่ยังไม่ตัดสินใจถูกลืมหรือถูกตีความว่าอนุมัติแล้ว

**หลักสำคัญ:** ทุกค่าด้านล่างเป็นข้อเสนอสำหรับการ review เท่านั้น การมีค่าเริ่มต้นในเอกสารไม่ได้หมายถึงผู้ใช้อนุมัติ และไม่อนุญาตให้เริ่ม implementation

## 2. Decision Register

| ID | ประเด็น | ค่าเริ่มต้นที่เสนอ | เหตุผล / ผลกระทบ | สถานะ |
|---|---|---|---|---|
| RG-01 | ขอบเขตของ Turn | Turn คือ communicative contribution หนึ่งครั้ง; อนุญาตหลาย Utterance Segments เมื่อ Fixture ระบุแยกชัด | รองรับคำตอบที่มีการตอบและถามต่อใน contribution เดียว โดยไม่บังคับให้ทุก Turn เป็นประโยคเดียว | APPROVED |
| RG-02 | ภาษาญี่ปุ่น D01–D03 | AI review ราย Turn/Pattern/Segment และ 4 มิติได้ใน research-only scope; dimension statuses ยังคง Unverified; Human Review ไม่ได้ทำ | เดินหน้าวิจัยได้โดยไม่อ้างการรับรองภาษา | AI_REVIEWED_RESEARCH_ONLY |
| RG-03 | Character Token inventory | Blueprint ผ่าน structural validation; source roles ยังไม่กำหนด; Unicode conformance ยัง pending | Project Owner อนุมัติ 2026-12-02 เฉพาะ research-only; runtime/player-facing use ไม่อนุมัติ | APPROVED_FOR_RESEARCH_ONLY |
| RG-04 | การแก้ Turn ก่อนหน้า | ใช้ dependency-intersection invalidation; stale เฉพาะ downstream ที่พึ่งข้อมูลเปลี่ยน; ผลกระทบไม่ชัดให้ STALE_REVIEW_REQUIRED | ลดการ invalidate เกินจำเป็น แต่ไม่ปล่อยให้ dependency เก่าผ่านโดยเงียบ | APPROVED |
| RG-05 | Persistence ของ Pilot | In-memory/transient เท่านั้น; อนุญาต export research snapshot เฉพาะเมื่อระบุใน test scope แยก | ไม่สร้าง Player Data หรือ persistent progress โดยไม่จำเป็น | APPROVED |
| RG-06 | Mode switching | อนุญาตสลับ Word-first/Sentence-first ระหว่าง Turn ที่ยังไม่ LEARNER_CONFIRMED; ต้องรักษา instance IDs, multiplicity, order และ punctuation | พิสูจน์ว่า Mode เป็น presentation/workflow ไม่ใช่ inventory หรือ output คนละชุด | APPROVED |
| RG-07 | Unicode segmentation | ใช้ Unicode Extended Grapheme Cluster ตาม UAX #29; implementation ต้อง pin Unicode/segmentation version และผ่าน Japanese-focused golden tests | ป้องกันการตัด combining marks หรือ visible unit ผิดขอบเขต; ยังไม่เลือก library ในเอกสารนี้ | APPROVED |
| RG-08 | ภาษา Prompt | สำหรับ Pilot ให้ใช้ Thai instruction/prompt เป็นหลัก และคง Japanese utterance เป็นสิ่งที่ผู้เรียนสร้าง; English gloss เป็นตัวเลือก ไม่ใช่ dependency | ลดภาระการอ่านคำสั่งโดยไม่เปลี่ยนเป้าหมายการสร้างภาษาญี่ปุ่น | APPROVED |
| RG-09 | UI / Entry Point | หากอนุมัติ prototype ให้เริ่มจาก isolated research entry point; ห้ามแก้หน้า/entry point เดิม; เลือกเทคโนโลยีใน implementation plan แยก | ลดความเสี่ยงต่อ Gameplay Test Lab และ production app | APPROVED |
| RG-10 | Source/license gate | Human-authored pilot ใช้ได้ใน research หลัง review; external corpus acquisition/import ต้องรอ ECP-1 license/source gate | ไม่ให้การทดสอบ composition กลายเป็นช่องทาง bypass สิทธิ์ข้อมูล | NON-NEGOTIABLE |

## 3. รายละเอียดการตัดสินใจที่สำคัญ

### RG-01 — Turn และ Utterance Segment

นิยามที่เสนอ:

- **Turn:** หนึ่ง communicative contribution จาก Speaker หนึ่งคนในลำดับ Dialogue
- **Utterance Segment:** หน่วยข้อความภายใน Turn; หนึ่ง Turn อาจมีหนึ่งหรือหลาย Segment ตาม Fixture
- **Reply/Dependency:** อ้างอิงได้ทั้ง Turn และ Segment เมื่อความหมายต้องการความละเอียดระดับนั้น

ผลต่อ Fixture:
- ต้องตรวจ D01-T02 เป็นพิเศษ เพราะ Candidate utterance มีการตอบรับและถามเวลาในข้อความเดียวกัน
- ห้าม split หรือรวม Segment โดยเปลี่ยน communicative intent โดยไม่ review
- Context Delta ต้องผูกกับ segment/event ที่สร้างข้อมูล ไม่ใช่ผูกกับข้อความรวมเพียงอย่างเดียว

### RG-02 — Human Linguistic and Context Review

สำหรับแต่ละ Turn ผู้ตรวจควรพิจารณาแยก:

1. **Grammar:** โครงสร้างและรูปผันถูกต้องตาม intended reading หรือไม่
2. **Naturalness:** เป็นธรรมชาติใน register และสถานการณ์หรือไม่
3. **Context:** ตอบสนองบริบท ผู้พูด ผู้ฟัง และ state ก่อนหน้าได้หรือไม่
4. **Meaning:** สื่อความหมาย/intent ที่กำหนดได้ครบหรือมีนัยต่างออกไปหรือไม่
5. **Punctuation:** เครื่องหมายและตำแหน่งเหมาะกับ style/segment หรือไม่
6. **Level:** เหมาะกับระดับผู้เรียนที่กำหนดหรือไม่

การผ่านมิติหนึ่งไม่ทำให้มิติอื่นผ่านตาม และการตรวจภาษาไม่ใช่การอนุมัติ license หรือสิทธิ์เผยแพร่

### RG-03 — Blueprint-to-Token Generation

ลำดับที่เสนอ:

`Draft utterance → Human-reviewed pattern → Approved-for-experiment blueprint → deterministic token inventory → workspace instances`

ข้อห้าม:
- ห้ามสร้าง Character Token instances จาก raw corpus โดยตรง
- ห้ามสร้าง inventory จาก pattern ที่ยัง NEEDS_REVIEW
- ห้าม deduplicate grapheme ซ้ำ
- ห้ามฝัง punctuation เข้า Character Token
- Required / Alternative / Decoy ต้องมี scope และ rationale ต่อ pattern/turn

### RG-04 — Revision and Staleness

ค่าเริ่มต้นที่เสนอให้ใช้ร่วมกันทั้ง MC-2A, MC-2C และ MC-2D:

- แก้ไข source Turn/Context Event แล้วสร้าง revision ใหม่ ไม่เขียนทับประวัติเดิม
- คำนวณ dependency descendants จาก declared references
- เฉพาะ descendants ที่ได้รับผลเป็น STALE
- หากพิสูจน์ผลกระทบไม่ได้ ให้ STALE_REVIEW_REQUIRED
- Article claim/paragraph ที่ไม่พึ่ง revision ที่เปลี่ยนยังคง CURRENT
- RECONFIRMED ต้องบันทึก evidence/reviewer และ revision ที่ตรวจใหม่

### RG-06 — Mode Switching

Mode switching ใน Pilot ควรทำเฉพาะก่อน `LEARNER_CONFIRMED` เพื่อไม่ให้เปลี่ยน representation ของ submission ที่ถูกบันทึกแล้ว

ต้องผ่าน:
- Word-first → Sentence-first
- Sentence-first → Word-first
- duplicate graphemes
- punctuation placement
- incomplete construction
- ambiguous grouping ที่ต้องให้ผู้เรียนเลือก ไม่ silently discard

การ replay fixture เดียวกันในอีก Mode ใช้เป็น test เพิ่มเติมได้ แต่ไม่ทดแทน mid-draft switch test ใน MC-45 หากอนุมัติ scope นี้

## 4. Human Review Worksheet — Pilot Fixture v0.1

ตารางนี้เป็น checklist เปล่าสำหรับผู้ตรวจ ไม่ใช่ผลการประเมินภาษาหรือการอนุมัติ

| Dialogue / Turn | Grammar | Naturalness | Context | Context event / actor scope | Meaning | Punctuation / Level | Overall review |
|---|---|---|---|---|---|---|---|
| MC-D01 / D01-T01 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D01 / D01-T02 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D01 / D01-T03 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D02 / D02-T01 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D02 / D02-T02 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D02 / D02-T03 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D03 / D03-T01 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D03 / D03-T02 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |
| MC-D03 / D03-T03 | Pending | Pending | Pending | Pending | Pending | Pending | NEEDS_REVIEW |

ผู้ตรวจควรแนบ:
- reviewer identity/role และวันที่ตรวจ
- intended learner level และ register ที่ใช้เป็นเกณฑ์
- เหตุผล/หลักฐานต่อมิติที่ไม่ผ่านหรือยังไม่แน่ใจ
- accepted pattern IDs และ alternative pattern IDs ที่อนุมัติเป็นราย Turn
- punctuation decisions และ segment boundaries
- ข้อจำกัด/บริบทที่คำตอบนั้นใช้ได้

หากผู้ตรวจไม่มั่นใจ ให้คง Unverified/Needs Review ไม่บังคับตัดสิน Good หรือ Wrong

### 4.1 Candidate Pattern and Segment Boundary Worksheet

ตารางนี้ใช้ review pattern และขอบเขต Segment แยกจากการ review มิติของ Turn; ทุกรายการยังเป็น `NEEDS_REVIEW`.

| Turn | Pattern ID | Segments | จุดที่ต้องตรวจ |
|---|---|---:|---|
| D01-T01 | D01-T01-P01 | 1 | invitation form / `へ` |
| D01-T01 | D01-T01-P02 | 1 | alternative destination particle / `に` |
| D01-T02 | D01-T02-P01 | 2 | acceptance boundary / time-question boundary |
| D01-T03 | D01-T03-P01 | 1 | time proposal |
| D01-T03 | D01-T03-P02 | 1 | alternative `しましょう` nuance |
| D02-T01 | D02-T01-P01 | 1 | location question / polite opener |
| D02-T02 | D02-T02-P01 | 1 | direction sufficiency for the question |
| D02-T03 | D02-T03-P01 | 1 | acknowledgement scope |
| D03-T01 | D03-T01-P01 | 1 | invitation / `土曜日に` |
| D03-T01 | D03-T01-P02 | 1 | alternative time-topic punctuation |
| D03-T02 | D03-T02-P01 | 2 | indirect decline / Sunday alternative / ellipsis punctuation |
| D03-T03 | D03-T03-P01 | 1 | revised-plan acceptance / `では` register |
| D03-T03 | D03-T03-P02 | 1 | revised-plan acceptance / `じゃあ` register |

ผู้ตรวจต้องยืนยันว่า Segment text ต่อกันแล้วได้ utterance เดิมครบถ้วน และตรวจว่า Context Status Event ทุกตัวอ้าง Segment ที่รองรับจริง โดยเฉพาะ D01-T02 และ D03-T02

**AI review record:** [Pilot AI Review](multi-sentence-pilot-ai-review-2026-12-02.md), governed by the Project Owner-authorized AI-only research policy. It does not create Human Approval or dimension approval.

## 5. Review Sequence ก่อน ECP-MC-3

1. ตรวจรายงาน Cross-Contract Consistency Review และยืนยันว่าการแก้ semantics ใน MC-2A/B/C/D ตรงตามเป้าหมาย รวมถึง actor/scope/evidence ของ Context Status Events
2. ตัดสิน RG-01 และ RG-04–RG-09 หรืออนุมัติค่าเริ่มต้นเป็นรายข้อ
3. ทำ AI-only research review ตาม policy ให้ครบทุก Turn/Pattern/Segment และบันทึกข้อจำกัด โดยคง dimension statuses เป็น Unverified
4. สร้าง provisional Character Token Blueprint จาก AI-reviewed research fixture; ตรวจ reconstruction, identity, punctuation และ provenance; คง source roles unassigned และ EGC conformance pending
5. ตรวจ MC-01–MC-52 กับ fixture และ contract ที่ได้รับอนุมัติ โดยเฉพาะ MC-51/52
6. จัดทำ ECP-MC-3 implementation plan พร้อม isolated file allowlist และ test plan
7. ขอ explicit approval ก่อนเริ่ม code/UI

ECP-1 license research ยังคงเป็น workstream แยกและต้องเสร็จก่อนนำ external corpus เข้ามา

---

**Exit condition:** RG-02 research gate requires an AI review record under the approved policy; RG-03 requires a validated research Blueprint and separate Project Owner approval before implementation. Human review, if later available, is recorded separately. No gate alone authorizes implementation.


## 6. Approval Record — 2026-12-02

Project Owner explicitly approved the proposed defaults for **RG-01 and RG-04–RG-09** on 2026-12-02 in the project conversation. This approval applies only to the decisions and scope stated below; it does not approve human linguistic review, Character Token Blueprint, implementation, UI, Runtime, Importer/Exporter, or integration with existing game systems.

| Gate | Approved decision | Scope / guardrail |
|---|---|---|
| RG-01 | One Turn is one communicative contribution by one Speaker; a Turn may contain multiple explicitly segmented Utterance Segments. | Segment boundaries and intent may be AI-reviewed for research-only use under RG-02; linguistic approval remains Unverified. |
| RG-04 | Use dependency-intersection invalidation; stale only affected downstream descendants; use `STALE_REVIEW_REQUIRED` when impact cannot be established. | Preserve prior revisions; unaffected article claims/paragraphs remain current; reconfirmation requires evidence/reviewer and the checked revision. |
| RG-05 | Pilot persistence is in-memory/transient only. | Research snapshot export is allowed only when separately declared in a test scope; no Player Data or persistent progress. |
| RG-06 | Allow Word-first/Sentence-first switching only before `LEARNER_CONFIRMED`. | Preserve instance IDs, multiplicity, order and punctuation; ambiguous grouping requires learner choice and must not be silently discarded. |
| RG-07 | Use Unicode Extended Grapheme Clusters per UAX #29. | Pin Unicode/segmentation version and pass Japanese-focused golden tests; library choice remains for implementation planning. |
| RG-08 | Use Thai instructions/prompts as the Pilot default; Japanese utterances remain learner-produced; English gloss is optional and not a dependency. | This is a Pilot product-language decision, not a requirement to translate all content or change Japanese output. |
| RG-09 | Any prototype must use an isolated research entry point. | Do not modify existing app/gameplay entry points; technology choice belongs in the ECP-MC-3 implementation plan. |

**Approval provenance:** explicit user instruction in the project conversation, 2026-12-02. No GitHub account identity is asserted as the approver. The GitHub commit records only the repository author/committer.

**Remaining gates (updated 2026-12-02):** RG-02 AI_REVIEWED_RESEARCH_ONLY; RG-03 APPROVED_FOR_RESEARCH_ONLY; RG-10 source/license gate remains non-negotiable. MC-1 and MC-2A/B/C/D are APPROVED_WITH_CONDITIONS; ECP-MC-3 implementation still requires separate explicit authorization.


## 7. AI-Assisted Review Completion Record — 2026-12-02

An evidence-based AI-assisted linguistic/context review has been completed and recorded in [ECP-MC Pilot v0.1 — AI-Assisted Linguistic and Context Review](multi-sentence-pilot-ai-review-2026-12-02.md).

**Completed in this pass:**
- reviewed all 13 Candidate Patterns across 9 Turns;
- examined all 15 explicit Utterance Segments and their communicative boundaries;
- checked that ordered Segment text reconstructs every Pattern utterance;
- checked Context Status Event source references against the corresponding Turn, Pattern and Segment;
- reviewed Grammar, Naturalness, Context and Meaning separately as preliminary analysis;
- researched particle usage, invitation/response forms, indirect refusal, directions, pragmatic interpretation, JLPT level claims and Unicode EGC requirements;
- recorded non-destructive fixture findings F-01–F-07.

**Important limitation:** This is AI-assisted analysis, not Human Review. No linguistic dimension has been promoted to Good, Acceptable, Needs improvement, Reviewed or Approved. All 9 Turns remain `NEEDS_REVIEW`; all 36 dimension entries remain `Unverified`.

### 7.1 Current RG-02 handling where no language reviewer is available

RG-02 is now **AI_REVIEWED_RESEARCH_ONLY** under the Project Owner-authorized policy. The AI review report may be used to:
- guide future fixture corrections;
- identify contextual assumptions and missing evidence;
- prepare an owner/reviewer decision record;
- prevent obvious semantic overclaims in the draft.

It must not be used to:
- approve Candidate Patterns or Segment boundaries;
- create an approved Accepted Answer set;
- release the fixture as player-facing or benchmark content;
- unblock RG-03 or ECP-MC-3 by itself.

The Project Owner subsequently adopted an AI-only research policy with the separate status `AI_REVIEWED_RESEARCH_ONLY`. This status must never be represented as Human Approval.

### 7.2 Findings that block the Character Token Blueprint

Before RG-03 can proceed, the owner must resolve:
- **F-01:** D01 objective says the participants agree on a time, but the last Turn only proposes 10:00 and no B confirmation exists.
- **F-02:** D02 direction says to continue straight, but the fixture does not establish that the station lies along that road.
- **F-03:** D03 Sunday availability is an implied alternative, not an explicit proposal; Context evidence must preserve that distinction.
- **F-04:** D01/D03 alternatives need register metadata where forms differ in tone.
- **F-05:** “N5-compatible” needs an internal level rubric and must not be described as an official JLPT grammar classification.
- **F-06:** punctuation style for comma/ellipsis/full stop needs a consistent policy.
- **F-07:** willingness, acceptance, commitment and confirmation must remain distinct Context concepts.

### 7.3 Implementation planning record

A draft isolated implementation plan has been prepared at [ECP-MC-3 Isolated Implementation Plan](ecp-mc-3-implementation-plan-draft.md). It defines milestone separation, proposed file allowlist, test groups, EGC research decision and protected boundaries. It is a planning artifact only; it does not authorize code, UI, Runtime, Importer/Exporter, Article Engine or game integration.

**Historical gate summary (superseded 2026-12-02):** RG-02 PENDING HUMAN REVIEW and RG-03 BLOCKED. See the later Project Owner AI-only policy decision and current gate state below.


## 8. MC Contract Readiness Review — 2026-12-02

An AI technical consistency and test coverage audit has been recorded in [MC Contract Readiness Review](multi-sentence-contract-readiness-review-2026-12-02.md).

- MC-01–MC-52 coverage was checked across MC-1 and MC-2A/B/C/D; all 52 IDs are present.
- The responsibility boundaries among Composition, Context, Interoperability, Article Transformation and Workspace are consistent at the documentation level.
- No new cross-contract contradiction requiring a contract rewrite was identified in this pass.
- Additional implementation risks and test cautions are recorded in the report.

This is a readiness review, not explicit design approval. The Acceptance Criteria checklists in MC-2A/B/C/D remain unchecked until the Project Owner reviews and approves the contracts. The technical review does not close RG-02, RG-03, RG-10 or ECP-1.

**Historical gate state (superseded 2026-12-02):** RG-02 PENDING HUMAN REVIEW; RG-03 BLOCKED. Current state is recorded in Section 10.


## 9. ECP-1 Source / License Research Update — 2026-12-02

The official-source review is recorded in [ECP-1 Source and License Audit](ecp-1-source-license-audit-2026-12-02.md).

- Tatoeba CC0 Japanese subset is the preferred conditional external candidate; CC BY 2.0 FR requires attribution and record-level provenance.
- JESC remains HOLD because the official page identifies a generic CC license but does not specify the exact subtype in the reviewed source.
- BCCWJ remains reference-only for extracted sentence text in a product; its official FAQ says extracted corpus text cannot be incorporated into product development.
- CSJ remains reference-only for ECP distribution; its contract defines extracted partial sentences/texts, translations, summaries and reconstructable processed data as “Analog of CSJ” subject to separate restrictions.
- Human-authored examples remain the preferred initial Pilot source.

**ECP-1 research status:** Source landscape research updated for the listed sources. **External corpus acquisition/import remains NOT AUTHORIZED.** Exact selected release, intended use and contract/permission must be reviewed before any external data is acquired or embedded. RG-10 remains NON-NEGOTIABLE.


## 10. Project Owner Decision — AI-Only Research Review — 2026-12-02

The Project Owner explicitly authorized the AI-only research review approach and instructed the assistant to continue the next steps while preserving the critical safeguards.

This decision supersedes the earlier RG-02 requirement that work must stop until a human language reviewer is available. It does **not** convert AI review into Human Review.

### 10.1 Approved policy

See [AI-Only Research Review Policy](ai-only-research-review-policy.md).

- RG-02 may reach `AI_REVIEWED_RESEARCH_ONLY` after the defined AI review and structural checks are recorded.
- All four dimension statuses remain `Unverified`.
- Human review status remains `NOT_PERFORMED`.
- No candidate becomes an approved Accepted Answer, benchmark gold item or player-facing learning content.
- AI may produce non-destructive correction proposals and research-only structural artifacts.

### 10.2 RG-02 result

The Pilot Fixture now carries `release_status = AI_REVIEWED_RESEARCH_ONLY`. All 9 Turns, 13 Patterns and 15 Segments have explicit AI-review metadata. Original `review_status = NEEDS_REVIEW` values and all 36 dimension values `Unverified` are preserved.

### 10.3 RG-03 result

A provisional [Character Token Blueprint v0.1](fixtures/multi-sentence-character-token-blueprint-v0.1.json) has been generated from all 13 Candidate Patterns.

- 177 distinct Character Token instances
- 24 separate punctuation instances
- 61 distinct grapheme values
- all 13 Pattern strings and all 15 Segment strings reconstruct exactly
- duplicate graphemes retain distinct instance IDs
- source role assignments remain unassigned
- EGC generation is provisional; Unicode version and conformance suite are not yet pinned/passed

**RG-03 status (updated 2026-12-02):** APPROVED_FOR_RESEARCH_ONLY by Project Owner. No runtime generation or player-facing use is approved; implementation remains unauthorized.

### 10.4 Remaining boundaries

F-01–F-07 remain explicit findings; no original utterance was silently rewritten and no missing context fact was invented. MC-1/MC-2A/B/C/D are now APPROVED_WITH_CONDITIONS. ECP-1 external source/license clearance remains separate. RG-10 remains NON-NEGOTIABLE. ECP-MC-3 implementation remains unauthorized.

**Historical gate snapshot (superseded 2026-12-02):** RG-03 and MC design approval were pending at the time of the earlier AI review. The current decision is recorded in Section 12.


### 10.5 Structural validation record

The [Character Token Blueprint Structural Validation Report](character-token-blueprint-validation-report-2026-12-02.md) confirms unique instance IDs, source Pattern/Segment provenance, separate punctuation instances, and exact reconstruction of all 13 Patterns and 15 Segments.

Unicode 18.0.0 conformance is not yet tested; the report explicitly records the draft generator's version limitation. RG-03 remains a research Blueprint awaiting Project Owner approval, not an approved runtime specification.


## 11. MC Design Approval Package Prepared — 2026-12-02

The [MC Design Approval Package](mc-design-approval-package-2026-12-02.md) has been prepared for Project Owner review.

It separates two decisions:
1. MC-1 and MC-2A/B/C/D conditional design-baseline approval.
2. Character Token Blueprint v0.1 approval for research-only use.

The package consolidates the MC-01–MC-52 coverage audit, cross-contract invariants, contract responsibilities, outstanding design/implementation risks O-01–O-15, current gate statuses, and explicit approval boundaries.

**Historical status at package preparation:** approval had not yet been inferred at that point. The subsequent Project Owner approval is recorded in Section 12. Blueprint runtime/player-facing use remains not approved; Human Review has not been performed; all four linguistic dimensions remain Unverified; ECP-1 remains open; ECP-MC-3 implementation remains NOT AUTHORIZED.

Project Owner decision is required. Any later implementation authorization must be separate and explicit.


## 12. Project Owner Approval — MC Design Baseline and Research Blueprint — 2026-12-02

**Decision:** Explicit Project Owner approval recorded.

- **MC-1 and MC-2A/B/C/D:** `APPROVED_WITH_CONDITIONS` as the MC Design Baseline.
- **Conditions:** O-01–O-15 remain open and must be closed before their respective milestone/acceptance gates. All contract invariants, RG-10 and protected-system boundaries remain in force.
- **Character Token Blueprint v0.1:** `APPROVED_FOR_RESEARCH_ONLY`.
- **Blueprint limits:** `fixture_release_status=AI_REVIEWED_RESEARCH_ONLY`; Human Review remains `NOT_PERFORMED`; all four language dimensions remain `Unverified`; source roles remain unassigned; Unicode conformance remains pending.
- **RG-03:** `APPROVED_FOR_RESEARCH_ONLY`; runtime/player-facing use is NOT APPROVED.
- **RG-02:** remains `AI_REVIEWED_RESEARCH_ONLY`, not Human Review or linguistic approval.
- **ECP-1:** remains OPEN; external corpus acquisition/import NOT AUTHORIZED.
- **ECP-MC-3:** implementation NOT AUTHORIZED.
- No code/UI/runtime/importer/exporter/article engine/game integration, protected game file changes, merge or deployment is authorized by this decision.

The approval permits continued design-level research and documentation within the approved baseline. Any implementation requires a separate explicit Project Owner authorization.

Source: Project Owner instruction, 2026-12-02.


## 13. O-01–O-15 Design Closure — 2026-12-02

The Project Owner instructed completion of all O-01–O-15 items to the level required to proceed. The resulting normative decisions and boundaries are recorded in [O-01–O-15 Design Closure Decision Register](ecp-mc-o01-o15-closure-decision-register-2026-12-02.md).

- O-01–O-15: **CLOSED_FOR_DESIGN**.
- This does not mean runtime acceptance; O-01–O-10 tests remain unexecuted.
- RG-07 target for design is Unicode 18.0.0 / UAX #29 Revision 49 EGC. Library/runtime selection and official GraphemeBreakTest conformance remain a separate implementation gate.
- Blueprint source roles remain UNASSIGNED. D02 route accuracy remains UNVERIFIED. Punctuation scoring requires human editorial approval. N5-compatible remains an internal provisional label only.
- RG-10 / ECP-1 remains OPEN and NON-NEGOTIABLE.
- No change to RG-01–RG-10 approvals, protected-system boundaries or implementation authorization. ECP-MC-3 remains NOT AUTHORIZED.

This section is the current O-item status record and supersedes earlier references in this register that describe O-01–O-15 as open or awaiting design resolution.