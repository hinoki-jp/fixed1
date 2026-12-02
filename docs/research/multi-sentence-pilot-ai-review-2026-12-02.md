# ECP-MC Pilot v0.1 — AI-Assisted Linguistic and Context Review

**วันที่ตรวจ:** 2026-12-02  
**สถานะ:** AI REVIEW COMPLETED — NOT HUMAN REVIEWED — NOT APPROVED  
**Fixture:** `docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json`  
**ขอบเขต:** MC-D01–D03, 9 Turns, 13 Candidate Patterns, 15 Utterance Segments  
**วัตถุประสงค์:** ทำ linguistic/context pre-review อย่างละเอียดโดยอาศัยเอกสารโครงการและแหล่งอ้างอิงภายนอก ในกรณีที่ยังไม่มีผู้ตรวจภาษามนุษย์ โดยไม่ยกระดับสถานะ Fixture หรือเปลี่ยนเนื้อหาต้นฉบับ

---

## 1. ผลสรุป

การตรวจรอบนี้ทำให้ได้ข้อสรุปเชิงวิจัยและข้อเสนอปรับปรุงที่ชัดขึ้น แต่ **ไม่สามารถแทน Human Review ตาม RG-02** ได้

| รายการ | ผลตรวจ |
|---|---:|
| Dialogues | 3 |
| Turns | 9 |
| Candidate Patterns | 13 |
| Utterance Segments | 15 |
| Segment reconstruction | 15/15 ต่อกลับเป็น utterance เดิมได้ตรงกัน |
| Context Status Events | 14 |
| Event → source Pattern/Segment references | ตรวจพบครบ ไม่มี reference ที่ชี้ไปยัง Pattern/Segment ที่ไม่มีอยู่ |
| Turn review status | 9/9 `NEEDS_REVIEW` |
| Grammar | 9/9 `Unverified` |
| Naturalness | 9/9 `Unverified` |
| Context | 9/9 `Unverified` |
| Meaning | 9/9 `Unverified` |

**ข้อสรุปด้านภาษา:** Candidate ส่วนใหญ่มีรูปประโยคที่อ่านเข้าใจได้และมีรูปแบบที่พบได้ในสื่อการสอน/คำอธิบายไวยากรณ์ แต่มีประเด็นด้าน pragmatic force, ความครบถ้วนของคำตอบ, ระดับภาษา และความสอดคล้องระหว่าง objective กับ Context State ที่ต้องแก้หรือกำหนดขอบเขตก่อนใช้เป็น benchmark

**ข้อสรุปด้าน Context:** พบประเด็นสำคัญ 3 จุดที่ต้องแก้ในระดับ fixture design ก่อนสร้าง Character Token Blueprint:
1. D01-T03 เสนอเวลา 10:00 แต่ยังไม่มี Turn ที่ B ยืนยัน จึงยังไม่บรรลุ objective ที่เขียนว่า “agree on a time”
2. D02-T02 ให้เพียงคำสั่งเดินตรง แต่ fixture ยังไม่ได้ระบุหลักฐานว่าสถานีอยู่ตรงไปตามถนนนั้น
3. D03-T02 สื่อว่า Sunday สะดวกและโดยบริบทอนุมานได้ว่าเป็นทางเลือก แต่ไม่ได้เสนอวันอาทิตย์อย่างตรงไปตรงมาเท่ารูปประโยคที่ถามว่า “วันอาทิตย์ได้ไหม”

ข้อเสนอทั้งหมดด้านล่างเป็น **AI findings / recommended revisions** เท่านั้น ไม่ใช่การแก้ไขหรืออนุมัติ Fixture

---

## 2. หลักเกณฑ์และข้อจำกัด

การตรวจใช้หลักการต่อไปนี้:

- Grammar, Naturalness, Context และ Meaning เป็นคนละมิติ ห้ามอนุมานว่าผ่านมิติหนึ่งแล้วอีกมิติผ่านตาม
- ความถูกต้องทางไวยากรณ์ไม่เท่ากับความเป็นธรรมชาติ และความเป็นธรรมชาติไม่เท่ากับการตอบโจทย์บริบทครบถ้วน
- การแสดงความต้องการ ความพร้อม การตอบรับข้อเสนอ และการยืนยันข้อตกลงเป็น speech acts ที่เกี่ยวข้องกันแต่ไม่ใช่สถานะเดียวกัน
- การสื่อสารถึง Addressee ไม่ได้พิสูจน์ว่า Addressee เชื่อหรือยอมรับข้อเท็จจริง
- คำตอบที่ไม่ตรง Candidate Pattern ไม่ได้แปลว่าผิด เพราะ Candidate list ไม่ใช่ไวยากรณ์ทั้งหมดของภาษาญี่ปุ่น
- ข้อเสนอแก้ข้อความจะเก็บแยกจาก Original Draft และต้องไม่เขียนทับต้นฉบับ
- ไม่ให้คะแนน Good / Acceptable / Needs improvement แทนผู้ตรวจมนุษย์ และคงทุกมิติเป็น `Unverified`

แหล่งอ้างอิงที่ใช้เป็นหลัก ได้แก่ Japan Foundation — Irodori, NINJAL Research Papers, งานวิจัยใน J-STAGE และ FAQ ทางการของ JLPT (ดูรายการแหล่งอ้างอิงท้ายเอกสาร)

