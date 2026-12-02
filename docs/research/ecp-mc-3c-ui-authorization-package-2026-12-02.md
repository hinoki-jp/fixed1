# ECP-MC-3C — Isolated Streamlit Research UI Authorization Package

**Date:** 2026-12-02  
**Status:** OWNER_AUTHORIZED — IMPLEMENTED AND CI-VERIFIED FOR RESEARCH-ONLY USE  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Predecessors:** ECP-MC-3A and ECP-MC-3B ACCEPTED_FOR_RESEARCH_ONLY  
**Reference:** [ECP-MC-3 implementation authorization package](ecp-mc-3-implementation-authorization-package-2026-12-02.md)

## เครื่องมือนี้ทำอะไรได้ และตัวอย่างผลลัพธ์

**3C Isolated Streamlit Research UI** คือหน้าทดลองที่ทำให้ผู้วิจัยมองเห็นและใช้งานความสามารถของ 3A และ 3B ได้โดยตรง ไม่ใช่ Game UI สำหรับผู้เล่น และไม่ใช่ Engine ที่มีตรรกะทางภาษาเป็นของตัวเอง

**ตัวอย่างการใช้งานจริงตามขอบเขตที่ทดสอบ**

1. เปิด Pilot และ Character Token Blueprint ที่อนุมัติให้ใช้ใน Research-only
2. เลือก Dialogue และ Turn ที่ต้องการทดลอง
3. จัด Character Token ใน Word-first หรือ Sentence-first ผ่าน API ของ 3A
4. วางหรือย้ายเครื่องหมายวรรคตอนแยกจาก Character Token
5. ดูข้อความที่ Reconstruction สร้างขึ้น พร้อมข้อมูล Segment และ provenance
6. ส่งผลเข้า 3B เพื่อบันทึก Submission และดูใน Dialogue History
7. ตรวจ Context Items, lifecycle/staleness และผลการ resolve referent
8. ดู Grammar, Naturalness, Context และ Meaning แยกเป็น 4 สถานะ โดย UI ไม่เปลี่ยนสถานะเหล่านี้เอง

**ผลลัพธ์ที่ผู้ทดลองเห็น:** ข้อความญี่ปุ่นที่ประกอบได้, ลำดับ Token, ข้อมูล Turn/Speaker, ประวัติ Submission และ Context ที่เกี่ยวข้อง ทั้งหมดอยู่ในหน้าทดลองเดียวกัน

**การเชื่อมต่อ:** 3C เรียกใช้ 3A Composition Core และ 3B Dialogue/Context Core โดยตรงผ่าน Python API ภายในโปรเจ็กต์ ไม่ได้เชื่อมกับ Engine ผ่านเครือข่าย และไม่ได้ใช้ 3D เป็นช่องทาง import/export

**ผลลัพธ์ที่คาดหวัง:** ผู้วิจัยสามารถทดลองเส้นทาง Composition → Reconstruction → Submission → Dialogue History → Context ได้จากหน้าจอเดียว และตรวจความสัมพันธ์ของข้อมูลต้นทางกับผลลัพธ์ได้ โดยไม่ต้องเขียน business logic ซ้ำใน UI

**ข้อจำกัด:** Reset สร้าง Session ใหม่ในหน่วยความจำเท่านั้น ไม่มี Login, Player Data, การบันทึกถาวร, คะแนน, Challenge/Guided mode, ระบบเกมจริง หรือการ Export/Download/Import ข้อมูล

## 1. Purpose and decision record

Create one isolated Streamlit research interface that demonstrates the accepted 3A Composition Core and 3B Dialogue/Context Core together. This is a research tool for inspecting and exercising the core models; it is not a replacement for the existing game app and is not player-facing production UI.

**Decision recorded:** the Project Owner explicitly approved the exact Section 7 allowlist on 2026-12-02. Implementation has since been completed within that allowlist and verified by the isolated 3C workflow.

## 2. Preconditions already satisfied

- 3A Character Composition Core is ACCEPTED_FOR_RESEARCH_ONLY.
- 3B Dialogue Session and Context Core is ACCEPTED_FOR_RESEARCH_ONLY.
- 3B evidence matrix covers MC-08–MC-25 and MC-52, plus O-01/O-02 runtime invariants.
- The research dependency `regex==2026.11.30` remains isolated in `requirements-ecp-mc-research.txt`.
- The 3A/3B core APIs are read-only dependencies for the UI milestone. 3C must not duplicate or move business logic into UI callbacks.

## 3. Objective and user flow

The app should make the core workflow observable:

1. Load only the existing approved-for-research Pilot/Blueprint fixtures.
2. Display Dialogue History and the current Turn, Speaker, addressee and explicit Utterance Segments.
3. Display the source Character Token Pool. Each Character Token Instance remains a distinct selectable object even when its grapheme value is visually identical to another token.
4. Let the learner work in Word-first or Sentence-first mode through the 3A APIs. Switching modes must obey RG-06; the UI must not invent grouping or discard IDs.
5. Display punctuation as separate instances and call the explicit place/move/remove operations.
6. Show the reconstructed Japanese utterance and its Segment/provenance mapping.
7. Submit the result through the 3B Dialogue Session API and show the immutable submission in Dialogue History.
8. Keep learner confirmation separate from submission and separate from Context Item acceptance/confirmation.
9. Display accessible Context Items and their lifecycle/staleness status. Show referent results including RESOLVED, NOT_FOUND, AMBIGUOUS, STALE_REVIEW_REQUIRED and NOT_CURRENT without silently promoting proposals or withdrawn values.
10. Display Grammar, Naturalness, Context and Meaning as four independent statuses. The UI must not assign linguistic statuses or promote AI-only Pilot content.
11. Provide an explicit Reset action that creates a new empty transient Session. No learner progress is written to disk or a database.

### Language and presentation

- Thai for instructions, labels and explanations.
- Japanese for learner-produced output.
- English glosses are optional and must not be a dependency for completing the workflow.
- Use stable IDs for widget keys and actions. Do not use the visible grapheme as a unique identity.
- Show source roles as UNASSIGNED unless a task-scoped explicit role exists.

## 4. Strict non-goals

3C does not include:
- Challenge/Guided game modes, score, timer, lives, character movement, board/pickup mechanics or gameplay balancing.
- New scenarios, external corpora, Jitendex, `jitendex.db`, CT-5, or AI-generated evaluation.
- Login, player profile, Player Data, persistent progress, cloud sync, database, filesystem save, multiplayer or analytics.
- Dictionary Engine, Sentence Engine, SentenceData v2, Scenario v1 or any existing Game Engine changes.
- Dialogue-to-Article transformation (3E), engine exchange/interoperability (3D), or any production integration.
- Manual editing of Context lifecycle statuses, Participant Knowledge, Human Review evidence or the four linguistic evaluation dimensions.
- Export/download/import workflows. Those belong to later separately authorized milestones.

## 5. UI architecture constraints

- One isolated entry point: `streamlit run research_apps/ecp_mc_app.py`.
- UI callbacks call existing 3A/3B Core APIs only. No token segmentation, grouping rules, reconstruction, dependency invalidation, lifecycle transitions or evaluation policy may be reimplemented in callbacks.
- Store only transient references in `st.session_state`: current DialogueSession, current CompositionWorkspace, selected Turn ID and UI-only selections.
- Do not use `st.cache_data` or `st.cache_resource` for learner/session/context state.
- Reset must replace the active DialogueSession with a new empty session and clear UI-only selections. It must not mutate an earlier immutable session or its snapshots.
- All mutation operations must use the Core's expected-revision preconditions.
- If an essential UI flow requires a missing or changed Core API, stop and submit a separate 3A/3B scope amendment. Do not quietly add business logic to the UI or change accepted Core APIs.

## 6. Approved technical baseline and verified installation

