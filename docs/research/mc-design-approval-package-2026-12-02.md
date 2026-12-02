# MC Design Approval Package — 2026-12-02

**สถานะ:** APPROVED WITH CONDITIONS — PROJECT OWNER DECISION RECORDED 2026-12-02  
**Workstream:** ECP Multi-Sentence Composition  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Purpose:** บันทึกคำตัดสิน Project Owner สำหรับ MC-1 / MC-2A/B/C/D และ Character Token Blueprint v0.1 แยกจากกัน  
**Implementation:** NOT AUTHORIZED

---

## 1. คำตัดสินที่เอกสารฉบับนี้ขอ

เอกสารนี้จัดทำเพื่อให้ตัดสินใจได้อย่างชัดเจนว่า **สัญญาการออกแบบ (design contracts) พร้อมเป็นฐานสำหรับการวางแผนขั้นถัดไปหรือไม่** โดยไม่ปะปนกับการอนุมัติ implementation หรือการรับรองภาษาญี่ปุ่น

ขอให้พิจารณาแยกเป็นสองเรื่อง:

1. **MC Design Baseline:** MC-1 Test Contract และ MC-2A/B/C/D companion contracts
2. **Research Blueprint:** Character Token Blueprint v0.1 ซึ่งผ่าน structural validation สำหรับ research-only use แต่ยังไม่ใช่ runtime token inventory

การอนุมัติข้อใดข้อหนึ่งไม่ทำให้อีกข้อได้รับอนุมัติตาม และไม่อนุญาตให้เริ่มเขียนโค้ดโดยอัตโนมัติ

### 1.1 ข้อเสนอแนะจากการตรวจทางเทคนิค

**ข้อเสนอ:** อนุมัติ MC-1 และ MC-2A/B/C/D เป็น *conditional design baseline* ได้ โดยให้เงื่อนไขและประเด็นคงค้างในเอกสารนี้เป็นข้อกำหนดที่ต้องปิดก่อน milestone ที่เกี่ยวข้องจะผ่าน acceptance gate

เหตุผล:
- การตรวจเอกสารพบ Test IDs ครบ MC-01–MC-52
- การตรวจข้ามสัญญาไม่พบ contradiction ใหม่ที่บังคับให้เขียน technical contracts ใหม่ในรอบล่าสุด
- ขอบเขตของ Composition, Context, Interoperability, Article Transformation และ Workspace แยกจากกันอย่างมีเหตุผล
- อย่างไรก็ตาม การตรวจนี้เป็น AI technical consistency review ไม่ใช่ runtime test, human linguistic review หรือ Project Owner approval

**ไม่เสนอให้อนุมัติ** การนำ Blueprint ไปใช้เป็น runtime inventory, การรับรองภาษาญี่ปุ่น, การนำ corpus ภายนอกเข้า, หรือการเริ่ม ECP-MC-3 implementation ในคราวเดียวกัน

---

## 2. ชุดเอกสารที่อยู่ในขอบเขตการพิจารณา

| รหัส | เอกสาร | หน้าที่ | สิ่งที่ Project Owner กำลังพิจารณา |
|---|---|---|---|
| MC-1 | `multi-sentence-composition-test-contract.md` | ขอบเขตการทดลอง, fixture, character construction, dialogue sequencing, evaluation และ test matrix | ยืนยันเป้าหมายการทดลองและ acceptance requirements |
| MC-2A | `multi-sentence-context-continuity-contract.md` | Context Item/Event, Participant Knowledge, Snapshot/Delta, dependency และ staleness | ยืนยันความหมายของ context และหลักฐานการเปลี่ยนสถานะ |
| MC-2B | `engine-interoperability-contract.md` | Adapter, lifecycle, identity mapping, import/export, conflict/loss handling | ยืนยันการเชื่อมต่อ/ถอด/แทนที่/แลกเปลี่ยนโดยไม่สูญเสียข้อมูลเงียบ ๆ |
| MC-2C | `dialogue-to-article-transformation-contract.md` | Evidence, Claim, Article Structure และ transformation lineage | ยืนยันการแปลงบทสนทนาเป็นบทความโดยไม่กล่าวเกินหลักฐาน |
| MC-2D | `composition-core-workspace-contract.md` | Character Token instances, inventory, workspace, grouping, punctuation และ mode parity | ยืนยันแกนการประกอบข้อความและ invariant ของ workspace |

