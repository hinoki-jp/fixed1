# Character Token & Composition Architecture Specification v1

**Project:** ことばの使い方ラボ (Kotoba no Tsukaikata Lab)  
**Status:** Architecture baseline approved; CT-1/CT-2 core slices and CT-3 mode-aware workflow API implemented; CT-4 mapping adapter, Character Profile Repository, Context/Intent resolver, Scope Registry Repository, and S5.0 Snapshot assembly boundary implemented; Workspace UI, CT-5 and CT-6 remain  
**Version:** 1.0  
**Decision date:** 2026-12-02  
**Compatibility target:** Existing World / Game / Construction / Sentence / Language Evaluation architecture

> This specification adds a new gameplay-facing foundation. It does not authorize replacing or modifying the current Word Token Test Lab, Sentence Engine, SentenceData, Scenario Schema v1, Construction contracts, C1/S5 evaluation contracts, protected app.py, or deployment configuration.

## 1. Purpose and product intent

The player acquires one visible Japanese character unit at a time, then uses a separate Composition Workspace to arrange acquired characters into text. The player may work in either of two modes:

1. **Word-first:** group characters into player-defined text spans before arranging those spans as a sentence.
2. **Sentence-first:** arrange characters directly in sentence order and create text spans only when useful or required by the next construction stage.

Both modes share one Character Token model, one composition data model, and one Composition Output Contract. They converge on the existing Construction Layer through a new, explicit adapter boundary.

The objective is to let players participate in forming Japanese words and sentences without turning Character Composition into a dictionary, morphological analyzer, grammar checker, or language evaluator.

## 2. Normative language and decision status

The terms **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** describe requirements.

Decision labels:
- **Confirmed baseline:** explicitly present in the approved design direction.
- **Adopted design default:** a bounded recommendation selected to make the architecture implementable; it remains revisable through change control.
- **Open:** requires further evidence or an explicit product decision before the dependent behavior is implemented.

The user authorized continuation of architecture work on 2026-12-02. This authorization covers specification, planning, and staged implementation proposals. It does not silently authorize edits to protected or existing runtime systems.

## 3. Confirmed design decisions

| ID | Decision | Baseline |
|---|---|---|
| D-01 | Acquisition unit | Character Token |
| D-02 | Visible character unit | Unicode Extended Grapheme Cluster (EGC) |
| D-03 | World source mix | Required, Alternative, Decoy |
| D-04 | Punctuation | Separate Character Token category |
| D-05 | Composition location | Separate Composition Workspace |
| D-06 | Composition modes | Word-first and Sentence-first |
| D-07 | Shared construction | Both modes use one output contract and Construction Layer |
| D-08 | Instance identity | Every acquired instance has a unique stable ID |

## 4. Core architecture principles

1. A Character Token is a gameplay-acquired character unit, not a linguistic word.
2. A World Pickup Entity is not the Character Instance it yields.
3. Character Composition preserves player input; it does not determine grammatical correctness.
4. Character Composition MUST NOT automatically assign lexical, grammatical, or particle roles.
5. The player controls character selection, ordering, grouping, splitting, merging, removal, and restoration.
6. Acquisition Order, Composition Order, and Construction Order are distinct.
7. Raw player construction MUST be preserved exactly.
8. Challenge and Guided share underlying Character Instance and construction semantics; they may differ in guidance and presentation.
9. No evidence does not mean the player is wrong.
10. Language evaluation occurs only through the existing explicit-submit boundary.
11. Character Composition introduces no Dictionary, GiNZA, AI, or external language-evaluation dependency.
12. Character Token category and gameplay source are not language-quality labels.

## 5. Terminology and identity boundaries

### 5.1 Character Definition

A reusable definition of a visible character unit, such as 学, 校, が, or 。. It describes what is displayed and how the unit is classified. It is not an acquired object and does not contain Scenario-specific Required/Alternative/Decoy status.

### 5.2 Character Instance

One individually acquired instance referencing a Character Definition. Two instances displaying the same grapheme MUST have different IDs and retain independent provenance.

### 5.3 World Pickup Entity

A temporary object in the World with a location and gameplay lifecycle. It may move, expire, leave the World, or be collected. On successful collection it yields a Character Instance according to its source record.

The existing Test Lab currently models a stationary WordToken directly in WorldState and InventoryEntry. That is the current implementation, not the future Character Token model. The new architecture MUST NOT retrofit or reinterpret that runtime in this design-only phase. A future adapter/migration must explicitly separate World Pickup identity from the acquired Character Instance.

### 5.4 Character Occurrence

One use of a Character Instance in one Composition. It has its own occurrence ID and position and points back to exactly one Character Instance.

### 5.5 Text Span

A player-created, ordered grouping of Character Occurrences. A Text Span is not automatically a dictionary entry, word, bunsetsu, morpheme, accepted answer, or linguistically verified unit.

### 5.6 Lexical Occurrence

A construction-layer concept representing a lexical unit in a particular construction. It is distinct from a Text Span and receives its own stable occurrence identity. Mapping from one or more Text Spans / Character Occurrences to a Lexical Occurrence must be explicit and validated.

