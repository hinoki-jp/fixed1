# ECP-1 — Japanese Example Source and License Audit

**วันที่ตรวจ:** 2026-12-02  
**สถานะ:** SOURCE RESEARCH UPDATED — ACQUISITION / PRODUCT-USE CLEARANCE STILL OPEN  
**Scope:** Tatoeba, JESC, BCCWJ1/BCCWJ2, CSJ, human-authored examples  
**Purpose:** ตรวจสอบข้อมูลจากแหล่งทางการ/ผู้ดูแล corpus เพื่อกำหนดแหล่ง candidate ที่เหมาะสมและป้องกันการนำข้อมูลที่มีข้อจำกัดสิทธิ์เข้า ECP โดยไม่ได้รับอนุญาต

---

## 1. Executive result

การค้นคว้ารอบนี้ยืนยันว่าต้องแยก **การเข้าถึงข้อมูล**, **การใช้เพื่อศึกษาวิจัย**, **การเก็บเป็น candidate**, **การแสดงข้อความในผลิตภัณฑ์**, และ **การแจกจ่ายข้อมูล/derived dataset** ออกจากกัน

| Source | Finding | ECP recommendation |
|---|---|---|
| Tatoeba | มี default CC BY 2.0 FR สำหรับข้อความ และมี CC0 subset แยก; Japanese ปรากฏในรายการภาษาของ CC0 export | Candidate source แบบมีเงื่อนไข; เริ่มจาก CC0 subset ก่อน |
| JESC | หน้า official ระบุเพียง Creative Commons (CC) ไม่ระบุ license subtype ในหน้าเดียวกัน; corpus สร้างจาก movie/TV subtitles ที่ crawl จากอินเทอร์เน็ต | HOLD / research-only; ห้ามนำเข้า dataset จนยืนยัน license และสิทธิ์ต้นทาง |
| BCCWJ1 | มี online tools และ paid edition; commercial use พิจารณาเป็นรายกรณี; FAQ ระบุว่าไม่อนุญาตให้นำ extracted corpus text ไปประกอบเป็น product และ commercial use จำกัดที่ statistics | Reference-only; ห้ามนำ extracted sentence text ไปเป็น product/game content |
| BCCWJ2 | Terms of Service แยกต่างหากและจำกัด service purpose ตาม personal research/education; commercial use ต้องปรึกษาและได้รับความยินยอม | Reference-only; ต้องตรวจ Terms ของ version/บริการที่ใช้จริง |
| CSJ | ใช้ภายใต้สัญญา; non-commercial derivatives จำกัด internal use และห้ามให้บริการ/ส่งต่อบุคคลที่สาม; “Analog of CSJ” รวมการ extract partial sentences, translations, summaries และ reconstructable processed data | Reference-only; ไม่เหมาะเป็นแหล่งข้อความสำหรับแจกจ่ายใน player-facing dataset โดยไม่มี written permission/contract ที่ครอบคลุม |
| Human-authored | ควบคุมต้นทางและการอนุญาตได้ง่ายที่สุดเมื่อผู้สร้างเป็นเจ้าของสิทธิ์และบันทึก provenance | Preferred source for initial Pilot and curated learning examples |

**คำแนะนำหลัก:** ECP-MC initial Pilot สามารถใช้ได้ทั้ง Human-authored fixture ที่มี provenance และ AI-generated fixture ที่เจ้าของโครงการกำหนด `RESEARCH_ONLY` อย่างชัดเจน โดยต้องคงการระบุแหล่งกำเนิดและห้ามเลื่อนสถานะเป็น Human-authored/Human-reviewed/Approved. การจัดประเภทดังกล่าวเพียงพอสำหรับขอบเขตวิจัยภายในของโครงการ ไม่ใช่การรับรองสิทธิ์สำหรับการเผยแพร่ แจกจ่าย หรือใช้ในผลิตภัณฑ์ภายนอก. สำหรับ external corpus ให้คงเงื่อนไขตาม license/contract ของแต่ละแหล่ง

---

## 2. Tatoeba

### 2.1 Official findings