---

## 3. Review ราย Dialogue และ Turn

### 3.1 MC-D01 — Plan / Invitation

#### D01-T01 — Invite B to go to the library tomorrow

**Candidate Patterns**
- P01: `明日、図書館へ行きませんか。`
- P02: `明日、図書館に行きませんか。`

**Grammar**
- ทั้งสองรูปเป็นโครงสร้างคำเชิญแบบ `V-ませんか` ที่สมบูรณ์
- `行く` เป็นกริยาเคลื่อนที่ จึงใช้ `へ` หรือ `に` ระบุจุดหมายได้
- ไม่ควรสอนว่า `へ` และ `に` แทนกันได้ทุกกรณี: คำอธิบายทั่วไปคือ `に` เน้นจุดหมาย/จุดไปถึง ขณะที่ `へ` เน้นทิศทางที่มุ่งไป ทั้งสองใช้ได้ในรูปนี้

**Naturalness**
- ทั้งสองรูปอ่านเป็นคำเชิญที่เป็นธรรมชาติในบริบทเพื่อน
- การใส่ `、` หลัง `明日` เป็นทางเลือกด้านจังหวะ/รูปแบบการเขียน ไม่ใช่เงื่อนไขทางไวยากรณ์ที่จำเป็น
- หาก Pilot จะสอน punctuation ต้องกำหนด house style ให้ชัด ไม่ควรให้ comma เป็นตัวตัดสินว่าประโยคถูกหรือผิด

**Context**
- สอดคล้องกับ objective ที่ชวนไปห้องสมุดวันพรุ่งนี้
- Context Event ควรคงเป็น `PROPOSED`; การส่งคำเชิญถึง B ไม่ได้หมายความว่า B รับข้อเสนอแล้ว

**Meaning**
- สื่อคำเชิญให้ไปห้องสมุดในวันพรุ่งนี้ได้ตรงตาม intent
- ความต่างระหว่าง `へ` กับ `に` เป็น nuance ของ destination/direction ไม่ใช่ความต่างของกิจกรรมหลัก

**ข้อเสนอ**
- คงทั้ง P01 และ P02 เป็น candidate alternatives ได้ในระดับ draft
- หากภายหลังอนุมัติเป็น alternatives ให้บันทึก nuance แยก ไม่ติดป้ายว่าเป็น synonym ที่ใช้แทนกันได้เสมอ
- คง comma เป็น style-dependent จนกว่าจะกำหนด punctuation policy

#### D01-T02 — Accept invitation and ask what time

**Candidate:** `はい、行きたいです。何時に行きますか。`

**Segments**
1. `はい、行きたいです。` — Invitation acceptance
2. `何時に行きますか。` — Time question

**Grammar**
- ทั้งสอง Segment มีโครงสร้างถูกต้องในระดับประโยค
- `行きたいです` เป็นรูปแสดงความต้องการทำกริยา `行く`; `何時に` ใช้ถามเวลาที่กำหนดได้
- Segment boundary หลัง `です。` มีเหตุผลทางวัจนปฏิบัติ เพราะ Segment 1 ตอบคำเชิญ ส่วน Segment 2 เปิดคำถามใหม่

**Naturalness**
- `はい、行きたいです。` ใช้ตอบรับคำเชิญได้และเป็นภาษาสุภาพแบบง่าย
- `何時に行きますか。` เป็นคำถามที่เข้าใจได้และเป็นธรรมชาติ
- `何時に行きましょうか。` อาจให้ความรู้สึกว่าร่วมกันกำหนดเวลา (“เราจะไปกี่โมงกันดี”) มากกว่า `何時に行きますか` ที่ถามว่า “จะไปกี่โมง” แต่ไม่ควรเปลี่ยน Draft อัตโนมัติ

**Context**
- การกำหนดสถานะ proposal เป็น `ACCEPTED` มีเหตุผลจาก `はい` + `行きたいです` ในบริบทตอบรับคำเชิญ
- อย่างไรก็ดี `行きたいです` แสดงความต้องการ/ความตั้งใจ ไม่ได้มีแรงยืนยันเท่ากับการระบุวันเวลาและคำมั่นว่าจะไปแน่นอน ควรให้ reviewer พิจารณาว่าเหมาะกับ policy `ACCEPTED` ของ Pilot หรือไม่
- คำถามเวลาเป็นคนละ Context Item และควรอ้าง Segment 2 ตามที่ Fixture ทำไว้

**Meaning**
- สื่อความต้องการไปและถามเวลาที่จะไปได้
- ไม่ควรตีความคำถามเวลาเป็นการปฏิเสธหรือการไม่ยอมรับคำเชิญ

**ข้อเสนอ**
- คงการแบ่งสอง Segment
- ให้แยก “positive response / willingness” ออกจาก “commitment” ในคำอธิบาย Context Policy
- ถ้าต้องการให้การตอบรับชัดขึ้น อาจพิจารณา candidate เพิ่มในอนาคต แต่ต้องคง Original Draft และไม่เพิ่มเป็น Accepted Answer โดยอัตโนมัติ

#### D01-T03 — Propose 10 a.m.

**Candidate Patterns**
- P01: `午前十時に行きましょう。`
- P02: `午前十時にしましょう。`

