# ECP-MC-3B — Dialogue Session and Context Core Progress Report

**Date:** 2026-12-02  
**Status:** ACCEPTED_FOR_RESEARCH_ONLY — 3B ACCEPTANCE GATE CLOSED  
**Research branch:** `study/japanese-example-corpus-pipeline`  
**Latest tested commit:** `34f976ee0c72f1f84779197fecfc132145f04c1e`

## เครื่องมือนี้ทำอะไรได้ และตัวอย่างผลลัพธ์

**3B Dialogue Session and Context Core** คือเครื่องมือที่ทำให้ประโยคที่ประกอบขึ้นไม่เป็นเพียงข้อความแยกชิ้น แต่กลายเป็นบทสนทนาที่มี Turn, ผู้พูด, ผู้รับสาร, ลำดับการพูด และข้อมูลบริบทที่เปลี่ยนแปลงตามหลักฐาน

### ตัวอย่างผลลัพธ์จาก Pilot

ใน Dialogue `MC-D01`:

1. A พูด `明日、図書館へ行きませんか。` เพื่อชวน B ไปห้องสมุดวันพรุ่งนี้
2. Context บันทึกว่าแผนไปห้องสมุดเป็น `PROPOSED` ไม่ใช่ข้อเท็จจริงที่เกิดขึ้นแล้ว
3. B ตอบรับคำชวนและถามต่อเรื่องเวลา
4. มีการเสนอเวลา 10:00 แต่ข้อเสนอนี้ยังไม่ควรถูกเขียนว่าเป็นเวลาที่ตกลงยืนยันแล้ว จนกว่าจะมีหลักฐานการยืนยันที่เหมาะสม

เมื่อบันทึก Turn แล้ว 3B เก็บ Submission แบบ immutable แยกจากเหตุการณ์ที่ผู้เรียนกดยืนยัน และแยกสถานะของ Context Item ออกจากกัน จึงสามารถตรวจย้อนหลังได้ว่าใครพูดอะไร ข้อมูลใดเป็นข้อเสนอ ข้อมูลใดได้รับการตอบรับ และข้อมูลใดยังต้องตรวจสอบ

ตัวอย่างนี้มาจาก Pilot สำหรับ Research-only ซึ่งยังไม่ได้ผ่าน Human Linguistic Review; การแสดงสถานะบริบทไม่ได้รับรองความถูกต้องทางภาษา

### เมื่อนำไปเชื่อมกับเครื่องมืออื่น

- **3A → 3B:** รับผล Reconstruction ของ 3A เข้า Dialogue Session เป็น Turn Submission โดยเก็บข้อความ ลำดับ Segment ผู้พูด revision และ provenance
- **3B → 3C:** ส่ง Dialogue History และ Context Snapshot ให้หน้า Streamlit แสดง Turn, Speaker, Context Item, สถานะ และผลการ resolve referent เพื่อให้ผู้ทดลองตรวจสอบได้
- **3B → 3D:** ส่ง Dialogue, Turn, Segment, Context Item, Status Event, Snapshot, Bridge และ Knowledge Candidate ผ่าน Canonical Exchange Contract โดยคงสถานะและหลักฐานเดิม
- **3B → 3E ในอนาคต:** ใช้ Dialogue และ Context ที่เลือกเป็นแหล่งข้อมูลสำหรับสร้าง Paragraph หรือ Article ภายใน โดย 3E ต้องตรวจว่าข้อเสนอไม่ถูกเขียนเป็นข้อเท็จจริง และทุก Claim ย้อนกลับไปยัง Turn/Segment ได้

**ผลลัพธ์ที่คาดหวังเมื่อเชื่อมครบ:** ระบบสามารถเก็บบทสนทนาหลาย Turn พร้อมบริบทที่เปลี่ยนตามเหตุการณ์จริงได้ และเมื่อส่งข้อมูลไปยัง Engine อื่น ผู้รับยังแยกได้ว่าอะไรเป็นข้อเสนอ การตอบรับ การยืนยัน การปฏิเสธ หรือข้อมูลที่ยังไม่ชัดเจน

**ข้อจำกัดปัจจุบัน:** Context และ Dialogue Session เป็นข้อมูลชั่วคราวในหน่วยความจำ (in-memory) ไม่มีระบบบันทึกประวัติผู้เล่นลงฐานข้อมูลถาวร และการมี Context ไม่ได้หมายความว่าระบบเข้าใจความจริงทั้งหมดนอกเหนือจากหลักฐานที่ป้อนให้

## 1. Current evidence

