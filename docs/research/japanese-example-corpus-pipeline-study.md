# Japanese Example Corpus Pipeline (ECP) — Study and Research Proposal

**สถานะเอกสาร:** Research / Further Study — ยังไม่ใช่ข้อกำหนด implementation  
**วันที่จัดทำ:** 2026-12-02  
**ชื่อชั่วคราว:** Japanese Example Corpus Pipeline (ECP)  
**ขอบเขต:** งานศึกษาและเตรียมคลังตัวอย่างภาษาญี่ปุ่นแบบแยกส่วนจาก Character Token Foundation (CTF) และหน้า Streamlit Gameplay Test Lab

---

## 1. วัตถุประสงค์และเหตุผล

จำนวนประโยคเดี่ยวที่มีอยู่น้อยเกินไปสำหรับการทดสอบการสื่อสารหลาย Turn อย่างมีความหมาย และปัจจุบันยังไม่มีพื้นที่ทดลองที่ผู้เล่นสามารถประกอบประโยคหลายประโยคต่อเนื่องกันได้จริง ดังนั้น ECP จึงต้องมีสองผลลัพธ์ที่สัมพันธ์กันแต่แยกขอบเขตชัดเจน: (1) คลังตัวอย่างที่มีบริบทและผ่านการตรวจสอบ และ (2) แผน/ต้นแบบ Composition Experiment สำหรับทดลองสร้างประโยคหลาย Turn โดยใช้ Character Tokens ใน Workspace แยกจากหน้า Gameplay Test Lab ปัจจุบัน เราจึงต้องมีคลังตัวอย่างที่รองรับทั้งประโยคเดี่ยว กลุ่มประโยค บทสนทนา และชุดข้อมูลที่ผ่านการตรวจสอบเพื่อใช้ในเกม

เป้าหมายไม่ใช่การสะสมประโยคให้ได้จำนวนมากที่สุด แต่เป็นการสร้างตัวอย่างที่มีหลักฐานที่มา มีบริบท ผู้พูด ผู้ฟัง เจตนาสื่อสาร และความสัมพันธ์ระหว่าง Turn ที่ตรวจสอบได้

ECP ต้องช่วยให้เราทดสอบได้ว่า:

- ประโยคต่อเนื่องกันสัมพันธ์กันทางความหมายและการสนทนาหรือไม่
- ผู้พูด/ผู้ฟังและความสัมพันธ์ระหว่างกันมีผลต่อการเลือกภาษาอย่างไร
- Turn ก่อนหน้าจำกัดหรือเปิดทางเลือกให้ Turn ถัดไปอย่างไร
- Intent เดียวกันสื่อสารได้ด้วย Construction มากกว่าหนึ่งแบบหรือไม่
- การเปลี่ยนคำหรือ Particle เปลี่ยนความหมาย ความสัมพันธ์ หรือความเหมาะสมกับบริบทอย่างไร
- Scenario เดียวกันนำไปสร้างโจทย์ Word-first และ Sentence-first ได้หรือไม่

**หลักการแกนกลาง:** เรากำลังสร้างคลังสถานการณ์สำหรับฝึกคิดและสื่อสาร ไม่ใช่เพียงคลังประโยคสำหรับเพิ่มจำนวนโจทย์

## 2. สถานะและขอบเขตของงาน

ECP เป็นงานศึกษาและพัฒนาแยกจากงาน Character Token Foundation (CTF)

| งาน | ความรับผิดชอบ |
|---|---|
| CTF / World / Token | กติกาโลก ตำแหน่ง Cell การเคลื่อนที่ Token วงจรชีวิต การชน และการเก็บ Token |
| ECP | Source research, candidate sentences, provenance, dialogue, context, intent, linguistic review และ dataset release |
| Game / Scenario integration ในอนาคต | อ่านข้อมูล Scenario ที่ผ่านการอนุมัติและแปลงเป็นโจทย์ตามสัญญาข้อมูลที่ออกแบบภายหลัง |

### ข้อห้ามในระยะศึกษา

- การทดลองสร้างประโยคหลาย Turn เป็นเป้าหมายสำคัญของ ECP แต่ต้องเริ่มจากการวางแผนและออกแบบ Test Contract ก่อน ไม่ใช่แก้หน้าเว็บทดสอบเดิมทันที
- Character Token ใน Composition Experiment ต้องสร้างจาก Test Blueprint / Curated Fixture ที่ตรวจสอบแล้ว ไม่สร้างจาก Raw Corpus หรือ Candidate Sentence โดยตรง
- การประกอบ Character Token ใน Workspace เป็นหน้าที่ของ Experimental Composition Layer แยกจาก World Pickup Entity และไม่ถือว่าเป็นการเปลี่ยนกติกา CTF

- ไม่แก้ `app.py`, `gameplay_test_app.py`, หน้า Streamlit Gameplay Test Lab หรือ UI ทดสอบปัจจุบัน
- ไม่เพิ่ม ECP importer, database, pipeline runtime, game module หรือ dependency ในระยะนี้
- ไม่สร้าง Token, Word Token หรือ Character Token จากประโยค Corpus โดยตรง
- ไม่แก้ Sentence Engine, SentenceData Schema, SentenceValidator หรือ Dictionary Engine
- ไม่ให้ Corpus ดิบกำหนดคำตอบเกมหรือกลายเป็น Accepted Answer โดยอัตโนมัติ
- ไม่ใช้ `jitendex.db` และไม่ออกแบบขั้นตอนที่ต้องพึ่งพาไฟล์ดังกล่าว
- ไม่เปลี่ยนแผน CTF หรือเริ่ม CT-5 ด้วยเหตุจาก ECP
- ไม่ถือว่าการตรวจสอบอัตโนมัติหรือผลจาก AI เป็นการอนุมัติภาษาขั้นสุดท้าย

เอกสารนี้เป็นการบันทึกแนวทางและผลการศึกษาเท่านั้น การเขียนโค้ด การดาวน์โหลด Corpus จำนวนมาก การสร้างฐานข้อมูล และการเชื่อมเข้ากับเกม ต้องผ่านการอนุมัติแยกในภายหลัง

## 3. แบบจำลองข้อมูล 4 ระดับ

ต้องแยกข้อมูลเป็นคนละชั้น เพราะแต่ละชั้นมีความหมายและเกณฑ์รับรองต่างกัน

### Level 1 — Sentence

ประโยคเดี่ยวพร้อมข้อความต้นฉบับ คำแปล (ถ้ามี) ID ต้นทาง ผู้สร้าง ใบอนุญาต และข้อมูล provenance

ตัวอย่างประกอบแนวคิด: `私は学校に行きます。`

ประโยคที่มีคุณภาพไม่ได้แปลว่าเรารู้บริบทหรือ Turn ที่ควรวางประโยคนั้น