## 6. System architecture and ownership

~~~text
World / Player Layer
  └─ World Pickup Entity lifecycle and collection
       └─ Character Token System
            ├─ Character Definition
            ├─ Character Instance
            ├─ Source Record
            └─ Character Inventory
                 └─ Character Composition Layer
                      ├─ Word-first workflow
                      └─ Sentence-first workflow
                           └─ Composition Output Contract
                                └─ Character-to-Construction Adapter
                                     └─ Existing Construction Layer
                                          └─ Existing explicit Submit boundary
                                               └─ Existing Language Evaluation Engine
~~~

### 6.1 World / Player Layer

Owns navigation, pickup placement/movement, pickup lifecycle, collection, and World safety. It does not decide how acquired characters are used in a sentence.

### 6.2 Character Token System

Owns character definitions, acquired instances, Scenario-specific source records, instance identity, acquisition provenance, and inventory availability/reservation.

### 6.3 Character Composition Layer

Owns selection of acquired instances, occurrence ordering, span editing, raw-text reconstruction, composition state, and provenance. It does not infer language roles or quality.

### 6.4 Character-to-Construction Adapter

Owns explicit, validated mapping from Composition Output to existing Construction input. It must preserve source identities and report missing/ambiguous mappings. It must not guess a word boundary, particle host, or lexical role.

### 6.5 Existing Construction Layer

Retains its existing responsibilities: lexical occurrences, particle assignment, particle-host relationships, construction order, incomplete/editable state, and preservation of multiple possible constructions. Character Composition does not replace it.

### 6.6 Existing Language Evaluation Engine

Retains the four independent dimensions: Grammar, Naturalness, Context, and Meaning. Existing C1/S5 contracts and explicit-submit semantics remain authoritative. Character count, collection speed, source type, and composition mode MUST NOT be converted into language-quality scores.

## 7. Character Definition data model

Proposed immutable fields:

| Field | Type / purpose |
|---|---|
| character_definition_id | Stable non-empty identifier |
| surface | Exactly one supported EGC, preserved as authored |
| category | Character category enum |
| unicode_policy_version | Segmentation/normalization policy identifier |
| metadata | Optional non-linguistic display metadata, schema-controlled |

A Character Definition MUST NOT contain a fixed grammatical role. For example, は is not globally classified as a particle; its function depends on its use and construction context.

### 7.1 Initial categories

- HIRAGANA: あ, き, の
- KATAKANA: ア, キ, ノ
- KANJI: 私, 学, 校
- SMALL_KANA: ゃ, ゅ, ょ, っ
- LONG_VOWEL_MARK: ー
- PUNCTUATION: 。, 、, ！, ？
- OTHER: explicitly supported EGCs not covered above

Category is a display/character-classification property, not a grammar label. The initial category taxonomy may be extended through versioned schema changes.

## 8. Character Instance and source records

### 8.1 Character Instance

Proposed immutable fields:

| Field | Purpose |
|---|---|
| character_instance_id | Globally unique acquired-instance identity |
| character_definition_id | Definition reference |
| source_record_id | Exact pickup/source provenance |
| acquisition_sequence | Monotonic acquisition order within its owning session |
| acquired_at_event | Logical event/sequence reference; no wall-clock requirement |
| lifecycle_status | Inventory lifecycle state |

Identity MUST survive reordering, grouping, splitting, merging, and removal from a draft.

### 8.2 Scenario-specific Token Source Record

**Adopted design default:** Required / Alternative / Decoy belongs to a Scenario- or Encounter-specific source record, not Character Definition and not Character Instance's reusable definition.

Proposed fields:
- source_record_id
- scenario_id and applicable scenario/version reference
- character_definition_id
- source_type: REQUIRED, ALTERNATIVE, or DECOY
- objective_reference (optional, internal)
- spawn_policy_reference (optional)
- provenance / authoring reference

Semantics:
- **Required:** intended to be available for one or more authored construction objectives. It does not have only one valid use.
- **Alternative:** authored as another possible gameplay choice. This is not automatic linguistic approval.
- **Decoy:** an optional distractor. Collecting or selecting it does not itself create a language error.
- Source classification is not evaluation evidence and must not be exposed as a correctness verdict.

Scenario remains the source of truth for intended gameplay content. Arbitrary vocabulary generation is outside this foundation.

## 9. Inventory lifecycle

**Adopted design defaults for the first implementation slice:**

| State | Meaning |
|---|---|
| AVAILABLE | Acquired and not reserved by a composition |
| RESERVED | Referenced by one active composition draft |
| (release event) | Reservation release transitions RESERVED back to AVAILABLE; RELEASED is not a persisted inventory status |
| CONSUMED | Explicitly consumed by a separately approved gameplay rule |

