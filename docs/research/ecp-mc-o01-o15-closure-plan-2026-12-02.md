# ECP-MC — O-01–O-15 Closure Plan

**วันที่:** 2026-12-02  
**สถานะ:** RESEARCH / DOCUMENTATION ONLY — PROPOSED PLAN; NO IMPLEMENTATION AUTHORIZATION  
**การอนุมัติ:** Project Owner อนุมัติให้จัดทำ Closure Plan เมื่อ 2026-12-02  
**Repository / Branch:** hinoki-jp/fixed1 / study/japanese-example-corpus-pipeline  
**Baseline:** MC-1 และ MC-2A/B/C/D = APPROVED WITH CONDITIONS; O-01–O-15 ยังคง OPEN

---

## 1. วัตถุประสงค์และหลักการ

เอกสารนี้แปลงรายการ O-01–O-15 ใน MC Design Approval Package ให้เป็นแผนปิดประเด็นที่ตรวจสอบได้ โดยแต่ละรายการระบุ:

1. ข้อกำหนดและขอบเขตปัญหา
2. ผู้รับผิดชอบการตัดสินใจและผู้รับผิดชอบการออกแบบทางเทคนิค
3. แนวทางแก้ไขที่เสนอ (ยังไม่ใช่ policy ที่อนุมัติ)
4. Test cases และ failure cases
5. Acceptance evidence
6. Failure / recovery behavior
7. Milestone gate ที่ต้องปิดก่อน

**ข้อห้ามในการตีความ:** การมีข้อเสนอในเอกสารนี้ไม่ได้ทำให้ O-item เปลี่ยนเป็น CLOSED และไม่ได้อนุมัติให้เขียนโค้ด การปิด design item ไม่ใช่ runtime acceptance และไม่ใช่ implementation authorization

### 1.1 สถานะการปิด

| สถานะ | ความหมาย |
|---|---|
| OPEN | ยังไม่มีข้อสรุปหรือหลักฐานเพียงพอ |
| PROPOSED_RESOLUTION | มีแนวทางเสนอ แต่ยังไม่ใช่ policy ที่อนุมัติ |
| OWNER_DECISION_REQUIRED | ต้องมี Project Owner decision ก่อน |
| SPEC_READY | ข้อกำหนดและ test design ครบ แต่ยังไม่ผ่าน runtime tests |
| EVIDENCE_PENDING | มีข้อกำหนดแล้ว แต่ยังขาดหลักฐานทดสอบ |
| CLOSED_FOR_DESIGN | มี decision (เมื่อจำเป็น), normative specification, tests และ recovery semantics ครบ |
| CLOSED_FOR_ACCEPTANCE | ผลทดสอบและ evidence ผ่าน milestone gate ที่ระบุ |

ห้ามใช้ CLOSED_FOR_DESIGN แทน CLOSED_FOR_ACCEPTANCE; AI_REVIEWED_RESEARCH_ONLY ไม่ใช่ Human Review หรือ linguistic approval

### 1.2 บทบาท

- **Project Owner:** ตัดสินใจ policy, product semantics, scope, risk tolerance และ exception ข้าม contract
- **Contract / Research Designer:** แปลง decision เป็น normative contract, invariants, state model และ test specification
- **Implementation Owner:** เมื่อได้รับอนุญาตในอนาคต จึงเลือก library/transaction/locking strategy และ implement ตาม contract
- **Test / Verification Owner:** จัดทำ fixtures, execute tests, เก็บ evidence และตรวจ recovery
- **Linguistic / Source Reviewer:** ตรวจภาษาและ source eligibility ตาม gate; AI-only review ไม่แทน Human Review

บุคคลหนึ่งอาจรับหลายบทบาทได้ แต่ต้องบันทึกบทบาทที่ทำในแต่ละ decision/evidence record ให้ชัดเจน

---

## 2. Closure Matrix

| ID | ประเด็น | Decision owner | Technical owner | ต้องปิดก่อน |
|---|---|---|---|---|
| O-01 | Context Snapshot determinism | Project Owner: determinism / policy semantics | MC-2A designer + implementer | MC-2A runtime acceptance |
| O-02 | Actor / scope / recipient semantics | Project Owner: semantic distinctions | MC-2A designer + test owner | MC-2A runtime acceptance |
| O-03 | Canonical ID / local ID collision และ stale mapping | Project Owner: identity / conflict policy | MC-2B designer + implementer | MC-2B lifecycle / exchange acceptance |
| O-04 | Replace / Reconnect rollback | Project Owner: recovery guarantee | MC-2B designer + implementer | MC-2B lifecycle acceptance |
| O-05 | Dependency closure / missing references in export | Project Owner: completeness policy | MC-2B designer + test owner | MC-2B export acceptance |
| O-06 | Unknown extensions / fields / migration | Project Owner: preserve vs reject policy | MC-2B designer + implementer | MC-2B round-trip acceptance |
| O-07 | Evidence uncertainty for Claims | Project Owner: claim status semantics | MC-2C designer + reviewer | MC-2C claim acceptance |
| O-08 | Translation / paraphrase / simplification proposition preservation | Project Owner: editorial fidelity | MC-2C designer + linguistic reviewer | MC-2C transformation acceptance |
| O-09 | Concurrent Group references during ungroup / reorder | Project Owner: workspace operation semantics | MC-2D designer + implementer | MC-2D workspace acceptance |
| O-10 | Deterministic punctuation ordering / alternatives | Project Owner: ordering / alternatives | MC-2D designer + test owner | MC-2D punctuation acceptance |
| O-11 | Unicode EGC target / library / runtime / conformance | Project Owner: target / acceptance policy | Unicode implementation owner + test owner | ก่อน production/runtime token inventory |
| O-12 | Required / Alternative / Decoy role assignment | Project Owner: role semantics / scope | Blueprint designer + reviewer | ก่อน task-specific token inventory |
| O-13 | D02 route accuracy | Project Owner: permitted fixture use | Source/context reviewer | ก่อน verified navigation learning content |
| O-14 | Japanese punctuation house style | Project Owner: style / equivalence policy | Japanese editorial reviewer + test owner | ก่อนกิจกรรมที่ให้คะแนน punctuation/style |
| O-15 | N5-compatible level label | Project Owner: public/internal claim policy | Level-rubric designer + reviewer | ก่อนกล่าวอ้าง official N5 content |

