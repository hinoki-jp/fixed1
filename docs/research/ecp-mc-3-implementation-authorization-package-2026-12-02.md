# ECP-MC-3 — Implementation Authorization Package

**วันที่:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**สถานะ:** UPDATED_AFTER_OWNER_AUTHORIZATION — 3A ACCEPTED_FOR_RESEARCH_ONLY — 3B ACCEPTED_FOR_RESEARCH_ONLY — ACCEPTANCE GATE CLOSED  
**ฐานการออกแบบ:** MC-1, MC-2A, MC-2B, MC-2C, MC-2D, RG-01–RG-10 และ O-01–O-15 Closure Decision Register  
**ขอบเขตเอกสารนี้:** กำหนด milestone, authorization boundary, file allowlist, test gates, stop conditions และหลักฐานที่ต้องส่งมอบก่อนเริ่ม ECP-MC-3

---

## มาตรฐานการอธิบายเครื่องมือในเอกสารทุกฉบับ

เอกสาร ECP-MC ทุกฉบับที่อธิบาย Engine, Tool, Adapter, UI หรือระบบย่อย ต้องแสดงให้ครบทั้ง **ความสามารถ**, **ตัวอย่างผลลัพธ์ที่คาดหวัง**, และ **ตัวอย่างการทำงานร่วมกับระบบอื่น** โดยแยกสถานะผลทดสอบจริงออกจากเป้าหมายที่ยังไม่ Implement อย่างชัดเจน

ตัวอย่างการเชื่อมต่อต้องระบุว่าระบบใดเป็นผู้ส่ง ระบบใดเป็นผู้รับ ส่งข้อมูลชนิดใด ผ่าน API/Adapter/Contract แบบใด และเมื่อทำงานสำเร็จแล้วปลายทางควรได้รับอะไร ห้ามเขียนชื่อระบบปลายทางให้เข้าใจว่ามีการเชื่อมต่อจริง หากยังไม่มี Adapter หรือผลทดสอบรองรับ

มาตรฐานนี้เป็นข้อกำหนดสำหรับเอกสารปัจจุบันและเอกสารที่จะจัดทำต่อไป ไม่ใช่การอนุมัติขยายขอบเขต Implementation

## ภาพรวมว่าเครื่องมือแต่ละส่วนทำอะไรได้

ส่วนนี้เป็นคำอธิบายความสามารถและการเชื่อมต่อ ณ สถานะงานปัจจุบัน ให้อ่านร่วมกับ Implementation Progress/Report ของแต่ละ milestone ซึ่งเป็นหลักฐานรายละเอียดและผลทดสอบเฉพาะส่วน

| ส่วน | ทำหน้าที่อะไร | ผลลัพธ์ที่ผู้ใช้/Engine อื่นได้รับ | การเชื่อมต่อ |
|---|---|---|---|
| **3A Composition Core** | จัดเรียง Character Token instances และ punctuation ที่เตรียมไว้แล้ว | Reconstruction ของข้อความ พร้อมลำดับ instance IDs, Turn/Pattern/Segment provenance | ส่งผลให้ 3B บันทึกเป็น Turn Submission |
| **3B Dialogue/Context Core** | เก็บ Turn, Speaker, Submission, Context Items, สถานะ และความสัมพันธ์ระหว่างบทสนทนา | Dialogue History, Context Snapshot/Delta, referent resolution, dependency/staleness records | รับผลจาก 3A; ให้ 3C แสดงผล; ส่งข้อมูลผ่าน 3D |
| **3C Research UI** | เป็นหน้าทดลองเรียกใช้ 3A/3B โดยไม่ย้าย business logic มาไว้ใน UI | หน้าจอสำหรับทดลองประกอบข้อความ ดู Submission และตรวจ Context | Streamlit เรียก Python APIs ของ 3A/3B ภายในโปรเจ็กต์ |
| **3D Interoperability** | แปลงและตรวจข้อมูลผ่าน Canonical Exchange Contract และ Adapter | Exchange Package, validation/loss reports, operation receipts และการรับข้อมูลแบบ append-as-new ใน In-memory adapter | แลกเปลี่ยนข้อมูลระหว่าง research adapters; ยังไม่มี external Engine adapter |
| **3E Article Transformation** | เป้าหมายคือเปลี่ยน Dialogue/Context เป็น Paragraph, Section และ Short Article | เนื้อหาที่มี Claim/Evidence และ traceability กลับไปยัง Turn/Segment | วางแผนรับข้อมูลจาก 3B และใช้ 3D เมื่อมี Adapter; ยังไม่ implemented |

### ตัวอย่างเส้นทางการทำงานตั้งแต่ต้นจนถึงผลลัพธ์

**เส้นทางที่มี implementation และหลักฐานทดสอบในระดับ Research-only:**

`Character Token Blueprint → 3A Composition → Reconstruction → 3B Dialogue Submission/Context → 3C Research UI`

จากนั้นสามารถใช้ 3D แลกเปลี่ยน Snapshot/Entity ระหว่าง In-memory research adapters โดยตรวจสอบ identity, dependencies และ provenance ก่อนรับข้อมูล

**เส้นทางที่เป็นเป้าหมายในอนาคต:**

`3B Dialogue + Context → 3E Paragraph/Section/Short Article → 3D Exchange → Internal Document/Article Engine`

ตัวอย่างผลลัพธ์ของเส้นทางหลังคือ Paragraph ที่สรุปบทสนทนาได้โดยไม่เปลี่ยนข้อเสนอให้เป็นข้อตกลง และทุก Claim ตรวจกลับไปยัง Turn/Segment ต้นทางได้ แต่ 3E ยังไม่มี implementation จึงห้ามอธิบายว่าเส้นทางนี้ทำงานได้แล้ว

**ข้อควรจำ:** การเชื่อมต่อที่ผ่านการทดสอบระหว่างโมดูลใน Research package หรือระหว่าง In-memory adapters ไม่เท่ากับการเชื่อม Production Engine, Database, Game หรือระบบภายนอก

## 1. Current decision and recommended next action