Rules:
1. An instance may be reserved by at most one composition at a time.
2. An instance may occur at most once in one Composition.
3. Removing an occurrence releases its instance; it does not delete the instance.
4. Submit does not automatically consume instances.
5. Unused acquired instances remain in Inventory after Submit.
6. Consumption, discard, return-to-World, inventory capacity, and cross-session persistence are not implemented by this foundation.
7. Multiple drafts are supported as a future data-model capability, but the first Workspace UI may expose one active draft only.

## 10. Character Composition data model

### 10.1 Character Occurrence

Proposed fields:
- occurrence_id: unique within the system/session namespace
- character_instance_id: exactly one source instance
- composition_id: owning composition
- sequence_index: contiguous position in raw composition order
- text_span_id: optional current grouping reference

An occurrence MUST NOT duplicate or rewrite its Character Instance. Repeated visible graphemes remain distinct through instance and occurrence IDs.

### 10.2 Text Span

Proposed fields:
- text_span_id
- composition_id
- occurrence_ids: ordered, non-empty references
- raw_text: derived concatenation of referenced surfaces, or verified cache
- optional UI metadata

For a given composition, active Text Spans MUST NOT overlap. A span represents a contiguous run in the current composition order. If the player reorders characters so that a span is no longer contiguous, the operation must either update the span explicitly or reject the edit; it must not silently produce a discontiguous span.

start_position and end_position SHOULD be derived from occurrence order rather than stored as independent authoritative values.

### 10.3 Composition

Proposed fields:
- composition_id
- composition_mode: WORD_FIRST or SENTENCE_FIRST
- state
- ordered_occurrence_ids
- text_span_ids
- raw_text (derived from ordered occurrences)
- provenance
- revision / monotonic edit sequence

The exact serialized schema is governed by the Composition Output Contract and versioned independently from Scenario Schema v1.

## 11. Composition modes

### 11.1 Word-first

1. Select Character Instances from Inventory.
2. Create Character Occurrences.
3. Arrange occurrences.
4. Group contiguous occurrences into Text Spans.
5. Split, merge, reorder, remove, or restore spans/occurrences.
6. Arrange resulting spans in sentence order.
7. Produce Composition Output.

Example: 私 / は / 学 / 生 / で / す → spans 私 / は / 学生 / です → raw text 私は学生です.

The grouping is player-authored. The system does not certify 学生 or です as correct lexical/grammatical units.

### 11.2 Sentence-first

1. Select Character Instances.
2. Create Character Occurrences.
3. Arrange occurrences directly in sentence order.
4. Reconstruct raw text.
5. Create or edit Text Spans only when useful or required for Construction mapping.
6. Produce Composition Output.

Example: 私 / は / 学 / 校 / に / 行 / き / ま / す → raw text 私は学校に行きます. The player may later group 学校 and 行きます.

### 11.3 Mode switching

**Adopted design default:** Mode switching is allowed only if it preserves all Character Occurrences, instance references, raw text, and provenance. Switching from Word-first to Sentence-first may retain spans as optional groupings. Switching back may require the player to create/confirm spans. No automatic linguistic segmentation is allowed. If lossless conversion cannot be guaranteed, reject the switch and preserve the current draft.

## 12. Composition Output Contract

Both modes MUST emit the same versioned envelope. Proposed logical fields:

| Field | Meaning |
|---|---|
| contract_version | Composition output contract version |
| composition_id | Stable composition identity |
| composition_revision | Exact revision submitted |
| scenario_id | Scenario provenance; not a schema mutation |
| composition_mode | Original mode for traceability |
| ordered_occurrences | Ordered occurrence records with occurrence and instance IDs, definition ID, surface, and sequence index |
| text_spans | Explicit span IDs and ordered occurrence references |
| raw_text | Exact concatenation of ordered surfaces |
| punctuation_occurrences | Derived references to punctuation occurrences, not inferred punctuation |
| provenance | Acquisition order and composition edit history/reference |
| construction_mapping | Optional explicit adapter mapping/status; never guessed |

Contract invariants:
1. Every occurrence references one acquired Character Instance.
2. No Character Instance appears more than once in one composition.
3. Sequence indices are contiguous and agree with occurrence order.
4. raw_text exactly equals the ordered concatenation of the original occurrence surfaces.
5. Every span references existing occurrences from the same composition in current order.
6. Span membership is non-overlapping and contiguous.
7. Punctuation remains in its exact occurrence position.
8. The output preserves original selected code points; normalization never overwrites raw text.
9. The output is immutable at Submit and bound to the exact composition revision.
10. Word-first and Sentence-first differ in editing history/mode, not in the semantic meaning of the shared fields.

Strict JSON serialization is implemented in CT-2 with deterministic key ordering, compact separators, ensure_ascii=False, and strict v1.0 parsing. The canonical digest algorithm and adapter mapping remain open and must be finalized before production integration.

## 13. Punctuation

Punctuation is a separate Character Definition category and a normal acquired Character Instance. Examples include 。, 、, ！, and ？. The long-vowel mark ー is not punctuation.