เอกสารประกอบที่ใช้ตัดสิน:
- `multi-sentence-contract-readiness-review-2026-12-02.md`
- `multi-sentence-composition-review-gate-register.md`
- `multi-sentence-composition-test-contract.md`
- `multi-sentence-pilot-research-resolution-register-2026-12-02.md`
- `character-token-blueprint-validation-report-2026-12-02.md`
- `fixtures/multi-sentence-composition-pilot-v0.1.json`
- `fixtures/multi-sentence-character-token-blueprint-v0.1.json`
- `ai-only-research-review-policy.md`

---

## 3. ผลการตรวจความพร้อมของสัญญา

### 3.1 Test coverage

AI technical audit ตรวจพบ Test IDs ครบทั้ง 52 หมายเลข:

| Contract | Test IDs | พื้นที่ทดสอบ |
|---|---|---|
| MC-1 | MC-01–MC-18 | Character construction, punctuation, mode parity, dialogue sequence, incomplete/unknown answers, revision |
| MC-2A | MC-19–MC-25 | Context Item, Participant Knowledge, snapshots/deltas, dependencies, staleness, Dialogue Thread/Bridge |
| MC-2C | MC-26–MC-28 และ MC-35–MC-40 | Evidence/Claim traceability, synthesis, inference, contradictions, revisions, article exchange |
| MC-2B | MC-29–MC-34 | Adapter capabilities, lifecycle, identity mapping, exchange package, conflict/loss handling |
| MC-2D | MC-41–MC-50 | Token identity, inventory, workspace operations, grouping, mode switching, state transitions |
| Cross-contract | MC-51–MC-52 | Segment reconstruction และ Status Event source attribution |

การมี Test ID ครบหมายถึงมีรายการทดสอบครอบคลุมในเอกสาร ไม่ได้หมายความว่ามีการรัน runtime tests แล้ว

### 3.2 Cross-contract invariants ที่สอดคล้องกัน

1. Transcript, Dialogue State และ Participant Knowledge เป็นคนละสิ่ง
2. การส่งข้อมูลถึงผู้รับไม่ได้พิสูจน์ว่าผู้รับรับรู้ เชื่อ หรือยอมรับข้อมูล
3. Canonical Entity ID แยกจาก session-scoped Character Token instance ID
4. Grapheme ที่หน้าตาเหมือนกันยังคงเป็นคนละ Token Instance เมื่อเป็นคนละ instance
5. Word-first และ Sentence-first ใช้ normalized output contract เดียวกัน
6. `LEARNER_CONFIRMED` ไม่เท่ากับ Context Item `CONFIRMED`
7. Context Status Event ต้องเก็บ actor, scope, evidence และ Segment provenance
8. Article claim ที่อาศัย context ต้อง trace กลับ context lineage ที่รองรับ
9. Revision invalidation ใช้ dependency intersection; ไม่ทำให้ข้อมูลที่ไม่เกี่ยวข้อง stale โดยไม่จำเป็น
10. Import/export ต้องไม่ยกระดับ review/approval status โดยอัตโนมัติ
11. MC-51/52 ตรวจโครงสร้าง Segment และ source attribution ไม่ใช่การรับรองภาษา

### 3.3 ข้อสรุป

**พร้อมเข้าสู่ Project Owner design review:** YES  
**ผ่าน implementation/runtime validation:** NOT TESTED  
**ได้รับ Project Owner design approval:** APPROVED WITH CONDITIONS (2026-12-02)  
**อนุญาตเริ่ม implementation:** NO — separate explicit authorization required

---

## 4. สรุปขอบเขตและหลักการที่ต้องรักษา

### MC-1 — Multi-Sentence Composition Test Contract

