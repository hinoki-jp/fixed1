# ECP-MC-3E — Deterministic Dialogue-to-Article Internal Research Foundation Authorization Package

**Date:** 2026-12-03  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Design baseline HEAD:** `412462b98b69a9fb84950b541d04fe8dde9d16f2`  
**Normative design contract:** `docs/research/dialogue-to-article-transformation-contract.md` (ECP-MC-2C)  
**Related contracts:** ECP-MC-2A Context; ECP-MC-2B Engine Interoperability  
**Predecessors:** ECP-MC-3A/3B ACCEPTED_FOR_RESEARCH_ONLY; 3C isolated Research Lab implemented and verified; 3D ACCEPTED_FOR_RESEARCH_ONLY  
**Design status:** `DESIGN_CLOSED`  
**Implementation authorization:** `GRANTED — PROJECT OWNER APPROVAL RECORDED 2026-12-03`  
**Current implementation status:** `IN_PROGRESS — Context Delta/REFERENCE_ONLY Bridge lineage adapter CI-verified: 321 Research tests, 0 failures, 9 expected skips; 3A/3B/3C/3D regressions pass; MC-27/MC-38 remain partial for reviewed content-carrying Bridge evidence`

## อ่านสั้น ๆ ก่อน: ผลลัพธ์ที่ต้องทำให้ได้ (Expected Outcome)

**เราจะทำอะไร?** สร้างความสามารถภายในระบบที่นำบทสนทนาต้นทางที่อนุญาต มาเรียบเรียงเป็น Paragraph, Section และ Short Article แบบมีกฎแน่นอน

**เมื่อทำสำเร็จ ต้องได้อะไร?**
- ได้ Paragraph, Section และ Short Article จาก Fixture ที่กำหนดไว้เท่านั้น
- ทุกข้อเท็จจริงในบทความย้อนกลับไปยัง Claim, Evidence และข้อมูลต้นทางฉบับที่ใช้ได้
- ไม่แต่งข้อเท็จจริง ไม่ใช้ AI เขียน และไม่ทำให้บทสนทนาคนละเหตุการณ์กลายเป็นเหตุการณ์เดียวกัน
- เมื่อข้อมูลต้นทางเปลี่ยน ระบบบอกได้ว่าส่วนใดต้องตรวจใหม่
- ผลลัพธ์ยังเป็นข้อมูลวิจัยภายใน ไม่ใช่เนื้อหาที่อนุมัติให้ผู้ใช้หรือเผยแพร่

**จะตรวจอย่างไร?** ใช้ Fixture จริง ทดสอบการสร้างซ้ำให้ได้ผลเหมือนเดิม ตรวจหลักฐานย้อนกลับ และทดสอบกรณีข้อมูลขาดหรือขัดแย้ง

> **Implementation update (2026-12-03):** The deterministic in-memory Research-only pipeline is implemented from Source Selection through Evidence Ledger, Claim Graph, 3B Context projection, Conflict Analysis, Proposition Validation, Outline, finite-template Sentence Transformation, Paragraph/Section/Short Article composition, Dependency Graph, Traceability Audit and Structural Review. The 400-EGC length gate is enforced. The Context Delta and test-only `REFERENCE_ONLY` Bridge dependency extension is CI-verified on commit `940bc74d44b44a652351978bcf080215e8befad3`: focused Article Dependency tests 16/16; ECP-MC Research Core 321 tests, 0 failures, 9 expected skips; full repository regression 187 tests, 0 failures, 1 optional GiNZA skip; 3A/3B and 3C regression workflows pass on this code head; the isolated 3D workflow passed on the preceding code head and the latest 321-test ECP-MC Research Core reran `test_mc_interoperability.py`. The original Pilot Fixture v0.1 remains immutable. The Bridge test transfers no Context Items and does not assert cross-Dialogue continuity; a reviewed Context-carrying Bridge remains untested. The Article candidate remains `REVIEW_REQUIRED`; Human Review and Linguistic Review have not been performed; all four linguistic dimensions remain Unverified. MC-27/MC-38 acceptance is partial. MC-40 remains a separate deferred compatibility gate. This status update does not authorize external use.

---

## มาตรฐานการอธิบายเครื่องมือและผลลัพธ์ในเอกสาร

เอกสาร 3E และเอกสารที่เกี่ยวข้องต้องอธิบาย Engine/Tool ทุกตัวด้วยข้อมูลครบ 3 ส่วน ได้แก่:

1. ความสามารถและขอบเขตจริงของเครื่องมือ
2. ตัวอย่าง Input → Output ที่แสดงผลลัพธ์ที่คาดหวัง พร้อมระบุชัดว่าเป็นผลทดสอบหรือเพียงตัวอย่างเป้าหมาย
3. ตัวอย่างการเชื่อมต่อกับ Engine/Tool อื่น โดยระบุข้อมูลที่ส่ง วิธีเชื่อมต่อ ผลที่ระบบปลายทางได้รับ และข้อจำกัดของ Adapter

ตัวอย่างเช่น 3B ส่ง Dialogue, Turn และ Context Snapshot ที่เลือกแล้วให้ 3E; 3E สร้าง Article Candidate ที่ Claim แต่ละรายการย้อนกลับไปยัง Evidence และ Source Revision ได้; จากนั้นในอนาคตจึงอาจส่ง Article Entity ผ่าน 3D เมื่อมี Adapter ที่รองรับและได้รับอนุมัติแยกต่างหาก ตัวอย่างนี้เป็นเป้าหมายการเชื่อมต่อ ไม่ใช่ความสามารถที่ Implement แล้วในปัจจุบัน