Rules:
1. Punctuation can be acquired, selected, ordered, grouped, removed, and restored like other Character Instances.
2. Punctuation is not a lexical word or particle.
3. Its position is preserved in raw composition.
4. Automatic punctuation insertion is out of scope.
5. Missing or unusual punctuation does not automatically make Grammar incorrect.
6. Naturalness may consider punctuation conventions only where approved evidence supports it.
7. Context/Meaning may be affected only when punctuation changes interpretation or communicative intent and the evaluation evidence supports that conclusion.
8. Scenario may author whether a punctuation instance is required, optional, or unavailable; this is separate from its character category.

## 14. Unicode and text integrity

1. The visible acquisition unit is one Unicode Extended Grapheme Cluster under a pinned Unicode/UAX #29 segmentation policy.
2. Do not segment by UTF-8 bytes, Python string length, or raw code points.
3. A precomposed character such as が is one EGC. A decomposed base-plus-combining-mark sequence may also form one EGC.
4. きゃ is two visible grapheme clusters (き, ゃ) under the intended acquisition model; small kana remain separate tokens when separately displayed/acquired.
5. パ and ー are each one EGC.
6. Raw composition preserves the exact surfaces selected by the player.
7. NFC/NFD or other normalization is a comparison policy only. It must not overwrite source surfaces, occurrence records, or raw composition.
8. The implementation must pin and test a Unicode segmentation implementation/version before CT-1 runtime code. Python's built-in string iteration is not a grapheme segmenter.
9. Unsupported or malformed grapheme input must fail validation explicitly; no silent substitution.

**Selected and implemented for CT-1:** regex==2026.11.30 using the module's \\X grapheme matcher and Unicode 18.0.0 support. The policy identifier is UAX29-EGC-Unicode18.0.0-regex2026.11.30. The package is directly pinned in requirements.txt. CT-1/CT-2 Linux CI passed on CPython 3.14; Windows/local and target deployment validation remain pending. Normalization comparison policy remains separate and open; raw surfaces are never rewritten.

## 15. Workspace and interaction contract

The Workspace is a separate gameplay area from the World.

Initial UI components:
1. Character Inventory Panel
2. Composition Area
3. Text Span grouping controls
4. Raw Text Preview
5. Undo/Redo or equivalent revision history
6. Submit/Continue action

Rules:
- Inventory and Composition are separate views of the same acquired identities.
- Selecting reserves an instance; it does not destroy it.
- Reordering preserves identity.
- Removing releases the instance.
- Duplicate use of one instance in the same composition is rejected.
- Incomplete or structurally invalid drafts remain editable.
- No automatic repair, segmentation, particle assignment, or language correction.
- UI layout and exact gesture/keyboard interactions are a separate design deliverable.
- Challenge hides internal goal/accepted-answer/evidence data, but must still provide the player-facing situation/dialogue needed to understand the communicative context. Guided may show only approved, Scenario-authored hints. Neither mode may expose hidden answer evidence before Submit.

## 16. Construction and Evaluation integration

### 16.1 Construction adapter

The adapter must explicitly map Character Occurrences and player-authored spans to existing Construction occurrences. It must not equate Text Span with Lexical Occurrence.

A Lexical Occurrence must have its own stable identity and explicit references to the Character Occurrences/Text Span(s) from which it was formed. Particle Host must reference a stable Lexical Occurrence, never a Character Instance or surface string alone.

The adapter must:
- validate all references and identities;
- preserve source and final construction order separately;
- reject missing, duplicate, or ambiguous host mappings;
- preserve incomplete construction;
- avoid dictionary lookup, fuzzy matching, suffix stripping, heuristic segmentation, and automatic host repair;
- return an explicit mapping result or structural issue without rewriting the player's raw text.

### 16.2 Evaluation boundary

The existing explicit-submit and C1/S5 contracts remain authoritative. Character Composition is not an evaluator. Only an explicit Submit may capture a snapshot and enter the existing evaluation path, subject to its current eligibility and evidence rules.

The four dimensions remain independent:
- Grammar
- Naturalness
- Context
- Meaning

GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT require approved eligible evidence. UNVERIFIED is not wrong. NOT_EVALUATED represents ineligible/incomplete/invalid submissions under the applicable contract. No total score or average is introduced.

## 17. State model

Composition state is structural/editing state, not language evaluation status. The current CT-2 runtime stores only structurally valid immutable Composition records; EMPTY is exposed through is_empty and non-empty drafts remain editable. PARTIAL, READY, and INVALID are reserved for a future explicit completeness/adapter boundary and are not yet persisted as runtime states. Invalid record construction raises a contract error rather than creating an INVALID Composition object.

| State | Meaning |
|---|---|
| EMPTY | No Character Occurrences |
| BUILDING | Player is editing a non-empty draft |
| PARTIAL | Draft is structurally representable but incomplete under an explicit composition/construction requirement |
| READY | Output contract invariants pass and it may be submitted to the next layer |
| INVALID | Internal identity/reference/order invariants fail |

Do not use these states to replace or redefine GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED, or NOT_EVALUATED.

## 18. Provenance, snapshots, and history

