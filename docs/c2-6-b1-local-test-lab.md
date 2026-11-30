# C2.6-B1 — Local Streamlit Test Lab Implementation

**Status:** Initial implementation committed; automated and local runtime validation pending.
**Authorization:** User explicitly accepted C2.6-A Revision 3 and authorized B1 on 2026-11-30.
**Source baseline:** PR #21 report head b5bf05c1279ae872cb90bab7148e5922c4ca2c.
**Branch:** phase-c2-6-b1-local-streamlit-test-lab.
**Scope:** Local Streamlit construction harness only. No deployment, UAT acceptance, live Submit integration, or merge.

## 1. Source baseline decision

PR #21 remains Draft/Open/Unmerged and is not merged into the C2.5 acceptance branch. The B1 branch was created directly from PR #21 report head b5bf05c1279ae872cb90bab7148e5922c4ca2c, whose ancestry includes source/test validation head 3b35fd6502c072ced4b9a37594e8d8dc9cac06c8.

This deliberately carries the Repeated Token / Particle Host defensive changes and their regression tests into B1 source ancestry without merging PR #21 or altering its branch. The source/test CI evidence recorded by PR #21 remains evidence for that earlier head, not evidence for B1 changes.

At the recorded comparison point, the PR #21 branch and C2.5 acceptance-record branch had diverged from common ancestor 50aa0369a2041dff8c91a19d613f810591f750e4. The PR #21 side contained its source/test fixes and validation report; the acceptance-record side contained separate C2.5 documentation commits. B1 uses the PR #21 side because its runtime fixes are required for the Test Lab source baseline. No branch was merged.

## 2. Implemented B1 slice

### B1.1 — Test harness skeleton

- Adds construction_test_app.py as a separate Streamlit entry point.
- Uses the real ScenarioRepository, GamePlayFlow, Composer, Tile Builder, GameSession and SentenceReconstructor.
- Loads the tracked Scenario dataset; no local database or Jitendex file is required.
- Leaves app.py, prototype_app.py, and prototype_app_v2.py unchanged.

### B1.2 — Construction controls

- Uses immutable GamePlayFlow actions for select, remove, reorder, clear and check-completion.
- Each edit clears prior progress/reconstruction/evaluation through the existing flow.
- Check-completion is a construction-progress check only.
- No Submit button, EvaluationEngine call, C1 fallback, or live C2.5 adapter call is present.

### B1.3 — Mode-specific presentation and secrecy

- Challenge renders only an allowlisted title, context setting/description, and dialogue lines before the first You turn.
- Challenge Player View does not render communicative intent, hidden player-turn dialogue, Accepted Answers, answer-derived hints, or Tester Diagnostics.
- Guided Hint 1, 2, and 3 are independently toggled.
- Hints are read only from existing Scenario v1 fields. Hint 3 includes only verified + approved Accepted Answers. Missing content hides the corresponding hint.
- No tester diagnostics are implemented in the player-facing app. No client-controlled diagnostic switch or route exists.

### B1.4 — Reconstruction preview

- Shows the exact reconstructed attempt when the Reconstructor reports no ambiguous/orphan particle host.
- Ambiguous or orphan particle-host warnings fail closed in the preview; the attempt remains editable and selected tiles remain visible.
- No surface-text parsing, host inference, automatic correction, or canonical reordering is introduced.

### B1.5 — Diagnostics boundary

- Answer-bearing Tester Diagnostics are omitted entirely from this B1 player app. No public tester control, query parameter, route, or hidden UI panel is created.
- This does not implement authenticated diagnostics. Any future tester diagnostics require a separate authorization/security design.

### B1.6 — Adapter fixture view

- Not implemented in this slice. The B1 player harness does not need an adapter viewer to validate construction behavior.
- No adapter capture, S5 evaluation, or TEST_ONLY snapshot creation is triggered by the UI.

## 3. Security interpretation and remaining P0 gates

The Challenge UI uses an explicit allowlisted projection for rendered content. The full Scenario and immutable GamePlayState remain in server-side Python session state because the existing engine needs the Scenario to build tiles and reconstruct the player's attempt. This is not a claim that the Scenario is absent from server memory.

No accepted-answer, hidden-intent, or answer-derived-hint field is passed to a Streamlit rendering call in Challenge. No Submit or evaluation call exists in the B1 app. The B1 automated tests check the projection contract and source-level absence of Submit/diagnostic controls. Browser/WebSocket payload inspection is still required before any deployment-readiness claim.

Therefore:
- B1 source implementation: initial slice committed; validation pending.
- Browser-visible payload verification: pending local runtime inspection.
- B2 deployment artifact inspection: not started or authorized.
- B3 fresh unauthenticated public-session verification: not started or authorized.
- P0 remains a blocker for public deployment until all required gates pass.

## 4. Validation plan

Run from repository root:

    python -m unittest discover -s tests -p "test_construction_test_app.py" -v
    python -m unittest discover -s tests -p "test_*.py" -v
    streamlit run construction_test_app.py

Record exact local output and GitHub Actions run IDs separately. A passing helper test does not prove browser payload secrecy, public-session security, or linguistic correctness.

## 5. Explicit non-authorizations

This B1 work does not authorize:
- B2 deployment preparation or B3 deployment;
- C2.6-C Manual UAT or project acceptance;
- C3 live Submit integration;
- changes to app.py, prototype_app.py, prototype_app_v2.py, Sentence Engine, SentenceData, Scenario Schema v1, C1 contracts, S5 schemas, production Evidence policy, or production allowlist;
- public or local answer-bearing Tester Diagnostics;
- AI/API evaluation, dictionary/vocabulary engine, login, persistence, player score/history, multiplayer, or architecture migration;
- merging PR #16–#21 or any other PR.

B1 remains subject to code review, automated validation, and local manual verification before it can be reported complete.
