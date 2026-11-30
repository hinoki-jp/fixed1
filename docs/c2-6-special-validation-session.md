# C2.6 Special Validation & Regression Session

**Session ID:** C2.6-SVS-01  
**Working basis:** C2.6-A Game Construction Validation & Test Plan — Revision 2  
**Status:** Regression pass complete for the current targeted code changes; broader C2.6 validation remains open  
**Validation PR:** #21 — C2.6 Special Validation — Repeated Token / Particle Host Regression  
**Branch:** `phase-c2-6-special-validation-session`  
**Validated head:** `3b35fd6502c072ced4b9a37594e8d8dc9cac06c8`  
**PR state:** Draft / Open / Unmerged

This record supplements Revision 2 with evidence from the special validation session. It does not declare C2.6-A accepted, authorize C2.6-B1, or authorize deployment or merge.

---

## 1. Purpose and working rules

This session was opened before the user's next review of C2.6-A Revision 2. The revision is treated as the current working test basis, not as an approved phase exit.

The session focuses on:

1. Reproducing defects and gaps already identified in the Revision 2 review.
2. Adding regression tests before changing runtime behavior.
3. Fixing narrowly scoped defects where the evidence confirms a defect.
4. Running focused and full repository CI on the exact branch head.
5. Recording limitations that cannot be tested until a later authorized UI/Test Lab stage.

Test evidence is not Japanese linguistic certification. Structural failures, missing evidence, UNVERIFIED states, and software warnings must not be described as proof that a Japanese sentence is wrong.

## 2. Repository and validation baseline

The branch was created from the C2.5 validated source/test head:

- C2.5 source/test head: `50aa0369a2041dff8c91a19d613f810591f750e4`
- C2.5 validation merge ref: `db87bf5c4a464b226c506f02037280598d41fa29`
- C2.5 prior CI: 36 focused tests and 347 full-suite tests passed.

The session branch contains the C2.5 source/test baseline plus isolated regression changes. PR #21 targets the C2.4 runtime-readiness branch so the repository's existing C2.5 focused and full-suite workflows execute against the session branch. It is a validation branch, not a replacement for PR #18 or PR #20.

## 3. Confirmed defect — repeated Token ID / ambiguous Particle Host

### 3.1 Reproduction

A malformed Tile Bank can contain two distinct Tile IDs that reference the same Scenario Token ID. The current Scenario Composer does not generate this state from a valid Blueprint, but `GameSession.start()` does not independently reject duplicate non-particle Token IDs in a manually supplied Tile Bank.

The original `SentenceReconstructor` grouped Challenge particle tiles by Token ID and then appended the grouped particles while rendering each selected vocabulary tile. When two selected vocabulary tiles shared one Token ID, the same particle could be appended to both occurrences. The warning text implied first-occurrence attachment, but the rendered result could duplicate the particle across both occurrences.

The original C2.5 Adapter structural mapper already detected duplicate lexical occurrences and marked the construction `INVALID_STRUCTURE`. However, the Raw Audit Trace separately used first-occurrence lookup by Token ID and still wrote that first occurrence as `host_occurrence_id`. The normalized Snapshot could also retain a particle assignment using that guessed host even though the overall construction was invalid.

### 3.2 Changes made

**Sentence Reconstructor**

- Counts selected lexical occurrences per Token ID.
- If a Challenge particle has no selected lexical host, it remains at its selected position with the existing orphan warning.
- If a Token ID has more than one selected lexical occurrence, the particle remains at its selected position and is not attached to any lexical occurrence.
- The warning explicitly reports an ambiguous host; no first-occurrence fallback is described as valid.
- Punctuation rules keyed only by an ambiguous Token ID are not applied, because the current rule schema cannot identify which repeated occurrence owns the boundary.

**C2.5 Adapter**

