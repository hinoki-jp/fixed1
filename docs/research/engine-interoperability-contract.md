# ECP-MC-2B — Engine Interoperability and Exchange Contract

**สถานะ:** APPROVED WITH CONDITIONS — design baseline only; implementation not authorized  
**Workstream:** ECP Multi-Sentence Composition
**Project Owner decision:** APPROVED WITH CONDITIONS — 2026-12-02  
**Branch:** `study/japanese-example-corpus-pipeline`  
**ขอบเขต:** การเชื่อม ถอด เปลี่ยน เชื่อมใหม่ และแลกเปลี่ยนข้อมูลระหว่าง Engines  
**ความสัมพันธ์:** ขยาย Technical Architecture และ ECP-MC-2A; ไม่ใช่ runtime implementation หรือ production integration approval

---

## ตัวอย่างการทำงานของเครื่องมือแลกเปลี่ยนข้อมูล

เครื่องมือ Interoperability ทำหน้าที่เป็นตัวกลางระหว่าง Engine ต้นทางกับ Engine ปลายทาง โดยทั้งสองฝั่งตกลงรูปแบบ Canonical Contract และความสามารถผ่าน Adapter Manifest ก่อนส่งข้อมูล

**ตัวอย่างเส้นทาง:** 3A/3B สร้างข้อมูล Composition และ Dialogue → Source Adapter สร้าง Canonical Package → Target Adapter ตรวจสอบ Package → ออกรายงานผล

ข้อมูลที่ส่งอาจประกอบด้วย Character Token instances, Reconstruction/Submission, Dialogue Turns, Context Items, Status Events และ provenance ตาม Entity types ที่ Adapter ประกาศรองรับ

**ผลลัพธ์ที่คาดหวัง:** Engine ปลายทางรับข้อมูลได้โดยไม่ต้องรู้โครงสร้างภายในของ Engine ต้นทาง และยังตรวจกลับได้ว่าแต่ละ Entity มาจากที่ใด ใช้ revision ใด และมีสถานะ Review/Evaluation อย่างไร หากปลายทางรองรับข้อมูลบางชนิดไม่ได้ ต้องรายงาน Loss หรือปฏิเสธการนำเข้า ไม่ทิ้งข้อมูลเงียบ ๆ

**สถานะตัวอย่างในปัจจุบัน:** 3D มี In-memory research adapters ที่ทดสอบ export, validate-only และ append-as-new แล้ว ตัวอย่างนี้ยังไม่ใช่การเชื่อมต่อ Engine จริงผ่าน Network หรือฐานข้อมูลถาวร รายชื่อ Engine ในเอกสารนี้เป็นตัวอย่างของขอบเขตที่อาจเชื่อมได้ ไม่ได้ยืนยันว่าทุกตัวมี implementation หรือ Adapter พร้อมใช้งาน

## 1. เป้าหมายและหลักการ

ระบบต้องนำข้อมูลจาก Engine หนึ่งไปใช้อีก Engine ได้โดยไม่ต้องให้ Engine ปลายทางรู้ internal class, database schema, file layout หรือ runtime ของ Engine ต้นทาง

หลักการบังคับ:

1. **Canonical contract first:** เชื่อมผ่านสัญญาข้อมูลกลาง ไม่เชื่อมผ่าน internal implementation โดยตรง
2. **Adapter isolation:** Engine-specific behavior อยู่ใน Adapter ไม่รั่วเข้าข้อมูลกลางโดยไม่จำเป็น
3. **Capability honesty:** Engine ต้องประกาศสิ่งที่ทำได้จริง และห้ามแสร้งรองรับ capability ที่ไม่มี
4. **Portable identity:** รักษา Canonical IDs และ provenance แม้ Local IDs ของแต่ละ Engine ต่างกัน
5. **Explicit mutation:** การ import ที่เปลี่ยนข้อมูลต้องระบุ mode และ scope; default ต้องไม่ overwrite
6. **Loss transparency:** การแปลงที่สูญเสีย field, relation, semantics หรือ fidelity ต้องรายงาน
7. **Versioned evolution:** เปลี่ยน contract ผ่าน version และ migration ที่ตรวจสอบได้
8. **No silent coupling:** การถอดหรือเปลี่ยน Engine ต้องไม่ทำให้ข้อมูลของ Engine อื่นเสียหาย
9. **No hidden authority:** การ import ข้อมูลไม่ได้ทำให้เนื้อหากลายเป็น Approved หรือ Accepted Answer โดยอัตโนมัติ

