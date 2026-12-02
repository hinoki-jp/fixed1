# CT-3 Dual Composition Workflows — Design and Implementation Audit

**Project:** Kotoba no Tsukaikata Lab / ことばの使い方ラボ  
**Phase:** CT-3 — Word-first and Sentence-first workflow core  
**Date:** 2026-12-02  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 — Draft / Open / Unmerged  
**Status:** Mode-aware workflow API implemented; focused, gameplay, and full-repository CI passed on code commit 43c2cf1ce6a8b0fb5f59262d6a39fccd705fb5a9  
**Scope:** Additive Character Composition package only

## 1. Purpose

CT-2 established the immutable Composition records, Text Span model, shared Composition Output Contract v1.0, and low-level editing engine. CT-3 makes the two approved composition modes operationally distinct without creating two data models or changing the output contract.

- **Word-first:** the player arranges characters to form player-defined Text Spans, then arranges complete Text Spans as sentence-level building units.
- **Sentence-first:** the player arranges Character Occurrences directly in sentence order; Text Spans remain optional and may be created later.
- Both modes preserve the same Character Instance / Character Occurrence identity, raw text, provenance, punctuation positions, and versioned output envelope.

This phase does not implement the Workspace UI or connect Composition to Construction.

## 2. CT-3 adopted workflow defaults

The following are explicit, bounded workflow defaults derived from the approved Word-first / Sentence-first distinction. They are not linguistic rules and may be revised through design change control.

### 2.1 Word-first

1. Character Occurrences are selected from the shared Inventory.
2. Characters may be rearranged while forming Text Spans.
3. If Text Spans already exist, character-level rearrangement must preserve their relative span order. A player can ungroup a span before moving its characters elsewhere.
4. To arrange completed groups as sentence units, every active Character Occurrence must belong to exactly one Text Span.
5. A Text Span may contain one character. This permits particles and punctuation to remain individually grouped without assigning them grammatical roles.
6. The player may then reorder the Text Spans as atomic groups. The character order inside each span is preserved.
7. Reordering spans changes only Composition Order; it does not change acquisition order or Character Instance identity.

The complete-coverage rule applies only to the explicit reorder_word_spans operation. A partial draft remains valid and editable; it is not automatically invalid or linguistically wrong.

### 2.2 Sentence-first

1. Character Occurrences are selected from the same Inventory and model.
2. The player directly reorders the complete Character Occurrence sequence.
3. Text Spans are optional and may be created, split, merged, or removed when useful for later construction mapping.
4. Existing Text Spans must remain contiguous and non-overlapping after a reorder; invalid edits are rejected without mutating the previous immutable Composition.
5. No automatic word segmentation or grammatical role assignment occurs.

### 2.3 Mode switching and output parity

- Switching mode changes the mode metadata and creates a new immutable revision.
- It preserves raw text, occurrence IDs, Character Instance IDs, span membership, and provenance.
- Switching does not auto-group, auto-segment, or rewrite text.
- Both modes call the same CompositionOutput v1.0 contract.
- The output records the mode used for traceability; the meaning and shape of the other output fields remain shared.

## 3. Implementation

### 3.1 New file

**src/game/character_tokens/composition_workflows.py — Add**

Adds:
- CompositionWorkflowError: explicit error for mode misuse or incomplete Word-first span ordering.
- CharacterCompositionWorkflow: mode-aware use-case facade over the existing CharacterCompositionEngine.
- reorder_sentence_characters: Sentence-first direct character ordering.
- reorder_word_characters: Word-first character ordering while retaining the relative order of existing spans.
- reorder_word_spans: Word-first atomic span ordering, requiring every occurrence to be covered exactly once.
- switch_mode: delegates to the lossless CT-2 mode switch.
- to_output: delegates to the shared Composition Output v1.0 contract.

The facade contains no UI, Dictionary, GiNZA, Construction, Scenario-schema, or Evaluation dependency.

### 3.2 Modified files

| Path | Operation | Before | After |
|---|---|---|---|
| src/game/character_tokens/__init__.py | Modify | Exported CT-1 / CT-2 models and engine | Also exports CharacterCompositionWorkflow and CompositionWorkflowError |
| tests/test_character_composition_modes.py | Add | No CT-3 workflow tests | Focused tests for both workflows, mode guards, span coverage/order, lossless switching, shared output shape, and no linguistic-role fields |

The existing CT-2 composition_engine.py, Composition model, and Output Contract v1.0 are not changed by CT-3.

## 4. Test coverage added

The new test module covers:

1. Sentence-first direct character ordering reconstructs 私は行きます.
2. Word-first groups characters and then reorders Text Spans to reconstruct 私は学校に行きます.
3. Word-first span ordering rejects a partial grouping that leaves occurrences ungrouped.
4. Word-first character rearrangement may reorder characters within a span.
5. Word-first character rearrangement cannot silently reorder whole spans; the explicit span operation is required.
6. Mode-specific operations reject use under the wrong mode.
7. Mode switching preserves raw text, occurrence/instance identities, spans, and shared output contract.
8. Both modes emit the same contract field shape and do not expose grammar/particle-role assignments.

