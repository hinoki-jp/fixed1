# ECP-MC Pilot Fixture v0.1 — AI-Assisted Linguistic Pre-Review

**สถานะ:** Preliminary review aid only — NOT human-reviewed, NOT approved  
**Scope:** Japanese candidate patterns in MC-D01, MC-D02, MC-D03 (9 Turns)  
**Source:** `docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json`  
**Purpose:** เตรียมประเด็นให้ผู้ตรวจภาษาญี่ปุ่นพิจารณาอย่างเป็นระบบ โดยไม่เปลี่ยนสถานะของ Fixture

---

## 1. ข้อจำกัดของการตรวจรอบนี้

เอกสารนี้เป็นการวิเคราะห์เบื้องต้นโดย AI เพื่อช่วยชี้จุดที่ควรตรวจ ไม่ใช่ Human Review และไม่ใช่หลักฐานรับรองความถูกต้องของภาษาญี่ปุ่น

- ห้ามนำข้อสังเกตนี้ไปเปลี่ยน `NEEDS_REVIEW` เป็น `REVIEWED` หรือ `APPROVED`
- Grammar, Naturalness, Context และ Meaning ต้องได้รับการตัดสินแยกกันโดยผู้ตรวจ
- Punctuation และ learner-level suitability ต้องพิจารณาแยกจากสี่มิติหลัก
- คำแนะนำเป็นคำถาม/ประเด็นสำหรับ review ไม่ใช่การแก้ข้อความต้นฉบับโดยอัตโนมัติ
- ทุก candidate pattern ยังคงเป็น draft evidence; alternative ไม่กลายเป็น accepted answer จากการปรากฏใน Fixture

## 2. Preliminary observations ราย Turn

### MC-D01 — Plan / Invitation

#### D01-T01 — Invite B to go to the library tomorrow

**Primary:** `明日、図書館へ行きませんか。`  
**Alternative:** `明日、図書館に行きませんか。`

- ทั้ง `へ` และ `に` ใช้กับ `行く` เพื่อระบุจุดหมายได้; ความต่างด้านนัย/การเน้นทิศทางควรให้ผู้ตรวจยืนยันว่าเหมาะจะสอนเป็น Alternative ในระดับเป้าหมายหรือไม่
- รูป `行きませんか` ทำหน้าที่เป็นคำเชิญที่เป็นธรรมชาติในบริบทนี้
- ตรวจว่าการใช้ comma หลัง `明日` สอดคล้องกับ punctuation style ที่กำหนดหรือไม่
- Context event ควรเป็น proposal จาก A เท่านั้น; การส่งถึง B ไม่ได้พิสูจน์ว่า B ยอมรับ

**Human reviewer should decide:** ทั้งสองรูปควรเป็น accepted alternatives สำหรับ intent เดียวกันหรือไม่ และจะอธิบายความต่างของ `へ／に` อย่างไรโดยไม่ทำให้ผู้เรียนเข้าใจว่าใช้แทนกันได้ทุกบริบท

#### D01-T02 — Accept the invitation and ask what time

**Candidate:** `はい、行きたいです。何時に行きますか。`

- Candidate มีสอง communicative segments: (1) `はい、行きたいです。` ตอบรับ/แสดงความประสงค์ และ (2) `何時に行きますか。` ถามเวลานัด
- การแบ่งเป็นสอง Segment ไม่จำเป็นต้องแยกเป็นสอง Turn; เป็น contribution เดียวของ B
- `はい、行きたいです。` สื่อความต้องการไปและอาจทำหน้าที่เป็นการตอบรับคำเชิญในบริบทนี้ แต่ผู้ตรวจควรพิจารณาว่าชัดพอสำหรับ Context status `ACCEPTED` หรือไม่
- `何時に行きますか。` เข้าใจได้และเป็นรูปคำถามเวลา; ผู้ตรวจอาจพิจารณาว่า `何時に行きましょうか。` จะเหมาะกว่าเมื่อถามเพื่อวางแผนร่วมกันหรือไม่ โดยไม่แก้ draft เอง
- Status Event การตอบรับควรอ้าง Segment 1; Question Event ควรอ้าง Segment 2

**Human reviewer should decide:** การแบ่ง Segment, ความชัดเจนของการตอบรับ, register และรูปคำถามเวลาที่เหมาะกับความสัมพันธ์ของเพื่อน

