# Character Token & Composition — คำอธิบายสถาปัตยกรรมและบันทึกการตัดสินใจ (ภาษาไทย)

**โครงการ:** ことばの使い方ラボ (Kotoba no Tsukaikata Lab)  
**เอกสารคู่กับ:** docs/character-token-composition-architecture-v1.md  
**สถานะ:** เอกสารอธิบายและบันทึกการตีความ ไม่ใช่เอกสารแทน Specification ภาษาอังกฤษ  
**วันที่:** 2026-12-02

## 1. วัตถุประสงค์

เอกสารนี้อธิบายเจตนาและเหตุผลของ Architecture Specification v1 เพื่อให้เจ้าของโครงการ ผู้พัฒนา และผู้รีวิวเข้าใจตรงกัน โดยไม่เปลี่ยนข้อกำหนดต้นฉบับหรือเพิ่มความสามารถที่ไม่ได้ระบุไว้ใน Specification

Specification ภาษาอังกฤษเป็นเอกสารสัญญาทางสถาปัตยกรรมหลัก ส่วนเอกสารนี้เป็นคำอธิบายประกอบ หากพบความไม่ตรงกัน ให้หยุดและบันทึกประเด็นเพื่อแก้เอกสารทั้งสองฉบับอย่างชัดเจน ห้ามเลือกตีความตามความสะดวกเอง

## 2. สรุปแนวคิดหลัก

การเปลี่ยนจาก Word Token เป็น Character Token หมายถึงผู้เล่นเก็บตัวอักษรทีละหน่วยที่มองเห็นได้ แล้วนำไปประกอบใน Composition Workspace แยกจาก World

ตัวอย่าง 私は学校に行きます:
- แบบเดิม: ผู้เล่นอาจเก็บหน่วยข้อความ เช่น 私, は, 学校, に, 行きます
- แบบใหม่: ผู้เล่นเก็บ 私, は, 学, 校, に, 行, き, ま, す และเครื่องหมายวรรคตอนเป็นอีก Instance หาก Scenario จัดให้มี

หน่วยที่ผู้เล่นเก็บเป็นหน่วย Gameplay ไม่ใช่คำ ไม่ใช่ Morpheme และไม่ใช่ GiNZA Chunk โดยอัตโนมัติ

## 3. ต้องแยกคำว่า Token อย่างน้อยสี่ความหมาย

1. **World Pickup Entity:** วัตถุที่ปรากฏใน World มีตำแหน่ง เคลื่อนที่ มีอายุ และถูกรวบรวมได้
2. **Character Definition:** ต้นแบบของตัวอักษรที่แสดง เช่น 学
3. **Character Instance:** ตัวอักษรหนึ่งชิ้นที่ผู้เล่นเก็บได้จริง มี ID เฉพาะ
4. **Character Occurrence:** การนำ Character Instance นั้นมาใช้ใน Composition หนึ่งครั้ง

เหตุผลที่ต้องแยกคือ World Pickup อาจหายไปเมื่อเก็บ แต่ Character Instance ต้องคงอยู่ใน Inventory และอาจถูกนำไปจัดเรียงตลอดวงจรการเล่นโดยไม่สูญเสียประวัติ

**ข้อควรระวัง:** Runtime ปัจจุบันยังใช้ WordToken ใน src/game/world_core.py และ InventoryEntry โดยตรง นี่เป็นข้อเท็จจริงของระบบปัจจุบัน ไม่ใช่สถาปัตยกรรมใหม่ เราจะไม่เปลี่ยนหรือแอบตีความโค้ดเดิมให้เป็น Character Token ในงานเอกสารรอบนี้

## 4. Mixed Token Sources

โลกเกมมีตัวอักษรหลายบทบาท:
- Required: ตัวอักษรที่ Scenario จัดเตรียมไว้สำหรับวัตถุประสงค์หนึ่งหรือหลายแบบ
- Alternative: ตัวเลือกที่ Scenario เขียนกำกับไว้ว่าเป็นอีกทางเลือกหนึ่ง
- Decoy: ตัวลวงที่ผู้เล่นอาจเก็บหรือไม่เก็บก็ได้

ทั้งสามอย่างเป็นข้อมูล Gameplay ไม่ใช่ผลการประเมินภาษา ตัวอักษรที่เป็น Decoy ไม่ได้ทำให้คำตอบผิดโดยอัตโนมัติ และ Alternative ไม่ได้หมายความว่าเป็นคำตอบที่ได้รับการรับรองแล้ว

ข้อเสนอที่นำมาใช้เป็นค่าเริ่มต้นคือให้บทบาทเหล่านี้อยู่ใน Scenario/Encounter-specific Source Record ไม่ฝังไว้ใน Character Definition เพราะตัวอักษรเดียวกันอาจมีบทบาทต่างกันในคนละ Scenario

## 5. Punctuation และ Unicode

เครื่องหมาย เช่น 。, 、, ！, ？ เป็น Character Token ประเภท PUNCTUATION ส่วน ー เป็น LONG_VOWEL_MARK ไม่ใช่เครื่องหมายวรรคตอน

หน่วย Character Token ใช้ Unicode Extended Grapheme Cluster (EGC) ซึ่งใกล้เคียงกับหน่วยที่ผู้เล่นมองเห็น ไม่ใช่ byte หรือ code point เดี่ยว

ตัวอย่าง:
- が เป็นหนึ่ง EGC แม้รูป Unicode แบบ decomposed อาจประกอบด้วย code point มากกว่าหนึ่งตัว
- きゃ เป็นสอง EGC ตามรูปแบบการเก็บทีละตัว: き และ ゃ
- パ เป็นหนึ่ง EGC
- ー เป็นหนึ่ง EGC

ระบบต้องรักษาข้อความดิบตามที่ผู้เล่นเลือก การ Normalize ใช้เพื่อเปรียบเทียบได้เมื่อมีนโยบายชัดเจนเท่านั้น ห้ามเขียนทับข้อความต้นฉบับ

เลือกและติดตั้ง `regex==2026.11.30` แล้ว โดยใช้ `\\X` สำหรับ Unicode Extended Grapheme Cluster และกำหนด Policy เป็น `UAX29-EGC-Unicode18.0.0-regex2026.11.30` มี CI บน Linux / CPython 3.14 ผ่านสำหรับ CT-1/CT-2 แล้ว แต่การตรวจสอบบน Windows และสภาพแวดล้อม Deployment จริงยังค้างอยู่ การ Normalize ยังแยกจากข้อความดิบและยังไม่มีนโยบายเปรียบเทียบที่อนุมัติ

## 6. Composition Workspace และสองโหมด

Workspace เป็นพื้นที่ทำงานแยกจาก World:
- Inventory แสดงตัวอักษรที่เก็บได้
- Composition Area เป็นพื้นที่จัดเรียง
- Text Span Controls ใช้สร้าง/แยก/รวมกลุ่มข้อความ
- Raw Text Preview แสดงข้อความที่เกิดจากลำดับตัวอักษรจริง
- History รองรับการย้อนกลับหรือบันทึก Revision
- Submit ส่ง Snapshot ไปยัง Construction Layer ผ่าน Adapter

