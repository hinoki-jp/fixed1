# ECP-MC-2D — Composition Core and Workspace Contract

**สถานะ:** APPROVED WITH CONDITIONS — design baseline only; implementation not authorized  
**Workstream:** ECP Multi-Sentence Composition
**Project Owner decision:** APPROVED WITH CONDITIONS — 2026-12-02  
**Branch:** study/japanese-example-corpus-pipeline  
**ขอบเขต:** Character Token instance lifecycle, Workspace state, Word-first/Sentence-first, turn construction และ shared output  
**ความสัมพันธ์:** เติมส่วน Composition Core ที่เหลือจาก ECP-MC-1 และเชื่อมกับ MC-2A Context, MC-2B Interoperability และ MC-2C Article Transformation

---

## ความสามารถของ Composition Core ในการใช้งานจริง

Composition Core รับ Character Token instances ที่มี identity และ provenance กำกับอยู่แล้ว แล้วให้จัดเรียงเป็นข้อความผ่าน Word-first หรือ Sentence-first โดยมี inventory เดียวกัน การจัดกลุ่ม/ยกเลิกกลุ่ม และการวาง punctuation แยกจาก Character Token

**ตัวอย่างผลลัพธ์:** จาก Pilot Pattern `D01-T01-P01` ที่มีข้อความ `明日、図書館へ行きませんか。` ระบบสามารถจัดเรียง Character Token และ punctuation instances แล้ว Reconstruction กลับเป็นข้อความเดียวกัน พร้อม ordered instance IDs, Turn/Speaker, Pattern reference, Segment provenance และ workspace revision

**การเชื่อมต่อ:** ผล Reconstruction สามารถส่งเข้า Dialogue Session ของ 3B เพื่อบันทึก Submission; 3C เรียก API ของ Composition Core เพื่อแสดงการทดลอง; 3D สามารถแลกเปลี่ยน Snapshot ผ่าน Canonical Exchange Contract

**ผลลัพธ์ที่คาดหวัง:** ผู้ใช้จัดเรียง Token แล้วได้ข้อความที่สร้างกลับได้ตรงตามลำดับที่เลือก โดยตรวจสอบย้อนกลับไปยัง instance และ Segment ต้นทางได้ ทั้งนี้ตัวอย่างนี้ไม่ใช่การตัดคำอัตโนมัติ ไม่ใช่การตรวจไวยากรณ์ และไม่ใช่ Production Game Tile


## 1. วัตถุประสงค์

กำหนดพฤติกรรมภายใน Composition Workspace ให้ทดสอบได้ โดยยังไม่ผูกกับ UI หรือ framework ใดเป็นพิเศษ

Workspace ต้องให้ผู้เรียน:
- นำ Character Token instances จาก Fixture Blueprint มาประกอบเป็นข้อความ
- เลือก Word-first หรือ Sentence-first โดยใช้ inventory ชุดเดียวกัน
- จัดกลุ่ม/ยกเลิกกลุ่มโดยไม่สร้างหรือทำลาย Character Token instances
- วาง punctuation แยกจาก character content
- หยุด แก้ไข และทำงานต่อจาก construction ที่ยังไม่สมบูรณ์
- ยืนยัน Turn และเก็บผลไว้ใน Dialogue History
- เปลี่ยนไป Turn ถัดไปโดยไม่สูญเสีย Transcript หรือ Context
- แก้ Turn เก่าได้ตามขอบเขต Pilot และคำนวณผลกระทบต่อ dependency

## 2. ขอบเขตและสิ่งที่ไม่ใช่

Composition Core รับผิดชอบการประกอบและบันทึก state ของ workspace เท่านั้น

ไม่ใช่:
- CTF World หรือ World Pickup Entity lifecycle
- GiNZA Chunk หรือ Sentence Engine chunk
- Dictionary/Vocabulary Engine
- Grammar evaluator หรือ full Japanese correctness engine
- Dialogue Context Engine ทั้งหมด (อ้างอิง MC-2A)
- Article Editor (อ้างอิง MC-2C)
- Production Game Tile system