---

## 3. Detailed Closure Specifications

แนวทางในแต่ละข้อเป็น **PROPOSED_RESOLUTION** จนกว่า Project Owner จะยืนยัน decision ที่ระบุไว้

### O-01 — Context Snapshot determinism

**ปัญหา:** Event history เดียวกันและ policy version เดียวกันต้องให้ Snapshot ที่มีความหมายและผลลัพธ์เหมือนเดิม มิฉะนั้น Turn ถัดไปหรือ Article Claim อาจเปลี่ยนโดยไม่มี source revision ใหม่

**แนวทางเสนอ**
- Snapshot คำนวณจาก ordered event history, parent snapshot/revision (ถ้ามี), context policy version และ explicit parameters เท่านั้น
- Event ordering ใช้ stable sequence/order key; ห้ามพึ่ง clock หรือ iteration order ที่ไม่รับประกัน
- บันทึก policy version และ source event revision; ใช้ canonical serialization สำหรับ comparison
- Event identity ต้องกำหนด idempotency; event ซ้ำ/ขาด/unknown ห้ามถูกซ่อมเงียบ ๆ
- Late event สร้าง revision ใหม่และเข้าสู่ RG-04 dependency-intersection invalidation

**Project Owner decision:** Snapshot เป็น immutable revisioned artifact หรือ derived view; policy mismatch จะ reject หรือ replay ด้วย version เดิม; late event policy (ข้อเสนอ: immutable revision + new revision เมื่อมี late event)

**Tests:** O01-T01 replay history เดิม 2 ครั้งได้ canonical snapshot เท่ากัน; T02 causal event reorder ต้องเปลี่ยนผลหรือ reject; T03 policy version เปลี่ยนต้องได้ provenance/version ใหม่; T04 duplicate event ไม่สร้าง transition ซ้ำ; T05 missing/unknown event ให้ incomplete/error ไม่ใช่ snapshot ที่ดูสมบูรณ์; T06 late event สร้าง revision ใหม่และ stale เฉพาะ dependents

**Evidence:** event fixture, policy version, ordered event IDs, canonical payload, snapshot revisions, deterministic comparison และ malformed-history output

**Failure / recovery:** เก็บ last known valid snapshot; snapshot ใหม่ที่คำนวณไม่ผ่านห้ามแทนที่ของเดิม; dependent ที่ผลกระทบไม่ชัดใช้ STALE_REVIEW_REQUIRED

**Gate:** MC-2A runtime acceptance

### O-02 — Actor / scope / recipient semantics

**ปัญหา:** ห้ามรวมผู้สร้างข้อมูล ผู้พูด ผู้รับ ผู้ได้รับ delivery ผู้รับทราบ ผู้รู้ ผู้เชื่อ และผู้ยอมรับเป็นสถานะเดียว การส่งข้อความไม่เท่ากับ recipient รับรู้หรือเชื่อ

**แนวทางเสนอ**
- Status Event ระบุ actor, action, target item, scope, evidence, source Turn/Pattern/Segment และ resulting transition
- แยก authored/uttered, addressed-to, delivered-to, acknowledged-by, known-by, believed-by, accepted-by และ confirmed-by ตามความหมายที่ contract รองรับ
- Participant Knowledge เป็น participant-specific; ไม่ใช่ global context flag
- Delivery ไม่ promote เป็น KNOWN_BY; acknowledgement ไม่ promote เป็น BELIEVED_BY; learner confirmation ไม่ promote เป็น linguistic approval
- ทุก transition มี precondition และ evidence requirement

**Project Owner decision:** vocabulary/state transitions; delivery acknowledgement แบบใดนับเป็น evidence; scope ที่อนุญาต (participant / selected participants / dialogue / thread / external recipient)

**Tests:** O02-T01 addressed แต่ไม่มี delivery ไม่ mark delivered/known; T02 delivered แต่ไม่มี acknowledgement ไม่ mark acknowledged/known; T03 acknowledgement ไม่ imply belief/acceptance; T04 explicit belief ผูกกับ participant และ evidence นั้น; T05 หลาย recipient แยก scope; T06 missing actor/evidence reject หรือ incomplete; T07 multi-step Turn รักษาลำดับและ Segment provenance; T08 Context Bridge ส่งเฉพาะ selected items และไม่ auto-promote knowledge

