# ECP-MC-3 — Implementation Authorization Package

**วันที่:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**สถานะ:** UPDATED_AFTER_S0_NO_GO — FOLLOW-UP VERIFICATION DECISION REQUIRED — **NOT AN IMPLEMENTATION AUTHORIZATION**  
**ฐานการออกแบบ:** MC-1, MC-2A, MC-2B, MC-2C, MC-2D, RG-01–RG-10 และ O-01–O-15 Closure Decision Register  
**ขอบเขตเอกสารนี้:** กำหนด milestone, authorization boundary, file allowlist, test gates, stop conditions และหลักฐานที่ต้องส่งมอบก่อนเริ่ม ECP-MC-3

---

## 1. คำตัดสินที่เสนอให้เจ้าของโครงการ

เสนอให้ดำเนินการแบบ staged authorization ไม่อนุมัติ ECP-MC-3 ทั้งชุดในครั้งเดียว

**สถานะล่าสุด:** ECP-MC-3A-S0 ได้ปิดแล้วด้วย `CLOSED_WITH_NO_GO` เมื่อ 2026-12-02 จึงไม่ใช่ milestone ที่กำลังรออนุมัติหรือควรเริ่มซ้ำ

เหตุผล:
1. MC-3A Composition Core พึ่งพา Character Token ที่ต้องเป็น Unicode Extended Grapheme Cluster (EGC) ตาม RG-07
2. โครงการกำหนด Unicode 18.0.0 / UAX #29 Revision 49 เป็น design target แล้ว แต่ยังไม่ได้เลือก library และยังไม่มีผล official GraphemeBreakTest conformance
3. หากเลือก segmentation implementation โดยไม่มีหลักฐาน อาจทำให้ Token identity, reconstruction และ mode-switch invariants ผิดตั้งแต่ฐาน
4. Spike นี้สามารถทำใน isolated research area โดยยังไม่สร้าง runtime token bank และไม่แตะระบบเกมเดิม

หลัง S0 ผ่าน ให้ส่งผลการเปรียบเทียบ library, Unicode data version, conformance results, dependency impact และข้อเสนอการเลือก implementation กลับมาให้ Project Owner พิจารณาอนุมัติ MC-3A แยกต่างหาก

**ไม่ขออนุมัติในเอกสารนี้:** MC-3A implementation, MC-3B, MC-3C UI, MC-3D Interoperability, MC-3E Article Transformation, external corpus acquisition/import, merge หรือ deploy

---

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
| EGC runtime conformance | NOT RUN | ยังห้ามกล่าวอ้าง Unicode 18 conformance |
| ECP-MC-3 implementation | NOT AUTHORIZED | ต้องมีการอนุมัติ milestone ที่ระบุชัดก่อนแก้ source code |

คำว่า “อนุมัติ” ในเอกสารนี้ต้องระบุ milestone และขอบเขตไฟล์อย่างชัดเจน การอนุมัติ milestone หนึ่งไม่ครอบคลุม milestone ถัดไปโดยปริยาย

---

## 3. Milestone map และ dependency