## เครื่องมือนี้ทำอะไรได้ และตัวอย่างผลลัพธ์ที่ต้องการ

**3E Dialogue-to-Article Transformation** มีเป้าหมายเปลี่ยนบทสนทนาที่เลือกและตรวจสอบขอบเขตแล้ว ให้เป็นเนื้อหาภายในระบบ 3 ระดับ ได้แก่ Paragraph, Section และ Short Article โดยไม่ทำให้ความหมายหรือสถานะของข้อมูลต้นทางเปลี่ยนไป

### ตัวอย่างข้อมูลต้นทาง

จาก Pilot Dialogue `MC-D01` มีข้อมูลว่า A ชวน B ไปห้องสมุดในวันพรุ่งนี้ B ตอบรับคำชวนและถามเรื่องเวลา และมีการเสนอเวลา 10:00 ซึ่งยังต้องแยกจากเวลาที่ได้รับการยืนยันแล้ว

### ตัวอย่างหน้าตาผลลัพธ์ที่คาดหวัง

**Paragraph candidate (ตัวอย่างเพื่ออธิบายผลลัพธ์ ไม่ใช่ผลจากโปรแกรม 3E):**

> A ชวน B ไปห้องสมุดในวันถัดไป B ตอบรับคำชวนและถามเกี่ยวกับเวลา จากนั้นมีการเสนอเวลา 10:00 แต่ข้อมูลต้นทางยังไม่แสดงว่าทั้งสองฝ่ายยืนยันเวลานี้แล้ว

ระบบที่พัฒนาสำเร็จต้องแนบการอ้างอิงให้แต่ละ Claim ในข้อความนี้ เช่น Dialogue ID, Turn ID และ Segment ID ที่รองรับข้อความนั้น หากเปลี่ยนหรือถอน Turn ที่เกี่ยวข้อง ระบบต้องบอกได้ว่า Paragraph, Section หรือ Article ส่วนใดได้รับผลกระทบและต้องตรวจใหม่

### การเชื่อมต่อที่วางแผนไว้

- **3B → 3E:** 3E รับ Dialogue, Turn, Context Snapshot และหลักฐานที่เลือกจาก 3B ไม่ควรอ่าน Transcript อย่างเดียวแล้วเดาสถานะของเหตุการณ์
- **3D → 3E / 3E → 3D:** ใช้ Canonical Exchange Contract เพื่อแลกเปลี่ยน Article entities และ provenance เมื่อมี Entity type และ Adapter ที่รองรับจริง
- **3E → Document/Article Engine ภายใน:** ส่ง Paragraph, Section หรือ Short Article ที่สร้างแล้วไปจัดการต่อใน Engine ภายในได้ เมื่อมีการกำหนด Adapter และอนุมัติขอบเขตเชื่อมต่อ

**ผลลัพธ์ที่คาดหวัง:** ได้เนื้อหาที่อ่านต่อเนื่องขึ้น แต่ทุกข้อเท็จจริงตรวจกลับไปยังหลักฐานต้นทางได้ แยกข้อเท็จจริง ข้อเสนอ และการอนุมานออกจากกัน และตรวจพบส่วนที่ล้าสมัยเมื่อข้อมูลต้นทางเปลี่ยน

**สถานะการ Implement ที่ตรวจสอบแล้ว:** โปรแกรมสร้าง Article Sentence จาก finite templates, รวมเป็น Paragraph ตาม Outline, รวมเป็น Section ตาม Dialogue และประกอบเป็น Short Article จาก Sections ที่เลือกแล้วได้จริงในชุดทดสอบ 3E โดยผลลัพธ์ทุกระดับยังเป็น Research-only / NEEDS_REVIEW หรือ REVIEW_REQUIRED ไม่ใช่ Approved content

**ตัวอย่างผลจริงที่ผ่าน Test:** `MC-D01` ถูกแปลงเป็น Article Sentences สามประโยค ได้แก่ `AはBに、明日図書館へ行かないかと誘いました。`, `Bはその誘いを受け入れ、行く時間を尋ねました。` และ `Aは午前10時を提案しましたが、時間はまだ確定していません。` จากนั้น Paragraph Composer รวมข้อความตามลำดับโดยไม่เปลี่ยนประโยค และตรวจ Claim IDs กับ Outline Paragraph slots แบบ exact order

**การเชื่อมต่อจริง:** 3B Context Engine APIs → Evidence Ledger / Context Projection → Claim Graph + Conflict Report → Outline → Sentence Transformer → Paragraph/Section/Short Article functions ภายใน allowlisted `article_composer.py` → Article Dependency Adapter ใน `article/dependency_tracker.py` → Existing `research.ecp_mc.dependency_tracker`; ทุกขั้นส่ง immutable records พร้อม IDs, Source Revision, Evidence, Context Snapshot/Event และ Participant Knowledge references ต่อไปยังขั้นถัดไป

**ข้อจำกัดที่ยังเหลือ:** MC-27/MC-38 ยังไม่มี Fixture เพื่อทดสอบ Context Bridge/Delta; Human Review และ Linguistic Review ยังไม่เกิดขึ้น; MC-40 ยังคงเป็น compatibility gate แยกต่างหาก; ไม่มี UI, persistence, external API, publication หรือ player-facing delivery.

## 1. Owner decisions and Design Gate closure

The Project Owner selected and confirmed the following four decisions for ECP-MC-3E on 2026-12-03. These decisions are normative for this package and must not be silently broadened during implementation.

