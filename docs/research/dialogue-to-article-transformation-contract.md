# ECP-MC-2C — Dialogue-to-Article Transformation Contract

**สถานะ:** APPROVED WITH CONDITIONS — design baseline only; implementation not authorized  
**Workstream:** ECP Multi-Sentence Composition
**Project Owner decision:** APPROVED WITH CONDITIONS — 2026-12-02  
**Branch:** `study/japanese-example-corpus-pipeline`  
**ขอบเขต:** การเปลี่ยนข้อมูลจากหลาย Sentence/Turn/Dialogue ให้เป็น Paragraph, Section และ Short Article  
**ความสัมพันธ์:** ใช้ Context semantics จาก ECP-MC-2A และ Exchange semantics จาก ECP-MC-2B; เป็นสัญญาสำหรับการจัดการ Article ภายในระบบและ interoperability ระหว่าง Engine/Adapter เท่านั้น ไม่ใช่ end-user content delivery, publication หรือ content approval

## อ่านสั้น ๆ ก่อน: ผลลัพธ์ที่ต้องทำให้ได้ (Expected Outcome)

**เราต้องการอะไร?** นำบทสนทนาที่เลือกไว้มาเรียบเรียงเป็น Paragraph, Section และ Short Article ภายในระบบ

**เมื่อทำสำเร็จ ต้องได้อะไร?**
- ได้ Paragraph, Section หรือ Short Article ตามที่กำหนดไว้
- ทุกข้อความที่บอกข้อเท็จจริงตรวจกลับไปยังบทสนทนาและหลักฐานต้นทางได้
- ไม่แต่งข้อมูลเพิ่ม ไม่ทำให้ข้อเสนอเหมือนเป็นเรื่องที่ตกลงแล้ว และไม่รวมเหตุการณ์คนละเรื่องเข้าด้วยกันเอง
- ถ้าข้อมูลต้นทางเปลี่ยน ต้องรู้ว่าส่วนไหนของบทความได้รับผลกระทบ

**จะตรวจอย่างไร?** ทดลองใช้ข้อมูลต้นทางจริง แล้วตรวจผลลัพธ์และเส้นทางย้อนกลับไปยังหลักฐาน ไม่ใช่ตรวจแค่ว่าโปรแกรมทำงานจบ

> วิธีทำปรับได้ แต่ผลลัพธ์ข้างต้นต้องได้ครบ

---

## ตัวอย่างความสามารถและผลลัพธ์ของ Article Transformation

เครื่องมือนี้มีเป้าหมายรับ Dialogue/Turn/Context ที่เลือกไว้ แล้วเรียบเรียงเป็น Paragraph, Section หรือ Short Article โดยรักษาหลักฐานและความสัมพันธ์กับข้อมูลต้นทาง

**ตัวอย่างผลลัพธ์ที่คาดหวัง:** หากบทสนทนาระบุว่า A ชวน B ไปห้องสมุดวันพรุ่งนี้, B ตอบรับ และมีการเสนอเวลา 10:00 ที่ยังไม่ยืนยัน Paragraph ต้องเล่าได้เพียงเท่าที่หลักฐานรองรับ ไม่เขียนว่าเวลา 10:00 ได้รับการตกลงแล้ว ทุก Claim ต้องย้อนกลับไปยัง Turn/Segment ที่รองรับได้

**การเชื่อมต่อ:** รับข้อมูลจาก 3B Dialogue/Context Core; ใช้ 3D Canonical Exchange Contract สำหรับการแลกเปลี่ยน Article entities เมื่อมี Adapter รองรับ; ส่งผลไปยัง Document/Article Engine ภายในได้ในอนาคตเมื่อได้รับอนุมัติ

**สถานะจริง:** เอกสารนี้ยังคงเป็น Contract/Design Target และ normative semantics ของ 3E; implementation จริงถูกดำเนินการแยกภายใต้ ECP-MC-3E Authorization Package ที่ได้รับอนุมัติแล้ว โดยมี Sentence, Paragraph, Section และ Short Article composers ที่ผ่าน CI สำหรับ Research-only fixture แล้ว ตัวอย่างข้อความข้างต้นยังเป็นตัวอย่างอธิบาย ไม่ใช่ output ที่คัดลอกมาจากการรันโปรแกรม