```
Design Baseline (MC-1 / MC-2A-D / RG / O-01..O-15)
                         |
                         v
              MC-3A-S0 Unicode Spike
                         |
             Owner reviews spike evidence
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

| Milestone | วัตถุประสงค์ | สถานะการขออนุมัติ |
|---|---|---|
| 3A-S0 | Unicode EGC technical spike | **CLOSED_WITH_NO_GO — 2026-12-02** |\n| 3A-S0V1 | รัน `regex==2026.11.30` กับ official Unicode 18.0.0 GraphemeBreakTest ครบ 853 cases ใน disposable environment | **PROPOSED — separate verification authorization required** |
| 3A | Deterministic Character Composition Core | **BLOCKED** จนกว่า S0V1 ผ่าน 853/853, owner ตัดสิน library และอนุมัติ 3A แยกต่างหาก |
| 3B | Dialogue Session + Context Core แบบ transient | ขออนุมัติใหม่หลัง 3A acceptance |
| 3C | Isolated Streamlit Research UI | ขออนุมัติใหม่หลัง 3B acceptance |
| 3D | Engine Interoperability / Exchange Prototype | separate authorization; ไม่รวมใน 3C |
| 3E | Dialogue-to-Article Research Prototype | separate authorization; ต้องผ่าน evidence/review/source gates |

---

## 4. ECP-MC-3A-S0 — Historical record (CLOSED_WITH_NO_GO)\n\nS0 was executed and closed on 2026-12-02. Its evidence and limitations are recorded in [S0 Technical Spike Report](ecp-mc-3a-s0-unicode-egc-spike-report.md). The original S0 allowlist and acceptance criteria below are historical; they do not authorize a rerun or implementation.

### 4.1 เป้าหมาย

เลือกแนวทาง segmentation ที่ตรวจสอบได้ตาม Unicode 18.0.0 / UAX #29 Revision 49 โดยยังไม่สร้าง Composition Core, ไม่เปลี่ยน global dependencies และไม่ทำ tokenization ของ Pilot เพื่อใช้เป็น learner-facing content

### 4.2 งานที่อนุญาตเมื่อได้รับอนุมัติ S0

1. ตรวจสอบ candidate Python libraries ที่เกี่ยวข้องและระบุ Unicode data version ที่รองรับจริง
2. จัดทำ isolated spike script/test harness ใน research package ที่ระบุไว้
3. ทดสอบกับ official Unicode 18.0.0 GraphemeBreakTest data และ Japanese-focused golden cases
4. บันทึกผล pass/fail, unsupported cases, version, dependency footprint และ reproducibility
5. เปรียบเทียบ candidate โดยใช้หลักฐาน ไม่เลือกจากความสะดวกหรือจากการแบ่ง kana/kanji ทั่วไปเท่านั้น
6. เสนอ library หรือเสนอให้เขียน adapter/implementation strategy หากไม่มี candidate ผ่านเกณฑ์

### 4.3 ขอบเขตไฟล์ที่เสนอสำหรับ S0

อนุญาตให้สร้างได้เฉพาะเมื่อ Project Owner อนุมัติ S0:

```
research_apps/
  ecp_mc_spikes/
    unicode_egc_spike.py

tests/
  research/
    ecp_mc/
      test_unicode_egc_spike.py

docs/
  research/
    ecp-mc-3a-s0-unicode-egc-spike-report.md
