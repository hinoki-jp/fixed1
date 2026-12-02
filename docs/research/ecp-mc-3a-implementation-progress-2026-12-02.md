# ECP-MC-3A — Composition Core Implementation Progress

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Current HEAD:** `f34f6ea9c2e3f08c7a7604872434b6d526c97618`  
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

## 4. Test harness and first run

Added a branch-scoped GitHub Actions workflow:
`.github/workflows/ecp-mc-3a-core-tests.yml`

It compiles the isolated research package, installs the exact research dependency and runs all tests under `tests/research/ecp_mc/`. The first run is:

- Run: [46884624647](https://github.com/hinoki-jp/fixed1/actions/runs/46884624647)
- Python: 3.13.18
- Exact dependency installation: PASS
- `compileall`: PASS
- Unit tests: **51 total; 50 passed; 1 error; 0 skipped**
- Failure: `test_shared_output_retains_turn_speaker_pattern_and_provenance_contract` raised `KeyError: 'patterns'` because the serializer omitted the pattern catalogue from `to_dict()`.

The implementation was corrected in commit `f34f6ea9c2e3f08c7a7604872434b6d526c97618` to include pattern metadata in the normalized output and to emit only explicitly placed punctuation. This correction has **not yet been rerun**. Therefore the first run remains a failed run, and ECP-MC-3A acceptance is not claimed.

## 5. Current acceptance matrix

| Acceptance area | Current evidence | Status |
|---|---|---|
| EGC implementation | S0V1 official suite 853/853 for exact candidate | PASS |
| Duplicate instance identity | focused unit test passed in first run | PASS — first-run evidence |
| Deterministic fixture-scoped IDs | focused unit test passed in first run | PASS — first-run evidence |
| Group/ungroup preservation | integration and operation tests passed in first run | PASS — first-run evidence |
| Mode switch / no inferred boundaries | operation and integration tests passed in first run | PASS — first-run evidence |
| Punctuation lifecycle | first-run tests passed before serializer correction | PASS — first-run evidence |
| Shared output pattern/provenance contract | serializer omission found; fix committed, not rerun | NOT VERIFIED |
| Full 3A suite | 50/51 first run; correction pending rerun | NOT ACCEPTED |
| Cross-platform runtime | only Linux CPython 3.13.18 tested | NOT VERIFIED |
| Human linguistic correctness | no human review | UNVERIFIED |

## 6. Workflow dispatch limitation

The new test workflow is currently present on the research branch. GitHub's manual `workflow_dispatch` interface only exposes a workflow after its definition is also present on the repository's default branch. The GitHub connector available here can read workflow runs and logs but has no dispatch action. The first run occurred through the branch push trigger; subsequent commits created through the connected GitHub integration did not produce a new run in the observed Actions list. A manual dispatch therefore requires adding this test-only workflow definition to `main`, then selecting `study/japanese-example-corpus-pipeline` in the Actions branch selector. No such default-branch write has been made.

## 7. Scope and exclusions

- No changes to `app.py`, `gameplay_test_app.py`, `prototype_app.py`, `src/game/`, Sentence Engine, Dictionary Engine, Scenario v1, SentenceData v2, CTF, Player Data or existing gameplay modules.
- No `jitendex.db`, CT-5, external corpus, login, persistence, multiplayer, UI or production connection.
- No global requirements change.
- No merge, deploy, force-push or history rewrite.
- ECP-MC-3A remains in progress until the corrected full suite and acceptance review pass.