**Grammar**
- ทั้งสองรูปสร้างได้ถูกต้อง
- `午前十時に` เป็นวลีบอกเวลาที่กำหนด และ `行きましょう` เป็นรูปชักชวน/เสนอให้ทำร่วมกัน
- `しましょう` ใน `午前十時にしましょう` ใช้กำหนด/เลือกเวลาให้เป็น 10 โมง

**Naturalness**
- ทั้งสองรูปเป็นไปได้ในบทสนทนานัดหมาย
- P01 เน้นการไปในเวลา 10 โมง ส่วน P02 เน้นการเลือก/กำหนดเวลาเป็น 10 โมง จึงใกล้เคียงกันแต่ไม่เหมือนกันทุก nuance
- ทั้งสองรูปไม่ควรถูกใช้เป็นตัวอย่างที่พิสูจน์ว่าการตกลงร่วมกันเสร็จสิ้นแล้ว หากยังไม่มีคำตอบจาก B

**Context**
- สอดคล้องกับการตอบคำถามเวลาโดยเสนอ 10:00
- Fixture ทำถูกต้องที่คง `meeting-time-1` เป็น `PROPOSED` และยังมี unresolved question ว่า 10:00 ได้รับการยืนยันร่วมกันหรือไม่
- **พบ mismatch:** Dialogue objective ระบุว่า “agree on a time” แต่มีเพียง A เสนอเวลา ไม่มี Turn จาก B ที่ยืนยัน ดังนั้น 3-Turn Dialogue นี้ยังไม่แสดง mutual agreement

**Meaning**
- สื่อข้อเสนอเวลา 10 โมงได้
- ไม่ได้สื่อว่า B ตกลงแล้วโดยตัวมันเอง

**ข้อเสนอสำคัญ**
เลือกแนวทางใดแนวทางหนึ่งก่อนปล่อย Fixture:
1. **คง 3 Turns:** แก้ objective/description ให้เป็น “ตอบคำถามและเสนอเวลา 10:00 โดยยังรอการยืนยัน” และคงเวลาเป็น `PROPOSED`
2. **เพิ่ม Turn ที่ 4:** ให้ B ตอบรับหรือเสนอเวลาใหม่ หากต้องการให้ Dialogue จบด้วย mutual agreement จริง

ห้ามคงคำว่า “agree on a time” พร้อมกับสถานะเวลา `PROPOSED` และไม่มีคำตอบจาก B เพราะจะทำให้ Test Expected Result ขัดกับ Context State

---

### 3.2 MC-D02 — Asking for Directions

#### D02-T01 — Ask where the station is

**Candidate:** `すみません、駅はどこですか。`

**Grammar**
- `駅はどこですか` เป็นคำถามตำแหน่งพื้นฐานที่สมบูรณ์
- `すみません` เป็น opener ที่เหมาะกับการเรียกความสนใจ/เริ่มถามอย่างสุภาพ

**Naturalness**
- เป็นรูปถามทางที่เป็นธรรมชาติและมีตัวอย่างตรงกันในเอกสาร Japan Foundation — Irodori
- comma หลัง `すみません` เป็น punctuation style ที่อ่านง่าย แต่ควรอยู่ภายใต้กติกา punctuation ของ Pilot

**Context**
- ตรงกับเป้าหมายที่ A ต้องการหาสถานี
- การถามตำแหน่งไม่ได้จำกัดคำตอบให้ต้องเป็นพิกัดเท่านั้น คำบอกเส้นทางก็อาจตอบได้ หากข้อมูลสถานการณ์รองรับ

**Meaning**
- ถามว่าสถานีอยู่ที่ไหนโดยตรง

**ข้อเสนอ**
- คง Candidate เป็น draft ได้
- ให้ Context ของ D02 ระบุสถานการณ์เชิงพื้นที่มากพอที่จะรองรับคำตอบของ B ใน Turn ถัดไป

#### D02-T02 — Give a simple direction

**Candidate:** `この道をまっすぐ行ってください。`

**Grammar**
- รูป `V-てください` ใช้ให้คำแนะนำ/คำสั่งอย่างสุภาพ
- `この道を` ใช้ `を` ทำเครื่องหมายเส้นทาง/พื้นที่ที่เคลื่อนที่ผ่าน ไม่ใช่ direct object แบบสิ่งของที่ถูกกระทำ
- Japan Foundation — Irodori มีตัวอย่าง `この道をまっすぐ行って、２つ目の信号を左に曲がってください。` ในบทเรียนเรื่องการบอกทาง จึงมีหลักฐานชัดว่ารูป `この道をまっすぐ行ってください` เป็นส่วนหนึ่งของรูปแบบการบอกทางที่ใช้จริง

**Naturalness**
- เป็นคำสั่งบอกทางที่เป็นธรรมชาติเมื่อผู้พูดชี้ถนนที่อยู่ตรงหน้า
- น้ำเสียง `ください` เหมาะกับการให้คำแนะนำอย่างสุภาพ