### Level 2 — Sentence Group

กลุ่มประโยคที่สัมพันธ์กันตามหัวข้อหรือ Communicative Function เช่น นัดหมาย ถามเวลา ตอบรับ ปฏิเสธ หรือให้เหตุผล

การจัดกลุ่มเป็นเพียงความสัมพันธ์เพื่อค้นหาและคัดเลือก ไม่ใช่หลักฐานว่าประโยคเหล่านั้นเป็นบทสนทนาต่อเนื่องกัน

### Level 3 — Dialogue / Scenario

บทสนทนาหลาย Turn ที่ระบุ Context, Participants, Speaker, Addressee, Intent, ความสัมพันธ์ระหว่าง Turn และข้อมูลที่ผู้พูดทราบร่วมกัน

Dialogue อาจประกอบขึ้นจากประโยคหลายแหล่งหรือเขียนขึ้นใหม่ได้ แต่ต้องระบุวิธีสร้างและที่มาของแต่ละ Turn อย่างตรงไปตรงมา

### Level 4 — Learning / Gameplay Dataset

Scenario ที่ผ่านการตรวจสอบตามวัตถุประสงค์เฉพาะ มี Intent, Context, Accepted Answers, Construction Variations, Evaluation Evidence และสถานะอนุมัติ

การผ่านการตรวจสอบในชั้น Sentence ไม่ทำให้ Dialogue หรือ Gameplay Dataset ผ่านการอนุมัติโดยอัตโนมัติ

## 4. Source Research และข้อกำหนดด้านสิทธิ์

แหล่งข้อมูลที่น่าเชื่อถือมีประโยชน์ต่อการศึกษา แต่ความน่าเชื่อถือของสถาบันหรือเว็บไซต์ไม่เท่ากับสิทธิ์ในการคัดลอก ดัดแปลง แจกจ่าย หรือใช้เชิงพาณิชย์ ต้องบันทึกเงื่อนไขเป็นรายแหล่งและเมื่อจำเป็นเป็นราย record

### 4.1 Tatoeba — แหล่งเริ่มต้นสำหรับ Candidate Sentence

หน้า Downloads ให้ข้อมูลประโยคและความสัมพันธ์ระหว่างประโยค รวมถึง sentence ID, base/translation relation, links, tags และ lists ซึ่งเหมาะกับการสร้าง Candidate Pool และเก็บ provenance

ข้อควรระวัง:

- ข้อความทั่วไปของ Tatoeba ใช้ CC BY 2.0 FR เป็นค่าเริ่มต้นตามคำอธิบาย Terms of Use
- ชุด export ที่ระบุ CC0 มีเฉพาะประโยคที่เข้าเงื่อนไข CC0 เท่านั้น ไม่ใช่ประโยคทั้งหมด
- CC0 ใช้ได้กับ Original Sentences ที่ผู้สร้างเลือกให้เป็น CC0; คำแปลเป็น derivative และไม่สามารถยกระดับเป็น CC0 โดยพลการ
- Audio มีสิทธิ์แยกจากข้อความ ต้องตรวจสอบรายผู้บันทึก/ไฟล์
- ต้องเก็บผู้สร้างและ attribution สำหรับ CC BY และรักษาความสัมพันธ์ของคำแปลกับต้นฉบับ

**บทบาทที่เสนอ:** Primary Candidate Acquisition Source โดยเริ่มจาก records ที่ใบอนุญาตและ attribution ตรวจสอบได้เท่านั้น

Official references:
- https://tatoeba.org/en/downloads
- https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- https://en.wiki.tatoeba.org/articles/show/cc0-contributions

### 4.2 JESC — Candidate Discovery สำหรับภาษาพูด

หน้าโครงการ Stanford ระบุว่า JESC เป็น Japanese-English Subtitle Corpus ที่สร้างจากการรวบรวมคำบรรยายภาพยนตร์และโทรทัศน์จากอินเทอร์เน็ต มีประมาณ 2.8 ล้านคู่ประโยค และมีตัวอย่างภาษาพูด colloquial รวมถึงข้อความบรรยายและ narrative

ข้อควรระวัง:

- หน้าโครงการทางการระบุเพียง Creative Commons (CC) แต่ไม่ได้ระบุชนิดย่อยของใบอนุญาตอย่างชัดเจนบนหน้าเดียวกัน
- มีแหล่งเผยแพร่/สำเนาบุคคลที่สามระบุ CC BY-SA 4.0 แต่ข้อมูลบุคคลที่สามนั้นยังไม่ใช่หลักฐานแทนเงื่อนไขของ official release
- เนื้อหามาจาก subtitle ที่ crawl จากภาพยนตร์และโทรทัศน์ จึงต้องตรวจสอบขอบเขตสิทธิ์ของชุดข้อมูลและข้อจำกัดจากเนื้อหาต้นทางเพิ่มเติม
- งานวิจัยต้นทางรายงานความเสี่ยงด้านคุณภาพของ subtitle เช่น spelling, grammar, OCR และ translation noise; จึงไม่ควรถือเป็น Accepted Answer โดยตรง
- ต้องตรวจสอบ license file / release metadata ที่มากับไฟล์จริงก่อนดาวน์โหลดเพื่อใช้ในระบบหรือเผยแพร่

**บทบาทที่เสนอ:** Candidate Discovery / Research-only จนกว่าจะยืนยันใบอนุญาตของ release ที่จะใช้ได้ชัดเจน ห้ามใช้เป็น Player-facing corpus ในระยะนี้

Official references:
- https://nlp.stanford.edu/projects/jesc/index.html
- https://arxiv.org/abs/1710.10639

### 4.3 BCCWJ / BCCWJ1 — แหล่งอ้างอิงภาษาเขียน

BCCWJ มีข้อมูลภาษาญี่ปุ่นร่วมสมัยจากหลาย genre เช่น หนังสือ นิตยสาร หนังสือพิมพ์ รายงานธุรกิจ Blog เว็บบอร์ด ตำรา และเอกสารกฎหมาย รวมประมาณ 104.3 ล้านคำในชุด BCCWJ1

ข้อควรระวัง:

- NINJAL กำลังพัฒนา BCCWJ2 และเรียกชุดเดิมว่า BCCWJ1
- Shonagon ให้บริการค้นหาออนไลน์โดยไม่ต้องสมัคร ส่วน Chunagon และ Paid Edition มีเงื่อนไขสัญญาการใช้งาน
- NINJAL ระบุว่าคำขอใช้เชิงพาณิชย์พิจารณาเป็นรายกรณี
- FAQ ระบุให้ติดต่อ NINJAL เมื่อมีโอกาสพัฒนาเป็นผลิตภัณฑ์ และมีข้อจำกัดเกี่ยวกับการใช้ข้อความที่ดึงจาก Corpus ในการพัฒนาผลิตภัณฑ์
- ไม่ควร scrape ผลค้นหา หรือคัดลอกข้อความจาก BCCWJ เข้า Candidate Store / Player-facing Dataset โดยไม่มีการยืนยันสิทธิ์เป็นลายลักษณ์อักษร