**Short Article length policy decision and implementation (2026-12-03):** Project Owner approved a maximum of 400 Unicode extended grapheme clusters for the complete plain-text Short Article body. The versioned policy is `docs/research/short-article-length-policy-v1.0.md`. The 3E Short Article Composer now enforces this limit with the pinned Unicode EGC segmenter; CI verified 400 → PASS, 401 → `LENGTH_LIMIT_EXCEEDED` with the original candidate preserved. Dependency-based stale propagation and full end-to-end acceptance remain pending.


## 1. วัตถุประสงค์

กำหนดวิธีเปลี่ยนบทสนทนาหลายชุดให้เป็นเนื้อหาเชิงบรรยายที่อ่านต่อเนื่องได้ ตั้งแต่ประโยค → กลุ่มประโยค → บทสนทนา → Dialogue Thread → Paragraph → Section → Short Article โดย:

- รักษาความหมายและข้อเท็จจริงที่แหล่งข้อมูลรองรับ
- ไม่ต่อ raw transcript เป็นบทความโดยตรง
- ไม่สร้างข้อเท็จจริงใหม่แล้วอ้างว่าเป็นสิ่งที่ผู้พูดกล่าวไว้
- แยกข้อมูลที่มีหลักฐานตรง การสรุปความ และการอนุมาน
- ย้อนกลับจาก Article Sentence/Claim ไปยัง Turn/Utterance Segment ต้นทางได้
- เมื่อข้อมูลต้นทางเปลี่ยน สามารถระบุส่วนของบทความที่ต้อง review ใหม่ได้
- ส่งออก/นำเข้าบทความพร้อม provenance ผ่าน Canonical Exchange Contract

## 2. ขอบเขตของแหล่งข้อมูล

### 2.1 Source selection

Article project ต้องประกาศ source scope อย่างชัดเจน เช่น:
- Turn IDs ที่เลือก
- Dialogue IDs และ revision ที่เลือก
- Dialogue Thread revision
- Sentence Group หรือ curated source records
- Context Bridge ที่อนุญาตให้ใช้ข้อมูลข้าม Dialogue

การเลือก Dialogue หลายชุดมาอยู่ในบทความเดียวกันไม่ได้แปลว่า Dialogue เหล่านั้นเป็นเหตุการณ์ต่อเนื่องกัน หากไม่มีหลักฐานหรือ Bridge ห้ามเขียนให้ผู้อ่านเข้าใจว่าเป็นเหตุการณ์เดียวกัน

### 2.2 Source eligibility

ก่อนใช้ source:
- ตรวจ source origin/provenance, creator/agent และ review status ตามข้อมูลที่มี
- สำหรับ fixture ที่ AI-generated และ Project Owner กำหนด `RESEARCH_ONLY` อย่างชัดเจน ให้ถือว่าเพียงพอสำหรับ internal research/transformation test โดยไม่ต้องบล็อกงานเพราะ original references ที่หาไม่พบ; ต้องคงการเปิดเผยว่า references unavailable/unverified
- สำหรับ external corpus หรือการใช้นอก Research-only scope ให้ตรวจ usage/license/contract ตาม ECP-1 และเงื่อนไขของเจ้าของแหล่งข้อมูล
- ตรวจ revision ที่เลือก
- ตรวจว่า content เป็น transcript, draft, reviewed หรือ approved
- แยก source review status ออกจาก article/linguistic approval; Research-only source ห้ามถูกยกระดับเป็น approved evidence หรือ player-facing content โดยอัตโนมัติ

ข้อมูล draft อาจใช้ใน research-only transformation test ได้ แต่ Article ที่สร้างจาก draft ต้องคงสถานะ draft และห้ามปล่อยเป็น approved/player-facing content

### 2.3 No raw concatenation