ECP-MC-3A-S0 remains a historical `CLOSED_WITH_NO_GO` result. The separate S0V1 verification subsequently passed all 853 official Unicode 18.0.0 cases for the exact `regex==2026.11.30` candidate. ECP-MC-3A was then implemented, reviewed and accepted for isolated research use. The Project Owner's broad authorization for the documented ECP-MC plan is recorded in Section 16.

Current state:
1. EGC target remains Unicode 18.0.0 / UAX #29 Revision 49; S0V1 passed 853/853 with 0 failures and 0 skips.
2. `regex==2026.11.30` is selected only for the isolated research package; no global dependency change was made.
3. ECP-MC-3A is `ACCEPTED_FOR_RESEARCH_ONLY` based on Run #40 and source-level review.
4. ECP-MC-3B is `ACCEPTED_FOR_RESEARCH_ONLY`; Run #353 passed 156/156 isolated ECP-MC tests and 187 full-repository tests with one explicit optional GiNZA integration skip; the amended MC-08–MC-25/MC-52 and O-01/O-02 evidence matrix is complete.
5. ECP-MC-3C is implemented and CI-verified for isolated Research-only use. ECP-MC-3D is implemented and accepted for Research-only use. ECP-MC-3E has a design/authorization package only; implementation has not been authorized.

**Recommended next action:** do not begin ECP-MC-3E implementation unless and until its separate scope, source eligibility, file allowlist and acceptance gates receive explicit authorization. Acceptance of 3A–3D does not automatically authorize 3E or Production integration.

**Not authorized:** merge/deploy, protected game-system changes, external corpus acquisition/import before ECP-1 clearance, global dependency changes, or production/runtime integration.

## 2. สถานะและความหมายของการอนุมัติ

| รายการ | สถานะปัจจุบัน | ความหมาย |
|---|---|---|
| O-01–O-15 | CLOSED_FOR_DESIGN | ข้อกำหนดการออกแบบถูกกำหนดแล้ว; acceptance tests ยังต้องผ่าน |
| MC-1 | APPROVED_WITH_CONDITIONS — DESIGN BASELINE | ใช้เป็นข้อกำหนด ไม่ใช่ implementation authorization |
| MC-2A/B/C/D | APPROVED_WITH_CONDITIONS — DESIGN BASELINE | ใช้เป็นข้อกำหนด ไม่ใช่ implementation authorization |
| RG-01–RG-09 | APPROVED | ต้องรักษาขอบเขตและ semantics ตามแต่ละ RG |
| RG-10 / ECP-1 | OPEN — NON-NEGOTIABLE | ห้ามนำเข้า external corpus ก่อน source/license clearance |
| Pilot v0.1 / Blueprint v0.1 | AI_REVIEWED_RESEARCH_ONLY / APPROVED_FOR_RESEARCH_ONLY | ใช้เป็น research reference ตามข้อจำกัดเท่านั้น; ไม่ใช่ภาษาที่ผ่าน Human Review หรือ runtime token bank |
| Human linguistic review | NOT PERFORMED | Grammar, Naturalness, Context, Meaning ยังคง UNVERIFIED |
| Source roles | UNASSIGNED | ห้ามอนุมาน REQUIRED / ALTERNATIVE / DECOY จากชื่อ pattern |
| EGC runtime conformance | S0V1 PASS — 853/853 | ผ่านสำหรับ candidate `regex==2026.11.30` ใน isolated CPython 3.13.18 CI เท่านั้น |
| ECP-MC-3 implementation | 3A–3D ACCEPTED_FOR_RESEARCH_ONLY | 3E design/authorization package only; implementation not authorized |

คำว่า “อนุมัติ” ในเอกสารนี้ต้องระบุ milestone และขอบเขตไฟล์อย่างชัดเจน การอนุมัติ milestone หนึ่งไม่ครอบคลุม milestone ถัดไปโดยปริยาย

---

## 3. Milestone map และ dependency

```
Design Baseline (MC-1 / MC-2A-D / RG / O-01..O-15)
                         |
                         v
              MC-3A-S0 CLOSED_WITH_NO_GO
                         |
                         v
       S0V1 full 853-case candidate verification
       (separate owner decision; isolated only)
                         |
             853/853 + owner library decision
                         |
                         v
                MC-3A Composition Core
                         |
                Core acceptance gate
                         |
                         v
             MC-3B Dialogue / Context Core
                         |
              Context acceptance gate
                         |
                         v
                MC-3C Isolated UI

        MC-3D Interoperability (separate authorization)
        MC-3E Article Transformation (separate authorization)
```

MC-3D และ MC-3E ไม่ใช่ dependency ที่ต้องทำให้เสร็จเพื่อให้ 3A/3B ทำงานได้ และต้องไม่ถูกรวมเข้า milestone แรก

### Milestone definitions

| Milestone | วัตถุประสงค์ | สถานะ |
|---|---|---|
| 3A-S0 | Unicode EGC technical spike | **CLOSED_WITH_NO_GO — 2026-12-02** |
| 3A-S0V1 | ทดสอบ `regex==2026.11.30` กับ official Unicode 18.0.0 GraphemeBreakTest ครบ 853 cases | **PASS_FOR_CANDIDATE_VERIFICATION** |
| 3A | Deterministic Character Composition Core | **ACCEPTED_FOR_RESEARCH_ONLY** — Run #40, 58/58 plus source review |
| 3B | Dialogue Session + Context Core แบบ transient | **ACCEPTED_FOR_RESEARCH_ONLY** — Run #353, 156/156 isolated tests; 187 full-repository tests with one explicit optional GiNZA skip |
| 3C | Isolated Streamlit Research UI | **BLOCKED** pending separate 3C authorization and allowlist |
| 3D | Engine Interoperability / Exchange Prototype | separate authorization; ไม่รวมใน 3C |
| 3E | Dialogue-to-Article Research Prototype | separate authorization; ต้องผ่าน evidence/review/source gates |

## 4. ECP-MC-3A-S0 — Historical record (CLOSED_WITH_NO_GO)

S0 closed on 2026-12-02. Its evidence is recorded in [S0 Technical Spike Report](ecp-mc-3a-s0-unicode-egc-spike-report.md).

