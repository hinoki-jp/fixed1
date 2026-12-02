# ECP-MC-1 / MC-2A–2D — Contract Readiness Review

**วันที่:** 2026-12-02  
**สถานะ:** AI TECHNICAL CONSISTENCY REVIEW COMPLETED — PROJECT OWNER APPROVED MC DESIGN BASELINE WITH CONDITIONS (2026-12-02)  
**Scope:** MC-1 Test Contract, MC-2A Context and Continuity, MC-2B Engine Interoperability, MC-2C Dialogue-to-Article Transformation, MC-2D Composition Core and Workspace, Cross-Contract Review, Pilot Fixture v0.1  
**Implementation:** Not started / not authorized

---

## 1. Executive result

การตรวจเอกสารรอบนี้ยืนยันว่าโครงสร้าง Test Contract และการแยกความรับผิดชอบของ MC-1 / MC-2A / MC-2B / MC-2C / MC-2D มีความสอดคล้องกันในระดับเอกสาร และมี test coverage สำหรับ MC-01–MC-52 ครบทุกหมายเลข

ผลนี้หมายถึง **เอกสารพร้อมเข้าสู่ Project Owner design review** ไม่ได้หมายถึงได้รับอนุมัติให้ implement และไม่ได้พิสูจน์ว่าการออกแบบผ่านการทดสอบ runtime แล้ว

## 2. Test ID coverage audit

ตรวจเอกสารทั้ง 5 ฉบับร่วมกัน:
- `multi-sentence-composition-test-contract.md`
- `multi-sentence-context-continuity-contract.md`
- `engine-interoperability-contract.md`
- `dialogue-to-article-transformation-contract.md`
- `composition-core-workspace-contract.md`

ผลตรวจ:
- พบ Test IDs ครบ 52 หมายเลข ตั้งแต่ MC-01 ถึง MC-52
- ไม่พบหมายเลขที่หายไปในช่วง MC-01–MC-52
- การกล่าวถึง ID ซ้ำในเอกสารหลักและเอกสาร companion เป็น cross-reference/summary ไม่ใช่การจัดสรร Test ID ซ้ำให้คนละพฤติกรรม
- MC-51/MC-52 ถูกเพิ่มเป็น cross-contract segment provenance tests และมีการระบุไว้ใน MC-1 Test Contract

### 2.1 Allocation map

| Contract | Test IDs | ความรับผิดชอบ |
|---|---|---|
| MC-1 base | MC-01–MC-18 | Character construction, punctuation, mode parity, dialogue sequence, incomplete/unknown answers, revision |
| MC-2A | MC-19–MC-25 | Context Item, Participant Knowledge, snapshots/deltas, dependencies, staleness, Dialogue Thread/Bridge |
| MC-2B | MC-29–MC-34 | Adapter capabilities, lifecycle, identity mapping, exchange package, conflict/loss handling |
| MC-2C | MC-26–MC-28, MC-35–MC-40 | Evidence/Claim traceability, synthesis, inference, contradictions, revisions, article exchange |
| MC-2D | MC-41–MC-50 | Token identity, inventory, workspace operations, grouping, mode switching, state transitions |
| Cross-contract | MC-51–MC-52 | Segment reconstruction and Status Event source attribution |

การจัดหมายเลขตามพฤติกรรมมากกว่าลำดับ implementation เป็นสิ่งที่อธิบายไว้แล้วใน Test Contract และไม่พบ conflict จากการจัดกลุ่มนี้

## 3. Contract boundary review

### 3.1 MC-1 — Base Composition and Dialogue Contract

**ผล:** ขอบเขตหลักชัดเจนและแยก Character source inventory, Turn construction และ Dialogue Session ออกจากกัน

จุดแข็ง:
- Character Token instance ใช้ identity แยกจาก grapheme value
- duplicate graphemes ต้องคงจำนวนและ instance IDs
- punctuation เป็น element แยก
- Word-first และ Sentence-first ใช้ normalized output contract เดียวกัน
- incomplete / non-matching / unreviewed construction ไม่ถูกตัดสินเป็น Wrong โดยอัตโนมัติ
- four evaluation dimensions แยกจาก continuity observations
- Candidate Pattern ไม่ใช่ exhaustive grammar