**Evidence:** actor/scope transition matrix, multi-participant fixture, event log, participant snapshots และ negative assertions ว่าไม่มี unintended promotion

**Failure / recovery:** transition ที่ขาด actor/scope/evidence ไม่ apply; เก็บ event เดิมและ validation issue; ห้ามแก้เป็น global knowledge เพื่อให้ test ผ่าน

**Gate:** MC-2A runtime acceptance

### O-03 — Canonical ID / local ID collision และ stale mapping

**ปัญหา:** Canonical Entity ID และ Adapter-local ID เป็น identity คนละ namespace; collision หรือ stale mapping อาจเชื่อม entity ผิดหรือ overwrite ข้อมูล

**แนวทางเสนอ**
- ID ระบุ namespace, issuer/authority, entity type และ scope
- Mapping record ระบุ adapter identity/version, local ID, canonical ID, mapping revision/status
- ห้ามเลือก record ล่าสุดหรือ overwrite เงียบ ๆ เมื่อ collision
- Canonical ID เดียวแต่ชี้ entity fingerprint/provenance ต่างกันเป็น hard conflict
- Local ID reuse หลัง adapter reset ต้องตรวจ adapter epoch/revision; stale mapping block write

**Project Owner decision:** canonical identity authority; alias/merge policy (ข้อเสนอ: no auto-merge); local ID reuse policy

**Tests:** O03-T01 canonical collision ต่าง entity → conflict/no mutation; T02 local ID เดียวคนละ adapter namespace ไม่ใช่ collision; T03 reused local ID หลัง reset detect stale; T04 stale mapping import reject/revalidate; T05 explicit alias retains provenance; T06 retry หลัง resolution idempotent/no duplicate

**Evidence:** namespace registry, collision fixtures, before/after mappings, conflict report และ proof ว่า destination ไม่เปลี่ยนเมื่อ abort

**Failure / recovery:** abort เฉพาะ operation ที่ชน; preserve package และ mapping เดิม; resolution เป็น explicit revisioned record

**Gate:** MC-2B lifecycle / exchange acceptance

### O-04 — Replace / Reconnect rollback

**ปัญหา:** Replace/Reconnect อาจล้มเหลวระหว่าง negotiation, mapping migration หรือ activation แล้วทำให้ adapter ใหม่ใช้งานไม่ได้และ mapping เดิมสูญหาย

**แนวทางเสนอ**
- แยก prepare → validate → stage → commit → finalize
- เก็บ active adapter config และ mapping snapshot ก่อนเริ่ม
- ระหว่าง stage ห้ามทำลาย active mapping เดิม; commit เมื่อ activation ผ่าน
- Failure ก่อน commit rollback; external side effect ที่ rollback ไม่สมบูรณ์รายงาน PARTIAL/RECOVERY_REQUIRED ราย entity
- Reconnect มี operation ID และ idempotency

**Project Owner decision:** all-or-nothing guarantee หรือ explicit partial + recovery; จุดที่ adapter ใหม่ active; rollback snapshot retention

**Tests:** O04-T01 replace success; T02 fail prepare preserves old state; T03 fail during stage rolls back; T04 partial external side effect reports each affected entity; T05 reconnect retry no duplicates; T06 rollback failure preserves recovery journal and blocks destructive replace

**Evidence:** operation trace, before/after mappings, injected-failure matrix, rollback journal, idempotency output และ recovery report

**Failure / recovery:** ห้ามลบ adapter เดิมก่อน validation; recovery ไม่สมบูรณ์ให้ freeze destructive operations จน reconcile

**Gate:** MC-2B lifecycle acceptance

### O-05 — Dependency closure / missing references in export

**ปัญหา:** Export อาจรวม entity หลักแต่ละเลย required dependencies เช่น source revision, Segment, Context Event, Snapshot, Bridge หรือ provenance ทำให้ package ดูครบแต่ตีความไม่ได้

**แนวทางเสนอ**
- กำหนด dependency graph และ closure policy: required, optional, external
- Validate-only คำนวณ closure ก่อนเขียน package
- Required dependency ที่หายต้อง fail หรือเป็น explicitly partial ตาม policy; ห้าม silently omit
- Missing-reference record ระบุ source ID, dependency type, reason, severity และ resolution hint
- Manifest ระบุ export scope และ completeness status

**Project Owner decision:** default required dependency missing (ข้อเสนอ: fail export); external reference ใช้ URI/pointer หรือ block; closure boundary ต่อ package type

**Tests:** O05-T01 required dependencies included; T02 required dependency excluded → fail/partial with report; T03 optional missing explicitly reported; T04 cyclic dependency terminates; T05 external dependency not falsely claimed as bundled; T06 validate-only no mutation; T07 import with missing required reference rejects/quarantines

**Evidence:** dependency graph, closure manifest, missing-reference report, validate-only no-mutation proof และ completeness status

**Failure / recovery:** retain original package scope; dangling reference ไม่ถูกลบอัตโนมัติ; partial package ห้าม promote เป็น complete export