**World Pickup Entity ≠ Character Token Instance.** Character Token instances ใน Pilot มาจาก static, curated Test Blueprint เท่านั้น

## 3. Character Token Instance

### 3.1 Identity

แต่ละ instance ต้องมี:
- character_instance_id: unique, stable only within the declared session + fixture revision scope; it is not a cross-session canonical ID
- instance_scope: session_id + fixture_revision (or equivalent immutable scope descriptor)
- grapheme: exact visible grapheme value
- source_blueprint_id
- source_item_id
- source_role: REQUIRED / ALTERNATIVE / DECOY
- applicable_pattern_ids หรือ explicit scope
- origin_ref / provenance
- review_status
- current_location
- instance_revision

ข้อความที่มองเห็นไม่ใช่ identity; grapheme ซ้ำกันต้องมี instance IDs คนละค่า `character_instance_id` เป็น scoped instance identity ไม่ใช่ global canonical identity หาก export/import session ต้องรักษา source scoped ID และ mapping ไปยัง `source_blueprint_id` / `source_item_id` ตาม MC-2B; ห้าม deduplicate instance ที่มี grapheme เหมือนกัน

### 3.2 Unicode Grapheme Boundary

หนึ่ง Character Token คือ Unicode extended grapheme cluster (EGC) ไม่ใช่ byte และไม่ใช่การใช้ Python code-point index โดยสมมติว่าเท่ากับ visible character

Implementation ในอนาคตต้อง:
- ใช้ Unicode grapheme segmentation algorithm/library ที่ระบุ version ได้
- บันทึก segmentation policy/version ใน fixture/build metadata
- รักษา original grapheme value
- ไม่ normalize Unicode เงียบ ๆ
- หากต้อง normalize เพื่อเปรียบเทียบ ต้องเก็บ original value และระบุ normalization form แยก
- ตรวจว่าการแบ่ง grapheme ไม่ทำให้ combining dakuten/handakuten หรือ sequence ที่ประกอบเป็น grapheme เดียวแยกออก

ก่อนเลือก library ต้องทดสอบกับ conformance cases ที่เหมาะสม ไม่ถือว่าการวน string ด้วย code point ผ่านข้อกำหนดนี้

### 3.3 Inventory Multiplicity

Inventory ต้องเป็น multiset/list ของ instances ไม่ใช่ set ของ grapheme strings

ตัวอย่าง: หากคำเป้าหมายมี の สองตำแหน่ง ต้องมี instance สองรายการที่เลือกและย้ายได้แยกกัน

ห้าม:
- deduplicate ด้วย grapheme
- ใช้ grapheme เป็น dictionary key ของ selectable token
- สร้าง instance ใหม่ทุกครั้งที่เปลี่ยน mode
- reuse instance ID ข้าม fixture revision โดยไม่มีกติกา mapping

## 4. Source Roles

| Role | ความหมาย | ข้อกำหนด |
|---|---|---|
| REQUIRED | จำเป็นต่อ construction pattern อย่างน้อยหนึ่งแบบ | ระบุ pattern scope |
| ALTERNATIVE | ใช้ได้ใน reviewed alternative construction | ต้องมี pattern/evidence reference |
| DECOY | ใส่เพื่อทดสอบการเลือกในบริบทเป้าหมาย | ต้องมี scope และ rationale; ไม่ใช่ global grammar error |

Source role ไม่ใช่ evaluation status และไม่ควรเปิดเผยคำตอบโดยอัตโนมัติผ่าน UI

Character instance หนึ่งอาจใช้ได้หลาย pattern แต่ต้องประกาศ applicable pattern IDs ให้ตรวจสอบได้

## 5. Workspace Locations และ Invariants

### 5.1 Active Locations

แต่ละ instance ต้องอยู่ใน active location ได้เพียงหนึ่งตำแหน่ง:
- SOURCE_POOL
- WORD_GROUP:<group_id>
- SENTENCE_SEQUENCE:<position>