**Word-first:** สร้าง Text Span ก่อน เช่น 学 + 校 เป็น Span 学校 แล้วจึงจัดเรียง Span เป็นประโยค

**Sentence-first:** เรียงตัวอักษรเป็นประโยคก่อน แล้วสร้าง Span เมื่อจำเป็น เช่น เรียง 私 は 学 校 に 行 き ま す แล้วค่อยจัดกลุ่ม 学校 และ 行きます

Text Span เป็นกลุ่มที่ผู้เล่นสร้าง ไม่ได้ยืนยันว่ากลุ่มนั้นเป็นคำที่ถูกต้องตามพจนานุกรมหรือไวยากรณ์

ทั้งสองโหมดต้องส่ง Composition Output Contract เดียวกัน ไม่สร้าง Construction Layer สองชุด

## 7. Inventory และการรักษาตัวตน

ค่าเริ่มต้นสำหรับการออกแบบรอบแรก:
- Instance หนึ่งตัวถูกจองได้ใน Composition เดียวในเวลาเดียวกัน
- Instance เดียวกันปรากฏได้ไม่เกินหนึ่งครั้งใน Composition เดียว
- เมื่อนำออกจาก Draft ให้คืนสถานะเป็น AVAILABLE ไม่ลบ Instance
- Submit ไม่ Consume ตัวอักษรโดยอัตโนมัติ
- ตัวอักษรที่ไม่ได้ใช้ยังคงอยู่ใน Inventory
- Data Model อาจรองรับหลาย Draft แต่ UI รุ่นแรกแสดง Draft เดียว
- ยังไม่กำหนด Inventory Capacity, Discard, Return to World หรือการบันทึกข้าม Session

กฎเหล่านี้เป็นค่าเริ่มต้นเพื่อป้องกันข้อมูลสูญหายและการใช้ตัวอักษรซ้ำอย่างไม่ตั้งใจ ไม่ใช่การกำหนดสมดุลเกมขั้นสุดท้าย

## 8. ความสัมพันธ์กับ Construction และ Evaluation เดิม

ลำดับแนวคิดคือ:

Character Instance → Character Occurrence → Text Span (optional) → Lexical Occurrence → Particle Assignment

แต่ลูกศรนี้ไม่ใช่การแปลงอัตโนมัติ Text Span ไม่เท่ากับ Lexical Occurrence

Lexical Occurrence ต้องมี ID ของตัวเอง และ Particle Host ต้องอ้างถึง Lexical Occurrence ที่ระบุได้แน่นอน ไม่ใช่ Character Instance หรือข้อความผิวหน้าเพียงอย่างเดียว

Construction Adapter ต้องตรวจสอบความสัมพันธ์ทั้งหมด หากไม่ชัดเจนต้องรายงานว่าไม่สามารถ Mapping ได้ ห้ามเดาคำ ห้ามใช้ Dictionary แบ่งคำ ห้ามใช้ GiNZA แทนการตัดสินใจของผู้เล่น และห้ามซ่อมคำตอบให้อัตโนมัติ

ระบบประเมินเดิมยังแยก Grammar, Naturalness, Context และ Meaning ทั้งสี่ด้านเหมือนเดิม ต้อง Submit อย่างชัดเจนเท่านั้น และไม่มีหลักฐานไม่ได้หมายความว่าผู้เล่นตอบผิด

## 9. Challenge และ Guided

Challenge ต้องเปิดเผยสถานการณ์ บทสนทนา และข้อมูลที่จำเป็นต่อการเข้าใจสิ่งที่กำลังสื่อสาร แต่ต้องซ่อนเป้าหมายภายใน Accepted Answers และหลักฐานการประเมินที่เป็นความลับก่อน Submit

Guided สามารถแสดง Hint ที่ Scenario อนุมัติ และอาจเสนอการจัดกลุ่ม Text Span ได้ แต่คำแนะนำต้องไม่เปลี่ยนข้อมูลหรือจัดคำตอบแทนผู้เล่นโดยไม่แจ้ง

ทั้งสองโหมดใช้ Construction และ Evaluation semantics เดียวกัน

## 10. สถานะ Runtime ที่ตรวจสอบแล้ว ณ 2026-12-02

มีการ Implement แบบแยกส่วนแล้ว:
- Character Definition, Character Source Record และ Character Instance models
- Unicode EGC segmentation adapter โดยใช้ dependency ที่ pin เวอร์ชัน
- Immutable Character Inventory พร้อม acquire / reserve / release / explicit consume
- Character Occurrence, Text Span, Composition และ Composition Output Contract v1.0
- Pure Composition Engine สำหรับเลือก/นำออก/ล้าง/เรียง Occurrences, สร้าง/แยก/รวม/ยกเลิก Text Spans และสลับโหมดแบบรักษาข้อมูล
- Strict JSON-compatible `to_dict` / `from_dict` และ deterministic `to_json` / `from_json` พร้อม round-trip tests
- Focused CI ผ่านสำหรับ CT-1 + CT-2 บน CPython 3.14

สิ่งที่ยังไม่มี:
- Composition Workspace UI และการโต้ตอบจริงในเกม
- Undo/Redo UI หรือ revision restoration workflow
- Canonical digest
- Character-to-Construction Adapter
- World Pickup → Character Instance conversion
- Scenario authoring/runtime integration
- Challenge/Guided integration
- Windows/local และ target deployment validation

การมี Data Model และ Pure Engine ไม่ได้หมายความว่าผู้เล่นสามารถเล่น Character Composition ใน Streamlit ได้แล้ว

## 11. แผนเร่งรัดถึงกำหนดส่ง

1. CT-0: ตรวจสอบ Repository และสัญญาเดิม — เสร็จแล้ว
2. CT-1: Character Token Foundation — Implemented; focused CI 17 tests ผ่าน
3. CT-2: Composition Data Model / Pure Engine / Output JSON v1.0 — Implemented; focused CI ผ่าน
4. CT-3: ตรวจสอบ Dual Mode parity, Composition completeness และ Workspace workflow โดยยังไม่สร้าง UI ที่ยังไม่มีข้อกำหนดชัดเจน
5. CT-4: ออกแบบ Character-to-Construction Adapter จาก C2.4/S5 contracts และทดสอบ mapping แบบไม่แก้ Construction/C1/S5 เดิม
6. CT-5/CT-6: วางแผน Challenge/Guided และ World Pickup integration เป็นงานแยก ไม่อ้างว่าเสร็จจาก CT-1/CT-2
7. รัน Full Repository Test Suite และตรวจ Windows/Deployment ก่อนส่งมอบ

ห้ามลดคุณภาพโดยอ้างว่าทุก Phase เสร็จเพื่อให้ทันเวลา หาก Runtime ยังไม่ผ่านการทดสอบ ต้องระบุเป็นงานค้างอย่างตรงไปตรงมา