| Decision area | Locked decision | Consequence |
|---|---|---|
| Authoring | **Deterministic** | No LLM/AI authoring, claim generation, paraphrasing, summarization, outline generation or free-form drafting. Same versioned inputs and policies must produce the same outputs. |
| Source | **Existing repository fixture(s) only** | No external corpus acquisition/import and no newly authored source corpus in this milestone. |
| Article scope | **Paragraph + Section + Short Article** | No book, chapter-length work, long-form publication pipeline or unrelated content formats. |
| 3D exchange | **Separate** | Build and verify the 3E Core independently. Article-specific exchange compatibility is a later, separately gated activity; do not change 3D in this milestone. |

**Design Gate decision:** CLOSED for the exact research-only scope defined below.

**Important authorization distinction:** Closing the design gate and recording this package does not authorize implementation. No code, tests, workflow, dependency, UI, or runtime change may begin until the Project Owner gives a separate explicit implementation authorization that references this package and its exact allowlist.

## 2. Purpose

ECP-MC-3E defines an isolated, deterministic internal foundation component that transforms eligible existing ECP-MC dialogue fixture data into structured, evidence-linked Paragraphs, Sections and Short Articles for management and reuse by other internal Engines/Adapters. These are internal research records, not end-user deliverables.

The prototype must demonstrate that:
- factual claims are represented separately from evidence and article wording;
- every factual article sentence can be traced through claims and evidence to exact source records/revisions/locators;
- independent dialogues are not silently turned into one continuous event;
- proposals, unresolved matters, uncertainty, attribution and contradictions survive transformation;
- deterministic composition does not invent missing information;
- source revisions invalidate only dependent derived content;
- article-level research status never promotes source review, linguistic evaluation or approval status.

This is an internal research foundation for system-to-system data management and reuse. It is not an end-user content generator, download/export feature, publication system, language-quality authority, corpus importer or production content pipeline.

## 3. Preconditions and normative inputs

Implementation, if separately authorized, may begin only after rechecking the branch baseline and all of the following:

1. ECP-MC-2C is the normative Dialogue-to-Article Transformation Contract. This package narrows its implementation choices; it does not replace its semantics.
2. ECP-MC-2A owns Dialogue/Context semantics, including event state, Context Snapshot/Delta, participant-scoped knowledge and Context Bridge.
3. ECP-MC-2B owns canonical exchange semantics. 3E Core must not implement or alter exchange behavior.
4. 3A/3B are accepted Research-only foundations and are read-only dependencies.
5. 3C remains an isolated Research Lab; its UI is not an implicit Article Engine interface.
6. 3D remains accepted only as the isolated generic interoperability research prototype; this package does not assert that 3D currently preserves Article-specific graph semantics.
7. ECP-1 Source and License Audit and the AI-only Research Review Policy remain in force.
8. The existing source fixture is still present at the exact path and has not changed without a corresponding revision/baseline update.

If any precondition is not met, stop and return to the Project Owner. Do not infer permission from earlier milestones.

## 4. Exact source eligibility and immutable source boundary

### 4.1 Initial source allowlist

The initial Article source is limited to the existing fixture:

```
docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json
```

At the design baseline its Git blob SHA is:

```
8f07eae66bceda0d31cad9b5cc6981acce4a7745
```

The fixture declares:
- `fixture_schema_version = ecp-mc-dialogue-fixture-0.1`;
- `fixture_set_id = ECP-MC-PILOT-DRAFT-01`;
- `release_status = AI_REVIEWED_RESEARCH_ONLY`;
- research-only usage scope;
- no Human Review or linguistic approval;
- all four linguistic dimensions remain Unverified;
- no candidate is an approved Accepted Answer or player-facing content.

The fixture currently describes three dialogues and nine turns. Those counts are baseline observations, not hard-coded assumptions about future fixture revisions.

### 4.2 Character Token Blueprint

The existing file below may be read only as a derived structural aid when exact source-pattern/segment provenance is required:

```
docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json
```

At the design baseline its Git blob SHA is:

```
75d39e594c721aaf58e37d0c130c5e63c678708a
```

It is **not an independent article-content source**, not an authority for linguistic correctness, and not an approved token bank. Its own metadata declares `AI_REVIEWED_RESEARCH_ONLY`, `human_review_status = NOT_PERFORMED`, provisional Unicode conformance and unassigned source roles. It must not be used to invent words, claims, dialogue events or source facts.

### 4.3 Eligibility checks and current Fixture provenance decision

Before selecting a source record, the implementation must validate and preserve:
- fixture ID, schema version, source path and exact revision/hash;
- origin/provenance, creator/agent identity and any available reference/rights declaration;
- source review/release status;
- source Dialogue/Turn/Segment IDs and revisions;
- immutable source text and source boundaries;
- the intended Research-only use scope.

**Project Owner clarification (2026-12-03):** The Project Owner confirms that the existing Pilot Fixture was generated by ChatGPT from source material that had previously been documented with references, but those original references cannot currently be located. The fixture must therefore be recorded as AI-generated, with ChatGPT as the generating agent and the original reference set marked unavailable/unverified. It must not be described as human-authored, corpus-extracted, source-verified or rights-cleared. The fixture file itself remains immutable; this clarification belongs in derived provenance/documentation records.

**Eligibility consequence — Project Owner decision:** The fixture is eligible for the explicitly restricted internal ECP-MC-3E Research-only scope. Its AI-generated origin and `AI_REVIEWED_RESEARCH_ONLY` classification are sufficient for this project-level research gate; the missing original references remain disclosed as unavailable/unverified but are not a blocker for internal research, testing and system development. This decision does not establish source ownership, recover references, grant an external license or authorize publication, distribution, player-facing or product use. Do not infer human authorship, human review or linguistic approval.

### 4.4 Explicitly excluded sources