- S0 acceptance was **not achieved**.
- No segmentation library was selected.
- The original S0 file allowlist and work description below are historical records only; they do not authorize a rerun.
- Any future candidate test must follow S0V1 and receive a separate execution decision.
- The S0 NO-GO cannot be bypassed by proceeding directly to ECP-MC-3A.

See [S0 Follow-up Verification Plan](ecp-mc-3a-s0-follow-up-verification-plan-2026-12-02.md).

## 5. ECP-MC-3A — Composition Core (authorization รอบถัดไป)

### 5.1 เป้าหมาย

สร้าง deterministic composition logic ใน isolated research package โดยรักษา Character Token Instance identity, multiplicity, order, provenance และ punctuation identity

### 5.2 หน้าที่ที่อยู่ใน scope

- fixture loader/validator สำหรับ research fixture ที่ได้รับอนุญาตเท่านั้น
- Character Token instance model และ punctuation model
- inventory/source pool และ workspace
- Word-first grouping และ Sentence-first ordering
- place/remove/reorder/group/ungroup operations
- mode switch ก่อน LEARNER_CONFIRMED ตาม RG-06
- shared normalized utterance output contract
- structural validation และ explicit error/recovery semantics
- revision preconditions และ logical atomicity ตาม O-09
- deterministic reconstruction จาก token instances และ punctuation positions

### 5.3 File allowlist สำหรับ 3A

```
src/
  research/
    ecp_mc/
      __init__.py
      fixture_loader.py
      fixture_validator.py
      models/
        __init__.py
        character_token.py
        punctuation.py
        pattern.py
        turn.py
      grapheme_segmenter.py
      token_inventory.py
      composition_workspace.py
      composition_operations.py
      utterance_reconstructor.py
      validation.py

tests/
  research/
    ecp_mc/
      test_fixture_loader.py
      test_fixture_validator.py
      test_grapheme_segmenter.py
      test_token_inventory.py
      test_composition_workspace.py
      test_composition_operations.py
      test_utterance_reconstructor.py
      test_mc_composition_core.py
```

การเพิ่ม/เปลี่ยนไฟล์นอก allowlist ต้องหยุดและขอ scope change ก่อนเสมอ ห้ามแก้ global `requirements.txt` โดยอาศัยการอนุมัติ 3A; หากจำเป็นต้องเพิ่ม dependency ต้องเสนอการตัดสินใจแยกก่อน

### 5.4 Fixture policy

- ใช้ synthetic technical fixtures สำหรับการทดสอบ logic เป็นค่าเริ่มต้น
- Pilot v0.1 และ Blueprint v0.1 อ่านได้เฉพาะตามสถานะ research-only และข้อจำกัดเดิม
- ห้ามถือ Pilot pattern เป็น approved linguistic answer, runtime token bank หรือ benchmark
- ห้ามกำหนด source role จาก pattern labels
- ห้ามใช้ external corpus หรือข้อมูลที่ยังไม่ผ่าน ECP-1
- หาก test ต้องการ linguistic correctness ให้ถือเป็น UNVERIFIED และไม่ใช้เป็น acceptance assertion

### 5.5 3A Acceptance Gate

ต้องผ่าน MC-01–MC-07, MC-41–MC-50 และ MC-51 เมื่อเงื่อนไข test fixture เหมาะสม โดยอย่างน้อยต้องพิสูจน์ว่า:
- [ ] duplicate grapheme values ยังคงเป็นคนละ instance IDs
- [ ] ทุก instance มี active location ได้เพียงหนึ่งตำแหน่ง
- [ ] group/ungroup ไม่ clone, delete หรือเปลี่ยน identity
- [ ] reorder เปลี่ยนเฉพาะตำแหน่ง ไม่เปลี่ยน provenance
- [ ] Word-first และ Sentence-first ให้ normalized output เทียบเท่ากันเมื่อ sequence เดียวกัน
- [ ] mode switching รักษา IDs, multiplicity, order และ punctuation
- [ ] ambiguous grouping ต้องถาม/รอ learner choice; ห้ามเดา segmentation
- [ ] incomplete construction เก็บต่อได้และไม่ถูกตัดสินว่าผิด
- [ ] punctuation identity/position แยกจาก grapheme tokens และ reconstruct ได้ตรง
- [ ] failed operation ไม่ทำให้ last valid workspace state เสียหาย
- [ ] stale workspace revision ถูกปฏิเสธหรือเข้าสู่ explicit review/refresh path
- [ ] EGC implementation ผ่าน conformance ที่กำหนดใน S0
- [ ] test report แสดง command, count, pass/fail/skipped และ environment

---

## 6. ECP-MC-3B — Dialogue Session and Context Core

### 6.1 เป้าหมาย

เพิ่ม transient Dialogue Session และ Context Engine แยกจาก transcript โดยไม่สร้าง Player Data หรือ persistent progress

### 6.2 หน้าที่ใน scope

- Dialogue / Turn / Segment models ตาม RG-01
- immutable learner submission history
- Context Item, Status Event, Snapshot และ Delta
- deterministic snapshot จาก ordered events + explicit policy inputs (O-01)
- participant-specific knowledge (O-02)
- actor/action/target/recipient/scope/evidence provenance
- delivery, acknowledgement, belief, acceptance, confirmation ที่แยกจากกัน
- dependency graph และ selective invalidation (RG-04)
- uncertain impact -> STALE_REVIEW_REQUIRED
- distinction ระหว่าง LEARNER_CONFIRMED กับ Context Item CONFIRMED
- evaluation contract ที่คง Grammar/Naturalness/Context/Meaning แยกมิติและ unknown เป็น Unverified

### 6.3 File allowlist สำหรับ 3B

```
src/
  research/
    ecp_mc/
      models/
        dialogue.py
        context.py
        evaluation.py
      dialogue_session.py
      context_engine.py
      dependency_tracker.py
      evaluation_contract.py

tests/
  research/
    ecp_mc/
      test_dialogue_session.py
      test_context_engine.py
      test_dependency_tracker.py
      test_evaluation_contract.py
      test_mc_context_integration.py
```

3B ต้องใช้ Composition Core API ที่ผ่าน 3A acceptance แล้ว ห้ามสร้าง composition logic ซ้ำใน Dialogue Session

