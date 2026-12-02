# CT-1 Character Token Foundation — Implementation and Test Audit

**Project:** Kotoba no Tsukaikata Lab  
**Phase:** CT-1 (isolated foundation slice)  
**Date:** 2026-12-02  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 — Draft/Open/Unmerged  
**Status:** Implemented; focused CI tests passed

## 1. Scope delivered

Implemented the first isolated Character Token foundation slice:
- Unicode Extended Grapheme Cluster segmentation adapter.
- Immutable Character Definition, Character Source Record, and Character Instance models.
- Character categories and Scenario-specific source classification.
- Immutable Character Inventory with acquisition, reservation, release, and explicit consume operations.
- Reference validation between Character Instance, Character Definition, and Character Source Record.
- Focused tests and a dedicated Python 3.14 GitHub Actions workflow.

This is CT-1 only. Character Occurrence, Text Span, Composition, Composition Output serialization, Workspace UI, World Pickup conversion, and Construction integration are not implemented.

## 2. Exact file change audit

| Path | Operation | Before | After |
|---|---|---|---|
| src/game/character_tokens/grapheme_segmenter.py | Add | No Character Token EGC segmenter | Pinned regex EGC segmentation via \X; preserves raw surfaces |
| src/game/character_tokens/character_models.py | Add | No Character Definition/Instance/source contracts | Enums, frozen dataclasses, EGC validation, ID validation, explicit instance-reference validator |
| src/game/character_tokens/inventory.py | Add | No Character Token Inventory | Frozen inventory with unique IDs, contiguous acquisition order, acquire/reserve/release/consume |
| src/game/character_tokens/__init__.py | Add | No package public API | Exports isolated CT-1 models, segmenter, validator, and inventory |
| tests/test_character_token_foundation.py | Add | No CT-1 focused tests | 17 focused tests for Unicode, identity, source, inventory, reservation, and punctuation |
| requirements.txt | Modify | No direct grapheme segmentation dependency | Added regex==2026.11.30 |
| .github/workflows/character-token-foundation-tests.yml | Add | No CT-1-specific CI workflow | Python 3.14 workflow installs pinned regex, compiles package, runs focused tests |
| docs/character-token-composition-architecture-v1.md | Modify | Architecture spec described Unicode implementation as open and RELEASED as a state | Records selected EGC implementation and CT-1 status; clarifies release as a transition to AVAILABLE |
| docs/character-token-composition-architecture-notes-th.md | Modify | Thai companion described all runtime work as future | Adds current CT-1 delivery status and explicit non-delivered items |
| docs/character-token-ct0-repository-compatibility-review.md | Modify | CT-1 gate open pending Unicode choice | Records selected package and CT-1 implementation/test result |
| docs/streamlit-gameplay-test-lab-v2.md | Modify | Test Lab documentation had stale movement-profile wording and no new architecture boundary | Adds Character Token separation and supersedes stale historical Q31 wording |
| docs/world-token-gameplay-invariants.md | Modify | No Character Token boundary section | Adds Section 20 distinguishing current WordToken runtime from future Character Token architecture |
| docs/token-autonomous-movement-design.md | Modify | Movement design referred to current WordToken without explicit future pickup/instance separation | Adds future World Pickup / Character Instance boundary |
| docs/character-token-ct0-repository-compatibility-review.md | Add | No consolidated CT-0 source compatibility report | Records source findings, protected boundaries, CT-1 gates, and risks |
| docs/character-token-composition-architecture-v1.md | Add | No full Character Token architecture specification | Adds complete English architecture specification |
| docs/character-token-composition-architecture-notes-th.md | Add | No Thai explanatory companion | Adds complete Thai explanation and decision record |
| docs/character-token-ct1-foundation-implementation.md | Add | No CT-1 implementation audit | This file records exact paths, behavior, tests, risks, and remaining work |

The documentation files added/modified in this table are recorded to preserve the complete handoff history. Runtime code changes are limited to the four new package files; tests, dependency manifest, and workflow are separate changes.

## 3. Technical behavior

### 3.1 Unicode segmentation

- Uses regex==2026.11.30 and the \X grapheme matcher.
- Policy identifier: UAX29-EGC-Unicode18.0.0-regex2026.11.30.
- One Character Definition surface must be exactly one EGC and must not be whitespace.
- No NFC/NFD normalization or substitution is performed.
- Precomposed and decomposed dakuten surfaces are retained exactly as supplied.
- Small kana remain separate EGCs in the intended model: きゃ → き + ゃ.

### 3.2 Models

- CharacterCategory: HIRAGANA, KATAKANA, KANJI, SMALL_KANA, LONG_VOWEL_MARK, PUNCTUATION, OTHER.
- TokenSourceType: REQUIRED, ALTERNATIVE, DECOY.
- InventoryStatus: AVAILABLE, RESERVED, CONSUMED.
- CharacterDefinition validates stable ID, category, one EGC surface, and policy version.
- CharacterSourceRecord carries Scenario identity/version, Character Definition reference, and source type.
- CharacterInstance carries a unique ID, Definition reference, Source Record reference, acquisition sequence, and reservation/lifecycle state.
- validate_character_instance_references rejects missing references and a Source Record that points to a different Definition.