No Tatoeba, JESC, BCCWJ, CSJ, web content, external corpus, newly written dialogue, generated dialogue, user-submitted corpus or other source may be added under this authorization. The ECP-1 audit remains the authority for future source research and does not itself grant a license.

### 4.5 Immutable source

3E is read-only with respect to the fixture, 3A/3B records and existing review artifacts. Corrections, annotations, normalized propositions and editorial decisions must be stored as new derived records with their own IDs/revisions. Never rewrite original utterances or overwrite source metadata.

## 5. Deterministic authoring contract

### 5.1 Meaning of deterministic

All transformations in this milestone must be rule-based and versioned. For identical:
- source IDs and revisions;
- source content;
- Editorial Brief and revision;
- transformation policy/version;
- template/rule-set version;

the engine must produce identical structured output and stable ordering.

No random selection, probabilistic model, LLM, remote inference service or hidden nondeterministic fallback is allowed.

### 5.2 Prohibited AI and free-form generation

The 3E runtime must not call or depend on:
- LLMs or generative AI APIs;
- AI claim extraction, AI paraphrasing, AI summarization or AI outline generation;
- AI confidence scoring or AI editorial approval;
- external search or network services.

A deterministic pipeline must not pretend to be a general natural-language generator. It may use:
- exact source extraction with preserved locators;
- explicitly implemented and versioned transformation rules;
- finite, reviewed templates whose variable slots are populated only from validated source propositions;
- deterministic ordering and grouping rules.

If the required transformation cannot be expressed safely by an implemented rule/template, the engine must return a structured unsupported/not-composable result. It must not invent a smoother sentence.

Human-authored Editorial Brief values and review annotations may be supplied as explicit inputs, but they do not permit untraceable factual additions or source mutation.

### 5.3 Transformation types

Support the 2C distinctions:
- `DIRECT`
- `PARAPHRASE`
- `SYNTHESIS`
- `INFERENCE`
- `EDITORIAL_CONNECTIVE`

Each output claim/sentence must declare its transformation type and policy/template version. In the initial deterministic prototype baseline:
- DIRECT extraction is permitted when source span and attribution are retained.
- PARAPHRASE is permitted only where a deterministic, explicitly tested rule preserves the complete proposition.
- SYNTHESIS is permitted only when every component claim and their relationship are explicit and evidenced; synthesis across independent dialogues must remain topic-level and must not imply event continuity.
- INFERENCE is disabled by default. If a future explicitly authorized rule emits an inference, it must be labelled INFERRED, include its premises and rationale, and remain Research-only. No inference may be silently converted into a factual claim.
- EDITORIAL_CONNECTIVE may organize text only when it adds no factual proposition.

A transformation that cannot meet these conditions must fail closed.

## 6. Article scope and lifecycle

### 6.1 Supported output hierarchy

```
Article
  └── Section
       └── Paragraph
            └── Article Sentence
                 └── Claim
                      └── Evidence
                           └── Source Record / Source Span
```

Stable IDs and explicit revisions are required at each derived level. Article Sentence may contain multiple Claims; a Claim may be supported by multiple Evidence Records. Relationships must be explicit rather than encoded only in rendered prose.

### 6.2 Supported artifact scope

The initial prototype supports:
- Paragraph;
- Section containing ordered Paragraphs;
- Short Article containing ordered Sections.

A Short Article must have an explicit Editorial Brief, source scope and deterministic outline. The Project Owner has approved a maximum of 400 Unicode extended grapheme clusters for the complete plain-text Short Article body. The normative policy is `docs/research/short-article-length-policy-v1.0.md` (Policy ID `ECP-MC-SHORT-ARTICLE-LENGTH`, version `1.0`). The limit is inclusive; 400 passes and 401 fails with `LENGTH_LIMIT_EXCEEDED`. Count article-body characters, punctuation, spaces and line breaks; exclude Markdown/UI decoration and metadata. Do not silently truncate or rewrite content. The Editorial Brief and Transformation Record must retain the policy ID/version.

### 6.3 Excluded artifact scope

Not included:
- books, chapters, long-form essays, serialized publications or editorial CMS;
- translation products and learner-friendly rewrite variants as separate internal derived artifacts;
- player-facing learning content, scenarios, accepted answers or benchmark gold data;
- end-user delivery, downloadable article files, user-facing export, publication, public distribution or production approval.

The data model may preserve transformation lineage in a way that allows future derived variants, but implementing those variants is outside this milestone.

### 6.4 Article status

The initial 3E output is restricted to:
- `DRAFT`;
- `REVIEW_REQUIRED`;
- `STRUCTURALLY_VALIDATED_RESEARCH_ONLY`.

The prototype must not emit `HUMAN_REVIEWED`, `APPROVED`, `APPROVED_FOR_LEARNING` or any equivalent promotion. Article structural validation is not linguistic review, human review, factual approval or release approval.

## 7. Required data contracts

The implementation may refine field names, but it must preserve the following semantics. Any incompatible model change requires a scope amendment before coding.

### 7.1 Editorial Brief

Required concepts:
- stable `brief_id` and revision;
- topic and purpose;
- target audience;
- target language and register/tone;
- target length policy;
- optional language-level target, explicitly labelled as a target rather than verified achievement;
- exact source IDs/revisions in scope;
- inference policy;
- quotation policy;
- review requirements;
- deterministic template/rule-set version.

No default source scope may be inferred from topical similarity.

### 7.2 Evidence Record

