# Phase C2.5 — Isolated Adapter Prototype

**Status:** Implementation prototype and CI validation complete; awaiting project-level review and acceptance.  
**PR:** #18 — Phase C2.5 Isolated Adapter Prototype  
**Base:** C2.4 Design Exit branch `phase-c2-4-runtime-integration-readiness`  
**Scope:** Immutable Game-like fixtures only; no Game Submit/UI integration.

## 1. Purpose and boundary

C2.5 implements the first executable Game-to-S5.0 mapping in isolation. It accepts a frozen Submit-time envelope, validates its source identities and selected Tile facts, builds one immutable `SubmissionSnapshot`, invokes the injected S5.3 `RuntimeOrchestrator`, and serializes the result with its adapter provenance.

The adapter module does not import or call `GameSession`, `GamePlayFlow`, `SentenceReconstructor`, the C1 `LanguageEvaluationEngine`, UI code, or `app.py`. Test fixture setup uses the existing Composer, Tile Builder, GameSession, and SentenceReconstructor to produce representative source facts; those facts are then copied into frozen adapter input records before the adapter is invoked. This is test-fixture construction, not application integration.

## 2. Input capture contract

`capture_game_like_submission(...)`:

1. Parses the supplied Scenario through strict `GameScenario` Schema v1 validation.
2. Deep-copies it through `GameScenario.to_dict()`.
3. Canonicalizes it as UTF-8 JSON with recursively sorted keys, compact separators, exact Unicode code points, preserved array order, and non-finite numbers rejected.
4. Stores only the canonical JSON string in the frozen `GameLikeSubmission`.
5. Captures immutable Tile Bank, selected tile, completion requirement, mode, identity, and reconstruction records.

The adapter rechecks canonical serialization and source-envelope identities at Submit. Scenario/session/Tile Bank/reconstruction identity mismatches, missing selected Tile IDs, duplicate Tile IDs, malformed capture data, and requirement metadata that differs from the Scenario are operational `ADAPTER_INPUT_INVALID` failures. No S5.0 Snapshot is created for those failures.

## 3. Structural mapping

### Play mode and lexical source

- Challenge maps to S5 `TileMode.SEPARATE`.
- Guided maps to S5 `TileMode.ATTACHED`.
- Scenario vocabulary `text` is the only lexical source in both modes.
- Challenge tile display text must exactly equal Scenario vocabulary text; otherwise `CHALLENGE_DISPLAY_TEXT_MISMATCH`.
- Guided combined display text is checked against Scenario lexical text plus explicit particle choices; otherwise `GUIDED_DISPLAY_TEXT_MISMATCH`.
- No Japanese suffix splitting, text-derived particle inference, lemma normalization, or lexical repair is performed. `lexical_key` is the exact Scenario surface string.

### Occurrence identity

Occurrence IDs are deterministic JSON tuple strings:

- Lexical: `["game-tile-occurrence-v1", tile_id, "lexical"]`
- Particle: `["game-tile-occurrence-v1", source_tile_id, "particle", slot_id]`

The adapter creates occurrence sequence indices only after reconstructing the final surface order. Identical surface strings with distinct Scenario token IDs and distinct tile instances remain distinct occurrences. Competing Guided variants for one token ID are rejected as `GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`.

### Particle host

- A particle must resolve to one selected lexical occurrence through the explicit Scenario token/slot relationship.
- The host must be lexical; no first-match fallback is used.
- Challenge selection of a multi-slot particle tile records only the one explicit slot chosen by the player.
- Guided particle occurrences are taken from the selected variant's explicit `ParticleChoice` records.
- Orphan particles, invalid slot links, disallowed particles, duplicate slot assignments, and ambiguous occurrences become structural issue codes.
- Invalid duplicate slot assignments are excluded from the S5.0 assignment array only to keep the diagnostic `INVALID_STRUCTURE` Snapshot inside the S5.0 contract; the issue code preserves the rejection, and no language evaluation is performed.

### Punctuation

Punctuation comes only from explicit Scenario rules. `boundary_index` counts the ordered occurrence sequence, including both lexical host and its attached particle occurrences. A mark after `学校に` therefore uses the boundary after two occurrences, not after one lexical tile. Duplicate rule IDs and invalid token references are structural issues.

### Construction precedence

After the source envelope is accepted:

1. Any semantic structural issue → `INVALID_STRUCTURE / INVALID`.
2. No selected tiles and no structural issue → `EMPTY / NOT_EVALUATED`.
3. Valid supplied tiles but missing required elements → `PARTIAL / NOT_EVALUATED`.
4. All required elements present and all structural checks pass → `COMPLETE / VALID`.

Structural defects take precedence over PARTIAL. Scope completeness is resolved separately and cannot turn a structurally valid construction into `INVALID_STRUCTURE`.

## 4. Context / Intent scope binding

`ScopeRegistryRecord` is an explicit test-only registry fixture. Its Context and Intent digests are checked independently against the exact captured Scenario objects.