**บทบาทที่เสนอ:** Reference / Usage Verification Source สำหรับศึกษาการใช้ภาษาเขียนและตรวจสอบรูปแบบภายใต้ขอบเขตการใช้ที่อนุญาต ไม่ใช่แหล่งนำเข้าประโยคโดยอัตโนมัติ

Official references:
- https://clrd.ninjal.ac.jp/bccwj/en/
- https://clrd.ninjal.ac.jp/bccwj/en/qa.html
- https://clrd.ninjal.ac.jp/bccwj/en/fee.html

### 4.4 CSJ — แหล่งอ้างอิงภาษาพูดจริง

CSJ เป็นฐานข้อมูลภาษาพูดภาษาญี่ปุ่นที่ NINJAL, NICT และ Tokyo Institute of Technology ร่วมพัฒนา มีข้อมูลเสียงและข้อมูลภาษาสำหรับงานวิจัยด้านภาษาพูด

ข้อควรระวัง:

- มีช่องทางออนไลน์และชุดข้อมูลแบบเสียค่าใช้จ่าย พร้อมข้อกำหนดการใช้งาน
- การใช้งานเชิงพาณิชย์มีค่าธรรมเนียม/ข้อตกลงเฉพาะ และ NINJAL พิจารณาตามประเภทการใช้
- การเปลี่ยนจากการใช้ทั่วไปหรือการศึกษาไปสู่การพัฒนาผลิตภัณฑ์อาจต้องทำสัญญาใหม่
- ห้ามนำข้อมูลเสียงหรือ transcript เข้าคลังที่จะแจกจ่ายโดยอาศัยเพียงการเข้าถึงบริการออนไลน์

**บทบาทที่เสนอ:** Supplementary Reference / Linguistic Review Source จนกว่าจะมีสิทธิ์ใช้งานที่เหมาะสมกับวัตถุประสงค์จริง

Official references:
- https://clrd.ninjal.ac.jp/csj/en/
- https://clrd.ninjal.ac.jp/csj/en/qa.html
- https://clrd.ninjal.ac.jp/csj/en/fee.html

### 4.5 Human-authored Examples

ตัวอย่างที่เขียนขึ้นใหม่โดยผู้จัดทำ/ผู้ตรวจสอบเป็นอีกแหล่งที่สำคัญสำหรับเติมช่องว่างของ Intent, Context, JLPT level และ Construction ที่ Corpus สาธารณะไม่มีหรือไม่เหมาะสม

ต้องระบุ `origin_type = human_authored`, ผู้สร้าง/ผู้ตรวจสอบ, วันที่, version และสถานะการอนุมัติ ห้ามอ้างว่าเป็นประโยคจาก Corpus ภายนอก

### 4.6 Source policy เบื้องต้น

| Source | หน้าที่ | สถานะเริ่มต้น | เงื่อนไขก่อนนำไปใช้จริง |
|---|---|---|---|
| Tatoeba | Candidate Sentence Pool | ใช้ได้แบบมีเงื่อนไข | ตรวจ license/attribution ต่อ sentence และ translation |
| JESC | Candidate Discovery | Hold / Research-only | ยืนยัน exact CC license, release terms และ subtitle rights |
| BCCWJ1/BCCWJ2 | Written-language reference | Reference-only | ยืนยันขอบเขตสิทธิ์กับ NINJAL ก่อนนำข้อความเข้า dataset หรือผลิตภัณฑ์ |
| CSJ | Spoken-language reference | Reference-only | ทำสัญญาตาม use case; ตรวจข้อจำกัด commercial/product |
| Human-authored | เติมช่องว่างของ Scenario | ใช้ได้เมื่อมีการบันทึกผู้สร้างและอนุมัติ | ยืนยันสิทธิ์ของผู้สร้างและการตรวจสอบคุณภาพ |

**กฎสำคัญ:** การมี URL หรือชื่อสถาบันไม่ใช่หลักฐาน License ที่เพียงพอ ทุก record ที่นำเข้าต้องมี provenance และสิทธิ์ที่ตรวจสอบย้อนกลับได้

## 5. สถาปัตยกรรม Pipeline ที่เสนอ

โครงสร้างเชิงแนวคิด (ยังไม่ใช่คำสั่งให้สร้างโฟลเดอร์หรือ Schema จริง):

```
External Sources
  Tatoeba / JESC / NINJAL reference / Human-authored
        |
        v
Source Acquisition & Provenance
        |
        v
Candidate Sentence Store
        |
        v
Filtering, Deduplication & Grouping
        |
        v
Human Review & Dialogue Construction
        |
        v
Scenario Authoring
        |
        v
Dataset Validation
        |
        v
Approved Example Corpus Releases
```

ข้อเสนอการจัดเก็บในอนาคต:

```
data/
└── example_corpus/
    ├── sources/
    │   ├── source_manifest.json
    │   └── import_metadata.json
    ├── candidates/
    │   ├── sentences.jsonl
    │   └── candidate_groups.json
    ├── review/
    │   ├── review_records.json
    │   └── unresolved_candidates.json
    ├── scenarios/
    │   ├── dialogues.json
    │   └── scenario_examples.json
    └── releases/
        └── approved_examples.json
```

โครงสร้างนี้เป็นเพียงแนวคิด ห้ามนำไปสร้างจริงก่อน ECP-1 และ Schema Review ผ่านการอนุมัติ

### 5.1 Provenance ที่ต้องรักษา

Candidate แต่ละรายการควรเก็บอย่างน้อย:

- source_id และ source_name
- source_record_id / sentence_id
- source_record_url หรือวิธีอ้างกลับไปต้นทาง
- original_text และ translation แยกกัน
- author / contributor attribution เท่าที่ต้นทางให้มา
- license identifier และ license URL
- base sentence / translation relationship
- source release/version และ download date
- checksum ของ source artifact ที่นำเข้า (ถ้ามี)
- transformation history เช่น normalization, filtering, correction หรือ excerpting
- review status และผู้ตรวจสอบ

ห้ามลบ ID ต้นทางหลัง deduplication; หากรวมรายการซ้ำ ต้องรักษา source references ทั้งหมดไว้

### 5.2 แยกข้อมูลดิบกับข้อมูลที่อนุมัติ

- `sources`: manifest และข้อมูลอธิบายแหล่งข้อมูล/เงื่อนไข
- `candidates`: ข้อมูลที่นำเข้าหรือคัดเลือกแล้วแต่ยังไม่รับรอง
- `review`: ผลการตรวจสอบและประเด็นที่ยังไม่ยุติ
- `scenarios`: บทสนทนาและสถานการณ์ที่ผู้จัดทำเรียบเรียง
- `releases`: ชุดข้อมูลที่ผ่านการตรวจสอบตามวัตถุประสงค์และขอบเขตสิทธิ์