**Gate:** MC-2B export acceptance

### O-06 — Unknown extensions / fields / version migration

**ปัญหา:** Adapter ที่ไม่รู้จัก extension/field อาจทิ้งข้อมูลใน round-trip; migration อาจเปลี่ยน semantics โดยไม่แสดง loss

**แนวทางเสนอ**
- แยก core schema version, extension namespace/version และ adapter capability version
- Unknown fields ที่ปลอดภัยควร preserve แบบ opaque พร้อม original payload/namespace/version
- หาก preserve ไม่ได้ต้อง reject หรือ explicit Loss Report; ห้าม silently drop
- Migration เป็น explicit versioned transformation มี before/after provenance และ report
- Migration ห้ามเปลี่ยน approval/review status หรือสร้าง source/license clearance

**Project Owner decision:** default unknown-field policy (ข้อเสนอ: opaque preserve เมื่อปลอดภัย มิฉะนั้น reject); extension namespace governance; compatibility/deprecation policy

**Tests:** O06-T01 unknown optional extension opaque round-trip identical; T02 unsafe unknown field rejects with reason; T03 older schema explicit migration; T04 unsupported future major version rejects before mutation; T05 extension mismatch no silent reinterpretation; T06 IDs/provenance/review status unchanged; T07 migration failure rolls back destination

**Evidence:** version matrix, opaque payload fixture, round-trip diff, migration log, Loss Report และ no-status-promotion assertion

**Failure / recovery:** reject destructive conversion; preserve original package; failed migration ห้าม partially overwrite canonical destination

**Gate:** MC-2B round-trip acceptance

### O-07 — Evidence uncertainty เมื่อหลาย Evidence สนับสนุน Claim ไม่เท่ากัน

**ปัญหา:** Evidence หลายรายการอาจมีความตรง ความน่าเชื่อถือ และสถานะต่างกัน; การรวมเป็น confidence เดียวอาจซ่อน contradiction หรือทำให้ Claim ดูมั่นใจเกินหลักฐาน

**แนวทางเสนอ**
- เก็บ Claim-to-Evidence link รายรายการ พร้อม relation type, source revision, supporting/contradicting/qualifying role และ rationale
- แยก evidence quality ออกจาก claim status; ไม่ใช้ค่าเฉลี่ยกลบหลักฐานขัดแย้ง
- Claim แสดง uncertainty เมื่อ evidence ไม่ครบ/ไม่ตรงกัน/เป็น inference/ขึ้นกับ context ที่ยังไม่ confirmed
- นิยาม SUPPORTED / QUALIFIED / CONTESTED / UNSUPPORTED และ transition criteria ก่อนใช้
- Proposal หรือ AI analysis ไม่ถูก promote เป็น confirmed fact

**Project Owner decision:** claim status vocabulary; แสดง supporting/contradicting evidence พร้อมกันอย่างไร; อนุญาต scalar confidence หรือไม่ (ข้อเสนอ: ยังไม่ใช้จนกว่าจะมี calibration evidence)

**Tests:** O07-T01 evidence strength ต่างกันแสดงแยก; T02 support + contradiction → contested/qualified ตาม policy; T03 PROPOSED ไม่เป็น confirmed; T04 stale evidence stales affected claims only; T05 inference ติดป้าย/rationale; T06 inaccessible/missing evidence ไม่แสดงเป็น supported

**Evidence:** claim/evidence graph, relation records, contradictory fixture, status rationale และ revision/staleness report

**Failure / recovery:** conflict/missing source ทำให้คง uncertainty; ห้ามเลือก source หนึ่งแล้วซ่อนอีก source

**Gate:** MC-2C claim acceptance

### O-08 — Translation / paraphrase / simplification proposition preservation

**ปัญหา:** การแปล/เรียบเรียง/ปรับระดับภาษาอาจเปลี่ยน agent, time, modality, negation, quantity, condition, certainty หรือ commitment โดยไม่ตั้งใจ

**แนวทางเสนอ**
- ทุก transformed text อ้าง source proposition(s) และ transformation type: DIRECT, PARAPHRASE, SYNTHESIS, INFERENCE หรือ EDITORIAL_CONNECTIVE
- Checklist อย่างน้อย: actor/agent, action/state, polarity, modality/commitment, time, location, quantity, condition, comparison, attribution, uncertainty และ speech-act force
- Simplification เปลี่ยนรูปภาษาได้ แต่ห้ามตัดข้อจำกัดที่เปลี่ยน truth conditions/pragmatic force
- Source ambiguity ต้องคง ambiguity หรือ annotate; ห้ามเติมความหมายเพื่อความลื่นไหล
- Human linguistic review แยกจาก factual traceability; AI review ต้องคงข้อจำกัด/status

**Project Owner decision:** mandatory proposition dimensions; ระดับการย่อที่ยอมรับ; ambiguity ที่รักษาไม่ได้ให้จัดการอย่างไร

**Tests:** O08-T01 translation preserves negation/modality/actor/time; T02 paraphrase changes register but not speech-act force; T03 simplification logs non-essential omission; T04 removes essential condition/negation/quantity → reject; T05 proposal becomes commitment/confirmation → reject; T06 ambiguity retained or marked unresolved; T07 synthesis traces every proposition component

