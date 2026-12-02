# ECP-MC-2A — Context and Continuity Contract

**สถานะ:** APPROVED WITH CONDITIONS — design baseline only; implementation not authorized  
**Workstream:** ECP Multi-Sentence Composition
**Project Owner decision:** APPROVED WITH CONDITIONS — 2026-12-02  
**Branch:** `study/japanese-example-corpus-pipeline`  
**ขอบเขต:** Context progression ตั้งแต่ประโยค/Utterance → Turn → Dialogue → Dialogue Thread → Dialogue ใหม่  
**ความสัมพันธ์:** ขยาย ECP-MC-1 และ Technical Architecture; ไม่ใช่ production schema และไม่อนุญาตให้เริ่ม implementation ในระบบเกม

---

## ตัวอย่างความสามารถและผลลัพธ์ที่คาดหวัง

Context Engine มีหน้าที่เก็บและอัปเดตข้อมูลที่เกิดจากบทสนทนา โดยแยก **ข้อความที่พูด**, **สถานะของข้อมูล**, และ **สิ่งที่ผู้เข้าร่วมแต่ละคนรับรู้** ออกจากกัน

**ตัวอย่างจาก Pilot MC-D01:**
- เมื่อ A พูด `明日、図書館へ行きませんか。` ระบบบันทึกข้อเสนอไปห้องสมุดวันพรุ่งนี้เป็น `PROPOSED`
- เมื่อ B ตอบรับ ระบบบันทึกเหตุการณ์ตอบรับโดยอ้างอิง Turn ที่เกี่ยวข้อง
- เมื่อมีการเสนอเวลา 10:00 สถานะเวลายังคงเป็นข้อเสนอจนกว่าจะมีหลักฐานยืนยัน ไม่ควรสรุปเองว่าเป็นนัดหมายที่ตกลงแล้ว

**ผลลัพธ์ที่คาดหวัง:** เมื่อถามว่า “ตอนนี้ตกลงอะไรกันแล้ว?” ระบบสามารถแสดงรายการ Context Items พร้อมสถานะ หลักฐาน Turn/Segment ผู้เกี่ยวข้อง และข้อมูลที่ยังไม่ยุติได้ เมื่อ Turn ต้นทางถูกแก้ ระบบสามารถทำเครื่องหมายข้อมูลที่พึ่งพา Turn นั้นว่า STALE หรือ STALE_REVIEW_REQUIRED เพื่อให้ตรวจใหม่

**การเชื่อมต่อ:**
- 3B ใช้ Context Engine เพื่อสร้าง Snapshot, Delta, Status Events และตรวจ referent
- Context Bridge ใช้เลือกส่ง Context บางรายการไปยัง Dialogue อื่น โดยไม่ถือว่าผู้รับทุกคนรู้หรือยอมรับข้อมูลนั้นโดยอัตโนมัติ
- 3D ใช้แลกเปลี่ยน Context Items, Events, Snapshots และ Relations โดยรักษา provenance และสถานะเดิม
- 3E ในอนาคตใช้ Context เพื่อไม่ให้บทความเปลี่ยนข้อเสนอเป็นข้อเท็จจริง

**หมายเหตุสถานะ:** ข้อความนี้อธิบายความสามารถที่นำไปใช้ใน 3B Research-only แล้วตามรายงาน 3B; Contract นี้ยังคงเป็น design baseline และไม่ใช่การอนุมัติใช้ Context ในระบบเกมหรือ Production

## 1. วัตถุประสงค์

เอกสารนี้กำหนดวิธีที่ระบบจะรักษาและส่งต่อความเข้าใจจากเนื้อหาหนึ่งไปยังเนื้อหาถัดไป โดยไม่สับสนระหว่าง:

1. ข้อความที่ถูกพูดหรือเขียนจริง
2. ข้อมูล/ข้อเสนอ/ความเข้าใจที่เกิดขึ้นจากข้อความนั้น
3. สิ่งที่ผู้พูดหรือผู้ฟังแต่ละคนรับรู้
4. บริบทที่อนุญาตให้ส่งต่อไปยัง Turn หรือ Dialogue ถัดไป
5. ความรู้ทั่วไปที่นำไปใช้ซ้ำได้โดยไม่ถือว่าเป็นเหตุการณ์เดิม

เป้าหมายไม่ใช่เพียงเก็บ Transcript หลายประโยค แต่ต้องทำให้ระบบอธิบายได้ว่า **ประโยคใหม่อาศัยข้อมูลใดจากประโยคก่อนหน้า ข้อมูลนั้นมีสถานะอะไร ใครทราบข้อมูลนั้น และเมื่อข้อมูลต้นทางเปลี่ยน เนื้อหาส่วนใดได้รับผลกระทบ**

## 2. ขอบเขตและคำศัพท์

### 2.1 หน่วยเนื้อหา

