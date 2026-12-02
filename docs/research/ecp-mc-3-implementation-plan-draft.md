# ECP-MC-3 — Isolated Implementation Plan (Draft / Not Authorized)

**วันที่จัดทำ:** 2026-12-02  
**Workstream:** Japanese Example Corpus Pipeline — Multi-Sentence Composition  
**Branch:** `study/japanese-example-corpus-pipeline`  
**สถานะ:** Implementation plan prepared for review; **NO CODE IMPLEMENTATION AUTHORIZED**  
**Depends on:** MC-1, MC-2A, MC-2B, MC-2C, MC-2D, RG-01–RG-10, ECP-1 source/license gate

---

## 1. Executive recommendation

เตรียม ECP-MC-3 เป็นการพัฒนาแบบแยกชั้น โดยเริ่มจาก deterministic Composition Core และ Dialogue Session ก่อน UI และก่อน Engine Interoperability / Article Transformation runtime

**ไม่ควรเริ่มทำทุกระบบพร้อมกัน** เพราะ MC-1–MC-52 ครอบคลุมความรับผิดชอบหลายโดเมน ได้แก่ Character Composition, Context/Continuity, Engine Exchange และ Dialogue-to-Article ซึ่งมีความเสี่ยงและ dependency ต่างกัน

ลำดับที่แนะนำ:

1. บันทึกผล F-01–F-07 และกำหนด internal learner-level rubric; คงข้อจำกัดที่ยังไม่มีหลักฐาน
2. ได้รับ explicit approval ของ MC-1 และ MC-2A/B/C/D
3. ใช้ AI-only Research Review Policy; สร้างได้เฉพาะ AI_REVIEWED_RESEARCH_ONLY fixture/blueprint และคงทุก dimension เป็น Unverified
4. ทำ deterministic Composition Core + Dialogue Session ใน isolated research package
5. ทดสอบ Core และ Context โดยไม่ใช้ external corpus
6. สร้าง isolated research UI หลัง Core ผ่าน tests
7. แยก MC-2B Engine Adapter และ MC-2C Article Transformation เป็น milestone ถัดไป ไม่รวมเป็น runtime ก้อนเดียว

เอกสารนี้เป็นแผนเสนอเท่านั้น ไม่ใช่การอนุมัติให้เริ่มเขียนโค้ด

---

## 2. Preconditions and open gates

| Gate / decision | Current state | Required before relevant implementation |
|---|---|---|
| RG-01 Turn semantics | APPROVED | ใช้ one communicative contribution per Turn; multiple explicit Segments allowed |
| RG-02 Japanese linguistic/context review | AI_REVIEWED_RESEARCH_ONLY | AI review completed under Project Owner-authorized research policy; no Human Review; all dimensions remain Unverified |
| RG-03 Character Token Blueprint | APPROVED_FOR_RESEARCH_ONLY — runtime/player-facing use NOT APPROVED | Provisional research blueprint generated; source roles and EGC conformance remain open; not a runtime token bank |
| RG-04 dependency invalidation | APPROVED | dependency-intersection; uncertain impact = STALE_REVIEW_REQUIRED |
| RG-05 persistence | APPROVED | in-memory/transient Pilot only |
| RG-06 mode switching | APPROVED | switch only before LEARNER_CONFIRMED; preserve IDs/multiplicity/order/punctuation |
| RG-07 Unicode EGC | APPROVED | UAX #29; pin Unicode/segmentation version; Japanese golden tests |
| RG-08 prompt language | APPROVED | Thai instructions; Japanese learner output; English gloss optional |
| RG-09 isolated entry point | APPROVED | no edits to existing app/gameplay entry points |
| RG-10 source/license | NON-NEGOTIABLE | no external corpus import before ECP-1 gate |
| MC-1 contract | APPROVED WITH CONDITIONS — design baseline only | implementation requires separate explicit authorization |
| MC-2A Context | APPROVED WITH CONDITIONS — design baseline only | implementation requires separate explicit authorization |
| MC-2B Interoperability | APPROVED WITH CONDITIONS — design baseline only | implementation requires separate explicit authorization |
| MC-2C Article Transformation | APPROVED WITH CONDITIONS — design baseline only | implementation requires separate explicit authorization |
| MC-2D Composition Core | APPROVED WITH CONDITIONS — design baseline only | implementation requires separate explicit authorization |
| Fixture F-01–F-07 | Resolution register created | F-01 metadata clarified; F-02 route accuracy remains Unverified; F-03–F-07 annotated/resolved to documented extent |

