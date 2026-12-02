# CT-2 Character Composition Layer — Implementation and Test Audit

**Project:** Kotoba no Tsukaikata Lab  
**Phase:** CT-2 core data model and pure editing engine  
**Date:** 2026-12-02  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 — Draft/Open/Unmerged  
**Status:** Core model and editing operations implemented; focused CI passed

## 1. Scope delivered

CT-2 adds an isolated, immutable Character Composition model and pure editing operations:
- Character Occurrence records with stable occurrence and Character Instance identities.
- Player-created Text Spans with explicit occurrence references.
- Composition with mode, ordered occurrences, spans, revision, edit history, and raw text.
- Shared Composition Output Contract v1.0 for both Word-first and Sentence-first.
- Selection/reservation, removal/release, clear, reorder, span create/split/merge/ungroup, mode switch, and output generation.
- Structural validation for identity, sequence, span references, overlap, contiguity, raw text, and punctuation occurrence references.

CT-2 implements strict JSON-compatible Composition Output serialization and parsing (`to_dict`, `from_dict`, deterministic `to_json`, and `from_json`) with round-trip and rejection tests. CT-2 does not implement a canonical digest, Workspace UI, undo/redo UI, Character-to-Construction mapping, Word recognition, dictionary lookup, linguistic segmentation, Scenario integration, or World Pickup conversion.

## 2. Exact file change audit

| Path | Operation | Before | After |
|---|---|---|---|
| src/game/character_tokens/composition_models.py | Add then modify | No Composition records | Adds CharacterOccurrence, TextSpan, CompositionEdit, Composition, CompositionOutput, mode enum, versioned logical output contract; later enforces one EGC per occurrence surface |
| src/game/character_tokens/composition_engine.py | Add then modify | No Composition operations | Adds pure selection, removal, clear, reorder, span edit, mode switch, output operations; later requires matching CharacterSourceRecord and keeps span order aligned during reorder |
| src/game/character_tokens/__init__.py | Modify | Exposed CT-1 models only | Exports CT-2 models, engine, and errors |
| tests/test_character_composition.py | Add then modify | No CT-2 tests | 16 focused tests for composition identity, modes, spans, reservation, raw text, punctuation, history, output validation, and JSON round-trip/strict parsing |
| .github/workflows/character-token-foundation-tests.yml | Modify | Ran only CT-1 test file | Runs all tests matching test_character_*.py, covering CT-1 and CT-2 |
| .github/workflows/full-repository-test-suite.yml | Modify | Did not run for this PR branch/base; application dependency step omitted regex | Adds current Test Lab PR base/head to triggers and installs pinned regex before full suite |

The CT-1 package files and requirements pin were not changed by CT-2 except the public package export file noted above.

## 3. Technical behavior

### 3.1 Identity and source traceability

- Each CharacterOccurrence has a unique occurrence ID and references one Character Instance.
- Occurrences snapshot definition ID, source record ID, surface, and category.
- One Character Instance may occur at most once in a Composition.
- Selection requires the Character Instance, Character Definition, and Character Source Record to agree.
- Selection reserves the inventory instance for the active composition.
- Removing an occurrence releases the instance without deleting it or changing acquisition sequence.

### 3.2 Text Span invariants

- A TextSpan is an explicit player-authored grouping.
- It contains non-empty ordered occurrence IDs.
- All references must resolve to the same Composition.
- Spans must be contiguous in current occurrence order.
- Spans cannot overlap.
- Reordering within a span updates the span's occurrence order.
- A reorder that makes a span discontiguous is rejected.
- Splitting preserves the first span ID and creates a new ID for the second part.
- Merging requires adjacent left-to-right spans and creates a new span ID.
- Removing a character removes its reference from a span; remaining members stay grouped if any remain.
- No operation assigns a lexical or grammatical role.

### 3.3 Composition and output

- Composition stores mode, ordered occurrences, spans, revision, edit history, and optional Scenario ID.
- Raw text is reconstructed by concatenating the original occurrence surfaces in sequence order.
- Every mutation creates a new immutable Composition revision and a CompositionEdit record.
- Word-first and Sentence-first use the same Composition records and Output Contract.
- Mode switching preserves occurrence identity, order, spans, and raw text.
- Composition Output v1.0 includes ordered occurrences, spans, raw text, punctuation occurrence IDs, provenance, mode, Scenario ID, and exact revision.
- Strict JSON to_dict/from_dict/to_json/from_json is implemented; unknown/missing keys and inconsistent raw text/punctuation references are rejected.
- JSON output is deterministic (sorted keys, compact separators, ensure_ascii=False) and preserves Japanese raw surfaces.
- Unicode surfaces are validated as exactly one EGC; no normalization or text substitution is performed.

### 3.4 Inventory behavior

- Selection transitions AVAILABLE → RESERVED for the Composition.
- Removal/clear transitions RESERVED → AVAILABLE.
- A reserved instance cannot be selected by another Composition.
- Submit/output generation does not consume inventory.
- The explicit consume primitive remains separate and is not called by the Composition engine.

## 4. Test evidence

### 4.1 CT-1 + CT-2 focused CI