| หน่วย | ความหมาย |
|---|---|
| Sentence | หน่วยประโยคทางข้อความ/ไวยากรณ์ |
| Utterance | ข้อความที่ถูกผลิตในเหตุการณ์การสื่อสารหนึ่งครั้ง |
| Utterance Segment | ส่วนย่อยของ Utterance ใช้แยกประโยคหรือ clause เมื่อจำเป็น |
| Turn | การมีส่วนร่วมของ Speaker หนึ่งครั้งใน Dialogue; อาจมีหนึ่งหรือหลาย Utterance Segments |
| Dialogue | การสื่อสารที่มีขอบเขต Participants และ Local Context |
| Dialogue Thread | การเชื่อม Dialogue หลายชุดที่มีความสัมพันธ์ต่อเนื่อง |
| Context Item | หน่วยข้อมูลที่ใช้ตีความหรือกำหนดข้อจำกัดให้ข้อความถัดไป |
| Context Bridge | กติกา/บันทึกการเลือกส่ง Context ระหว่างขอบเขต เช่น Dialogue A ไป B |

**ข้อกำหนดสำคัญ:** Turn ไม่จำเป็นต้องเท่ากับหนึ่งประโยคเสมอไป ตัวอย่าง D01-T02 มีการตอบรับและถามเวลาต่อใน contribution เดียว จึงควรถือเป็นหนึ่ง Turn ที่มีหลาย Utterance Segments ได้ หาก fixture ระบุชัด ห้ามแยก/รวม Turn โดยอัตโนมัติจากเครื่องหมายวรรคตอนเพียงอย่างเดียว

### 2.2 สามสิ่งที่ห้ามรวมกัน

- **Transcript:** สิ่งที่ถูกพูด/เขียนจริง รวมข้อความและลำดับเวลา
- **Dialogue State:** ข้อเสนอ คำถาม ข้อเท็จจริง การตัดสินใจ และสถานะที่ระบบอนุมานจาก Turn พร้อม provenance
- **Participant Knowledge State:** สิ่งที่ Participant แต่ละคนรู้ เชื่อ ได้รับแจ้ง หรือยังไม่ทราบ

Transcript ไม่ใช่ Dialogue State โดยตรง และ Dialogue State ไม่ได้แปลว่าทุก Participant รับรู้ข้อมูลทั้งหมดโดยอัตโนมัติ

## 3. แบบจำลอง Context

### 3.1 Context Item

Context Item คือหน่วยข้อมูลที่อาจมีผลต่อการตีความหรือการสร้างข้อความในภายหลัง

ข้อมูลเชิงแนวคิดขั้นต่ำ:

| Field | ความหมาย |
|---|---|
| `context_item_id` | ID คงที่ของ Context Item |
| `kind` | ชนิด เช่น FACT, PROPOSAL, QUESTION, PREFERENCE, CONSTRAINT, DECISION, REFERENT |
| `subject` | สิ่ง/บุคคล/เหตุการณ์ที่ข้อมูลกล่าวถึง |
| `predicate` | ความสัมพันธ์หรือคุณสมบัติ |
| `value` | ค่า/เนื้อหาที่ระบุ |
| `status` | สถานะของข้อมูลตามข้อ 3.2 |
| `scope` | ขอบเขตที่ข้อมูลใช้ได้ |
| `holders` | References ไปยัง Participant Knowledge records โดยแต่ละ record ต้องระบุ participant และ relation (KNOWN_BY / BELIEVED_BY / COMMUNICATED_TO / UNKNOWN_TO); ห้ามใช้เป็น list ของผู้รู้แบบไม่ระบุชนิด |
| `status_evidence_refs` | Context Status Events ที่อธิบายว่าทำไม status ปัจจุบันจึงเป็นค่านั้น |
| `source_refs` | Turn, Utterance Segment หรือแหล่งภายนอกที่รองรับ |
| `initial_context` | Boolean ที่ระบุชัดว่าเป็นข้อมูลตั้งต้นซึ่งไม่มี Dialogue Turn ต้นทาง; หากเป็น true ต้องไม่มี source Turn/Pattern/Segment; หากเป็น false ต้องระบุ source Turn |
| `validity` | ช่วงเวลาหรือ revision ที่ข้อมูลมีผล |
| `confidence` | ความมั่นใจในการตีความ; ห้ามใช้แทน review status |
| `review_status` | NEEDS_REVIEW / REVIEWED / APPROVED / UNVERIFIED ตาม workflow |

Context Item ต้องแยก identity ออกจากข้อความที่แสดงผล เช่น "วันอาทิตย์" ที่ถูกเสนอใน Turn หนึ่งกับ "วันอาทิตย์" ที่ถูกยืนยันในอีก Turn หนึ่งอาจเกี่ยวกับข้อเสนอเดียวกัน แต่เป็นคนละ event/revision ของสถานะ ไม่ควรเขียนทับจนประวัติหายไป

ห้ามปล่อย Context Item ที่ไม่มี provenance โดยไม่ระบุเหตุผล: หากไม่มี source Turn ต้องตั้ง `initial_context=true` อย่างชัดเจน และห้ามแนบ Turn/Pattern/Segment provenance ให้กับ Item ที่ระบุว่าเป็น initial context. `evidence_refs` ของ initial context ยังคงต้องระบุแหล่งข้อมูลตั้งต้นที่ตรวจสอบได้