Preserve:
- Character Definition and Instance IDs
- Source Record and Scenario provenance
- Acquisition sequence
- Character Occurrence IDs
- Composition order and revision
- Text Span membership and edits
- Mode
- Raw reconstructed text
- Removal/restoration and split/merge/reorder events

At Submit, capture an immutable snapshot of the exact composition revision. Later edits create a new revision and invalidate the displayed result association, but must not mutate the captured snapshot. Provenance is for traceability, not automatic correction.

## 19. Challenge and Guided compatibility

- Both modes use the same Character Token, Inventory, Composition Output, Construction semantics, and Evaluation contracts.
- Challenge provides situation/dialogue/context needed to understand the task but hides internal intent metadata, accepted answers, answer evidence, and hidden hints until the permitted reveal point.
- Guided may expose independently authored hints and suggested groupings, but hints must not replace Character Instances or silently edit the player's draft.
- Any suggested grouping is a hint/presentation artifact, not proof that the grouping is a correct word.
- Hint 3, if retained, may use only verified and approved Accepted Answers under existing policy.
- Mode changes must not alter the meaning of the four evaluation dimensions or their evidence thresholds.

## 20. Testing and acceptance requirements

### CT-1 — Character Token Foundation
- Unique IDs for repeated visible characters
- One supported EGC per Character Definition
- Unicode segmentation and malformed-input cases
- Category validation
- Required/Alternative/Decoy source records
- Punctuation category and long-vowel mark distinction
- Acquisition order and instance lifecycle
- Inventory reservation/release and duplicate-use rejection

### CT-2 — Composition Layer
- Select and deselect instances
- Order and reorder occurrences
- Create, split, merge, and reorder spans
- Remove and restore occurrences
- Exact raw-text reconstruction
- Stable IDs and provenance through every edit
- Invalid and incomplete drafts remain editable

### CT-3 — Dual Modes
- Word-first and Sentence-first workflows
- Same output contract and invariants
- Lossless mode switching or explicit rejection
- Repeated graphemes with distinct identities
- Punctuation and normalization preservation
- No automatic linguistic role assignment

### CT-4 — Construction Integration
- Explicit Character Occurrence to Lexical Occurrence mapping
- Particle assignment and host identity
- Missing/ambiguous host failure behavior
- Reordering without identity loss
- Incomplete construction
- Mode parity for equivalent raw constructions

### CT-5 — Challenge / Guided
- Challenge situation visible, hidden goal/evidence secret
- Guided hints sourced only from approved Scenario content
- No hidden answer leakage
- Same construction and evaluation semantics

### CT-6 — Gameplay Integration
- Pickup Entity to Character Instance acquisition
- Required/Alternative/Decoy provenance
- Movement, collection, lifetime, World safety
- Inventory/workspace entry and exit
- No loss or duplicate acquisition of instances

All phases require focused tests, regression tests, documented acceptance results, and review before the next phase.

## 21. Non-goals and protected boundaries

This specification does not authorize:
- Replacing the existing Word Token Test Lab or silently changing its runtime model
- Replacing Sentence Engine or GiNZA chunking
- Changing SentenceData or Scenario Schema v1
- Changing existing Construction or C1/S5 contracts
- Adding Dictionary data/dependencies to SentenceData or Character Composition
- Adding AI/API language evaluation
- Adding login, player profiles, persistent score, multiplayer, or production telemetry
- Editing protected app.py
- Changing deployment target, Streamlit main file, branch, or PR base
- Introducing React, FastAPI, or Phaser
- Merging PR #30
- Treating Required/Alternative/Decoy or Character categories as language correctness labels

## 22. Open decisions and explicit defaults

| ID | Topic | Initial default / status |
|---|---|---|
| O-01 | Source classification ownership | Scenario/Encounter-specific Source Record (adopted default) |
| O-02 | Instance reused across compositions | No; one active reservation per instance (adopted default) |
| O-03 | Unused instances after Submit | Retain in Inventory (adopted default) |
| O-04 | Multiple drafts | Data model may support; first UI one active draft (adopted default) |
| O-05 | Switch composition modes | Allow only lossless switch; otherwise reject (adopted default) |
| O-06 | Punctuation requirement | Scenario-authored required/optional/unavailable (adopted default) |
| O-07 | Inventory capacity | Unbounded in foundation; product tuning open |
| O-08 | Return/discard/consume | No implicit discard/consume; explicit future rule required |
| O-09 | Alternative/Decoy authoring | Scenario-authored, not arbitrary generation (adopted default) |
| O-10 | Unicode implementation | UAX #29 EGC via regex==2026.11.30 / Unicode 18.0.0; CT-1/CT-2 Linux CI passed on CPython 3.14; Windows/deployment validation pending |
| O-11 | Output serialization | Strict JSON v1.0 to_dict/from_dict/to_json/from_json implemented; canonical digest algorithm remains open |
| O-12 | Text Span to Lexical Occurrence | Explicit adapter mapping; never automatic equivalence |
| O-13 | Pickup-to-instance conversion | New adapter boundary; exact interface open |
| O-14 | Character distribution / spawn balancing | Scenario-authored data; balancing rules open |
| O-15 | Workspace undo/redo mechanics | Revision-based history required; UI mechanics open |