- Python: CPython 3.13.18, matching the verified research CI baseline.
- Verified isolated UI pin: `streamlit==1.67.0`, in the new UI-only requirements file; global `requirements.txt` remains unchanged.
- Continue using the exact research pin through `requirements-ecp-mc-research.txt`.
- Use Streamlit's native `streamlit.testing.v1.AppTest` for headless UI regression tests. AppTest simulates the app, allows widget/session-state manipulation and inspects rendered elements without requiring a browser; see [Streamlit AppTest documentation](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest).
- Streamlit 1.67.0 installed successfully under Python 3.13.18 and the AppTest suite passed in the isolated 3C workflow. See [PyPI Streamlit 1.67.0](https://pypi.org/project/streamlit/1.67.0/) and [current release history](https://pypi.org/project/streamlit/).

The isolated requirements file was created only after explicit authorization. The exact Streamlit pin installed successfully in the 3C workflow.

## 7. Exact approved file allowlist

| Path | Purpose |
|---|---|
| `research_apps/ecp_mc_app.py` | Single isolated Streamlit research entry point |
| `tests/research/ecp_mc/test_ecp_mc_ui.py` | AppTest-based UI tests |
| `requirements-ecp-mc-ui.txt` | UI-only exact Streamlit pin and reference to research requirements |
| `.github/workflows/ecp-mc-3c-ui-tests.yml` | Branch-scoped CI for dependency check, compile, core regression and UI tests |
| `docs/research/ecp-mc-3c-ui-authorization-package-2026-12-02.md` | This authorization/scope document |

No other file is implicitly included. In particular, `src/research/ecp_mc/` is read-only for 3C. If a Core change is required, stop and request a separate scope amendment.

## 8. UI acceptance matrix

| ID | Acceptance requirement |
|---|---|
| UI-01 | App starts under the exact pinned environment with no Streamlit exception. |
| UI-02 | Existing Pilot fixture loads without editing its source, Blueprint or provenance. |
| UI-03 | Dialogue History preserves Turn order, Speaker/addressee and Segment identity. |
| UI-04 | Duplicate grapheme values remain separately selectable by Character Token Instance ID. |
| UI-05 | Word-first/Sentence-first mode switch uses Core APIs and preserves token IDs/order; no inferred grouping. |
| UI-06 | Punctuation remains separate and uses explicit placement/movement/removal operations. |
| UI-07 | Reconstructed output and Segment/source provenance match the Core result exactly. |
| UI-08 | Submission and learner confirmation are distinct; stale/superseded Turns cannot be submitted/confirmed contrary to 3B rules. |
| UI-09 | Context panel displays lifecycle and staleness statuses without promoting proposals, declined items or AI-only evidence. |
| UI-10 | The four linguistic dimensions display independently and remain Unverified unless approved review evidence exists. |
| UI-11 | Reset creates a new empty transient session; no persistence, database or file write is performed. |
| UI-12 | Existing 3A/3B research tests and full repository regression remain green; UI AppTest suite passes. |
| UI-13 | Final changed-file comparison confirms only the Section 7 allowlist changed; all protected files remain untouched. |

## 9. Implemented CI and evidence

The implemented workflow:
- Trigger on push to `study/japanese-example-corpus-pipeline` only; no `main` workflow copy or default-branch write is included.
- Use read-only repository permissions.
- Install the exact UI-only requirements in a fresh Python 3.13.18 environment.
- Record Python and `pip freeze`.
- Run `compileall` for `src/research/ecp_mc` and `research_apps`.
- Run the existing 3A/3B ECP-MC suite.
- Run the full existing repository suite with the same explicitly documented optional GiNZA model skip.
- Run the AppTest UI suite.
- Upload logs/runtime/dependency evidence even on failure.
- Never merge, deploy or publish the app.

## 10. Stop conditions

Stop implementation and return to the Project Owner if:
- The UI needs any file outside Section 7.
- A Core API or model change is required.
- Streamlit 1.67.0 cannot be installed or its AppTest behavior is incompatible; do not silently switch versions.
- The UI requires persistence, Player Data, login, external APIs, AI evaluation or protected application changes.
- A test would require assigning Human Review or linguistic approval to Pilot content.
- A workflow requires writing to `main`.

## 11. Authorization boundary

**Owner decision (2026-12-02): APPROVED — IMPLEMENT WITHIN THE EXACT SECTION 7 ALLOWLIST.**

The Project Owner explicitly authorized the next step in the project conversation on 2026-12-02, instructing that work proceed under the existing principles and documents. This is the required separate 3C authorization and confirms the Section 7 allowlist only.

Implementation must preserve every stop condition and acceptance requirement in this package. The authorization does not approve 3D/3E, merge/deploy, protected systems, production integration, external corpus acquisition, linguistic/factual promotion, or changes to 3A/3B Core APIs.

**Implementation preflight correction (2026-12-02):** both exact approved-for-research source fixtures were found in the repository at `docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json` and `docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json`. The earlier check incorrectly searched a root-level `fixtures/` directory. Both files were fetched and parsed successfully without modification. UI-02 may use these exact files in place. Their source statuses and limitations remain unchanged: AI_REVIEWED_RESEARCH_ONLY, APPROVED_FOR_RESEARCH_ONLY Blueprint, Human Review NOT_PERFORMED, all four linguistic dimensions Unverified, and Unicode conformance NOT_RUN. No synthetic replacement is required.


## 12. Implementation and acceptance report — 2026-12-02

**Implementation status:** COMPLETE within the exact Section 7 allowlist.  
**Research-only acceptance:** PASS, with the source-data limitation documented under UI-09 below.  
**Latest implementation commit:** \`ca8e32d24be5438282a10f4a367656062827ab7a\` (the subsequent documentation-only commit records this report).

### Implemented UI

- Isolated entry point: \`research_apps/ecp_mc_app.py\`; launch with \`streamlit run research_apps/ecp_mc_app.py\`.
- Loads the paired source fixtures from their exact repository locations under \`docs/research/fixtures/\`; source files are read-only.
- Displays ordered Dialogue History, Turn speaker/addressee, active Candidate Pattern, Segment IDs and Segment text.
- Keeps duplicate Character Token instances separately selectable by stable instance ID.
- Uses the accepted Composition Core APIs for Word-first/Sentence-first switching, token placement/removal/reordering, explicit Group/Ungroup and punctuation place/move/remove.
- Uses the accepted Utterance Reconstructor and displays character and punctuation provenance.
- Uses the accepted Dialogue Session APIs for immutable submission history and separate learner confirmation.
- Builds the per-Turn Context Snapshot by adapting explicit Pilot status evidence into the accepted 3B Context APIs. It displays lifecycle/staleness and participant-specific Delivery, Acknowledgement, Knowledge, Belief and Acceptance separately.
- Calls the 3B referent resolver only when an explicit referent ID exists in the supplied Context Items. The current Pilot fixture contains no explicit referent IDs in the Context Items before the tested Turns; the UI says so and does not infer referents from transcript text.
- Displays Grammar, Naturalness, Context and Meaning separately without changing any evaluation status.
- Reset creates a new empty transient DialogueSession. No persistence or database is used.

### Acceptance results

| ID | Result | Evidence / boundary |
|---|---|---|
| UI-01 | PASS | AppTest starts under Python 3.13.18 and pinned Streamlit 1.67.0 without a Streamlit exception. |
| UI-02 | PASS | Exact Pilot/Blueprint pair loads through the existing fixture loader; neither source fixture is modified. |
| UI-03 | PASS | Ordered Turn history displays speaker/addressee and explicit Segment IDs/text. |
| UI-04 | PASS | AppTest selects a Pilot Turn with repeated graphemes and verifies unique Character Token Instance IDs. |
| UI-05 | PASS | AppTest exercises Sentence-first switch; UI uses Core mode/reorder/group APIs and does not infer grouping. |
| UI-06 | PASS | AppTest exercises punctuation placement, movement and removal as separate instances. |
| UI-07 | PASS | Reconstruction and provenance are rendered from Core output; complete source-pattern reconstruction is exercised in the submission UI test. |
| UI-08 | PASS | AppTest submits a complete reconstruction and then confirms it as a separate 3B event; incomplete submission remains DRAFT. Stale/superseded guards remain enforced by unchanged 3B APIs and regression tests. |
| UI-09 | PASS WITH SOURCE LIMITATION | Context panel uses 3B Context Engine snapshots and explicit delivery records; it does not conflate delivery with knowledge or acknowledgement. The Pilot has no explicit referent IDs for the relevant snapshots, so referent resolution is correctly not fabricated or transcript-inferred. |
| UI-10 | PASS | Four independent dimensions remain Unverified; no UI control promotes status. |
| UI-11 | PASS | AppTest verifies Reset creates an empty transient Session with no submissions. |
| UI-12 | PASS | 165 focused ECP-MC tests pass with Streamlit installed; full repository regression: 187 tests, 0 failures, 1 documented optional GiNZA integration skip. |
| UI-13 | PASS | Final comparison from the authorized 3C baseline shows only the five exact Section 7 files changed. No 3A/3B Core or protected application files changed. |

### CI evidence

- **3C isolated Streamlit UI workflow:** [Run 46925923754](https://github.com/hinoki-jp/fixed1/actions/runs/46925923754) — PASS. Python 3.13.18; \`streamlit==1.67.0\`; \`regex==2026.11.30\`; focused suite 165 tests, all passed; full repository suite 187 tests, 1 optional GiNZA integration skip.
- **Existing 3A/3B core workflow:** [Run 46925923757](https://github.com/hinoki-jp/fixed1/actions/runs/46925923757) — PASS. The core-only job intentionally does not install Streamlit, so the 9 isolated UI tests are skipped there; the existing 156 core tests pass. The full repository regression job passes with 187 tests and 1 optional GiNZA integration skip.
- [3C UI evidence artifact](https://github.com/hinoki-jp/fixed1/actions/runs/46925923754/artifacts/15629419109)
- [3A/3B core evidence artifact](https://github.com/hinoki-jp/fixed1/actions/runs/46925923757/artifacts/15631209733)
- [Full repository regression artifact](https://github.com/hinoki-jp/fixed1/actions/runs/46925923757/artifacts/15630343325)

### Acceptance boundary retained

- Pilot remains \`AI_REVIEWED_RESEARCH_ONLY\`; Blueprint remains \`APPROVED_FOR_RESEARCH_ONLY\`.
- Human Review remains \`NOT_PERFORMED\` / \`NEEDS_REVIEW\`; no linguistic or factual approval is implied.
- Character Token task roles remain UNASSIGNED; no REQUIRED / ALTERNATIVE / DECOY role is inferred from Pattern membership.
- Grammar, Naturalness, Context and Meaning remain Unverified.
- Unicode conformance remains NOT_RUN.
- No Core 3A/3B changes, protected application changes, merge, deployment or production integration were performed.
- 3D, 3E and any production integration still require separate authorization.

**Conclusion:** ECP-MC 3C is implemented and accepted for isolated Research-only use under the authorized allowlist. This does not authorize any later milestone or change the accepted 3A/3B boundaries.