### Context Status Event

ทุกการเปลี่ยน `status` ต้องมี Status Event ที่ตรวจสอบย้อนกลับได้ อย่างน้อยประกอบด้วย:

- `status_event_id` และ `context_item_id`
- `event_type`: เช่น PROPOSAL_MADE, PROPOSAL_ACCEPTED, PROPOSAL_DECLINED, QUESTION_RAISED, QUESTION_ANSWERED, INFORMATION_PROVIDED, CONSTRAINT_ASSERTED, ACKNOWLEDGEMENT
- `previous_status` และ `new_status` โดย `new_status` ต้องใช้ taxonomy ในข้อ 3.2
- `actor_participant_ids`: ผู้กระทำ/ผู้กล่าวที่มีหลักฐาน
- `source_turn_id`, `source_pattern_id`, and `source_utterance_segment_id` เมื่อมี; หาก candidate มี Segment ที่ระบุชัด ต้องอ้าง Segment ที่รองรับ Event โดยตรง
- `status_scope`: PARTICIPANT_SPECIFIC / COLLECTIVE / SYSTEM_VERIFIED
- `recipient_participant_ids` และ `delivery_status` (NOT_DELIVERED / DELIVERED / ACKNOWLEDGED) เมื่อเป็นการสื่อสาร
- `evidence_refs` และ `policy_version`
- `review_status` เมื่อการตีความต้องผ่านการ review

หาก Status Event เกิดจาก Utterance ให้ actor เริ่มต้นได้จาก Speaker ของ Turn นั้นเท่านั้น; ห้ามอนุมานว่า Addressee หรือ Participant คนอื่นยอมรับ/รับทราบตามไปด้วย การระบุ Addressee เป็น recipient พร้อม delivery evidence อาจบันทึก `communicated_to` ได้ แต่ไม่ยืนยัน `believed_by`; `known_by` ต้องมีหลักฐานตาม policy/Fixture ว่าข้อมูลนั้นรับรู้ได้จริง

หาก Turn มีหลาย Utterance Segments:
- Status Event ที่เกิดจาก Segment ใดต้องระบุ `source_utterance_segment_id` ของ Segment นั้น ไม่ใช่อ้างเพียง Turn รวม
- ต้องระบุ `source_pattern_id` เพื่อให้ Segment ID resolve กลับไปยัง candidate pattern revision ได้
- Segment ที่ตอบรับคำเชิญ, ตั้งคำถาม, ปฏิเสธ หรือเสนอทางเลือกคนละ Segment ต้องสร้าง Event แยกตาม Context Item/intent ที่เปลี่ยน
- การแบ่ง Segment เป็น draft evidence จนกว่าจะ Human review; ระบบห้ามอนุมาน boundary จาก punctuation เพียงอย่างเดียว

`ACCEPTED` แบบ PARTICIPANT_SPECIFIC หมายถึงมีหลักฐานว่าผู้กระทำที่ระบุยอมรับเท่านั้น ไม่ใช่ collective agreement โดยอัตโนมัติ หาก Fixture ต้องการสถานะข้อตกลงร่วม ต้องระบุผู้เกี่ยวข้องที่ต้องยอมรับและมี evidence ครบตามเงื่อนไขนั้น ส่วน `CONFIRMED` ต้องอ้างกติกา/หลักฐานการยืนยันที่ Fixture ระบุ ไม่ใช่เพียงการยืนยันส่งคำตอบของผู้เรียน

### 3.2 สถานะของข้อมูล

สถานะต่อไปนี้อธิบาย lifecycle ของ Context Item ไม่ใช่ผลการประเมินภาษา:

- `ASSERTED`: มีผู้กล่าวอ้าง แต่ยังไม่ยืนยันว่าเป็นข้อเท็จจริงร่วม
- `PROPOSED`: มีการเสนอแผน/ตัวเลือก
- `QUESTIONED`: เป็นคำถามที่ยังรอคำตอบ
- `ANSWERED`: คำถามได้รับคำตอบ/response แล้ว แต่ไม่ได้แปลว่าคำตอบนั้นได้รับการยอมรับหรือยืนยันความจริง
- `ACCEPTED`: ผู้เกี่ยวข้องยอมรับข้อเสนอ/ข้อตกลงตามเงื่อนไขที่ระบุ
- `CONFIRMED`: ได้รับการยืนยันตามหลักฐาน/กติกาของ Fixture
- `DECLINED`: ถูกปฏิเสธ
- `RETRACTED`: ผู้กล่าวถอนข้อความหรือข้อเสนอ
- `SUPERSEDED`: ถูกแทนที่ด้วย revision หรือข้อเสนอใหม่
- `UNRESOLVED`: ยังไม่สามารถสรุปสถานะได้

ประเภทการกระทำ เช่น INFORMATION_PROVIDED หรือ ACKNOWLEDGEMENT เป็น `event_type` ไม่ใช่ Context Item status ใหม่โดยอัตโนมัติ; ให้เลือก status จาก taxonomy ด้านบนและเก็บชนิดการกระทำไว้ใน Status Event