Punctuation เป็นคนละ entity type และมี location/position ของตนเอง

### 5.2 Invariants

1. ทุก instance ที่อยู่ใน inventory ต้องอยู่ใน active location หนึ่งแห่ง เว้นแต่ถูก mark unavailable ตาม fixture policy
2. ห้าม instance เดียวอยู่ทั้ง source pool และ sentence/group พร้อมกัน
3. การ group/ungroup ไม่เปลี่ยน identity หรือ multiplicity
4. การ reorder เปลี่ยนตำแหน่ง ไม่เปลี่ยน source provenance
5. การ remove จาก construction คืน instance เดิมสู่ source pool
6. การยืนยัน Turn ไม่ทำลาย source inventory history
7. Duplicate grapheme instances ต้องยังเลือกได้แยกกัน
8. การเปลี่ยน composition mode ห้ามสร้าง/ลบ instances
9. Punctuation ต้องไม่ถูกฝังใน grapheme ของ Character Token
10. Incomplete construction ต้องคง state ได้ตาม session lifecycle

## 6. Word-first Mode

Word-first เป็น presentation/construction mode ที่ให้ผู้เรียนสร้าง Word/Phrase Groups ก่อนจัดลำดับเป็น Sentence

การทำงานเชิงแนวคิด:
1. เลือก Character Token instances จาก Source Pool
2. สร้าง Group ชั่วคราว
3. ย้าย instances เข้า/ออก Group
4. เรียง Group ใน Sentence Arrangement
5. วาง punctuation elements
6. สร้าง Shared Utterance Output

ข้อกำหนด:
- Group เป็น grouping relation ไม่ใช่ source token ใหม่
- Group ต้องอ้างอิง member instance IDs ตามลำดับ
- Grouping ไม่ยืนยันว่าเป็น linguistic word boundary สากล
- Fixture อาจกำหนด learning grouping hints แต่ต้องไม่เปลี่ยน raw character sequence
- รองรับ ungrouping โดยคืน instance เดิม
- ห้าม group ซ้อนหลายชั้นใน Pilot แรก เว้นแต่ Fixture ระบุเป็น test case แยก; ค่าเริ่มต้นเป็น flat groups

## 7. Sentence-first Mode

Sentence-first ให้ผู้เรียนเรียง Character Token instances โดยตรงโดยไม่บังคับสร้าง Word/Phrase Groups

ข้อกำหนด:
- ใช้ inventory ชุดเดียวกับ Word-first
- เรียง instances ตาม sentence sequence
- punctuation วางแยก
- ผู้เรียนอาจสังเกต/ตีความ word boundaries ได้ แต่ไม่ต้องสร้าง group object
- output ต้องเทียบเท่า Word-first เมื่อ ordered graphemes และ punctuation positions เท่ากัน

## 8. Mode Switching

Pilot ควรรองรับการสลับ mode ภายใน Turn ที่ยังไม่ confirm เพื่อทดสอบว่า mode เป็นเพียงวิธีนำเสนอการประกอบ ไม่ใช่ข้อมูลคนละชุด

### Word-first → Sentence-first
- flatten groups ตามลำดับ group และลำดับสมาชิก
- รักษา character_instance_ids
- รักษา punctuation positions โดยแปลงตาม normalized sequence index
- เก็บ group structure เดิมใน mode history หากต้องย้อนกลับ

### Sentence-first → Word-first
- ย้าย instances ตาม sequence เดิมเข้าสู่ workspace
- ไม่สร้าง word boundaries เองหากไม่มี grouping hints หรือผู้เรียนยังไม่จัดกลุ่ม
- instances ที่ยังไม่ถูก group อยู่ใน ungrouped area/source staging ตาม UI model
- ไม่บังคับเดาคำหรือ segmentation