**Evidence:** source-target alignment, proposition checklist, reviewer annotations, negative examples, transformation lineage และ level/register review

**Failure / recovery:** transformation ที่ไม่ผ่านกลับเป็น draft/review-required; ห้ามแก้ source/evidence เพื่อให้ target ดูถูกต้อง

**Gate:** MC-2C transformation acceptance

### O-09 — Token ที่ถูกอ้างโดย Group ระหว่าง ungroup / reorder พร้อมกัน

**ปัญหา:** Token instance อาจถูกอ้างจาก Group ขณะ operation อื่นย้ายหรือ ungroup ทำให้ orphan reference, duplicate active placement หรือ workspace inconsistency

**แนวทางเสนอ**
- ทุก mutation ใช้ workspace revision / optimistic concurrency precondition
- Token instance มี active location เดียว; Group เป็น temporary reference/grouping ไม่ใช่ token copy
- ungroup/reorder validate membership revision และ affected token set ก่อน commit
- stale revision reject หรือ require refresh/retry; ห้าม merge โดยเดา
- multi-step operation atomic ภายใน workspace transaction boundary

**Project Owner decision:** conflict policy (ข้อเสนอ: first valid commit wins; stale operation rejected); auto-retry เฉพาะ idempotent operation ที่ไม่เปลี่ยน intent; นิยาม active location

**Tests:** O09-T01 group/ungroup restores IDs/count/order; T02 concurrent reorder+ungroup same revision → one commits, stale one rejects; T03 move while group pending no duplicate location; T04 invalidated token reference errors; T05 partial group failure preserves prior state; T06 retry after refresh follows explicit intent; T07 duplicate grapheme instances retain distinct IDs

**Evidence:** workspace revision trace, preconditions, concurrency logs, active-location invariant check, token IDs and rollback snapshot

**Failure / recovery:** reject conflicting mutation; restore last valid revision; ห้าม discard reference หรือ clone token เพื่อแก้ conflict เงียบ ๆ

**Gate:** MC-2D workspace acceptance

### O-10 — Deterministic punctuation ordering / alternatives

**ปัญหา:** ต้องจัดลำดับ punctuation และ alternatives อย่าง deterministic โดยยังคง punctuation เป็น instance แยกและไม่เปลี่ยนต้นฉบับเงียบ ๆ

**แนวทางเสนอ**
- punctuation มี identity, source provenance และ anchor/position relation แยกจาก Character Token
- ordering ใช้ตำแหน่งสัมพันธ์กับ text/segment และ deterministic tie-breaker
- alternatives เป็น explicit candidate set พร้อม scope/selection record; ห้ามรวม alternatives ทั้งหมดใน output โดยไม่มีกฎ
- normalization เป็น transformation แยกและต้องเก็บ original form

**Project Owner decision:** canonical ordering เมื่อหลาย punctuation อยู่ anchor เดียว; alternatives mutually exclusive หรือ composable; missing/conflicting anchor reject หรือ unresolved

**Tests:** O10-T01 punctuation before/after anchor reconstructs exactly; T02 multiple punctuation same anchor deterministic; T03 alternative selection follows compatibility; T04 visually same punctuation retains distinct IDs/provenance; T05 missing/conflicting anchor explicit error; T06 serialization preserves IDs/order/provenance

**Evidence:** anchor schema, ordering table, alternative compatibility matrix, reconstruction fixtures และ round-trip comparison

**Failure / recovery:** preserve original sequence; invalid arrangement remains draft/unverified; no auto-normalization

**Gate:** MC-2D punctuation acceptance

### O-11 — Unicode EGC target / library / runtime / conformance

**ปัญหา:** RG-07 กำหนด Character Token เป็น Unicode Extended Grapheme Cluster ตาม UAX #29 แต่ Unicode 18.0.0 ยังเป็น proposed target; ยังไม่เลือก library/runtime และยังไม่รัน official GraphemeBreakTest

**แนวทางเสนอ**
- Project Owner ยืนยัน Unicode target ก่อน production/runtime inventory
- Implementation Owner ประเมิน library/runtime: version pinning, reproducibility, Japanese behavior, deployment compatibility, upgrade path
- ต้องผ่าน official GraphemeBreakTest ของ version ที่เลือกและ Japanese golden tests (combining marks, kana/voicing marks, iteration marks, prolonged sound mark, emoji/ZWJ และ mixed scripts ตาม applicability)
- บันทึก runtime, library, Unicode data version และ segmentation version
- Version change ต้องมี inventory revision/migration impact; ห้าม reinterpret token boundaries เงียบ ๆ

**Project Owner decision:** Unicode target (18.0.0 ยังไม่อนุมัติ); เกณฑ์เมื่อ runtime ไม่ expose Unicode data version; backward compatibility/re-segmentation policy

**Tests:** O11-T01 official GraphemeBreakTest passes; T02 Japanese golden corpus passes; T03 pinned environment gives identical segmentation; T04 version mismatch follows declared block/warn policy; T05 upgrade diff identifies changed boundaries; T06 duplicate graphemes retain distinct Token IDs; T07 punctuation remains separate