Raw/Candidate ไม่ใช่ Player-facing content

## 6. Filtering และ Grouping

### รอบที่ 1 — Structural / Source Checks

ตรวจสอบโดยระบบได้:

- record ว่างหรือเสียหาย
- encoding และ Unicode normalization
- ภาษาและข้อความที่ไม่ใช่ภาษาญี่ปุ่นตามเกณฑ์ที่กำหนด
- duplicate exact / normalized text
- source ID และ attribution
- license metadata
- translation/base relation
- missing fields และ malformed records

ผลรอบนี้เป็นเพียง Data Quality Check ไม่ใช่การรับรอง Grammar หรือ Naturalness

### รอบที่ 2 — Communicative Function

จัดกลุ่มตามเจตนาสื่อสาร เช่น:

- Greeting / Introduction
- Question / Information Request
- Request / Permission
- Invitation / Suggestion
- Acceptance / Refusal
- Confirmation
- Explanation / Reason
- Opinion
- Clarification / Repair
- Thanks / Apology

หนึ่งประโยคอาจมีได้หลาย label แต่ต้องมีเหตุผลหรือหลักฐานรองรับ การจับคำเพียงอย่างเดียวใช้เป็น candidate hint ได้ แต่ไม่ใช่การตัดสิน Intent ขั้นสุดท้าย

### รอบที่ 3 — Context

ตัวอย่างบริบท:

- นักเรียนพูดกับเพื่อน
- นักเรียนพูดกับอาจารย์
- ลูกค้าพูดกับพนักงาน
- เพื่อนนัดหมายกัน
- ผู้พูดถามทาง
- ผู้พูดขอความช่วยเหลือ

ต้องระบุระดับความสุภาพ ความสัมพันธ์ระหว่างผู้พูด/ผู้ฟัง สถานที่ เวลา และข้อมูลที่ทั้งสองฝ่ายทราบร่วมกันเมื่อข้อมูลเหล่านั้นมีผลต่อความเหมาะสมของภาษา

### รอบที่ 4 — Dialogue Relation Review

ผู้ตรวจสอบต้องพิจารณา:

- Turn นี้ตอบสนองต่อ Turn ก่อนหน้าหรือไม่
- คำถามได้รับคำตอบหรือยัง
- ข้อมูลที่อ้างถึงมี antecedent หรือ shared context หรือไม่
- Speaker/Addressee ถูกต้องหรือไม่
- การเปลี่ยนหัวข้อมีสัญญาณหรือเหตุผลรองรับหรือไม่
- Turn ถัดไปมีหลายคำตอบที่เป็นไปได้หรือไม่
- ลำดับบทสนทนาธรรมชาติหรือไม่

ห้ามนำประโยคที่อยู่ในหัวข้อเดียวกันมาเรียงต่อกันแล้วประกาศว่าเป็น Source-based Dialogue โดยไม่มีหลักฐานความสัมพันธ์จากต้นทาง

## 7. Dialogue Construction — 3 วิธี

### A. Source-based Dialogue

ใช้เมื่อแหล่งต้นทางมีบริบทหรือลำดับบทสนทนาที่ตรวจสอบได้ ต้องเก็บ source relation และหลักฐานที่รองรับลำดับไว้

### B. Curated Dialogue

เลือกประโยคจากหลายแหล่งมาจัดเป็นบทสนทนาใหม่โดยผู้ตรวจสอบกำหนด Context, Speaker, Intent และความต่อเนื่อง

ต้องบันทึกว่าเป็น curated composition และเก็บ provenance ของแต่ละ utterance แยกกัน ห้ามทำให้เข้าใจว่าต้นฉบับทั้งหมดมาจาก Dialogue เดียวกัน

### C. Human-authored Dialogue

เขียนบทสนทนาใหม่เพื่อเติมช่องว่างของ Scenario, Intent, grammar level หรือ Construction

ต้องระบุผู้เขียนและผู้ตรวจสอบ พร้อมบันทึกว่าข้อความเป็น human-authored

ตัวอย่างแผนผัง Turn (ตัวอย่างเพื่ออธิบายเท่านั้น ยังไม่ผ่าน linguistic review):

| Turn | Speaker | Intent |
|---|---|---|
| 1 | A | Invitation |
| 2 | B | Acceptance |
| 3 | B | Ask for time |
| 4 | A | Suggest a time |
| 5 | B | Confirmation |

ตัวอย่างประโยคประกอบบทสนทนาที่ปรากฏในข้อเสนอเดิม เช่น `明日、図書館に行きませんか。` และ `いいですね。` เป็นเพียงตัวอย่างประกอบการออกแบบ ไม่ใช่ Accepted Answer ที่ผ่านการรับรอง

## 8. Dialogue / Scenario Data Model — แนวคิด

Dialogue ไม่ควรเป็น Array ของ String เพราะจะทำให้ Speaker, Intent, Context และ Provenance สูญหาย

แนวคิดระดับข้อมูล:

```json
{
  "dialogue_id": "DIALOGUE_001",
  "title": "Planning a Library Visit",
  "context_id": "CTX_FRIENDS",
  "participants": [
    {"speaker_id": "A", "role": "friend"},
    {"speaker_id": "B", "role": "friend"}
  ],
  "turns": [
    {
      "turn_id": "T001",
      "speaker_id": "A",
      "addressee_id": "B",
      "intent_id": "INVITATION",
      "utterance_id": "UTT_001",
      "reply_to": [],
      "shared_context_refs": []
    },
    {
      "turn_id": "T002",
      "speaker_id": "B",
      "addressee_id": "A",
      "intent_id": "ACCEPTANCE",
      "utterance_id": "UTT_002",
      "reply_to": ["T001"],
      "shared_context_refs": []
    }
  ]
}
```

นี่เป็นเพียงตัวอย่างเชิงแนวคิด ไม่ใช่ Schema ที่อนุมัติ

หลักการที่ต้องรักษา:

1. Dialogue มีหลาย Turn
2. Turn มี Speaker, Addressee และ Intent ตามความจำเป็น
3. Context ต้องเพียงพอต่อการตีความ Turn
4. Utterance ต้องเชื่อมกับ provenance
5. ความสัมพันธ์ระหว่าง Turn ต้องระบุได้
6. Intent หนึ่งอาจมีหลาย Construction
7. Accepted Answer ต้องผูกกับ Scenario/Turn/Intent และหลักฐานที่ตรวจสอบแล้ว
8. Unreviewed / Unverified ไม่กลายเป็น Accepted Answer
9. การมี Turn ก่อนหน้าไม่ได้หมายความว่า Turn ถัดไปมีคำตอบได้เพียงแบบเดียว
10. การแก้ไขข้อความต้องเก็บ version/history เพื่อย้อนกลับไปดูแหล่งเดิมได้