These defaults make the architecture actionable without claiming that every product detail is final. A change to a default requires a documented decision and impact review.

## 23. Implementation phases and gates

| Phase | Deliverable | Gate |
|---|---|---|
| CT-0 | Repository compatibility review and this architecture baseline | Protected boundaries and interfaces identified |
| CT-1 | Isolated Character Definition/Instance/Source/Inventory contracts | Identity, Unicode, and lifecycle tests pass |
| CT-2 | Composition records and output contract | Raw text, spans, provenance, and edit tests pass |
| CT-3 | Word-first and Sentence-first workflows | Contract parity and lossless-switch tests pass |
| CT-4 | Construction adapter prototype | Explicit occurrence/host mapping tests pass |
| CT-5 | Challenge/Guided presentation integration design | Secrecy and hint boundaries pass review |
| CT-6 | World Pickup and Workspace integration | End-to-end tests and regression suite pass |

Each phase is separately reviewable. Completion of one phase does not automatically authorize the next phase's integration.

## 24. Architecture acceptance criteria

The architecture is ready for CT-1 implementation when:
- World Pickup Entity, Character Definition, Character Instance, and Character Occurrence are distinct.
- Source classification is Scenario-specific.
- Instance identity and reservation rules are stable.
- Unicode EGC segmentation policy is pinned and testable.
- Punctuation is a separate category.
- Text Span is explicitly non-linguistic and contiguous.
- Word-first and Sentence-first share one output contract.
- Raw composition and provenance are preserved.
- Construction mapping is explicit and occurrence-based.
- Particle Host references a Lexical Occurrence.
- Challenge context visibility and hidden answer secrecy are separated.
- Existing Sentence, Construction, C1/S5, Scenario v1, and deployment boundaries remain protected.

**Current status:** Architecture baseline for design/planning. No Character Token runtime implementation is claimed by this document.


## 25. CT-1 implementation status — 2026-12-02

An isolated first CT-1 slice has been added under src/game/character_tokens/:
- grapheme_segmenter.py: Unicode EGC segmentation through regex \\X, preserving raw surfaces.
- character_models.py: CharacterCategory, TokenSourceType, InventoryStatus, CharacterDefinition, CharacterSourceRecord, CharacterInstance, and explicit reference validation.
- inventory.py: immutable CharacterInventory with acquire, reserve, release, and explicit consume primitive.
- __init__.py: public exports.
- tests/test_character_token_foundation.py: focused Unicode, identity, source, inventory, reservation, and punctuation tests.
- requirements.txt: direct pin regex==2026.11.30.
- .github/workflows/character-token-foundation-tests.yml: isolated Python 3.14 CI workflow for this test file.

The implementation does not yet include CharacterOccurrence, TextSpan, Composition, Composition Output serialization, Workspace UI, World Pickup conversion, or Construction integration. These remain CT-2 and later.

**Important contract clarification:** RELEASED is a transition event, not a stable InventoryStatus. The stable states are AVAILABLE, RESERVED, and CONSUMED. Release returns a reserved instance to AVAILABLE.

Validation: dedicated GitHub Actions PR run 46777563777 passed 17 focused tests on CPython 3.14.10. Existing Gameplay Test Lab test step passed 21 tests on Python 3.14.6; its workflow was subsequently cancelled by concurrency after that test step. Full repository-wide tests and Windows/deployment validation are not claimed. See docs/character-token-ct1-foundation-implementation.md.


## 26. CT-2 implementation status — 2026-12-02

The isolated Composition core has been implemented:
- composition_models.py: CharacterOccurrence, TextSpan, CompositionEdit, Composition, and CompositionOutput v1.0.
- composition_engine.py: selection/reservation, removal/release, clear, reorder, span create/split/merge/ungroup, lossless mode switch, and output construction.
- __init__.py: public exports for CT-2.
- tests/test_character_composition.py: 13 focused Composition tests.
- .github/workflows/character-token-foundation-tests.yml: now runs all test_character_*.py files.

Validation:
- Character Token Foundation PR workflow run 46778107004: 30 CT-1 + CT-2 tests passed on CPython 3.14.10; compile and dependency verification passed; overall workflow success.
- Gameplay Test Lab PR workflow run 46778107165: 21 existing gameplay tests passed on Python 3.14.6; compile passed; overall workflow success.
- Full repository-wide test suite, Windows/local validation, and target deployment validation remain outstanding.

Not implemented: JSON serialization/canonical digest, Workspace UI, undo/redo UI, Character-to-Construction adapter, Scenario integration, World Pickup conversion, and Challenge/Guided integration.


## 27. CT-2 JSON contract and full regression validation — 2026-12-02

CompositionOutput v1.0 now has strict JSON methods:
- to_dict / from_dict
- to_json / from_json
- deterministic key ordering and compact separators
- Japanese characters are not ASCII-escaped
- unknown or missing object fields are rejected
- occurrence IDs, category, order, spans, provenance, raw_text, and punctuation references are validated during reconstruction