Required concepts:
- stable `evidence_id`;
- source entity ID and exact source revision/hash;
- Dialogue/Turn/Utterance Segment IDs as applicable;
- exact source span/locator and coordinate convention;
- speaker/addressee and timestamp where present;
- Context Item/Event/Snapshot/Delta/Bridge revisions when the claim depends on Context semantics;
- participant-knowledge references when relevant;
- source review status;
- provenance and rights references;
- evidence extraction method/version.

Evidence must preserve the distinction between a textual utterance and a Context fact. A Transcript span alone does not prove that a proposal was accepted, an event was confirmed, or another participant knew something.

### 7.3 Claim Record and evidence relations

Required Claim concepts:
- stable `claim_id`;
- normalized proposition and/or claim text;
- claim type;
- source proposition IDs/revisions;
- one or more evidence relations;
- editorial status;
- qualification/limitation;
- rationale and transformation lineage;
- dependency references.

Each Claim-to-Evidence relation must be stored individually as one of:
- `SUPPORTS`;
- `CONTRADICTS`;
- `QUALIFIES`;
- `CONTEXTUALIZES`.

Required editorial statuses:
- `SUPPORTED`;
- `QUALIFIED`;
- `INFERRED`;
- `CONTESTED`;
- `UNSUPPORTED`;
- `WITHDRAWN`;
- `NEEDS_REVIEW`.

Do not collapse evidence quality, claim editorial status, source review status, linguistic evaluation status or article status into one field.

**No scalar confidence score** is permitted in this baseline. O-07 explicitly rejects a scalar score because no calibrated dataset/method exists.

### 7.4 Article Structure

Article, Section, Paragraph and Article Sentence records must each preserve:
- stable ID and revision;
- parent and ordering relationships;
- source/claim mappings;
- editorial status;
- provenance;
- transformation lineage;
- dependency references.

Rendered article text is a projection of structured records, not the only stored representation.

### 7.5 Transformation Record

Each transformation must record:
- transformation ID;
- input IDs and exact revisions;
- Editorial Brief ID/revision;
- transformation type;
- deterministic rule/template and policy version;
- output IDs/revisions;
- actor/agent type;
- review state;
- warnings, assumptions, unresolved items and inference rationale.

A paraphrase, summary or simplification is not the original source text.

### 7.6 Dependency Record

Track dependencies from source and Context revisions through Evidence, Claims, Article Sentences, Paragraphs, Sections and Article. The graph must support transitive impact analysis without marking unrelated content stale.

## 8. Mandatory semantic invariants

### 8.1 Evidence-first

Every factual claim must have one or more exact Evidence references. Claims with no evidence are `UNSUPPORTED` and must not be included as factual statements in a structurally validated Article. Editorial connective text must be explicitly typed and must add no fact.

### 8.2 Proposition preservation — O-08

Every transformation must preserve or explicitly flag:
- agent;
- action/state;
- polarity;
- modality and commitment;
- time;
- location;
- quantity;
- condition;
- comparison;
- attribution;
- uncertainty;
- speech-act force.

Simplification may change syntax/register but not truth conditions or pragmatic force. Negation, conditions, quantity, modality, attribution and commitment may not be silently omitted. Ambiguity must be preserved or marked unresolved. Do not add facts to improve fluency.

### 8.3 Evidence uncertainty — O-07

- Store every Claim-to-Evidence relation separately.
- Keep contradictory or differently scoped evidence visible.
- Do not average, hide or silently discard conflicting evidence.
- Missing, inaccessible or stale evidence moves affected Claims to `NEEDS_REVIEW` or `CONTESTED` as appropriate.
- Evidence quality, Claim editorial status and source approval status remain separate.
- Do not create a scalar confidence score.

### 8.4 Context and event boundaries

- A proposal remains PROPOSED unless accepted/confirmed evidence exists.
- Questions, invitations, offers, proposals, acceptance, commitment and confirmation are distinct speech acts/states.
- Do not change speaker, addressee, participant knowledge or event status.
- Independent dialogues with a shared topic may be synthesized only at topic level and must not be narrated as one continuous event.
- Narrative continuity across dialogues requires the exact Context Bridge/lineage evidence permitted by 2A/2C.
- Do not infer shared knowledge from the mere presence of information in a transcript.

### 8.5 Missing information and contradictions

Do not fill missing time, place, motive, outcome, participant identity or causal relation. Contradictions must remain `CONTESTED` or `NEEDS_REVIEW` until explicitly resolved by evidence/review. The engine must not select the newest source or one preferred statement as an automatic truth rule.

### 8.6 Status non-promotion

Source `AI_REVIEWED_RESEARCH_ONLY` remains so. The four linguistic dimensions Grammar, Naturalness, Context and Meaning remain `Unverified` under the current AI-only policy. Deterministic composition or structural validation must never assign Good, Acceptable, Needs improvement, Human Reviewed or Approved.

## 9. Deterministic workflow

The initial workflow follows ECP-MC-2C's nine stages, with explicit deterministic outputs:

1. **Source Selection:** explicit fixture IDs/revisions and eligibility report.
2. **Brief and Scope:** validated Editorial Brief; no inferred scope.
3. **Evidence Extraction:** source-linked Evidence Ledger.
4. **Conflict and Context Review:** conflict/context report; block unsafe continuity.
5. **Outline:** deterministic Section/Paragraph order with Claim candidates.
6. **Draft Composition:** versioned rule/template composition only.
7. **Traceability Audit:** every factual Article Sentence/Claim traces to Evidence and source revision.
8. **Editorial Review:** deterministic structural checks and review findings; no linguistic approval.
9. **Internal Research Status Gate:** initial milestone can record only the defined Research-only internal states; no user-facing release, publication or delivery.

Each stage must have a structured result and explicit failure/warning status. A failed stage cannot be bypassed by continuing with a silently weakened result.