ห้าม:
- นำ Turn ทั้งหมดมาต่อกันแล้วเรียกว่า Article
- ลบ speaker/turn boundaries โดยไม่ผ่าน editorial transformation
- สรุปข้อเสนอให้กลายเป็นข้อเท็จจริงที่ยืนยันแล้ว
- รวมคน เวลา สถานที่ หรือเหตุการณ์จากคนละ Dialogue โดยไม่มีหลักฐานความสัมพันธ์
- เติมเหตุผล แรงจูงใจ หรือผลลัพธ์ที่ไม่มีใน source โดยไม่ติดป้าย inference

## 3. Editorial Brief

ก่อนสร้างบทความ ต้องมี Editorial Brief ระบุ:

| Field | ความหมาย |
|---|---|
| `brief_id` | Stable ID |
| `topic` | หัวข้อบทความ |
| `purpose` | จุดประสงค์ เช่น เล่าเหตุการณ์ อธิบายแผน สรุปการแลกเปลี่ยน |
| `target_audience` | ผู้อ่านเป้าหมาย |
| `target_language` | ภาษาที่ต้องการ |
| `register_tone` | ระดับภาษา/น้ำเสียง |
| `target_length` | ความยาวเป้าหมายหรือช่วงโดยประมาณ |

สำหรับ Short Article ที่อยู่ใน ECP-MC-3E ให้ใช้เพดานสูงสุด 400 Unicode extended grapheme clusters ตาม Policy ID `ECP-MC-SHORT-ARTICLE-LENGTH` version `1.0` ใน `docs/research/short-article-length-policy-v1.0.md`. นับ plain-text article body รวมอักษร เครื่องหมายวรรคตอน ช่องว่าง และ line breaks; ไม่รวม Markdown/UI decoration หรือ metadata. 400 ผ่าน; 401 ไม่ผ่าน. การกำหนดนี้เป็น owner-approved policy decision; runtime enforcement ยังไม่ implemented.
| `language_level` | ระดับภาษา เช่น beginner/N5-compatible เมื่อจำเป็น |
| `source_scope` | รายการ source entity/revision ที่อนุญาต |
| `inference_policy` | อนุญาต inference แบบใดและต้องติดป้ายอย่างไร |
| `quotation_policy` | อนุญาตคำพูดตรงหรือไม่ และมีข้อจำกัดอย่างไร |
| `review_requirements` | ผู้ตรวจ/มิติที่ต้องตรวจ |

หากไม่มี Brief ที่ชัดเจน ระบบอาจสร้าง outline candidate ได้ แต่ไม่ควรสร้างบทความ final ที่อ้างว่าตรงตามวัตถุประสงค์ใดโดยพลการ

## 4. Editorial Data Model

### 4.1 Evidence Record

Evidence Record เป็นข้อมูลต้นทางที่รองรับ claim หนึ่งหรือหลาย claim

ขั้นต่ำ:
- evidence_id
- source_entity_id และ source_revision
- source_dialogue_id / turn_id / utterance_segment_id (ตามที่มี)
- source_context_item_ids และ source_context_event_ids เมื่อ Claim อาศัย Dialogue State
- source_context_snapshot_id / source_context_revision เมื่อ Claim อาศัย Context Snapshot
- source_context_bridge_id / source_bridge_revision เมื่อ Claim ใช้ข้อมูลข้าม Dialogue
- participant_knowledge_refs เมื่อ Claim ขึ้นกับว่า Participant ใดรู้/ได้รับแจ้งข้อมูล
- exact source span หรือ source locator
- source text reference
- speaker / timestamp (ถ้ามี)
- source review status
- provenance/license reference

Evidence ที่อ้างข้อความต้อง trace ไปยัง source span และ content revision; Evidence ที่อ้างสถานะเหตุการณ์/ความต่อเนื่องต้อง trace ไปยัง MC-2A Context Item/Event/Snapshot และ Bridge revision ที่เกี่ยวข้องด้วย ห้ามใช้เพียง Transcript text แทนหลักฐานว่า proposal ถูก accepted/confirmed หรือ Participant คนใดรับรู้ข้อมูล