Latest CI on commit 6644765ddb19e559f48ebe6db3a06d48c8abe536:
- Character Token Foundation: 33 tests passed on CPython 3.14.10 (workflow 46778402444).
- Gameplay Test Lab: 21 tests passed on Python 3.14.6 (workflow 46778402515).
- Full Repository Test Suite: 384 tests passed on Python 3.12, including dependency consistency and real ja_ginza model load (workflow 46778402497).
- All three PR workflows completed successfully.

Canonical digest, Workspace UI, undo/redo, Construction adapter, World integration, Windows/local, and target deployment validation remain open.


## 23. CT-3 Dual Composition Workflow implementation update — 2026-12-02

The additive mode-aware workflow facade is implemented in src/game/character_tokens/composition_workflows.py and exported through the character_tokens package.

Adopted workflow defaults:
- Word-first permits character arrangement while forming Text Spans. Once spans exist, character-level rearrangement preserves their relative span order. Reordering complete Text Spans is a separate operation and requires every Character Occurrence to belong to exactly one span. Single-character spans are valid.
- Sentence-first permits direct Character Occurrence ordering. Text Spans are optional and remain player-authored.
- Both modes preserve stable Character Instance / Character Occurrence identity and use Composition Output Contract v1.0.
- Lossless mode switching preserves raw text, identities, span membership, and provenance; it does not segment or rewrite text.

The workflow facade is a use-case boundary only. It does not add UI, linguistic interpretation, Dictionary/GiNZA dependencies, Construction mapping, Scenario Schema fields, or Evaluation behavior.

Implementation audit: docs/character-token-ct3-dual-composition-workflows.md.

CT-3 core workflow tests have been authored. The latest PR CI result must be checked before this phase is marked validated. Workspace UI, undo/redo interaction, CT-4 Construction Adapter, CT-5 Challenge/Guided integration, and CT-6 World Pickup conversion remain separate work.


## 24. CT-3 validation and CT-4 design update — 2026-12-02

CT-3 validation on code commit 43c2cf1ce6a8b0fb5f59262d6a39fccd705fb5a9:
- Character Token Foundation CI: 41 tests passed on CPython 3.14.10.
- Gameplay Test Lab CI: 21 tests passed on Python 3.14.6.
- Full Repository Test Suite: 392 tests passed on Python 3.12, including dependency consistency and real ja_ginza 5.3.0 model loading.
All three workflows succeeded.

CT-4 compatibility and adapter contract design is recorded in docs/character-token-ct4-construction-adapter-design.md. It confirms that Text Span is not automatically a Lexical Occurrence and that explicit character-range designation, explicit particle role/slot/host, exact raw-text reconstruction, punctuation boundaries, and trace mapping are required.

CT-4 remains design-only. Six decisions block safe runtime implementation: Character particle-slot source, S5 TileMode mapping, construction designation UX, incomplete-mapping submission behavior, punctuation inside groups, and repeated particle/slot policy. No existing Construction, GameSession, SentenceReconstructor, Scenario Schema v1, C1/S5, or Submit runtime has been changed.


## 25. CT-4 core adapter implementation update — 2026-12-02

A separate package src/game/character_construction/ now provides explicit Character-to-Construction mapping models and a pure adapter. It maps player-designated contiguous Character Occurrence ranges into S5.0 TokenOccurrence, ParticleHostAssignment, and PunctuationMark components. It does not create a full SubmissionSnapshot and does not call S5.3.

CT-4 v1 adopts a versioned CharacterConstructionProfile sidecar for particle slots, TileMode.SEPARATE for the current separate lexical/particle representation, explicit role and host designation, incomplete mapping blocked from S5 output, standalone punctuation, and unique slot/occurrence IDs for repeated particles.

Acquisition Order, Composition Order, and Construction Order remain distinct. source_raw_text is preserved; constructed_surface_text is reconstructed only from explicit Construction Order.

Character Token CI run 46780622243 passed 59 tests on CPython 3.14.10; Gameplay Test Lab run 46780622175 passed 21 tests on Python 3.14.6. Full Repository Test Suite run 46780622198 passed 410 tests on Python 3.12, including dependency consistency and real ja_ginza 5.3.0 model loading.

Full audit and test details: docs/character-token-ct4-construction-adapter-design.md. No existing GameSession, ConstructionState, SentenceReconstructor, ParticleComposer, Scenario Schema v1, C1/S5 contract, current Submit flow, Sentence Engine, SentenceData, Dictionary Engine, app.py, or gameplay_test_app.py was modified.


## 26. Latest PR-head CI verification — 2026-12-02

Latest verified PR head before this documentation update: 1ac4763f47815a5a6ef28b3a5818cf68a3790a84.
- Character Token Foundation run 46780930490: 59 tests passed.
- Gameplay Test Lab run 46780930584: 21 tests passed.
- Full Repository Test Suite run 46780930573: 410 tests passed; real ja_ginza 5.3.0 model loaded.
All three workflows succeeded. The tested implementation code was unchanged after CT-4 adapter commit 2c3fd2274a7a156e65d74b71af40a0cfb8a4dd34; subsequent changes were documentation and PR metadata only.