**Context**
- **เป็นประเด็นที่ต้องแก้ก่อนใช้เป็น benchmark:** Fixture ระบุว่า A ถามว่าสถานีอยู่ที่ไหน และ B บอกให้เดินตรงไปตามถนนนี้ แต่ยังไม่มีข้อเท็จจริงหรือแผนที่ระบุว่าสถานีอยู่ตรงไปข้างหน้าตามถนนนั้น
- การตอบว่าเดินตรงไปอาจเพียงพอในฉากที่สถานีอยู่ตรงหน้า/อยู่ถัดไป แต่หากไม่มี spatial evidence จะยังพิสูจน์ไม่ได้ว่าคำถามได้รับคำตอบครบถ้วน
- การ mark คำถามเป็น `ANSWERED` ควรอาศัยเงื่อนไขว่า direction นั้นนำไปสู่สถานีจริง ไม่ใช่เพียงเพราะมีคำตอบตามลำดับ Turn

**Meaning**
- หมายถึงให้เดินตรงไปตามถนนนี้
- ประโยคไม่ได้ระบุระยะทาง จุดหมายปลายทาง หรือ landmark จึงไม่ควรแปล/สรุปเกินกว่าข้อความ

**ข้อเสนอสำคัญ**
- เพิ่ม spatial fact ใน Initial Context เช่น “สถานีอยู่ตรงไปตามถนนนี้” พร้อม provenance ใน Fixture; หรือ
- เปลี่ยน Candidate ให้มี landmark/ปลายทางที่ระบุได้มากขึ้น โดยเก็บข้อความเดิมไว้เป็น Original Draft

ห้ามให้ระบบอนุมานว่า “เดินตรงไป” ย่อมทำให้ถึงสถานีเสมอ

#### D02-T03 — Thank B

**Candidate:** `ありがとうございます。`

**Grammar / Naturalness**
- เป็นคำขอบคุณที่สมบูรณ์ เป็นธรรมชาติ และสุภาพ
- ความสั้นไม่ใช่ข้อบกพร่องในบริบท acknowledgement

**Context**
- เหมาะเป็นการรับรู้ความช่วยเหลือและปิดการแลกเปลี่ยน
- Context Event ควรบันทึกว่า A acknowledged/thanked B เท่านั้น

**Meaning**
- ขอบคุณ B ไม่ได้แปลว่า A ยืนยันว่าสถานที่/เส้นทางถูกต้อง หรือเดินทางถึงสถานีแล้ว

**ข้อเสนอ**
- คง Candidate
- รักษาข้อจำกัดนี้ใน evaluation และ article evidence

---

### 3.3 MC-D03 — Context Revision / Alternative Plan

#### D03-T01 — Invite B to play soccer on Saturday

**Candidate Patterns**
- P01: `土曜日に公園でサッカーをしませんか。`
- P02: `土曜日、公園でサッカーをしませんか。`

**Grammar**
- P01 ใช้ `に` ระบุวัน/เวลาได้
- P02 ใช้ `土曜日` เป็น time/topic frame โดยไม่ใส่ `に`; การละ `に` ในรูปนี้ไม่ได้ทำให้ประโยคผิด
- `公園で` ระบุสถานที่ที่ทำกิจกรรม และ `サッカーをする` เป็นรูปแสดงกิจกรรม

**Naturalness**
- ทั้งสองรูปเป็นคำเชิญที่เข้าใจได้และเป็นธรรมชาติ
- P02 ใช้ comma ช่วยแยก time frame ก่อนเข้าประโยคหลัก
- P01 และ P02 มีความต่างด้านการจัดกรอบเวลา/จังหวะ ไม่ควรถือว่าเป็นรูปเดียวกันทุกประการ

**Context**
- สอดคล้องกับการเสนอวันเสาร์และสถานที่สวนสาธารณะ
- สถานะควรคง `PROPOSED` จนกว่า B จะตอบ

**Meaning**
- สื่อคำเชิญเล่นฟุตบอลที่สวนสาธารณะในวันเสาร์

**ข้อเสนอ**
- คงทั้งสองเป็น candidate draft ได้
- กำหนด punctuation style และคำอธิบาย time framing แยกกัน

#### D03-T02 — Decline Saturday and indicate Sunday is available

**Candidate:** `すみません、土曜日はちょっと…。日曜日なら大丈夫です。`

**Segments**
1. `すみません、土曜日はちょっと…。` — Decline / constraint
2. `日曜日なら大丈夫です。` — Sunday availability / possible alternative

**Grammar**
- ทั้งสอง Segment มีรูปแบบที่สร้างได้ถูกต้อง
- `土曜日は` ตั้งวันเสาร์เป็น topic/contrast frame
- `ちょっと…` เป็นวลีละไว้/พูดค้างที่ต้องตีความจากบริบท ไม่ใช่ประโยคที่ควรแปลตรงตัวว่า “วันเสาร์นิดหน่อย”
- `日曜日なら大丈夫です` ใช้ `なら` ตั้งเงื่อนไข/กรอบทางเลือก หมายถึงถ้าเป็นวันอาทิตย์ก็สะดวก/ไม่มีปัญหา