## 9. Review และ Approval

ต้องแยกสถานะข้อมูลออกจากผลการประเมินภาษา

### 9.1 Workflow Status

| Status | ความหมาย | ใช้เป็น Player-facing content ได้หรือไม่ |
|---|---|---|
| RAW | นำเข้าจากแหล่ง | ไม่ได้ |
| CANDIDATE | ผ่าน structural checks เบื้องต้น | ไม่ได้ |
| NEEDS_REVIEW | รอตรวจสอบภาษา/บริบท/สิทธิ์ | ไม่ได้ |
| REVIEWED | มีผลตรวจสอบในขอบเขตที่ระบุ | ยังไม่ใช่ Accepted Answer โดยอัตโนมัติ |
| APPROVED | อนุมัติสำหรับวัตถุประสงค์และ release ที่ระบุ | ได้เฉพาะขอบเขตที่อนุมัติ |
| REJECTED | ไม่เหมาะกับวัตถุประสงค์ที่กำหนด | ไม่ได้ |

REJECTED ไม่ได้แปลว่าประโยคผิดภาษาญี่ปุ่นเสมอไป อาจหมายถึงไม่เหมาะกับระดับภาษา บริบท สิทธิ์ หรือ Scenario นั้น

### 9.2 Four Evaluation Dimensions

คงหลักการแยก 4 ด้าน:

- Grammar
- Naturalness
- Context
- Meaning

แต่ละด้านต้องมีสถานะและหลักฐานของตนเอง ไม่รวมเป็นคะแนนเดียวโดยทำให้เหตุผลหายไป

AI อาจช่วยเสนอ candidate, เตือนความผิดปกติ หรือช่วยสรุปหลักฐานได้ แต่ไม่เป็นผู้อนุมัติขั้นสุดท้ายโดยลำพัง Human review ต้องระบุผู้ตรวจสอบ ขอบเขต และเหตุผล

### 9.3 Accepted Answers

- Accepted Answer ต้องผูกกับ Scenario/Turn/Intent ที่เฉพาะเจาะจง
- หนึ่ง Intent อาจมีหลาย Construction และหลาย Accepted Answers
- การผ่าน Grammar ไม่ได้แปลว่า Context เหมาะสม
- คำตอบที่ไม่มี Approved Evidence ต้องคงสถานะ Unverified ไม่ใช่ Wrong
- การมี Accepted Answer หนึ่งแบบไม่ใช่เหตุผลให้ปฏิเสธรูปแบบอื่นที่ใช้ได้
- Challenge และ Guided ต้องอ้างชุดเนื้อหาที่ได้รับอนุมัติร่วมกัน ต่างกันได้ที่วิธีนำเสนอ/การช่วยเหลือ ไม่ใช่แยกความจริงทางภาษาออกเป็นคนละชุด

## 10. Pilot Dataset — เป้าหมายเสนอ

ตัวเลขต่อไปนี้เป็นเป้าหมายเพื่อวางแผน ไม่ใช่ข้อมูลที่มีอยู่แล้วหรือข้อกำหนดที่อนุมัติแล้ว

| Metric | Target |
|---|---:|
| Scenarios | 20 |
| Turns per Scenario | 5–8 |
| Total Utterances | 100–160 |
| Intent Variations | อย่างน้อย 2 Construction เมื่อเหมาะสม |

Scenario themes ที่เสนอ:

- Daily Life
- School
- Friends
- Shopping
- Food
- Travel
- Asking Information
- Making Plans
- Giving Opinions
- Explaining Reasons

ต้องวัดความหลากหลายของโครงสร้างและหน้าที่การสื่อสารด้วย ไม่ใช่ดูเพียงจำนวน Scenario

### ชุดทดสอบเฉพาะด้าน

1. **Sequential Dialogue Set** — ตรวจความต่อเนื่องระหว่าง Turn
2. **Construction Variation Set** — ตรวจการสื่อสาร Intent เดียวกันด้วย Construction ต่างกัน
3. **Context Change Set** — ตรวจผลของการเปลี่ยน Speaker, Addressee, สถานการณ์ และ shared knowledge

ชุดทดสอบเหล่านี้ต้องระบุว่าทดสอบความสามารถด้านใด ไม่รวมทุกเป้าหมายเป็นคะแนนเดียว

## 11. ECP Work Packages

### ECP-1: Corpus Source Research

- ตรวจแหล่งข้อมูล รูปแบบไฟล์ วิธีดาวน์โหลด/ค้นหา
- ตรวจ License และข้อกำหนด attribution/redistribution/commercial use
- จัดทำ Source Registry และ License Policy
- แยกแหล่งที่ใช้ Candidate Acquisition ได้จริง ออกจาก Reference-only และ Hold

**Deliverable:** Source Registry + License Policy + Source Risk Notes

### ECP-2: Candidate Acquisition

- เริ่มจาก Tatoeba records ที่สิทธิ์ชัดเจน
- เก็บ source IDs, translations, links, tags, lists และ attribution
- แยกข้อมูล JESC ที่ยังไม่เคลียร์สิทธิ์ออกจาก candidate release
- ไม่ใช้ Jitendex

**Deliverable:** Candidate Sentence Dataset พร้อม provenance

### ECP-3: Filtering and Grouping

- structural checks, deduplication และ encoding checks
- จัดกลุ่มตาม Communicative Function, topic และ context candidates
- เก็บความสัมพันธ์ระหว่างต้นฉบับและคำแปล

**Deliverable:** Candidate Sentence Groups

### ECP-4: Dialogue Construction

- Source-based, Curated และ Human-authored
- กำหนด Speaker, Addressee, Intent, Context และ Turn relations
- รักษา provenance ของทุก utterance

**Deliverable:** Multi-turn Dialogue Drafts

### ECP-5: Linguistic and Context Review

- ตรวจ Grammar, Naturalness, Context, Meaning
- ตรวจความต่อเนื่องระหว่าง Turn และความเป็นไปได้ของคำตอบทางเลือก
- ระบุผู้ตรวจสอบและหลักฐาน

**Deliverable:** Reviewed Dialogue Records

### ECP-6: Scenario Authoring

- กำหนดสถานการณ์และ Intent ของแต่ละ Turn
- เชื่อม Accepted Answers และ Construction Variations
- ออกแบบข้อมูลให้รองรับ Word-first และ Sentence-first โดยยังไม่ผูกกับ UI หรือ Token runtime

**Deliverable:** Scenario-ready Dataset

### ECP-7: Dataset Validation