ห้ามลดคุณภาพโดยอ้างว่าทุก Phase เสร็จเพื่อให้ทันเวลา หาก Runtime ยังไม่ผ่านการทดสอบ ต้องระบุเป็นงานค้างอย่างตรงไปตรงมา

## 12. Change Audit — 2026-12-02

- เพิ่ม docs/character-token-composition-architecture-v1.md: Specification ภาษาอังกฤษฉบับเต็ม กำหนดขอบเขต โมเดลข้อมูล Composition Modes Output Contract Unicode Punctuation Construction/Evaluation boundary Tests Open Decisions และ Implementation Gates
- เพิ่ม docs/character-token-composition-architecture-notes-th.md: คำอธิบายภาษาไทยและบันทึกการตีความ เพื่อให้ผู้พัฒนาและผู้รีวิวเข้าใจเจตนาตรงกัน
- การเปลี่ยนแปลงรอบนี้เป็นเอกสารเท่านั้น ยังไม่มีการเพิ่ม/แก้ Runtime Code, Tests, Dependencies, Scenario Schema, SentenceData, Construction, C1/S5, app.py หรือ Deployment
- ตรวจสอบ Repository branch streamlit-gameplay-realtime-v3 และ PR #30 ก่อนแก้ไข
- ผลการทดสอบ: ไม่ได้รัน Python tests เนื่องจากรอบนี้เป็นการเพิ่มเอกสาร
- ความเสี่ยง: Open Decisions บางข้อเป็น adopted defaults สำหรับการออกแบบ ไม่ใช่ข้อเท็จจริงจาก Runtime; ต้องรักษาป้ายสถานะและห้ามนำไปใช้เป็นพฤติกรรม Runtime โดยไม่มี CT phase และ tests
- งานคงเหลือ: CT-0 compatibility matrix; CT-1 Unicode implementation decision; CT-1 data contracts/tests; CT-2 output serialization and revision contract; CT-4 adapter mapping.


## 13. สถานะ CT-1 ที่เริ่มดำเนินการแล้ว — 2026-12-02

เพิ่มแพ็กเกจแยก src/game/character_tokens/ โดยมี:
- grapheme_segmenter.py: แบ่ง Unicode Extended Grapheme Cluster ด้วย regex เวอร์ชันที่ Pin ไว้ และไม่ Normalize/เขียนทับข้อความดิบ
- character_models.py: Definition, Source Record, Instance, หมวดตัวอักษร, Source Type, Inventory Status และการตรวจสอบ Reference
- inventory.py: Inventory แบบ immutable พร้อม acquire, reserve, release และ consume แบบเรียกใช้โดยชัดแจ้ง
- tests/test_character_token_foundation.py: ทดสอบ Unicode, Identity, Source Record, Inventory, Reservation และ Punctuation
- requirements.txt: เพิ่ม regex==2026.11.30
- Workflow แยกสำหรับทดสอบ CT-1 บน Python 3.14

การปรับความหมายของ Inventory: RELEASED เป็นเหตุการณ์/การเปลี่ยนสถานะ ไม่ใช่สถานะถาวรใน Inventory; เมื่อ Release แล้ว Instance กลับเป็น AVAILABLE

สิ่งที่ยังไม่ได้ทำ: Character Occurrence, Text Span, Composition, Output Serialization, Workspace UI, World Pickup Adapter และ Construction Integration

การเพิ่ม CT-1 นี้เป็นการเพิ่มระบบใหม่แบบแยกส่วน ไม่ได้แก้ World Core, GameSession, Construction, Sentence Engine, Scenario Schema v1, C1/S5 หรือ app.py


## 14. ผลทดสอบ CT-1 และสถานะส่งมอบ — 2026-12-02

- CT-1 เพิ่มแพ็กเกจแยกและทดสอบผ่าน GitHub Actions บน CPython 3.14.10 จำนวน 17 tests
- Gameplay Test Lab regression test step ผ่าน 21 tests บน Python 3.14.6; Workflow ถูกยกเลิกภายหลังจากขั้นตอนทดสอบสำเร็จเนื่องจากมี Commit ใหม่และระบบ concurrency
- ยังไม่ได้อ้างว่ารัน Full Repository Test Suite ทั้งหมด
- ยังต้องตรวจสอบการติดตั้งบน Windows ของผู้ใช้และ Streamlit deployment target
- รายงาน Audit ฉบับเต็ม: docs/character-token-ct1-foundation-implementation.md
- CT-2 ยังไม่เริ่ม: ยังไม่มี Character Occurrence, Text Span, Composition, Output Contract runtime หรือ Workspace UI


## 15. สถานะ CT-2 — Character Composition Core

เพิ่มโมเดลและ Engine สำหรับการประกอบตัวอักษรแบบแยกส่วนแล้ว:
- CharacterOccurrence เก็บตัวตนของ Character Instance ที่ถูกนำมาใช้ใน Composition
- TextSpan เป็นกลุ่ม Occurrence ที่ผู้เล่นกำหนดเอง ต้องต่อเนื่องและไม่ซ้อนทับ
- Composition เก็บลำดับตัวอักษร โหมด Revision และประวัติการแก้ไข
- CompositionOutput Contract v1.0 เป็นผลลัพธ์ร่วมของ Word-first และ Sentence-first
- Engine รองรับเลือก/จองตัวอักษร ลบ/คืน Inventory ล้าง Composition เรียงใหม่ สร้าง/แยก/รวม/ยกเลิกกลุ่ม เปลี่ยนโหมด และสร้าง Output
- Raw Text เกิดจากการต่อ Surface เดิมตามลำดับจริง ไม่มีการ Normalize หรือแก้คำ
- การประเมินภาษาและ Construction ยังไม่ถูกเรียกใช้

ผลทดสอบล่าสุด:
- CT-1 + CT-2: 30 tests ผ่านบน CPython 3.14.10
- Gameplay regression: 21 tests ผ่านบน Python 3.14.6
- ทั้งสอง GitHub Actions PR workflows สำเร็จ
- ยังไม่ได้รัน Full Repository Test Suite และยังต้องทดสอบ Windows/Deployment

ยังไม่ทำ: JSON serialization/canonical digest, Workspace UI, Undo/Redo UI, Construction Adapter, Scenario integration, World Pickup conversion และ Challenge/Guided integration

รายงาน Audit ฉบับเต็ม: docs/character-token-ct2-composition-implementation.md


## 16. JSON Contract และ Full Regression Test — 2026-12-02

เพิ่มการแปลง CompositionOutput v1.0:
- to_dict / from_dict
- to_json / from_json
- JSON เรียง Key คงที่และใช้รูปแบบกระชับ
- ไม่ Escape ตัวอักษรญี่ปุ่นเป็น ASCII
- ปฏิเสธ Field ที่หายไปหรือไม่รู้จัก
- ตรวจสอบ Identity, ลำดับ, Span, Provenance, Raw Text และ Punctuation ตอนอ่านกลับ