## 2. ขอบเขตของ Engine และ Adapter

### 2.1 Engine

Engine เป็นหน่วยรับผิดชอบงานหนึ่งด้าน มี data ownership, contract และ lifecycle ของตนเอง ตัวอย่างขอบเขตที่อาจเชื่อมในอนาคต:

- Sentence / Composition Engine
- Dialogue / Context Engine
- Dictionary Engine
- Reusable Knowledge Engine
- Evaluation / Review Engine
- Document / Article Composition Engine
- Player Data หรือ Game Engine เฉพาะเมื่อได้รับอนุมัติในอนาคต

รายการนี้เป็นตัวอย่างการแบ่งความรับผิดชอบ ไม่ใช่การยืนยันว่าทุก Engine มี implementation อยู่แล้ว

### 2.2 Adapter

Adapter เป็น boundary component ที่แปลงระหว่าง Canonical Exchange Contract กับ interface ของ Engine เป้าหมาย

Adapter รับผิดชอบ:
- contract negotiation และ capability declaration
- input/output mapping
- identity mapping ระหว่าง canonical และ local IDs
- validation ก่อนส่งข้อมูลเข้า Engine
- error normalization
- provenance preservation
- loss/limitation reporting
- operation lifecycle และ retry safety ตาม capability ที่ประกาศ

Adapter **ห้าม**:
- เปลี่ยนความหมายของข้อมูลโดยไม่บันทึก transformation
- ลดสถานะ NEEDS_REVIEW/UNVERIFIED ให้เป็น APPROVED
- ทิ้ง field หรือ relation ที่ไม่รองรับโดยไม่รายงาน
- สร้าง local data แล้วอ้างว่าเป็น canonical source โดยไม่มี provenance
- เข้าถึงฐานข้อมูลภายในของ Engine อื่นโดยตรง

## 3. Canonical Entity และ Identity

### 3.1 Canonical Identity

Entity ที่แลกเปลี่ยนต้องมี canonical identity ที่ไม่ขึ้นกับ Engine เจ้าของข้อมูล

แนวคิด field:
- `canonical_id`: stable ID ใน exchange domain
- `entity_type`: ชนิดข้อมูล
- `owner_namespace`: namespace ที่ออก canonical ID
- `origin_engine`: Engine ต้นทาง (ถ้ามี)
- `local_id_mappings`: mapping ไปยัง Local IDs ที่รู้จัก
- `revision_id`: revision ที่ระบุเนื้อหา ณ เวลาส่งออก

Canonical ID ต้องไม่ถูกสร้างจากข้อความที่มองเห็นเพียงอย่างเดียว เพราะเนื้อหาซ้ำกันได้แต่เป็นคนละ instance หรือคนละเหตุการณ์

### 3.2 Local ID Mapping

Mapping record ต้องระบุ:
- canonical_id
- engine_id
- local_id
- mapping_status (ACTIVE / HISTORICAL / UNRESOLVED / CONFLICT)
- first_seen / last_verified (ถ้ามี)
- source package หรือ operation ที่สร้าง mapping

Local ID ของ Engine หนึ่งห้ามใช้แทน canonical_id ใน package ที่ส่งต่อไป Engine อื่น

### 3.3 Scoped Instance Identity

Canonical identity ใช้กับ Entity ที่ต้องอ้างอิงข้าม Engine/Package ส่วน Instance ID บางชนิดมีขอบเขตจำกัดและห้ามยกระดับเป็น global canonical identity โดยอัตโนมัติ ตัวอย่างสำคัญคือ Character Token Instance ใน MC-2D:

- `character_instance_id` เป็น instance identity ที่ไม่ซ้ำภายใน session + fixture revision ตาม MC-2D
- `source_blueprint_id` และ `source_item_id` ระบุแหล่งกำเนิดที่มีความหมายคงที่กว่า instance ที่ถูกสร้างขึ้นใน session
- เมื่อ export session snapshot ให้เก็บ instance IDs เป็น scoped IDs พร้อม scope descriptor และ mapping กลับไปยัง blueprint/source item; ห้ามอ้างว่า instance ID เดิมเป็น canonical ID ข้าม session
- Grapheme ที่มองเห็นเหมือนกันแต่เป็นคนละ instance ต้องคงเป็นคนละ mapping record ห้าม deduplicate ด้วย text
- เมื่อนำเข้าอีก Engine/Session ปลายทางอาจสร้าง local instance IDs ใหม่ได้ แต่ต้องเก็บ source scoped ID, source scope, canonical/source mapping และ provenance เพื่อให้ตรวจสอบย้อนกลับได้

กฎนี้ไม่จำกัดเฉพาะ Character Token; entity ประเภท session-local อื่นต้องประกาศ scope และ mapping semantics เช่นเดียวกัน

### 3.4 References และ Dependency Closure

Export ต้องแยก:
- entities ที่ผู้ใช้เลือกโดยตรง
- entities ที่ต้องแนบเพิ่มเพื่อให้ references สมบูรณ์ (dependency closure)
- external references ที่ไม่รวมข้อมูลจริง
- unresolved references

ห้ามขยาย export scope ไปยังข้อมูลส่วนตัวหรือข้อมูลที่ไม่เกี่ยวข้องโดยปริยาย หาก reference อยู่นอก scope ให้บันทึกเป็น external/unresolved reference พร้อมเหตุผล

## 4. Adapter Manifest และ Capability Negotiation

### 4.1 Adapter Manifest

Adapter ต้องประกาศอย่างน้อย:

| Field | ความหมาย |
|---|---|
| `engine_id` | stable Engine identifier |
| `engine_version` | version ของ Engine |
| `adapter_id` | stable Adapter identifier |
| `adapter_version` | version ของ Adapter |
| `supported_contracts` | contract/schema versions ที่รองรับ |
| `capabilities` | operations ที่รองรับจริง |
| `entity_types_read` | entity types ที่อ่านได้ |
| `entity_types_write` | entity types ที่เขียนได้ |
| `preservation_features` | identity, provenance, revisions, relations ที่รักษาได้ |
| `known_limitations` | ข้อจำกัดที่ทราบ |
| `migration_support` | migrations ที่รองรับ |

### 4.2 Capability Set

ใช้ capability names ที่มีความหมายชัด เช่น:

- `read`
- `create`
- `update`
- `delete` (ต้องประกาศแยกและไม่ถือว่ามีโดยปริยาย)
- `validate`
- `compose`
- `resolve_context`
- `export`
- `import_validate_only`
- `import_merge`
- `import_append_as_new`
- `import_replace_scoped`
- `preserve_provenance`
- `preserve_revisions`
- `preserve_relations`

Capability ต้องประกาศเป็นราย entity type ได้ด้วย เช่น Adapter อาจ export Dialogue ได้ แต่ import Dialogue ไม่ได้

### 4.3 Negotiation

ก่อน Connect หรือ Import:
1. อ่าน Adapter Manifest
2. ตรวจ contract/schema compatibility
3. ตรวจ entity type และ operation ที่ต้องใช้
4. ตรวจ preservation requirements
5. สรุป incompatibilities และ expected losses
6. ให้ผู้เรียกตัดสินใจเมื่อมี breaking incompatibility หรือ loss ที่มีนัยสำคัญ

ห้ามเริ่ม operation แบบเขียนข้อมูล หาก negotiation ยังไม่ผ่าน

## 5. Connection Lifecycle

### 5.1 Connect