**Evidence:** version decision, library evaluation, pinned manifest, official test report, Japanese golden report, reproducibility record และ upgrade diff

**Failure / recovery:** conformance failure blocks production/runtime token inventory; research-only fixture may remain usable only with limitations stated. This does not retroactively revoke research-only Blueprint approval.

**Gate:** ก่อน production/runtime token inventory

### O-12 — Required / Alternative / Decoy source-role assignment

**ปัญหา:** Blueprint v0.1 ยัง unassigned; role ไม่สามารถอนุมานจาก grapheme, Candidate Pattern membership หรือ linguistic review เพียงอย่างเดียว

**แนวทางเสนอ**
- Role assignment เป็น task/pattern/turn-scoped ไม่ใช่ global grapheme property
- Assignment ระบุ token instance/source span, role, scope, rationale, reviewer, revision และ status
- Required = จำเป็นต่อ target construction ใน task นั้น; Alternative = accepted route ภายใต้เงื่อนไข; Decoy = distractor ใน task นั้น ไม่ได้แปลว่า token/word นั้นผิดไวยากรณ์ทั่วไป
- แยก role จาก Grammar/Naturalness/Context/Meaning และ Human/AI review status
- Evidence ไม่พอให้คง UNASSIGNED

**Project Owner decision:** role semantics/cardinality; evidence สำหรับ Alternative; Decoy scope และ guardrail ไม่ให้กลายเป็น global grammar verdict

**Tests:** O12-T01 same item different task roles remain scoped; T02 Candidate Pattern membership alone does not assign role; T03 Decoy in one task creates no global grammar verdict; T04 Alternative without approved evidence remains unassigned/proposed; T05 source revision stales affected assignments only; T06 duplicate Token Instances retain traceable assignment/unassigned state

**Evidence:** role ontology, task-scoped assignment table, rationale/reviewer records, positive/negative fixtures และ stale-dependency report

**Failure / recovery:** ambiguous role remains UNASSIGNED; ห้าม derive Decoy จาก “not in target answer”; preserve prior revision

**Gate:** ก่อน task-specific token inventory

### O-13 — D02 route accuracy

**ปัญหา:** D02 มีการให้ทิศทาง แต่ไม่มี spatial evidence เพียงพอเพื่อยืนยัน route accuracy; ใช้ทดสอบ dialogue response behavior ได้ แต่ไม่ใช่ verified route-learning content

**แนวทางเสนอ**
- คง route accuracy เป็น Unverified จนมี spatial source ที่ตรวจสอบได้ หรือปรับ objective เป็น dialogue-only response behavior
- หากเพิ่ม evidence ระบุ map/landmark/source, origin/destination, direction sequence, constraints และ source revision
- แยก linguistic correctness ของ direction sentence จาก factual route correctness
- AI review ไม่แทน geographic verification

**Project Owner decision:** คง dialogue-only หรือเพิ่ม authoritative spatial source; source criteria; เงื่อนไข learner-facing use

**Tests:** O13-T01 current D02 remains Unverified; T02 plausible language without spatial evidence does not verify route; T03 added route source links every direction claim; T04 source map changes stale dependent claims; T05 dialogue tests run without asserting real route correctness

**Evidence:** scope decision, route provenance if applicable, origin/destination/landmark mapping, route verification และ independent linguistic review

**Failure / recovery:** ไม่มี spatial evidenceให้คง Unverified และใช้เฉพาะ structural/dialogue tests; ห้ามแต่ง landmark หรือ route facts

**Gate:** ก่อน verified navigation learning content; ไม่ block unrelated composition research

### O-14 — Japanese punctuation house style

**ปัญหา:** punctuation แยกเก็บและรักษาต้นฉบับแล้ว แต่ยังไม่มี normalization/equivalence policy สำหรับกิจกรรมที่ให้คะแนน เป็นคนละประเด็นกับ O-10 ซึ่งเน้น deterministic representation/ordering ใน workspace

**แนวทางเสนอ**
- กำหนด house style ตาม content type, register และ medium; ไม่สมมติว่ากฎเดียวใช้ทุกบริบท
- เก็บ raw/original punctuation แยกจาก normalized/display form
- กำหนด equivalence class เฉพาะเมื่อมี editorial justification; ห้าม normalize 、 。 ？ ！ ellipsis หรือ Japanese/ASCII variants โดยไม่ประกาศ
- แยก punctuation correctness, style consistency และ meaning/segmentation impact
- Variation ที่ยังไม่มีกฎและไม่กระทบ meaning ให้เป็น style note/Unverified ไม่ใช่ wrong

**Project Owner decision:** Pilot/target house style; equivalent vs acceptable-but-nonpreferred vs incorrect; milestone ที่เริ่มให้คะแนน

**Tests:** O14-T01 declared equivalent variants share equivalence status; T02 meaning/segmentation-changing punctuation is distinct; T03 raw punctuation round-trips exactly; T04 Japanese/ASCII variants follow explicit mapping only; T05 uncovered cases remain Unverified/style note; T06 register/medium selects explicit policy

**Evidence:** versioned punctuation guide, equivalence matrix, examples by register/medium, scoring rubric, reviewer approval และ raw-to-display tests

