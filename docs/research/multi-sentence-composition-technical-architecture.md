# Multi-Sentence Composition — Technical Architecture

**สถานะ:** Research / Architecture Proposal — ยังไม่ใช่ข้อกำหนด implementation  
**ขอบเขต:** ECP Multi-Sentence Composition Experiment; แยกจาก CTF, Streamlit Gameplay Test Lab และ production game  
**เป้าหมาย:** รองรับการถ่ายโอนความเข้าใจจากประโยคหนึ่งไปสู่อีกประโยค จากประโยคสู่บทสนทนา จากบทสนทนาหนึ่งสู่อีกบทสนทนา และต่อเนื่องไปจนถึงย่อหน้าหรือบทความขนาดย่อม พร้อมเชื่อมต่อ ถอดเปลี่ยน นำเข้า และส่งออกข้อมูลระหว่าง Engines ได้อย่างอิสระ

---

## มาตรฐานบังคับในการอธิบาย Engine และ Tool ในเอกสาร

เอกสารทุกฉบับที่กล่าวถึง Engine, Tool, Adapter, UI หรือระบบย่อย ต้องอธิบายให้ผู้อ่านเข้าใจการใช้งานและผลที่เกิดขึ้นจริง โดยต้องมีองค์ประกอบครบทั้งสามข้อ:

1. **ความสามารถ:** เครื่องมือนี้รับข้อมูลอะไร ทำอะไรได้ และมีขอบเขต/ข้อจำกัดอะไร
2. **ผลลัพธ์ที่คาดหวัง:** แสดงตัวอย่าง Input → Output ที่เป็นรูปธรรม ระบุให้ชัดว่าเป็นผลที่ทดสอบแล้ว ผลจาก Pilot หรือเป้าหมายที่ยังไม่ได้ Implement
3. **การทำงานร่วมกับระบบอื่น:** ระบุ Engine/Tool ต้นทางและปลายทาง ข้อมูลที่ส่ง/รับ วิธีเชื่อมต่อ และผลลัพธ์ที่คาดหวังหลังเชื่อมสำเร็จ

ห้ามใช้คำอธิบายกว้าง ๆ เช่น “รองรับการเชื่อมต่อ” หรือ “สร้างผลลัพธ์ได้” โดยไม่มีตัวอย่างให้ตรวจสอบ ห้ามนำผลลัพธ์ที่คาดหวังไปเขียนเสมือนเป็นความสามารถที่มีอยู่แล้ว และห้ามยกตัวอย่างระบบปลายทางราวกับมี Adapter พร้อมใช้งาน หากยังไม่ได้พัฒนาและทดสอบจริง

**รูปแบบขั้นต่ำที่ควรใช้:**

- ทำอะไรได้: [Input และหน้าที่]
- ตัวอย่างผลลัพธ์: [Input] → [Output] พร้อมสถานะหลักฐาน
- เชื่อมกับ: [ระบบต้นทาง] → [เครื่องมือนี้] → [ระบบปลายทาง]
- เมื่อเชื่อมสำเร็จคาดว่าจะได้: [ผลลัพธ์ที่ตรวจสอบได้]
- ข้อจำกัด/สถานะ: [ทำแล้ว, ทดสอบแล้ว, ยังไม่ทำ, หรือยังไม่ได้รับอนุมัติ]

มาตรฐานนี้ใช้กับเอกสารใหม่ เอกสารแก้ไข และเอกสารรายงานสถานะทุกฉบับ โดยไม่ยกเว้นเอกสารสถาปัตยกรรมหรือเอกสารอนุมัติ

## 1. หลักการออกแบบระดับรากฐาน