ห้ามเปลี่ยน `PROPOSED` เป็น `CONFIRMED` เพียงเพราะมีข้อความถัดไปกล่าวซ้ำ และห้ามตีความ `ASSERTED` เป็น shared fact โดยไม่พิจารณาผู้พูด แหล่งที่มา และเงื่อนไขของ Fixture

### 3.3 Scope ของ Context

Context Item ต้องมีขอบเขตชัดเจน อย่างน้อยรองรับ:

- `UTTERANCE_LOCAL`: ใช้ตีความภายใน Utterance เดียว
- `TURN_LOCAL`: ใช้ภายใน Turn เดียว
- `DIALOGUE_LOCAL`: ใช้ภายใน Dialogue ปัจจุบัน
- `THREAD_SHARED`: ได้รับการส่งต่ออย่างชัดเจนภายใน Dialogue Thread
- `REUSABLE_KNOWLEDGE_CANDIDATE`: candidate สำหรับความรู้ที่อาจนำไปใช้ในบริบทอื่น แต่ยังไม่ใช่ shared event context

ห้ามมี default ที่ส่ง Context ทุกชนิดไปยังทุก scope

## 4. Participant Knowledge และ Shared Context

ระบบต้องไม่สมมติว่าเมื่อ A พูดข้อมูลหนึ่งแล้ว B และทุกคนใน Thread รู้ข้อมูลนั้นทันที

อย่างน้อยต้องแยก:
- `known_by`: ผู้ที่มีหลักฐานว่ารับรู้ข้อมูล
- `believed_by`: ผู้ที่เชื่อข้อมูลนั้น (ถ้ามีความจำเป็นใน Fixture)
- `communicated_to`: ผู้ที่ได้รับการสื่อสารข้อมูล
- `unknown_to` หรือ `not_established_for`: ผู้ที่ยังไม่มีหลักฐานว่ารับรู้

สำหรับ Pilot ระยะแรกอาจใช้แบบจำลองง่าย: ผู้รับสารที่ระบุใน Turn ได้รับข้อมูลที่สื่อสารชัดเจน แต่ต้องไม่ขยายเป็นผู้ร่วมสนทนาคนอื่นหรือ Dialogue ใหม่โดยอัตโนมัติ

**การมองเห็น Context ไม่เท่ากับ Participant Knowledge:** การอยู่ใน Context Snapshot หรืออยู่ใน recipient scope ของ Context Bridge หมายถึงระบบอนุญาตให้ใช้ข้อมูลนั้นในขอบเขตที่กำหนดเท่านั้น ไม่ใช่หลักฐานว่า Participant ทุกคนได้รับแจ้งหรือรับรู้แล้ว การเปลี่ยน `communicated_to` หรือ `known_by` ต้องมี delivery/communication event ที่ระบุผู้รับและหลักฐานตาม Fixture; การเปลี่ยนเป็น `believed_by` ต้องมีหลักฐานแยกต่างหาก ห้ามอนุมานความเชื่อจากการได้รับข้อมูลเพียงอย่างเดียว

การละประธาน/การอ้างอิงกลับ (anaphora, ellipsis) ต้องอาศัย referent ที่เข้าถึงได้ในบริบทของ Speaker/Listener ณ Turn นั้น ไม่ใช่เพียงมีคำดังกล่าวอยู่ที่ใดก็ได้ใน Transcript

การ resolve referent ต้องใช้เฉพาะ Context Snapshot และ access list ที่ได้รับอนุญาต; ห้าม fallback ไปค้น Transcript. ผลลัพธ์ต้องแยก `RESOLVED`, `NOT_FOUND`, `AMBIGUOUS`, `STALE_REVIEW_REQUIRED` และ `NOT_CURRENT`. หาก candidate มี lifecycle status `DECLINED`, `RETRACTED`, `SUPERSEDED` หรือ `UNRESOLVED` ต้องคืน `NOT_CURRENT` โดยไม่เปิดเผย resolved value; ห้ามนำค่าที่ถูกปฏิเสธ ถอน แทนที่ หรือยังไม่คลี่คลายไปใช้เป็น current referent. การ resolve ค่า `PROPOSED` หรือ `ANSWERED` ต้องคง lifecycle status ไว้และห้ามตีความว่าเป็น `ACCEPTED` หรือ `CONFIRMED` โดยอัตโนมัติ

## 5. Context Snapshot, Delta และ Event History

### 5.1 Snapshot

ก่อนเริ่ม Turn ต้องสร้างหรืออ้างอิง `context_before` ซึ่งเป็น snapshot ของข้อมูลที่ Turn นั้นได้รับอนุญาตให้ใช้ โดยต้องระบุ revision และ source lineage

Snapshot หรือ Snapshot Reference ต้องระบุอย่างน้อย:
- `context_snapshot_id` และ `snapshot_revision`
- `dialogue_id` และ `dialogue_revision`
- `before_turn_id` หรือ event sequence boundary
- Context Item IDs พร้อม status revisions ที่ active ใน snapshot
- Participant Knowledge references ที่ Turn นี้เข้าถึงได้ (อาจเป็นรายการว่างได้)
- Status Event IDs ที่ใช้สร้าง state นี้ และ policy version
- `review_status` / staleness status

