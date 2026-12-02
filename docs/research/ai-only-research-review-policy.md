# AI-Only Research Review Policy for ECP Multi-Sentence Composition Pilot

**วันที่อนุมัติแนวทาง:** 2026-12-02  
**สถานะ:** PROJECT-OWNER AUTHORIZED RESEARCH POLICY  
**Applies to:** ECP-MC Pilot v0.1 and isolated research artifacts only

## 1. Purpose

เมื่อไม่มีผู้ช่วยตรวจภาษามนุษย์ Project Owner อนุญาตให้ใช้ AI-assisted review เป็นขั้นตอนวิจัยต่อเนื่องได้ เพื่อไม่ให้การเตรียมข้อมูลและการตรวจโครงสร้างหยุดชะงัก นโยบายนี้เป็นการอนุญาตให้ทำงานวิจัย ไม่ใช่การรับรองความถูกต้องของภาษาญี่ปุ่น

## 2. Explicit status model

| Status | Meaning | Permitted use |
|---|---|---|
| `NEEDS_REVIEW` | ยังไม่มีผล review ที่บันทึก | Draft only |
| `AI_REVIEWED_RESEARCH_ONLY` | AI ได้วิเคราะห์ตามขอบเขตและบันทึกข้อจำกัด/แหล่งอ้างอิง | Isolated research, structural experiments, internal test fixtures |
| `HUMAN_REVIEWED` | มีผู้ตรวจภาษามนุษย์และบันทึกผลรายมิติ | Only within the exact human-reviewed scope |
| `APPROVED_FOR_LEARNING` | ได้รับการอนุมัติแยกต่างหากสำหรับการใช้งานการเรียนรู้ | Only the explicitly approved release/use |

These statuses are not interchangeable. AI review must never be labelled or implied as human review or linguistic approval.

## 3. Four independent linguistic dimensions

Every Turn is reviewed across Grammar, Naturalness, Context and Meaning independently.

- An AI review record may describe observations, confidence, evidence and unresolved issues.
- The dimension status remains `Unverified` unless an explicitly authorized status policy defines another non-approval research annotation.
- This policy does not allow AI to assign Good, Acceptable or Needs improvement as authoritative evaluation labels.
- A dimension cannot inherit another dimension's assessment.
- Contextual plausibility does not prove grammar; grammatical well-formedness does not prove naturalness or task fit.

## 4. What AI-only review authorizes

- Review all Candidate Patterns and Utterance Segments.
- Check reconstruction, source references, IDs, punctuation separation and schema consistency.
- Prepare non-destructive correction proposals and fixture design notes.
- Draft a Character Token Blueprint from the reviewed research fixture, preserving every source instance and provenance.
- Create deterministic research-only test inputs and test plans.
- Research external linguistic, Unicode and technical references and cite them.

## 5. What remains prohibited

- Marking any dimension Good, Acceptable, Needs improvement, Human Reviewed or Approved solely from AI output.
- Treating Candidate Patterns as an exhaustive grammar or Accepted Answer list.
- Treating implied willingness, proposal, acceptance, commitment and confirmation as the same Context status.
- Inventing missing spatial, temporal or participant-knowledge facts to make a dialogue appear coherent.
- Releasing AI-reviewed material as player-facing content, official JLPT material, benchmark gold data or production answer evidence.
- Importing external corpora without ECP-1 source/license clearance.
- Bypassing RG-10, contract approvals, file allowlists or implementation authorization.

## 6. Fixture correction policy

Original human-authored utterances and their provenance are immutable source evidence. Proposed corrections must be stored separately. A metadata clarification may be made only when it narrows the stated objective to what the existing dialogue actually demonstrates; it must not silently add a new event or claim.

For unresolved context:
- retain the original text;
- record the missing evidence;
- use conservative status semantics;
- do not mark an unanswered or unsupported proposition as confirmed.

## 7. Gate consequences

- RG-02 may be marked `AI_REVIEWED_RESEARCH_ONLY` when the required AI review artifacts and structural checks are complete.
- RG-02 is not Human Review and does not create `HUMAN_REVIEWED` or `APPROVED_FOR_LEARNING`.
- RG-03 may produce a draft Character Token Blueprint from AI-reviewed research material. The Blueprint remains `AI_REVIEWED_RESEARCH_ONLY` and requires Project Owner approval before implementation.
- MC-1 / MC-2A/B/C/D design approvals remain separate.
- ECP-1 source/license clearance remains separate.
- ECP-MC-3 code implementation requires explicit authorization after the applicable design and safety gates.

## 8. Required audit trail

Each review record must identify:
- fixture and revision;
- exact Turn, Pattern and Segment scope;
- review date and method;
- references consulted;
- per-dimension observations without false approval;
- unresolved findings and proposed changes;
- structural validation results;
- reviewer type: AI;
- status: `AI_REVIEWED_RESEARCH_ONLY`.

**Non-negotiable principle:** AI review is a way to continue research responsibly when no human language reviewer is available. It is not a substitute label for human expertise, nor a shortcut to production approval.