### 6.4 3B Acceptance Gate

ต้องผ่าน MC-08–MC-18, MC-19–MC-25 และ MC-52:
- [x] Turn = one communicative contribution by one Speaker; multiple Segments ต้อง explicit
- [x] Transcript, Dialogue State และ Participant Knowledge แยกจากกัน
- [x] Snapshot deterministic และ versioned
- [x] event order และ explicit policy inputs มีผลที่ reproducible
- [x] recipient delivery ไม่ได้แปลว่า recipient belief/acceptance
- [x] willingness, proposal, acceptance, answer, confirmation และ commitment ไม่ถูกรวมเป็นสถานะเดียว
- [x] learner confirmation ไม่ได้อนุมัติ linguistic correctness หรือ context facts
- [x] dependency-intersection invalidation กระทบเฉพาะ downstream ที่เกี่ยวข้อง
- [x] uncertain impact -> STALE_REVIEW_REQUIRED
- [x] prior revisions ยังคงตรวจสอบย้อนกลับได้
- [x] unknown evaluation dimensions คง UNVERIFIED
- [x] session เป็น in-memory/transient; ไม่มี Player Data, login, persistent score หรือ long-term storage
- [x] integration tests ใช้โมดูลจริงและแสดง provenance ครบ


**Evidence:** [ECP-MC-3B Acceptance Evidence Matrix](ecp-mc-3b-acceptance-evidence-matrix-2026-12-02.md); Run #353; 156/156 isolated tests and 187 full-repository tests with one explicit optional GiNZA integration skip.
---

## 7. ECP-MC-3C — Isolated Research UI (separate authorization)

The detailed proposed scope and exact file allowlist are now recorded in [ECP-MC-3C UI Authorization Package](ecp-mc-3c-ui-authorization-package-2026-12-02.md). **Status: PROPOSED — NOT AUTHORIZED FOR IMPLEMENTATION.**

เสนอให้ทำหลัง 3A และ 3B ผ่าน acceptance เท่านั้น

Entry point ที่เสนอ:
`research_apps/ecp_mc_app.py`

Allowlist เบื้องต้น:
```
research_apps/
  ecp_mc_app.py

tests/
  research/
    ecp_mc/
      test_ecp_mc_ui.py
```

ข้อกำหนด:
- ใช้ Streamlit ได้ แต่ต้องแยก entry point และ state จากแอปเดิม
- UI callbacks เรียก Core APIs; ห้ามฝัง business logic ใน callbacks
- แสดง Dialogue History, current Turn, Source Pool, composition mode, punctuation, reconstructed utterance และ evaluation status
- Thai instructions/prompts; Japanese learner-produced output; English gloss เป็น optional
- reset ล้าง transient state อย่างชัดเจน
- ไม่มี login, Player Data, persistent score, multiplayer หรือ external AI evaluation

ห้ามแก้ `app.py`, `gameplay_test_app.py`, `prototype_app.py` และ Gameplay Test Lab เดิมทุกกรณี

---

## 8. ECP-MC-3D / 3E — แยกการอนุมัติอย่างเด็ดขาด

### 3D — Engine Interoperability

ต้องมี authorization ใหม่ก่อนเริ่ม และต้องกำหนด exact adapter/manifest/exchange files เพิ่มเติมก่อนอนุมัติ

Acceptance เน้น MC-29–MC-34:
- validate-only เป็น default
- required dependency closure
- opaque, issuer-namespaced canonical IDs
- staged replacement; old adapter retained until verified commit
- conflict abort by default
- loss report สำหรับ unsupported fields
- preserve IDs, mappings, multiplicity, provenance, revisions และ review status
- fault injection/recovery tests

### 3E — Dialogue-to-Article Transformation

ต้องมี authorization ใหม่ก่อนเริ่ม และต้องผ่าน MC-2A/2B evidence lineage readiness, source eligibility และ review gates

Acceptance เน้น MC-26–MC-28 และ MC-35–MC-40:
- Claim/Evidence graph
- SUPPORTS / CONTRADICTS / QUALIFIES / CONTEXTUALIZES
- transformation lineage จาก source proposition
- preserve actor, action, polarity, modality, time, location, quantity, condition, attribution, uncertainty และ speech-act force
- ห้ามสร้าง factual claim ที่ไม่มี evidence
- ห้าม promote PROPOSED เป็น CONFIRMED
- ห้ามรวม independent dialogues เป็นเหตุการณ์เดียวกันโดยไม่มี Context Bridge
- draft fixture ห้ามเผยแพร่เป็น factual article

---

## 9. Global exclusions — ใช้กับทุก milestone

ห้ามแก้ไขหรือเปลี่ยนพฤติกรรมของ:
- `app.py`
- `gameplay_test_app.py`
- `prototype_app.py`
- existing `src/game/` gameplay modules
- Scenario v1 JSON/model/validator
- SentenceData v2 / Sentence Engine / SentenceValidator
- Dictionary Engine
- CTF / World / pickup / collision / token lifecycle
- Player Data / login / persistent progress
- `data/jitendex.db` (ห้ามใช้และห้ามรวมใน transfer)
- CT-5
- global dependency files เว้นแต่ได้รับอนุมัติแยก
- production engine connections
- external corpus import/acquisition ก่อน ECP-1 clearance

ทุก milestone ต้องอยู่ใน isolated `src/research/ecp_mc/`, `tests/research/ecp_mc/`, `research_apps/` และ `docs/research/` ตาม allowlist ที่อนุมัติ

หากพบว่าต้องแตะไฟล์นอก allowlist, เปลี่ยน contract, เพิ่ม persistence, ใช้ external corpus, เปลี่ยน dependency หรือเชื่อมระบบเดิม ให้หยุดก่อนแก้ไขและส่ง change request

---

## 10. Test, review และ evidence protocol

ทุก milestone ต้องส่งมอบ:
1. exact files added/modified/deleted
2. test commands ที่รันจริง
3. test counts: total / passed / failed / skipped
4. environment/runtime/dependency versions
5. acceptance matrix ที่ map test IDs กับผลจริง
6. known limitations และ unverified items
7. regression/scope scan เทียบ protected files
8. commit SHA และ branch
9. statement ว่าไม่มี merge/deploy
10. reviewer notes และ unresolved risks