- Tatoeba ระบุว่า default license สำหรับ textual sentences คือ Creative Commons Attribution 2.0 France (CC BY 2.0 FR).
- ผู้สร้างบางรายเลือก CC0 1.0 ได้ แต่ CC0 ไม่ได้ครอบคลุมทุก sentence โดยอัตโนมัติ
- CC0 feature ใช้กับ original sentences ที่ผู้สร้างสร้างเองเท่านั้น; translations เป็น derivative work และไม่สามารถเลือก CC0 ได้โดยพลการ
- Audio license แยกจาก text license และต้องตรวจราย audio file/ผู้บันทึก
- Official download page มีไฟล์ CC0 sentences แยกจากข้อมูล sentence/base/links/tags; รายการภาษาของ CC0 export มี Japanese อยู่ด้วย

Official references:
- https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- https://en.wiki.tatoeba.org/articles/show/cc0-contributions
- https://tatoeba.org/en/downloads

### 2.2 Recommended acquisition policy

1. เริ่มจาก CC0 Japanese sentences export เท่านั้น
2. เก็บ Tatoeba sentence ID, language, text, date modified, source export/version และ license record
3. หากใช้ CC BY sentence ให้เก็บ author attribution และ source URL/ID ตามเงื่อนไขของ license
4. Translation ต้องเก็บ relation ไปยัง source sentence และ license chain; ห้ามถือว่า translation เป็น CC0 เพียงเพราะมี source sentence เป็น CC0
5. ห้ามนำ audio มาใช้ตาม text license โดยอัตโนมัติ
6. ตรวจ duplicates, spelling, context, sentence fragments และ quality ก่อนใช้เป็น candidate
7. ห้าม auto-promote Tatoeba sentence เป็น Accepted Answer; ต้องผ่าน ECP linguistic/context review

### 2.3 Status

**CONDITIONAL CANDIDATE SOURCE.** เหมาะเป็นแหล่งเริ่มต้นในอนาคต หากใช้ subset ที่ license ชัดและเก็บ provenance ครบ แต่ยังไม่อนุญาตให้ดาวน์โหลด/นำเข้าข้อมูลใน milestone นี้

---

## 3. JESC — Japanese-English Subtitle Corpus

### 3.1 Official findings

หน้า Stanford official ระบุว่า:
- JESC มีประมาณ 2.8 ล้าน sentence pairs
- สร้างจากการ crawl movie และ TV subtitles จากอินเทอร์เน็ตแล้ว align captions
- ครอบคลุม colloquial language รวมถึง expository writing และ narrative
- ข้อมูล release อยู่ภายใต้ “a Creative Commons (CC) license” แต่หน้า official ไม่ระบุ subtype/identifier ของ license ในข้อความที่ตรวจได้

Repository ที่เชื่อมจากหน้า official อธิบาย code release และการ cite dataset แต่ไม่แสดง LICENSE file ในรายการไฟล์ที่เปิดตรวจได้ในรอบนี้

Official references:
- https://nlp.stanford.edu/projects/jesc/
- https://github.com/rpryzant/JESC
- https://arxiv.org/abs/1710.10639

### 3.2 Risk and recommendation

- คำว่า “Creative Commons” โดยไม่ระบุ subtype ยังไม่เพียงพอสำหรับกำหนดสิทธิ์ reuse/redistribution
- การที่ข้อมูลมาจาก movie/TV subtitles เพิ่มความจำเป็นในการตรวจสิทธิ์ของ source materials และ scope ของ dataset license
- “freely available” ไม่ได้แปลว่า public domain หรืออนุญาตให้เผยแพร่ extracted subtitle text ในผลิตภัณฑ์
- คุณภาพ subtitle และ alignment ต้องตรวจเป็นราย record; ห้ามใช้เป็น linguistic gold standard

**Status: HOLD / RESEARCH-ONLY.** ต้องได้ exact license identifier, version/release terms และคำตอบเรื่อง redistribution of extracted sentence records ก่อนพิจารณานำเข้า

---

## 4. BCCWJ1 / BCCWJ2

### 4.1 BCCWJ1 official findings

NINJAL ระบุว่า BCCWJ มีข้อมูลภาษาญี่ปุ่นเขียนร่วมสมัยประมาณ 104.3 ล้านคำจากหลาย genre และมีทั้ง:
- Shonagon: online search, no subscription
- Chunagon: ใช้ภายใต้ usage contract
- Paid edition: ใช้ภายใต้ contract

หน้า official ระบุว่า commercial use พิจารณาเป็นรายกรณี แต่ FAQ ให้ข้อจำกัดที่ชัดเจนกว่า:
- หากมีโอกาส product development ควรสมัคร commercial-use category
- การนำข้อความที่ extract จาก corpus เข้าไปประกอบผลิตภัณฑ์ **ไม่อนุญาต**
- commercial use จำกัดการใช้ statistical information derived from the corpus
- newspaper sample data ห้ามใช้เชิงพาณิชย์