**Naturalness**
- รูป `土曜日はちょっと…` เป็นรูปแบบการปฏิเสธแบบอ้อมที่มีการกล่าวถึงในงานวิจัยและตัวอย่างการสอนภาษาญี่ปุ่น
- อย่างไรก็ดี ความหมายเชิงปฏิเสธไม่ได้มาจากไวยากรณ์อย่างเดียว แต่ขึ้นกับคำเชิญก่อนหน้า ความสัมพันธ์ และบริบท
- งานวิจัย NINJAL เกี่ยวกับการปฏิเสธคำเชิญพบว่าการปฏิเสธแบบอ้อมอาจถูกตีความต่างกันตามความสัมพันธ์และสถานการณ์ และบางครั้งอาจนำไปสู่การชวนซ้ำ จึงไม่ควรสอนว่าเป็นวิธีปฏิเสธที่ชัดเจนหรือใช้ได้ทุกกรณี
- การใช้ `…` และ `。` หลัง ellipsis เป็นเรื่อง style/typography ที่ต้องกำหนดมาตรฐานให้สม่ำเสมอ ไม่ใช่ข้อผิดไวยากรณ์โดยตัวมันเอง

**Context**
- Segment 1 รองรับการปฏิเสธวันเสาร์และข้อจำกัดของ B
- Segment 2 บอกว่า B สะดวกวันอาทิตย์ ซึ่งในบริบทการนัดหมายสามารถทำหน้าที่เป็นการเสนอทางเลือกโดยนัย
- แต่คำว่า “เสนอวันอาทิตย์” เป็นการตีความเชิง pragmatic จากบริบท ไม่ใช่การเสนอโดยตรงแบบ `日曜日はどうですか。`
- Context Status Event `PROPOSAL_MADE` สำหรับ Sunday จึงควรระบุ evidence ว่าเป็น implied alternative/availability offer ไม่ใช่ explicit proposal หากยังคงข้อความเดิม

**Meaning**
- สื่อว่า B ไม่สะดวกวันเสาร์ และวันอาทิตย์สะดวก
- ไม่ได้ระบุเหตุผลที่ไม่สะดวกวันเสาร์ และไม่ควรสร้างเหตุผลขึ้นเอง
- ไม่ได้แปลว่า B ยืนยันวันอาทิตย์แล้ว; เป็นการเสนอความพร้อมที่รอ A ตอบ

**ข้อเสนอ**
- คงการแบ่งสอง Segment
- คง Saturday proposal เป็น `DECLINED` โดยผูกกับ Segment 1
- ระบุ Sunday เป็น availability-based alternative ที่มี pragmatic inference; ห้ามบันทึกเป็นข้อตกลงร่วมก่อน A ตอบ
- หากต้องการให้เป็น explicit proposal ให้พิจารณาเพิ่ม candidate ที่ถามเสนอวันอาทิตย์อย่างตรงไปตรงมาในอนาคต แต่ห้ามเขียนทับ Draft เดิม
- ใช้ NINJAL study เพื่อเตือนเรื่องความกำกวมและผลของ indirect refusal ไม่ใช่เพื่อเหมารวมว่าผู้พูดภาษาญี่ปุ่นทุกคนปฏิเสธแบบนี้

#### D03-T03 — Accept Sunday

**Candidate Patterns**
- P01: `では、日曜日にしましょう。`
- P02: `じゃあ、日曜日にしましょう。`

**Grammar**
- ทั้งสองรูปถูกต้อง
- `日曜日にしましょう` เป็นการเสนอ/ตกลงให้กำหนดวันอาทิตย์เป็นแผนร่วม

**Naturalness**
- `では` เป็นรูปเชื่อม “ถ้าอย่างนั้น/เช่นนั้น” ที่ให้โทนเรียบร้อยหรือค่อนข้างเป็นทางการกว่า
- `じゃあ` เป็นรูปพูดที่เป็นกันเองกว่า
- ทั้งสองใช้ได้ แต่ไม่ควรจัดเป็น alternatives ที่เหมือนกันด้าน register โดยไม่มีหมายเหตุ

**Context**
- ตอบรับความพร้อมวันอาทิตย์ที่ B เพิ่งกล่าว
- Context Item ควรแสดงว่า A เป็นผู้รับข้อเสนอ/เห็นด้วย ส่วนการยกระดับเป็นสถานะยืนยันร่วมกันต้องเป็นไปตาม policy ที่กำหนดและมีหลักฐาน actor/scope

**Meaning**
- สื่อว่า “ถ้าอย่างนั้นเอาวันอาทิตย์” ได้ตรงกับ intent
- ไม่ควรทำให้ Saturday proposal กลับมาเป็นแผนที่ยอมรับแล้ว

**ข้อเสนอ**
- คง P01/P02 เป็น draft alternatives ได้ แต่ระบุ register label ต่างกัน
- คง Segment เดียว
- อย่าให้ระบบมองว่า `では` และ `じゃあ` เป็นคำแทนที่มี register เดียวกัน

---

## 4. Summary Matrix — 9 Turns × 4 Dimensions

ตารางนี้เป็น **AI preliminary assessment** ไม่ใช่การให้สถานะมิติจริง