### Mode Switch Invariants
- จำนวน instance ก่อน/หลังต้องเท่ากัน
- multiset ของ instance IDs ต้องเท่ากัน
- ordered visible grapheme sequence ต้องคงเดิม เว้นแต่ผู้เรียนแก้ลำดับโดยชัดแจ้ง
- punctuation identity และ logical position ต้องคงเดิม
- incomplete status ไม่ถูกเปลี่ยนเป็น complete จากการสลับ mode

## 9. Punctuation Model

Punctuation เป็น entity แยกจาก Character Token:
- punctuation_instance_id
- mark (เช่น 、, 。, ？, ！, …)
- source_blueprint_id
- applicable_pattern_ids
- placement_rule
- current_position/location
- review_status

Placement rule ต้องรองรับ:
- REQUIRED
- OPTIONAL
- ALTERNATIVE
- POSITION_CONSTRAINED

สำหรับ Pilot เริ่มจาก 、 และ 。 ตาม MC-1; เครื่องหมายอื่นใช้เมื่อ fixture มีเหตุผลและผ่าน review

Renderer อาจแสดง punctuation เป็นข้อความต่อเนื่อง แต่ normalized construction ต้องเก็บ punctuation IDs และ positions แยก

## 10. Construction State และ Turn Lifecycle

### 10.1 แยก State Domains

ต้องแยกอย่างน้อย:
- Workspace State: ตำแหน่ง instances, groups, order, punctuation
- Construction Status: EMPTY / IN_PROGRESS / STRUCTURALLY_COMPLETE / INCOMPLETE
- Submission Status: DRAFT / SUBMITTED / LEARNER_CONFIRMED / REVISION_REQUIRED
- Evaluation Status: สี่มิติ Grammar/Naturalness/Context/Meaning
- Context Status: ผลการ apply context delta ตาม MC-2A
- Staleness Status: CURRENT / STALE / STALE_REVIEW_REQUIRED / RECONFIRMED

การเป็น STRUCTURALLY_COMPLETE ไม่ได้แปลว่าภาษาถูกต้อง และ `LEARNER_CONFIRMED` หมายถึงผู้เรียนยืนยันบันทึก Turn เท่านั้น ไม่ใช่ `Context Item.status=CONFIRMED` ของ MC-2A และไม่ใช่การรับรองความถูกต้องของภาษา

### 10.2 State Transitions

| Current | Action | Next | Side effect |
|---|---|---|---|
| EMPTY | place instance | IN_PROGRESS | update workspace |
| IN_PROGRESS | rearrange/group/punctuate | IN_PROGRESS | preserve IDs |
| IN_PROGRESS | structural checks pass | STRUCTURALLY_COMPLETE | produce preview |
| IN_PROGRESS | submit incomplete | INCOMPLETE | preserve draft; no wrong verdict |
| STRUCTURALLY_COMPLETE | learner submit | SUBMITTED | freeze submission revision |
| SUBMITTED | learner confirms | LEARNER_CONFIRMED | append Turn revision to history |
| LEARNER_CONFIRMED | next turn | next TURN_READY | build context snapshot via MC-2A under reviewed fixture policy |
| LEARNER_CONFIRMED | revise prior turn | REVISION_REQUIRED / STALE propagation | recompute dependencies |
| STALE | review/reconfirm | RECONFIRMED | update context lineage |

Transitions are conceptual; UI may present them differently, but underlying state semantics must remain.

### 10.3 Confirmation Boundary

Learner confirmation:
- preserves a submitted construction as a Turn revision
- appends it to Dialogue History
- records selected mode, token IDs, punctuation, output and provenance

It does not automatically:
- approve linguistic correctness
- accept every state update in the draft fixture
- convert Unverified evaluation to Good
- promote the source pattern to Accepted Answer

Context updates must follow the reviewed fixture policy and MC-2A; unverified/incomplete submissions cannot establish confirmed facts by default. A `LEARNER_CONFIRMED` submission is only an immutable learner-history event; Context Item status changes such as `ACCEPTED` or `CONFIRMED` require separate fixture-defined evidence and must never be inferred from the learner action alone.