ผล CI ล่าสุด:
- Character Token + Composition: 33 tests ผ่านบน CPython 3.14.10
- Gameplay Test Lab เดิม: 21 tests ผ่านบน Python 3.14.6
- Full Repository Test Suite: 384 tests ผ่านบน Python 3.12 รวมการโหลด ja_ginza จริงและตรวจสอบ Dependency
- ทั้งสาม PR workflows สำเร็จ

ยังเหลือ Canonical Digest, Workspace UI, Undo/Redo, Construction Adapter, World Integration และการทดสอบ Windows/Deployment


## 13. บันทึกสถานะเพิ่มเติม — CT-1 / CT-2 (2026-12-02)

- CT-1 และ CT-2 มี Runtime Code และ focused tests จริงใน `src/game/character_tokens/` และ `tests/test_character_*.py` ไม่ใช่เฉพาะเอกสาร
- Composition Output JSON v1.0 มี `to_dict`, `from_dict`, `to_json`, `from_json` และ strict validation แล้ว ส่วน canonical digest ยังไม่ทำ
- CI ที่ตรวจสอบในรอบนี้รายงาน Character Token Foundation และ Gameplay Test Lab ผ่านตาม workflow ของแต่ละส่วน
- Full Repository Test Suite เริ่มทำงานบน commit ที่ตรวจสอบ แต่ต้องตรวจผลสรุปก่อนรายงานว่าผ่าน
- เอกสารนี้เป็นคำอธิบายภาษาไทย ไม่ใช่เอกสารแทน Specification ภาษาอังกฤษ หากแก้ Specification ต้องปรับเอกสารนี้ให้สอดคล้องในรอบเดียวกัน


---

# ภาคผนวก CT-3 — การทำงานจริงของ Word-first และ Sentence-first (2026-12-02)

## เป้าหมาย

CT-2 สร้างข้อมูล Composition, Character Occurrence, Text Span และ Composition Output Contract v1.0 แล้ว ส่วน CT-3 เพิ่มชั้น Workflow ที่ทำให้ Word-first และ Sentence-first มีวิธีทำงานต่างกันจริง โดยยังใช้ข้อมูลกลางชุดเดียวกัน

**ยังไม่ใช่ Workspace UI และยังไม่ใช่การเชื่อม Construction**

## 1. Word-first

ลำดับการทำงานที่กำหนดเป็นค่าเริ่มต้น:

1. ผู้เล่นเลือก Character Instance จาก Inventory
2. เรียง Character Occurrences เพื่อสร้างกลุ่มข้อความ
3. สร้าง Text Span ตามการจัดกลุ่มของผู้เล่น
4. หากต้องการจัดเรียง Span เป็นหน่วยระดับประโยค ทุก Occurrence ต้องอยู่ใน Text Span อย่างละหนึ่งกลุ่มพอดี
5. Span ที่มีตัวอักษรเดียวอนุญาตได้ เช่น คำช่วยหรือเครื่องหมายวรรคตอน โดยระบบไม่กำหนดบทบาททางภาษาให้
6. จัดเรียง Text Span ทั้งกลุ่มเป็นลำดับประโยค โดยไม่เปลี่ยนลำดับตัวอักษรภายใน Span

หากยังมี Occurrence ที่ไม่ได้อยู่ใน Span จะยังคงเป็น Draft ที่แก้ไขต่อได้ แต่ยังใช้คำสั่งจัดเรียง Span ทั้งประโยคไม่ได้ นี่เป็นเงื่อนไขของการกระทำนั้น ไม่ใช่การตัดสินว่าผู้เล่นตอบผิด

## 2. Sentence-first

1. ผู้เล่นเลือก Character Instance จาก Inventory
2. เรียง Character Occurrences โดยตรงเป็นลำดับข้อความ/ประโยค
3. จะสร้าง Text Span ภายหลังเมื่อจำเป็นก็ได้
4. ถ้ามี Span อยู่แล้ว การเรียงใหม่ต้องไม่ทำให้ Span ซ้อนทับหรือขาดความต่อเนื่อง
5. ไม่มีการแบ่งคำอัตโนมัติ ไม่มีการกำหนดบทบาทคำช่วย และไม่มีการตรวจความถูกต้องทางภาษาในชั้นนี้

## 3. การสลับโหมด

การสลับโหมด:
- สร้าง Composition revision ใหม่
- รักษา Raw Text เดิม
- รักษา Occurrence ID และ Character Instance ID
- รักษาความสัมพันธ์ของ Text Span
- รักษา provenance
- ไม่สร้างกลุ่มคำหรือแบ่งคำให้อัตโนมัติ

ทั้งสองโหมดส่งผลลัพธ์ผ่าน Composition Output Contract v1.0 เดียวกัน โดยบันทึกชื่อโหมดเพื่อการตรวจสอบย้อนหลัง แต่ไม่สร้างกฎภาษาแยกกัน

## 4. ไฟล์ที่เพิ่มและแก้ไข

| Path | การเปลี่ยนแปลง |
|---|---|
| src/game/character_tokens/composition_workflows.py | เพิ่ม API สำหรับ Workflow ที่แยกตามโหมด |
| src/game/character_tokens/__init__.py | Export API ใหม่ |
| tests/test_character_composition_modes.py | เพิ่มการทดสอบ Workflow ทั้งสองแบบ |
| docs/character-token-ct3-dual-composition-workflows.md | เพิ่มรายงานสถาปัตยกรรมและ Change Audit ภาษาอังกฤษฉบับเต็ม |

## 5. ขอบเขตที่ไม่เปลี่ยน

ไม่แก้ CT-1 Models/Inventory, CT-2 Composition Contract, World Core, Token Lifecycle, GameSession, Construction, SentenceReconstructor, Sentence Engine, SentenceData, Scenario Schema v1, C1/S5, Dictionary Engine, app.py หรือ gameplay_test_app.py

World Pickup Entity ยังไม่ถูกแปลงเป็น Character Instance และยังไม่มี Workspace UI ใน CT-3 นี้

## 6. การทดสอบและสถานะ

เพิ่มการทดสอบ 8 กรณี ครอบคลุม:
- Sentence-first เรียงตัวอักษรโดยตรง
- Word-first จัดกลุ่มและเรียง Text Span
- ปฏิเสธการเรียง Span เมื่อมี Occurrence ไม่ถูกจัดกลุ่ม
- เรียงตัวอักษรภายใน Span
- ป้องกันการสลับลำดับ Span ผ่านคำสั่งเรียงตัวอักษร
- ปฏิเสธการเรียก Workflow ผิดโหมด
- สลับโหมดโดยรักษาข้อมูลและ Identity
- ทั้งสองโหมดใช้ Output Contract เดียวกันและไม่มีฟิลด์บทบาททางไวยากรณ์

ผล CI ต้องตรวจจาก PR head ล่าสุดก่อนประกาศว่า CT-3 ผ่านการทดสอบ ไม่ได้อ้างว่ามีการรันทดสอบ Python ในเครื่องแล้ว

## 7. งานที่ยังเหลือ