ผลลัพธ์ต้องมี:
- connection_id
- engine_id / adapter_id / versions
- negotiated contract version
- granted capabilities
- limitations
- connection status

Connect ไม่ได้แปลว่าอนุญาตให้ import หรือแก้ข้อมูล ต้องตรวจ capability และ operation scope แยกต่างหาก

### 5.2 Disconnect

Disconnect ต้อง:
- หยุดการส่ง operation ใหม่
- จัดการ in-flight operation ตาม policy (complete, cancel หรือ mark uncertain)
- เก็บ operation receipt ที่จำเป็น
- ไม่ลบ canonical data, export package หรือ ID mappings
- ระบุว่ามี operation ที่ผลลัพธ์ยังไม่แน่นอนหรือไม่

### 5.3 Replace

การ Replace Adapter:
1. ตรวจ Adapter ใหม่ก่อนถอดตัวเดิม
2. เปรียบเทียบ contract, capabilities และ preservation features
3. สร้าง migration/mapping plan
4. รายงานข้อมูลหรือ operation ที่ Adapter ใหม่ไม่รองรับ
5. ยืนยันการเปลี่ยน connection
6. เก็บ historical mapping ของ Adapter เดิม

ห้ามลบ mapping เดิมเพื่อให้ Adapter ใหม่ดูเหมือนเป็นเจ้าของข้อมูลเดิม

### 5.4 Reconnect

Reconnect ต้องตรวจ versions และ capabilities ใหม่เสมอ ห้ามสมมติว่า connection ใหม่เหมือน connection เดิม หาก Engine เปลี่ยน version ระหว่าง disconnect ให้ใช้ compatibility negotiation ใหม่

### 5.5 Failure และ Retry

Operation ที่ timeout หรือ connection ขาดต้องมีสถานะ `UNKNOWN_OUTCOME` หากพิสูจน์ไม่ได้ว่า Engine ปลายทางรับ operation ไปแล้วหรือไม่

Retry ที่อาจสร้างข้อมูลซ้ำต้องใช้ idempotency key หรือ reconciliation ก่อน ห้าม retry create operation แบบ blind

## 6. Canonical Exchange Package

### 6.1 Package Layout

โครงสร้างเชิงตรรกะที่เสนอ:

```
exchange-package/
  manifest.json
  entities/
    content/
    context/
    knowledge/
    documents/
  relations/
  provenance/
  revisions/
  mappings/
  validation/
    validation-report.json
    loss-report.json
    unresolved-references.json
```

รูปแบบไฟล์จริงอาจเป็น JSON bundle, directory archive หรือ container format ในอนาคต แต่ semantics ต้องไม่ขึ้นกับ container

### 6.2 Manifest

Manifest ต้องมี:
- package_id
- package_format_version
- canonical_contract_version
- created_at
- producer_engine / adapter / version
- export_scope
- included_entity_ids
- scoped_instance_ids และ scope descriptors เมื่อ package มี session-local instances
- dependency_closure
- external_references
- required_capabilities (ถ้ามี)
- provenance_policy
- integrity metadata/checksums (เมื่อกำหนด format จริง)

### 6.3 Extension Fields

Engine-specific extension ต้องอยู่ใน namespace ที่ระบุเจ้าของ เช่น `extensions.<engine_namespace>` และต้องไม่ชนกับ canonical fields

หาก Engine ปลายทางไม่รู้จัก extension:
- เก็บไว้แบบ opaque ได้เมื่อ contract อนุญาต
- หรือรายงาน loss ว่าไม่สามารถ preserve ได้
- ห้ามตีความ extension เองหรือทิ้งเงียบ ๆ

## 7. Import Modes และ Conflict Policy

### 7.1 Modes

| Mode | ผลที่ต้องการ | Mutation |
|---|---|---|
| `VALIDATE_ONLY` | ตรวจ package, references, compatibility และ loss | ไม่มี |
| `MERGE` | รวม entities ที่เข้ากันได้ โดยไม่ overwrite แบบเงียบ | มี เฉพาะเมื่อผ่าน conflict policy |
| `APPEND_AS_NEW` | สร้าง entity ใหม่และรักษา source reference ไปยังต้นฉบับ | มี |
| `REPLACE_SCOPED` | แทนที่ scope ที่ระบุอย่างชัดเจน | มีความเสี่ยงสูง ต้องยืนยันและมี rollback plan |