ต้องพิสูจน์ว่าผู้เรียนสามารถ:
- ประกอบ utterance จาก Character Token instances ที่ระบุแยกกันได้
- ใช้ทั้ง Word-first และ Sentence-first
- ได้ normalized utterance contract รูปแบบเดียวกันจากทั้งสอง mode
- ยืนยัน Turn โดยไม่สูญเสีย construction หรือ transcript
- ใช้ dialogue state จาก Turn ก่อนหน้าในการสร้าง Turn ถัดไป
- แยกความถูกต้องของรูปประโยคออกจากความเหมาะสมกับ context
- แก้ Turn ก่อนหน้าแล้วทำให้ downstream ที่พึ่งพาข้อมูลเปลี่ยนเป็น stale/review-required อย่างถูกต้อง

หลักห้าม:
- ห้ามใช้ exact-match กับรายการ accepted patterns เป็นตัวตัดสินว่าคำตอบอื่นผิด
- คำตอบที่ไม่รู้จักหรือไม่มีหลักฐานต้องเป็น Unverified ไม่ใช่ Wrong
- incomplete construction ต้องแก้ไขต่อได้ ไม่ใช่ถูกตัดสินว่าผิด
- Candidate Pattern ไม่ใช่ exhaustive grammar ของภาษาญี่ปุ่น

### MC-2A — Context and Continuity

ต้องแยก:
- Transcript: สิ่งที่ผู้พูดกล่าว
- Context Item / Status Event: สิ่งที่มีการกล่าวอ้าง เสนอ ถาม ตอบ รับ หรือยืนยัน พร้อมหลักฐาน
- Participant Knowledge: ผู้เข้าร่วมแต่ละคนรู้อะไรจากหลักฐานใด
- Context Snapshot/Delta: สถานะที่สร้างซ้ำได้จาก event history และ policy version
- Dialogue Thread/Bridge: การเชื่อมบริบทที่ระบุ item, participant และ evidence อย่างชัดเจน

หลักห้าม:
- delivery ไม่เท่ากับ knowledge หรือ belief
- willingness, proposal, acceptance, commitment และ confirmation ต้องไม่ถูกรวมเป็นสถานะเดียว
- ห้ามสมมติว่าทุกคนใน dialogue รู้ข้อมูลทุกอย่างร่วมกัน
- เมื่อไม่แน่ใจผลกระทบของ revision ให้ใช้ `STALE_REVIEW_REQUIRED`

### MC-2B — Engine Interoperability and Exchange

ต้องรองรับการเชื่อมต่อ ถอด แทนที่ และเชื่อมใหม่ของ engines/adapters โดยรักษา identity และ provenance พร้อม import/export ที่ตรวจสอบได้

หลักห้าม:
- ห้ามถือ adapter-local ID เป็น canonical identity
- ห้าม deduplicate instance ที่ grapheme เท่ากัน
- ห้าม silently discard entity, dependency, extension หรือ mapping
- ต้องมี validate-only, conflict handling, idempotency, rollback และ loss reporting ตาม contract
- ห้ามใช้ import/export เพื่อข้าม license หรือ review workflow
- ห้าม auto-promote review status

### MC-2C — Dialogue-to-Article Transformation

ต้องแยก Editorial Brief, Evidence, Claim, Article Structure และ Transformation Record; ทุก factual claim ต้อง trace กลับ source revision และ context lineage ที่จำเป็น

หลักห้าม:
- ห้ามเปลี่ยน PROPOSED/UNRESOLVED เป็น CONFIRMED ด้วยการเรียบเรียง
- ห้ามซ่อน contradiction หรือ unsupported information
- ต้องแยก DIRECT, PARAPHRASE, SYNTHESIS, INFERENCE และ EDITORIAL_CONNECTIVE
- การแปล ย่อ ปรับระดับภาษา หรือเรียบเรียงต้องเก็บ transformation lineage
- Article จาก source ที่ยัง NEEDS_REVIEW/AI_REVIEWED_RESEARCH_ONLY ต้องคง research-only status

### MC-2D — Composition Core and Workspace

ต้องรักษา Character Token เป็น instance ที่มี identity, multiplicity, provenance และ active location ชัดเจน; Word/Phrase Group เป็นการจัดกลุ่มชั่วคราว ไม่ใช่ source token ใหม่