1. **Continuity without forced merging:** เนื้อหาที่ต่อเนื่องกันต้องเชื่อมโยงได้ แต่ไม่จำเป็นต้องถูกรวมเป็นวัตถุเดียวกัน การเชื่อมโยงต้องย้อนกลับไปยังต้นทางได้
2. **Separate content from context:** ข้อความที่สร้างขึ้น (Content) กับความเข้าใจ/สถานะบริบท (Context State) เป็นคนละสิ่ง และต้องจัดเก็บแยกกัน
3. **Separate context from reusable knowledge:** บริบทเฉพาะของบทสนทนา เช่น ใครกำลังพูดถึงอะไรในขณะนั้น ไม่ใช่ความรู้ทั่วไปที่นำไปใช้กับทุกบทสนทนา
4. **Composable engines:** แต่ละ Engine มีขอบเขต หน้าที่ และสัญญาข้อมูลชัดเจน สามารถเสียบ ถอด เปลี่ยน หรือเชื่อมใหม่ผ่าน Adapter ได้ โดยไม่ผูกกับ implementation ภายในของ Engine อื่น
5. **Portable data:** การนำเข้า/ส่งออกต้องไม่ขึ้นกับฐานข้อมูลหรือ runtime เฉพาะระบบ ต้องรักษา ID, provenance, dependency, context links และสถานะการตรวจสอบ
6. **Uncertainty is explicit:** ข้อมูลที่ยังไม่ผ่านการตรวจสอบต้องคงสถานะ Unverified ห้ามตีความเป็นคำตอบผิดโดยอัตโนมัติ
7. **Research isolation:** เอกสารนี้ไม่อนุญาตให้แก้ CTF, Gameplay Test Lab, production app, SentenceData v2, Sentence Engine, Dictionary Engine, CTF หรือ Player Data

## 2. โครงสร้างลำดับชั้นของ Composition

เสนอให้รองรับโครงสร้างต่อเนื่องดังนี้:

`Character / Punctuation → Word / Phrase → Sentence / Utterance → Sentence Group → Dialogue → Dialogue Thread → Paragraph / Section → Document`

| ระดับ | ความหมาย | ความสัมพันธ์สำคัญ |
|---|---|---|
| Character / Punctuation | หน่วยอักขระที่ใช้ประกอบ | Unicode extended grapheme cluster; punctuation แยกจาก token คำ |
| Word / Phrase | กลุ่มอักขระที่ประกอบเป็นคำหรือวลี | มี source token และ construction provenance |
| Sentence / Utterance | ประโยคหรือถ้อยคำหนึ่งหน่วย | มี speaker, intent, audience และ context reference ตามความเหมาะสม |
| Sentence Group | กลุ่มประโยคที่ทำหน้าที่ร่วมกัน | มีความสัมพันธ์ เช่น elaboration, reason, contrast, response |
| Dialogue | บทสนทนาที่มี Turn และผู้ร่วมสนทนา | Turn ก่อนหน้าอาจเป็น dependency ของ Turn ถัดไป |
| Dialogue Thread | กลุ่มบทสนทนาหลายช่วงที่มีหัวข้อหรือสถานการณ์ต่อเนื่อง | เชื่อมหลาย Dialogue ด้วย Context Bridge ที่ระบุชัด |
| Paragraph / Section | เนื้อหาเชิงบรรยายที่เรียบเรียงจากหลายแหล่ง | มี editorial transformation และ provenance |
| Document | เอกสารหรือบทความขนาดย่อม | ประกอบด้วยหลาย Section พร้อมโครงสร้างและแหล่งที่มา |

ลำดับชั้นนี้เป็น Composition Graph ไม่ใช่ข้อบังคับว่าทุกเนื้อหาต้องผ่านทุกระดับ เช่น ประโยคเดี่ยวสามารถถูกนำไปใช้ใน Dialogue ได้โดยตรง และ Dialogue หลายชุดสามารถถูกเรียบเรียงเป็นบทความได้โดยไม่ต้องทำสำเนาเนื้อหาต้นฉบับทับกัน

## 3. แยกข้อมูลออกเป็น 3 ระนาบ

### 3.1 Content Plane

เก็บสิ่งที่ผู้ใช้หรือระบบสร้างจริง เช่น Character Token instances, คำ วลี ประโยค Turn บทสนทนา ย่อหน้า และบทความ

- เก็บ raw text และโครงสร้างการประกอบ
- เก็บ ID ของแต่ละ instance แยกจากตัวอักษรที่มองเห็น
- อนุญาตให้มี grapheme ที่มองเห็นเหมือนกันแต่เป็นคนละ instance
- เก็บ punctuation แยกจาก word token
- เก็บ source role เช่น Required, Alternative, Decoy
- การแก้เนื้อหาต้องมี revision/provenance ไม่ลบประวัติเดิมโดยเงียบ ๆ

### 3.2 Context Plane

เก็บสถานะบริบทที่ทำให้เข้าใจข้อความในลำดับนั้น เช่น:

- ผู้พูด ผู้ฟัง ความสัมพันธ์ และบทบาท
- หัวข้อ/สิ่งที่กำลังกล่าวถึง (discourse referents)
- เวลา สถานที่ และข้อเท็จจริงที่ถูกกล่าวไว้
- Intent, speech act, presupposition และสิ่งที่ยังไม่ทราบ
- สิ่งที่ Turn ก่อนหน้ากำหนดไว้หรือเปิดเป็นทางเลือก
- การแก้ไข/เปลี่ยนแปลงบริบท เช่น เปลี่ยนวันนัดจากเสาร์เป็นอาทิตย์

Context State ต้องมีขอบเขตและเวลาใช้งานชัดเจน ไม่ควรคัดลอกทุกอย่างจาก Dialogue เก่าไป Dialogue ใหม่โดยอัตโนมัติ

### 3.3 Reusable Knowledge Plane

เก็บความรู้ที่ผ่านการกลั่นกรองและนำไปใช้ซ้ำได้ เช่น รูปแบบภาษา ความสัมพันธ์ระหว่าง Construction, Grammar notes, lexical facts และตัวอย่างที่ผ่านการ review

- ต้องแยกจาก context เฉพาะเหตุการณ์
- ต้องมีแหล่งที่มาและสถานะการตรวจสอบ
- ความรู้ที่ยังไม่ผ่าน review ไม่ควรถูกยกระดับเป็นกฎ
- การนำความรู้ไปใช้กับบริบทใหม่เป็นเพียง candidate evidence จนกว่าจะตรวจสอบความเหมาะสมในบริบทนั้น

## 4. Context Carry-forward และ Knowledge Reuse

สองกลไกนี้ห้ามรวมเป็นระบบเดียวกัน

### Context Carry-forward

ใช้เมื่อข้อความใหม่เป็นส่วนต่อเนื่องของเหตุการณ์หรือบทสนทนาเดิม เช่น:

- ประโยคตอบรับต้องอ้างอิงคำเชิญก่อนหน้า
- Turn ใหม่ละประธานได้เพราะทราบ referent จาก Turn ก่อน
- การเปลี่ยนวันนัดต้องแก้ Context State และระบุ Turn ที่ได้รับผลกระทบ
- Dialogue B สืบเนื่องจาก Dialogue A ผ่าน Context Bridge ที่เลือกข้อมูลจะส่งต่อ

Context Bridge ควรระบุอย่างน้อย:
- source node(s) และ destination node
- context items ที่ส่งต่อ
- items ที่ไม่ส่งต่อหรือถูกแทนที่
- เหตุผล/ชนิดความสัมพันธ์
- เวลาและ revision ที่อ้างอิง
- confidence และ review status

### Knowledge Reuse

ใช้เมื่อนำความเข้าใจจากตัวอย่างหนึ่งไปช่วยสร้างหรือประเมินตัวอย่างอื่น โดยไม่ถือว่าเป็นเหตุการณ์เดียวกัน เช่น นำ pattern การตอบรับคำเชิญไปใช้กับสถานการณ์ใหม่

ต้องระบุว่าเป็นการ reuse ความรู้ ไม่ใช่การ carry-forward บริบทเดิม และต้องไม่ทำให้ระบบสรุปว่าโครงสร้างที่เคยเหมาะสมจะเหมาะสมในทุกบริบท

## 5. Dialogue Thread และการเชื่อมบทสนทนา

Dialogue เป็นหน่วยที่มีขอบเขตชัดเจน ส่วน Dialogue Thread เป็นตัวเชื่อม Dialogue หลายชุด

ตัวอย่าง:
- Dialogue A: วางแผนไปเที่ยว
- Dialogue B: เปลี่ยนวันและสถานที่
- Dialogue C: สรุปแผนให้เพื่อนอีกคน

แต่ละ Dialogue ยังคงมี participant, turns, local context และ lifecycle ของตนเอง การเชื่อมต้องผ่าน Context Bridge หรือ Reference Link ที่ระบุชัด ห้ามนำประวัติทั้งหมดของ A ไปใส่ B โดยไม่เลือกและไม่ตรวจสอบ

รองรับการแตกแขนง (branch) เช่น ทดลองคำตอบหลายแบบ หรือย้อนกลับไปแก้ Turn เก่า โดยสามารถคำนวณ dependency ที่ได้รับผลกระทบและคง revision เก่าไว้ได้

## 6. Dialogue-to-Article Transformation

การสร้าง Paragraph หรือ Short Article จากหลาย Dialogue ไม่ใช่การต่อข้อความดิบเข้าด้วยกัน แต่เป็น Editorial Transformation ที่มีขั้นตอน:

1. เลือก Dialogue/Turn ที่เกี่ยวข้อง
2. กำหนดหัวข้อและจุดประสงค์ของบทความ
3. สกัดข้อเท็จจริง ประเด็น และความสัมพันธ์ที่มีหลักฐานรองรับ
4. ตรวจสอบความขัดแย้ง ความซ้ำซ้อน และข้อมูลที่ขาด
5. เรียบเรียงเป็น Paragraph/Section ตามรูปแบบที่กำหนด
6. เก็บ source mapping ระดับประโยคหรือ claim กลับไปยัง Turn ต้นทาง
7. ระบุเนื้อหาที่เป็นการอนุมานหรือข้อความเชื่อมที่ผู้เรียบเรียงเพิ่มขึ้น
8. ผ่านการ review ก่อนยกระดับเป็น approved content

ห้ามแต่งข้อเท็จจริงที่ไม่มีในแหล่งข้อมูลแล้วแสดงเสมือนเป็นข้อมูลจากบทสนทนา หากมีการอนุมานต้องติดป้ายกำกับและเก็บเหตุผลไว้

## 7. Engine Interoperability — Plug, Unplug, Replace, Reconnect

ห้ามให้ Engine หนึ่งเรียกใช้ internal class หรือฐานข้อมูลของอีก Engine โดยตรง การเชื่อมต่อให้ผ่าน **Engine Adapter** และ **Canonical Exchange Contract**

### 7.1 Adapter Contract

Adapter ของแต่ละ Engine ควรประกาศ:
- engine_id, engine_version และ adapter_version
- input/output contract versions
- capabilities ที่รองรับ
- supported operations
- identifier mapping
- validation และ error model
- provenance ที่รักษาได้
- loss/limitation ที่เกิดจากการแปลงข้อมูล

Capabilities ควรตรวจสอบได้ก่อนเชื่อมต่อ เช่น read, create, update, export, import, context-resolve, validate, compose และ explain

### 7.2 Lifecycle

- **Connect:** ตรวจสอบ contract, version และ capabilities ก่อนเริ่มใช้งาน
- **Disconnect:** ปิดการเชื่อมต่อโดยไม่ลบข้อมูลหรือ provenance
- **Replace:** ถอด Adapter เดิมและติดตั้ง Adapter ใหม่ โดยรักษา canonical IDs และ mapping
- **Reconnect:** สร้าง connection ใหม่และตรวจสอบความเข้ากันได้ก่อนดำเนินการต่อ
- **Import / Export:** ใช้ canonical package ไม่ผูกกับ storage ภายใน Engine
- **Migration:** แปลง schema แบบมี version, migration report และ loss report; ห้ามแก้ข้อมูลต้นทางโดยไม่สร้าง revision

Engine ที่ไม่รองรับ capability บางอย่างต้องประกาศว่าไม่รองรับ ห้ามจำลองผลลัพธ์หรือ silently drop fields

## 8. Canonical Exchange Package

เสนอรูปแบบ package ที่มี manifest และข้อมูลแยกตาม domain:

- `manifest.json`: package_id, schema_version, created_at, producer, export_scope, included_entities
- `content/`: composition nodes, turns, dialogues, paragraphs, documents
- `context/`: context states, context bridges, discourse references
- `knowledge/`: reusable knowledge และ review evidence (ถ้ารวมอยู่ใน export scope)
- `provenance/`: source references, transformations, revisions
- `relations/`: dependency links และ cross-entity references
- `validation/`: validation report, warnings, unresolved references, loss report

ข้อกำหนด:
- IDs ต้องคงที่ภายใน package และมี namespace ที่ป้องกันการชนกัน
- external IDs ต้องเก็บเป็น mapping ไม่เขียนทับ canonical ID
- import ต้องรองรับ validate-only, merge, append-as-new และ replace เฉพาะเมื่อผู้ใช้เลือกชัดเจน
- conflict ต้องรายงาน ไม่ตัดสินใจ overwrite เงียบ ๆ
- export ต้องเลือก scope ได้ เช่น sentence, dialogue, thread, article หรือ linked bundle
- round-trip import/export ต้องรักษาความหมาย โครงสร้าง ความสัมพันธ์ และ provenance ตาม contract
- ถ้าแปลงกลับได้ไม่ครบ ต้องส่ง loss report