- Schema และ reference integrity
- provenance/license completeness
- Turn sequence และ dialogue relation
- approval status และ release eligibility

**Deliverable:** Validated Example Corpus

### ECP-8: Corpus Release

แยก release ตามวัตถุประสงค์:

- Development / Internal Research
- Regression / Test Fixtures
- Player-facing / Approved Content

แต่ละ release ต้องมี version, manifest, changelog, provenance summary และ license notice ที่จำเป็น ห้ามนำ RAW/CANDIDATE ที่ยังไม่ผ่านสิทธิ์หรือการตรวจสอบไปปะปนกับ Player-facing release

**Deliverable:** Versioned Example Corpus Release

## 12. Integration Boundaries ในอนาคต

ECP ต้องแยกจาก Sentence Engine, Dictionary Engine, Character Token Foundation และ Player Data

- Sentence Engine รับผิดชอบการประมวลผล/โครงสร้างประโยคตามขอบเขตเดิม
- ECP รับผิดชอบ Candidate, Dialogue, Scenario และการรับรองข้อมูลตัวอย่าง
- Dictionary Engine รับผิดชอบข้อมูลคำศัพท์/คำอ่าน/ความหมายแยกต่างหาก
- CTF รับผิดชอบกติกา Token และ World
- Integration Layer ในอนาคตจึงค่อยนำ Approved Scenario มาสร้าง Gameplay challenge

ห้ามยัด Dialogue, Speaker, Intent หรือ Player progress เข้า SentenceData โดยตรงเพียงเพื่อให้ ECP เชื่อมกับระบบง่ายขึ้น

Corpus ไม่ควรแบ่งคำแล้วสร้าง Word Token หรือ Character Token เองในขั้นตอนนี้ การแปลงข้อมูลเป็น Character Token ต้องผ่าน Test Blueprint / Curated Fixture และ Experimental Composition Adapter ที่ออกแบบแยก โดยเก็บ provenance กลับไปยังข้อความต้นทาง และผ่านการอนุมัติภายหลัง

## 13. Acceptance Principles / Non-negotiable Rules

| หลักการ | ข้อกำหนด |
|---|---|
| Scenario drives gameplay | Corpus ดิบไม่กำหนดคำตอบเกมโดยตรง |
| No single universal answer | ห้ามถือประโยคจากแหล่งเดียวเป็นคำตอบสากล |
| Context matters | ห้ามใช้ประโยคโดยไม่มีบริบทที่เพียงพอ |
| Unverified is not Wrong | ไม่มีหลักฐานอนุมัติไม่เท่ากับผิด |
| Four dimensions stay separate | Grammar/Naturalness/Context/Meaning ต้องแยกผลและหลักฐาน |
| Progressive construction | ห้ามบังคับเริ่มใหม่เพียงเพราะลำดับยังไม่สมบูรณ์ |
| Challenge / Guided share content truth | ใช้ข้อมูลและ Accepted Answer evidence ชุดเดียวกัน ต่างกันที่ presentation/support |
| Engine boundaries | ECP ไม่แก้ Sentence Engine หรือ Dictionary Engine |
| Provenance is mandatory | ห้ามตัด source IDs, license และ attribution ทิ้ง |
| Human approval | AI ไม่อนุมัติ Accepted Answers ขั้นสุดท้ายโดยลำพัง |
| License gating | ห้ามปล่อยข้อมูลก่อนตรวจสิทธิ์ตามวัตถุประสงค์ |
| No Jitendex dependency | ECP ไม่อ่านหรือพึ่ง `jitendex.db` |

## 14. ลำดับการทำงานที่ตกลงไว้ในระยะนี้

1. บันทึกเอกสารนี้เป็น Further Study / Research Proposal บน branch แยก
2. **ให้ Multi-Sentence Composition Experiment Planning เป็นงานสำคัญลำดับต้น** เพราะเป็นความสามารถที่ปัจจุบันยังทดลองจริงไม่ได้
3. จัดทำ Test Contract, Dialogue Fixture Requirements, Composition Modes, Character Token Rules, Workspace State และ Acceptance Tests ให้ชัดเจนก่อนเขียนโค้ด
4. ทำ ECP-1 ให้สมบูรณ์ควบคู่กันในส่วน Source Registry และ License Policy โดยยังไม่เขียน importer
5. นำแผน Composition Experiment และ Source Registry กลับมาให้ตรวจทาน/อนุมัติ ก่อนเริ่มต้นแบบแยก
6. หลังอนุมัติจึงพิจารณา ECP-2 และการสร้าง Candidate Store รวมถึงการนำข้อมูลที่มีสิทธิ์ชัดเจนมาเติม Fixture
7. ไม่เปลี่ยนหน้า Streamlit Gameplay Test Lab และไม่ผูก ECP เข้ากับ CTF ในระยะนี้
8. CTF และ CT-5 ยังคงเป็นสายงานหลักแยกต่างหากตามลำดับเดิม โดย ECP ไม่ทำให้ CT-5 ถูกยกเลิกหรือแทนที่

## 15. แหล่งอ้างอิงที่ตรวจสอบสำหรับเอกสารนี้

แหล่งทางการ/แหล่งงานวิจัยที่ใช้ประกอบการจัดทำ:

- Tatoeba Downloads: https://tatoeba.org/en/downloads
- Tatoeba — Using the Tatoeba Corpus: https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- Tatoeba — CC0 Contributions: https://en.wiki.tatoeba.org/articles/show/cc0-contributions
- Stanford JESC project: https://nlp.stanford.edu/projects/jesc/index.html
- JESC research paper: https://arxiv.org/abs/1710.10639
- NINJAL BCCWJ1 overview: https://clrd.ninjal.ac.jp/bccwj/en/
- NINJAL BCCWJ application Q&A: https://clrd.ninjal.ac.jp/bccwj/en/qa.html
- NINJAL BCCWJ usage fees: https://clrd.ninjal.ac.jp/bccwj/en/fee.html
- NINJAL CSJ overview: https://clrd.ninjal.ac.jp/csj/en/
- NINJAL CSJ Q&A: https://clrd.ninjal.ac.jp/csj/en/qa.html
- NINJAL CSJ usage fees: https://clrd.ninjal.ac.jp/csj/en/fee.html

---

**สถานะสรุป:** ECP ได้รับการยอมรับเป็นแนวทางศึกษาแยกส่วนในระดับข้อเสนอเท่านั้น ยังไม่มีการอนุมัติ Schema, Importer, Candidate Store, Dialogue Dataset หรือการเชื่อมต่อกับเกม การเริ่มพัฒนาจริงต้องผ่าน ECP-1 และการทบทวนสิทธิ์การใช้งานก่อน


## 16. Priority Extension — Multi-Sentence Composition Experiment