- Duplicate Challenge Token occurrences remain a structural issue (`DUPLICATE_TOKEN_OCCURRENCE`).
- Duplicate Guided Token occurrences remain a structural issue (`GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`).
- The normalized Snapshot emits no particle host assignment for an ambiguous repeated Token ID.
- Raw Challenge particle facts retain Tile ID, Token ID, Slot ID, particle text, and particle occurrence identity, but `host_occurrence_id` is `null` when the Token ID does not resolve to exactly one lexical occurrence.
- Such raw facts receive `NOT_EMITTED_BY_STRUCTURAL_MAPPING` rather than being reported as successfully mapped.
- Guided tiles are different: each attached Guided tile carries its own lexical+particle occurrence. Its raw trace host is the exact Guided Tile occurrence, not a guessed first Token ID match. A duplicate Guided Token remains structurally invalid and its raw choice disposition is preserved.

No S5 contract schema or C1 evaluation contract was changed.

### 3.3 Regression coverage

- Challenge repeated Token ID: verifies the particle is not duplicated across both lexical tiles and remains at its selected position.
- Ambiguous punctuation: verifies a punctuation rule keyed only by the repeated Token ID is not applied.
- Challenge Adapter: verifies `INVALID_STRUCTURE`, no normalized particle assignment for the ambiguous slot, and no guessed host in Raw Audit Trace.
- Guided Adapter: verifies duplicate Guided Token occurrences are invalid while each raw Guided choice retains its own exact tile-instance host identity and correct raw disposition.

## 4. Scope Registry regression extension

The existing Adapter suite already covered a stale Context digest while preserving a valid Intent binding, as well as missing registry, incomplete profiles, wrong Scenario, and registry schema version changes.

This session added the complementary case:

- Context digest matches and Context remains `COMPLETE`.
- Intent digest is stale and Intent becomes `NOT_DEFINED`.
- Context ID remains available.
- Intent ID is not reused.

This verifies that Context and Intent binding are independent in both directions. It does not certify that every E-18–E-28 case has been exercised through a future UI integration.

## 5. Test execution history

All runs below were GitHub Actions executions on the session branch. The initial failing run was intentional: the new regression tests were added before the runtime fix.

| Stage | Commit | Focused Adapter suite | Full repository suite | Result |
|---|---|---:|---:|---|
| Regression tests before fix | `ff8f7ef458cd646f86ead2e92d5c709f4605beac` | 37 tests, 1 failure | 349 tests, 1 failure + 1 error | Expected defects reproduced; test import error also found |
| First targeted fixes | `dcdf1be8ad32318681de6602f1eee20d19b8ac96` | 37 passed | 349 passed | Pass |
| Snapshot and Intent-scope hardening | `090c02898e9b2f7c1e63e883c67055a7f51f07f6` | 38 passed | 350 passed | Pass |
| Guided occurrence and punctuation regressions | `3b35fd6502c072ced4b9a37594e8d8dc9cac06c8` | 39 passed | 351 passed | Pass |

### Final validated CI runs

| Workflow | Run ID | Job conclusion | Test result | Artifact ID |
|---|---:|---|---:|---:|
| C2.5 Isolated Adapter Validation | `46434427801` | success | 39/39 | `15387261142` |
| Full Repository Test Suite | `46434427783` | success | 351/351 | `15385278034` |

Both workflows completed their dependency verification steps and loaded the pinned Japanese NLP model successfully. The full-suite workflow also completed dependency consistency checks. The artifacts were created on 2026-11-30 and are scheduled to expire on 2026-12-30.

The initial test-authoring error was a missing `dataclasses.replace` import in the new Reconstructor test. It was corrected before the passing runs. It was not a pre-existing runtime defect.

## 6. Revision 2 issue coverage status