ห้ามคัดลอก source text มาโดยสูญเสีย source locator หรือ revision

### 4.2 Claim Record

Claim คือข้อความย่อยที่บทความต้องการกล่าวอ้าง

ขั้นต่ำ:
- claim_id
- claim_text หรือ normalized proposition
- claim_type
- evidence_refs
- support_relation
- certainty/qualification
- editorial_status
- reviewer/provenance
- derived_from_revision
- dependency_refs: source entity/revision, Context Item/Event/Snapshot, Context Bridge และ Knowledge references ที่ใช้จริง

Claim types:
- `DIRECT`: มีข้อความต้นทางระบุโดยตรง
- `PARAPHRASE`: เรียบเรียงใหม่แต่คง proposition เดิม
- `SYNTHESIS`: สังเคราะห์จากหลาย Evidence Records ที่สนับสนุนร่วมกัน
- `INFERENCE`: อนุมานจากหลักฐาน; ต้องแสดงสถานะและขอบเขต
- `EDITORIAL_CONNECTIVE`: ข้อความเชื่อมโครงสร้างที่ไม่เพิ่มข้อเท็จจริงใหม่

Editorial status:
- `SUPPORTED`
- `QUALIFIED`
- `INFERRED`
- `CONTESTED`
- `UNSUPPORTED`
- `WITHDRAWN`
- `NEEDS_REVIEW`

สถานะเหล่านี้ไม่ใช่ Grammar/Naturalness/Context/Meaning และไม่ใช่สถานะ approval ของ source

### 4.3 Article Structure

โครงสร้างเชิงแนวคิด:

`Article → Section → Paragraph → Article Sentence → Claim → Evidence → Source Turn/Utterance`

หนึ่ง Article Sentence อาจมีหลาย Claims และหนึ่ง Claim อาจอาศัย Evidence หลายชิ้น

แต่ละ node ต้องมี:
- stable ID
- revision
- parent/ordering relation
- source mapping
- editorial status
- provenance

### 4.4 Transformation Record

ทุก transformation ต้องบันทึก:
- transformation_id
- input source IDs/revisions
- editorial brief ID/revision
- transformation type (extract, paraphrase, synthesize, reorder, summarize, translate, etc.)
- output entity IDs
- transformation policy/version
- human/editor/agent identity ตามที่มี
- review status
- warnings, assumptions, inference references

การแปลเป็น transformation ที่ต้องเก็บ source mapping และไม่ควรถูกถือเป็นข้อความต้นฉบับ

## 5. Evidence Ledger และ Claim Traceability

ก่อนเขียน Paragraph ต้องสร้าง Evidence Ledger:

| Claim candidate | Evidence | Relationship | Limitation |
|---|---|---|---|
| สิ่งที่ source พูดโดยตรง | Turn/Segment ที่อ้างอิง | DIRECT | จำกัดตามถ้อยคำต้นทาง |
| ความหมายที่เรียบเรียงใหม่ | หนึ่งหรือหลาย source spans | PARAPHRASE | ห้ามเพิ่มข้อเท็จจริง |
| ประเด็นร่วมจากหลาย Dialogue | หลาย source records | SYNTHESIS | ห้ามสมมติว่าเป็นเหตุการณ์เดียว |
| ข้อสรุปที่อนุมาน | หลักฐานที่ใช้อนุมาน | INFERENCE | ต้องติดป้ายและอธิบายเหตุผล |

กติกา:
1. ทุก factual claim ต้องมี Evidence Reference หรือระบุชัดว่าเป็น inference/editorial connective
2. Claim ที่ไม่มี evidence ต้องเป็น UNSUPPORTED และไม่ควรอยู่ใน final draft
3. Claim ที่มี evidence ขัดแย้งกันต้องเป็น CONTESTED หรือ QUALIFIED จนกว่าจะ review
4. การสรุปต้องไม่ยกระดับ PROPOSED เป็น CONFIRMED
5. การสรุปต้องไม่เปลี่ยนผู้พูดหรือผู้รับสาร
6. ห้ามอ้างว่าเป็นคำพูดตรงหากมีการ paraphrase
7. หากใช้หลาย Dialogue ต้องรักษาขอบเขตเหตุการณ์/เวลา/participant ของแต่ละแหล่ง