Latest CI run: [Run #353](https://github.com/hinoki-jp/fixed1/actions/runs/46918788667)

| Item | Verified result |
|---|---|
| Branch | `study/japanese-example-corpus-pipeline` |
| Commit | `34f976ee0c72f1f84779197fecfc132145f04c1e` |
| Python | CPython 3.13.18 |
| Research dependency | exact `regex==2026.11.30` |
| Dependency check | PASS |
| `compileall` | PASS |
| ECP-MC research tests | **156 passed, 0 failed, 0 skipped** |
| Full existing repository tests | **187 passed, 0 failed, 1 skipped** (GiNZA model integration only) |
| Runtime dependencies for full suite | `regex==2026.11.30`, `SudachiPy==0.7.0`, `sudachidict-core==20261015` |
| Research artifact | ID `15627470139`; `sha256:5bf25b853014617c080c832c4eab8d0e3644bfa98384b9552f7b31847f8b3267` |
| Full-suite artifact | ID `15625678370`; `sha256:802ad2cc9ff232b713645d50a89fb75a4eb9f156694c3e9f1f9c5a438ffb9bb1` |
| Artifact inspection | Both artifacts downloaded; all 156 research results and full-suite summary/runtime/dependency records inspected |

The earlier 144-test result was an intermediate checkpoint only. Final 3B closure is based on the complete MC-08–MC-25/MC-52 matrix, O-01/O-02 invariant evidence and both successful Run #353 jobs.

## 2. Implemented 3B capabilities

### 2.1 Dialogue Session and submission history

- Transient in-memory Dialogue Session with explicit revision preconditions.
- One Turn represents one communicative contribution by one Speaker.
- Multiple Utterance Segments are explicit, ordered records; segment indexes may be sparse when the source explicitly says so.
- Learner submission stores a canonical immutable copy of the 3A ReconstructionResult, including workspace revision, assembled utterance, source references and construction history reference.
- Session validation rechecks the canonical JSON, hash, Turn/Speaker/revision metadata and exact reconstruction from the explicit Segments.
- Learner confirmation is a separate event; it does not mutate the immutable submission, Context Item lifecycle or four-dimension evaluation. Confirmation is rejected for a superseded Turn revision or a stale Turn awaiting dependency review.
- Restart creates a new empty transient Session; the old in-memory object and its snapshot remain unchanged. No persistence layer is introduced.

### 2.2 Context Engine and Participant Knowledge

- Context Items, ordered Status Events, deterministic Context Snapshots and Deltas are separate from Transcript and Dialogue Session history.
- A Context Item without a source Turn must explicitly set `initial_context=True`; initial Context Items cannot claim Turn/Pattern/Segment provenance.
- Snapshot identity is derived from canonical deterministic JSON and includes explicit policy version/inputs and content hash.
- Lifecycle statuses remain distinct: ASSERTED, PROPOSED, QUESTIONED, ANSWERED, ACCEPTED, CONFIRMED, DECLINED, RETRACTED, SUPERSEDED and UNRESOLVED.
- Dependency staleness remains a separate axis: CURRENT, STALE, STALE_REVIEW_REQUIRED and RECONFIRMED.
- Status Events preserve actor, action, target, scope, evidence, Turn/Pattern/Segment provenance and policy/review metadata.
- Follow-up Status Events must preserve exact source Turn and Pattern identity and use only source Segments belonging to the Context Item; when Segment provenance exists, the exact supporting Segment is mandatory.
- Delivery, acknowledgement, knowledge, belief, acceptance, confirmation and commitment remain separate participant-scoped states.
- Dependency invalidation uses dependency intersection; uncertain impact remains STALE_REVIEW_REQUIRED. Review resolution preserves prior lifecycle status and requires reviewer/evidence.

### 2.3 Context Bridge, Dialogue Thread and Branch

- Bridge creation requires explicit selection or exclusion for every Context Item in the exact source Snapshot.
- Bridge records pin exact source and target Dialogue revisions, Snapshot IDs and SHA-256 hashes.
- Bridge access requires the exact target Snapshot, recipient scope and a human-reviewed Bridge.
- Exact carry, summary transfer, participant handoff and reference-only semantics are distinct. Summary transfer requires an explicit source-mapped summary for each selected Item and preserves source status/provenance.
- Bridge creation/visibility does not mutate target Context or Participant Knowledge.
- Delivery and acknowledgement require separate evidence. The evidence projection never infers known, believed, accepted or confirmed from delivery/acknowledgement.
- Dialogue Branches pin an exact parent Dialogue revision and do not inherit Local Context implicitly.
- If a Bridge is attached to a Branch, its source must match the exact direct parent Dialogue/revision, and the Branch pins the Bridge's exact revision and content hash. A later Bridge revision does not silently change the Branch's historical reference.

### 2.4 Referent resolution and reusable knowledge

- Referent resolution uses only the exact supplied Context Snapshot and caller-authorized Context Item IDs; there is no Transcript fallback.
- Candidate lifecycle statuses are preserved in the resolution result; stale candidates require review, conflicting semantic values remain ambiguous, and DECLINED/RETRACTED/SUPERSEDED/UNRESOLVED candidates return NOT_CURRENT without a resolved value.
- Reusable Knowledge Candidates require examples from at least two distinct Dialogues, preserve exact source Snapshot hashes/status/evidence, and remain unapproved until human review.
- Reuse requires an approved Candidate and an exact target Snapshot. The reuse reference pins both Candidate hash and target Snapshot identity/hash.
- Reuse carries generalized content only; it does not copy event-specific dates, locations, participants or Local Context into the target Dialogue.

### 2.5 Alternative Pattern evidence

- Added an explicit Pattern Review Evidence model and exact Pattern/Dialogue/Turn/Segment matcher.
- A candidate is recognized as a reviewed alternative only when the exact source mapping matches and the relation is explicitly `alternative_draft` with human REVIEWED/APPROVED status, reviewer identity and evidence.
- AI_REVIEWED_RESEARCH_ONLY remains UNVERIFIED.
- Recognition of an alternative Pattern does not assign Grammar, Naturalness, Context or Meaning scores; all four dimensions remain Unverified.
- An integration test uses the actual Pilot alternative Pattern and verifies that it remains Unverified because no Human Review has occurred.

## 3. Key regression coverage in the 144-test suite

The suite includes tests for:
- immutable submission snapshots, exact Segment reconstruction, learner confirmation separation and transient restart;
- deterministic Context Snapshot hashes, policy inputs, event ordering, deltas and canonical payload integrity;
- distinct lifecycle and participant knowledge states;
- exact Turn/Pattern/Segment provenance on Status Events;
- dependency intersection, overlapping invalidation, upstream-first review, stale revision rejection and evidence-backed reconfirmation;
- explicit Bridge selection/exclusion, summary mapping, source/target Snapshot identity/hash, recipient scope and separate delivery/acknowledgement;
- no implicit knowledge/belief/acceptance promotion;
- isolated Branches, exact parent revisions, Bridge-to-parent matching and Bridge revision/hash pinning;
- exact referent access lists, ambiguity, stale referents and no Transcript fallback;
- cross-Dialogue Knowledge Candidate requirements, human approval, exact target hash and no event-context carry-forward;
- Pattern evidence review gates, exact alternative Pattern mapping, actual Pilot alternative status and four-dimension Unverified preservation;
- end-to-end actual Pilot Composition → submission → Dialogue History → Context → Bridge → Branch → Knowledge Reuse separation.

## 4. Scope review

The comparison from the 3A accepted baseline to the latest tested 3B commit shows changes limited to:
- `.github/workflows/ecp-mc-3a-core-tests.yml` (research test workflow only);
- `src/research/ecp_mc/`;
- `tests/research/ecp_mc/`;
- `docs/research/`.

No changes were present in `app.py`, `gameplay_test_app.py`, `prototype_app.py`, existing `src/game/`, Sentence Engine, Dictionary Engine, Scenario v1, SentenceData v2, CTF, Player Data or production requirements. No external corpus, `jitendex.db`, CT-5, persistent player data, production integration, merge or deploy was introduced.

## 5. Post-acceptance limitations and remaining gates

**3B is ACCEPTED_FOR_RESEARCH_ONLY.** The technical acceptance gate was closed under the Project Owner's 2026-12-02 instruction after the complete MC-08–MC-25/MC-52 and O-01/O-02 evidence mapping, Run #353, source review and scope verification.

Remaining limits are not 3B acceptance failures; they are separate restrictions and future gates:

1. The optional GiNZA model integration test remains skipped in the minimal full-suite environment. If a future milestone changes Sentence Engine or GiNZA integration, run a dedicated GiNZA environment test before accepting that milestone.
2. No Human Linguistic Review has been performed. Grammar, Naturalness, Context and Meaning remain Unverified for Pilot language content.
3. Pilot source roles remain UNASSIGNED; no role is inferred from Pattern labels.
4. AI_REVIEWED_RESEARCH_ONLY is not Human Review, linguistic approval or player-facing approval.
5. The CI environment tested here is Linux CPython 3.13.18; cross-platform behavior is not established.
6. ECP-1/source rights remain open. No external corpus acquisition/import is allowed before source/license clearance.
7. ECP-MC-3C UI remains blocked pending its separate authorization. 3D and 3E remain separate staged milestones with their own scope/source/evidence gates.
8. No protected game system, production runtime, Player Data, persistent progress, merge or deployment is included in 3B acceptance.

## 6. Next step

Review the proposed [ECP-MC-3C UI Authorization Package](ecp-mc-3c-ui-authorization-package-2026-12-02.md) and explicitly approve or reject its file allowlist. Do not begin 3C implementation until that separate authorization is explicit. Do not merge/deploy or promote any linguistic/factual status.

### Run #353 final evidence

- ECP-MC isolated suite: 156/156 passed, 0 skipped.
- Full existing repository suite: 187 tests, 0 failures, 1 explicitly skipped optional GiNZA integration test.
- CPython 3.13.18; `compileall` passed in both jobs.
- Both Run #353 artifacts were downloaded and inspected; exact IDs and digests are listed in Section 1. This run also reverified the branch after the separate 3C authorization package was added.
- Additional guards verified: stale/superseded Turn submissions cannot be learner-confirmed; Context Items require source Turn provenance or explicit initial-context designation; non-current referents are not returned as current values; duplicate Context Status Event replay is idempotent and conflicting replay is rejected.

### Full-repository regression attempt #293 (historical; superseded by Run #353)

- ECP-MC isolated job: PASS (144/144).
- Full repository job: BLOCKED during `pip install -r requirements.txt`, before compile or test execution.
- Failure chain: `spacy` build requirements → `thinc` → `blis`; Cython raised `CompileError: blis/py.pyx` on CPython 3.13.18.
- No full-repository test result can be claimed from this run.
- The full-repository job's Python version was changed to 3.12 only for the regression environment, aiming to use compatible binary wheels. This does not change the project's runtime requirement or the 3A/3B research dependency pin.
- Retry awaits the next workflow run.


### Full-repository regression attempts #293–#296

- #293 (CPython 3.13.18): the full-repository job failed during installation because the unpinned requirements backtracked to an older spaCy/thinc/blis build chain; no tests ran.
- #294 (CPython 3.12.16): the same dependency backtracking selected spaCy 3.6.1 and thinc 8.1.12; Cython 0.29.37 failed against the NumPy 2 build headers before test execution.
- #295/#296 confirmed the ECP-MC isolated job continued to pass, but the full-suite environment issue was not resolved by changing Python minor version alone.
- The workflow now avoids installing unrelated production/app requirements for regression tests. It installs exact `regex==2026.11.30`, `sudachipy==0.7.0`, and `sudachidict_core==20261015`, then runs all test modules under `tests/`. The optional GiNZA integration test may report a skip because its model is not installed; the skip will be explicitly recorded.
- This is a CI-only test-environment choice. No production requirements file has been changed.


## Final Acceptance Closure — Run #353

**Decision:** ECP-MC-3B **ACCEPTED_FOR_RESEARCH_ONLY**; the 3B Acceptance Gate is closed under the Project Owner's instruction in chat on 2026-12-02.

- Tested Branch: `study/japanese-example-corpus-pipeline`
- Tested Commit: `34f976ee0c72f1f84779197fecfc132145f04c1e`
- CI: [Run #353](https://github.com/hinoki-jp/fixed1/actions/runs/46918788667); both jobs PASS.
- Isolated ECP-MC research suite: **156 passed, 0 failed, 0 skipped**.
- Full existing repository regression: **187 tests, 0 failures, 1 explicit optional GiNZA integration skip**.
- CPython 3.13.18; exact research dependency `regex==2026.11.30`; compile checks passed.
- Research evidence artifact: `15627470139`, SHA-256 `5bf25b853014617c080c832c4eab8d0e3644bfa98384b9552f7b31847f8b3267`.
- Full-repository evidence artifact: `15625678370`, SHA-256 `802ad2cc9ff232b713645d50a89fb75a4eb9f156694c3e9f1f9c5a438ffb9bb1`.
- Acceptance matrix: [ECP-MC-3B Acceptance Evidence Matrix](ecp-mc-3b-acceptance-evidence-matrix-2026-12-02.md), including MC-08–MC-18, MC-19–MC-25, MC-52 and O-01/O-02 additional invariants.

**Limits remain binding:** Research-only; no approval of Japanese wording, Segment boundaries, factual claims, or any of the four linguistic dimensions. The actual Pilot alternative remains AI-reviewed research-only and Unverified. The GiNZA model integration test remains skipped in the minimal full-suite environment. ECP-1/source rights, player-facing use, 3C UI, Game Runtime integration, protected files, merge and deployment remain outside this acceptance.