- No registry or stale/mismatched Scenario digest: the affected profile becomes `NOT_DEFINED`; the old ID/version is not reused.
- Explicitly incomplete registry profile: `INCOMPLETE`; an ID or version is not fabricated.
- Complete profile: requires explicit ID and raw profile version.
- Qualified version: `scope-binding-version-v1:` plus SHA-256 of canonical JSON `[registry_schema_version, raw_profile_version]`.
- Raw registry schema version, record ID, provenance, source digests, and raw profile versions remain in `AdapterTrace`.

A registry schema version change therefore changes the qualified profile version and S5.0 Snapshot digest. Identical inputs remain deterministic. S5.0 itself is unchanged.

For COMPLETE/VALID snapshots with incomplete Context or Intent scope, the current S5.1/S5.2 contract is preserved: matcher scope attempts are `CONTEXT_SCOPE_INCOMPLETE`, and all four dimensions return `UNVERIFIED / CONTEXT_SCOPE_INCOMPLETE`. This is not a structural error or operational failure.

## 5. S5.3 runtime and result boundary

The adapter requires an injected `RuntimeOrchestrator`; it does not instantiate C1 or select a fallback engine.

- C2.5 snapshots are hard-coded to `SourceTrust.TEST_ONLY_UNVERIFIED`.
- S5.3 therefore bypasses any configured production Evidence Provider and uses its deterministic empty test-only bundle envelope.
- No Evidence Record or production Evidence source is created or approved.
- A structurally valid test-only snapshot remains UNVERIFIED; an incomplete scope remains UNVERIFIED with the scope reason.
- EMPTY, PARTIAL, INVALID_STRUCTURE, and unvalidated states are returned as NOT_EVALUATED by S5.3 without Evidence Provider or Matcher calls.
- Any runtime or serializer exception is surfaced as an operational `AdapterRuntimeError`; there is no C1 fallback.

The adapter result contains the immutable Snapshot, `RuntimeExecution`, and `AdapterTrace`. Its canonical serialized envelope preserves the Snapshot digest and fields, adapter/Scenario digest versions, raw registry provenance, RuntimeExecution, four independent decisions, evidence/feedback references, reason codes, review flags, and component versions.

## 6. Test coverage

`tests/test_game_submit_adapter.py` covers:

- Challenge and Guided mode mapping and logical signature parity.
- Guided lexical/particle separation and both modes' display consistency.
- Particle selection before the host, explicit host identity, and one-slot selection from a multi-slot Challenge tile.
- Repeated surface text with distinct token IDs and ambiguous Guided variants.
- Punctuation boundary after lexical host plus particle.
- Source identity mismatch, missing Tile ID, duplicate selected Tile ID, and malformed Scenario/Blueprint references.
- EMPTY, PARTIAL, structural-defect precedence, and INVALID_STRUCTURE snapshots that remain valid under S5.0.
- Missing, stale, incomplete, and version-changed Scope Registry records.
- Canonical digest key-order invariance, exact Unicode code points, and deep-copy immutability.
- Exactly one runtime invocation per Submit and separate invocations for separate Submit requests.
- Exact Snapshot-to-result binding; a changed Snapshot makes the prior result stale.
- Structural-validator failure is an operational mapping failure and cannot invoke S5.3.
- Partial submissions do not call the Evidence Provider or Matcher.
- Test-only Provider bypass, no C1 fallback, operational runtime/serializer failure, and serialized provenance preservation.

The fixture tests use the existing repository Scenario dataset; no S4 Pilot or synthetic Policy Evidence fixture is loaded or promoted.

## 7. Validation evidence

Validated source/test head: `fc34dbbe1f59090f5145aa2ca61e4a116edc910d`.

| Validation | GitHub Actions run | Result |
|---|---:|---|
| C2.5 focused adapter tests (PR event) | `46415574275` | 34 passed |
| Full Repository Test Suite (PR event) | `46415574278` | 345 passed |
| C2.5 focused adapter tests (push event) | `46415561648` | 34 passed |
| Full Repository Test Suite (push event) | `46415561570` | 345 passed |

Environment: Python 3.12.16; spaCy 3.8.18; GiNZA 5.3.1; `ja_ginza` 5.3.0; SudachiPy 0.6.11; SudachiDict-core 20260723. `pip check` passed and the real `ja_ginza` 5.3.0 model loaded successfully.

These runs validate the implementation at the exact source/test head above. Later changes to this PR must rerun both focused and full suites; no full-suite result is inferred from focused tests.

## 8. Explicit limitations and next boundary

- This is an isolated prototype, not a production adapter.
- `capture_game_like_submission` is not wired to `GamePlayFlow.submit()`.
- GameSession, GamePlayFlow, SentenceReconstructor, Sentence Engine, C1, Scenario Schema v1, UI, and `app.py` remain unchanged.
- C1 remains the current application Submit path until a separately authorized C3 routing change.
- Production Evidence allowlist remains empty. C2.5 does not load a production provider or authorize any Evidence source.
- S4 Pilot remains TEST_ONLY; no linguistic review gate is passed by adapter or CI tests.
- No native-speaker certification, Japanese correctness claim, persistent score, or player history is introduced.
- C3 GameSession/UI integration remains a separate future phase and is not authorized by this implementation PR.

**PR #18 remains Draft/Open/Unmerged. No merge is requested.**