## 6. Editorial Workflow

### Stage 1 — Source Selection

เลือก source IDs/revisions และตรวจ origin/review/use-scope classification ก่อนเริ่ม; AI-generated + Project Owner-designated Research-only ถือว่า eligible สำหรับ internal research เท่านั้น ส่วน external/product use ยังคงต้องผ่านเงื่อนไขเฉพาะแหล่ง

### Stage 2 — Brief and Scope

กำหนดหัวข้อ จุดประสงค์ ผู้อ่าน ภาษา น้ำเสียง ความยาว และ inference policy

### Stage 3 — Evidence Extraction

ดึง proposition, questions, proposals, decisions, facts, unresolved points และ source spans โดยไม่เปลี่ยนสถานะเดิม

### Stage 4 — Conflict and Context Review

ตรวจ:
- ข้อมูลขัดแย้งกันหรือไม่
- เป็นคน/เหตุการณ์เดียวกันจริงหรือไม่
- วันเวลา/สถานที่ถูกเปลี่ยน revision หรือไม่
- ข้อมูลใดเป็นข้อเสนอ ไม่ใช่ข้อยืนยัน
- Participant ใดเป็นผู้รู้/ผู้กล่าว
- มีข้อมูลที่ไม่ควรถูกส่งข้าม Dialogue หรือไม่

### Stage 5 — Outline

กำหนด Section/Paragraph sequence และผูก claim candidates กับแต่ละส่วนก่อนร่าง

### Stage 6 — Drafting

เรียบเรียงตาม Brief โดยใช้เฉพาะ claims ที่มีสถานะรองรับหรือ qualified/inferred ตาม policy

### Stage 7 — Traceability Audit

ตรวจทุก Article Sentence/Claim กลับไปยัง Evidence และ Source revision

### Stage 8 — Editorial Review

ตรวจความครบถ้วน ความต่อเนื่อง ความชัดเจน น้ำเสียง ระดับภาษา และการไม่เพิ่มข้อเท็จจริงเกิน source

### Stage 9 — Approval and Release

แยก Article Draft, Reviewed Article และ Approved Article ตามวัตถุประสงค์/สิทธิ์ใช้งาน

## 7. Handling Contradictions, Revisions และ Missing Information

### 7.1 Contradiction

เมื่อ source ขัดแย้งกัน:
- ห้ามเลือก source หนึ่งทิ้งโดยอัตโนมัติ
- เก็บทั้ง evidence records และ context/revision
- แสดงความขัดแย้งหรือใช้ qualified wording เมื่อเหมาะสม
- หากแก้ไม่ได้ ให้คง NEEDS_REVIEW/CONTESTED

### 7.2 Source Revision

เมื่อ Turn/Dialogue ที่เป็นต้นทางเปลี่ยน:
1. ระบุ source revision เดิมและใหม่
2. ค้น Claims ที่อ้างอิง source นั้น รวมทั้ง content, context item/event, snapshot และ bridge dependencies
3. คำนวณ Article Sentences/Paragraphs/Sections ที่พึ่ง Claims เหล่านั้นแบบ transitive ตาม dependency graph
4. ทำเครื่องหมาย `STALE_REVIEW_REQUIRED` เฉพาะส่วนที่ได้รับผล
5. เก็บ Article revision เดิม
6. สร้าง revision ใหม่หลัง review

### 7.3 Missing Information

ระบบต้องยอมให้บทความมีช่องว่างหรือข้อความที่ qualified แทนการเติมข้อมูลเอง เช่น:
- ไม่ทราบเวลาแน่นอน
- ยังไม่ยืนยันสถานที่
- ไม่ทราบว่าใครเป็นผู้ตัดสินใจ
- ไม่ทราบว่าข้อเสนอได้รับการยอมรับหรือยัง