**สถานะ:** ได้รับการยกระดับเป็นเป้าหมายสำคัญของ ECP ในขั้นวางแผน  
**เอกสารแผนเฉพาะ:** [Multi-Sentence Composition Experiment — Planning Specification](multi-sentence-composition-experiment-plan.md)

**เอกสาร Test Contract:** [Multi-Sentence Composition Test Contract](multi-sentence-composition-test-contract.md)  
**Pilot fixtures (Draft / Needs Review):** [Multi-Sentence Composition Pilot v0.1](fixtures/multi-sentence-composition-pilot-v0.1.json)

เหตุผล: ปัจจุบันการทดสอบประโยคเดี่ยวไม่สามารถตอบได้ว่าผู้เล่นสร้างประโยคหลายประโยคต่อเนื่องกันได้หรือไม่ และประโยคก่อนหน้ามีผลต่อการเลือก/สร้างประโยคถัดไปอย่างไร

สิ่งที่ต้องวางแผนและทดสอบ:

1. ผู้เล่นประกอบประโยคหนึ่งประโยคจาก Character Tokens โดยแต่ละ Token แทนหนึ่งหน่วยอักขระที่มองเห็นได้ (Unicode grapheme cluster) ไม่ใช่ byte หรือ code point แบบไม่คำนึงถึง combining marks
2. Character Tokens รวมเป็นคำ/วลีได้ และนำคำ/วลีไปประกอบเป็นประโยคได้ใน Word-first mode
3. ผู้เล่นสามารถประกอบ Character Tokens ต่อเนื่องในระดับประโยคโดยตรงได้ใน Sentence-first mode
4. เครื่องหมายวรรคตอนเป็น Token/element แยกจากอักขระข้อความ และมีตำแหน่ง/กติกาของตนเอง
5. เมื่อส่ง/ยืนยันประโยคหนึ่ง Turn แล้ว ประโยคนั้นต้องคงอยู่ใน Dialogue Workspace และกลายเป็นบริบทของ Turn ถัดไป
6. ผู้เล่นสามารถสร้างอย่างน้อย 3 Turn ต่อเนื่องใน Pilot และเห็นผลของการเปลี่ยนข้อมูลก่อนหน้า
7. รองรับ Required, Alternative และ Decoy Character Sources โดยแยกบทบาทและที่มาชัดเจน
8. เก็บ construction state ที่ยังไม่สมบูรณ์และให้ผู้เล่นแก้ไขต่อได้ ห้ามบังคับ reset เพราะยังไม่สมบูรณ์หรือไม่ตรง Accepted Answer
9. ใช้ Accepted Answer evidence ตาม Scenario/Turn/Intent; คำตอบที่ไม่มีหลักฐานต้องเป็น Unverified ไม่ใช่ Wrong
10. Word-first และ Sentence-first ต้องสร้างผลลัพธ์ข้อความ/ความหมายที่ส่งเข้าการตรวจสอบเดียวกัน ไม่สร้างกฎความถูกต้องคนละชุด

ข้อกำหนดทั้งหมดนี้ยังเป็นแผน ไม่ใช่การอนุมัติให้สร้าง UI หรือแก้ไฟล์ปัจจุบัน การทดลองจริงต้องอยู่ใน Experimental Composition Workspace / entry point แยกต่างหาก และต้องผ่านแผนกับ Test Contract ก่อน

## 17. Technical Architecture — Continuity and Engine Interoperability

**เอกสารสถาปัตยกรรม:** [Multi-Sentence Composition — Technical Architecture](multi-sentence-composition-technical-architecture.md)

เอกสารนี้ขยายการทดลองจากการต่อเนื่องระหว่าง Turn ไปสู่การถ่ายโอนความเข้าใจระหว่างประโยค บทสนทนาหลายชุด Dialogue Thread และการเรียบเรียงเป็น Paragraph / Short Article พร้อมกำหนดการแยก Content, Context และ Reusable Knowledge รวมถึง Engine Adapter, Canonical Exchange Package และกติกา Connect / Disconnect / Replace / Reconnect / Import / Export

**สถานะ:** Research / Architecture Proposal เท่านั้น ยังไม่ใช่ implementation approval และไม่เปลี่ยนขอบเขตข้อห้ามในเอกสารนี้

## 18. ECP-MC-2A — Context and Continuity Contract

**เอกสารสัญญา:** [ECP-MC-2A — Context and Continuity Contract](multi-sentence-context-continuity-contract.md)

MC-2A กำหนดการแยก Transcript, Dialogue State และ Participant Knowledge; Context Item/Scope/Status; Snapshot/Delta; dependency graph; การแก้ Turn ย้อนหลังและ staleness; Context Bridge ระหว่าง Dialogue; และความแตกต่างระหว่าง Context Carry-forward กับ Reusable Knowledge

**สถานะ:** Research contract / Draft for review เท่านั้น ยังไม่มี Context runtime, database, UI หรือการเชื่อมต่อกับ Engine จริง


## 19. ECP-MC-2B — Engine Interoperability and Exchange Contract

**เอกสารสัญญา:** [ECP-MC-2B — Engine Interoperability and Exchange Contract](engine-interoperability-contract.md)

MC-2B กำหนดการแยก Engine/Adapter, Canonical ID และ Local ID Mapping, capability negotiation, lifecycle การเชื่อม/ถอด/เปลี่ยน/เชื่อมใหม่, Canonical Exchange Package, import modes, conflict policy, idempotency, migration และ loss reporting

**สถานะ:** Research contract / Draft for review เท่านั้น ยังไม่มี Adapter runtime, Importer/Exporter หรือการเชื่อม Engine จริง

## 20. ECP-MC-2C — Dialogue-to-Article Transformation Contract

**เอกสารสัญญา:** [ECP-MC-2C — Dialogue-to-Article Transformation Contract](dialogue-to-article-transformation-contract.md)

MC-2C กำหนด Editorial Brief, source selection, Evidence Ledger, Claim/Evidence graph, การเรียบเรียง Paragraph/Section/Short Article, contradiction/inference policy, source traceability และ stale propagation เมื่อข้อมูลต้นทางเปลี่ยน

**สถานะ:** Research contract / Draft for review เท่านั้น ยังไม่มี Article Engine หรือ automatic authoring runtime


## 21. ECP-MC-2D — Composition Core and Workspace Contract

**เอกสารสัญญา:** [ECP-MC-2D — Composition Core and Workspace Contract](composition-core-workspace-contract.md)

MC-2D กำหนด Character Token instance identity และ Unicode EGC, inventory multiplicity, active-location invariants, Word-first/Sentence-first, mode switching, punctuation, state transitions, shared output contract และ error/recovery semantics

## 22. Cross-Contract Consistency Review

**รายงานตรวจสอบ:** [Multi-Sentence Composition Cross-Contract Consistency Review](multi-sentence-composition-contract-review.md)