## 11. Shared Utterance Output Contract

Word-first and Sentence-first must emit the same normalized output shape:
- scenario_id
- dialogue_id and dialogue_revision
- turn_id and turn_revision
- speaker_id / addressee_id
- composition_mode
- ordered_character_instance_ids
- ordered_graphemes
- punctuation_instances with positions
- assembled_utterance
- construction_status
- submission_status (DRAFT / SUBMITTED / LEARNER_CONFIRMED / REVISION_REQUIRED)
- selected_pattern_id (optional)
- source/provenance references
- workspace_revision
- construction_history_ref

Mode-specific state such as temporary group boundaries must be stored separately in presentation metadata and must not alter normalized utterance meaning.

For equal ordered character IDs and punctuation positions, both modes must produce equivalent normalized utterance output.

## 12. Core Operations (Conceptual API)

These are operation contracts, not final function names or implementation instructions.

| Operation | Input | Required behavior |
|---|---|---|
| load_blueprint | fixture/turn blueprint revision | create unique inventory instances with provenance |
| place_instance | instance_id, target location | move existing instance; reject duplicate active placement |
| remove_instance | instance_id | return instance to source pool |
| create_group | ordered instance IDs | create temporary group without cloning instances |
| ungroup | group_id | dissolve group and preserve member IDs/order |
| reorder | instance/group IDs + target position | change order only |
| place_punctuation | punctuation_instance_id, position | update independent punctuation position |
| switch_mode | target mode | transform presentation state without losing IDs |
| build_output | workspace revision | emit shared normalized output |
| submit_turn | output revision | freeze submission snapshot |
| confirm_turn | submitted revision | append confirmed Turn revision |
| revise_turn | prior turn revision + changes | create new revision and request dependency analysis |
| restore_draft | draft/session snapshot | restore without identity collision |

Operations must validate preconditions and return explicit errors; they must not silently repair or discard invalid state.

## 13. Error and Recovery Semantics

Expected error categories:
- UNKNOWN_INSTANCE_ID
- INSTANCE_ALREADY_PLACED
- INVALID_TARGET_LOCATION
- GROUP_MEMBER_DUPLICATION
- EMPTY_GROUP
- INVALID_PUNCTUATION_POSITION
- MODE_SWITCH_AMBIGUOUS
- STALE_WORKSPACE_REVISION
- TURN_NOT_SUBMITTED
- TURN_ALREADY_CONFIRMED
- BLUEPRINT_REVISION_MISMATCH
- OUTPUT_RECONSTRUCTION_MISMATCH

Recovery must preserve the last valid workspace revision. A failed operation must not partially move/delete instances unless the operation contract explicitly supports atomic partial results.

## 14. Session and Persistence Boundary

For the first Pilot:
- session state is in-memory/transient
- no account, player profile, persistent score or long-term history
- manual test may export a research session snapshot only if separately specified
- browser refresh/restart behavior must be explicit in the test environment
- no hidden persistence through Player Data

A session snapshot, if exported, must use the research exchange contract and retain fixture version, workspace revision and provenance. It is not Player Data.

## 15. Test Contract MC-41 ถึง MC-50

| Test ID | Setup / action | Expected result |
|---|---|---|
| MC-41 | Load blueprint with duplicate graphemes | distinct instance IDs and correct multiplicity |
| MC-42 | Move one instance between pool/group/sequence | exactly one active location |
| MC-43 | Group then ungroup characters | same IDs, count and order restored |
| MC-44 | Build equivalent output in both modes | normalized output equivalence |
| MC-45 | Switch mode mid-draft in both directions | no lost/duplicated IDs or punctuation |
| MC-46 | Submit incomplete construction | draft preserved; not marked wrong; no confirmed context delta |
| MC-47 | Learner-confirms a structurally complete turn | history stores immutable submitted revision and provenance; no Context Item is auto-promoted to ACCEPTED/CONFIRMED |
| MC-48 | Attempt to confirm stale workspace revision | operation rejected or requires explicit refresh/review |
| MC-49 | Apply failed move/group operation | last valid workspace state remains intact |
| MC-50 | Segment Japanese grapheme test corpus | EGC boundaries conform to selected, versioned segmentation policy |

