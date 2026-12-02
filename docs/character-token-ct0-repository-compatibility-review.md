# CT-0 Repository Compatibility Review — Character Token Foundation

**Project:** Kotoba no Tsukaikata Lab  
**Status:** CT-0 complete; isolated CT-1 foundation implemented and focused CI tests passed; Windows/deployment validation remains pending  
**Review date:** 2026-12-02  
**Repository:** hinoki-jp/fixed1  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 (Draft/Open/Unmerged)  
**Purpose:** Record verified integration facts before adding Character Token runtime code.

## 1. Executive result

The repository can accommodate Character Token & Composition as an additive subsystem, but it is **not safe to map Character Token directly onto current WordToken, Game Tile, Text Span, or existing Scenario vocabulary records**.

The main compatibility finding is that the current World model directly stores WordToken objects and turns them into InventoryEntry records. The current sentence-game Construction model is built around Scenario vocabulary/token IDs and Game Tiles, while the current reconstruction output does not carry character-level occurrence identities. Therefore, a Character Token implementation must begin in an isolated package with its own models and tests. World, Scenario, Construction, Sentence, and Evaluation integration must wait for explicit adapters.

CT-0 inspection is complete at the source-review level. No runtime code has been changed.

## 2. Inspected repository facts

The following files were fetched from the target branch and reviewed:

| Path | Verified fact | Architectural consequence |
|---|---|---|
| src/game/world_core.py | Defines Cell, GridSize, Direction, WordToken(token_id, text, cell), InventoryEntry(token_id, text, acquisition_order), immutable WorldState; collection happens when Player enters exact Token Cell | Current pickup and acquired item are represented by the same WordToken ID/text lineage. Do not silently reinterpret as Character Instance |
| src/game/token_lifecycle.py | EncounterConfig owns spawn interval, lifetime, placement attempts, and spawn sides; SpawnRuntimeState owns World, age, pending spawn, next token number; spawn accepts one Scenario-provided token_text | New character source distribution and pickup-to-instance conversion must not be embedded into existing lifecycle contract in CT-1 |
| src/game/game_session.py | GameSession operates on ScenarioGameTile / ScenarioTileBank and ConstructionState; selections are tile-ID based | Character Occurrence IDs cannot be assumed to exist in GameSession |
| src/game/construction_state.py | SelectedTile carries tile_id, display_text, kind, token_id, slot IDs, and particle choices; ConstructionState preserves ordered selected tiles | Existing construction identity is tile/token-oriented, not character-occurrence-oriented |
| src/game/particle_composer.py | Challenge creates vocabulary and separate particle tiles; Guided creates combined guided tiles from Scenario vocabulary and particle slots | Current Challenge/Guided tile model must not be conflated with future Character Word-first/Sentence-first modes |
| src/game/sentence_reconstructor.py | ReconstructionResult contains selected tile IDs, surface text, token sequence, particle assignments, warnings, and punctuation rule IDs | It does not expose character occurrence identity or player-authored Text Span mappings |
| src/game/scenario_model.py | Strict Scenario model validates the existing Scenario schema | Do not add Character Token fields to Scenario Schema v1 in CT-1 |
| src/game/language_evaluation/evaluation_contract.py and evaluation_engine.py | Existing evaluation contract and engine are separate modules | New composition data must reach evaluation only through an explicit later adapter and existing Submit boundary |
| docs/c2-4-submit-result-lifecycle-contract.md | Submit is explicit; snapshot/structural validation/evaluation lifecycle is defined | Character Composition must not trigger evaluation during editing or rendering |
| docs/c2-4-game-to-snapshot-mapping.md | Existing future Game-to-S5 mapping requires occurrence identity, explicit particle hosts, and strict ambiguity handling | Character-to-Construction mapping must preserve IDs and reject ambiguous hosts; no fuzzy matching |
| docs/c2-4-runtime-integration-readiness.md | C1/S5 runtime integration has protected contracts and compatibility gates | Character Token cannot modify C1/S5 contracts to fit its own model |
| docs/communication-driven-gameplay-principles.md | Product direction is communication/context-driven, with player intent and scenario context distinct from answer templates | Character acquisition and grouping must not become an answer-template checker |

### Current implementation facts that must not be blurred

1. The World Core currently describes/implements stationary Word Tokens. Autonomous Token movement is still a separately documented requirement and is not implemented in the inspected runtime.
2. WorldState inventory uniqueness is enforced by Token IDs, and acquisition order is contiguous.
3. The existing GameSession is a sentence-construction session, not a Character Composition session.
4. Existing C1/S5 submission uses immutable snapshots and explicit Submit semantics. Character editing events must not invoke evaluation.
5. The repository's requirements.txt currently lists Streamlit, pandas, spaCy, SudachiPy, Sudachi dictionary, GiNZA, and ja_ginza. It does not directly pin a Unicode grapheme segmentation package.
6. No repository fact reviewed here proves that a specific third-party grapheme package is installed or compatible with the deployed Python runtime. CT-1 must select and pin one before implementation.