หลักห้าม:
- ห้ามใช้ grapheme string เป็น identity
- ห้ามให้ token instance เดียวอยู่ใน active location มากกว่าหนึ่งแห่ง
- ห้าม mode switch ทำให้ instance, multiplicity, order หรือ punctuation สูญหาย
- ambiguous grouping ต้องให้ผู้เรียนตัดสินใจ ไม่ silently discard
- punctuation ต้องเป็น element แยกและมีตำแหน่ง
- Character Token ต้องใช้ Unicode Extended Grapheme Cluster ตาม UAX #29 ไม่ใช่การตัดตาม code point แบบง่าย

---

## 5. ประเด็นคงค้างที่ต้องปิดก่อน milestone ที่เกี่ยวข้อง

รายการเหล่านี้ไม่ได้ทำให้เอกสารทั้งหมดใช้พิจารณาไม่ได้ แต่ต้องมี owner decision หรือ implementation-level specification ก่อน milestone ที่พึ่งพามัน

| ID | ประเด็น | สถานะ/ความเสี่ยง | ต้องปิดเมื่อใด |
|---|---|---|---|
| O-01 | Context Snapshot determinism: replay event history + policy version ต้องได้ผลเดิม | เป็นความเสี่ยงเชิง correctness ของ MC-2A | ก่อน MC-2A runtime acceptance |
| O-02 | Actor/scope/recipient semantics เมื่อมีหลาย participant และหลาย status transition | ต้องทดสอบมากกว่า Pilot 3 dialogues | ก่อน MC-2A runtime acceptance |
| O-03 | Canonical ID/local ID collision และ stale mapping | อาจทำให้ identity mapping ผิด | ก่อน MC-2B lifecycle/exchange acceptance |
| O-04 | Replace/Reconnect ล้มเหลวกลางทางต้อง rollback โดยไม่ทำ mapping เดิมสูญหาย | เป็น data-loss risk | ก่อน MC-2B lifecycle acceptance |
| O-05 | Dependency closure และการรายงาน missing references ใน export | เสี่ยงส่งออกข้อมูลไม่ครบโดยไม่แจ้ง | ก่อน MC-2B export acceptance |
| O-06 | Unknown extensions/fields และ version migration ใน round-trip | เสี่ยงสูญเสียข้อมูลที่ adapter ไม่รู้จัก | ก่อน MC-2B round-trip acceptance |
| O-07 | การแสดง uncertainty เมื่อ Evidence หลายรายการสนับสนุน Claim ไม่เท่ากัน | เสี่ยงทำให้ claim ดูมั่นใจเกินหลักฐาน | ก่อน MC-2C claim acceptance |
| O-08 | Translation/paraphrase/simplification โดยไม่เปลี่ยน proposition | เสี่ยงเปลี่ยนความหมายขณะปรับภาษา | ก่อน MC-2C transformation acceptance |
| O-09 | Token ที่ถูกอ้างโดย Group ระหว่าง ungroup/reorder พร้อมกัน | เสี่ยงเกิด orphan หรือ duplicate active placement | ก่อน MC-2D workspace acceptance |
| O-10 | Deterministic punctuation ordering/alternatives | house style ยังไม่ปิด | ก่อน MC-2D punctuation acceptance |
| O-11 | Unicode EGC target, library/runtime และ conformance | Unicode 18.0.0 เป็นเพียง proposed target; ยังไม่ได้เลือก library หรือรัน official GraphemeBreakTest | ก่อนสร้าง production/runtime token inventory |
| O-12 | Required/Alternative/Decoy source-role assignment | ยัง unassigned ใน research Blueprint | ก่อนสร้าง task-specific token inventory |
| O-13 | D02 route accuracy | ยังคง Unverified; ทดสอบได้เฉพาะการให้/รับ direction response ไม่ใช่การสอนเส้นทางจริง | ก่อนใช้เป็น verified navigation learning content |
| O-14 | Japanese punctuation house style | เก็บ punctuation แยกและรักษาต้นฉบับแล้ว แต่ยังไม่กำหนด normalization/equivalence policy | ก่อนกิจกรรมที่ให้คะแนน punctuation/style |
| O-15 | N5-compatible level label | เป็น internal provisional rubric ไม่ใช่ official exhaustive JLPT list | ก่อนใช้กล่าวอ้างว่าเป็น official N5 content |