### Additional invariants

1. Character Token identity is never inferred from displayed grapheme.
2. Grouping never clones or destroys Character Token instances.
3. Mode switching never changes the source inventory.
4. Punctuation identity remains separate.
5. STRUCTURALLY_COMPLETE is not a linguistic correctness verdict.
6. LEARNER_CONFIRMED is a submission event, not Context Item CONFIRMED and not evaluator APPROVED.
7. Context delta is applied only by reviewed fixture policy through MC-2A.
8. Scoped character instance IDs are not global canonical IDs; export preserves scope and source mapping.
8. Failed operation preserves last valid revision.
9. Every confirmed Turn has a traceable construction snapshot.
10. No Workspace operation mutates CTF World state.

## 16. ค่าเริ่มต้นที่เสนอ

| เรื่อง | ค่าเริ่มต้น |
|---|---|
| Token source | Static curated Test Blueprint |
| Grapheme segmentation | Unicode EGC; algorithm/library version must be declared and tested |
| Word grouping | Flat temporary groups in first Pilot |
| Mode switch | Allowed mid-draft; preserve instance and punctuation IDs |
| Punctuation | Separate entities; 、 and 。 in initial pilot |
| Partial construction | Preserved and editable |
| Confirmation | Learner submission event, not language approval |
| Context update | Only by reviewed fixture policy through MC-2A |
| Persistence | In-memory for first Pilot |
| CTF | No World interaction or mutation |

## 17. สิ่งที่ยังไม่อนุญาต

- ยังไม่เลือก/ติดตั้ง segmentation library ใน production
- ยังไม่สร้าง Workspace UI หรือ runtime
- ยังไม่สร้าง Character Tokens จาก Raw Corpus หรือ draft dialogue ที่ NEEDS_REVIEW
- ยังไม่เชื่อม CTF World หรือใช้ World Pickup Entities
- ยังไม่เปลี่ยน Sentence Engine, SentenceData v2, Scenario v1 หรือ Game Tile system
- ไม่แก้ app.py, gameplay_test_app.py, prototype_app.py, Dictionary Engine หรือ Player Data
- ไม่เริ่ม CT-5 และไม่ merge/deploy

## 18. Acceptance Criteria ของ ECP-MC-2D

- [ ] Character Token instance identity และ Unicode EGC boundary ระบุชัด
- [ ] Inventory multiplicity และ active-location invariants ชัด
- [ ] Required/Alternative/Decoy scope แยกจาก evaluation status
- [ ] Word-first grouping เป็น temporary grouping ไม่ใช่ source token
- [ ] Sentence-first ใช้ inventory เดียวกันโดยไม่ต้องสร้าง word groups
- [ ] Mode switching รักษา IDs, multiplicity, order และ punctuation
- [ ] Workspace/Construction/Submission/Evaluation/Context/Staleness states แยกกัน
- [ ] Learner confirmation ไม่ถูกเข้าใจเป็น language approval
- [ ] Shared Utterance Output contract เทียบเท่ากันทั้งสอง mode
- [ ] Conceptual operations มี preconditions และ error semantics
- [ ] MC-41–MC-50 ทดสอบ core invariants
- [ ] Session boundary เป็น transient และไม่แตะ Player Data
- [ ] ไม่มี CTF, production app หรือ protected Engine ถูกแก้

**Exit condition:** MC-2D พร้อม review เมื่อ token/workspace lifecycle, mode parity, state transitions, output contract และ deterministic tests ครบ; การผ่านเอกสารนี้ยังไม่อนุญาตให้สร้าง implementation.


## 19. AI-Reviewed Research Blueprint Boundary — 2026-12-02