## 3. Compatibility matrix

| Existing subsystem | CT-1 impact | Required approach |
|---|---|---|
| World Core | None | Leave WordToken and WorldState unchanged |
| Token Lifecycle | None | Leave EncounterConfig / SpawnRuntimeState unchanged |
| Token Motion design | Conceptual only | Keep World Pickup movement separate from acquired Character Instance |
| Scenario Schema v1 | None | Character source records stay outside current Scenario schema until separately approved |
| GameSession / ConstructionState | None | No new Character Occurrence fields in existing records |
| ParticleComposer | None | Current Challenge/Guided semantics remain intact |
| SentenceReconstructor | None | No character segmentation or text-span inference added |
| Sentence Engine / SentenceData | None | No changes |
| C1 / S5 Evaluation | None | No contract changes; explicit Submit only |
| Dictionary Engine | No dependency | Character Composition does not query dictionary |
| app.py / deployment | None | Protected |
| gameplay_test_app.py | None in CT-1 | Test Lab stays a separate World/Token prototype |

## 4. Required additive package boundary

Recommended future package boundary:

~~~text
src/game/character_tokens/
  __init__.py
  character_models.py       # Definition, Instance, Source Record, enums
  grapheme_segmenter.py     # pinned EGC implementation adapter
  inventory.py              # immutable inventory/reservation operations
  composition_models.py     # Occurrence, TextSpan, Composition, output
  composition_engine.py     # select/order/group/split/merge/remove/restore
  validators.py             # identity, EGC, span and output invariants
~~~

This is a proposed package layout, not a claim that files already exist. The initial CT-1 slice should create only the smallest modules needed for Definition, Instance, Source Record, Inventory, and Unicode validation. Composition belongs to CT-2.

## 5. CT-1 implementation contract proposal

### 5.1 Required models

- CharacterCategory enum: HIRAGANA, KATAKANA, KANJI, SMALL_KANA, LONG_VOWEL_MARK, PUNCTUATION, OTHER.
- TokenSourceType enum: REQUIRED, ALTERNATIVE, DECOY.
- InventoryStatus enum: AVAILABLE, RESERVED, CONSUMED.
- CharacterDefinition: stable definition ID, exactly one EGC surface, category, Unicode policy version.
- CharacterSourceRecord: Scenario/Encounter-specific source identity, definition reference, source type, authored provenance.
- CharacterInstance: unique instance ID, definition reference, source-record reference, acquisition sequence, lifecycle status.
- CharacterInventory: immutable ordered collection with uniqueness and sequence validation.

The architecture document also mentions RELEASED. Runtime state should not persist RELEASED as a separate long-lived status: releasing a draft reservation transitions the instance back to AVAILABLE. This avoids representing both a transient event and a stable inventory state as peer states.

### 5.2 Identity rules

- Character Definition IDs identify reusable grapheme definitions.
- Character Instance IDs identify one acquired copy.
- Source Record IDs identify why/how the copy was made available in a Scenario.
- Repeated visible surfaces MUST have distinct Instance IDs.
- Acquisition order is independent of later composition order.
- No ID is derived only from visible surface text.

### 5.3 Unicode gate

Before CT-1 code:
1. Select a maintained Unicode EGC segmentation implementation.
2. Pin package and version directly in requirements.
3. Pin/document Unicode segmentation policy version.
4. Add tests for precomposed and decomposed dakuten, small kana, half-width forms if supported, punctuation, long-vowel mark, emoji/unsupported symbols, and malformed input.
5. Preserve original surfaces; normalization must never mutate stored text.
6. Confirm package compatibility with the repository's actual Python runtime and deployment environment.

Python string iteration, len(), and byte length are not acceptable substitutes for EGC segmentation.

### 5.4 Inventory behavior

- Inventory is immutable at the public model boundary.
- Reservation is a separate composition operation; CT-1 may expose the reservation primitive but must not implement Composition.
- One instance may have at most one active reservation.
- Releasing a reservation returns the instance to AVAILABLE.
- CT-1 does not implement Consume, discard, return-to-World, capacity limits, persistence, or UI.
- Submit does not consume instances by default.

## 6. CT-2 and later dependencies

CT-2 depends on stable CT-1 identity and EGC policy. It adds CharacterOccurrence, TextSpan, Composition, revision history, raw text reconstruction, and Composition Output Contract validation.

CT-3 adds Word-first and Sentence-first editing over the same model.