#### D01-T03 — Propose 10 a.m.

**Primary:** `午前十時に行きましょう。`  
**Alternative:** `午前十時にしましょう。`

- ทั้งสองรูปฟังเป็นธรรมชาติในฐานะการเสนอเวลานัด
- รูปแรกเน้น “ไปตอนสิบโมง”; รูปที่สองเน้น “ตกลงกำหนดเป็นสิบโมง”
- ตรวจว่า `午前十時` เหมาะกับระดับเป้าหมายและรูปแบบตัวเลข/คันจิที่ต้องการใช้ใน Pilot หรือไม่
- คำตอบนี้ตอบคำถามเรื่องเวลาและเสนอเวลาใหม่ใน Segment เดียว

**Human reviewer should decide:** ยอมรับทั้งสอง pattern หรือไม่ และต้องการให้ความต่างของ `行きましょう／しましょう` เป็น learning point หรือไม่

### MC-D02 — Asking for Directions

#### D02-T01 — Ask where the station is

**Candidate:** `すみません、駅はどこですか。`

- เป็นรูปถามตำแหน่งที่เป็นธรรมชาติและสุภาพ
- `すみません` เหมาะกับการเริ่มถามคนแปลกหน้าหรือผู้ช่วย
- ตรวจ punctuation ของ comma หลัง `すみません` และความเหมาะสมของ `駅は` ในบริบทนี้

**Human reviewer should decide:** ระดับความสุภาพและความเหมาะสมกับ beginner/N5 target

#### D02-T02 — Give a direction

**Candidate:** `この道をまっすぐ行ってください。`

- รูป `Vてください` ให้คำแนะนำ/คำสั่งอย่างสุภาพและเหมาะกับการบอกทาง
- ประโยคบอกให้เดินตรงไปตามถนนนี้ แต่ไม่ได้ระบุชัดว่าสถานีอยู่ตรงไหนหรือมีจุดสังเกตใด
- หากเป้าหมายคือ “ให้ทิศทางหนึ่งขั้น” อาจเพียงพอ; หากต้องการตอบคำถาม `駅はどこですか` อย่างครบถ้วน ควรกำหนดฉากให้สถานีอยู่ตรงไปข้างหน้า หรือให้ผู้ตรวจพิจารณาว่าควรมีข้อมูลปลายทางเพิ่มหรือไม่
- อย่าเพิ่มประโยคหรือสถานที่ลง Fixture ก่อน Human review เพราะจะเปลี่ยนข้อมูลและความยากของ Pilot

**Human reviewer should decide:** คำตอบปัจจุบันเพียงพอสำหรับ Context/Meaning หรือควรปรับสถานการณ์หรือ Candidate utterance

#### D02-T03 — Thank B

**Candidate:** `ありがとうございます。`

- เป็นคำขอบคุณที่เป็นธรรมชาติและสุภาพ
- เป็น acknowledgement ที่เหมาะกับการปิดการแลกเปลี่ยนสั้น ๆ
- ต้องไม่ตีความคำขอบคุณว่า A ยืนยันว่าทิศทางถูกต้องหรือไปถึงสถานีแล้ว

**Human reviewer should decide:** เหมาะกับ register และจุดจบของบทสนทนาหรือไม่; Context status ควรบันทึกเพียง acknowledgement

### MC-D03 — Context Revision / Alternative Plan

#### D03-T01 — Invite B to play soccer on Saturday

**Primary:** `土曜日に公園でサッカーをしませんか。`  
**Alternative:** `土曜日、公園でサッカーをしませんか。`

- ทั้งสองรูปสื่อคำเชิญได้และเข้าใจได้
- รูปแรกทำเครื่องหมายเวลา `土曜日に` ชัดเจน; รูปที่สองใช้ comma เป็นการตั้งหัวข้อเวลา/ฉากก่อนตามด้วยกิจกรรม
- ตรวจว่า comma style ใน Alternative เป็นสิ่งที่ต้องการสอนหรือเป็นเพียง variation ด้านการเขียน

**Human reviewer should decide:** ทั้งสองรูปมีความเหมาะสมใน register เดียวกันหรือไม่ และจะกำหนด punctuation/segment convention อย่างไร

#### D03-T02 — Decline Saturday and offer Sunday

**Candidate:** `すみません、土曜日はちょっと…。日曜日なら大丈夫です。`