Default ที่เสนอคือ `VALIDATE_ONLY` เสมอ การ Import แบบเขียนข้อมูลต้องระบุ mode, scope และ conflict policy ชัดเจน

### 7.2 Conflict Types

อย่างน้อย:
- canonical ID collision
- local ID collision
- same ID with different revision/content
- incompatible entity type
- missing dependency
- unsupported required field
- conflicting provenance
- incompatible schema version
- stale source revision

### 7.3 Conflict Resolution

ค่าเริ่มต้นเมื่อพบ conflict คือ `ABORT_WITH_REPORT` สำหรับ transaction ที่มี mutation

ทางเลือกที่อาจกำหนดในอนาคต:
- keep destination
- keep incoming as new revision
- append incoming as new entity
- manual resolution mapping

ห้ามเลือก overwrite หรือ merge แบบ last-write-wins โดยปริยาย

## 8. Transaction, Idempotency และ Rollback

Import ที่เปลี่ยนข้อมูลควรทำเป็น staged operation:

1. package validation
2. compatibility negotiation
3. reference and dependency resolution
4. conflict preview
5. planned mutation generation
6. explicit confirmation
7. commit
8. post-commit verification
9. operation receipt

หาก Engine รองรับ transaction ให้ commit แบบ atomic ภายในขอบเขตที่ประกาศ หากไม่รองรับ ต้องประกาศข้อจำกัดและใช้ compensating actions หรือ rollback strategy ที่ตรวจสอบได้

ทุก write operation ต้องมี operation_id และ idempotency key ตามความสามารถของปลายทาง

Rollback ต้องสร้าง revision/event ใหม่เพื่อย้อนผล ไม่ลบประวัติ operation ที่เคยเกิดขึ้น

## 9. Versioning และ Migration

ต้องแยก version อย่างน้อย:
- package format version
- canonical entity schema version
- adapter contract version
- Engine version
- Adapter version
- migration policy version

Migration ต้อง:
- ระบุ source/target versions
- มี deterministic mapping เมื่อทำได้
- รายงาน fields/relations ที่เปลี่ยนหรือหาย
- รักษา original package แบบ immutable
- สร้าง migration report
- ห้ามอ้าง semantic equivalence หากพิสูจน์ไม่ได้

Backward/forward compatibility ต้องประกาศเป็นราย contract ไม่สรุปจากเลข version อย่างเดียว

## 10. Validation และ Loss Report

Validation แยกอย่างน้อย:
- syntax/package integrity
- schema compatibility
- identity/mapping integrity
- graph/reference integrity
- provenance and revision preservation
- capability compatibility
- semantic transformation limitations
- import conflict analysis

Loss Report ต้องระบุ:
- entity/field/relation ที่ได้รับผล
- ประเภท loss (omitted, transformed, unresolved, downgraded, unsupported)
- เหตุผลและ Adapter version
- ความรุนแรง/ผลต่อการใช้งาน
- วิธีลดผลกระทบหรือการแก้ไขด้วยมือ (ถ้ามี)

ห้ามใช้คำว่า loss-free หากมีข้อมูลที่ไม่สามารถ round-trip ได้ครบ

## 11. Operation Result Contract

ทุก operation ควรคืนผลในรูปแบบเดียวกัน:

- operation_id
- operation_type
- source/target engine and adapter versions
- negotiated contract version
- status: SUCCESS / PARTIAL / REJECTED / FAILED / UNKNOWN_OUTCOME
- created/updated entity IDs
- preserved mappings
- warnings
- validation report reference
- loss report reference
- retry/idempotency information
- timestamp

PARTIAL ต้องบอกชัดว่า entity ใดสำเร็จ/ไม่สำเร็จ ห้ามรายงาน success แบบรวมเมื่อมี mutation บางส่วนล้มเหลว