**สำคัญ:** AI-only review อนุญาตเฉพาะ research-only work; ไม่ใช่ Human Approval, linguistic approval หรือ player-facing release

---

## 3. Proposed milestone breakdown

### ECP-MC-3A — Composition Core (first implementation candidate)

**Goal:** จัดการ Character Token instances และการประกอบข้อความแบบ deterministic โดยยังไม่มี UI และไม่มี external corpus

Responsibilities:
- โหลด Research Fixture แบบ read-only และ validate schema/version
- แยก Character Token instance identity ออกจาก grapheme text
- รักษา multiplicity ของ grapheme ซ้ำ
- เก็บ punctuation เป็น element แยก
- รองรับ SOURCE_POOL, WORD_GROUP, SENTENCE_SEQUENCE
- รองรับ Word-first และ Sentence-first ด้วย inventory เดียวกัน
- group/ungroup โดยไม่ clone/delete Token instances
- mode switching ตาม RG-06 โดยไม่สูญเสีย ID/order/punctuation
- reconstruct utterance จาก ordered instances + punctuation
- validate completeness, duplicate placement, missing instance, invalid reference และ illegal state transition
- ส่ง normalized output contract เดียวกันทั้งสอง mode

**Test scope:** MC-01–MC-07, MC-41–MC-50, MC-51 (เมื่อมี multi-segment Pattern ที่ผ่านเงื่อนไขการใช้ทดสอบ)

**ข้อห้าม:** ห้ามสร้าง Character Token Blueprint/Inventory จาก Pattern ที่ยัง NEEDS_REVIEW หรือ raw corpus; หากยังไม่มี approved blueprint ให้ทดสอบเฉพาะ synthetic technical fixtures ที่ไม่มีสถานะเป็น linguistic answer benchmark

### ECP-MC-3B — Dialogue Session and Context Core

**Goal:** เก็บ Turn History และ Context State แยกจาก transcript โดยไม่สร้าง persistent Player Data

Responsibilities:
- transient Dialogue Session
- Turn lifecycle และ immutable learner submission history
- Context Item / Status Event / Snapshot / Delta
- Participant Knowledge แยกจาก transcript และ visibility
- actor, recipient, scope, delivery, acknowledgement, evidence
- Turn dependencies และ selective staleness
- distinguish `LEARNER_CONFIRMED` from Context Item `CONFIRMED`
- distinguish `PROPOSED`, `ACCEPTED`, `DECLINED`, `ANSWERED`, `ASSERTED`
- mark unknown or unreviewed evaluation dimensions as Unverified
- support explicit Segment-level provenance for Context Status Events

**Test scope:** MC-08–MC-18, MC-19–MC-25, MC-52

**ข้อห้าม:** ห้ามถือว่าการส่งข้อความถึงผู้รับแปลว่าผู้รับเชื่อ/ยอมรับ; ห้ามแปลง PROPOSED เป็น CONFIRMED โดยอนุมาน; ห้ามเปลี่ยน learner confirmation เป็น linguistic approval

### ECP-MC-3C — Isolated Research UI

**Goal:** ทำให้ผู้เรียนทดลองสร้างหลาย Turn ได้จริงหลัง Core ผ่าน deterministic tests แล้ว

ข้อเสนอ:
- ใช้ Streamlit เป็นตัวเลือกแรกได้ เพราะ dependency มีอยู่แล้วใน repository แต่ต้องแยก entry point และ UI state ของ ECP ออกจากแอปเดิม
- entry point ที่เสนอ: `research_apps/ecp_mc_app.py`
- UI ใช้ Composition Core/Dialogue Session API เท่านั้น ไม่ฝัง business logic ใน Streamlit callbacks
- แสดง Dialogue History, current Turn, Character Source Pool, Word-first/Sentence-first, punctuation, assembled utterance, four-dimension Unverified statuses และ context snapshot summary
- ไม่มี login, persistent score, player profile, multiplayer, external AI evaluation หรือ database
- การ reset session ต้องล้าง transient state อย่างชัดเจน และไม่เขียนทับ fixture