- เป็นกลยุทธ์ปฏิเสธอย่างอ้อมค้อมที่พบได้ในบทสนทนาภาษาญี่ปุ่น; `土曜日はちょっと…` เว้นส่วนที่ไม่พูดตรง ๆ
- `日曜日なら大丈夫です。` แสดงว่าวันอาทิตย์สะดวก แต่การถือว่าเป็น “ข้อเสนอวันอาทิตย์” อาศัยบริบทของบทสนทนา
- Candidate มีสอง communicative segments: (1) ปฏิเสธ/แสดงข้อจำกัดวันเสาร์ และ (2) เสนอความพร้อมวันอาทิตย์
- เครื่องหมาย `…` และ `。` หลังวลีที่เว้นไว้เป็นประเด็น style; ผู้ตรวจควรกำหนดรูปแบบให้คงเส้นคงวา เช่น จำนวน ellipsis glyphs และตำแหน่ง full stop
- Status Event `DECLINED` และ Saturday constraint ควรอ้าง Segment 1; Sunday proposal ควรอ้าง Segment 2

**Human reviewer should decide:** ความเป็นธรรมชาติของการปฏิเสธแบบอ้อมค้อม, ความชัดเจนของ Sunday alternative, punctuation style และการแบ่ง Segment

#### D03-T03 — Accept Sunday

**Primary:** `では、日曜日にしましょう。`  
**Alternative:** `じゃあ、日曜日にしましょう。`

- ทั้งสองรูปใช้ตอบรับข้อเสนอวันอาทิตย์ได้
- `では` มีน้ำเสียงเป็นทางการ/เรียบร้อยกว่า `じゃあ`; ทั้งสองอาจเหมาะกับเพื่อนที่ใช้ casual-polite register แต่ต้อง review ให้ตรงกับ register ที่ระบุไว้
- `日曜日にしましょう` สรุปการตกลงวัน ไม่ได้ทำให้ข้อเสนอวันเสาร์กลับมาเป็นข้อตกลง

**Human reviewer should decide:** ความสอดคล้องของ register ระหว่างสอง Alternative และการเลือกคำเชื่อมเริ่มประโยค

## 3. Cross-Turn review points

1. D01-T01 → D01-T02 → D01-T03: invitation, response/question, and time proposal ต้องเชื่อมกันโดยไม่ยกระดับการตอบรับเกินกว่าหลักฐานในข้อความ
2. D02-T01 → D02-T02 → D02-T03: คำตอบต้องเพียงพอต่อคำถามเรื่องตำแหน่ง และคำขอบคุณไม่ใช่การยืนยันข้อเท็จจริง
3. D03-T01 → D03-T02 → D03-T03: Saturday proposal ต้องถูก decline; Sunday ต้องเป็น alternative ที่ถูก accept; ห้ามคง Saturday เป็น agreed plan
4. ทุก Context Status Event ต้องผูกกับ Segment ที่เป็นแหล่งหลักฐานเมื่อ Turn มีหลาย Segment
5. การสื่อสารถึง Addressee ไม่ได้พิสูจน์ว่า Addressee เชื่อหรือยอมรับข้อเท็จจริง
6. การ review Candidate หนึ่งรายการไม่อนุมัติ Candidate อื่นโดยอัตโนมัติ

## 4. Recommended review record

Human reviewer ควรบันทึกต่อ Turn/Pattern:
- reviewer identity/role และวันที่
- Grammar, Naturalness, Context, Meaning แยกกัน พร้อมเหตุผล
- punctuation และ learner-level suitability
- register และ intended interpretation
- approved/rejected/needs-revision decision ราย Pattern
- Segment boundaries และ Context Status Event ที่อ้าง Segment นั้น
- ข้อจำกัดหรือบริบทที่ทำให้ Pattern ใช้ได้

## 5. Exit status

**AI-assisted pre-review:** Completed as a review aid.  
**Human linguistic/context review:** Pending.  
**Fixture release status:** Draft / NEEDS_REVIEW.  
**Four evaluation dimensions:** Unverified for every Turn.  
**Character Token blueprint/inventory:** Must remain blocked until relevant pattern review is complete.

เอกสารนี้ช่วยจัดเตรียม Human Review เท่านั้น ไม่ผ่าน RG-02 และไม่อนุญาตให้เริ่ม ECP-MC-3 implementation.