## 23. CT-4 profile repository progress update — 2026-12-02

A separate versioned CharacterConstructionProfile JSON repository has been added. It is deliberately an exact lookup mechanism and does not generate or infer Scenario-specific profiles.

Changed paths:
- `src/game/character_construction/profile_repository.py` — added strict versioned profile loader and exact lookup.
- `src/game/character_construction/__init__.py` — exported repository API.
- `tests/test_character_construction_profile_repository.py` — added repository contract tests.
- `data/character_construction_profiles/profiles.json` — added an intentionally empty schema-v1 catalog pending reviewed Scenario profile authoring.

This update does not change the Character Composition Output contract, Scenario Schema v1, GameSession, SentenceReconstructor, C1/S5 contracts, current Submit flow, or protected UI entry points. The profile repository stores only construction particle-slot rules; it does not store Context/Intent IDs or Scope Registry versions.

The next required boundary is the C2.4 canonical Scenario capture + Scope Registry resolver. S5.0 SubmissionSnapshot assembly must remain blocked until exact scope records and their canonical digests are resolved. Missing or stale scope must not be guessed or silently treated as complete.


## 24. CT-4 Context / Intent Scope Resolver progress — 2026-12-02

Added a pure resolver that binds an explicit Scope Registry record to the exact captured Scenario context and communicative_intent objects.

Changed paths:
- src/game/character_construction/scope_binding.py — canonical SHA-256 digest, qualified S5 profile-version token, immutable scope records, and independent Context/Intent resolution.
- src/game/character_construction/__init__.py — public exports.
- tests/test_character_scope_binding.py — canonicalization and scope-binding contract tests.

The resolver follows C2.4 canonical JSON rules: UTF-8, recursively sorted object keys, compact separators, ensure_ascii=False, allow_nan=False, preserved array order, and exact string code points. Context and Intent are validated independently. Missing registry or Scenario mismatch yields NOT_DEFINED; a stale Context digest invalidates Context only, and a stale Intent digest invalidates Intent only. It does not infer profile IDs, versions, or completeness.

This resolver does not persist registry records, create SubmissionSnapshot, call S5.3, load Evidence, or change Scenario Schema v1. The next implementation slice is strict Scope Registry persistence followed by a Snapshot Assembly Adapter that requires READY CharacterConstructionOutput and an explicit resolved scope result. Structurally incomplete mapping must never reach S5.3.

No current GameSession, SentenceReconstructor, C1 Submit path, S5 contract, Scenario Schema v1, app.py, gameplay_test_app.py, or deployment setting was changed.


## 25. CT-4 Scope Registry Repository and Snapshot Assembly — 2026-12-02

Added:
- src/game/character_construction/scope_registry_repository.py
- data/evaluation_scope_registry/registry.json
- tests/test_character_scope_registry_repository.py
- src/game/character_construction/snapshot_adapter.py
- tests/test_character_submission_snapshot_adapter.py
- Updated src/game/character_construction/__init__.py exports.

The Scope Registry Repository uses its own strict versioned JSON catalog. It rejects unknown fields, duplicate record IDs, and duplicate active Scenario IDs. Lookup is exact and never falls back. The committed catalog is intentionally empty until reviewed Context/Intent profile bindings are authored.

The Snapshot Assembly Adapter accepts only CharacterConstructionResult plus an explicit ResolvedScopeBinding:
- INCOMPLETE character mapping yields NOT_READY and no SubmissionSnapshot.
- Structurally READY mapping with all required particle slots yields COMPLETE / VALID.
- Structurally READY mapping with missing required slots yields PARTIAL / NOT_EVALUATED; it must not enter S5.3.
- Missing or stale Context/Intent scope remains NOT_DEFINED for the affected scope; no profile ID/version is fabricated.
- S5 surface_text comes from explicit Construction Order, while source Composition raw text and both order sequences remain in the trace.
- TileMode is explicit SEPARATE for CT-4 v1.
- Snapshot digest is bound to a separate immutable CharacterSubmissionTrace.

This is snapshot assembly only. It does not call S5.3, C1, an Evidence provider, or the current Game Submit path. It does not modify Scenario Schema v1, GameSession, SentenceReconstructor, C1/S5 contracts, app.py, gameplay_test_app.py, or deployment configuration.

Character Token Foundation CI passed 99 tests and Gameplay Test Lab CI passed on commit 808f1b8a815fc338ae3df8a4fe57b40210ba81d8. Full Repository CI was still pending at the time of the initial verification; final full-suite status must be checked on the latest PR head.

Remaining CT-4 work is reviewed production profile authoring, immutable submit-time capture/revision lifecycle, and Workspace UI. CT-5 Challenge/Guided presentation and CT-6 gameplay integration remain subsequent phases.