Official references:
- https://clrd.ninjal.ac.jp/bccwj/en/index.html
- https://clrd.ninjal.ac.jp/bccwj/en/qa.html
- https://clrd.ninjal.ac.jp/bccwj/en/fee.html

### 4.2 BCCWJ2

NINJAL แยก BCCWJ1 และ BCCWJ2 และมี Terms of Service ของ BCCWJ2 แยกต่างหาก; terms ที่ตรวจพบจำกัดการใช้บริการไว้กับ personal research/education และกำหนดให้ปรึกษา/ขอความยินยอมก่อนใช้ผลการวิจัยในเชิงพาณิชย์

Reference:
- https://clrd.ninjal.ac.jp/corpus-terms/BCCWJ2_TermsOfService.pdf

### 4.3 Recommendation

**REFERENCE-ONLY.** ใช้ศึกษาการใช้ภาษาได้ภายในขอบเขตที่อนุญาต แต่ห้ามนำ extracted text เข้า ECP player-facing sentence dataset หรือผลิตภัณฑ์จากเงื่อนไขที่ตรวจพบในปัจจุบัน. หากต้องการใช้สถิติ/ข้อมูลที่ derive จาก corpus ต้องตรวจ exact contract และ scope อีกครั้ง

---

## 5. CSJ — Corpus of Spontaneous Japanese

### 5.1 Official findings

CSJ เป็น corpus ภาษาพูดที่ใช้ภายใต้ license agreement; NINJAL แยก non-commercial และ commercial contracts และกำหนดขอบเขตผู้ใช้/วัตถุประสงค์/ระยะเวลา

จากตัวอย่าง official contract:
- Non-commercial Derivative Works ใช้ได้เฉพาะ internal use; ห้ามใช้ให้บริการ third parties และห้ามให้ derivative works แก่ third parties
- “Analog of CSJ” แยกจาก Derivative Works และรวม:
  - translation of CSJ/texts
  - data/database ที่ extract partial sentences หรือ partial texts แม้ปริมาณน้อย
  - summaries of CSJ/texts
  - processed data ที่ reconstruct กลับเป็น individual sentences ได้
- Commercial contract มีข้อกำหนดสำหรับ Derivative Works แยกจาก Analog of CSJ; ตัวอย่างสัญญายังต้องพิจารณารายช่องที่เลือกและรายละเอียด Application Form/approved purpose
- NINJAL ระบุว่าการใช้ทั่วไป/ไม่ใช่เชิงพาณิชย์แล้วเปลี่ยนไปสู่ product development ต้องทำสัญญาใหม่

Official references:
- https://clrd.ninjal.ac.jp/csj/en/
- https://clrd.ninjal.ac.jp/csj/en/qa.html
- https://clrd.ninjal.ac.jp/csj/en/fee.html
- https://clrd.ninjal.ac.jp/csj/en/doc/contract/CSJ_Non_Commercial_2_Academic.pdf
- https://clrd.ninjal.ac.jp/csj/en/doc/contract/CSJ_Commercial_1_Personal_SAMPLE.pdf

### 5.2 Recommendation

**REFERENCE-ONLY / NO SENTENCE EXTRACTION FOR ECP DISTRIBUTION.** ห้ามนำ partial sentences, transcripts, translations หรือ summaries ไปเป็น player-facing corpus โดยอาศัยเพียงการซื้อ/เข้าถึง CSJ. หากมี use case ที่ต้องการ derivative outputs ต้องส่งรายละเอียดให้ NINJAL ยืนยันเป็นลายลักษณ์อักษรและทำสัญญาที่ครอบคลุม output ชนิดนั้นก่อน

---

## 6. Human-authored examples and current Pilot Fixture provenance

### 6.1 Requirements for genuinely human-authored examples

สำหรับ Pilot และ curated dialogue ที่เป็น Human-authored จริง:
- ระบุ `origin_type = human_authored`
- เก็บ author/creator, creation date, version และ rights declaration
- เก็บ reviewer และ review status แยกจาก creator
- เก็บ original draft และ proposed revisions แยกกัน
- ผู้สร้างต้องมีสิทธิ์ในข้อความที่ให้ใช้
- ห้ามอ้างว่าเป็นตัวอย่างจาก corpus ภายนอกหากไม่ได้มาจาก corpus จริง
- การมีสิทธิ์ใช้ข้อความไม่ได้เท่ากับ linguistic approval