ข้อควรระวัง:
- MC-1 ยังผูกการใช้ Fixture เป็น approval benchmark กับ human linguistic/context review
- MC-51/52 ตรวจ structural provenance ไม่ได้อนุมัติความถูกต้องของ Segment boundaries

### 3.2 MC-2A — Context and Continuity

**ผล:** แยก Transcript, Dialogue State และ Participant Knowledge ได้ถูกต้อง

จุดแข็ง:
- Context Item, Context Status Event, Snapshot และ Delta มีหน้าที่แยกกัน
- actor/scope/evidence อยู่ใน status transition
- delivery ไม่เท่ากับ acknowledgement, knowledge หรือ belief
- Context Bridge เลือก item/recipient ได้ ไม่ทำให้ทุกคนใน Dialogue ปลายทางรับรู้โดยอัตโนมัติ
- dependency-intersection invalidation สอดคล้องกับ RG-04
- uncertain impact มี conservative fallback

ข้อควรระวัง:
- ต้องทดสอบว่าการสร้าง Snapshot ซ้ำจาก event history และ policy version ให้ผล deterministic จริง
- ต้องทดสอบ actor/scope ที่มีหลาย participant และ event ที่เปลี่ยน status หลายขั้น ไม่ใช่เฉพาะ 3 Pilot Dialogues
- ห้ามให้การสื่อสารไปยัง recipient ยกระดับเป็น `KNOWN_BY` หรือ `BELIEVED_BY` โดยไม่มีหลักฐาน

### 3.3 MC-2B — Engine Interoperability and Exchange

**ผล:** ครอบคลุม Adapter Manifest, capability negotiation, lifecycle และ non-destructive exchange semantics

จุดแข็ง:
- Canonical Entity identity แยกจาก adapter-local IDs
- scoped Character Token instance identity ไม่ถูกบังคับให้เป็น global identity
- Import/Export มี validate-only, conflict handling, idempotency, rollback และ loss reporting
- ห้าม import เพื่อข้าม license/review workflow
- ห้าม auto-promote review status

ข้อควรระวัง:
- ต้องกำหนด deterministic rules สำหรับการชนกันของ canonical IDs, local IDs และ stale mapping
- Replace/Reconnect ต้องพิสูจน์ว่า disconnect/replace ล้มเหลวกลางทางแล้วไม่ทำให้ mapping เดิมสูญหาย
- dependency closure ต้องระบุว่าหาก export บาง entity ไม่ได้ ระบบต้องรายงาน missing references อย่างไร
- test round-trip ต้องครอบคลุม extensions/unknown fields และ version migration ไม่ใช่เฉพาะ happy path

### 3.4 MC-2C — Dialogue-to-Article Transformation

**ผล:** แยก Editorial Brief, Evidence, Claim, Article Structure และ Transformation Record ได้เหมาะสม

จุดแข็ง:
- factual claims ต้อง trace ไป source revision
- context-dependent claims ต้อง trace ไป Context Item/Event/Snapshot/Bridge และ Participant Knowledge ตามที่ใช้จริง
- DIRECT/PARAPHRASE/SYNTHESIS/INFERENCE/EDITORIAL_CONNECTIVE แยกกัน
- contradictions และ unsupported claims ไม่ถูกซ่อน
- proposal/unresolved ไม่ถูกเขียนเป็น confirmed
- source revision ทำให้ derived content ที่พึ่งพา stale แบบเลือกเฉพาะ dependency descendants

ข้อควรระวัง:
- ต้องกำหนดการแสดง uncertainty ของ Claim เมื่อ Evidence หลายรายการสนับสนุนไม่เท่ากัน
- ต้องมี policy สำหรับการแปล/ย่อ/ปรับระดับภาษาโดยไม่เปลี่ยน proposition
- Article Draft จาก NEEDS_REVIEW source ต้องคงสถานะ research-only และห้ามถูกส่งออกเป็น approved learning material
- MC-2C ควรเริ่มหลัง Context lineage และ source eligibility มีหลักฐานเพียงพอ ไม่ควรเป็น milestone แรก

### 3.5 MC-2D — Composition Core and Workspace

**ผล:** ขอบเขตของ Token Instance, workspace locations, grouping, punctuation, state lifecycle และ mode parity ชัดเจน