ห้ามใช้คำว่า “ผ่านทั้งหมด” หากมี skipped tests หรือ acceptance item ที่ไม่มีหลักฐาน ให้ระบุเป็น PARTIAL/NOT VERIFIED

### Review gates

- Code review ต้องตรวจ architecture boundaries และ contract conformance ไม่ใช่แค่ test pass
- Test pass ไม่ได้แทน Human linguistic review
- AI review ต้องติดป้าย AI_REVIEWED_RESEARCH_ONLY
- ไม่เปลี่ยน Unverified เป็น Good/Approved โดย inference
- ไม่เปลี่ยน source roles จาก UNASSIGNED หากไม่มี task-specific evidence/review
- ไม่อ้าง Unicode conformance ก่อน official test ผ่านครบตาม pinned version

---

## 11. Stop-work conditions

ต้องหยุดทันทีและรายงาน Project Owner เมื่อเกิดข้อใดข้อหนึ่ง:
1. ต้องแก้ไฟล์นอก allowlist
2. ต้องแก้ protected game/engine files หรือ app entry points
3. พบ fixture/schema/contract ambiguity ที่ตัดสินได้หลายแบบ
4. identity, multiplicity, provenance หรือ punctuation อาจสูญหาย
5. operation ไม่ atomic หรือ recovery state ไม่ชัด
6. stale dependency impact ระบุไม่ได้
7. candidate EGC ไม่สามารถพิสูจน์ Unicode version/conformance
8. ต้องเพิ่ม dependency/global requirements โดยยังไม่ได้อนุมัติ
9. ต้องใช้ external corpus หรือ source/license ยังไม่ clear
10. ต้องเพิ่ม database, persistent storage, login หรือ Player Data
11. มีการเปลี่ยน linguistic/factual status จาก Unverified โดยไม่มี review evidence
12. test failure ที่อาจกระทบ invariant หรือ protected system
13. GitHub branch/head เปลี่ยนจากที่ตรวจสอบไว้ หรือ write target ไม่ตรง repository/branch/account ที่กำหนด

เมื่อหยุด ห้ามทำ workaround ที่ขยาย scope เอง ให้ส่ง: เหตุการณ์, ไฟล์/contract ที่เกี่ยวข้อง, ผลกระทบ, ทางเลือกที่ปลอดภัย และการอนุมัติที่ต้องการ

---

## 12. Git and repository controls

- Repository: `hinoki-jp/fixed1`
- Branch: `study/japanese-example-corpus-pipeline`
- GitHub write account: Primary / `rex3981`
- ทุก commit ต้องอยู่บน branch ที่กำหนด
- ห้าม merge หรือ deploy
- ห้าม force-push หรือ rewrite history
- ห้ามลบ/ย้ายไฟล์เดิม
- ก่อน write ให้ตรวจ branch head และ target file state
- หลัง write ให้ตรวจ changed-file list และยืนยันว่าไม่มีไฟล์นอก allowlist
- หาก branch head เปลี่ยนระหว่างทำงาน ให้หยุดและ reconcile ก่อนดำเนินการต่อ

---

## 13. สิ่งที่ต้องขออนุมัติจาก Project Owner

The next decision, if the Project Owner wishes to continue the Unicode gate, is limited to:

**ECP-MC-3A-S0V1 — isolated full-conformance verification only**

The decision must explicitly permit:
- disposable Python environment creation;
- installation of exactly `regex==2026.11.30` into that disposable environment only;
- retrieval and verification of the pinned Unicode 18.0.0 GraphemeBreakTest data;
- running the existing focused tests and all 853 official conformance cases;
- recording the verification report under an explicitly approved documentation path.

It must not include Composition Core, global dependency changes, runtime, UI, protected systems, external corpus, merge or deploy.

### Owner decision record

- [ ] APPROVE ECP-MC-3A-S0V1 verification-only scope
- [ ] REQUEST CHANGES to the S0V1 scope
- [ ] DEFER

**Owner decision / notes:** _รอ Project Owner ระบุ_

## 14. Final readiness statement

The design baseline remains suitable for staged technical work, but the Unicode implementation gate is currently **NO-GO**. The safe next step is to consider S0V1 verification only, then review the evidence and library/dependency trade-offs separately. No Composition Core implementation may start until the full Unicode gate and a separate implementation authorization are satisfied.

**Current status: S0 CLOSED_WITH_NO_GO — S0V1 PROPOSED / NOT EXECUTED — ECP-MC-3A BLOCKED — NO IMPLEMENTATION AUTHORIZATION.**

## 15. Superseding EGC gate status — 2026-12-02

- S0: `CLOSED_WITH_NO_GO`; no EGC library selected.
- `regex 2026.5.9`: rejected for Unicode 18.0.0 based on 10/10 known GB9c probe failures.
- `regex 2026.11.30`: promising candidate only; exact package was not installed or run against the official 853-case suite in the prior spike.
- A proactive disposable-environment installation attempt for `regex==2026.11.30` was blocked by DNS/network resolution failure; the environment was removed. No candidate package was installed and no S0V1 conformance run occurred. See the [S0V1 verification plan](ecp-mc-3a-s0-follow-up-verification-plan-2026-12-02.md).
- S0 harness was hardened after closure to validate the GraphemeBreakTest header and expected 853-case count and to record raw-byte SHA-256 and byte count. Its focused suite contains 13 tests; this verifies harness behavior only and does not reopen or pass S0.
- Next candidate step is S0V1, an isolated verification-only task. It requires a disposable environment, exact package pin, test-data provenance/hash, runtime version record and 853/853 result. Any failure blocks candidate acceptance.
- A passing S0V1 result only supports a separate Project Owner library decision; it does not authorize ECP-MC-3A.
- ECP-MC-3A implementation, all later milestones, global dependency changes, UI/runtime, external corpus, protected game changes, merge and deploy remain unauthorized.


## 16. Superseding owner authorization and EGC gate — 2026-12-02