CT-4 requires a separate adapter design against actual Construction and C2.4/S5 contracts. It must not change existing GameSession, ConstructionState, SentenceReconstructor, Scenario Schema v1, or C1/S5 contracts in the prototype stage.

CT-5 defines Challenge/Guided visibility and hint integration.

CT-6 connects World Pickup Entity collection to Character Instance creation. This is where current World Core / Token Lifecycle compatibility must be revisited, with a separately reviewed migration plan and regression tests.

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| WordToken accidentally treated as Character Instance | Keep package and IDs separate; explicit CT-6 adapter |
| Text Span treated as a linguistic word | Non-linguistic contract and no Dictionary/GiNZA dependency |
| Repeated characters collapse | Unique instance and occurrence IDs |
| Unicode split incorrectly | Pinned EGC segmenter and test matrix |
| Normalization alters player input | Store raw surface separately; normalize only in comparison |
| Challenge leaks hidden answer evidence | Separate player-facing situation from internal goal/evidence |
| Character changes destabilize C1/S5 | No C1/S5 modifications; adapter only after gate |
| Deadline pressure causes false completion claims | Report design, implementation, and tests separately |

## 8. CT-0 conclusion and gate

**CT-0 source inspection is complete.** The additive package boundary is compatible with the repository if it remains isolated.

**CT-1 implementation has now started and the isolated foundation is implemented.** The selected EGC dependency is regex==2026.11.30; its Python 3.14 CI installation and Unicode tests passed. Windows/local and target Streamlit deployment validation remain outstanding.

The next safe path is:
1. Verify the pinned dependency on the user's Windows environment and deployment target.
2. Complete CT-1 review and freeze the public contracts.
3. Add any required catalog/repository boundary and tests.
4. Begin CT-2 only after CT-1 review.

## 9. Change audit — 2026-12-02

- Added this file: docs/character-token-ct0-repository-compatibility-review.md.
- Operation: Add.
- Before: no consolidated CT-0 compatibility report existed; architecture proposal had open integration assumptions.
- After: records inspected runtime contracts, file-specific findings, protected boundaries, proposed package layout, CT-1 model contract, Unicode gate, risks, and CT-1 entry criteria.
- Runtime behavior: unchanged. No source code, tests, dependency manifest, Scenario data/schema, SentenceData, Construction, C1/S5, UI, app.py, or deployment settings modified.
- Validation: source files and design documents were fetched from streamlit-gameplay-realtime-v3 and reviewed. No Python tests run because this change is documentation-only.
- Remaining: choose/pin/test EGC implementation; then implement CT-1 in isolation.


## 10. CT-1 implementation update — 2026-12-02

The CT-1 isolated foundation has been implemented under src/game/character_tokens/. The dependency regex==2026.11.30 is pinned in requirements.txt and the dedicated Python 3.14 GitHub Actions job passed 17 focused tests. Existing Gameplay Test Lab checks also completed 21 gameplay tests successfully at the test step; the workflow job was subsequently cancelled by concurrency after that step.

Full audit: [CT-1 Character Token Foundation — Implementation and Test Audit](character-token-ct1-foundation-implementation.md).

Remaining validation: Windows/local installation and target Streamlit deployment. CT-2 has not started.


### Latest CI confirmation — 2026-12-02

Latest PR checks for the current documentation/code head completed successfully:
- Character Token Foundation workflow run 46777736330: 17 tests passed on Python 3.14.10.
- Gameplay Test Lab workflow run 46777736309: 21 gameplay tests passed on Python 3.14.6.
- Both overall jobs succeeded. Full repository-wide tests and Windows/deployment validation remain outstanding.


### CT-2 implementation update — 2026-12-02

The isolated Composition model and engine have been added. Latest PR CI run 46778107004 passed 30 CT-1 + CT-2 tests on CPython 3.14.10. Existing gameplay regression run 46778107165 passed 21 tests on Python 3.14.6. Full repository-wide tests and Windows/deployment validation remain outstanding.

Full audit: [CT-2 Composition implementation and test audit](character-token-ct2-composition-implementation.md).


### CT-2 JSON and full-suite validation — 2026-12-02

CompositionOutput v1.0 now supports strict deterministic JSON round-trip. Latest PR checks:
- Character Token + Composition: 33 tests passed on Python 3.14.10 (run 46778402444).
- Existing Gameplay Test Lab: 21 tests passed on Python 3.14.6 (run 46778402515).
- Full repository suite: 384 tests passed on Python 3.12, including real ja_ginza load and dependency consistency (run 46778402497).
All three PR workflows completed successfully.

The full audit is in docs/character-token-ct2-composition-implementation.md. Windows/local and target deployment validation remain outstanding.
