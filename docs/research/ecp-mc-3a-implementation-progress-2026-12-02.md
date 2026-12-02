# ECP-MC-3A — Composition Core Implementation Progress

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Current HEAD at this report revision:** pending follow-up test commits (see Section 5)  
**Status:** `IMPLEMENTATION_IN_PROGRESS — ACCEPTANCE NOT YET PASSED`  
**Design baseline:** ECP-MC-1, MC-2D, RG-01–RG-10, O-01–O-15.

## 1. Implemented research modules

The isolated package `src/research/ecp_mc/` now contains:
- research fixture loading and fail-closed structural validation;
- Unicode EGC adapter pinned to `regex==2026.11.30` and policy ID `UAX29-49-UNICODE-18.0.0-regex-2026.11.30`;
- Character Token Instance and independent Punctuation Instance models;
- multiset TokenInventory with stable fixture-scoped instance IDs;
- immutable revisioned CompositionWorkspace;
- Word-first groups and Sentence-first token ordering;
- atomic place/remove/reorder/group/ungroup/mode-switch operations;
- explicit punctuation pool/place/move/remove lifecycle;
- structural workspace validation;
- shared normalized utterance reconstruction with dialogue/turn/speaker, source provenance, pattern and review metadata.

No existing game, Sentence Engine, Dictionary Engine, app entry point, Player Data, persistence or production integration was changed.

## 2. Invariants represented in code

- Character instance identity is distinct from visible grapheme value; duplicate graphemes remain separate IDs.
- EGC segmentation preserves exact source strings and does not normalize.
- Source roles default to `UNASSIGNED`; task-scoped roles require explicit pattern scope. Pattern labels do not infer roles.
- Punctuation is a separate entity type, begins in its own pool, and is rendered only after explicit placement.
- Word-first grouping changes relations only; it does not create or delete character instances.
- Sentence-first and Word-first use the same ordered character IDs and normalized reconstruction contract.
- Switching to Word-first from Sentence-first creates individual token atoms and does not infer word boundaries.
- Switching away from Word-first retains the prior group/order snapshot in mode history.
- Workspace mutations require an expected revision; stale revisions are rejected.
- Operations construct and validate a new immutable snapshot; a failed operation leaves the previous snapshot unchanged.
- Incomplete construction remains `INCOMPLETE` / `DRAFT`; no linguistic wrong verdict is generated.
- The four linguistic dimensions on pattern metadata remain Unverified.

## 3. Research dependency isolation

Added `requirements-ecp-mc-research.txt` containing only the exact pin `regex==2026.11.30`. This is not imported into the production `requirements.txt`. The package release's PyPI metadata records Python >=3.11 and license expression `Apache-2.0 AND CNRI-Python`; the S0V1 report records the single-maintainer/no-provenance caveat and re-verification controls.

## 4. Test harness and CI evidence

Added a branch-scoped GitHub Actions workflow:
`.github/workflows/ecp-mc-3a-core-tests.yml`

The workflow is present on both the research branch and `main` solely to enable manual dispatch; the selected test code is always checked out from the selected research branch.

Historical first run:
- Run: [46884624647](https://github.com/hinoki-jp/fixed1/actions/runs/46884624647)
- Python: 3.13.18; exact dependency installation and `compileall` passed.
- Tests: **51 total; 50 passed; 1 error; 0 skipped**.
- Failure: `test_shared_output_retains_turn_speaker_pattern_and_provenance_contract` raised `KeyError: 'patterns'`.

Serializer correction:
- Commit: `f34f6ea9c2e3f08c7a7604872434b6d526c97618`.
- Added pattern metadata to normalized output and restricted serialized punctuation to explicitly placed instances.

Corrected CI run:
- Run: [46885368214](https://github.com/hinoki-jp/fixed1/actions/runs/46885368214).
- Branch: `study/japanese-example-corpus-pipeline`.
- Tested commit: `850108f2b66c74a32e540cb9983b93e28b641a79`.
- Python: 3.13.18; `regex==2026.11.30) installed and version assertion passed.
- `compileall`: PASS.
- Tests: **51 total; 51 passed; 0 failed; 0 skipped**.
- Artifact: `ecp-mc-3a-core-test-evidence`, SHA-256 `67c4dc33c65f7a350f15d3a246b23f61d0e1fa81021342f05dbdf4fd3eb44c26`.

A subsequent source-level audit found that direct construction of `CharacterTokenInstance` did not enforce the one-Extended-Grapheme-Cluster invariant (the inventory path did segment correctly, but the model itself only checked for an empty string). This is a real model-boundary gap. It was corrected by commit `7bbf9a559f6634694edfcc5b15d837dfa1e47f30`, and regression tests were added in `46cc60bd2bf3ba2ecc8438e6f62d9a3378ff1055` for rejecting multiple EGCs and accepting a Japanese combining sequence without normalization.

**Those latest model/test changes have not yet been rerun in CI.** Therefore the 51/51 result applies to commit `850108f2...`, not to the current branch head after the follow-up fix. ECP-MC-3A remains unaccepted pending a fresh run and full acceptance review.

## 5. Current acceptance matrix

| Acceptance area | Current evidence | Status |
|---|---|---|
| EGC implementation | S0V1 official suite 853/853 for exact candidate | PASS |
| Duplicate instance identity | corrected CI run 46885368214; 51/51 suite passed | PASS — commit 850108f2 |
| Deterministic fixture-scoped IDs | corrected CI run 46885368214; stable-ID test passed | PASS — commit 850108f2 |
| Group/ungroup preservation | corrected CI run 46885368214; operation/integration tests passed | PASS — commit 850108f2 |
| Mode switch / no inferred boundaries | corrected CI run 46885368214; operation/integration tests passed | PASS — commit 850108f2 |
| Punctuation lifecycle | corrected CI run 46885368214; lifecycle/reconstruction tests passed | PASS — commit 850108f2 |
| Shared output pattern/provenance contract | corrected CI run 46885368214; serializer contract test passed | PASS — commit 850108f2 |
| Full 3A suite | 51/51 passed on 850108f2; later EGC model-boundary fix pending rerun | NOT ACCEPTED — fresh run required |
| Cross-platform runtime | only Linux CPython 3.13.18 tested | NOT VERIFIED |
| Human linguistic correctness | no human review | UNVERIFIED |

## 6. Workflow dispatch

The test-only workflow is present on `main` to expose `workflow_dispatch`, and on the research branch. The default-branch change was limited to this single workflow file and did not merge research code. Select `study/japanese-example-corpus-pipeline` in the Actions branch selector when dispatching. The connector can inspect runs/logs/artifacts but cannot dispatch a run itself.

## 7. Scope and exclusions

- No changes to `app.py`, `gameplay_test_app.py`, `prototype_app.py`, `src/game/`, Sentence Engine, Dictionary Engine, Scenario v1, SentenceData v2, CTF, Player Data or existing gameplay modules.
- No `jitendex.db`, CT-5, external corpus, login, persistence, multiplayer, UI or production connection.
- No global requirements change.
- No merge, deploy, force-push or history rewrite.
- ECP-MC-3A remains in progress until the latest EGC model-boundary fix is retested and the complete acceptance review passes.