### 3.3 Inventory

- Inventory is immutable and ordered.
- Instance IDs must be unique.
- Acquisition sequence must be contiguous from 1 and match tuple order.
- acquire appends only the next sequence and only AVAILABLE instances.
- reserve changes AVAILABLE to RESERVED and binds one composition ID.
- release requires the owning composition ID and returns RESERVED to AVAILABLE without changing instance identity or acquisition order.
- consume is an explicit primitive; Submit does not call it automatically.
- RELEASED is not a persisted status; it describes the release transition.

## 4. Test evidence

### 4.1 Character Token focused tests

GitHub Actions workflow: [Character Token Foundation Tests](https://github.com/hinoki-jp/fixed1/actions/runs/46777563777)

- Commit under test: 7e22dd5142faf49b82af91d093c6a97747713886
- Runtime: CPython 3.14.10 on Ubuntu 26.04
- Dependency: regex 2026.11.30 installed and exact version assertion passed
- Package compile step: passed
- Test command: python -m unittest discover -s tests -p "test_character_token_foundation.py" -v
- Result: **17 tests passed; OK**
- Workflow conclusion: success

### 4.2 Existing gameplay regression tests

GitHub Actions workflow run: [Streamlit Gameplay Test Lab v2](https://github.com/hinoki-jp/fixed1/actions/runs/46777563824)

- Commit merge under test: 18695497f1635013008700b866e58ae539104ded (PR #30 test merge containing CT-1 changes)
- Runtime: Python 3.14.6
- Compile application/gameplay modules: passed
- Existing gameplay unit-test step: **21 tests passed; OK**
- The workflow job was subsequently cancelled by GitHub concurrency after the test step had completed successfully; therefore the test-step result is reported, not an overall successful workflow conclusion.

No claim is made that the full repository-wide test suite was run.

## 5. Architecture boundaries verified

No changes were made to:
- src/game/world_core.py
- src/game/token_lifecycle.py
- src/game/game_session.py
- src/game/construction_state.py
- src/game/particle_composer.py
- src/game/sentence_reconstructor.py
- src/game/scenario_model.py
- src/game/language_evaluation/*
- Sentence Engine modules or SentenceData
- Scenario Schema v1 or scenario data
- Dictionary Engine
- app.py
- gameplay_test_app.py
- deployment target, main file, PR base, or branch

The new package imports no World Core, GameSession, Construction, Sentence, Dictionary, or Evaluation module. It is an additive domain foundation.

## 6. Risks and mitigation

| Risk | Mitigation/status |
|---|---|
| EGC package changes Unicode behavior | Pin exact package and record Unicode policy version; add regression fixtures |
| Different Python/platform wheel availability | CI verifies CPython 3.14 Linux; Windows/local and Streamlit deployment validation remain outstanding |
| Category misclassification | Category is authored metadata; no heuristic auto-classifier is included |
| Orphaned Definition/Source IDs | Explicit validator is provided; a catalog/repository boundary remains future work |
| Inventory reuse across drafts | One active reservation per instance is enforced |
| Accidental consumption on Submit | No Submit adapter exists; consume is explicit only |
| Current World code is changed accidentally | New package is isolated; no imports/dependencies from World |
| Unicode normalization changes player input | Raw surfaces are preserved; normalization is not applied |

## 7. Remaining work

1. Verify dependency installation on the user's Windows environment and target Streamlit deployment.
2. Add a versioned Character Definition / Source Record repository or catalog if required by CT-1 completion.
3. Complete CT-1 review and freeze its public contract.
4. CT-2: CharacterOccurrence, TextSpan, Composition, revision history, raw text reconstruction, and Composition Output Contract.
5. CT-3: Word-first and Sentence-first editing over one shared data model.
6. CT-4: explicit adapter design against current Construction/C2.4 contracts.
7. CT-5: Challenge/Guided visibility and hint boundaries.
8. CT-6: World Pickup Entity to Character Instance conversion with World/Token regression tests.

## 8. Change-control statement

- No current WordToken, World Core, Token Lifecycle, Construction, Sentence, Scenario v1, C1/S5, or deployment behavior was replaced.
- No PR merge was performed.
- PR #30 remains Draft/Open/Unmerged.
- The CT-1 implementation is a foundation only; it is not the playable Character Token gameplay loop.


## 9. Latest PR validation — 2026-12-02

The latest PR-triggered validation on the current documented head completed successfully:
- Character Token Foundation workflow run 46777736330: overall job success; CPython 3.14.10; dependency verification and package compile passed; **17 tests passed**.
- Gameplay Test Lab workflow run 46777736309: overall job success; Python 3.14.6; application/gameplay compile passed; **21 gameplay tests passed**.
- Both jobs checked out the PR merge commit for the current head at validation time.
- No full repository-wide unittest discovery was run by these two workflows.