**Failure / recovery:** no silent normalization; unknown cases remain unscored/Unverified

**Gate:** ก่อนกิจกรรมที่ให้คะแนน punctuation/style

### O-15 — N5-compatible level label

**ปัญหา:** ปัจจุบันมี internal provisional rubric แต่ไม่ใช่ official exhaustive JLPT list; ห้ามสื่อว่า content ได้รับการรับรองหรือเป็นรายการ N5 อย่างเป็นทางการ

**แนวทางเสนอ**
- ใช้ label “N5-compatible (internal provisional rubric)” พร้อม rubric version/review status
- แยก vocabulary, grammar, kanji/reading load, pragmatics, sentence complexity และ assumed prior knowledge
- ทุก item มี rationale/evidence; borderline items ต้องติดป้าย
- ห้ามใช้ official JLPT wording/claim หากไม่มีหลักฐานและสิทธิ์รองรับ
- Official claim ในอนาคตต้องมี source/permission review และ Project Owner approval แยก

**Project Owner decision:** public/internal wording; rubric dimensions/thresholds/borderline handling; official N5 evidence gate (ข้อเสนอ: ไม่ใช้ official claim ใน scope นี้)

**Tests:** O15-T01 internal assessment outputs qualified label; T02 out-of-scope vocabulary/grammar flagged; T03 borderline marked review-required; T04 rubric version changes preserve old assessments; T05 unreviewed generated content not promoted; T06 public copy contains no unsupported official/exhaustive claim

**Evidence:** rubric version, item-level assessment, reviewer rationale, borderline list, public label review และ source/claim approval if official claim proposed

**Failure / recovery:** revert to qualified internal label; remove unsupported official claim; preserve previous rubric assessment and correction history

**Gate:** ก่อนกล่าวอ้าง official N5 content; internal provisional use remains qualified

---

## 4. Cross-item Dependencies and Closure Order

| ลำดับ | Items | Dependency / rationale |
|---|---|---|
| Context foundations | O-01 → O-02 | Snapshot replay ต้องมี event semantics ที่ชัด; design ควบคู่ได้ แต่ acceptance ต้องใช้ event model ที่ตกลงแล้ว |
| Interoperability safety | O-03 → O-04 → O-05/O-06 | Identity/mapping มาก่อน lifecycle rollback, export closure และ round-trip migration |
| Article integrity | O-07 → O-08 | Claim/evidence uncertainty ต้องชัดก่อนประเมิน proposition preservation |
| Workspace correctness | O-09 → O-10 | Token/group mutation invariants มาก่อน punctuation operation ordering |
| Runtime/content gates | O-11 และ O-12 | EGC conformance กับ source-role assignment เป็นคนละ gate; ห้ามใช้แทนกัน |
| Content eligibility | O-13, O-14, O-15 | Route accuracy, punctuation style และ level claims แยกจาก engine correctness |

### 4.1 Recommended waves

| Wave | Items | Deliverable |
|---|---|---|
| A — Semantic decisions | O-01, O-02, O-07, O-08, O-12, O-13, O-14, O-15 | Project Owner decisions และ policy vocabulary |
| B — Technical contracts | O-03, O-04, O-05, O-06, O-09, O-10 | Preconditions, invariants, transaction/error semantics, test specifications |
| C — Runtime-specific decisions | O-11 และ implementation details ของ O-01–O-10 | Version/library choice, concurrency/rollback strategy, test environment |
| D — Acceptance evidence | ทุกข้อที่ถึง milestone | Executed test reports, evidence artifacts, pass/fail และ recovery results |

Waves เป็นข้อเสนอเพื่อบริหารความเสี่ยง ไม่เปลี่ยน milestone gate ใน Closure Matrix

---

## 5. Closure Record Template

ใช้ record นี้แยกต่อ O-item เมื่อเริ่ม review/ปิดจริง:

| Field | Required content |
|---|---|
| O-item ID | O-01 … O-15 |
| Decision | Exact policy/decision หรือ Pending |
| Decision owner | Role/name and date |
| Scope | Contract, data types, scenarios, exclusions |
| Normative rule | MUST / MUST NOT / SHOULD พร้อม semantics |
| Test IDs | Stable IDs and expected results |
| Evidence | Artifact links, test output, fixture version, environment |
| Failure behavior | Reject / preserve / stale / partial / recovery-required |
| Recovery proof | หลักฐานว่า last valid state/provenance ยังอยู่ |
| Dependencies | O-items และ RG/MC gates ที่เกี่ยวข้อง |
| Status | ใช้สถานะใน §1.1 |
| Reviewer | Independent reviewer และ review scope |
| Residual risk | สิ่งที่ยังไม่พิสูจน์หรือเลื่อนออกไปโดยตั้งใจ |

**กฎการปิด:** CLOSED_FOR_DESIGN ต้องมี Project Owner decision เมื่อเป็น policy decision, normative specification, tests และ failure/recovery semantics; CLOSED_FOR_ACCEPTANCE ต้องมี executed tests และ evidence ผ่าน gate เท่านั้น

---

## 6. Cross-cutting Acceptance Rules

ทุก O-item ต้องเคารพกฎร่วม:

1. **No silent data loss:** IDs, provenance, multiplicity, source revision, review status และ unknown fields ห้ามหายโดยไม่มี explicit Loss Report ตาม contract
2. **No silent semantic promotion:** PROPOSED ไม่กลายเป็น ACCEPTED/CONFIRMED; delivery ไม่กลายเป็น knowledge/belief; learner confirmation ไม่ใช่ linguistic approval
3. **Revision traceability:** การแก้ข้อมูลสร้าง revision ใหม่; ใช้ dependency-intersection invalidation ตาม RG-04; uncertain impact ใช้ STALE_REVIEW_REQUIRED
4. **Non-destructive failure:** failed operation รักษา last valid state หรือระบุ PARTIAL/RECOVERY_REQUIRED ชัดเจน
5. **Deterministic evidence:** test ระบุ fixture, version, input, expected output และ captured evidence
6. **Research/runtime boundary:** AI_REVIEWED_RESEARCH_ONLY และ Blueprint APPROVED_FOR_RESEARCH_ONLY ไม่ใช่ runtime/player-facing approval
7. **Source/license gate:** RG-10 และ ECP-1 ยังคงมีผล; O-item closure ไม่อนุญาต external corpus acquisition/import
8. **Protected systems:** ห้ามแก้ app.py, gameplay_test_app.py, prototype_app.py, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, CTF หรือ Player Data
9. **No CT-5:** ไม่เริ่ม CT-5
10. **No implementation by implication:** design closure หรือ design baseline approval ไม่ใช่ implementation authorization

---

## 7. Explicit Non-Goals

เอกสารนี้ไม่ได้เลือก Unicode library/runtime, กำหนด final canonical ID format, อนุมัติ confidence scoring, อนุมัติ punctuation style guide, อนุมัติ official JLPT/N5 claim, ยกระดับ D02 route accuracy, กำหนด source roles ให้ Blueprint v0.1 หรือสร้าง/แก้ code, UI, runtime, importer, exporter และ engine integration

เอกสารนี้ไม่อนุมัติ external corpus acquisition/import, ECP-MC-3 implementation, merge หรือ deploy

---

## 8. Source Documents and Traceability

อ่านร่วมกับ:
- mc-design-approval-package-2026-12-02.md — source of O-01–O-15 definitions and milestone gates
- multi-sentence-composition-review-gate-register.md — RG decisions and source/license boundary
- multi-sentence-composition-test-contract.md — MC-01–MC-18 and MC-51/MC-52
- multi-sentence-context-continuity-contract.md — MC-19–MC-25
- engine-interoperability-contract.md — MC-29–MC-34
- dialogue-to-article-transformation-contract.md — MC-26–MC-28 and MC-35–MC-40
- composition-core-workspace-contract.md — MC-41–MC-50
- multi-sentence-contract-readiness-review-2026-12-02.md — contract consistency and review boundaries
- ecp-mc-3-implementation-plan-draft.md — proposed milestone order; draft only

หาก Closure Plan ขัดกับ approved contract หรือ RG decision ให้ approved contract/RG decision มีอำนาจเหนือกว่า เอกสารนี้เสนอ clarification ได้ แต่แก้ baseline โดยปริยายไม่ได้

---

## 9. Approval and Status

- Closure Plan preparation: authorized by Project Owner on 2026-12-02
- O-01–O-15: **OPEN**; เอกสารนี้ไม่ปิดรายการใด
- MC-1 / MC-2A/B/C/D: **APPROVED WITH CONDITIONS** as design baseline only
- RG-10 / ECP-1: source/license gate remains non-negotiable / open
- ECP-MC-3: **NOT AUTHORIZED**
- Implementation / UI / runtime / importer / exporter / integration: **NOT AUTHORIZED**
- Protected game systems: unchanged and out of scope
- Merge / deploy: not performed and not authorized

**Next review action:** Project Owner review proposed resolutions and decision points; contract-level specification updates only after relevant decisions are explicit.


---

## 10. Superseding O-01–O-15 Closure Record — 2026-12-02

This section supersedes the OPEN / PROPOSED_RESOLUTION status statements in the earlier planning sections of this document. The detailed normative decisions are recorded in [O-01–O-15 Design Closure Decision Register](ecp-mc-o01-o15-closure-decision-register-2026-12-02.md).

- O-01–O-15: **CLOSED_FOR_DESIGN**.
- CLOSED_FOR_DESIGN is not CLOSED_FOR_ACCEPTANCE. Runtime tests for O-01–O-10 have not been executed.
- Unicode 18.0.0 / UAX #29 Revision 49 is the design target; no library is selected and official GraphemeBreakTest is NOT RUN.
- Source roles remain UNASSIGNED; D02 route accuracy remains UNVERIFIED; punctuation scoring remains blocked pending human editorial review; N5 label remains internal/provisional only.
- ECP-1 remains OPEN / NON-NEGOTIABLE. Blueprint remains research-only. ECP-MC-3 implementation remains NOT AUTHORIZED.
- Protected systems, CT-5, external corpus import, merge and deploy remain out of scope / not authorized.

The earlier matrix and detailed proposals remain useful historical rationale; where their OPEN/PROPOSED wording conflicts with this section or the Closure Decision Register, the Closure Decision Register controls current O-item design status.