## 12. Test Contract MC-29 ถึง MC-34

| Test ID | Setup / action | Expected result |
|---|---|---|
| MC-29 | Connect Adapter ที่ประกาศ contract/capabilities | Negotiation แสดงเฉพาะ capability ที่ตกลงได้; incompatible write ถูกปฏิเสธก่อน mutation |
| MC-30 | Disconnect Engine ระหว่างมีข้อมูล canonical อยู่ | Canonical data, package และ mappings ยังคงอยู่; in-flight outcomes ถูกระบุ |
| MC-31 | Replace Adapter ด้วย version/capabilities ต่างกัน | Mapping เดิมคงอยู่; limitations และ migration plan ถูกแสดงก่อน switch |
| MC-32 | Import package ที่มี canonical/local ID collision | Validate-only รายงาน conflict; write mode abort ตาม default |
| MC-33 | Export แล้ว import กลับผ่าน Adapter ที่สอง | Structural/semantic equivalence ตรวจได้ตาม preservation contract; scoped instance IDs, multiplicity และ source mappings คงอยู่หรือมี loss report ชัดเจน |
| MC-34 | Import field/extension ที่ Adapter ปลายทางไม่รองรับ | ไม่ทิ้งเงียบ; preserve opaque หรือรายงาน loss ตาม contract |

### Additional interoperability invariants

1. Engine หนึ่งไม่ต้องรู้ internal storage ของอีก Engine
2. Disconnect ไม่ทำให้ canonical identity เปลี่ยน
3. Replace Adapter ไม่ทำให้ historical mappings หาย
4. Import default ไม่มี mutation
5. Import ซ้ำต้องไม่สร้าง duplicate โดยไม่ตั้งใจ
6. Unknown outcome ต้อง reconcile ก่อน retry ที่ไม่ idempotent
7. Provenance และ review status ต้องไม่ถูกยกระดับระหว่าง transfer
8. Schema migration ไม่เขียนทับ source package
9. Unsupported capability ต้อง fail explicitly
10. Semantic equivalence ต้องแยกจาก byte-for-byte equality

## 13. ข้อกำหนดด้านสิทธิ์และขอบเขตการนำเข้า

- Package ที่นำเข้าต้องมี source/provenance และ usage/license metadata ตามที่เกี่ยวข้อง
- Import ไม่ได้ให้สิทธิ์ใช้เนื้อหาที่ต้นทางไม่ได้อนุญาต
- ข้อมูลที่มี personal/player data ต้องมี scope และ authorization แยกต่างหาก; ไม่รวมใน ECP pilot
- ห้าม auto-import raw corpus เข้า gameplay
- ห้าม auto-promote imported content เป็น Reviewed/Approved/Accepted Answer
- ห้ามใช้ Import/Export เพื่อข้าม ECP-1 license gate

## 14. ค่าเริ่มต้นที่เสนอ

| เรื่อง | ค่าเริ่มต้น |
|---|---|
| Default import mode | VALIDATE_ONLY |
| Default conflict behavior | ABORT_WITH_REPORT |
| Unknown extension | Preserve opaque เมื่อทำได้ มิฉะนั้น report loss |
| Unknown operation outcome | UNKNOWN_OUTCOME; reconcile ก่อน retry |
| Delete capability | ไม่เปิดโดยปริยาย |
| Replace scope | ต้องระบุ scope และยืนยันแยก |
| ID collision | ห้าม overwrite; resolve explicitly |
| Migration | สร้าง report และเก็บ source immutable |
| Approval status | คงเดิม; import ไม่ยกระดับสถานะ |
| Engine access | ผ่าน Adapter เท่านั้น |

## 15. สิ่งที่ยังไม่อนุญาต