| Turn | Grammar — preliminary | Naturalness — preliminary | Context — preliminary | Meaning — preliminary | Priority finding |
|---|---|---|---|---|---|
| D01-T01 | รูปประโยคสมบูรณ์ | คำเชิญเป็นธรรมชาติ | เหมาะกับฉาก | intent ชัด | อธิบาย nuance `へ／に`; punctuation เป็น style |
| D01-T02 | ทั้งสอง Segment สมบูรณ์ | เป็นธรรมชาติ | acceptance status ต้องพิจารณาความแรงของ `行きたい` | ต้องการไป + ถามเวลา | คงสอง Segment; แยก willingness กับ commitment |
| D01-T03 | ทั้งสองรูปสร้างได้ | เป็นธรรมชาติ | ข้อเสนอเวลาไม่ใช่ mutual agreement | เสนอ 10:00 | แก้ objective หรือเพิ่ม T04 |
| D02-T01 | สมบูรณ์ | เป็นธรรมชาติ | ตั้งคำถามตรง | ถามตำแหน่งสถานี | ไม่มี blocker ทางภาษา |
| D02-T02 | สมบูรณ์ | เป็นธรรมชาติในบริบทบอกทาง | ขาด spatial evidence ว่าสถานีอยู่ตรงไป | ให้เดินตรงไป | เพิ่ม fact/landmark ก่อน mark ANSWERED |
| D02-T03 | สมบูรณ์ | เป็นธรรมชาติ | acknowledgement เท่านั้น | ขอบคุณ | ห้ามอนุมานว่าทางถูกหรือถึงแล้ว |
| D03-T01 | ทั้งสองรูปสร้างได้ | เป็นธรรมชาติ | เสนอวันเสาร์ | ชวนเล่นฟุตบอลที่สวน | บันทึกความต่างด้าน time frame/punctuation |
| D03-T02 | สร้างได้; ต้องอ่าน ellipsis ในบริบท | เป็นธรรมชาติแบบ indirect refusal | Sunday เป็น alternative โดยนัย | เสาร์ไม่สะดวก; อาทิตย์สะดวก | แยก indirect refusal จาก explicit alternative |
| D03-T03 | ทั้งสองรูปถูกต้อง | เป็นธรรมชาติแต่ register ต่าง | ตอบรับวันอาทิตย์ | ตกลงเลือกวันอาทิตย์ | ระบุ `では／じゃあ` register ต่างกัน |

**สถานะระบบยังคง:** ทุกช่องของทั้ง 4 มิติเป็น `Unverified` ตาม fixture

---

## 5. Segment Boundary Review — 15 Segments

การตรวจเชิงโครงสร้างยืนยันว่า Segment text ที่เรียงตาม `sequence_index` ต่อกลับเป็น `utterance` ต้นฉบับครบทั้ง 15 Pattern Segment records

| Turn / Pattern | Segment 1 | Segment 2 | AI boundary view |
|---|---|---|---|
| D01-T01-P01 | 明日、図書館へ行きませんか。 | — | หนึ่ง speech act: invitation |
| D01-T01-P02 | 明日、図書館に行きませんか。 | — | หนึ่ง speech act: invitation |
| D01-T02-P01 | はい、行きたいです。 | 何時に行きますか。 | แบ่งถูกตาม acceptance + follow-up question |
| D01-T03-P01 | 午前十時に行きましょう。 | — | หนึ่ง time proposal |
| D01-T03-P02 | 午前十時にしましょう。 | — | หนึ่ง time proposal |
| D02-T01-P01 | すみません、駅はどこですか。 | — | opener + question เป็น contribution เดียว |
| D02-T02-P01 | この道をまっすぐ行ってください。 | — | หนึ่ง direction instruction |
| D02-T03-P01 | ありがとうございます。 | — | หนึ่ง acknowledgement |
| D03-T01-P01 | 土曜日に公園でサッカーをしませんか。 | — | หนึ่ง invitation |
| D03-T01-P02 | 土曜日、公園でサッカーをしませんか。 | — | หนึ่ง invitation |
| D03-T02-P01 | すみません、土曜日はちょっと…。 | 日曜日なら大丈夫です。 | แบ่งถูกตาม decline/constraint + availability alternative |
| D03-T03-P01 | では、日曜日にしましょう。 | — | หนึ่ง acceptance/revised-plan response |
| D03-T03-P02 | じゃあ、日曜日にしましょう。 | — | หนึ่ง acceptance/revised-plan response |

**ข้อควรระวัง:** การที่ Segment ต่อกลับได้ตรงกันพิสูจน์เพียง structural integrity ไม่ได้พิสูจน์ว่า boundary ทุกจุดถูกต้องในเชิง discourse หรือ communicative intent จนกว่าจะผ่าน Human Review

---

## 6. Fixture / Context Findings ที่ต้องแก้ก่อนสร้าง Blueprint

### F-01 — D01 objective กับ dialogue state ไม่ตรงกัน

- Current objective: “agree on a time”
- Current final turn: A เสนอ 10:00
- Current final state: `meeting-time-1 = PROPOSED`; ยังไม่ยืนยันว่า B ตกลง

**ทางเลือก:** เปลี่ยน objective ให้สอดคล้องกับการเสนอเวลา หรือเพิ่ม Turn ที่ B ตอบรับ ห้ามใช้คำว่า agreed/confirmed กับ 10:00 ใน output ปัจจุบัน

### F-02 — D02 direction ไม่มีหลักฐานปลายทาง

- Current question: `駅はどこですか。`
- Current answer: `この道をまっすぐ行ってください。`
- Missing: ข้อเท็จจริง/แผนที่ว่าเดินตรงแล้วจะถึงสถานี

**ทางเลือก:** เพิ่ม spatial fact ที่มี provenance หรือปรับ direction ให้ระบุ landmark/จุดหมายมากพอ ห้าม auto-mark `ANSWERED` โดยดูเพียงว่ามีคำตอบ