## 9. Validation Layers

ตรวจแยกเป็นชั้น ไม่รวมเป็นผลผ่าน/ไม่ผ่านค่าเดียว:

1. **Structural:** schema, IDs, required fields, references, graph integrity
2. **Construction:** token instances, grapheme boundaries, punctuation, source roles และ reconstruction
3. **Contextual:** context references, speaker/turn order, carry-forward scope, unresolved/contradictory facts
4. **Linguistic:** Grammar, Naturalness, Context, Meaning แยกมิติ
5. **Interoperability:** adapter compatibility, capability coverage, version compatibility
6. **Portability:** import/export round-trip, ID mapping, provenance preservation, loss report
7. **Editorial:** source coverage, claim traceability, unsupported additions และ coherence ของบทความ

สถานะที่ยังไม่ผ่าน review ต้องเป็น Unverified ไม่ใช่ Wrong โดยเฉพาะการประเมินภาษาและความเหมาะสมเชิงบริบท

## 10. Test Contract Additions

ต่อจาก MC-01–MC-18 ใน `multi-sentence-composition-test-contract.md` เพิ่ม test groups MC-19–MC-50 ตามสัญญา MC-2A/B/C/D:

| ID | กรณีทดสอบ |
|---|---|
| MC-19 | ประโยคถัดไปอ้างอิง referent จากประโยคก่อนหน้าได้ |
| MC-20 | Context Carry-forward เลือกส่งต่อเฉพาะข้อมูลที่กำหนด |
| MC-21 | Context ใหม่ไม่รับข้อมูลเก่าที่อยู่นอก scope |
| MC-22 | แก้ Turn เก่าแล้วระบุ downstream dependencies ที่ได้รับผล |
| MC-23 | Dialogue B เชื่อม Dialogue A ผ่าน Context Bridge |
| MC-24 | Dialogue B เริ่มใหม่โดย reuse Knowledge แต่ไม่ carry-forward local context |
| MC-25 | Dialogue Thread มีหลาย Dialogue และ branch ได้ |
| MC-26 | รวมหลาย Dialogue เป็น Paragraph พร้อม source mapping |
| MC-27 | สร้าง Short Article จากหลาย Paragraph โดยไม่สูญเสีย provenance |
| MC-28 | ตรวจจับ claim ที่ไม่มี source หรือเป็น inference |
| MC-29 | Engine Adapter ตรวจสอบ capabilities ก่อน connect |
| MC-30 | ถอด Engine ออกโดยข้อมูล canonical ไม่เสียหาย |
| MC-31 | Replace Adapter แล้วรักษา IDs และ mappings |
| MC-32 | Import package ที่มี IDs ซ้ำแล้วรายงาน conflict |
| MC-33 | Export/import round-trip รักษา graph และ provenance |
| MC-34 | Engine ที่ไม่รองรับ field ต้องแจ้ง loss report แทนการทิ้งข้อมูลเงียบ ๆ |

### End-to-end growth test

สร้างเส้นทางเดียวที่ต่อเนื่อง:
Character Tokens → Word/Phrase → Sentence → Sentence Group → Dialogue A → Dialogue B → Dialogue Thread → Paragraph → Short Article → Export → Import into a second adapter → verify semantic/structural equivalence.

ทดสอบเพิ่มเติมว่าการแก้ข้อมูลต้นทางส่งผลต่อ dependency ที่เกี่ยวข้องเท่านั้น และไม่ทำให้ข้อมูลที่ไม่เกี่ยวข้องเปลี่ยนโดยไม่จำเป็น

## 11. Milestones

- **ECP-MC-2A — Context and continuity model:** นิยาม Context State, Context Bridge, Dialogue Thread และ dependency semantics
- **ECP-MC-2B — Interoperability contract:** นิยาม Adapter Contract, capabilities, canonical package และ import/export rules
- **ECP-MC-2C — Article transformation model:** นิยาม Paragraph/Section/Document และ provenance ของ editorial transformations
- **ECP-MC-2D — Composition core and workspace:** นิยาม Character Token instance lifecycle, workspace invariants, mode parity, state transitions และ shared output
- **ECP-MC-3 — Isolated prototype:** สร้าง prototype ใน research sandbox เท่านั้น หลัง MC-1 และ MC-2A/B/C/D ผ่าน review และ explicit approval
- **ECP-MC-4 — Validation:** ทดสอบ MC-01–MC-52 และ end-to-end growth test
- **ECP-MC-5 — Integration proposal:** เสนอแนวทางเชื่อมกับ Engines อื่นเป็นเอกสารแยก ต้องได้รับอนุมัติก่อนแตะระบบจริง