Test command in CI:
python -m unittest discover -s tests -p "test_character_*.py" -v

The new tests have been committed and passed in the following PR workflows on code commit 43c2cf1ce6a8b0fb5f59262d6a39fccd705fb5a9:
- Character Token Foundation CI run 46779245593: 41 tests passed on CPython 3.14.10; compile and pinned regex verification passed.
- Gameplay Test Lab CI run 46779245575: 21 tests passed on Python 3.14.6.
- Full Repository Test Suite run 46779245513: 392 tests passed on Python 3.12; dependency consistency and real ja_ginza 5.3.0 model load passed.
All three workflows completed successfully. These are CI results; no local Python execution is claimed.

## 5. Architecture boundaries

Verified intent of this change:
- CT-1 Character Definition / Source Record / Instance / Inventory: unchanged.
- CT-2 Composition models and Output Contract v1.0: unchanged.
- Existing World Core and WordToken runtime: unchanged.
- Token Lifecycle and current Test Lab: unchanged by CT-3.
- Existing GameSession / ConstructionState / SentenceReconstructor: unchanged.
- Sentence Engine / SentenceData: unchanged.
- Scenario Schema v1 and scenario data: unchanged.
- C1/S5 Language Evaluation contracts: unchanged.
- Dictionary Engine: no dependency added.
- app.py: untouched.
- gameplay_test_app.py: untouched by CT-3.
- No UI, persistence, score, AI, or deployment changes.

The World Pickup Entity → Character Instance conversion remains CT-6 work. The current World Test Lab still carries WordToken / InventoryEntry and is not yet a Character Token runtime.

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Word-first and Sentence-first become two separate data systems | Both use CT-2 Composition and CompositionOutput v1.0 |
| Word-first span reorder splits or loses character groups | Complete-coverage check and existing Composition invariant validation |
| A Text Span is mistaken for a linguistic word | Workflow APIs call it a player-authored span only; no lexical role field exists |
| Character IDs change during mode switch or reorder | Operations use stable occurrence and instance IDs |
| Sentence-first silently receives dictionary segmentation | No Dictionary/GiNZA dependency or segmentation operation |
| Incomplete drafts are marked wrong | Partial grouping is editable; only span-reordering action has a complete-coverage precondition |
| Existing systems are destabilized | New facade remains in the additive character_tokens package |

## 7. Remaining work

1. Confirm latest Character Token CI and full repository CI for the current PR head.
2. Review the CT-3 workflow API and tests.
3. Design the Composition Workspace UI separately; UI is not implemented here.
4. Add explicit undo/redo or revision restoration if the Workspace interaction design requires it.
5. Design CT-4 Character-to-Construction Adapter against actual C2.4/S5 contracts.
6. Keep CT-5 Challenge/Guided presentation and hint integration separate.
7. Keep CT-6 World Pickup Entity → Character Instance acquisition and World integration separate.
8. Validate Windows/local dependency installation and target Streamlit deployment before release.

## 8. Change audit

- **Instruction source:** user approved continuing the Character Token & Composition architecture and implementation on 2026-12-02, with urgency to complete before travel on December 5.
- **Files added:** src/game/character_tokens/composition_workflows.py; tests/test_character_composition_modes.py; this audit document.
- **Files modified:** src/game/character_tokens/__init__.py.
- **Behavior before:** CT-2 stored the selected mode and allowed lossless switching, but had no dedicated mode-aware workflow API. Word-first and Sentence-first were therefore represented in the model but not clearly separated at the use-case boundary.
- **Behavior after:** callers have explicit mode-specific operations. Word-first supports character arrangement and complete-span arrangement; Sentence-first supports direct character ordering. Both return the same Composition Output v1.0.
- **Technical details:** immutable Composition revisions remain owned by CT-2 engine; workflow facade validates mode and ordering constraints, then delegates state changes to that engine. No linguistic interpretation is introduced.
- **Architecture boundaries:** all protected modules listed in Section 5 remain unchanged.
- **Reason / expected effect:** make the two gameplay composition approaches genuinely distinct while retaining one source of truth and one output contract.
- **Regression risks:** incorrect mode guard or span-order validation; mitigated by focused tests and CI.
- **Tests:** eight CT-3 tests authored and passed as part of the 41-test Character Token workflow. Gameplay regression: 21 passed. Full repository suite: 392 passed. No local test run is claimed.
- **Not implemented:** Workspace UI, undo/redo UI, construction mapping, Scenario authoring integration, World pickup conversion, Challenge/Guided integration, deployment validation.