### 5.1 Pilot findings ที่แก้ไขแล้วโดยไม่เปลี่ยนข้อความต้นฉบับ

- F-01: D01 objective ถูกปรับให้ตรงกับหลักฐาน; เวลา 10:00 ยังเป็น PROPOSED ไม่ใช่ mutually confirmed
- F-02: D02 เก็บเพียงข้อเท็จจริงว่ามีการให้ทิศทาง; route accuracy ยัง Unverified
- F-03: D03 ระบุ Sunday availability อย่างชัดเจน แต่การเป็น alternative proposal เป็น pragmatic inference
- F-04: `では` และ `じゃあ` มี register notes แยกกัน
- F-05: มี internal N5-compatible rubric; ไม่อ้างว่าเป็น official exhaustive list
- F-06: punctuation แยกจาก Character Token และรักษาลำดับ; house style ยังเปิด
- F-07: willingness, invitation response, proposal, acceptance, commitment และ confirmation แยกกัน

การแก้เหล่านี้เป็น metadata/research annotation ตาม resolution register ไม่ใช่ Human Linguistic Approval

---

## 6. Character Token Blueprint v0.1 — การตัดสินแยก

ผล structural validation:
- 3 Dialogues, 9 Turns, 13 Candidate Patterns, 15 Utterance Segments
- 177 Character Token instances
- 24 punctuation instances ที่แยกต่างหาก
- 61 distinct grapheme values
- IDs ไม่ซ้ำ
- ทุก instance มี Pattern/Segment provenance
- duplicate grapheme ยังคงเป็นคนละ instance
- Pattern ทั้ง 13 และ Segment ทั้ง 15 reconstruct ได้ตรงกับต้นฉบับ
- source roles ยังไม่กำหนด
- Unicode 18.0.0 เป็น proposed target เท่านั้น; official GraphemeBreakTest ยังไม่ได้รัน

**ข้อเสนอ:** อนุมัติ Blueprint เฉพาะสถานะ `AI_REVIEWED_RESEARCH_ONLY` สำหรับใช้เป็น research fixture และ test-design artifact ได้ โดยต้องคง:
- `approval_status=NOT_APPROVED` สำหรับ runtime/player-facing use
- Human Review = NOT_PERFORMED
- Grammar/Naturalness/Context/Meaning = Unverified ทุกมิติ
- source roles = unassigned
- Unicode conformance = pending

การอนุมัติแบบนี้ไม่ใช่การอนุมัติให้สร้าง runtime inventory, ไม่ใช่การอนุมัติ source roles และไม่ใช่การรับรอง Japanese correctness

---

## 7. Gate status ที่ต้องรักษา

| Gate | สถานะปัจจุบัน | ความหมาย |
|---|---|---|
| RG-01 | APPROVED | Turn / Utterance Segment definition |
| RG-02 | AI_REVIEWED_RESEARCH_ONLY | AI research review ทำแล้ว; Human Review ไม่ได้ทำ; 4 dimensions ยัง Unverified |
| RG-03 | APPROVED_FOR_RESEARCH_ONLY — 2026-12-02 | ใช้ได้เฉพาะ research fixture/test-design; runtime/player-facing use ยังไม่อนุมัติ |
| RG-04 | APPROVED | Dependency-intersection invalidation |
| RG-05 | APPROVED | Pilot transient/in-memory |
| RG-06 | APPROVED | Mode switch เฉพาะก่อน LEARNER_CONFIRMED และรักษา identity |
| RG-07 | APPROVED | Unicode EGC ตาม UAX #29; target/library/conformance ยังต้องปิดใน implementation |
| RG-08 | APPROVED | Thai prompts; Japanese learner output |
| RG-09 | APPROVED | Isolated research entry point; ไม่แก้ entry points เดิม |
| RG-10 | NON-NEGOTIABLE | Source/license gate |
| MC-1 / MC-2A/B/C/D | APPROVED WITH CONDITIONS — 2026-12-02 | O-01–O-15 ต้องปิดก่อน milestone/acceptance gate ที่เกี่ยวข้อง; implementation ยังไม่อนุญาต |
| ECP-1 | OPEN / NOT CLEARED | ยังห้าม external corpus acquisition/import |
| ECP-MC-3 | NOT AUTHORIZED | ยังไม่เริ่ม implementation |