```

ไฟล์ Unicode conformance data หากต้องเก็บใน repository ต้องระบุ URL, version, checksum, license/usage terms และเหตุผลที่ต้อง version-control ก่อนเพิ่มไฟล์ หากไม่จำเป็น ให้ใช้ test fixture ที่จัดการแยกจาก source package และบันทึกวิธี reproducible acquisition แทน

### 4.4 S0 Acceptance Gate

S0 ผ่านได้เมื่อมีหลักฐานครบทุกข้อ:
- [ ] ระบุ Unicode version ของแต่ละ candidate ได้จากเอกสาร/metadata หรือ source ที่ตรวจสอบได้
- [ ] ระบุความสัมพันธ์กับ UAX #29 Revision 49 / Unicode 18.0.0 อย่างชัดเจน
- [ ] รัน official GraphemeBreakTest 18.0.0 ได้ครบตามวิธีที่บันทึกไว้ หรือระบุอย่างตรงไปตรงมาว่าไม่สามารถรันครบและเหตุผล
- [ ] Japanese golden tests ครอบคลุม Hiragana, Katakana, Kanji, small kana, prolonged sound mark, combining dakuten/handakuten, half-width kana, duplicate graphemes และ malformed/edge inputs
- [ ] ไม่ normalize หรือ rewrite source text โดยเงียบ
- [ ] punctuation ยังคงแยกจาก Character Token
- [ ] รายงาน test count, pass, fail, skipped, Unicode data version และ exact command
- [ ] ไม่มีการแก้ `requirements.txt` หรือ global dependency set
- [ ] ไม่มีการสร้าง runtime/player-facing token bank
- [ ] มีข้อเสนอ implementation ที่ระบุ trade-offs และข้อจำกัด

**S0 ไม่ผ่าน** หาก candidate อ้าง Unicode version ไม่ได้, official conformance มี failure ที่อธิบาย/จัดการไม่ได้, source text ถูก normalize โดยไม่ตั้งใจ หรือมี dependency/scope impact ที่ไม่ได้รับอนุมัติ

---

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
- [ ] Turn = one communicative contribution by one Speaker; multiple Segments ต้อง explicit
- [ ] Transcript, Dialogue State และ Participant Knowledge แยกจากกัน
- [ ] Snapshot deterministic และ versioned
- [ ] event order และ explicit policy inputs มีผลที่ reproducible
- [ ] recipient delivery ไม่ได้แปลว่า recipient belief/acceptance
- [ ] willingness, proposal, acceptance, answer, confirmation และ commitment ไม่ถูกรวมเป็นสถานะเดียว
- [ ] learner confirmation ไม่ได้อนุมัติ linguistic correctness หรือ context facts
- [ ] dependency-intersection invalidation กระทบเฉพาะ downstream ที่เกี่ยวข้อง
- [ ] uncertain impact -> STALE_REVIEW_REQUIRED
- [ ] prior revisions ยังคงตรวจสอบย้อนกลับได้
- [ ] unknown evaluation dimensions คง UNVERIFIED
- [ ] session เป็น in-memory/transient; ไม่มี Player Data, login, persistent score หรือ long-term storage
- [ ] integration tests ใช้โมดูลจริงและแสดง provenance ครบ

---

## 7. ECP-MC-3C — Isolated Research UI (separate authorization)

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

**คำขออนุมัติที่แนะนำในขณะนี้:**

อนุมัติ ECP-MC-3A-S0 เท่านั้น โดยมีขอบเขต:
- สร้าง/แก้เฉพาะไฟล์ S0 allowlist ใน Section 4.3 และเอกสารรายงานใน `docs/research/`
- ทดสอบ candidate EGC libraries กับ Unicode 18.0.0 / UAX #29 Revision 49 และ Japanese golden cases
- ไม่แก้ global requirements/dependencies
- ไม่สร้าง Composition Core หรือ runtime token bank
- ไม่ใช้ Pilot Blueprint เป็น approved learner content
- ไม่แตะ protected game systems
- ไม่ใช้ external corpus
- ไม่ merge/deploy
- เมื่อ S0 เสร็จ ต้องส่งผลกลับมาให้อนุมัติ 3A แยกต่างหาก

การอนุมัติ 3A-S0 ไม่ถือเป็นการอนุมัติ 3A, 3B, 3C, 3D หรือ 3E

### Owner decision record

- [ ] APPROVE ECP-MC-3A-S0 as scoped above
- [ ] REQUEST CHANGES to the S0 scope
- [ ] DEFER

**Owner decision / notes:** _รอ Project Owner ระบุ_

---

## 14. Final readiness statement

ECP-MC-3 มี design baseline เพียงพอสำหรับเริ่ม technical spike แบบจำกัดขอบเขต แต่ยังไม่มี implementation authorization ในขณะจัดทำเอกสารนี้

การเดินหน้าที่ปลอดภัยที่สุดคือพิสูจน์ Unicode EGC foundation ก่อน จากนั้นจึงพิจารณาอนุมัติ Composition Core และ Dialogue/Context Core ทีละ milestone ตาม acceptance evidence จริง

**สถานะสุดท้าย: PACKAGE PREPARED — WAITING FOR EXPLICIT MILESTONE AUTHORIZATION.**
\n\n## 10. Superseding EGC gate status — 2026-12-02\n\n- S0: `CLOSED_WITH_NO_GO`; no EGC library selected.\n- `regex 2026.5.9`: rejected for Unicode 18.0.0 based on 10/10 known GB9c probe failures.\n- `regex 2026.11.30`: promising candidate only; exact package was not installed or run against the official 853-case suite in the prior spike.\n- S0 harness was hardened after closure to verify the GraphemeBreakTest header, expected 853-case count, raw-byte SHA-256 and byte count before conformance execution. Its focused harness suite now contains 13 tests; this verifies harness behavior only and does not reopen or pass S0.\n- Next candidate step is S0V1, an isolated verification-only task. It requires a disposable environment, exact package pin, test-data provenance/hash, runtime version record and 853/853 result. Any failure blocks candidate acceptance.\n- A passing S0V1 result only supports a separate Project Owner library decision; it does not authorize ECP-MC-3A.\n- ECP-MC-3A implementation, all later milestones, global dependency changes, UI/runtime, external corpus, protected game changes, merge and deploy remain unauthorized.\n