จุดแข็ง:
- Character Token เป็น instance ไม่ใช่ string value
- Word/Phrase Group เป็น grouping ชั่วคราว ไม่ใช่การสร้าง source token ใหม่
- Word-first/Sentence-first ใช้ inventory เดียวกัน
- mode switching ต้องรักษา identity/multiplicity/order/punctuation
- Workspace, Construction, Submission, Evaluation, Context และ Staleness เป็น state domains แยกกัน
- learner confirmation แยกจาก language/context approval
- error/recovery semantics เป็นส่วนหนึ่งของ contract

ข้อควรระวัง:
- ต้องกำหนด behavior เมื่อ token ถูกอ้างโดย Group ที่กำลังถูก ungroup/reorder พร้อมกัน
- ต้องป้องกัน token instance อยู่ใน active location มากกว่าหนึ่งแห่ง
- ต้องกำหนด deterministic ordering เมื่อ punctuation ถูกย้ายหรือมี punctuation alternatives
- EGC segmentation library/version ยังไม่ถูกเลือก; ต้องผ่าน official Unicode conformance test และ Japanese golden tests

## 4. Cross-contract invariants

การตรวจเทียบกับ Cross-Contract Consistency Review พบว่าแกนหลักต่อไปนี้สอดคล้องกันในเอกสาร:
1. Transcript, Dialogue State และ Participant Knowledge ไม่ถูกรวมเป็น field เดียว
2. Context Bridge ไม่ใช่หลักฐานว่าทุก participant รู้หรือเชื่อข้อมูล
3. Canonical Entity ID และ session-scoped instance ID เป็น identity คนละชนิด
4. equal graphemes ยังคงเป็นหลาย Token Instances
5. Word-first และ Sentence-first ใช้ output contract เดียวกัน
6. `LEARNER_CONFIRMED` ไม่ใช่ Context Item `CONFIRMED`
7. Status Event เก็บ actor/scope/evidence และ Segment provenance
8. Article claim ที่พึ่ง context ต้องเก็บ context lineage
9. revision invalidation ใช้ dependency intersection และไม่ stale unrelated descendants
10. import/export ไม่เปลี่ยน review/approval status
11. MC-51/52 ตรวจ segment reconstruction และ source attribution

ไม่พบ cross-contract contradiction ใหม่ที่ทำให้ต้องแก้ technical contract เพิ่มในรอบนี้ อย่างไรก็ตาม การตรวจเอกสารไม่แทน implementation test หรือ Project Owner approval

## 5. Outstanding design / fixture decisions

รายการต่อไปนี้ยังเปิดอยู่และต้องไม่ถูกกลบด้วยผล technical consistency review:

| ID | Open item | Required action |
|---|---|---|
| F-01 | D01 objective บอกว่า agree on time แต่ไม่มี Turn ยืนยันเวลา | แก้ objective หรือเพิ่ม confirmation Turn |
| F-02 | D02 direction ไม่มี spatial evidence ว่าสถานีอยู่ตรงไป | เพิ่ม initial spatial fact/landmark หรือปรับ direction |
| F-03 | D03 Sunday availability เป็น implied alternative | บันทึก pragmatic inference แยกจาก explicit proposal |
| F-04 | Register ของ `では／じゃあ` และรูปอื่น | เพิ่ม register metadata ต่อ Pattern |
| F-05 | “N5-compatible” ยังไม่มี internal level rubric | กำหนด vocabulary/grammar/pragmatics/reading-load rubric |
| F-06 | punctuation convention | กำหนด comma/ellipsis/full-stop style |
| F-07 | willingness / acceptance / commitment / confirmation | แยก semantics และ transition evidence |
| RG-02 | Human linguistic/context review | ยังคง PENDING; AI review ไม่แทน Human Review |
| RG-03 | Character Token Blueprint | BLOCKED จนกว่า pattern/segment gate จะผ่าน |
| MC-1 / MC-2A/B/C/D | Explicit design approval | Project Owner ต้อง review/approve ขอบเขตและ acceptance criteria |
| ECP-1 | Source/license gate | ปิด research/license conditions ก่อน external corpus acquisition/import |

## 6. Recommended approval sequence