## 8. Dialogue Thread กับ Independent Dialogue Sources

บทความอาจสร้างจาก:
- Dialogue เดียว
- Dialogue Thread ที่เชื่อมผ่าน Context Bridge
- หลาย Dialogue อิสระที่มีหัวข้อร่วม
- Dialogue และ source records ประเภทอื่นที่ผ่านสิทธิ์/การตรวจสอบ

การรวมแหล่งอิสระต้องระบุว่าเป็น topic-level synthesis ไม่ใช่ narrative continuity

ตัวอย่าง:
- Dialogue A กล่าวถึงการวางแผนไปห้องสมุด
- Dialogue B กล่าวถึงการเปลี่ยนแผนในอีกวันหนึ่ง
- Article อาจสรุป "รูปแบบการวางแผนกิจกรรมของเพื่อนสองคน" ได้เมื่อมีหลักฐานรองรับ
- แต่ห้ามเขียนว่า B เป็นเหตุการณ์ต่อจาก A หากไม่มี Bridge หรือ evidence ที่ยืนยัน

## 9. Japanese Language Learning Considerations

เมื่อบทความมีเป้าหมายเป็นสื่อเรียนภาษาญี่ปุ่น:
- แยกความถูกต้องของเนื้อหาออกจากความเหมาะสมของระดับภาษา
- ระบุ target level และ register ใน Editorial Brief
- ห้ามลดความซับซ้อนจนทำให้ข้อเท็จจริงหรือความสัมพันธ์ของเหตุการณ์เปลี่ยน
- ในอนาคตอาจมี original source, learner-friendly rewrite และ translation เป็นคนละ internal derived artifacts เมื่อมี milestone แยกอนุมัติ
- derived artifacts ทุก version ต้องเชื่อมกลับไปยัง Article revision และ source claims
- การกล่าวถึง learner-friendly rewrite หรือ translation ในที่นี้เป็นเพียงความสามารถเชิงโครงสร้างภายในระบบ ไม่ได้หมายถึงการส่งมอบหรือเผยแพร่เนื้อหาให้ผู้ใช้งาน
- Grammar, Naturalness, Context และ Meaning ต้อง review แยกตามนโยบาย ECP
- การทำให้ง่ายขึ้นหรือแปลไม่ใช่หลักฐานว่าข้อมูลต้นฉบับได้รับการอนุมัติ

## 10. Internal Engine Exchange and Reuse

หัวข้อนี้หมายถึง **การแลกเปลี่ยนข้อมูลระหว่าง Engine/Adapter ภายในระบบ (system-to-system interoperability)** ตาม ECP-MC-2B เท่านั้น ไม่ได้หมายถึงการส่งออกบทความให้ผู้ใช้งานปลายทาง การเผยแพร่บทความ หรือการส่งมอบเนื้อหาให้ผู้ใช้

Article และ derived artifacts เป็น internal research records ที่อาจถูกส่งผ่าน Canonical Exchange ไปยัง Engine/Adapter อื่นที่ได้รับอนุญาต โดยต้องรักษา:
- Article/Section/Paragraph/Sentence IDs และ revisions
- Editorial Brief
- Claim/Evidence graph
- source IDs/revisions
- transformation records
- review/approval status
- license/provenance metadata
- unresolved/contested claims
- stale dependency markers

การแลกเปลี่ยนระหว่าง Engine/Adapter ต้องใช้ ECP-MC-2B:
- preserve canonical IDs and scoped identity
- preserve source mapping and provenance
- preserve transformation lineage and dependency references
- declare capabilities and report unsupported fields or semantic loss
- preserve review/status boundaries; ห้าม auto-promote approval status

การทำงานดังกล่าวเป็น internal data interoperability เท่านั้น ไม่ได้กำหนดรูปแบบ UI, download, public API, end-user export, publication หรือ content delivery ซึ่งอยู่นอกขอบเขตของ ECP-MC-2C นี้

## 11. Test Contract MC-26 ถึง MC-28 และ MC-35 ถึง MC-40