รายงานนี้บันทึกการตรวจความสอดคล้องระหว่าง MC-1, MC-2A/B/C/D, Technical Architecture และ Experiment Plan พร้อมประเด็นที่พบ การแก้ไขที่ทำแล้ว การจัดสรร Test IDs และประเด็นที่ยังต้องได้รับการ review/approval ก่อน ECP-MC-3

**สถานะหลังตรวจ:** แก้ความไม่สอดคล้องทางเอกสารที่ระบุในรายงานแล้ว แต่ทุก Contract และ Pilot Fixture ยังคงเป็น Draft/NEEDS_REVIEW; ไม่มีการอนุมัติภาษา ไม่มี Runtime implementation และไม่มีการเปลี่ยน production/gameplay systems

## 23. AI-Assisted Pilot Linguistic Pre-Review and Segment Provenance

**เอกสาร:** [Pilot Linguistic Pre-Review](multi-sentence-pilot-linguistic-pre-review.md)

จัดทำ preliminary observations สำหรับ candidate patterns ทั้ง 9 Turns โดยไม่เปลี่ยนสถานะ NEEDS_REVIEW/Unverified และเพิ่ม Segment IDs ให้ candidate patterns ทั้ง 13 รูปแบบ (รวม 15 Segments) เพื่อให้ Context Status Events อ้างอิงแหล่งที่มาระดับ Segment ได้ โดยเฉพาะ D01-T02 และ D03-T02 การแบ่ง Segment และภาษาญี่ปุ่นทั้งหมดยังรอ Human Review; เพิ่ม MC-51/MC-52 สำหรับตรวจ reconstruction และ provenance

## 24. ECP-MC Review Gate Decision Register

**เอกสาร:** [ECP-MC Review Gate Decision Register](multi-sentence-composition-review-gate-register.md)

ทะเบียนนี้รวบรวมคำถามที่ยังเปิดอยู่ก่อน ECP-MC-3 พร้อมค่าเริ่มต้นที่เสนอ เหตุผล ผลกระทบ และ Human Review Worksheet สำหรับ Pilot Fixture ทั้ง 9 Turns โดยทุกข้อยังเป็น Proposed/Pending จนกว่าจะได้รับการ review และบันทึกการอนุมัติอย่างชัดเจน

**สถานะ:** Research contract / Draft for review เท่านั้น ยังไม่มี Workspace runtime หรือ UI


## 10. ECP-1 Official Source / License Audit Update — 2026-12-02

A refreshed official-source audit is recorded in [ECP-1 Source and License Audit](ecp-1-source-license-audit-2026-12-02.md).

Key updates:
- Tatoeba's official downloads separate CC0 sentences from the broader sentence data; Japanese is included in the CC0 export language list. CC BY 2.0 FR remains the default for textual sentences; translations and audio retain separate license considerations.
- JESC's official page still identifies only a generic Creative Commons license without a precise subtype in the page reviewed. It remains HOLD / research-only.
- BCCWJ official FAQ explicitly says extracted corpus text cannot be incorporated into product development; commercial use is limited to corpus-derived statistical information. BCCWJ remains reference-only for ECP player-facing text.
- CSJ contracts distinguish Derivative Works from “Analog of CSJ”; the latter includes extracted partial sentences/texts, translations, summaries and reconstructable processed data. CSJ remains reference-only unless NINJAL grants written permission for the exact proposed output and use.
- Human-authored examples remain the preferred source for the initial Multi-Sentence Composition Pilot.

**ECP-1 status:** Source landscape research is updated for the sources listed. External corpus acquisition/import remains NOT AUTHORIZED. The initial ECP-MC Pilot should continue using only human-authored fixture content with recorded provenance and separate linguistic review.


## 11. AI-Only Research Review and Character Token Blueprint — 2026-12-02

The Project Owner authorized AI-only research review when no human language reviewer is available. The policy is explicit and separate from Human Approval:
- [AI-Only Research Review Policy](ai-only-research-review-policy.md)
- [Pilot AI Linguistic and Context Review](multi-sentence-pilot-ai-review-2026-12-02.md)
- [Pilot Research Finding Resolution Register F-01–F-07](multi-sentence-pilot-research-resolution-register-2026-12-02.md)
- [Internal N5-Compatible Target Rubric](ecp-internal-n5-compatible-target-rubric.md)
- [Character Token Blueprint v0.1](fixtures/multi-sentence-character-token-blueprint-v0.1.json)
- [Blueprint Structural Validation Report](character-token-blueprint-validation-report-2026-12-02.md)

Current research results:
- 9 Turns, 13 Candidate Patterns and 15 Utterance Segments are AI-reviewed for research-only use.
- Original Japanese utterances and provenance remain unchanged.
- All 36 Grammar/Naturalness/Context/Meaning dimension entries remain Unverified.
- Blueprint contains 177 Character Token instances and 24 separate punctuation instances; all Patterns and Segments reconstruct exactly.
- Duplicate grapheme values remain distinct instances.
- Source roles remain unassigned.
- Unicode 18.0.0 is proposed as a target; official GraphemeBreakTest conformance is not yet run.

**Historical gate snapshot (superseded 2026-12-02):** At the time of this research review, RG-03 and MC design approval were pending. The Project Owner subsequently approved the MC Design Baseline with conditions and the Blueprint for research-only use (see Section 13). ECP-1 remains open and ECP-MC-3 implementation remains not authorized.


## 12. MC Design Approval Package — 2026-12-02

Prepared the [MC Design Approval Package](mc-design-approval-package-2026-12-02.md) for Project Owner decision.

The package consolidates MC-1 and MC-2A/B/C/D design responsibilities, MC-01–MC-52 coverage, cross-contract invariants, outstanding risks, RG gate status, and two separate approval requests: conditional design-baseline approval and research-only Character Token Blueprint approval.

At the time this package was prepared, no approval had yet been inferred. The subsequent Project Owner decision is recorded in Section 13; Blueprint runtime/player-facing approval remains withheld; ECP-1 is open; ECP-MC-3 implementation is not authorized.


## 13. Project Owner Approval — MC Design Baseline and Research Blueprint — 2026-12-02

The Project Owner explicitly approved:
- MC-1 and MC-2A/B/C/D as the **conditional MC Design Baseline**. Open items O-01–O-15 remain conditions to close before the related milestone acceptance gates.
- Character Token Blueprint v0.1 for **research-only use**.

This approval does not constitute human linguistic review, runtime validation, production/player-facing approval, or implementation authorization. The Blueprint remains AI_REVIEWED_RESEARCH_ONLY; four language dimensions remain Unverified; Human Review remains NOT_PERFORMED; source roles remain unassigned; Unicode conformance is pending. ECP-1 remains open and external corpus import is not authorized. ECP-MC-3 implementation remains not authorized and requires a separate explicit approval.