The Project Owner's explicit instruction in the project conversation is to proceed with **all planned ECP-MC work**, treat the plan's milestones as approved, and resolve technical failures through evidence-led research while preserving the design contracts and exclusions. This supersedes the pending owner-decision checkboxes in Sections 13–15 for the purposes of staged work on the research branch. It does not waive any acceptance gate, source/license restriction, protected-system exclusion, or stop condition.

### S0V1 result and candidate decision

- S0V1 run `46882011642` passed all 853 official Unicode 18.0.0 cases, with 0 failures and 0 skips; 13 focused tests passed.
- Full evidence: [S0V1 verification report](ecp-mc-3a-s0v1-unicode-egc-verification-report-2026-12-02.md).
- Candidate selected for the isolated research implementation: `regex==2026.11.30`.
- Selection controls: exact pin only; no global requirements change; preserve upstream license notices; re-run the official suite on any version/runtime/implementation change.
- Known supply-chain caveat: PyPI lists one maintainer and no provenance attestation for this release. This is recorded as a risk, not silently treated as resolved.
- Python baseline for this candidate is >=3.11; the verified CI runtime is CPython 3.13.18.

### Revised staged status

| Milestone | Status |
|---|---|
| 3A-S0 | CLOSED_WITH_NO_GO (historical) |
| 3A-S0V1 | PASS_FOR_CANDIDATE_VERIFICATION |
| EGC candidate | SELECTED_FOR_ISOLATED_RESEARCH_IMPLEMENTATION: regex==2026.11.30 |
| ECP-MC-3A | AUTHORIZED_TO_PROCEED_WITHIN_ALLOWLIST; acceptance not yet demonstrated |
| ECP-MC-3B | AUTHORIZED_TO_PROCEED_AFTER_3A_ACCEPTANCE |
| ECP-MC-3C | BLOCKED_PENDING_SEPARATE_3C_AUTHORIZATION_AND_ALLOWLIST |
| ECP-MC-3D | AUTHORIZED_AS_SEPARATE_STAGED_MILESTONE_AFTER_3A/3B; exact exchange/adapter allowlist must be documented before implementation |
| ECP-MC-3E | AUTHORIZED_AS_SEPARATE_STAGED_MILESTONE_AFTER_CONTEXT/EVIDENCE/SOURCE GATES; ECP-1 remains mandatory |

### Scope controls remain binding

- All work stays on `study/japanese-example-corpus-pipeline` and under isolated research paths.
- No merge, deploy, force-push, protected application/game/engine changes, `jitendex.db`, CT-5, Player Data, persistent learner progress, or production integration.
- No external corpus acquisition/import until ECP-1 source/license clearance.
- No linguistic/factual promotion from Unverified without appropriate human review/evidence.
- A milestone cannot be marked accepted merely because files exist or tests are written; commands must run and evidence must be recorded.
- Any required expansion beyond an approved file allowlist must be documented as a scope amendment before the affected implementation.

**Current state:** S0V1 PASS; ECP-MC-3A and 3B are ACCEPTED_FOR_RESEARCH_ONLY; ECP-MC-3C remains blocked pending its separate authorization and exact allowlist; 3D/3E remain separate staged milestones with their own source/evidence gates.


## 17. ECP-MC-3A implementation scope amendment and current evidence — 2026-12-02

The Project Owner's broad execution authorization is recorded in Section 16. To make the research implementation reproducible without modifying production dependencies, the following support paths are added to the 3A allowlist:

- `src/research/__init__.py` — isolated research namespace.
- `requirements-ecp-mc-research.txt` — exact research-only dependency pin; must not be merged into production requirements by implication.
- `tests/research/ecp_mc/fixtures.py` — synthetic test fixture factory.
- `.github/workflows/ecp-mc-3a-core-tests.yml` — isolated test workflow; read-only token; branch-limited execution.
- `docs/research/ecp-mc-3a-implementation-progress-2026-12-02.md` — evidence and progress record.

These are test/research support paths only. They do not authorize a production dependency change, runtime/UI, or protected-system integration.

### Implementation status

- Core Composition modules and tests are implemented under the 3A allowlist.
- EGC uses the S0V1-selected exact pin `regex==2026.11.30`, isolated in `requirements-ecp-mc-research.txt`.
- S0V1 official Unicode 18.0.0 GraphemeBreakTest evidence: **853 passed, 0 failed, 0 skipped** for the exact candidate and pinned source data.
- Corrected Composition Core CI run `46885368214`: 51/51 passed after the serializer fix.
- Follow-up model and actual-source integration review added direct one-EGC model enforcement, actual Character Token Blueprint/Pilot loading, exact Pattern/Segment provenance, segment-local UTF-16 offset checks, source role preservation, content-addressed fixture revision, punctuation round-trip and submitted-snapshot immutability tests.
- Latest CI run `46890153141`, tested commit `5fd832565a189233e8e16a2f4f22c734d6ecd539`: Python 3.13.18; exact dependency pin installed; compile passed; **58 tests passed, 0 failed, 0 skipped**; artifact downloaded and inspected.
- Actual fixture integration verifies 13 Patterns, 15 Segments, 177 Character Token instances, 24 separate punctuation instances, exact reconstruction, and multi-segment provenance.
- Source-level review found no violation of the approved 3A invariants within the current research-only scope.
- ECP-MC-3A is therefore `ACCEPTED_FOR_RESEARCH_ONLY — 3B HANDOFF READY`.
- Cross-platform behavior and human linguistic correctness remain unverified. All four linguistic dimensions remain Unverified; no source roles are assigned.

### MC-47 boundary

3A provides immutable submitted Workspace revisions and reconstruction/provenance snapshots. The transient Dialogue Session history collection and Context Item non-promotion rules are implemented in 3B, whose explicit scope includes immutable learner submission history and the separation between learner confirmation and Context Item confirmation. The 3B acceptance suite must verify this end-to-end.

### 3A exclusions retained

No production/gameplay/runtime/UI integration, no global dependency changes, no external corpus, no Player Data/persistence, and no protected systems were touched. The single workflow file on `main` exists only to expose manual dispatch; research code remains on the research branch.

### Next milestone

ECP-MC-3B may now begin under Section 6's existing file allowlist and acceptance gate. 3B must consume the accepted Composition Core API and must not duplicate composition logic.