**Test scope:** UI interaction tests ที่ครอบคลุม Core scenarios; ไม่เพิ่ม semantics ใหม่ที่ไม่มีใน contract

**ข้อห้าม:** ห้ามแก้ `app.py`, `gameplay_test_app.py`, `prototype_app.py` หรือหน้า Gameplay Test Lab เดิม

### ECP-MC-3D — Interoperability Prototype (separate authorization)

**Goal:** ทดลอง Adapter Manifest, capability negotiation, connect/disconnect/replace/reconnect และ Canonical Exchange Package

**Test scope:** MC-29–MC-34

ต้องทำเป็น milestone แยก เพราะการ import/export มีความเสี่ยงต่อ identity, provenance, data loss, conflict, migration และ review status

**ข้อห้าม:** validate-only เป็น default; conflict abort by default; ห้าม destructive overwrite; ห้าม auto-promote NEEDS_REVIEW/UNVERIFIED เป็น APPROVED; ห้ามเชื่อม production engines โดยไม่มี explicit approval

### ECP-MC-3E — Dialogue-to-Article Research Prototype (separate authorization)

**Goal:** ทดลอง Evidence Ledger, Claim/Evidence graph และ transformation lineage จาก Dialogue ที่มี source/review status ชัดเจน

**Test scope:** MC-26–MC-28, MC-35–MC-40

ต้องรอ:
- MC-2A Context provenance พร้อมใช้
- MC-2B exchange semantics ผ่าน review
- source eligibility/license review
- fixture/turn ที่ใช้เป็น evidence มี review status ที่เหมาะสม

**ข้อห้าม:** ห้ามสร้าง factual claim จาก unsupported evidence; ห้ามยกระดับ PROPOSED เป็น CONFIRMED; ห้ามเขียน independent dialogues ให้เป็นเหตุการณ์เดียวกันโดยไม่มี Context Bridge; ห้ามเผยแพร่บทความจาก draft fixture

---

## 4. Proposed isolated file allowlist

รายการนี้เป็นขอบเขตไฟล์ที่เสนอสำหรับ ECP-MC-3A/3B เท่านั้น ยังไม่ใช่คำสั่งให้สร้างไฟล์

### 4.1 New source package

```
src/
  research/
    ecp_mc/
      __init__.py
      fixture_loader.py
      fixture_validator.py
      models/
        __init__.py
        character_token.py
        punctuation.py
        pattern.py
        turn.py
        dialogue.py
        context.py
        evaluation.py
      grapheme_segmenter.py
      token_inventory.py
      composition_workspace.py
      composition_operations.py
      utterance_reconstructor.py
      dialogue_session.py
      context_engine.py
      dependency_tracker.py
      evaluation_contract.py
      validation.py
```

### 4.2 New tests

```
tests/
  research/
    ecp_mc/
      test_fixture_loader.py
      test_fixture_validator.py
      test_grapheme_segmenter.py
      test_token_inventory.py
      test_composition_workspace.py
      test_composition_operations.py
      test_utterance_reconstructor.py
      test_dialogue_session.py
      test_context_engine.py
      test_dependency_tracker.py
      test_evaluation_contract.py
      test_mc_integration.py
```

### 4.3 UI — later and isolated

```
research_apps/
  ecp_mc_app.py
```

### 4.4 Existing fixture/doc sources

- Read `docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json` as read-only source until a separately reviewed fixture revision is approved.
- Keep all research documentation under `docs/research/`.
- Do not copy raw external corpus files into the package.
- Do not add a new database or persistent storage.

### 4.5 Explicitly excluded files and systems

ห้ามแก้/เพิ่ม dependency ในระบบต่อไปนี้ใน milestone แรก:

- `app.py`
- `gameplay_test_app.py`
- `prototype_app.py`
- existing `src/game/` gameplay modules
- Scenario v1 JSON/model/validator
- SentenceData v2 / Sentence Engine / SentenceValidator
- Dictionary Engine
- CTF / World / pickup / collision / token lifecycle
- Player Data / login / persistent progress
- `data/jitendex.db` (ห้ามใช้และห้ามรวมใน transfer)
- CT-5
- existing requirements unless a dependency decision is separately approved

Any need to touch a file outside this allowlist requires a written scope change and explicit owner approval before editing.

---

## 5. Unicode EGC implementation research decision

RG-07 has approved UAX #29 Extended Grapheme Clusters, but no implementation library has been selected.

Repository observation:
- Current `requirements.txt` includes Streamlit, pandas, SudachiPy, SudachiDict, GiNZA and ja_ginza.
- No dedicated grapheme segmentation dependency is currently declared.

Research observations:
- Unicode Consortium UAX #29 is the normative segmentation specification: https://www.unicode.org/reports/tr29/
- Python standard `re` does not provide the `\X` grapheme-cluster matcher; third-party regex implementations may provide it.
- `uniseg` documents Unicode 16.0 support and conformance tests: https://pypi.org/project/uniseg/
- `grapheme` historically documents Unicode 13.0 support: https://pypi.org/project/grapheme/
- The `graphemeu` fork reports Unicode 17.0 support: https://github.com/timendum/grapheme
- The current Unicode annex is newer than some candidate library data versions, so package feature claims alone are not sufficient.

**Recommendation:** In the first technical spike, compare candidate libraries against the exact Unicode version pinned for the project and the official GraphemeBreakTest data for that version. Prefer a maintained implementation that can state its Unicode data version and pass the official conformance test. Do not choose a library solely because it can split common kana/kanji examples. Do not add a dependency to global `requirements.txt` until this comparison and scope approval are complete.

Japanese-focused golden cases should include:
- ordinary Hiragana/Katakana/Kanji
- small kana (ゃゅょっ)
- prolonged sound mark (ー)
- combining dakuten/handakuten sequences where applicable
- half-width kana and combining marks
- punctuation kept outside Character Token inventory
- duplicate grapheme instances
- empty string / isolated combining mark / malformed input policy
- Unicode normalization policy (preserve source sequence unless normalization is explicitly defined; never silently rewrite source text)

---

## 6. Test execution and acceptance plan

### Gate A — Static contract and fixture validation

- fixture JSON parses
- required IDs are unique in their declared scopes
- all Turn references resolve
- all Pattern/Segment references resolve
- Segment sequence reconstructs exact utterance
- Context Status Events reference valid Turn/Pattern/Segment
- snapshots and participant knowledge references resolve
- all draft/review statuses remain unchanged
- no raw corpus or Jitendex dependency is loaded

### Gate B — Composition Core

- MC-01–MC-07
- MC-41–MC-50
- MC-51

Pass conditions:
- identity and multiplicity preserved
- punctuation independent
- grouping does not clone/delete
- mode parity produces identical normalized output
- mode switching preserves representable state
- ambiguous grouping requires explicit learner choice
- incomplete state remains editable and is not wrong
- EGC segmentation passes official conformance + Japanese golden tests

### Gate C — Dialogue and Context

- MC-08–MC-18
- MC-19–MC-25
- MC-52

Pass conditions:
- confirmed learner submissions remain in ordered history
- Transcript, Dialogue State, Participant Knowledge are distinct
- context state transition uses source evidence and actor/scope
- recipient delivery does not imply belief
- question ANSWERED, proposal ACCEPTED/DECLINED and learner confirmation remain distinct
- only dependent downstream nodes become stale
- uncertain dependency impact becomes STALE_REVIEW_REQUIRED
- unknown language evaluation remains Unverified

### Gate D — UI

- each Core operation reachable through isolated UI
- reset does not persist player data
- no UI callback duplicates business logic
- no existing app entry point is modified
- Thai instructions and Japanese output are separated
- accessible current-turn and dialogue-history views