ข้อความสรุปแบบ prose เช่น `context_before_turn` ใช้อธิบายให้คนอ่านได้ แต่ไม่แทน Snapshot Reference ที่มี identity/revision ชัดเจน Snapshot ต้องสร้างซ้ำได้จาก initial context + ordered events + policy version เดียวกัน

### 5.2 Delta

หลัง Turn ได้รับการยืนยัน ระบบจึงประมวลผล `context_delta` ซึ่งประกอบด้วย:
- Context Items ที่เพิ่ม
- Context Items ที่เปลี่ยนสถานะ พร้อม Status Event, actor และ evidence
- Context Items ที่ถูกแทนที่/ถอน พร้อมเหตุผลและ source revision
- คำถามที่ตอบแล้วและยังคงค้าง
- การเปลี่ยน Participant knowledge ที่มีหลักฐาน
- แหล่งที่มาและเหตุผลของทุกการเปลี่ยนแปลง

### 5.3 Event-sourced history

ห้ามแก้ Snapshot เก่าทับโดยไม่เหลือประวัติ ให้เก็บ event/revision ของการเปลี่ยนแปลง แล้วสร้าง Snapshot ใหม่จาก event ที่เกี่ยวข้องได้

การคำนวณ Context State ต้อง deterministic ภายใต้ Fixture version, event sequence และ policy version เดียวกัน

## 6. Dependency Model

### 6.1 ชนิดความสัมพันธ์

แยกความสัมพันธ์อย่างน้อยดังนี้:

- `REPLY_TO`: Turn นี้ตอบ/ตอบสนอง Turn ก่อนหน้า
- `DEPENDS_ON_CONTEXT_ITEM`: การตีความหรือความเหมาะสมของ Turn นี้อาศัย Context Item
- `INTRODUCES_CONTEXT_ITEM`: Turn นี้สร้าง/เสนอ Context Item
- `REVISES_CONTEXT_ITEM`: Turn นี้เปลี่ยนสถานะหรือค่า Context Item เดิม
- `REFERS_TO_ENTITY`: ข้อความนี้อ้างอิงบุคคล/สิ่ง/เหตุการณ์เดิม
- `BRIDGES_DIALOGUE`: Dialogue หนึ่งส่งข้อมูลบางส่วนไปอีก Dialogue ผ่าน Context Bridge
- `DERIVED_FROM`: ข้อมูลหนึ่งถูกสกัด/แปลงจากอีกข้อมูลหนึ่ง

การมี `REPLY_TO` ไม่ได้แปลว่าขึ้นต่อกันทุกมิติ ตัวอย่างเช่น การขอบคุณอาจตอบ Turn ก่อนหน้า แต่ไม่จำเป็นต้องขึ้นกับรายละเอียดทุก Context Item ใน Turn นั้น

### 6.2 Dependency declaration

Turn หรือ Utterance Segment ที่ต้องใช้บริบทต้องระบุ Context Item IDs หรือ dependency selectors ที่ชัดเจน ห้ามพึ่งการค้นหา keyword ใน Transcript เป็นกลไกตัดสินเพียงอย่างเดียว

ระบบอาจแสดง candidate dependencies เพื่อช่วยผู้เขียน Fixture แต่ต้อง review ก่อนเป็น normative dependency

## 7. การแก้ไขย้อนหลังและการคำนวณ Staleness

### 7.1 หลักการ

เมื่อแก้ Turn ก่อนหน้า ไม่ควร invalidate ทุก Turn หลังจากนั้นโดยอัตโนมัติ และไม่ควรปล่อยให้ Turn ที่พึ่งข้อมูลที่เปลี่ยนแปลงยังคงดูเหมือนผ่านการยืนยันแล้ว

ใช้ dependency impact analysis:

1. ระบุ Context Items/Events ที่เปลี่ยนจาก revision เดิม
2. ค้นหา Turn และ Context Bridges ที่อ้างอิง item/event เหล่านั้น
3. คำนวณผลกระทบแบบ transitive ตาม dependency graph
4. ทำเครื่องหมายเฉพาะ downstream nodes ที่ได้รับผล
5. หาก dependency ไม่ชัดหรือคำนวณผลกระทบไม่ได้ ให้ทำเครื่องหมาย `STALE_REVIEW_REQUIRED` แบบ conservative
6. เก็บ revision เก่าและผลการประเมินเดิมไว้เป็นประวัติ ห้ามลบทิ้ง

### 7.2 Staleness statuses

- `CURRENT`: ยังอ้างอิง Context revision ที่ใช้งานอยู่
- `STALE`: dependency ที่อ้างอิงเปลี่ยนแล้ว จึงต้องสร้าง/ตรวจใหม่
- `STALE_REVIEW_REQUIRED`: ไม่สามารถพิสูจน์ได้ว่าปลอดผลกระทบ
- `RECONFIRMED`: ผ่านการตรวจใหม่หลังการเปลี่ยนแปลง

Stale ไม่ได้แปลว่าภาษาผิด แต่หมายถึงหลักฐานบริบทเดิมอาจใช้ไม่ได้แล้ว