**No later milestone is considered accepted by this amendment.** ECP-MC-3B/3C remain predecessor-gated; ECP-MC-3D/3E retain their separate detailed allowlist and source/evidence requirements. No merge or deploy is authorized.


## 18. ECP-MC-3A Acceptance Decision — 2026-12-02

**Decision:** `ACCEPTED_FOR_RESEARCH_ONLY`.

The decision is based on the latest 58/58 CI result (Run `46890153141`), inspection of its retained artifact, the separate S0V1 853/853 official Unicode conformance evidence, and source-level review against MC-01–MC-07, MC-41–MC-50 and MC-51.

The acceptance boundary is Composition Core only. MC-47's immutable submitted Workspace snapshot is supplied by 3A; the transient Dialogue Session history collection and Context Item state semantics are assigned to 3B and remain part of the 3B acceptance gate.

This decision activates the existing ECP-MC-3B authorization in Section 6. It does not authorize later milestones, merge/deploy, production integration, or changes to protected game systems.

## 19. ECP-MC-3B Context Continuity Scope Amendment — 2026-12-02

The Project Owner's broad execution authorization covers the documented ECP-MC-3 plan. Review of the source Context Continuity Contract showed that the existing 3B Acceptance Gate includes MC-19–MC-25, while the original 3B file allowlist did not include the Bridge, Thread/Branch, and Knowledge Reuse contracts needed to test those cases. This amendment resolves that mismatch before implementation; it does not remove or weaken any acceptance criterion.

### 18.1 Additional 3B responsibilities

- Implement the Context Item lifecycle taxonomy from the Context Continuity Contract: `ASSERTED`, `PROPOSED`, `QUESTIONED`, `ANSWERED`, `ACCEPTED`, `CONFIRMED`, `DECLINED`, `RETRACTED`, `SUPERSEDED`, and `UNRESOLVED`, with dependency staleness represented separately as `STALE` / `STALE_REVIEW_REQUIRED`.
- Every status-changing Status Event records the explicit previous/new status, actor, action, target, status scope, source Turn/Pattern/Segment provenance, evidence, and policy/review metadata. Event type must not be silently equated with item status.
- Participant Knowledge keeps `COMMUNICATED_TO`, `KNOWN_BY` / `UNKNOWN_TO`, `BELIEVED_BY`, acknowledgement, acceptance and confirmation as separate participant-scoped relations. Delivery, visibility, acknowledgement, knowledge, belief, acceptance and learner confirmation must not promote one another implicitly.
- Add read-only Context Bridge views with source/target Dialogue revisions, selected/excluded Context Items, transformation, recipient scope, reason, provenance, review status and explicit knowledge-transfer evidence. Bridge creation or recipient visibility alone must not mutate Participant Knowledge or Context Item status.
- Add Dialogue Thread/Branch records with explicit parent Dialogue revision. A new Dialogue/Branch starts with isolated Local Context unless a selected Bridge is explicitly supplied.
- Add a separate Reusable Knowledge Candidate model. Reuse of a candidate must not carry forward event-specific participants, dates, places or other Local Context; candidates remain unapproved until the required human review.
- Support referent resolution only from the caller-authorized Context Snapshot and explicit referent identity; do not search the transcript as an implicit fallback.
- Add a Pattern Review Evidence contract for MC-12: an explicitly related alternative Pattern is evidence for a Turn only when the exact Pattern/Segment mapping has human REVIEWED/APPROVED status, reviewer identity and evidence. AI-only review remains UNVERIFIED; this does not assign linguistic dimension scores.
- Verify MC-17 transient Dialogue Session restart semantics: a new session starts empty, while prior in-memory snapshots remain immutable; no persistent carry-over is introduced.

### 18.2 Additional file allowlist

```
src/research/ecp_mc/
  models/
    context_bridge.py
    dialogue_thread.py
    reusable_knowledge.py
    pattern_evidence.py
  context_bridge.py
  dialogue_thread.py
  knowledge_reuse.py
  pattern_evidence.py

tests/research/ecp_mc/
  test_context_bridge.py
  test_dialogue_thread.py
  test_knowledge_reuse.py
  test_context_lifecycle.py
  test_pattern_evidence.py

Existing 3B support test:
  tests/research/ecp_mc/test_dialogue_session.py (MC-17 restart case)
```

The existing 3B allowlist in Section 6.3 remains active. These additional paths are added to it only for the responsibilities listed in this amendment. Existing 3A Composition Core APIs remain read-only dependencies; no duplicate composition logic is permitted.

### 18.3 Acceptance mapping

- MC-12: explicit alternative Pattern/Segment evidence is recognized only after human review; AI-only Patterns remain Unverified.
- MC-17: transient session restart creates an empty new session without mutating prior snapshots.
- MC-19: explicit referent resolution from authorized Context Snapshot.
- MC-20 and MC-23: selected-item Context Bridge, revision/provenance preservation, and no implicit knowledge/status promotion.
- MC-21: isolated Dialogue creation without implicit Local Context inheritance.
- MC-22: dependency-intersection invalidation, upstream-first evidence-backed review, and retained revisions.
- MC-24: Reusable Knowledge Candidate separated from event-context carry-forward.
- MC-25: branch parent revision and independent branch state.
- MC-52: exact source Pattern and Segment mapping for each applicable Status Event.

All additions remain transient, in-memory, research-only. No database, Player Data, login, persistent score, external corpus, production/gameplay entry point, protected system, merge, or deploy is authorized.

**Status:** Scope amendment recorded under the existing broad Project Owner authorization. The full amended MC-08–MC-25 and MC-52 gate is demonstrated by Run #353 tests and artifacts; see Section 21 for final Research-only closure.


## 20. ECP-MC-3B implementation progress — 2026-12-02 (historical checkpoint; superseded by Section 21)

The isolated 3B implementation is in progress under the Section 19 scope amendment.