## 10. Source revision and stale propagation

When any source Turn, Segment, Context Item/Event, Snapshot/Delta or Bridge revision changes:

1. Record the old and new source revisions.
2. Find Evidence and Claims that depend on the changed revision.
3. Traverse dependencies to affected Article Sentences, Paragraphs, Sections and Article.
4. Mark only affected descendants `STALE_REVIEW_REQUIRED`.
5. Preserve the previous Article revision unchanged.
6. Require re-extraction/review and a new derived revision before the affected content can be structurally validated again.

Unrelated branches of the Article dependency graph must remain current. Missing dependency metadata is a blocking defect, not permission to assume no impact.

## 11. Acceptance criteria and test contract

The following 2C test contracts are mandatory for 3E Core:

| Test ID | Required behavior | Acceptance evidence |
|---|---|---|
| MC-26 | Paragraph from multiple Turns | Every factual Claim traces to exact source spans/revisions. |
| MC-27 | Short Article from multiple Paragraphs/Sections/dialogues | Claim graph, Context Snapshot/Bridge references, participant-knowledge basis and provenance survive composition. |
| MC-28 | Unsupported and inferred claims | Unsupported claims are rejected/visible; inference is explicitly labelled and justified. |
| MC-35 | Independent dialogues with similar topics | No implied event continuity without valid Bridge/evidence. |
| MC-36 | Proposal without acceptance/confirmation | Article does not represent it as an agreement or confirmed event. |
| MC-37 | Conflicting source facts | Conflicts remain visible and Claims are CONTESTED/QUALIFIED/NEEDS_REVIEW. |
| MC-38 | Source or Context revision after draft | Only dependent downstream content becomes stale; unrelated content remains current. |
| MC-39 | Japanese target level/register | Target-level/register metadata and review are separate from factual traceability; no linguistic approval is fabricated. |

Additional mandatory tests:
- deterministic repeatability for identical inputs and versions;
- unsupported transformation fails closed;
- exact source span and offset/locator validity;
- no raw transcript concatenation;
- all transformation types and provenance;
- O-07 relation preservation and no scalar confidence;
- O-08 proposition preservation for polarity, modality, commitment, attribution, uncertainty and speech-act force;
- no status promotion;
- no fixture/source mutation;
- source classification enforcement: accept explicitly designated AI-generated `RESEARCH_ONLY` fixtures for internal research; reject missing/contradictory origin or research-scope metadata and reject attempts to use such fixtures outside that scope;
- deterministic ordering and stable IDs/revisions;
- dependency graph transitive invalidation and unrelated-node preservation;
- fault cases for malformed fixture, missing Context lineage, conflicting revisions, missing template and unsupported language construction.

### 11.1 MC-40 is deferred by the separate 3D decision

MC-40 in 2C concerns internal system-to-system exchange of Article-specific structures between Engines/Adapters under the Canonical Exchange Contract, preserving IDs, Claim/Evidence Graph, provenance and Transformation Lineage. It is not end-user export or publication.

Because the Project Owner selected **3D exchange separate**, MC-40 is **not an acceptance criterion for the 3E Core implementation** and must not be approximated with ad hoc serialization or changes to 3D.

MC-40 becomes a separate internal Article Exchange Compatibility Gate after 3E Core acceptance. That gate must verify whether the current 3D Canonical Exchange Contract can represent Article, Section, Paragraph, Article Sentence, Claim, Evidence, relations, dependencies, revisions and review states without semantic loss. The purpose is interoperability and internal reuse between Engines/Adapters, not delivery of article content to end users. Any required 3D contract extension needs its own scope amendment and explicit authorization. Until then, no 3E-to-3D exchange path exists.

## 12. Exact implementation file allowlist — Project Owner authorized

Project Owner authorization applies only to the following exact paths. Paragraph and Section composition are implemented as functions inside the allowlisted `article_composer.py` to avoid adding unapproved files. No other path is implicitly authorized.

```
src/research/ecp_mc/
  article/
    __init__.py
    models.py
    source_selection.py
    editorial_brief.py
    evidence_ledger.py
    claim_graph.py
    conflict_analyzer.py
    outline_builder.py
    article_composer.py
    transformation.py
    proposition_validator.py
    traceability.py
    dependency_tracker.py
    review.py
    reports.py

tests/research/ecp_mc/
  test_article_models.py
  test_source_selection.py
  test_editorial_brief.py
  test_evidence_ledger.py
  test_claim_graph.py
  test_conflict_analyzer.py
  test_outline_builder.py
  test_article_composer.py
  test_transformation.py
  test_proposition_validator.py
  test_traceability.py
  test_article_dependency.py
  test_article_review.py
  test_article_integration.py
  test_article_fault_cases.py

.github/workflows/
  ecp-mc-3e-tests.yml

docs/research/
  ecp-mc-3e-article-transformation-authorization-package-2026-12-03.md
  ecp-mc-3e-implementation-report-2026-12-03.md

docs/research/fixtures/
  multi-sentence-context-lineage-adapter-v0.1.json
```

**Owner-approved scope amendment (2026-12-03):** The Project Owner explicitly approved adding the exact derived test manifest above and extending the 3E Article model/Dependency Adapter to carry Context Delta and Context Bridge revision dependencies. The original Pilot Fixture v0.1 remains byte-for-byte immutable. The new manifest contains no new Dialogue, Turn, Segment, claim or source fact; it pins the original fixture and declares how tests derive ContextDelta from canonical 3B snapshots and construct a test-only 2A `REFERENCE_ONLY` ContextBridge. That Bridge transfers no Context Items, asserts no shared event/participant knowledge and does not authorize narrative continuity. The manifest is a test harness, not an independent source corpus.