1. Project Owner review AI Pilot Language Review และตัดสิน F-01/F-02 ก่อน
2. ตัดสินว่าจะคง RG-02 เป็น Human Review required หรืออนุมัติ policy ใหม่สำหรับ AI-only research; หากเปลี่ยน policy ต้องสร้าง status ใหม่ที่ไม่แอบอ้าง Human Approval
3. Review/approve MC-1 และ MC-2A/B/C/D เป็นชุด พร้อมบันทึก scope/conditions
4. หลัง pattern/segment gate ผ่าน จึงสร้างและตรวจ Character Token Blueprint ตาม RG-03
5. ปิด ECP-1 source/license gate ก่อนการนำข้อมูลภายนอกเข้าระบบ
6. ใช้ ECP-MC-3 draft plan ที่แยก Core, Context, UI, Interoperability และ Article Transformation
7. ขอ explicit authorization ก่อนเริ่ม ECP-MC-3A code

## 7. Final status

- **AI technical consistency review:** COMPLETED
- **MC-01–MC-52 coverage audit:** COMPLETED — all IDs present
- **Cross-contract consistency:** prior documented findings resolved; no new blocking contradiction found in this pass
- **Pilot AI linguistic/context review:** COMPLETED as research aid
- **Human review RG-02:** PENDING
- **Character Token Blueprint RG-03:** BLOCKED
- **MC-1 / MC-2A/B/C/D design approval:** APPROVED WITH CONDITIONS — 2026-12-02
- **ECP-1 source/license gate:** OPEN
- **ECP-MC-3 implementation:** NOT AUTHORIZED

**หลักสำคัญ:** Technical contract readiness, linguistic approval, source/license clearance และ implementation authorization เป็นคนละ gate การผ่าน gate หนึ่งไม่ทำให้ gate อื่นผ่านตาม


## 8. Project Owner decision update — 2026-12-02

The earlier readiness conclusion that MC design approval was pending has been superseded. The Project Owner has now approved MC-1 and MC-2A/B/C/D as a conditional design baseline and approved Character Token Blueprint v0.1 for research-only use. This update does not change the technical review scope or imply runtime validation, human linguistic review, ECP-1 clearance, or implementation authorization.


## 9. Superseding Readiness Result — O-01–O-15 Closed for Design — 2026-12-02

**Current design readiness:** O-01–O-15 are CLOSED_FOR_DESIGN. Their normative decisions, test intent, failure/recovery rules and remaining acceptance gates are recorded in [O-01–O-15 Design Closure Decision Register](ecp-mc-o01-o15-closure-decision-register-2026-12-02.md).

This supersedes the earlier readiness conclusion that these O-items were open design questions. It does not supersede any runtime, source/license, human-review or implementation gate.

**Ready:** prepare a separately authorized ECP-MC-3 implementation/verification decision package using the closed design baseline.

**Not yet accepted / still blocked:** O-01–O-10 runtime tests; Unicode library selection and official conformance; task-specific role assignments; D02 route factual accuracy; human punctuation editorial approval before scoring; official JLPT claim; ECP-1 external source/license clearance; and explicit implementation authorization.

No code, UI, runtime, importer/exporter, Article Engine, external corpus acquisition, protected game-system changes, merge or deploy is authorized by this readiness update.

## 10. Superseding Unicode EGC readiness update — 2026-12-02

The ECP-MC-3A-S0 technical spike has since closed as `CLOSED_WITH_NO_GO — NOT ACCEPTED FOR ECP-MC-3A`. This supersedes any earlier wording that merely described Unicode conformance as pending without recording the observed failures.\n\nA follow-up isolated installation attempt for `regex==2026.11.30` was blocked by DNS/network resolution failure before installation. No candidate was installed and no full conformance run occurred; this is an environment limitation, not a package verdict.

- Normative design target remains Unicode 18.0.0 / UAX #29 Revision 49.
- Local `regex 2026.5.9` failed all 10 known GB9c probes and is rejected for this target.
- `regex 2026.11.30` remains a candidate for isolated full verification only; its full 853-case Python run has not been performed.
- No segmentation library is selected; no dependency is approved.
- The hardened harness validates test-data version header and expected case count and records SHA-256/byte count before running. Its focused tests do not establish candidate conformance.
- ECP-MC-3A remains blocked pending S0V1 full 853/853 evidence, a separate library decision, and explicit implementation authorization.

See [S0 Technical Spike Report](ecp-mc-3a-s0-unicode-egc-spike-report.md), [S0 Follow-up Verification Plan](ecp-mc-3a-s0-follow-up-verification-plan-2026-12-02.md), and the [ECP-MC-3 implementation plan](ecp-mc-3-implementation-plan-draft.md).