Workflow: [Character Token Foundation Tests](https://github.com/hinoki-jp/fixed1/actions/runs/46778402444)

- Commit: 6644765ddb19e559f48ebe6db3a06d48c8abe536
- Runtime: CPython 3.14.10
- Dependency: regex==2026.11.30 exact-version verification passed
- Package compile: passed
- Test command: python -m unittest discover -s tests -p "test_character_*.py" -v
- Result: **33 tests passed; OK**
- Overall workflow: success

### 4.2 Existing gameplay regression tests

Workflow: [Streamlit Gameplay Test Lab v2](https://github.com/hinoki-jp/fixed1/actions/runs/46778402515)

- Runtime: Python 3.14.6
- Application/gameplay compile: passed
- Existing gameplay unit tests: **21 tests passed; OK**
- Overall workflow: success

### 4.3 Full repository regression suite

Workflow: [Full Repository Test Suite](https://github.com/hinoki-jp/fixed1/actions/runs/46778402497)

- Runtime: Python 3.12
- Pinned NLP dependencies and real ja_ginza model verification: passed
- Test command: python -m unittest discover -s tests -p "test_*.py" -v
- Result: **384 tests passed; OK**
- Overall workflow: success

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

The Composition package depends only on the new Character Token models, inventory, and grapheme adapter. It does not import or call the existing Construction or Evaluation modules.

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Text Span silently treated as a word | Span remains player-authored and has no linguistic role |
| Span becomes discontiguous after reorder | Reorder validates and rejects invalid grouping; internal order is updated for valid grouped moves |
| Same instance used twice | Inventory reservation and per-composition uniqueness |
| Character Instance / Source Record mismatch | Selection validates the source and definition references |
| Raw text is rewritten | Output reconstructs from original occurrence surfaces; no normalization |
| Punctuation position is lost | Punctuation remains an occurrence and output lists exact punctuation occurrence IDs |
| Mode switch loses data | Mode switch changes only mode and revision; occurrences/spans/text remain unchanged |
| Output is associated with a later edit | Output includes exact composition revision and immutable provenance |

## 7. Remaining work

1. Canonical digest algorithm for Composition Output remains open; strict JSON serialization is implemented.
2. Define explicit Composition state and completeness mapping without conflating structural state with language evaluation.
3. Design Character-to-Construction Adapter against existing C2.4/S5 contracts; do not infer Text Span = Lexical Occurrence.
4. Add undo/redo or revision restoration operations if needed by Workspace.
5. CT-3 mode-aware workflow API is now added; Workspace UI design/implementation remains outstanding. See docs/character-token-ct3-dual-composition-workflows.md.
6. CT-4 Construction integration.
7. CT-5 Challenge/Guided integration.
8. CT-6 World Pickup Entity to Character Instance conversion and gameplay integration.
9. Verify Windows/local and target Streamlit deployment installation.
10. Run the full repository-wide suite before final handoff.

## 8. Change-control statement

- CT-2 is additive and isolated.
- No existing World, GameSession, Construction, Sentence, Scenario v1, C1/S5, Dictionary, app.py, or deployment behavior was modified.
- PR #30 remains Draft/Open/Unmerged; no merge performed.
- The delivered result is a data model and pure composition engine, not a playable Workspace or integrated Japanese sentence game.


## Audit correction — JSON Output status (2026-12-02)

- Corrected the Scope Delivered section: the previous sentence incorrectly listed JSON serialization as not implemented, despite the implementation details and tests later in this same report documenting it.
- Strict JSON v1.0 serialization/parsing is implemented and tested. Canonical digest remains open.
- No runtime or test files changed in this correction; no tests run (documentation-only).


## CT-3 continuation note — 2026-12-02

CT-3 now adds a separate mode-aware workflow facade and focused tests. CT-2 data models, editing engine, and Composition Output v1.0 remain unchanged. The detailed CT-3 behavior, file audit, tests, protected boundaries, and remaining work are recorded in docs/character-token-ct3-dual-composition-workflows.md.

This note does not change the historical CT-2 test evidence above. CT-3 validation must be taken from CI for the latest PR head, not inferred from the earlier CT-2 runs.


## CT-3 validation and CT-4 design continuation — 2026-12-02

CT-3 mode-aware workflows are implemented in a separate facade; CT-2 model and engine remain unchanged.

Successful CI on code commit 43c2cf1ce6a8b0fb5f59262d6a39fccd705fb5a9:
- Character Token Foundation: 41 tests passed (CPython 3.14.10).
- Gameplay Test Lab: 21 tests passed (Python 3.14.6).
- Full Repository Test Suite: 392 tests passed (Python 3.12), including dependency consistency and real ja_ginza 5.3.0 model loading.

CT-4 is now documented as a design-only adapter contract in docs/character-token-ct4-construction-adapter-design.md. It requires explicit player construction mapping and must not treat Text Span as a lexical occurrence. No CT-4 runtime adapter or existing Construction/C1/S5 changes have been made.


## CT-4 adapter core validation — 2026-12-02

The additive Character-to-Construction adapter is implemented in src/game/character_construction/ and documented in docs/character-token-ct4-construction-adapter-design.md.

Successful CI on code commit 2c3fd2274a7a156e65d74b71af40a0cfb8a4dd34:
- Character Token Foundation: 59 tests passed on CPython 3.14.10.
- Gameplay Test Lab: 21 tests passed on Python 3.14.6.
- Full Repository Test Suite: 410 tests passed on Python 3.12, with dependency consistency and real ja_ginza 5.3.0 model load.
No local Python execution is claimed.

CT-4 emits S5.0 construction components only. It does not build a full SubmissionSnapshot, call S5.3, change the current GameSession, or modify C1/S5/Scenario Schema v1.