## 12. ข้อห้ามและจุดที่ต้องระวัง

- ห้ามรวม Content, Context และ Reusable Knowledge เป็น object เดียว
- ห้ามถือว่า Dialogue ที่เชื่อมกันต้องเป็น Dialogue เดียวกัน
- ห้ามคัดลอก Context ทั้งหมดข้าม Dialogue โดยไม่มี Bridge และ scope
- ห้ามแปลง Dialogue เป็นบทความด้วยการต่อ raw text
- ห้ามสูญเสีย source mapping, revision, IDs หรือ provenance ระหว่าง import/export
- ห้ามผูก Engine เข้าด้วยกันผ่าน internal implementation หรือ database โดยตรง
- ห้ามถือว่า capability ที่ไม่มีอยู่ได้รับการรองรับโดยปริยาย
- ห้ามให้ Unverified กลายเป็น Wrong อัตโนมัติ
- ห้ามเปลี่ยน CTF token semantics: World Pickup Entity ไม่ใช่ Character Token Instance
- Character Token ต้องอิง Unicode extended grapheme cluster ไม่ใช่ byte หรือ naive codepoint
- Word-first และ Sentence-first ต้องใช้ output contract ร่วมกัน
- ห้ามนำ raw corpus เข้าเกมก่อน ECP-1 license research เสร็จ
- ห้ามแก้ `app.py`, `gameplay_test_app.py`, `prototype_app.py`, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, CTF หรือ Player Data ในระยะ research นี้
- ห้ามเริ่ม CT-5

---

**เกณฑ์พร้อมไปขั้นถัดไป:** MC-1 และ MC-2A/B/C/D ต้องผ่าน cross-contract consistency review, explicit review และ design approval ก่อนสร้าง prototype; prototype ต้องอยู่ใน research sandbox และไม่มีการเชื่อมต่อหรือแก้ production/gameplay systems โดยไม่ได้รับอนุมัติแยกต่างหาก.

**Cross-contract review record:** [Multi-Sentence Composition Cross-Contract Consistency Review](multi-sentence-composition-contract-review.md). The review report records corrections and remaining gates; it does not authorize implementation.

**Open decision register:** [ECP-MC Review Gate Decision Register](multi-sentence-composition-review-gate-register.md).

**Pilot linguistic pre-review:** [AI-Assisted Pilot Linguistic Pre-Review](multi-sentence-pilot-linguistic-pre-review.md); preliminary only, not human approval.

## 10.1 Context and Continuity Contract

**เอกสารสัญญา MC-2A:** [Context and Continuity Contract](multi-sentence-context-continuity-contract.md)

เอกสาร MC-2A ขยาย Context Item, Context Snapshot/Delta, Participant Knowledge, dependency impact, staleness, Context Bridge และ MC-19–MC-25 ให้เป็นกติกาที่ทดสอบได้ โดยยังคงเป็น Research contract และไม่อนุญาตให้เริ่ม runtime implementation


## 10.2 Engine Interoperability Contract

**เอกสารสัญญา MC-2B:** [Engine Interoperability and Exchange Contract](engine-interoperability-contract.md)

กำหนด Adapter Manifest, capability negotiation, canonical identity/local ID mapping, Connect/Disconnect/Replace/Reconnect, Canonical Exchange Package, import modes, conflict handling, idempotency, migration และ loss reporting

## 10.3 Dialogue-to-Article Transformation Contract

**เอกสารสัญญา MC-2C:** [Dialogue-to-Article Transformation Contract](dialogue-to-article-transformation-contract.md)

กำหนด Editorial Brief, source scope, Evidence/Claim graph, provenance, contradiction handling, inference policy, source-revision staleness และการส่งออกบทความโดยไม่สูญเสีย traceability


## 10.4 Composition Core and Workspace Contract

**เอกสารสัญญา MC-2D:** [Composition Core and Workspace Contract](composition-core-workspace-contract.md)

กำหนด Character Token instance identity/Unicode EGC, inventory multiplicity, active locations, Word-first/Sentence-first parity, mode switching, punctuation, construction/submission/context state separation, conceptual operations และ MC-41–MC-50 รวม MC-51/MC-52 สำหรับ Segment provenance