| Test ID | Setup / action | Expected result |
|---|---|---|
| MC-26 | สร้าง Paragraph จากหลาย Turn | ทุก factual claim trace กลับ source spans ได้ |
| MC-27 | สร้าง Short Article จากหลาย Paragraph/Dialogue | รักษา claim graph, content/context snapshot/bridge references, participant-knowledge basis และ provenance |
| MC-28 | ใส่ claim ที่ไม่มี source หรือเป็น inference | Unsupported ถูกปฏิเสธ/แสดงชัด; inference ถูกติดป้าย |
| MC-35 | รวม Dialogue อิสระที่หัวข้อคล้ายกัน | ระบบไม่เขียนให้เป็นเหตุการณ์ต่อเนื่องโดยไม่มี Bridge |
| MC-36 | Source มี PROPOSED แต่ไม่มี ACCEPTED/CONFIRMED | Article ห้ามเขียนเป็นข้อตกลงที่ยืนยันแล้ว |
| MC-37 | Source มีข้อเท็จจริงขัดแย้งกัน | Claim ถูก mark CONTESTED/QUALIFIED และไม่เลือกทิ้งเงียบ ๆ |
| MC-38 | แก้ source Turn หรือ Context Bridge/Snapshot หลัง Article Draft | เฉพาะ downstream claims/paragraphs ที่พึ่ง revision ที่เปลี่ยนเป็น stale; ส่วนที่ไม่พึ่งพายังคง current |
| MC-39 | สร้างบทความภาษาญี่ปุ่นตาม target level | Language level/register review แยกจาก factual traceability |
| MC-40 | แลกเปลี่ยน Article ระหว่าง Engine/Adapter ผ่าน Canonical Exchange แล้วนำกลับเข้าสู่ Engine/Adapter อีกตัว | IDs, claim/evidence graph, provenance และ transformation lineage คงอยู่ หรือมีรายงาน semantic loss ที่ชัดเจน; เป็น internal system-to-system test ไม่ใช่ end-user export |

### Additional editorial invariants

1. Article Sentence ทุกประโยคต้องมี source mapping หรือระบุว่าเป็น editorial connective/inference
2. Claim ที่อาศัย event status หรือ participant knowledge ต้องมี MC-2A context lineage; Transcript span อย่างเดียวไม่พิสูจน์ shared/confirmed state
3. Claim หนึ่งอาจมีหลาย Evidence Records
4. Evidence หนึ่งอาจรองรับหลาย Claims
5. Source status ไม่ถูกยกระดับด้วยการเรียบเรียง
6. PROPOSED/UNRESOLVED ไม่กลายเป็น CONFIRMED
7. Dialogue อิสระไม่กลายเป็นเหตุการณ์เดียวกันโดยปริยาย
8. Contradictions ไม่ถูกซ่อนด้วยการเลือกข้อมูลเพียงด้านเดียว
9. Source revision ทำให้ derived content ที่ได้รับผลต้อง stale
10. Translation/paraphrase/simplification ต้องบันทึก transformation lineage
11. Unsupported factual claim ไม่เข้าสู่ approved article

## 12. ค่าเริ่มต้นที่เสนอ

| เรื่อง | ค่าเริ่มต้น |
|---|---|
| Source selection | Explicit IDs + revisions + origin/use-scope classification |
| AI-generated Research-only source | Eligible for internal research when explicitly designated by Project Owner; no external/product/player-facing permission implied |
| Multiple independent dialogues | Topic-level synthesis; ไม่สมมติ continuity |
| Factual claim without evidence | UNSUPPORTED |
| Inference | ต้องระบุและมีเหตุผล |
| Contradiction | CONTESTED/NEEDS_REVIEW |
| Proposed event/plan | คงสถานะ PROPOSED |
| Source revision | Dependency-based stale propagation |
| Language level | กำหนดใน Editorial Brief; ไม่อนุมานจาก source |
| Draft from NEEDS_REVIEW sources | Research-only และคง draft status |
| Final approval | Human review ตาม intended use |

## 13. สิ่งที่ยังไม่อนุญาต