### Gate E — Interoperability (separate authorization)

- MC-29–MC-34
- round-trip preserves IDs, mappings, multiplicity, provenance and review status
- validate-only does not mutate destination
- conflict abort is non-destructive
- loss report identifies unsupported fields
- import/export is idempotent or reports non-idempotent transformations

### Gate F — Article Transformation (separate authorization)

- MC-26–MC-28 and MC-35–MC-40
- each factual claim traces to source span and revision
- context-dependent claim traces to Context Item/Event/Snapshot/Bridge and participant knowledge when applicable
- unsupported claims do not enter final draft
- proposal is not promoted to confirmed
- independent dialogues remain independent absent bridge evidence
- revisions stale only affected descendants

### Full-suite guard

After each implementation milestone:
- run targeted ECP-MC tests
- run the complete existing repository test suite
- verify protected files have no diff
- verify no new external corpus, `jitendex.db`, Player Data or production integration was introduced
- report exact test command, pass/fail/skip counts and changed-file list

---

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| AI review mistaken for Human Approval | Unverified Japanese becomes benchmark | Keep AI_REVIEWED_RESEARCH_ONLY separate from Human Approval; preserve Unverified dimensions |
| D01 objective/state mismatch | False claim that plan is agreed | F-01 metadata clarified; do not claim mutual time confirmation |
| D02 route evidence missing | Context evaluator validates an unsupported answer | F-02 route accuracy remains Unverified; do not invent spatial evidence |
| D03 indirect refusal over-interpreted | Incorrect Context Item transition | Store pragmatic inference and evidence separately |
| N5 label overclaimed | Misleading learner-level promise | Use internal level rubric; cite JLPT official policy accurately |
| Grapheme library version mismatch | Character inventory splits visible units incorrectly | Pin Unicode version; run official conformance tests |
| Token deduplication | Loss of repeated characters | Use unique instance IDs and multiset tests |
| Mode switching loses grouping | Learner work destroyed | preserve IDs and require explicit resolution for ambiguous grouping |
| Context leakage | Participants inherit knowledge without evidence | explicit Participant Knowledge and bridge semantics |
| Over-invalidation | Unrelated article content becomes stale | dependency-intersection |
| Under-invalidation | Stale derived content remains trusted | uncertain impact => STALE_REVIEW_REQUIRED |
| Import overwrite | Data/provenance loss | validate-only default; abort conflicts |
| Production coupling | Existing game regressions | isolated package, tests and entry point |
| Corpus license ambiguity | Rights breach | ECP-1 gate before acquisition/import |

---

## 8. Exit criteria for ECP-MC-3A/3B

Implementation may be considered complete only when:
- all applicable MC tests pass
- deterministic reconstruction and mode parity are proven
- Context State and Participant Knowledge remain distinct
- review statuses are not promoted by technical success
- all fixture references and provenance resolve
- EGC version is pinned and conformance-tested
- no protected files changed
- no external corpus or Jitendex data was added
- all existing repository tests pass
- manual test report records known limitations and unresolved language approvals

**Technical success does not approve the linguistic fixture.** A successful Core test can prove that the system preserves and reconstructs the supplied draft; it cannot prove that the draft is natural, contextually correct or suitable as a learning benchmark.

---

## 9. Current recommendation / authorization boundary

**Prepared:** AI linguistic/context review; structural verification; draft milestone plan; proposed file allowlist; test gates and risk register.

**Still open:**
- Project Owner approval of the AI research Blueprint and any future Human Review if available
- RG-03 Blueprint owner approval, source-role assignment and Unicode conformance
- F-01 objective metadata clarification (completed; time remains PROPOSED)
- F-02 route-to-station accuracy (Unverified; not required for response-semantics research)
- explicit MC-1 and MC-2A/B/C/D review/approval
- ECP-1 source/license gate
- exact EGC library and Unicode version decision
- explicit authorization to begin ECP-MC-3A implementation

Until these are resolved, the correct state is **RESEARCH AND PLANNING COMPLETE FOR THIS PASS — IMPLEMENTATION BLOCKED**.