### 7.3 ตัวอย่าง D03 — เปลี่ยนวันนัด

- D03-T01 เสนอวันเสาร์
- D03-T02 ปฏิเสธวันเสาร์และเสนอวันอาทิตย์
- D03-T03 ยอมรับวันอาทิตย์

ถ้าแก้ T02 ให้เสนอวันจันทร์แทน:
- Context Item ของวันอาทิตย์เดิมถูก supersede
- Context Item ของวันจันทร์ถูกสร้าง/เสนอ
- T03 ที่อ้างอิงวันอาทิตย์ต้องเป็น STALE
- Turn อื่นที่ไม่อ้างอิง proposal นี้ไม่จำเป็นต้อง stale
- Dialogue State ต้องสร้างจาก revision ใหม่โดยไม่ลบประวัติเดิม

## 8. Dialogue Thread และ Context Bridge

### 8.1 Dialogue boundary

แต่ละ Dialogue มี local context, participants, transcript, state history และ revision ของตนเอง การอยู่ใน Thread เดียวกันไม่ได้ทำให้ local context ทั้งหมดกลายเป็น context ร่วมโดยปริยาย

### 8.2 Context Bridge record

ข้อมูลขั้นต่ำ:

| Field | ความหมาย |
|---|---|
| `context_bridge_id` | Stable ID |
| `source_dialogue_id` / `source_revision` | Dialogue ต้นทางและ revision |
| `target_dialogue_id` / `target_revision` | Dialogue ปลายทางและ revision |
| `selected_context_item_ids` | Items ที่อนุญาตให้ส่งต่อ |
| `excluded_context_item_ids` | Items ที่ตั้งใจไม่ส่งต่อ |
| `transformation` | วิธีแปลง/สรุป เช่น exact carry, summarized, participant handoff |
| `recipient_scope` | ผู้/บทบาทที่ได้รับอนุญาตให้เข้าถึง Context ใน Dialogue ปลายทาง; ไม่ใช่หลักฐานว่าได้รับแจ้งแล้ว |
| `knowledge_transfer` | NONE / DELIVERED / ACKNOWLEDGED พร้อม participant-level evidence เมื่อมี |
| `reason` | เหตุผลที่เชื่อม |
| `source_refs` | Provenance ของแต่ละ item |
| `review_status` | สถานะการตรวจ Bridge |

Bridge ต้องไม่ส่งข้อมูลที่ไม่มีสิทธิ์หรือไม่มีเหตุผลให้ส่งต่อ และต้องไม่เปลี่ยนข้อเสนอเป็นข้อตกลงเพียงเพราะถูกย้ายไป Dialogue ใหม่ การอนุญาตให้ปลายทางเข้าถึง Context ไม่ได้เปลี่ยน Participant Knowledge โดยอัตโนมัติ; หากต้องการส่งต่อความรู้ ต้องมี delivery event แยกและระบุ recipient แต่ละราย ส่วนการ ACKNOWLEDGED ต้องมีหลักฐานการรับทราบตาม Fixture

### 8.3 ประเภทการเชื่อม

- `CONTINUATION`: เหตุการณ์/แผนเดิมดำเนินต่อ
- `HANDOFF`: ส่งต่อข้อมูลให้ Participant หรือกลุ่มใหม่
- `REFERENCE_ONLY`: อ้างอิง Dialogue เก่า แต่ไม่ย้าย Local Context มาเป็น Context ปัจจุบัน
- `BRANCH`: ทดลองทางเลือกจาก revision เดิม
- `SUMMARY_TRANSFER`: ส่งต่อเฉพาะสาระที่สรุปแล้ว โดยคง source mapping

ประเภทเหล่านี้เป็น relationship semantics ไม่ใช่การตัดสินว่าเนื้อหาภาษาถูกต้อง

## 9. Context Carry-forward เทียบกับ Reusable Knowledge

| ประเด็น | Context Carry-forward | Reusable Knowledge |
|---|---|---|
| ความหมาย | ข้อมูลจากเหตุการณ์/บทสนทนาเดิมที่ยังเกี่ยวข้อง | ความรู้หรือ pattern ที่อาจใช้กับเหตุการณ์อื่น |
| ตัวอย่าง | นัดเดิมถูกเลื่อนจากเสาร์เป็นอาทิตย์ | รูปแบบการเสนอวันทางเลือก |
| มี Participant/เวลาเฉพาะหรือไม่ | โดยทั่วไปมี | ไม่จำเป็น |
| ส่งต่ออัตโนมัติหรือไม่ | ไม่ส่งข้าม Dialogue หากไม่มี Bridge | ไม่ยกระดับเป็นความรู้อนุมัติโดยอัตโนมัติ |
| หลักฐาน | Source Turn/Context Item/Bridge | Source examples, reviewer, generalization scope |
| ความเสี่ยง | บริบทเก่ารั่วไปสถานการณ์ใหม่ | สรุปกฎทั่วไปจากตัวอย่างเดียว |