The authorization package is the design and scope authority. The Project Owner granted implementation authorization on 2026-12-03; the implementation report may be created/updated only within its exact allowlist and must report actual evidence, not planned results.

If an essential requirement needs a path outside this allowlist, a protected API change, a new dependency or a change to 2C, stop and submit a scope amendment before editing.



### 12.1 Approved Context Lineage Adapter Amendment — 2026-12-03

**Purpose:** close the 3E adapter gap for explicit 2A Context Delta and Context Bridge revision dependencies without changing the existing Pilot source.

**Exact additional/updated files:**
- Updated: `src/research/ecp_mc/article/models.py` — adds immutable `ContextLineageDependency` and stores typed Context lineage references on `ShortArticle`.
- Updated: `src/research/ecp_mc/article/dependency_tracker.py` — accepts `CONTEXT_DELTA` and `CONTEXT_BRIDGE` source nodes; links Delta references to the exact dependent Evidence records and reference-only Bridge metadata to the Article node; requires old/new revision records on invalidation.
- Updated: `tests/research/ecp_mc/test_article_dependency.py` — uses existing 3B projection and 2A `ContextDelta` / `create_context_bridge` APIs to test Delta and Bridge dependency paths.
- Added: `docs/research/fixtures/multi-sentence-context-lineage-adapter-v0.1.json` — derived test manifest only; no new source Dialogue content.
- Added: `.github/workflows/ecp-mc-3e-tests.yml` — focused Context lineage tests, complete ECP-MC research tests and full repository regression.

**Capability and interface:**
- `ContextLineageDependency` accepts `kind`, exact `reference_id`, exact `revision`, and the Evidence IDs that depend on the Context record.
- A `CONTEXT_DELTA` must identify one or more dependent Evidence records.
- A `CONTEXT_BRIDGE` must explicitly declare `reference_only=True` when it has no Evidence IDs; that mode creates an Article metadata dependency only and does not assert event continuity or transfer Context Items. A content-carrying Bridge must use `reference_only=False` and identify the exact dependent Evidence IDs.
- The Article Dependency Adapter creates source nodes as `CONTEXT_DELTA:<id>@<revision>` and `CONTEXT_BRIDGE:<id>@<revision>`. Delta edges point to dependent Evidence and propagate through Claim → Sentence → Paragraph → Section → Article. Reference-only Bridge edges point directly to the Article metadata node.
- A source change must include the exact old revision and a distinct new revision. Missing, mismatched or unrelated references fail closed.

**Concrete example — CI-verified behavior:**
```text
Input:
  CONTEXT_DELTA: MC-D01-S00 -> MC-D01-S01
  canonical 3B snapshots: generated from source fixture snapshots MC-D01-S00 -> MC-D01-S01\n  revision: <delta-content-sha256>
  evidence_ids: [Evidence records selected from MC-D01]

Expected:
  dependent MC-D01 Evidence / Claims / Article descendants -> STALE_REVIEW_REQUIRED
  unrelated MC-D02 and MC-D03 sentence branches -> FRESH

Input:
  CONTEXT_BRIDGE: MC-3E-CB-REFERENCE-ONLY-TEST
  type: REFERENCE_ONLY
  selected Context Items: []
  knowledge transfer: NONE

Expected:
  Article metadata dependency -> STALE_REVIEW_REQUIRED when Bridge revision changes
  no Claim/Evidence dependency or cross-Dialogue continuity is inferred
```

**Evidence status:** CI verified on commit `940bc74d44b44a652351978bcf080215e8befad3`. The focused Article Dependency suite passed 16 tests; the complete ECP-MC Research Core passed 321 tests with 0 failures and 9 expected skips; full repository regression passed 187 tests with 0 failures and 1 optional GiNZA skip; 3A/3B and 3C regression workflows passed on this code head. The isolated 3D workflow passed on the preceding code head, and the latest 321-test ECP-MC suite reran the interoperability test module. The documentation-only head `88e8259c8858e2f60c1a4b3da96dea53a366ce02` passed 3E run #47058138075 (16 focused, 321 Research, 187 repository) and 3A/3B run #47058137956 (321 Research). A subsequent documentation-only head `3109b5644e67168732f3b5e83af0a5fca24ce544` also passed 3E run #47058403428 (16 focused, 321 Research, 187 repository) and 3A/3B run #47058403343 (321 Research). The Bridge case is a test-only 2A object built from canonical snapshots produced by the existing 3B projection. It validates API interoperability and dependency tracking only. It does not close the separate requirement for an actual reviewed Context Bridge carrying selected Context Items.

## 13. Architecture and protected boundaries

- All 3E runtime code belongs under `src/research/ecp_mc/article/`.
- 3A Composition, 3B Dialogue/Context, 3C UI and 3D Exchange are read-only dependencies.
- Use existing 3A/3B contracts and APIs; do not duplicate Context lifecycle, event-state semantics, participant knowledge, referent resolution or source revision logic.
- No change to canonical exchange models or 3D adapters.
- No UI, Streamlit page, editor application, HTTP API, plugin, network transport, database, filesystem persistence, cloud sync, end-user download/export, publication workflow or production adapter.
- No global dependency changes; use the existing research environment and pinned dependencies.
- No changes to the original Pilot Fixture v0.1, source Dialogue text, source review files or protected app/gameplay paths. The sole fixture-directory exception is the Project Owner-approved derived manifest `docs/research/fixtures/multi-sentence-context-lineage-adapter-v0.1.json`; it is test metadata only and must not be treated as source Dialogue content.
- No Sentence Engine, Dictionary Engine, Player Data, Scenario, login, score or gameplay integration.
- No external corpus import, license bypass or external data acquisition.
- No merge to main, deployment, production integration or public release. CI/test evidence remains internal project evidence.