The Project Owner has authorized the AI-Only Research Review Policy (ai-only-research-review-policy.md). The Pilot fixture and provisional Character Token Blueprint (fixtures/multi-sentence-character-token-blueprint-v0.1.json) may now be used for isolated structural research under AI_REVIEWED_RESEARCH_ONLY.

This does not change the MC-2D invariants:
- Character Token instances are distinct even when grapheme values match.
- punctuation remains separate and ordered;
- each instance retains Pattern/Segment provenance;
- source roles REQUIRED / ALTERNATIVE / DECOY are not inferred from linguistic review or Candidate Pattern relation;
- Word-first groups remain temporary references over the same source inventory;
- Sentence-first uses the same inventory;
- no token bank is created for production/player-facing use.

The current Blueprint contains 177 Character Token instances and 24 punctuation instances; all 13 Pattern and 15 Segment strings reconstruct exactly. Its role assignments remain unassigned. Unicode 18.0.0 is only a proposed target and GraphemeBreakTest conformance is not yet complete.

The Blueprint is an AI-reviewed research artifact, not an approved implementation specification. MC-2D design approval and ECP-MC-3 implementation authorization remain separate.


## 20. O-09–O-12 / O-14 Design Closure — 2026-12-02

**Status:** O-09, O-10, O-11, O-12 and O-14 CLOSED_FOR_DESIGN. Runtime, inventory and editorial acceptance gates remain separate.

### O-09 — Concurrent workspace operations
- Every mutation declares workspace revision and expected membership/order revision.
- Each Character Token instance has exactly one active location; Group is an organization/reference, never a token copy.
- Ungroup/reorder validates the full affected set and commits atomically as a logical operation.
- Stale concurrent mutation is rejected; auto-merge/retry is prohibited unless idempotent and intent-preserving.
- Failure preserves the last valid revision; duplicate graphemes remain separate IDs.

### O-10 — Punctuation ordering and alternatives
- Punctuation remains a separate, identified, provenance-bearing entity with explicit anchor/placement and position.
- Ordering uses source-relative anchors; ties use stable source order and punctuation instance ID as deterministic tie-breaker.
- Alternatives are scoped to Pattern/Segment and mutually exclusive unless explicitly declared composable.
- Pilot reconstruction preserves exact source order and instances; normalization is a separate provenance-bearing transformation and is not performed by default.

### O-11 — Unicode target
- Research design target is Unicode 18.0.0 / UAX #29 Revision 49 / Extended Grapheme Clusters.
- No library/runtime is selected by this design closure. A separately authorized technical spike must pin an implementation with a declared Unicode data version and pass the official Unicode 18.0.0 GraphemeBreakTest plus Japanese golden tests before runtime inventory.
- Preserve source sequence; no silent normalization. Library/version upgrades require segmentation diff and inventory impact report.
- Official conformance is NOT RUN; runtime token inventory remains blocked.

### O-12 — Source roles
- REQUIRED / ALTERNATIVE / DECOY are task/pattern/segment-scoped, not global linguistic judgments.
- REQUIRED is necessary for a declared target construction; ALTERNATIVE requires reviewed alternative evidence; DECOY is a task-specific distractor, not a globally incorrect item.
- No evidence/task target means UNASSIGNED. Current Blueprint roles remain UNASSIGNED.

### O-14 — Japanese punctuation house style
- Existing Pilot punctuation is preserved exactly; no normalization.
- New Pilot-authored Japanese defaults to 、 and 。. ？, ！ and ellipsis are used only when justified by source/register/intent and recorded in fixture.
- Punctuation is not a grammar pass/fail dimension. No punctuation/style scoring or equivalence auto-mapping until a Japanese editorial reviewer approves a versioned style guide.
- Unknown variants remain preserved and unscored/Unverified.

**Verification boundary:** O09/O10 runtime tests are specified, not executed. O11 official conformance is NOT RUN. O12 roles are unassigned. O14 has no human editorial approval. None of these limitations is hidden by design closure.