- ตรวจผล CI ล่าสุด
- ออกแบบ Composition Workspace UI
- พิจารณา Undo/Redo หรือ revision restoration
- CT-4 ออกแบบ Adapter เชื่อม Construction
- CT-5 เชื่อม Challenge/Guided และข้อกำหนด Hint
- CT-6 เชื่อม World Pickup กับการสร้าง Character Instance
- ตรวจติดตั้งบน Windows และ Streamlit deployment


---

# ภาคผนวก CT-4 — การออกแบบตัวเชื่อม Character Composition กับ Construction (2026-12-02)

**สถานะ: Design Review เท่านั้น ยังไม่มีการเขียน Adapter Runtime**

## 1. เหตุผลที่ต้องแยก Adapter ใหม่

จากการตรวจ Repository พบว่า Construction ปัจจุบันยังทำงานกับ Game Tile / SelectedTile / token_id ไม่ได้ทำงานกับ Character Occurrence ID โดยตรง ส่วน SentenceReconstructor ก็สร้างผลจาก Game Tile ไม่ใช่จาก Character Composition

ขณะที่ S5.0 SubmissionSnapshot ต้องการ TokenOccurrence ที่มี ID, ลำดับ, text, lexical_key และชนิด LEXICAL หรือ PARTICLE พร้อม ParticleHostAssignment ที่อ้างอิง occurrence ID อย่างชัดเจน

ดังนั้นห้ามนำ Character Composition Output ไปแปลงเป็น GameSession หรือ SelectedTile แบบฝืนโครงสร้างเดิม และห้ามนำ C2.4 Game-to-Snapshot Adapter เดิมมาใช้โดยตรง เพราะ Adapter เดิมอาศัย Scenario vocabulary และ token_id

## 2. หลักการสำคัญ: Text Span ไม่ใช่ Lexical Occurrence

Text Span เป็นเพียงกลุ่มข้อความที่ผู้เล่นสร้างขึ้นเอง

แม้ผู้เล่นจะรวม 学校 เป็น Text Span แล้ว ระบบก็ยังห้ามสรุปว่าเป็น Lexical Occurrence โดยอัตโนมัติ

ต้องมีการกระทำใน Construction แยกต่างหากเพื่อระบุว่า Character Occurrences ชุดใดเป็น:
- Lexical Occurrence
- Particle Occurrence
- Punctuation

การระบุบทบาทนี้เป็นการสร้างโครงสร้างสำหรับประโยค ไม่ใช่การรับรองว่าคำหรือคำช่วยนั้นถูกต้องทางภาษา

## 3. ข้อมูลที่ Adapter ต้องรับ

Adapter ในอนาคตจะรับข้อมูลอย่างน้อยสามส่วน:

1. Composition Output v1.0 ซึ่งมี Character Occurrences, Text Spans, raw_text, punctuation และ provenance
2. Construction Mapping Draft ซึ่งผู้เล่นระบุช่วง Character Occurrences ที่จะใช้เป็น lexical หรือ particle พร้อม slot และ host
3. Scenario / Encounter / Scope Binding ที่ผ่านการจับภาพข้อมูลและตรวจสอบ identity แล้ว

จากนั้นจึงตรวจความถูกต้องเชิงโครงสร้างและสร้างผลลัพธ์ที่สามารถ map ไปยัง S5.0 ได้

## 4. Lexical Occurrence

ข้อมูลที่เสนอ:
- lexical_occurrence_id
- character_occurrence_ids ตามลำดับ
- surface ที่ได้จากการต่อข้อความต้นฉบับ
- lexical_key ซึ่งในสัญญา S5 ปัจจุบันใช้ exact surface text
- source_text_span_id เป็นข้อมูล provenance แบบ optional

ข้อกำหนด:
- ต้องอ้างถึง Character Occurrences ที่มีจริง
- ต้องเป็นช่วงต่อเนื่องและเรียงตาม Composition
- ห้ามมี punctuation หรือ Character Occurrence ที่ถูกกำหนดเป็น Particle อยู่ในช่วงเดียวกัน
- ไม่ใช้ Dictionary หรือ GiNZA มายืนยันการแบ่งคำ
- ห้ามสร้าง lemma หรือ normalized key เอง

## 5. Particle Occurrence และ Host

ผู้เล่นต้องกำหนดอย่างชัดเจนว่า Character Occurrences ชุดใดเป็น Particle และต้องระบุ:
- particle_occurrence_id
- character_occurrence_ids
- slot_id ที่มีอยู่จริงและได้รับอนุญาต
- host_lexical_occurrence_id

ระบบห้ามหา Host จากข้อความที่อยู่ใกล้ที่สุด การเทียบ surface หรือ token_id

Host ต้องเป็น Lexical Occurrence ที่มี ID ชัดเจน และ Particle หนึ่งชุดต้องไม่ถูกนำไปใช้ซ้ำกับ Host หรือ Slot อื่นโดยอัตโนมัติ

## 6. Punctuation

เครื่องหมายวรรคตอนยังเป็น Character Occurrence ประเภทแยก

เมื่อต้องแปลงเป็น S5 PunctuationMark:
- รักษา punctuation ID และเครื่องหมายเดิม
- boundary_index นับจำนวน Lexical/Particle Construction Occurrences ที่อยู่ก่อนหน้า
- ordinal รักษาลำดับเครื่องหมายหลายตัวที่อยู่ตำแหน่งเดียวกัน
- ห้ามแทรก ย้าย หรือเดาเครื่องหมายวรรคตอน

## 7. การจัดการ Draft ที่ยังไม่สมบูรณ์

ต้องแยกสามกรณี:

- **Valid Complete Mapping:** ตัวอักษรที่นำมาสร้างประโยคถูกกำหนดเป็น Lexical หรือ Particle ครบและไม่มี reference ผิด
- **Incomplete Mapping:** ยังมีตัวอักษรที่ผู้เล่นเลือกมาแต่ยังไม่ได้กำหนดบทบาท ให้คง Draft ไว้แก้ไข และยังไม่เรียก S5.3
- **Invalid Mapping:** มี ID หาย ซ้ำ ซ้อนทับ ไม่ต่อเนื่อง หรือ Host กำกวม ให้รายงาน structural issue และไม่เรียก S5.3

Incomplete ไม่ได้แปลว่าภาษาผิด และ Decoy/Alternative ก็ไม่ใช่ผลประเมินภาษา

## 8. ข้อควรระวังเรื่อง TileMode

ต้องแยกสามแกน:
- Word-first / Sentence-first = วิธีประกอบข้อความ
- Challenge / Guided = รูปแบบการฝึก
- S5 TileMode SEPARATE / ATTACHED = วิธีแทนความสัมพันธ์ระหว่าง Lexical กับ Particle ในข้อมูลที่ส่งประเมิน

ห้ามใช้ Word-first หรือ Sentence-first ไปกำหนด TileMode โดยตรง

ในแบบจำลองที่เสนอ Particle จะถูกแสดงเป็น Construction Occurrence แยกจาก Lexical จึงมีแนวโน้มใช้ SEPARATE แต่ต้องยืนยันก่อนเขียน Runtime

## 9. จุดที่ต้องตัดสินใจก่อน CT-4 Implementation