### Protected/read-only areas

At minimum, the following remain read-only:
- all existing 3A and 3B implementation and public contracts;
- all 3C UI implementation and tests;
- all 3D exchange implementation, tests, workflow and acceptance records;
- all existing `docs/research/fixtures/**` files, except the single newly added derived test manifest `docs/research/fixtures/multi-sentence-context-lineage-adapter-v0.1.json`;
- existing ECP-MC contracts, review policies and source/license audit;
- existing application/gameplay files and all unrelated repository files.

The final implementation diff must be compared against the authorized baseline and contain only allowlisted paths.

## 14. CI and verification protocol

A separately authorized implementation must:
- run focused ECP-MC-3E tests;
- run 3A/3B regression;
- run 3C UI regression;
- run 3D regression;
- run full repository regression;
- report exact Python/runtime/dependency versions and actual commands;
- provide exact changed-file comparison against the authorized baseline;
- map every MC-26–MC-28 and MC-35–MC-39 requirement and O-07/O-08 invariant to tests/evidence;
- include deterministic repeatability, source immutability, stale propagation and fault-case results;
- report all skips, failures, limitations and unresolved findings;
- use a branch-scoped workflow and retain CI artifacts for internal audit.

No test count or CI success may be claimed before the corresponding workflow actually runs and is inspected.

## 15. Stop conditions and scope amendment triggers

Stop work and return to the Project Owner if:
- the existing fixture is missing, changed unexpectedly, or no longer carries the declared AI-generated / Research-only classification;
- source identity/revision or required provenance metadata is missing or contradictory; unavailable original external references alone do not block the approved internal Research-only scope;
- deterministic rules cannot preserve the required proposition;
- an LLM/AI call appears necessary to complete the requested transformation;
- a required feature cannot fit the allowlist;
- a 3A/3B API change or 3D exchange change appears necessary;
- a new dependency, persistence layer, UI or external source is required;
- Context lineage is missing or ambiguous;
- a source status or linguistic dimension would need promotion;
- an acceptance test cannot be met without weakening an invariant.

No silent scope expansion is permitted.

## 16. Separate implementation authorization record

**Project Owner decision recorded 2026-12-03:**
- Authoring = deterministic.
- Source = existing fixture(s) only.
- Article scope = Paragraph + Section + Short Article.
- 3D exchange = separate.

**Design decision:** `DESIGN_CLOSED`.

**Owner clarification recorded after Design Gate:** ECP-MC-3E is an internal foundation for managing and transforming records between internal systems. References to exchange/import/export in 2C/3D mean system-to-system interoperability only. End-user content delivery, downloadable exports and publication are separate product concerns and are not 3E goals or implicit future requirements. The 2C Section 10 and MC-40 wording is clarified accordingly.

**Additional Project Owner decisions recorded 2026-12-03:**
- Existing Pilot Fixture creator: ChatGPT (AI-generated), based on source material previously documented with references that cannot currently be located.
- Original references: unavailable / unverified; retain this disclosure. The Project Owner accepts the fixture for internal Research-only use under its AI-generated classification; this does not authorize external distribution, publication or player-facing/product use. Do not relabel the fixture as human-authored or source-verified.
- Short Article maximum: 400 Unicode extended grapheme clusters, governed by Policy v1.0 at `docs/research/short-article-length-policy-v1.0.md`.

**Source eligibility for internal Research-only scope:** `ACCEPTED_BY_PROJECT_OWNER`.

**Implementation authorization:** `GRANTED` — the Project Owner explicitly approved ECP-MC-3E implementation on 2026-12-03 and accepted this package's exact allowlist and constraints.

**Scope amendment approval — 2026-12-03:** The Project Owner explicitly approved the next implementation step to add a new derived Context lineage test manifest while preserving Pilot Fixture v0.1 unchanged, and to implement/test Context Delta and Context Bridge dependency references within the 3E Article model and Dependency Adapter. This amendment does not authorize synthetic source Dialogue content, a Bridge that claims shared event continuity, 2A/3A/3B/3C/3D changes, MC-40, UI, persistence, external corpus, or publication.

**Authorization record — 2026-12-03:** The Project Owner's explicit instruction, “ขออนุมัติ3E ทำทีละขั้นตอนเริ่มได้”, grants implementation authorization and accepts the exact file allowlist and protected boundaries in this package. The authorization baseline is branch HEAD `da456c49babce738d7966724a90fd53389a022ef`; implementation changes must be limited to the allowlist and compared against this baseline. All commits must use the PASTA GitHub account (`rex3981`).

The provenance clarification and length-policy decision alone did not constitute implementation authorization; the explicit Project Owner instruction above does. Work must proceed in verified stages. If any expected outcome cannot be achieved without weakening an invariant or exceeding scope, stop rather than claim success.

**Current status:** `AUTHORIZED — IMPLEMENTED AND CI VERIFIED; ACCEPTANCE SIGN-OFF PARTIAL`. The in-memory end-to-end composition pipeline, 400-EGC runtime gate, dependency invalidation, exact Traceability Audit and structural Review gate are implemented within the authorized allowlist. Context Delta and test-only REFERENCE_ONLY Bridge dependency paths are now CI-verified. Remaining acceptance gaps are reviewed Context Bridge transfer/continuity evidence, human/linguistic review and final owner acceptance. No approval, publication, production deployment or MC-40 exchange compatibility is implied.