การสกัด Knowledge Candidate จากหลาย Dialogue เป็นขั้นตอนแยก ต้องมี provenance, scope, counterexamples/limitations เมื่อมี และ human review ก่อนเป็น Approved Reusable Knowledge

## 10. Turn-level Context Contract

ก่อนเริ่ม Turn:
- ต้องรู้ Dialogue ID และ revision
- ต้องระบุ Speaker/Addressee
- ต้องมี Context Snapshot หรือ reference ที่ resolve ได้
- ต้องระบุ intent และ dependencies ที่เกี่ยวข้อง
- ต้องแยก known facts, proposals, open questions และ constraints

หลังยืนยัน Turn:
- เก็บ transcript/utterance output ตามเดิม
- สร้าง Context Delta จาก state updates ที่ Fixture อนุญาต
- บันทึก provenance ทุก update
- ปรับ Participant knowledge เฉพาะเมื่อมีหลักฐาน
- คำนวณ dependency/staleness สำหรับ Turn ถัดไป

หาก Turn ไม่สมบูรณ์หรือ Unverified:
- เก็บ construction state ได้ตามขอบเขต session
- ห้าม apply state updates ที่ต้องอาศัยการยืนยัน
- ห้ามสร้างข้อเท็จจริงใหม่จาก token sequence ที่ยังไม่ผ่านเงื่อนไข
- แยก evaluation status ออกจาก context lifecycle status

## 11. ข้อกำหนดทดสอบ MC-19 ถึง MC-25

| Test ID | Setup / action | Expected result |
|---|---|---|
| MC-19 | Turn ใหม่ใช้ referent ที่ถูกแนะนำก่อนหน้า | Resolve ได้จาก Context Snapshot ที่เข้าถึงได้ ไม่ใช่ค้น Transcript อย่างเดียว |
| MC-20 | สร้าง Context Bridge ที่เลือกส่งต่อเพียงบาง Context Items | ส่งเฉพาะรายการที่เลือก พร้อม provenance; recipient scope ให้สิทธิ์เข้าถึงแต่ไม่เพิ่ม known_by/communicated_to หากไม่มี delivery event |
| MC-21 | เปิด Dialogue ใหม่โดยไม่มี Bridge | ไม่มี Local Context เก่ารั่วเข้ามา |
| MC-22 | แก้ Context Item ที่ Turn ภายหลังอ้างอิง | ทำ stale เฉพาะ dependency descendants ที่ได้รับผล; เก็บ revision เดิม |
| MC-23 | เชื่อม Dialogue B กับ A ด้วย Bridge | B เข้าถึงเฉพาะ selected context และรักษาสถานะ PROPOSED/CONFIRMED เดิม; Participant Knowledge เปลี่ยนเฉพาะผู้รับที่มี delivery/acknowledgement evidence; status transition ต้องรักษา actor/scope/evidence |
| MC-24 | Dialogue ใหม่ reuse Knowledge Candidate แต่ไม่ carry-forward event context | ไม่มีการนำวัน/สถานที่/Participant จากเหตุการณ์เดิมไปใช้เป็นข้อเท็จจริง |
| MC-25 | สร้าง Dialogue Thread ที่มี branch | แต่ละ branch มี parent revision ชัดเจนและแก้ไขแยกกันได้ |

### Additional invariants

1. Context State สามารถสร้างซ้ำได้จาก initial context + ordered events + policy version
2. ไม่มี Context Item ที่ไม่มี provenance หรือระบุว่าเป็น initial context
3. Context Bridge ต้องระบุ source และ target revision
4. การเปลี่ยน status ไม่ลบ historical status
5. Unverified linguistic evaluation ไม่กลายเป็น context fact
6. Context status transition ทุกครั้งมี Status Event ที่ trace ไปยัง actor และ source evidence; participant-specific acceptance ไม่กลายเป็น collective agreement
7. Stale ไม่เท่ากับ linguistically wrong
8. Dialogue ใหม่ไม่ inherit Local Context โดยไม่มี Bridge
9. Knowledge reuse ไม่ทำให้ event context ถูก import โดยปริยาย
10. Context visibility/recipient scope ไม่เท่ากับ communicated_to, known_by หรือ believed_by
11. Bridge delivery และ participant acknowledgement ต้องมีหลักฐานแยกจากการสร้าง Bridge
12. ACCEPTED/CONFIRMED status ต้องมี Status Event ระบุ actor, scope และ evidence; ห้ามขยาย participant-specific acceptance เป็น collective agreement

## 12. ค่าเริ่มต้นที่เสนอเพื่อปิด Review Gates ของ MC-1

เพื่อให้เดินหน้าการออกแบบได้โดยไม่ทำให้ข้อมูลเดิมเสียหาย เสนอค่าเริ่มต้นดังนี้:

| Review gate จาก MC-1 | ค่าเริ่มต้นที่เสนอ | เหตุผล/ผลกระทบ |
|---|---|---|
| Turn เท่ากับหนึ่งประโยคหรือไม่ | Turn คือ contribution; รองรับหลาย Utterance Segments เมื่อ Fixture ระบุ | รักษารูปแบบ D01-T02 โดยไม่บังคับ split |
| ภาษาญี่ปุ่น D01–D03 | คง NEEDS_REVIEW จน Human review | ไม่แอบอนุมัติภาษาจากการออกแบบระบบ |
| Character inventory | สร้างหลัง pattern review จาก curated blueprint | ไม่ทำ token inventory จากข้อความ draft โดยตรง |
| Prior-turn revision | Dependency-intersection invalidation; unknown impact = STALE_REVIEW_REQUIRED | ไม่ invalidate เกินจำเป็นและไม่ปล่อย stale ผ่าน |
| Persistence | In-memory session สำหรับ Pilot | สอดคล้อง non-goal เรื่อง persistent player data |
| Mode switching | รองรับ switch ใน unfinished turn โดยรักษา instance IDs; ทดสอบ replay แยกเพิ่มได้ | ทั้งสอง mode ใช้ shared inventory/output contract |

ค่าเริ่มต้นเหล่านี้เป็นข้อเสนอที่ conservative และย้อนกลับได้ ไม่เปลี่ยน fixture หรือ production contracts

## 13. สิ่งที่ยังไม่อนุญาต

- ยังไม่สร้าง Context Engine runtime หรือฐานข้อมูล
- ยังไม่สร้าง Dialogue Thread UI
- ยังไม่เปลี่ยน Pilot JSON ให้เป็น approved fixture
- ยังไม่สร้าง Character Token inventory จากภาษาที่ NEEDS_REVIEW
- ยังไม่สร้าง Knowledge Engine หรือ auto-generalization
- ยังไม่ทำ Dialogue-to-Article transformation (เป็น ECP-MC-2C)
- ยังไม่สร้าง Engine Adapter runtime หรือ Importer/Exporter (เป็น ECP-MC-2B)
- ไม่แก้ Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, CTF, Player Data, `app.py`, `gameplay_test_app.py`, `prototype_app.py`
- ไม่เริ่ม CT-5 และไม่ merge/deploy

## 14. Acceptance Criteria ของ ECP-MC-2A

- [ ] Transcript, Dialogue State และ Participant Knowledge แยกจากกัน
- [ ] Context Item มี identity, type, status, scope และ provenance
- [ ] Context Snapshot/Delta มี revision และสร้างซ้ำได้
- [ ] Dependencies ระบุเป็น relation ไม่พึ่ง transcript search อย่างเดียว
- [ ] Revision impact ใช้ dependency intersection และ conservative fallback
- [ ] Context Bridge เลือก items และ recipient scope ได้
- [ ] Dialogue Thread ไม่ทำให้ Local Context รั่วข้าม Dialogue
- [ ] Knowledge Reuse แยกจาก event-context carry-forward
- [ ] MC-19–MC-25 มี setup, expected result และ evidence ที่ตรวจได้
- [ ] ค่าเริ่มต้นของ MC-1 review gates ถูกบันทึกโดยไม่อนุมัติเนื้อหาภาษาที่ยังไม่ review
- [ ] ไม่มี production/gameplay/CTF files ถูกแก้

**Exit condition:** ECP-MC-2A พร้อมให้ review เมื่อ Context Contract, dependency semantics, bridge semantics และ test cases ครบถ้วน; การผ่านเอกสารนี้ยังไม่อนุญาตให้สร้าง runtime implementation.


## 15. O-01 / O-02 Design Closure — 2026-12-02

**Status:** O-01 and O-02 CLOSED_FOR_DESIGN. Runtime acceptance remains pending.

### O-01 — Normative Context Snapshot rules
- Snapshot is an immutable, revisioned derived artifact.
- Deterministic inputs are ordered event IDs/revisions, parent Snapshot revision where applicable, explicit policy version and explicit parameters only. Clock time, hidden ambient state and unordered iteration MUST NOT affect semantic output.
- Event order uses stable sequence/causal order. Duplicate event IDs are idempotent. Missing, malformed, unknown or causally inconsistent events yield incomplete/error, never silent repair.
- A late event creates a new Snapshot revision; prior revisions remain immutable. RG-04 controls selective staleness.
- Retain last valid Snapshot on failed recomputation. Uncertain downstream impact becomes STALE_REVIEW_REQUIRED.

### O-02 — Normative actor and scope rules
- Every state-changing Status Event identifies actor, action, target, scope, evidence, source Turn/Segment and resulting transition.
- Authored/uttered, addressed, delivered, acknowledged, known, believed, accepted and confirmed are distinct relations.
- Knowledge is participant-specific. Dialogue membership does not imply shared knowledge.
- Delivery does not imply acknowledgement/knowledge/belief/acceptance; acknowledgement does not imply belief/acceptance; learner confirmation does not imply linguistic approval.
- Missing actor/target/scope/evidence prevents transition. Dialogue/thread-wide propagation requires an explicit Context Bridge with selected items, recipients, evidence and revision.
- Failure preserves the source event and reports validation issues; it never promotes a global knowledge flag.

**Verification boundary:** O01/O02 tests remain specified, not executed. MC-2A runtime acceptance requires deterministic replay, malformed/late event tests, multi-participant scope tests and recovery evidence.