### F-03 — D03 Sunday alternative เป็น pragmatic inference

- `日曜日なら大丈夫です` บอกความพร้อมในวันอาทิตย์
- การตีความเป็น proposal อาศัยบริบทคำเชิญก่อนหน้า
- ควรระบุว่าเป็น implied alternative/availability offer ไม่ใช่ explicit question/proposal

### F-04 — Register ต้องเป็น metadata ของ Pattern

- `では` กับ `じゃあ` ต่างกันด้าน register
- อย่ารวม alternatives ที่มีความต่างด้าน register ให้เป็น interchangeable โดยไม่มีเงื่อนไข
- D01/D03 ทั้งชุดต้องกำหนดให้ชัดว่า “casual-polite beginner dialogue” หมายถึงอะไร เช่น ระดับความสุภาพต่อกันและความเป็นกันเอง

### F-05 — N5-compatible ไม่ใช่การรับรองว่าเป็น N5 อย่างเป็นทางการ

JLPT ระบุว่าไม่ได้เผยแพร่ Test Content Specifications ที่เป็นรายการ vocabulary/kanji/grammar หลังการปรับข้อสอบปี 2010 และให้ใช้ Summary of Linguistic Competence, test composition และ sample questions แทน ดังนั้น:
- ใช้คำว่า `Beginner / N5-oriented` หรือ `N5-compatible target` เป็น internal editorial target ได้
- ห้ามกล่าวว่าแต่ละรูปเป็น “N5 official grammar” โดยไม่มีหลักฐาน
- ต้องกำหนด internal level rubric เช่น vocabulary familiarity, kanji load, grammar prerequisites, pragmatic complexity และ reading burden
- D03-T02 มี pragmatic nuance ที่อาจยากกว่ารูปไวยากรณ์พื้นฐาน แม้รูปประโยคสั้น

---

## 7. Recommended Non-destructive Revision List

รายการต่อไปนี้เป็นข้อเสนอสำหรับ Fixture revision ถัดไปเท่านั้น:

| ID | Priority | Proposed action | Must preserve |
|---|---|---|---|
| F-01 | Blocker | แก้ D01 objective หรือเพิ่ม Turn ยืนยันเวลา | Original D01-T01–T03, history และ status evidence |
| F-02 | Blocker | เพิ่ม spatial fact/landmark ให้ D02 | Original utterances และ source IDs |
| F-03 | High | ปรับ label/meaning ของ Sunday availability เป็น implied alternative | Original wording และ Segment 2 |
| F-04 | Medium | เพิ่ม register metadata ให้ D01/D03 patterns | Pattern IDs และ utterance text |
| F-05 | High | เพิ่ม internal learner-level rubric และทำ level review แยก | ห้ามอ้าง N5 official list |
| F-06 | Medium | กำหนด punctuation style สำหรับ comma/ellipsis/full stop | Punctuation แยกจาก Character Tokens |
| F-07 | Medium | แยก willingness / acceptance / commitment / confirmation ใน Context policy | Participant-specific actor/scope/evidence |

ไม่มีรายการใดอนุญาตให้แก้ Fixture โดยอัตโนมัติ

---

## 8. แหล่งอ้างอิงภายนอก

1. **Japan Foundation — Irodori, Grammar Notes, Lesson 6: Directions**  
   https://www.irodori.jpf.go.jp/assets/data/Grammar_all.pdf  
   ใช้ยืนยันว่ารูป `駅はどこですか` เป็นรูปถามตำแหน่งที่มีใช้ในสื่อการสอน และ `この道をまっすぐ行って…ください` เป็นโครงสร้างบอกทางที่พบได้ พร้อมชี้ว่าการบอกทางที่ครบขึ้นมักมีลำดับการเดิน/จุดเลี้ยว/landmark

2. **Japan Foundation — MARUGOTO Plus, V-てください**  
   https://a2.marugotoweb.jp/en/grammar/description/006.html  
   ใช้ตรวจหน้าที่ของ `V-てください` ในการให้คำแนะนำหรือคำสั่งอย่างสุภาพ และตัวอย่างการบอกทาง

3. **NINJAL Research Papers (2018), “LINEでの日本語母語話者からの誘いを非母語話者はどう断っているか”**  
   https://repository.ninjal.ac.jp/record/1434/files/papers1409.pdf  
   ใช้เป็นหลักฐานว่าการปฏิเสธคำเชิญแบบอ้อมขึ้นกับความสัมพันธ์และสถานการณ์ และรูปแบบการปฏิเสธอาจถูกตีความต่างกัน ไม่ควรสอนเป็นสูตรวัฒนธรรมที่ใช้ได้เสมอ

4. **J-STAGE, “日本語教育における『価値観』を再考する”**  
   https://www.jstage.jst.go.jp/article/kotoba/46/0/46_235/_pdf/-char/ja  
   ใช้ประกอบข้อควรระวังว่าผู้เรียนอาจตีความบทสนทนาตามประสบการณ์/ค่านิยมที่ต่างกัน และการอธิบาย pragmatic meaning ต้องไม่เหมารวมวัฒนธรรม