Latest CI:
- Run #289: https://github.com/hinoki-jp/fixed1/actions/runs/46912080604
- Tested commit: `77077accd8934fdd9097b57392601818b647c858`
- CPython 3.13.18; exact `regex==2026.11.30`
- `compileall`: PASS
- ECP-MC tests: **144 passed, 0 failed, 0 skipped**
- Artifact ID: `15619752855`
- Artifact SHA-256: `db511d555debd9241f3d80bacbc1f332d0af29ca1ae4e77402e1aec5bd4bec48`
- Artifact downloaded and inspected.

The implementation now covers transient Dialogue Session history/restart, Context Items/Status Events/Snapshots/Deltas, Participant Knowledge, dependency invalidation/review, exact-snapshot Context Bridge access, Branch parent and Bridge revision pinning, referent resolution without Transcript fallback, reviewed Reusable Knowledge, and exact alternative Pattern evidence without linguistic score promotion.

**Acceptance boundary:** 144/144 applies only to `tests/research/ecp_mc`. The first full-repository regression attempt (#293) did not reach test execution: installing the existing unpinned requirements attempted to build `spacy → thinc → blis` from source under CPython 3.13.18 and Cython failed at `blis/py.pyx`. The isolated ECP-MC job still passed. The workflow's full-repository job now uses Python 3.12 to test compatible binary wheels; this is a CI-only environment choice, not a project runtime change. The retry result is pending. The MC-08–MC-25 and MC-52 acceptance matrix also still requires explicit source-level mapping and final review. Therefore 3B remains `IMPLEMENTATION_IN_PROGRESS — ACCEPTANCE NOT YET CLOSED`.

See [ECP-MC-3B Progress Report](ecp-mc-3b-implementation-progress-2026-12-02.md).

No 3C UI work, merge, deploy, protected-system changes, external corpus import, persistent Player Data or production integration is authorized by this progress record.


## 21. ECP-MC-3B Final Acceptance Closure — 2026-12-02

**Status:** `ACCEPTED_FOR_RESEARCH_ONLY` — 3B Acceptance Gate CLOSED under the Project Owner's instruction in chat on 2026-12-02.

### Final verification
- Branch: `study/japanese-example-corpus-pipeline`
- Tested commit: `34f976ee0c72f1f84779197fecfc132145f04c1e`
- CI: [Run #353](https://github.com/hinoki-jp/fixed1/actions/runs/46918788667); both jobs PASS.
- ECP-MC research suite: **156 passed, 0 failed, 0 skipped**.
- Full existing repository regression: **187 tests, 0 failures, 1 explicit optional GiNZA integration skip**.
- CPython 3.13.18; `regex==2026.11.30`; compile checks passed.
- Research artifact: `15627470139`, SHA-256 `5bf25b853014617c080c832c4eab8d0e3644bfa98384b9552f7b31847f8b3267`.
- Full regression artifact: `15625678370`, SHA-256 `802ad2cc9ff232b713645d50a89fb75a4eb9f156694c3e9f1f9c5a438ffb9bb1`.
- Complete test mapping and limitations: [ECP-MC-3B Acceptance Evidence Matrix](ecp-mc-3b-acceptance-evidence-matrix-2026-12-02.md).

### Acceptance boundary
- MC-08–MC-18, MC-19–MC-25, MC-52 and O-01/O-02 runtime invariants are covered by the mapped tests.
- Context Items require source Turn provenance or explicit `initial_context=True`; follow-up Status Events preserve their own exact Turn/Pattern/Segment provenance.
- Dialogue Turn revisions are immutable and revision-traceable; only explicit dependency descendants become stale; stale/superseded submissions cannot be newly confirmed; stale descendants require evidence-backed upstream-first review.
- The actual Pilot alternative remains AI-reviewed research-only and Unverified. No linguistic dimension is promoted by structural matching or learner confirmation.
- The single skipped test is the optional GiNZA model integration test; no other full-repository test was skipped. Run #353 reverified the code after the Run #353 acceptance checkpoint.

### Explicitly not authorized by 3B closure
- ECP-MC-3C UI, new player-facing features, or production integration.
- Changes to `app.py`, `gameplay_test_app.py`, `prototype_app.py`, Gameplay Test Lab, Sentence Engine, Dictionary Engine, Player Data or other protected systems.
- External corpus acquisition/import, source/license approval, official JLPT claims, route accuracy claims, linguistic approval, merge or deployment.

**Next milestone:** ECP-MC-3C requires a separate authorization and its own allowlist/acceptance gate. 3B closure does not automatically authorize it.


## 22. ECP-MC-3C closure and ECP-MC-3D next-foundation authorization — 2026-12-02

### 3C closure
ECP-MC-3C is now implemented and CI-verified for isolated Research-only use under its exact allowlist. See [3C UI Authorization Package and implementation report](ecp-mc-3c-ui-authorization-package-2026-12-02.md). This does not alter 3A/3B APIs or authorize production integration.

### 3D next milestone
Following the Project Owner's instruction in chat on 2026-12-02 to continue the next foundation and approval in principle, the next staged milestone is ECP-MC-3D — Engine Interoperability Research Prototype. The exact scope, allowlist, acceptance matrix and stop conditions are recorded in [ECP-MC-3D Interoperability Authorization Package](ecp-mc-3d-interoperability-authorization-package-2026-12-02.md).

3D is selected before 3E because it establishes the canonical exchange and adapter boundary needed for future Engine-to-Engine transfer. This is a research-only prototype using disposable in-memory adapters. It does not connect real Engines or production systems.

**3D authorization status:** OWNER_AUTHORIZED_IN_PRINCIPLE — EXACT ALLOWLIST DEFINED.  
**3D implementation status:** NOT STARTED at the time this record was added.  
**3D acceptance status:** NOT EVALUATED.

The 3D package is the controlling allowlist. All older generic statements that 3D requires a separate staged decision are superseded only to the extent of this exact 3D package. No other milestone is implicitly authorized.

### Boundaries retained
- 3A/3B Core APIs and all existing 3C files are read-only dependencies.
- No protected application/gameplay, Sentence Engine, Dictionary Engine, Player Data or Scenario v1 changes.
- No external corpus or ECP-1 bypass; no Jitendex or `jitendex.db`.
- No persistence, real network adapters, production connections, merge or deploy.
- ECP-MC-3E remains separately gated by evidence lineage, source eligibility and review requirements.
