# ECP-MC-3C — Isolated Streamlit Research UI Authorization Package

**Date:** 2026-12-02  
**Status:** OWNER_AUTHORIZED — IMPLEMENTATION MAY PROCEED WITHIN SECTION 7 ALLOWLIST  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Predecessors:** ECP-MC-3A and ECP-MC-3B ACCEPTED_FOR_RESEARCH_ONLY  
**Reference:** [ECP-MC-3 implementation authorization package](ecp-mc-3-implementation-authorization-package-2026-12-02.md)

## 1. Purpose and decision requested

Create one isolated Streamlit research interface that demonstrates the accepted 3A Composition Core and 3B Dialogue/Context Core together. This is a research tool for inspecting and exercising the core models; it is not a replacement for the existing game app and is not player-facing production UI.

**Decision requested:** approve or reject the exact 3C file allowlist in Section 7 and authorize implementation within that allowlist. Until approval is explicit, this document is planning only and no 3C source code, dependency file or workflow is to be created.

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

## 6. Proposed technical baseline

- Python: CPython 3.13.18, matching the verified research CI baseline.
- Proposed isolated UI pin: `streamlit==1.67.0`, in a new UI-only requirements file; do not modify global `requirements.txt`.
- Continue using the exact research pin through `requirements-ecp-mc-research.txt`.
- Use Streamlit's native `streamlit.testing.v1.AppTest` for headless UI regression tests. AppTest simulates the app, allows widget/session-state manipulation and inspects rendered elements without requiring a browser; see [Streamlit AppTest documentation](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest).
- Streamlit 1.67.0 is proposed as a stable pin that predates the newly released 1.68.0; PyPI lists 1.67.0 as supporting Python 3.13. The exact pin remains subject to an isolated installation/smoke test before implementation. See [PyPI Streamlit 1.67.0](https://pypi.org/project/streamlit/1.67.0/) and [current release history](https://pypi.org/project/streamlit/).

No dependency is installed and no requirements file is created until the owner authorizes this package.

## 7. Exact proposed file allowlist

| Path | Purpose |
|---|---|
| `research_apps/ecp_mc_app.py` | Single isolated Streamlit research entry point |
| `tests/research/ecp_mc/test_ecp_mc_ui.py` | AppTest-based UI tests |
| `requirements-ecp-mc-ui.txt` | UI-only exact Streamlit pin and reference to research requirements |
| `.github/workflows/ecp-mc-3c-ui-tests.yml` | Branch-scoped CI for dependency check, compile, core regression and UI tests |
| `docs/research/ecp-mc-3c-ui-authorization-package-2026-12-02.md` | This authorization/scope document |

No other file is implicitly included. In particular, `src/research/ecp_mc/` is read-only for 3C. If a Core change is required, stop and request a separate scope amendment.

## 8. Proposed UI acceptance matrix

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

## 9. CI proposal

The new workflow should:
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