5. **Official JLPT FAQ — Test Content Specifications**  
   https://jlpt.jp/sp/e/faq/index.html  
   ใช้ยืนยันว่า JLPT ไม่เผยแพร่รายการ vocabulary/kanji/grammar specifications แบบเดิมหลังการปรับปี 2010 และแนะนำให้พิจารณา summary of linguistic competence, test composition และ sample questions แทน

6. **University of Portland — Beginning Japanese for Professionals, Location Particles に and へ**  
   https://content.library.pdx.edu/files/PDXScholar/japanese-prof-2/files/assets/common/downloads/Microsoft%20Word%20-%20front-matter.docx.pdf  
   ใช้ประกอบความต่างโดยทั่วไปของ `に` ที่เน้น endpoint กับ `へ` ที่เน้น direction และข้อสังเกตว่าหลายบริบทใช้ได้ทั้งสองรูป

7. **Unicode Consortium — Unicode Standard Annex #29, Unicode Text Segmentation**  
   https://www.unicode.org/reports/tr29/  
   ใช้เป็นมาตรฐาน normative สำหรับ Extended Grapheme Cluster; ต้อง pin Unicode/segmentation version และทดสอบตาม Japanese-focused golden tests ก่อนเลือก implementation library

---

## 9. Final Status and Gate Consequence

| Gate / Work | Status after this review |
|---|---|
| AI-assisted linguistic/context pre-review | COMPLETED |
| Structural Pattern/Segment verification | COMPLETED |
| Human review of Japanese patterns and segments (RG-02) | PENDING — NOT AVAILABLE IN THIS WORK SESSION |
| Grammar / Naturalness / Context / Meaning approval | ALL UNVERIFIED |
| Fixture corrections F-01 / F-02 | OPEN — owner decision/revision required |
| Character Token Blueprint (RG-03) | BLOCKED until relevant pattern/segment review and blueprint approval |
| MC-1 and MC-2A/B/C/D contract approval | STILL REQUIRES EXPLICIT PROJECT-OWNER REVIEW |
| ECP-1 source/license gate | OPEN; no external corpus import |
| ECP-MC-3 implementation | NOT AUTHORIZED |

**ข้อสรุป:** รอบ AI review นี้ปิดงานวิเคราะห์เบื้องต้นได้ แต่ไม่ปิด RG-02 และไม่ปลดล็อก RG-03 หรือ ECP-MC-3. หากไม่มีผู้ตรวจภาษามนุษย์ ให้ใช้ผลนี้เป็น research note สำหรับปรับ fixture และเก็บสถานะ Unverified ต่อไป ไม่ควรเปลี่ยนข้อจำกัดด้านคุณภาพเป็นการอนุมัติโดยปริยาย


## 10. Superseding Project Owner Decision — AI-Only Research Review

On 2026-12-02, the Project Owner explicitly authorized the AI-only research review approach because no human language reviewer is currently available. The policy is recorded in [AI-Only Research Review Policy](ai-only-research-review-policy.md).

This decision supersedes the earlier statement in Sections 9 and 9.1 that RG-02 must remain blocked solely pending Human Review. It does **not** turn AI analysis into Human Review.

The Pilot fixture has now been updated with explicit AI review metadata:
- Fixture release status: `AI_REVIEWED_RESEARCH_ONLY`
- 9 Turns, 13 Candidate Patterns and 15 Segments: AI-reviewed for isolated research
- original `review_status = NEEDS_REVIEW` retained
- human review status: `NOT_PERFORMED`
- all 36 Grammar/Naturalness/Context/Meaning dimension values remain `Unverified`

### 10.1 Research resolution outcomes

See [Pilot Research Resolution Register](multi-sentence-pilot-research-resolution-register-2026-12-02.md).

- F-01: D01 objective metadata clarified to match a proposal of 10:00; no mutual confirmation is claimed.
- F-02: B's direction is a response, but route-to-station accuracy remains Unverified; no spatial fact was invented.
- F-03: Sunday availability is explicit; the alternative-proposal force is recorded as contextually implied.
- F-04: D03-T03 records separate register notes for `では` and `じゃあ`.
- F-05: internal N5-compatible target rubric created; no official JLPT grammar list is claimed.
- F-06: punctuation remains separate; house style remains open.
- F-07: willingness, proposal, acceptance, commitment and confirmation remain distinct.

### 10.2 Character Token Blueprint

A provisional [Character Token Blueprint v0.1](fixtures/multi-sentence-character-token-blueprint-v0.1.json) has been generated from the 13 Candidate Patterns:
- 177 Character Token instances;
- 24 punctuation instances;
- 61 distinct grapheme values;
- all 13 Pattern and 15 Segment strings reconstruct exactly;
- duplicate graphemes retain distinct instance IDs;
- REQUIRED / ALTERNATIVE / DECOY roles remain unassigned;
- Unicode 18.0.0 is a proposed target, but the runtime/library is not selected and the official conformance test has not been run.

### 10.3 Current interpretation

RG-02 is now `AI_REVIEWED_RESEARCH_ONLY`, not PENDING solely because no human reviewer is available. RG-03 has a research-only draft Blueprint and awaits Project Owner approval. Neither status is Human Approval, linguistic certification, benchmark approval or player-facing release.

MC-1/MC-2A/B/C/D design approval, ECP-1 external corpus clearance and explicit ECP-MC-3 implementation authorization remain separate gates.