1. Character particle-slot จะมาจาก Scenario/Encounter หรือแหล่งข้อมูลใด โดยไม่เปลี่ยน Scenario Schema v1
2. ยืนยันการ map เป็น S5 TileMode SEPARATE หรือ ATTACHED
3. ผู้เล่นจะระบุช่วงตัวอักษรให้เป็น Lexical/Particle อย่างไร โดยเฉพาะ Text Span ที่อาจครอบหลายหน่วยภาษา
4. หากมีตัวอักษรที่ยังไม่ถูกกำหนดบทบาท จะ Block Submit หรืออนุญาตบางส่วน ค่าเริ่มต้นที่ปลอดภัยคือ Block การส่งเข้า S5.3 จน mapping ครบ
5. เครื่องหมายวรรคตอนภายในกลุ่ม Lexical/Particle จะไม่รองรับในระยะแรก
6. การใช้ Particle ซ้ำและ Slot ซ้ำต้องยึด uniqueness ของ S5.0 และมี occurrence ID แยกกัน

## 10. ขอบเขตที่ยังไม่เปลี่ยน

CT-4 เอกสารนี้ไม่แก้ GameSession, SelectedTile, ConstructionState, SentenceReconstructor, ParticleComposer, Scenario Schema v1, Sentence Engine, SentenceData, C1/S5 contracts, Dictionary Engine, app.py หรือ gameplay_test_app.py

ยังไม่มีการเชื่อม Character Composition กับ Evaluation และไม่มีการเรียก S5.3 จากการแก้ไข Draft

## 11. สถานะทดสอบ CT-3

CT-3 ผ่าน CI บน code commit 43c2cf1ce6a8b0fb5f59262d6a39fccd705fb5a9:
- Character Token Foundation: 41 tests ผ่านบน CPython 3.14.10
- Gameplay Test Lab: 21 tests ผ่านบน Python 3.14.6
- Full Repository: 392 tests ผ่านบน Python 3.12 พร้อมตรวจ dependency และโหลด ja_ginza 5.3.0 จริงสำเร็จ

CT-4 ยังเป็น Design Review และต้องปิดประเด็น 6 ข้อก่อนเริ่ม Adapter Runtime


### เพิ่มเติมที่ต้องรักษา: Composition Order ≠ Construction Order

ต้องรักษาหลักการ Acquisition Order, Composition Order และ Construction Order เป็นคนละลำดับ

- Composition Order คือ ลำดับ Character Occurrences ใน Workspace ต้นฉบับ
- Construction Order คือ ลำดับ Lexical / Particle Occurrences ที่ผู้เล่นจัดเพื่อสร้างประโยค
- Adapter ห้ามแก้ Composition ต้นฉบับเพื่อให้ตรงกับ Construction
- ต้องเก็บทั้งสองลำดับใน provenance
- S5 surface_text ต้องสร้างจาก Construction Order ที่ผู้เล่นกำหนดอย่างชัดเจน ส่วน CompositionOutput.raw_text ต้องเก็บข้อความต้นฉบับของ Composition ไว้ตามเดิม

ดังนั้นการเรียง Construction ใหม่อาจทำให้ constructed surface ต่างจาก raw Composition text ได้ แต่ต้องเป็นการกระทำของผู้เล่นและตรวจสอบย้อนหลังได้ ไม่ใช่การแก้ข้อความอัตโนมัติของระบบ


---

# ภาคผนวก CT-4 — การเพิ่ม Character-to-Construction Adapter (2026-12-02)

**สถานะ:** เพิ่ม Core Adapter แบบแยกแพ็กเกจแล้ว ยังไม่เชื่อม UI, GameSession หรือ S5.3

## 1. เหตุผลและขอบเขต

CT-4 เพิ่มตัวเชื่อมจาก Character Composition ไปยังโครงสร้าง Construction โดยไม่แก้ระบบ GameSession / SelectedTile / SentenceReconstructor เดิม และไม่เปลี่ยน Scenario Schema v1 หรือ C1/S5 contracts

Adapter รับ:
1. CompositionOutput v1.0
2. CharacterConstructionDraft ที่ผู้เล่นกำหนดกลุ่มตัวอักษรและ Construction Order เอง
3. CharacterConstructionProfile ซึ่งเป็น sidecar แยกจาก Scenario Schema v1
4. Character Definitions และ Source Records สำหรับตรวจสอบ Identity

ผลลัพธ์เป็น S5.0 construction components ได้แก่ TokenOccurrence, ParticleHostAssignment, PunctuationMark และ TileMode แต่ยังไม่สร้าง SubmissionSnapshot เต็มรูปแบบและไม่เรียก S5.3

## 2. ค่าเริ่มต้นที่กำหนดสำหรับ CT-4 v1

1. **Particle Slot Source:** ใช้ CharacterConstructionProfile แบบ versioned sidecar มี scenario_id, profile_version, slot_id, allowed_surfaces และ required โดยไม่แก้ Scenario Schema v1
2. **TileMode:** ใช้ SEPARATE เท่านั้นใน CT-4 v1 เพราะ Lexical และ Particle Construction Occurrences ถูกแทนแยกกัน ไม่เกี่ยวกับ Word-first/Sentence-first หรือ Challenge/Guided
3. **การกำหนดบทบาท:** ต้องมี LexicalOccurrenceDraft หรือ ParticleOccurrenceDraft อย่างชัดเจน Text Span เป็น provenance ได้ แต่ไม่กำหนดบทบาทภาษาให้อัตโนมัติ
4. **Incomplete Mapping:** หากมี Character Occurrence ที่ไม่ถูกจัดกลุ่ม หรือ Construction Order ยังขาดรายการ ระบบคืน INCOMPLETE และไม่มี output จึงส่งไป S5.3 ไม่ได้ ผู้เล่นแก้ Draft ต่อได้
5. **Required Slot ที่ยังขาด:** ไม่ทำให้ mapping เสียโครงสร้าง แต่ส่งรายชื่อ missing_required_slot_ids เพื่อให้ขั้นต่อไปประเมินเป็น PARTIAL
6. **Punctuation:** ต้องเป็น Occurrence แยกและอยู่ใน Construction Order ห้ามฝังไว้ในกลุ่ม Lexical/Particle
7. **Particle ซ้ำ:** ทุก Particle ต้องมี occurrence ID และ slot ID เฉพาะตัว พื้นผิวซ้ำได้เมื่อเป็นคนละ slot/occurrence ที่อนุมัติแล้ว

## 3. ลำดับสามชนิดต้องแยกกัน

- Acquisition Order = ลำดับที่ผู้เล่นเก็บตัวอักษร
- Composition Order = ลำดับ Character Occurrences ใน Workspace
- Construction Order = ลำดับ Lexical / Particle Occurrences ที่ผู้เล่นจัดเพื่อสร้างประโยค

Adapter เก็บ source_raw_text จาก Composition เดิมไว้ และสร้าง constructed_surface_text จาก Construction Order โดยตรง หากสองข้อความต่างกันต้องเป็นผลจากการจัดลำดับของผู้เล่นและตรวจสอบย้อนหลังได้ ห้ามระบบแก้ข้อความเดิมเอง