### 6.2 Project Owner clarification — existing ECP-MC Pilot Fixture (2026-12-03)

The Project Owner confirms that the existing fixture at `docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json` was generated by ChatGPT from source material that previously had documented references, but those original references cannot currently be located.

Record the provenance as:
- Creator/generating agent: ChatGPT (AI-generated)
- Creation basis: previously referenced source material; exact original references currently unavailable
- Original reference verification: UNVERIFIED / NOT LOCATED
- Human authorship: NOT CLAIMED
- External source-rights verification: UNVERIFIED; not required as a separate blocker for the Project Owner-authorized internal Research-only scope
- Linguistic/human review: unchanged; AI review does not imply human review or linguistic approval
- Current fixture release/use scope: retain the fixture's declared `AI_REVIEWED_RESEARCH_ONLY` and research-only restrictions

This owner decision establishes the fixture's permitted project scope: AI-generated / `AI_REVIEWED_RESEARCH_ONLY` for internal research, testing and system development. The missing original references remain unavailable/unverified and must be recorded honestly, but this gap is not a blocker for that explicitly restricted internal scope. This is a project-level research-use classification, not a legal license grant and not permission for external distribution, publication or player-facing/product use. Do not relabel the fixture as human-authored or source-verified. Keep the original fixture immutable; record this decision in derived provenance/documentation only.

**Current ECP-MC-3E consequence:** the Project Owner has now explicitly established the existing fixture as eligible for the internal Research-only scope because it is identified as ChatGPT-generated and retains `AI_REVIEWED_RESEARCH_ONLY`. The source-reference gap remains documented but does not block internal 3E research use. External/product/player-facing eligibility remains NOT GRANTED.

---

## 7. ECP-1 Source Selection Decision Proposal

| Source | Proposed role | Import policy |
|---|---|---|
| Human-authored | Primary Pilot / curated dialogue | Allowed after creator provenance, rights basis and separate linguistic review are recorded |
| AI-generated, Project Owner-designated Research-only | Internal Pilot / research fixture | Allowed within the explicit internal Research-only boundary; retain AI origin and unverified-reference disclosure; no human/linguistic approval or external/product release implied |
| Tatoeba CC0 Japanese subset | First external candidate source | Conditional; record-level license/provenance validation required |
| Tatoeba CC BY 2.0 FR | Secondary candidate source | Conditional; attribution and compatible derivative terms required |
| JESC | Research-only discovery | Hold until exact CC license subtype and source-rights scope are confirmed |
| BCCWJ1/BCCWJ2 | Linguistic reference | No extracted sentence text in product dataset under current official conditions |
| CSJ | Linguistic reference | No extracted sentence/translation/summary redistribution absent explicit written permission |

### Gate conditions before external import

1. Identify exact corpus release/version and download source.
2. Capture official license/contract and date accessed.
3. Identify whether each record is original, translation, subtitle, audio transcript, or derived text.
4. Store license/provenance per record, not merely per corpus.
5. Define allowed operations: internal analysis, modification, training, display, redistribution, commercial use.
6. Confirm compatibility with intended ECP use and future player-facing dataset.
7. Define attribution output and source deletion/revocation handling.
8. Obtain written permission where official terms require individual approval.
9. Run quality/linguistic review separately from license review.

---

## 8. Current ECP-1 Gate Status

- **Source landscape research:** UPDATED / COMPLETED FOR THE SOURCES LISTED ABOVE
- **Tatoeba candidate policy:** DOCUMENTED — CC0 subset preferred; CC BY conditional
- **JESC:** HOLD — exact license subtype unresolved
- **BCCWJ:** REFERENCE-ONLY for extracted text in product dataset
- **CSJ:** REFERENCE-ONLY; extracted sentences/analog data not approved for distribution
- **External corpus acquisition/import:** NOT AUTHORIZED
- **Existing ECP-MC Pilot Fixture:** AI-generated by ChatGPT; original references unavailable/unverified; Project Owner-designated `AI_REVIEWED_RESEARCH_ONLY`; eligible for internal Research-only work; external/product/player-facing use NOT GRANTED
- **Legal/contract clearance:** still required for any selected external corpus and exact use case

This audit is a source research record, not legal advice and not a signed license grant. The project must not interpret it as permission to download, redistribute, or commercialize corpus records beyond the exact terms described by the corpus owner.