หมายเหตุ: สถานะเก่าที่ระบุ RG-02 pending Human Review หรือ RG-03 blocked ใน readiness snapshot ก่อนหน้าเป็น historical snapshot; ให้ใช้ gate update ล่าสุดและเอกสาร AI-only policy/resolution เป็นสถานะปัจจุบัน โดยไม่ตีความว่า AI review เท่ากับ Human Review

---

## 8. สิ่งที่การอนุมัติ MC Design จะอนุญาตและไม่อนุญาต

### หากอนุมัติ MC-1 / MC-2A/B/C/D เป็น design baseline จะอนุญาต

- ใช้ contracts เป็น design baseline สำหรับทำรายละเอียด planning และ acceptance criteria
- ปรับเอกสารเฉพาะจุดตามเงื่อนไขที่ Project Owner ระบุ
- แตก implementation plan เป็น milestone ย่อย พร้อม file allowlist, test plan, failure/recovery plan และ stop conditions
- ทำ research-only analysis เพิ่มเติมที่ไม่เปลี่ยน status/approval โดยพลการ

### จะยังไม่อนุญาต

- เขียนหรือแก้ code, UI, Runtime, Workspace implementation
- สร้าง Importer/Exporter หรือเชื่อม engines จริง
- สร้าง Article Engine หรือ automatic summarization runtime
- สร้าง production token inventory จาก Blueprint
- นำ external corpus เข้าระบบ หรือ redistribute corpus
- เปลี่ยน AI research status เป็น Human Approved / Linguistically Approved
- แก้ `app.py`, `gameplay_test_app.py`, `prototype_app.py`, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, CTF, Player Data หรือ CT-5
- merge, deploy หรือเปลี่ยน branch strategy โดยไม่มีคำสั่งแยก

**Implementation ต้องมี explicit authorization แยกต่างหากหลัง design approval** และต้องเคารพ ECP-1 source/license gate

---

## 9. แบบบันทึกการตัดสินใจของ Project Owner

กรุณาระบุการตัดสินใจเป็นรายส่วน คำตอบที่ไม่เลือกให้คงสถานะ Pending โดยไม่ถือว่าอนุมัติโดยปริยาย

### A. MC Design Baseline

- [ ] **APPROVE WITH CONDITIONS** — อนุมัติ MC-1 และ MC-2A/B/C/D เป็น design baseline ตามขอบเขตและข้อจำกัดในเอกสารนี้; ประเด็น O-01–O-15 ต้องปิดก่อน milestone ที่เกี่ยวข้อง
- [ ] **APPROVE WITH REVISIONS** — อนุมัติหลักการ แต่ให้แก้เอกสารตามรายการที่ Project Owner ระบุ
- [ ] **HOLD** — ยังไม่อนุมัติ; ให้หยุดที่ research/documentation review

เงื่อนไข/รายการแก้ไขเพิ่มเติม: _Project Owner ระบุในคำตอบ_

### B. Character Token Blueprint v0.1

- [ ] **APPROVE FOR RESEARCH-ONLY USE** — อนุมัติ Blueprint เฉพาะ AI_REVIEWED_RESEARCH_ONLY ตามข้อจำกัดในหัวข้อ 6
- [ ] **REQUEST REVISION** — ให้แก้ Blueprint/report ก่อนพิจารณาใหม่
- [ ] **HOLD** — ยังไม่อนุมัติ Blueprint

### C. ขั้นถัดไปหลังการตัดสิน

- [ ] **DOCUMENTATION ONLY** — ปรับ gate register และเอกสารให้ตรงกับคำตัดสินเท่านั้น
- [ ] **PREPARE IMPLEMENTATION PLAN FOR REVIEW** — จัดทำ/ปรับ ECP-MC-3 plan สำหรับพิจารณาอีกครั้งเท่านั้น; ยังไม่เขียน code
- [ ] **NO FURTHER ACTION** — รอคำสั่งใหม่

การเลือก C ข้อใดก็ตามไม่ใช่การอนุญาตให้เริ่ม implementation