## 4. ไฟล์ที่เพิ่ม

| Path | หน้าที่ |
|---|---|
| src/game/character_construction/models.py | Data Models และ Output Contract |
| src/game/character_construction/adapter.py | ตรวจและแปลง Character Composition ไปเป็น S5.0 Components |
| src/game/character_construction/__init__.py | Public API |
| tests/test_character_construction_adapter.py | การทดสอบ Adapter |

## 5. การทำงานของ Adapter

- ตรวจ Composition ID, revision และ Scenario ID ให้ตรงกับ Draft/Profile
- ตรวจ Character Definition และ Source Record ทุก Occurrence
- ตรวจช่วงตัวอักษรให้ต่อเนื่อง ไม่ซ้ำ ไม่ทับซ้อน
- ไม่อนุมานว่า Hiragana เป็นคำช่วย
- ต้องระบุ Lexical/Particle role อย่างชัดเจน
- Particle ต้องมี slot ที่อนุญาตและ host ที่เป็น Lexical Occurrence จริง
- สร้าง S5 occurrence sequence ตาม Construction Order
- สร้าง punctuation boundary_index โดยนับจำนวน Lexical/Particle occurrences ก่อนหน้า
- เก็บ Character Instance/Definition/Source Record IDs และ Source Type ไว้ใน provenance
- แยก missing required slots ออกจาก structural validity

## 6. สถานะทดสอบ

- Character Token Foundation CI run 46780622243: 59 tests ผ่านบน CPython 3.14.10 รวม CT-4 adapter tests 18 กรณี
- Gameplay Test Lab CI run 46780622175: 21 tests ผ่านบน Python 3.14.6
- Full Repository Test Suite run 46780622198 ผ่าน 410 tests บน Python 3.12 พร้อมตรวจ dependency consistency และโหลด ja_ginza 5.3.0 จริงสำเร็จ
- ไม่มีการอ้างว่ารัน Python ในเครื่องแล้ว

## 7. สิ่งที่ยังไม่ทำ

- ยังไม่สร้าง SubmissionSnapshot เต็มรูปแบบ
- ยังไม่ทำ Scope Binding / Registry integration
- ยังไม่มี Workspace UI สำหรับสร้าง mapping draft
- ยังไม่เชื่อม GameSession หรือเปลี่ยน SentenceReconstructor
- ยังไม่เปลี่ยน Scenario Schema v1 หรือ C1/S5
- ยังไม่เรียก S5.3 จาก Character Composition

เอกสารภาษาอังกฤษฉบับเต็ม: docs/character-token-ct4-construction-adapter-design.md


## ภาคผนวกผล CI ล่าสุดของ PR #30 (2026-12-02)

PR head ที่ตรวจสอบคือ 1ac4763f47815a5a6ef28b3a5818cf68a3790a84:
- Character Token Foundation run 46780930490: ผ่าน 59 tests
- Gameplay Test Lab run 46780930584: ผ่าน 21 tests
- Full Repository Test Suite run 46780930573: ผ่าน 410 tests และโหลด ja_ginza 5.3.0 สำเร็จ

ทั้งสาม workflow ผ่านทั้งหมด โค้ด Implementation ไม่มีการเปลี่ยนหลัง commit 2c3fd2274a7a156e65d74b71af40a0cfb8a4dd34 หลังจากนั้นเป็นการอัปเดตเอกสารและ PR metadata เท่านั้น


## บันทึกความคืบหน้า CT-4: Character Construction Profile Repository (2026-12-02)

### สิ่งที่เพิ่ม

เพิ่มระบบอ่าน Character Construction Profile แบบ JSON sidecar แยกจาก Scenario Schema v1 เพื่อให้แต่ละ Scenario มีชุด Particle Slots และเวอร์ชันของตนเอง โดยไม่แก้โครงสร้าง Scenario เดิม

ไฟล์ที่เปลี่ยน:
- `src/game/character_construction/profile_repository.py` — เพิ่ม Repository สำหรับโหลดและตรวจสอบ Profile
- `src/game/character_construction/__init__.py` — เพิ่ม public exports
- `tests/test_character_construction_profile_repository.py` — เพิ่มชุดทดสอบ Repository
- `data/character_construction_profiles/profiles.json` — เพิ่ม catalog schema v1 ที่ยังว่างโดยตั้งใจ

### กติกาที่ Repository บังคับใช้

1. ต้องระบุ `scenario_id` และ `profile_version` ตรงกันแบบ exact match
2. ห้าม fallback ไปใช้เวอร์ชันอื่นหรือ Scenario อื่นเมื่อหาไม่พบ
3. ปฏิเสธ profile identity ซ้ำ และ slot ID ซ้ำ
4. ปฏิเสธ field ที่ไม่อยู่ใน schema เพื่อป้องกันการแอบใส่ Context/Intent scope metadata ลงผิดขอบเขต
5. ไม่ตีความว่ารายการเวอร์ชันท้ายสุดคือเวอร์ชันล่าสุด
6. catalog ว่างได้ และไม่ได้หมายความว่ามี Character Profile สำหรับ Scenario ใดแล้ว

### สิ่งที่ยังไม่ทำ

- ยังไม่ได้สร้าง Profile จริงให้ Scenario ใด เพราะต้องใช้ข้อมูลที่ผ่านการทบทวน ไม่เดาจาก Scenario Schema v1
- ยังไม่ได้ทำ C2.4 Scope Registry binding หรือสร้าง S5 SubmissionSnapshot
- ยังไม่ได้ทำ Workspace UI
- ไม่ได้เชื่อม Character Composition เข้ากับ GameSession หรือเส้นทาง Submit เดิม

### ขอบเขตที่ตรวจรักษา

ไม่แก้ Scenario Schema v1, Scenario JSON เดิม, Sentence Engine, SentenceData, GameSession, SentenceReconstructor, C1/S5 contracts, evaluation runtime, `gameplay_test_app.py`, `app.py`, deployment configuration หรือ PR base

### การทดสอบ

เพิ่มกรณีทดสอบ exact lookup, no fallback, duplicate profile/slot, strict schema fields, invalid particle surface และ empty catalog ผล CI จะบันทึกเมื่อ workflow ของ commit ล่าสุดเสร็จสมบูรณ์เท่านั้น

### งานที่เหลือ

1. กำหนด Profile ที่ผ่านการทบทวนสำหรับ Scenario จริง
2. ทำ canonical Scenario capture และ Scope Registry binding ตาม C2.4
3. สร้าง S5 Snapshot หลัง resolve scope ได้เท่านั้น
4. ทำ Workspace สำหรับผู้เล่น
5. กำหนด Challenge/Guided behavior และการปกปิด hidden goal
6. แยกการอนุมัติการเชื่อมกับ GameSession / Submit เดิมออกจากงาน CT-4


## บันทึกความคืบหน้า CT-4: Context / Intent Scope Resolver (2026-12-02)