- ยังไม่สร้าง Adapter runtime, Registry, Connection Manager หรือ plugin loader
- ยังไม่สร้าง package serializer/deserializer หรือ Importer/Exporter
- ยังไม่เชื่อม Sentence, Dictionary, Context, Knowledge หรือ Game Engine จริง
- ยังไม่เปลี่ยน schema หรือ database ของ Engine ใด
- ยังไม่ทำ data migration หรือ import corpus
- ไม่แก้ CTF, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, Player Data, `app.py`, `gameplay_test_app.py`, `prototype_app.py`
- ไม่เริ่ม CT-5 และไม่ merge/deploy

## 16. Acceptance Criteria ของ ECP-MC-2B

- [ ] Engine และ Adapter responsibilities แยกกัน
- [ ] Canonical identity และ local ID mapping มี semantics ชัดเจน
- [ ] Adapter manifest และ capability negotiation ครบ
- [ ] Connect/Disconnect/Replace/Reconnect มี lifecycle และ failure behavior
- [ ] Canonical Exchange Package มี manifest, entities, relations, provenance, revisions และ validation
- [ ] Import modes และ conflict policy ไม่ overwrite โดยปริยาย
- [ ] Transaction/idempotency/unknown outcome/rollback มีข้อกำหนด
- [ ] Versioning และ migration แยก version domains
- [ ] Loss Report และ Operation Result ตรวจสอบได้
- [ ] MC-29–MC-34 มี expected results ที่ทดสอบได้
- [ ] Import ไม่ข้าม license gate หรือ approval workflow
- [ ] ไม่มี production integration หรือ protected files ถูกแก้

**Exit condition:** MC-2B พร้อม review เมื่อ Adapter Contract, Canonical Exchange Package, lifecycle, import/export semantics และ failure cases สอดคล้องกัน; การผ่านเอกสารนี้ยังไม่อนุญาตให้สร้าง runtime.


## 17. O-03–O-06 Design Closure — 2026-12-02

**Status:** O-03, O-04, O-05 and O-06 CLOSED_FOR_DESIGN. Runtime acceptance remains pending.

### O-03 — Identity and mapping
- canonical_id is opaque, stable and paired with issuer/owner_namespace and entity_type; never derive identity from visible text.
- Local identity is scoped by engine, adapter/version or epoch, and local_id. It is never canonical identity.
- Mapping records are revisioned and retain ACTIVE/HISTORICAL/UNRESOLVED/CONFLICT status and provenance.
- Incompatible canonical identity/provenance is a hard conflict. Reused local IDs after adapter reset are stale until revalidated.
- No automatic merge, alias, last-write-wins or overwrite. Explicit resolution creates a new mapping revision and retains history.

### O-04 — Replace / Reconnect recovery
- Replace uses PREPARE → VALIDATE → STAGE → ACTIVATE → VERIFY → COMMIT → FINALIZE. The current adapter remains active until verified commit.
- Reconnect renegotiates versions/capabilities. Mutations use operation IDs and idempotency keys where supported.
- Uncertain remote outcome is UNKNOWN_OUTCOME; reconcile before retry.
- Atomicity is claimed only within a declared transaction boundary. Irreversible external side effects produce PARTIAL / RECOVERY_REQUIRED per entity and a recovery journal.
- Failed rollback freezes destructive replacement until reconciliation.

### O-05 — Dependency closure
- Dependencies are REQUIRED, OPTIONAL or EXTERNAL. Required closure is computed before export.
- Missing required references fail export by default. Explicit partial export is labelled PARTIAL and lists every missing reference; it is never presented as complete.
- Optional missing and external references are reported distinctly. Validate-only is non-mutating. Import does not silently drop dangling references.

### O-06 — Unknown fields and migration
- Core/package/adapter/engine/extension versions are declared separately.
- Unknown namespaced extensions are opaque-preserved only when safe; otherwise reject or emit Loss Report before mutation.
- Unsupported future major versions reject before mutation. Migration is explicit, versioned, provenance-preserving and reports changes/losses. Original package remains immutable.
- Import/migration never promotes linguistic, review, approval or source/license status.

**Verification boundary:** O03–O06 tests are specified, not executed. MC-2B acceptance requires collision fixtures, fault-injection/rollback evidence, dependency-closure reports and round-trip/migration tests.