---

## 10. Approval record

| รายการ | สถานะ |
|---|---|
| MC Design Baseline | APPROVED WITH CONDITIONS — 2026-12-02 |
| Character Token Blueprint research-only approval | APPROVED FOR RESEARCH-ONLY USE — 2026-12-02 |
| Human linguistic review | NOT PERFORMED |
| Four linguistic dimensions | UNVERIFIED |
| ECP-1 source/license clearance | OPEN |
| ECP-MC-3 implementation | NOT AUTHORIZED |
| Runtime / UI / Importer / Exporter / Article Engine | NOT AUTHORIZED |
| Existing game integration | NOT AUTHORIZED |
| Merge / deployment | NOT AUTHORIZED |

**ข้อสรุป:** Project Owner อนุมัติ MC Design Baseline แบบมีเงื่อนไข และอนุมัติ Character Token Blueprint v0.1 เฉพาะ research-only use เมื่อ 2026-12-02 ตามบันทึกการอนุมัติในหัวข้อ 11

## 11. Project Owner Approval Record — 2026-12-02

**Decision source:** Explicit Project Owner instruction in the project conversation on 2026-12-02.

### A. MC Design Baseline

**Decision: APPROVED WITH CONDITIONS**

อนุมัติ MC-1 และ MC-2A/B/C/D เป็น design baseline โดยมีเงื่อนไข:
- O-01–O-15 ยังคงเป็น open items และต้องปิดก่อน milestone/acceptance gate ที่เกี่ยวข้องตามตารางในหัวข้อ 5
- ข้อกำหนด non-negotiable และ cross-contract invariants ในเอกสารและ contracts ยังคงมีผล
- การอนุมัตินี้ไม่ใช่ runtime validation หรือ implementation authorization
- ไม่อนุญาตให้เริ่ม ECP-MC-3 implementation โดยอัตโนมัติ

### B. Character Token Blueprint v0.1

**Decision: APPROVED FOR RESEARCH-ONLY USE**

อนุมัติ Blueprint เฉพาะการใช้งานเป็น research fixture / test-design artifact ภายใต้เงื่อนไข:
- `fixture_release_status = AI_REVIEWED_RESEARCH_ONLY`
- Human Review ยังคง `NOT_PERFORMED`
- Grammar, Naturalness, Context และ Meaning ยังคง `Unverified`
- Required / Alternative / Decoy source roles ยังคง unassigned
- Unicode 18.0.0 ยังคง proposed target; official GraphemeBreakTest ยังไม่ได้รัน
- ห้ามใช้เป็น runtime/player-facing token inventory และห้ามอ้างว่าได้รับ linguistic approval

### C. Scope and next-step authorization

การอนุมัติครั้งนี้เป็นการอนุมัติ design baseline และ research-only Blueprint เท่านั้น ไม่อนุญาต:
- code, UI, runtime, workspace implementation;
- importer/exporter หรือ engine integration;
- Article Engine / automatic summarization runtime;
- external corpus acquisition/import (ECP-1 remains open);
- modification of protected game systems/files;
- merge or deployment.

ECP-MC-3 implementation ยังคง `NOT AUTHORIZED`. การเริ่ม implementation ต้องได้รับคำสั่งอนุมัติแยกต่างหากจาก Project Owner.

**Approval record status:** RECORDED. No additional approval is inferred.


## 6. O-01–O-15 Design Closure Update — 2026-12-02

Following the Project Owner instruction to complete O-01–O-15, all fifteen items are now **CLOSED_FOR_DESIGN**. See [O-01–O-15 Design Closure Decision Register](ecp-mc-o01-o15-closure-decision-register-2026-12-02.md) for normative rules and per-item gates.

This update does not convert the conditional MC design baseline into runtime acceptance. O-01–O-10 runtime tests remain unexecuted; Unicode conformance is not run; source roles remain unassigned; D02 route accuracy remains unverified; punctuation scoring and official JLPT claims remain blocked by their stated review/evidence gates.

ECP-1 remains open and non-negotiable. ECP-MC-3 implementation remains NOT AUTHORIZED. Protected game systems remain untouched; no merge/deploy occurred.