### สิ่งที่เพิ่ม

เพิ่ม resolver สำหรับตรวจสอบ Scope Registry record กับข้อมูล context และ communicative_intent ที่ถูก capture มาแล้ว โดยยึดกติกา C2.4

ไฟล์ที่เปลี่ยน:
- `src/game/character_construction/scope_binding.py` — เพิ่ม canonical digest, qualified profile version, immutable scope records และ resolver
- `src/game/character_construction/__init__.py` — เพิ่ม public exports
- `tests/test_character_scope_binding.py` — เพิ่มชุดทดสอบ scope binding

### หลักการสำคัญ

- คำนวณ Context digest และ Intent digest แยกกัน
- ใช้ canonical JSON แบบ UTF-8, sort object keys, compact separators, ensure_ascii=False, allow_nan=False
- รักษาลำดับ Array และ Unicode code points ตามต้นฉบับ ห้าม normalize ข้อความ
- หาก Context digest ไม่ตรง ให้ยกเลิกเฉพาะ Context binding แต่ยังคง Intent binding ได้เมื่อ digest ของ Intent ตรง
- หาก Intent digest ไม่ตรง ให้ยกเลิกเฉพาะ Intent binding
- หากไม่มี registry หรือ Scenario ID ไม่ตรง ให้ทั้งสอง scope เป็น NOT_DEFINED
- สร้าง qualified profile version ตาม C2.4 โดยผูก registry schema version กับ raw profile version ผ่าน SHA-256
- COMPLETE ต้องมี profile ID และ raw profile version ที่ระบุชัดเจน

### ขอบเขตที่ยังไม่ทำ

Resolver นี้ยังไม่ใช่ Scope Registry Repository และยังไม่สร้าง S5 SubmissionSnapshot ไม่เรียก S5.3 และไม่โหลด Evidence ใด ๆ การส่งข้อมูลที่ยังไม่มี Scope Registry จะได้ NOT_DEFINED ไม่ใช่การเดาค่า ไม่ใช่ structural invalid และไม่ใช่การยืนยันว่าภาษา Japanese ถูกต้อง

### งานต่อไป

1. ทำ Registry Repository สำหรับอ่าน Scope Registry sidecar แบบ strict และ exact lookup
2. สร้าง Snapshot Assembly Adapter จาก READY CharacterConstructionOutput และ ResolvedScopeBinding
3. แยกกรณี structurally valid แต่ requirement ยัง PARTIAL ออกจาก READY/COMPLETE
4. ทำ immutable Submit-time capture และ trace envelope
5. ค่อยออกแบบ Workspace UI และ Challenge/Guided integration โดยไม่เปลี่ยน GameSession/C1 Submit เดิม


## บันทึกความคืบหน้า CT-4: Scope Registry Repository และ S5 Snapshot Assembly (2026-12-02)

### 1. Scope Registry Repository

เพิ่ม Repository สำหรับอ่านข้อมูล Context/Intent Scope Registry แบบ JSON แยกจาก Scenario Schema v1

ไฟล์ที่เพิ่ม:
- `src/game/character_construction/scope_registry_repository.py`
- `data/evaluation_scope_registry/registry.json`
- `tests/test_character_scope_registry_repository.py`

กติกา:
- schema version ของ Registry แยกจาก Scenario Schema v1
- Scenario หนึ่งรายการมี active registry record ได้ไม่เกินหนึ่งรายการใน catalog นี้
- record ID และ Scenario ID ซ้ำไม่ได้
- ปฏิเสธ field ที่ไม่รู้จัก
- COMPLETE ต้องมี profile ID และ raw profile version
- ไม่มี record ให้คืน None ห้าม fallback
- catalog เริ่มต้นว่างโดยตั้งใจ เพราะยังไม่มีข้อมูล Context/Intent จริงที่ผ่านการตรวจสอบ

### 2. Snapshot Assembly Adapter

เพิ่ม `src/game/character_construction/snapshot_adapter.py` และ `tests/test_character_submission_snapshot_adapter.py`

Adapter นี้รับ CharacterConstructionResult และ ResolvedScopeBinding แล้วสร้าง immutable S5.0 SubmissionSnapshot พร้อม trace แยกต่างหาก

- Character mapping ที่ INCOMPLETE จะได้ NOT_READY และไม่มี Snapshot
- READY ที่ครบ required slots จะได้ ConstructionAssessment COMPLETE / VALID
- READY ที่ยังขาด required particle slots จะได้ PARTIAL / NOT_EVALUATED และห้ามส่งเข้า S5.3
- Scope ที่ไม่มี registry หรือ digest ไม่ตรงจะไม่ถูกเดา แต่แสดงเป็น NOT_DEFINED ตามขอบเขตที่เกี่ยวข้อง
- surface_text มาจาก Construction Order ที่ผู้เล่นกำหนด ไม่ใช่ source Composition raw text
- TileMode เป็น SEPARATE ตาม CT-4 v1
- trace เก็บ source raw text, Composition Order, Construction Order, Character provenance, raw profile versions, registry metadata, scope digests และ snapshot digest
- Adapter ไม่เรียก S5.3, C1, Evidence provider หรือ UI

### 3. ไฟล์ที่เปลี่ยน

| Path | Operation |
|---|---|
| `src/game/character_construction/scope_registry_repository.py` | Add |
| `data/evaluation_scope_registry/registry.json` | Add |
| `tests/test_character_scope_registry_repository.py` | Add |
| `src/game/character_construction/snapshot_adapter.py` | Add |
| `tests/test_character_submission_snapshot_adapter.py` | Add |
| `src/game/character_construction/__init__.py` | Modify |

### 4. ผลทดสอบ

Character Token Foundation CI บน commit `808f1b8a815fc338ae3df8a4fe57b40210ba81d8` ผ่าน 99 tests และ Gameplay Test Lab CI ผ่านแล้ว ส่วน Full Repository Test Suite ต้องตรวจผลสุดท้ายของ PR head ล่าสุดก่อนสรุปว่าผ่าน

### 5. ขอบเขตที่ยังไม่เปลี่ยน

ไม่แก้ Scenario Schema v1, Scenario JSON เดิม, Sentence Engine, SentenceData, GameSession, SentenceReconstructor, C1 public contract, S5 implementation, Submit path เดิม, gameplay_test_app.py, app.py หรือ deployment config

### 6. Remaining Work

1. สร้าง CharacterConstructionProfile และ Scope Registry records จริงสำหรับ Scenario ที่ผ่านการทบทวนแล้ว
2. กำหนด immutable Submit-time capture และ revision lifecycle
3. ทำ Workspace UI ให้ผู้เล่นเลือกตัวอักษร จัดกลุ่ม กำหนด particle role/host จัด Construction Order และ Submit เอง
4. กำหนดการแสดงผล Challenge/Guided และการป้องกัน hidden intent leakage
5. พิจารณา S5.3 integration เป็นการอนุมัติแยก ห้ามเปลี่ยน GameSession/C1 Submit path เดิมโดยปริยาย