- ยังไม่สร้าง production Article Engine, editor UI หรือ automatic summarization runtime; 3E มีเฉพาะ deterministic in-memory Research-only composers ตาม allowlist และ acceptance scope
- ยังไม่สร้าง LLM-based authoring/evaluation pipeline
- ยังไม่เปลี่ยน Dialogue fixture เป็น approved content
- ยังไม่เผยแพร่/นำ Article ไปใช้ในเกม
- ยังไม่สร้าง corpus importer หรือ license bypass
- ไม่แก้ CTF, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, Player Data, `app.py`, `gameplay_test_app.py`, `prototype_app.py`
- ไม่เริ่ม CT-5 และไม่ merge/deploy

## 14. Acceptance Criteria ของ ECP-MC-2C

- [ ] Editorial Brief และ explicit source scope ถูกกำหนด
- [ ] Evidence, Claim, Article Structure และ Transformation Record แยกกัน
- [ ] ทุก factual claim trace กลับ source revision ได้
- [ ] DIRECT/PARAPHRASE/SYNTHESIS/INFERENCE/EDITORIAL_CONNECTIVE แยกชัด
- [ ] Contradiction, proposal, unresolved และ missing information ไม่ถูกเขียนเกินหลักฐาน
- [ ] Source revision ทำให้ derived article nodes ที่ได้รับผล stale
- [ ] Dialogue Thread และ independent dialogue synthesis แยก semantics
- [ ] Language level/register review แยกจาก factual approval
- [ ] Export รักษา claim/evidence graph และ provenance
- [ ] MC-26–MC-28 และ MC-35–MC-40 มี expected results ที่ทดสอบได้
- [ ] ไม่มี production integration หรือ protected files ถูกแก้

**Exit condition:** MC-2C เป็น Contract/Design baseline สำหรับ ECP-MC-3E; การ Implement runtime ต้องอาศัย authorization package แยกต่างหาก ปัจจุบัน ECP-MC-3E Authorization Package ได้รับอนุมัติแล้วและกำลัง Implement ตาม allowlist แต่การผ่านเอกสารนี้หรือการผ่าน Unit Tests ไม่ถือว่า MC-26–MC-39 ครบจนกว่าจะมีหลักฐาน acceptance และ stale-propagation tests.


## 15. O-07 / O-08 Design Closure — 2026-12-02

**Status:** O-07 and O-08 CLOSED_FOR_DESIGN. Claim and transformation acceptance remain pending.

### O-07 — Evidence uncertainty
- Store each Claim-to-Evidence relation individually as SUPPORTS, CONTRADICTS, QUALIFIES or CONTEXTUALIZES, with source revision, exact locator and rationale.
- Use existing editorial statuses SUPPORTED, QUALIFIED, INFERRED, CONTESTED, UNSUPPORTED, WITHDRAWN and NEEDS_REVIEW.
- Contradictory or differently scoped evidence remains visible; do not average away or hide it.
- No scalar confidence score in this baseline because no calibrated dataset/method exists.
- Evidence quality, Claim editorial status and source approval status remain separate.
- Missing/inaccessible/stale evidence moves affected claims to NEEDS_REVIEW or CONTESTED as appropriate; preserve all links.

### O-08 — Proposition-preserving transformation
- Every transformation declares DIRECT, PARAPHRASE, SYNTHESIS, INFERENCE or EDITORIAL_CONNECTIVE, source proposition IDs and source revisions.
- Review actor/agent, action/state, polarity, modality/commitment, time, location, quantity, condition, comparison, attribution, uncertainty and speech-act force.
- Simplification may change syntax/register but not truth conditions or pragmatic force. Essential negation, condition, quantity, modality, attribution and commitment cannot be omitted.
- Preserve ambiguity or mark unresolved; never add facts to make a sentence smoother.
- AI-only review remains research-only and cannot replace Human Linguistic Review when required.

**Verification boundary:** O07/O08 tests are specified, not executed. MC-2C acceptance requires contradictory/missing-evidence fixtures, transformation lineage, proposition-preservation tests and required editorial review.