No code, UI, runtime, importer/exporter, Article Engine, external corpus acquisition, game integration, merge or deployment is authorized by this document.


## 10. ECP-1 Source / License Research Update — 2026-12-02

The refreshed source decision record is [ECP-1 Source and License Audit](ecp-1-source-license-audit-2026-12-02.md).

The initial Pilot should remain human-authored only. Tatoeba CC0 Japanese records are the preferred conditional external candidate for a future acquisition phase; JESC remains on hold pending exact license identification; BCCWJ extracted text and CSJ “Analog of CSJ” records must not be treated as freely reusable player-facing examples.

This update does not authorize corpus download, import, embedding, or redistribution. RG-10 remains a hard gate.


## 11. Superseding Research Status — 2026-12-02

The Project Owner has authorized the [AI-Only Research Review Policy](ai-only-research-review-policy.md). This supersedes the earlier planning assumption that RG-02 must remain blocked solely because a human language reviewer is unavailable.

Completed:
- RG-02 AI review of 9 Turns / 13 Patterns / 15 Segments under `AI_REVIEWED_RESEARCH_ONLY`;
- Pilot fixture metadata and pragmatic annotations, preserving all Japanese source utterances;
- [F-01–F-07 Resolution Register](multi-sentence-pilot-research-resolution-register-2026-12-02.md);
- [Internal N5-Compatible Target Rubric](ecp-internal-n5-compatible-target-rubric.md);
- [Provisional Character Token Blueprint](fixtures/multi-sentence-character-token-blueprint-v0.1.json): 177 Character Token instances, 24 punctuation instances, exact reconstruction of all 13 Patterns and 15 Segments.

Important limitations:
- F-02 route-to-station accuracy remains Unverified; no spatial fact was invented.
- Unicode 18.0.0 is the proposed target, not a completed implementation lock; official GraphemeBreakTest has not yet been run against the selected runtime/library.
- source roles REQUIRED / ALTERNATIVE / DECOY remain unassigned pending task-specific blueprint review.
- punctuation house style remains open.
- all four language dimensions remain Unverified; no Human Review or player-facing approval is claimed.

**Current status (updated 2026-12-02):** RG-02 = AI_REVIEWED_RESEARCH_ONLY; RG-03 = APPROVED_FOR_RESEARCH_ONLY (runtime/player-facing use not approved); MC-1/MC-2A/B/C/D = APPROVED_WITH_CONDITIONS; ECP-1 external source/license clearance remains a separate open gate; ECP-MC-3 implementation is NOT AUTHORIZED.


### Blueprint validation evidence

The [Character Token Blueprint Structural Validation Report](character-token-blueprint-validation-report-2026-12-02.md) records unique IDs, source provenance, separate punctuation, and exact reconstruction of all 13 Patterns and 15 Segments. It also keeps Unicode 18.0.0 conformance, role assignment and approval as open requirements.


## Project Owner approval update — 2026-12-02

The Project Owner approved the MC Design Baseline with conditions and the Character Token Blueprint strictly for research-only use. This plan remains a draft plan for review, not implementation permission. No code, UI, runtime, importer/exporter, Article Engine or game integration is authorized. A separate explicit authorization is required before implementation, and ECP-1 remains an independent source/license gate.


## 12. O-01–O-15 Design Closure Update — 2026-12-02

The O-01–O-15 design questions are now **CLOSED_FOR_DESIGN** under the [O-01–O-15 Design Closure Decision Register](ecp-mc-o01-o15-closure-decision-register-2026-12-02.md). This resolves the design prerequisites sufficiently to prepare a separate implementation authorization decision.

The plan remains **DRAFT / NOT AUTHORIZED**. No source code, UI, runtime, importer/exporter, Article Engine, corpus acquisition/import or integration may begin from this status update. ECP-1 remains an independent hard gate. O-item runtime tests, Unicode conformance, source-role assignment and other evidence gates must be handled within their respective authorized milestones.

Any future authorization must specify the exact milestone(s), file allowlist, test scope and acceptance evidence. No protected game system, CT-5, merge or deploy is included.