| Revision 2 concern | Session status | Evidence / limitation |
|---|---|---|
| P0 Challenge secrecy and diagnostics access | **Not yet tested in a Test Lab** | No C2.6 Test Lab or deployed artifact exists in this session. No claim of public-session privacy verification. |
| Repeated Token ID / Particle Host | **Targeted regression fixed and CI-verified** | Challenge and Guided duplicate-occurrence cases; no first-occurrence host fallback in the tested paths. Current Scenario Blueprint still does not support repeated Token IDs as a normal authored occurrence model. |
| Multiple valid constructions and optional components | **Existing coverage retained; broader matrix remains open** | Existing tests cover order preservation, optional vocabulary/particle slots, and accepted-answer paths. This does not establish unrestricted lexical alternatives or linguistic correctness. |
| Guided Hint 1/2/3 | **Not implemented / not testable yet** | Scenario Schema v1 has no dedicated Hint 1/2/3 fields. No hints were fabricated and no schema change was made. |
| Context/Intent Scope Registry | **Expanded regression coverage** | Both directions of independent digest mismatch are now tested, along with existing missing/incomplete/wrong-Scenario/version cases. |
| Raw Construction Audit Trail | **Targeted Challenge and Guided cases CI-verified** | Raw tile/particle facts are preserved; ambiguous Challenge host is null; Guided host uses exact tile identity; ambiguous normalized assignment is omitted. |
| B1/B2/B3 deployment gates | **No deployment work performed** | No Test Lab implementation, deployment preparation, or publication. |
| Punctuation boundaries | **Expanded targeted coverage** | Existing punctuation tests plus repeated-Token ambiguity test; no punctuation is guessed for an ambiguous Token ID. |
| Stale results and runtime/serializer failure | **Existing automated coverage retained** | Adapter Snapshot digest binding and PlayFlow edit invalidation remain tested. C2.5 remains isolated from live Submit. |
| Game Tiles vs GiNZA Bunsetsu Chunks | **Architecture boundary retained** | No Game Tile implementation was changed to use GiNZA chunks. |
| Synthetic UI evaluation data | **Not tested in a UI** | No synthetic player-facing fixture or Test Lab UI was introduced. |
| Fresh-session/public URL privacy | **Not yet tested** | Requires the separately authorized Test Lab and, for public deployment checks, later deployment gates. |

## 7. Known limitations and follow-up work

1. **Repeated-token support is still not a normal Scenario feature.** The current Blueprint and Scenario design uses Token IDs as unique lexical references. This session adds defensive fail-closed behavior for malformed/ambiguous inputs; it does not introduce a new repeated-token occurrence schema.
2. **The future Test Lab must block ambiguous host inputs before invoking the C2.5 Adapter**, as Revision 2 requires. The Adapter itself now also fails closed if an ambiguous fixture reaches it.
3. **Challenge secrecy is not proven.** There is no new Player View projection, Test Lab route, public artifact, or fresh-session test in this session.
4. **Guided Hint 1/2/3 remain unavailable until a separately reviewed data contract supplies explicit authored payloads.** Schema v1 was not changed.
5. **Alternative constructions remain bounded by the current Game Tile Blueprint.** CI cannot certify unrestricted Japanese syntax or naturalness.
6. **Manual user-led UAT has not occurred.** Automated tests do not replace the user's Streamlit interaction tests.
7. **C2.5 remains TEST_ONLY_UNVERIFIED.** No production Evidence Provider or allowlist was enabled; no live Submit integration was added.

## 8. Protected boundaries preserved

This session did not change:

- `app.py`, `prototype_app.py`, or `prototype_app_v2.py`;
- Sentence Engine, SentenceData, or GiNZA chunking;
- Scenario Schema v1 or Scenario dataset;
- C1 contracts or the current C1 Submit path;
- S5.0–S5.3 contract schemas;
- production Evidence allowlist or evidence trust;
- Dictionary/Vocabulary Engine, player accounts, persistent scores/history, AI/API evaluation, or multiplayer.

No Test Lab was created. No deployment was prepared or published. No PR was merged.

## 9. Next review preparation

For the next review of C2.6-A Revision 2, use this session record to:

1. Incorporate the confirmed repeated-token defect and its fail-closed regression evidence into the relevant D/E test cases.
2. Keep the limitation explicit: current Scenario Blueprint does not model repeated Token occurrences as separate authored occurrences.
3. Preserve the independent Context and Intent digest tests.
4. Keep Challenge secrecy, Hint 1/2/3, fresh-session privacy, and UI synthetic-data cases marked as not yet tested until the separately authorized Test Lab stage.
5. Review the full test diff and CI artifacts at the exact validated head before accepting the session changes.

**This report is evidence for the next review, not a phase acceptance record.**
