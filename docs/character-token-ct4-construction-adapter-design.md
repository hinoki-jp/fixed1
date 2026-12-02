# CT-4 Character-to-Construction Adapter — Compatibility and Contract Design

**Project:** Kotoba no Tsukaikata Lab / ことばの使い方ラボ  
**Phase:** CT-4 — Construction integration design  
**Date:** 2026-12-02  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 — Draft / Open / Unmerged  
**Status:** Character-to-Construction mapping, exact-version profile repository, canonical Context/Intent resolver, strict Scope Registry repository, S5.0 snapshot assembly, immutable submit-time capture pipeline, Scenario-v1 Character inventory fixture factory, and an isolated Character Workspace Test Lab are implemented. Production World integration, production Character source/Decoy authoring, C1/S5.3 Submit routing, and live language evaluation remain unimplemented.  
**Scope:** Define a safe mapping boundary from Character Composition to existing construction/evaluation contracts

## 1. Purpose

CT-1 establishes acquired Character Instances. CT-2 establishes Character Occurrences, player-authored Text Spans, Composition, and Composition Output v1.0. CT-3 establishes Word-first and Sentence-first workflows.

CT-4 must define how an explicit Character Composition can become a construction representation without assuming that a Text Span is a word, without inferring particle roles or hosts, and without changing the existing GameSession / Game Tile construction model.

The adapter is a new additive boundary. It is not a migration of the current GameSession.

## 2. Verified existing-system facts

The following current repository contracts were inspected:

1. Character Composition Output v1.0 contains ordered Character Occurrences, Character Instance / Definition / Source Record IDs, Text Spans, exact raw_text, punctuation occurrence IDs, mode, revision, and provenance.
2. Existing GameSession operates on ScenarioGameTile / SelectedTile records. Its identities are tile_id and token_id, not Character Occurrence IDs.
3. Existing SentenceReconstructor reconstructs from Game Tiles and has no Character Occurrence input.
4. Existing C2.4 Game-to-Snapshot mapping derives lexical occurrences from Scenario vocabulary entries selected by token_id. It explicitly rejects text parsing, guessed particle hosts, and ambiguous token IDs.
5. S5.0 SubmissionSnapshot accepts TokenOccurrence records with stable occurrence_id, sequence_index, exact text, lexical_key, and TokenKind (LEXICAL or PARTICLE).
6. S5.0 ParticleHostAssignment requires particle_occurrence_id, particle text, slot_id, and host_occurrence_id.
7. S5.0 PunctuationMark requires punctuation_id, boundary_index, ordinal, and mark.
8. S5.0 requires an explicit TileMode. TileMode is a representation property, not the same concept as Word-first / Sentence-first or Challenge / Guided.
9. Existing C2.4 mapping and scope binding require a captured Scenario, explicit scope-registry metadata, and exact canonical provenance. Scenario Schema v1 does not itself provide S5 context/intent profile IDs and versions.

These facts mean the old Game-to-Snapshot adapter cannot simply be reused for Character Composition.

## 3. Required boundary

Proposed flow:

Character Composition Output v1.0
    + explicit Character Construction Mapping Draft
    + captured Scenario / slot / scope binding
    -> Character-to-Construction Adapter
    -> mapping and structural validation
    -> immutable Character Construction Output
    -> existing S5.0 SubmissionSnapshot adapter boundary
    -> existing explicit Submit / S5.3 path, only after separate integration approval

The adapter must be pure over captured immutable inputs. It must not read live UI state, mutate Composition, or call evaluation during editing.

## 4. Core distinction: Text Span is not Lexical Occurrence

A Text Span is only a player-authored visual/text grouping. It does not automatically become:
- a Dictionary entry;
- a lexical item;
- a word;
- a bunsetsu or morpheme;
- an accepted answer;
- a verified grammatical unit.

To create a Lexical Occurrence, the player or an explicitly approved Scenario-authored construction action must designate one or more Character Occurrences as one lexical candidate. That designation is a separate construction action, not a side effect of creating a Text Span.

A mapping may reference a Text Span as a convenience, but the adapter must still receive an explicit designation that the span is to be used as a lexical occurrence. Surface equality alone is never sufficient.

## 5. Proposed mapping records

These are CT-4 design records, not implemented classes.

### 5.1 Lexical Construction Occurrence

Proposed fields:
- lexical_occurrence_id: stable ID within the construction draft
- character_occurrence_ids: ordered, non-empty Character Occurrence IDs
- surface: derived exact concatenation; not independently authored
- lexical_key: exact surface string for the current S5 contract; no invented lemma
- source_text_span_id: optional provenance link to the player-created span

Rules:
- All referenced Character Occurrences must exist in the source Composition.
- The referenced occurrences must form one contiguous range in Composition order.
- Their order must match the Composition order.
- A lexical occurrence must not contain punctuation or an occurrence designated as a particle.
- The adapter does not query Dictionary or GiNZA to verify the grouping.
- The lexical_key is the exact player-designated surface, not a token ID, lemma, normalized form, or dictionary key.

### 5.2 Particle Construction Occurrence

Proposed fields:
- particle_occurrence_id: stable construction occurrence ID
- character_occurrence_ids: ordered Character Occurrence IDs composing the particle string
- surface: derived exact concatenation
- slot_id: explicit approved Scenario/Encounter slot reference
- host_lexical_occurrence_id: explicit Lexical Construction Occurrence ID

Rules:
- Particle role is assigned explicitly in Construction, never from CharacterCategory or surface text.
- Particle characters must form one contiguous range in Composition order.
- The particle group must not overlap a lexical group or another particle group.
- The host must resolve to exactly one lexical occurrence.
- A particle cannot host itself.
- The adapter must not infer host from nearest text, matching surface, token ID, or dictionary analysis.
- One submitted particle occurrence maps to one explicit slot and one explicit host. Multi-slot expansion is not allowed unless a later contract explicitly defines separate occurrences.

### 5.3 Construction order

The mapping draft must provide an explicit ordered list of lexical and particle construction occurrence IDs and punctuation occurrence IDs. This Construction Order is distinct from Character Acquisition Order and Composition Order. The adapter must preserve both the original Composition sequence and the final Construction sequence.

The adapter must reject:
- overlapping source character ranges;
- duplicate use of a Character Occurrence;
- missing or ambiguous IDs;
- a group whose members are not contiguous;
- Construction Order that cannot reproduce the exact constructed surface from its mapped occurrences and punctuation.

The adapter may not reorder or rewrite the source Composition to make a mapping pass. Construction Order is a separate player-authored sequence.

## 6. Coverage and incomplete drafts

The adapter must distinguish three cases:

1. **Valid complete mapping:** every non-punctuation Character Occurrence intended for construction belongs to exactly one explicit lexical or particle occurrence; all references and host assignments resolve.
2. **Incomplete mapping:** one or more selected non-punctuation Character Occurrences have not yet been designated for construction, or a required construction action is unfinished. Keep the draft editable and return an explicit incomplete / NOT_EVALUATED result. Do not call S5.3 and do not label the Japanese wrong.
3. **Invalid mapping:** duplicate, overlapping, missing, cross-composition, ambiguous, or non-contiguous references exist. Return a structural mapping error with stable issue codes; do not call S5.3.

A valid mapping may still represent a PARTIAL construction relative to Scenario requirements. Structural validity and requirement completeness remain separate, consistent with C2.4.

Unused acquired Character Instances remain in Inventory. They are not errors and do not enter the Composition mapping unless selected.

## 7. Punctuation mapping

Punctuation remains a separate Character Token category and a Character Occurrence in the source Composition.

For each punctuation occurrence:
- preserve the exact punctuation occurrence ID and surface;
- include it explicitly in Construction Order;
- derive its S5 boundary from the ordered lexical/particle construction occurrences before it in Construction Order;
- preserve multiple punctuation marks at one boundary using stable ordinals;
- require punctuation to occupy a boundary between construction occurrences for the initial adapter;
- reject punctuation embedded inside a lexical/particle group unless a future contract explicitly supports that structure.

The boundary index counts S5 construction occurrences preceding the punctuation in Construction Order, not Unicode code points, grapheme clusters, or source Character Occurrence indices.

No punctuation is inserted, normalized, moved, or guessed.

## 8. Mapping to S5.0

For a fully validated construction draft, the adapter may create the following S5.0 values:

| S5.0 field | Character Composition source |
|---|---|
| TokenOccurrence.occurrence_id | Stable Lexical / Particle Construction Occurrence ID |
| TokenOccurrence.sequence_index | Final validated construction occurrence order |
| TokenOccurrence.text | Exact derived surface of the mapped Character Occurrences |
| TokenOccurrence.lexical_key | Exact lexical/particle surface under current contract; no invented lemma |
| TokenOccurrence.kind | Explicit construction designation: LEXICAL or PARTICLE |
| ParticleHostAssignment.particle_occurrence_id | Particle Construction Occurrence ID |
| ParticleHostAssignment.host_occurrence_id | Explicit Lexical Construction Occurrence ID |
| ParticleHostAssignment.slot_id | Explicit Scenario/Encounter slot reference |
| PunctuationMark.punctuation_id | Original punctuation Character Occurrence ID or a stable adapter ID linked to it |
| PunctuationMark.boundary_index | Count of preceding lexical/particle occurrences |
| SubmissionSnapshot.surface_text | Exact constructed surface reconstructed from explicit Construction Order |

Before constructing the snapshot, the adapter must verify that concatenating the ordered lexical, particle, and punctuation surfaces in Construction Order reproduces the exact constructed surface. Preserve CompositionOutput.raw_text separately as the source Composition text; do not overwrite it. If Construction Order differs from Composition Order, record the difference and both sequences in provenance. The S5 surface_text is the explicitly constructed sentence, not an inferred or rewritten version of the source Composition text.

The adapter must preserve a separate trace mapping each S5 occurrence back to:
- Character Occurrence IDs;
- Character Instance IDs;
- Character Definition IDs;
- Character Source Record IDs;
- Composition ID and revision;
- source Text Span ID, if used;
- explicit player construction action and host assignment.

The existing S5.0 contract is not to be changed to add these trace fields. Keep the extended provenance in the adapter result/trace envelope.

## 9. TileMode and play-mode separation

Word-first / Sentence-first is a Character Composition workflow axis.

Challenge / Guided is a pedagogical play-mode axis.

S5 TileMode (SEPARATE / ATTACHED) describes how particles are represented relative to lexical occurrences in the submitted construction. It is not either of the above axes.

For the proposed Character Construction model, lexical and particle occurrences are explicitly represented separately. Therefore SEPARATE is the likely mapping, but this must remain an explicit adapter configuration decision and must be confirmed against the final Challenge/Guided product behavior. Do not infer TileMode from composition_mode.

The adapter must preserve composition_mode and play_mode as trace metadata outside the S5 logical language signature unless a later versioned contract explicitly adds them.

## 10. Scenario and source-record constraints

- Character Required / Alternative / Decoy source type is gameplay provenance, not language evidence.
- The adapter must not convert Required into correctness, Alternative into accepted answer, or Decoy into wrongness.
- Current Scenario Schema v1 vocabulary and particle_slots are built around Word/Game Token IDs. They are not automatically a complete source for arbitrary Character Tokens.
- CT-4 must use an explicit Character Scenario/Encounter binding or a separately reviewed source registry for character availability and particle slots. Do not mutate Scenario Schema v1 in this phase.
- A Character Source Record must resolve to the captured Scenario/Encounter provenance; the adapter must reject stale or mismatched references.
- Context and communicative-intent scope binding must reuse the C2.4 canonical capture and explicit scope registry rules. Never fabricate context_id, intent_id, or profile versions.

## 11. Error model proposal

Stable adapter issues should distinguish:
- ADAPTER_INPUT_INVALID
- CHARACTER_OCCURRENCE_UNKNOWN
- CHARACTER_OCCURRENCE_DUPLICATED
- CHARACTER_RANGE_NOT_CONTIGUOUS
- CHARACTER_RANGE_OVERLAP
- CHARACTER_OCCURRENCE_UNMAPPED
- LEXICAL_ROLE_NOT_EXPLICIT
- PARTICLE_ROLE_NOT_EXPLICIT
- PARTICLE_SLOT_UNKNOWN
- PARTICLE_HOST_MISSING
- PARTICLE_HOST_AMBIGUOUS
- PARTICLE_HOST_NOT_LEXICAL
- PUNCTUATION_BOUNDARY_INVALID
- SURFACE_RECONSTRUCTION_MISMATCH
- SCENARIO_SOURCE_MISMATCH

These names are design proposals only. Freeze and version the issue-code set before runtime/UI exposure.

## 12. Tests required before integration

### Source and identity
1. Composition ID/revision and Scenario ID consistency.
2. Every Character Occurrence resolves to one Character Instance/Definition/Source Record.
3. Repeated visible characters remain distinct.
4. Stale or cross-composition IDs are rejected.

### Explicit grouping
5. Text Span without explicit lexical designation is not emitted as lexical.
6. Lexical grouping preserves exact surface and occurrence order.
7. Particle grouping requires explicit particle role, slot, and host.
8. CharacterCategory does not imply lexical or particle role.
9. Overlap, duplicate, non-contiguous, and missing references are rejected.

### S5 mapping
10. Lexical and particle occurrence IDs are stable and unique.
11. Particle host points to one lexical occurrence.
12. Punctuation boundary and ordinal are correct.
13. S5 TokenOccurrence order and surface reconstruct exact raw Japanese text.
14. TileMode is explicit and independent from composition_mode.
15. Incomplete mapping returns NOT_EVALUATED without S5.3 execution.
16. Valid partial construction remains structurally valid where C2.4 requirements permit.
17. Same input and versioned mapping metadata produce deterministic output/digest.

### Protected integration
18. Existing GameSession, SentenceReconstructor, Scenario Schema v1, C1/S5 contracts, and current Submit path remain unchanged.
19. No Dictionary/GiNZA/AI dependency is introduced.
20. No evaluation occurs during editing or rendering; only explicit Submit may cross the evaluation boundary.

## 13. CT-4 v1 decisions adopted and implemented

The following decisions were adopted for the isolated CT-4 v1 adapter and are reflected in the implementation described in Section 16:

1. Character particle slots come from a versioned CharacterConstructionProfile sidecar; Scenario Schema v1 is unchanged.
2. CT-4 v1 emits TileMode.SEPARATE only. Composition mode and pedagogical play mode remain separate trace axes.
3. Lexical and Particle construction roles require explicit Construction Draft records. Text Span is provenance only.
4. Any selected non-punctuation Character Occurrence that is not mapped, or any construction item missing from Construction Order, returns INCOMPLETE with no output. Missing required profile slots are reported separately for later PARTIAL assessment.
5. Punctuation is standalone and explicitly included in Construction Order. Punctuation inside lexical/particle groups is rejected.
6. Each particle assignment uses one unique slot ID and one unique particle occurrence ID. Repeated surface strings are permitted only as distinct approved occurrences/slots.

### 13.1 Remaining integration decisions

The pure mapping core is implemented. The following decisions belong to later integration work, not the core adapter:
1. Authoring, versioning, storage, and lifecycle of CharacterConstructionProfile sidecars.
2. Scope-registry binding and full S5.0 SubmissionSnapshot assembly using the existing C2.4 rules.
3. Workspace UI and player interaction for explicit lexical/particle designation and Construction Order.
4. Challenge/Guided hint presentation for suggested groupings without silently changing player data.
5. Final product-level requirements for which Scenario slots are required in each encounter.

Do not bypass these integration boundaries by adding guessed values to the core adapter.

## 14. Protected boundaries and non-goals

This CT-4 design does not authorize:
- modifying current GameSession / SelectedTile / ConstructionState;
- changing SentenceReconstructor or ParticleComposer;
- changing Scenario Schema v1 or existing scenario JSON;
- changing S5.0/S5.1/S5.2/S5.3 contracts;
- changing C1 evaluation or its current explicit Submit path;
- changing Sentence Engine / SentenceData;
- adding Dictionary, GiNZA, AI, or external language evaluation;
- modifying app.py or gameplay_test_app.py;
- migrating World WordToken / InventoryEntry to Character Instance;
- changing deployment configuration or merging PR #30.

## 15. CT-4 conclusion

The existing S5.0 snapshot contract can represent a Character-based construction only after the player has explicitly grouped Character Occurrences into lexical and particle construction occurrences and explicitly assigned particle hosts. Text Span alone is insufficient.

The pure adapter now exists and accepts CompositionOutput plus a separate explicit Construction Mapping Draft and versioned CharacterConstructionProfile. The next step is to complete profile authoring/lifecycle, Scope Binding and S5 snapshot assembly, then design Workspace UI and explicit Submit integration under separate review. The adapter does not modify Composition Output v1.0 or current GameSession.


## 16. CT-4 adopted defaults and core implementation — 2026-12-02

To move forward without changing Scenario Schema v1 or existing Game construction, the following bounded defaults are adopted for CT-4 v1:

1. **Character particle-slot source:** a separate versioned CharacterConstructionProfile sidecar, keyed by scenario_id and profile_version. It contains explicit slot IDs, allowed exact particle surfaces, and required flags. It does not modify Scenario Schema v1.
2. **S5 TileMode:** SEPARATE only in CT-4 v1 because lexical and particle construction occurrences are represented separately. Word-first/Sentence-first and Challenge/Guided remain separate axes.
3. **Construction designation:** an explicit CharacterConstructionDraft identifies contiguous Character Occurrence ranges as lexical or particle occurrences. A Text Span may be referenced as provenance only when it exactly matches the explicitly designated range; it never assigns a linguistic role by itself. UI is deferred.
4. **Incomplete mapping:** any selected non-punctuation Character Occurrence left unmapped, or any construction item omitted from Construction Order, returns INCOMPLETE with no output. It is editable and must not be sent to S5.3. Missing required Scenario slots do not invalidate a structurally complete mapping; they are exposed separately for later PARTIAL assessment.
5. **Punctuation:** punctuation remains standalone and must be included explicitly in Construction Order. Punctuation embedded inside lexical/particle groups is rejected.
6. **Repeated particles:** each particle occurrence has its own stable ID and unique slot ID in one construction. Identical particle surfaces may repeat only under distinct approved slots/occurrences.

### 16.1 Implemented package

A new package src/game/character_construction/ was added. It is an adapter boundary and does not change the Character Composition package or existing GameSession.

- models.py: CharacterParticleSlot, CharacterConstructionProfile, LexicalOccurrenceDraft, ParticleOccurrenceDraft, CharacterConstructionDraft, CharacterConstructionTrace, CharacterConstructionOutput, MappingStatus, CharacterConstructionResult, and CharacterConstructionError.
- adapter.py: pure validation and mapping from CompositionOutput plus explicit draft/profile/definition/source records into S5.0 TokenOccurrence, ParticleHostAssignment, PunctuationMark, and TileMode components.
- __init__.py: public exports.
- tests/test_character_construction_adapter.py: focused adapter contract tests.

The adapter:
- validates Composition / draft / profile identity and Character Definition / Source Record references;
- validates contiguous source Character Occurrence ranges, no overlap, no duplicate use, and explicit lexical/particle roles;
- validates particle surface against the sidecar slot, and explicit host against a lexical occurrence;
- preserves source Composition Order and independent Construction Order;
- reconstructs constructed_surface_text from Construction Order while preserving source_raw_text unchanged;
- maps punctuation to S5 boundary indices and ordinals;
- preserves Character Instance, Definition, Source Record, source type, and Text Span provenance;
- exposes missing required slot IDs separately from structural mapping validity;
- emits TileMode.SEPARATE and does not call S5.3 or create a full SubmissionSnapshot.

### 16.2 Changed files

| Path | Operation |
|---|---|
| src/game/character_construction/models.py | Add |
| src/game/character_construction/adapter.py | Add |
| src/game/character_construction/__init__.py | Add |
| tests/test_character_construction_adapter.py | Add |

No existing source file was modified by CT-4 core implementation.

### 16.3 Validation

- Character Token Foundation CI run 46780622243: 59 tests passed on CPython 3.14.10. This includes CT-1, CT-2, CT-3 and 18 CT-4 adapter tests.
- Gameplay Test Lab CI run 46780622175: 21 tests passed on Python 3.14.6.
- Full Repository Test Suite run 46780622198: 410 tests passed on Python 3.12; dependency consistency and real ja_ginza 5.3.0 model load passed.
- No local Python execution is claimed.

### 16.4 Risks and mitigations

| Risk | Mitigation |
|---|---|
| Text Span silently becomes a word | Only explicit LexicalOccurrenceDraft creates a lexical S5 occurrence |
| Particle inferred from Hiragana surface | Particle role must be explicitly present in ParticleOccurrenceDraft |
| Wrong particle host | Explicit host ID must resolve to one lexical occurrence |
| Source and construction order are conflated | Both orders are stored; constructed surface is rebuilt from Construction Order |
| Missing required slot is treated as malformed structure | Missing required slots are separate from MappingStatus and exposed for later PARTIAL assessment |
| Unmapped character reaches evaluation | INCOMPLETE result contains no output; no S5.3 call exists |
| Existing Game/S5 runtime is destabilized | Adapter is a new package; existing files and Submit flow are unchanged |

### 16.5 Remaining CT-4 work

1. Confirm full repository CI on the latest PR head.
2. Add the separate Scope Binding / snapshot assembly boundary only after reviewing C2.4 scope-registry requirements.
3. Define Scenario/Encounter authoring and lifecycle for CharacterConstructionProfile.
4. Design Workspace UI actions that create explicit lexical/particle mapping drafts.
5. Integrate only after a separate approval; do not change the current GameSession or current C1 Submit path.


### 16.6 Latest PR-head verification

The latest PR head at verification time was 1ac4763f47815a5a6ef28b3a5818cf68a3790a84. All three workflows passed on that exact head:
- Character Token Foundation run 46780930490: 59 tests passed.
- Gameplay Test Lab run 46780930584: 21 tests passed.
- Full Repository Test Suite run 46780930573: 410 tests passed; ja_ginza 5.3.0 loaded successfully.
No code changes were made after the tested CT-4 implementation commit; the commits through this head were documentation and PR metadata updates.


## 17. CT-4 profile repository slice — 2026-12-02

### 17.1 Purpose and boundary

A versioned JSON repository now loads CharacterConstructionProfile sidecars independently of Scenario Schema v1. It provides exact lookup by `(scenario_id, profile_version)`; it does not infer the newest version, fall back to another Scenario, or derive profiles from the existing word-token Scenario schema.

### 17.2 Changed files

| Path | Operation | Responsibility |
|---|---|---|
| `src/game/character_construction/profile_repository.py` | Add | Strict JSON loading, schema validation, duplicate identity rejection, exact version lookup, and version listing |
| `src/game/character_construction/__init__.py` | Modify | Export the repository and its error type |
| `tests/test_character_construction_profile_repository.py` | Add | Exact lookup, no fallback, malformed schema, duplicate records/slots, and empty catalog tests |
| `data/character_construction_profiles/profiles.json` | Add | Version-1 empty profile catalog; no unreviewed production Scenario profiles are invented |

### 17.3 Runtime behavior

- Root schema must contain exactly `schema_version` and `profiles`; only integer version 1 is accepted.
- Each profile must contain exactly `scenario_id`, `profile_version`, and `particle_slots`.
- Each slot must contain exactly `slot_id`, `allowed_surfaces`, and `required`.
- Duplicate `(scenario_id, profile_version)` identities and duplicate slot IDs are rejected.
- Particle surfaces pass through the existing CharacterParticleSlot validation.
- `get(scenario_id, profile_version)` performs exact lookup only. Missing version or Scenario returns `None`; it never selects a fallback.
- `versions_for(scenario_id)` returns versions in source-file order; it does not claim that the final item is the latest version.
- Loaded records are cached as an immutable tuple for the repository object's lifetime. Recreate the repository object to load a changed file.

### 17.4 Architecture checks

No Scenario Schema v1 fields, existing Scenario JSON, GameSession, SentenceReconstructor, C1/S5 contracts, evaluation runtime, UI, `app.py`, or current Submit path were changed. The empty catalog is intentional: the repository mechanism is ready, but actual per-Scenario slot profiles still require reviewed authoring input. Context/Intent scope IDs and profile versions are not stored in this repository.

### 17.5 Validation

Focused tests cover:
1. exact Scenario + profile-version lookup;
2. missing-version and missing-Scenario no-fallback behavior;
3. duplicate profile identity rejection;
4. strict unknown-field rejection at profile and slot levels;
5. duplicate slot rejection;
6. invalid particle surface rejection;
7. strict integer schema-version validation (boolean is not accepted as integer);
8. valid empty catalog behavior.

CI run IDs and exact test totals will be recorded only after the latest commit's workflow results are complete.

### 17.6 Remaining work

1. Author reviewed CharacterConstructionProfile records for actual Scenarios; do not populate the empty catalog by guessing from Scenario Schema v1.
2. Implement the separate C2.4-compatible canonical Scenario capture and Scope Registry binding.
3. Assemble an immutable S5.0 SubmissionSnapshot only after exact context/intent scope resolution; missing/stale scope must remain incomplete and must never be fabricated.
4. Add the player-facing Character Composition / Construction Workspace.
5. Define Challenge/Guided presentation and hidden-goal boundaries for Character mode.
6. Keep the existing GameSession and C1 Submit route unchanged until a separately reviewed migration decision.


## 18. C2.4-compatible Context / Intent scope resolver — 2026-12-02

### 18.1 Purpose

A pure resolver now binds an explicitly supplied Scenario Scope Registry record to the exact captured context and communicative_intent objects. It follows the C2.4 canonical JSON and qualified-version rules. It does not read a live Scenario object, mutate Scenario Schema v1, create registry records, load evidence, build a SubmissionSnapshot, or call S5.3.

### 18.2 Changed files

| Path | Operation | Responsibility |
|---|---|---|
| src/game/character_construction/scope_binding.py | Add | Canonical object digest, qualified profile-version token, immutable scope records, and independent Context/Intent resolver |
| src/game/character_construction/__init__.py | Modify | Export scope resolver contracts |
| tests/test_character_scope_binding.py | Add | Canonicalization, exact code points, stale digest, Scenario mismatch, missing registry, and version qualification tests |

### 18.3 Binding rules

- Canonical digest uses UTF-8 JSON, recursively sorted object keys, compact separators, ensure_ascii=False, allow_nan=False, and preserves array order and exact string code points.
- Context and Intent digests are calculated independently.
- A missing registry record or a record for another Scenario returns NOT_DEFINED for both scopes; it never falls back.
- A Context digest mismatch invalidates only Context binding; a matching Intent binding may remain valid, and vice versa.
- COMPLETE scope requires explicit profile ID and raw profile version.
- Qualified S5 profile version is the prefix scope-binding-version-v1: plus SHA-256 of canonical JSON [registry_schema_version, raw_profile_version].
- Raw versions, registry record identity, registry schema version, source digests, and per-scope digest-match flags remain available in the resolver result for the future trace envelope.
- The resolver does not infer completeness from Scenario descriptions or communicative goal text.

### 18.4 Tests added

1. Exact Context and Intent digest binding.
2. Object-key order invariance.
3. Array-order sensitivity.
4. Exact Unicode code-point preservation (precomposed and decomposed forms differ).
5. Context-only digest mismatch.
6. Intent-only digest mismatch.
7. Missing registry behavior.
8. Cross-Scenario record rejection.
9. Registry schema version qualification changes the S5 version token.
10. Non-finite JSON number rejection.
11. COMPLETE scope requires ID and version.

### 18.5 Remaining CT-4 work

1. Add strict persistence/loading for the separate Context/Intent Scope Registry, including duplicate identity checks and exact lookup.
2. Assemble S5.0 SubmissionSnapshot from READY CharacterConstructionOutput plus the resolved scope result. Preserve the constructed surface, TileMode.SEPARATE, explicit occurrence/particle/punctuation IDs, and separate source Composition provenance.
3. Define explicit handling for structurally valid but requirement-PARTIAL outputs; do not send incomplete mappings to S5.3.
4. Add immutable submit-time capture/revision binding and a trace envelope.
5. Keep Workspace UI and current GameSession/C1 Submit integration outside this pure resolver slice.


## 19. Scope Registry repository and S5.0 snapshot assembly — 2026-12-02

### 19.1 Strict Scope Registry repository

Added a separate JSON repository for Context/Intent scope records. The repository schema is versioned independently from Scenario Schema v1 and CharacterConstructionProfile.

Changed paths:
- src/game/character_construction/scope_registry_repository.py — strict JSON parsing, record identity checks, and exact Scenario lookup.
- data/evaluation_scope_registry/registry.json — empty registry catalog using schema version 1 and registry version scope-registry-v1.
- tests/test_character_scope_registry_repository.py — strict schema, duplicate, incomplete-profile, and empty-catalog tests.
- src/game/character_construction/__init__.py — exports repository API.

Rules:
- Root keys are exact: schema_version, registry_schema_version, records.
- Each active Scenario has at most one registry record in this catalog.
- Duplicate record IDs and duplicate Scenario IDs are rejected.
- Unknown root, record, and profile fields are rejected.
- COMPLETE profile binding requires explicit ID and raw version.
- Empty registry is valid; missing Scenario returns None and never falls back.
- The catalog intentionally contains no production records until reviewed Context/Intent mappings are authored.

### 19.2 S5.0 Snapshot assembly boundary

Added a pure adapter from CharacterConstructionResult + ResolvedScopeBinding to an immutable SubmissionSnapshot.

Changed paths:
- src/game/character_construction/snapshot_adapter.py — builds S5.0 snapshot and separate immutable trace envelope.
- tests/test_character_submission_snapshot_adapter.py — tests complete, partial, incomplete, stale-scope, and trace-digest behavior.
- src/game/character_construction/__init__.py — exports snapshot assembly contracts.

Behavior:
- INCOMPLETE Character mapping returns NOT_READY with no SubmissionSnapshot.
- READY mapping with all required profile slots creates COMPLETE / VALID construction assessment.
- READY mapping with missing required particle slots creates PARTIAL / NOT_EVALUATED snapshot; this state must not enter S5.3.
- Missing Scope Registry record leaves Context and Intent NOT_DEFINED; it does not invalidate structural construction and does not fabricate IDs or versions.
- Stale Context or Intent digest invalidates only that respective scope binding.
- Snapshot surface_text is the explicit constructed surface, not source Composition raw text.
- TileMode remains explicit SEPARATE.
- Snapshot source trust is LIVE_SUBMISSION.
- Trace preserves source raw text, source Composition Order, Construction Order, Character provenance, raw scope versions, registry record/version, captured scope digests, and the exact S5 snapshot digest.
- The adapter does not call S5.3, C1, an Evidence provider, or any UI code.

### 19.3 Changed-file audit

| Path | Operation |
|---|---|
| src/game/character_construction/scope_registry_repository.py | Add |
| data/evaluation_scope_registry/registry.json | Add |
| tests/test_character_scope_registry_repository.py | Add |
| src/game/character_construction/snapshot_adapter.py | Add |
| tests/test_character_submission_snapshot_adapter.py | Add |
| src/game/character_construction/__init__.py | Modify |

### 19.4 Validation and boundaries

Focused Character Token CI on commit 808f1b8a815fc338ae3df8a4fe57b40210ba81d8 passed 99 tests. Gameplay Test Lab CI on that commit passed. Full Repository Test Suite was still running at the time of this documentation update; its final result must be checked against the latest PR head before claiming full-suite success.

No Scenario Schema v1, Scenario JSON, Sentence Engine, SentenceData, GameSession, SentenceReconstructor, C1 public contract, S5.0/S5.1/S5.2/S5.3 implementation, current Submit path, gameplay_test_app.py, app.py, or deployment configuration was modified.

### 19.5 Remaining work

1. Author reviewed production CharacterConstructionProfile and Scope Registry records for real Scenarios; current catalogs are intentionally empty.
2. Define immutable Submit-time capture/revision lifecycle around the Character Workspace.
3. Build Workspace UI for inventory selection, grouping, particle-role assignment, host selection, Construction Order, edit/undo, and explicit Submit.
4. Define Challenge/Guided display and hint boundaries without leaking hidden intent.
5. Only after those steps, review any S5.3 runtime integration as a separate authorization; do not redirect the existing GameSession/C1 Submit path implicitly.


## 20. Immutable submit-time capture and Character submission pipeline — 2026-12-02

### 20.1 Purpose

Add a point-in-time capture boundary so Character submission assembly uses one immutable Composition revision, one matching Construction Draft, one exact Character Construction Profile, the corresponding Character Definition/Source Record catalog, and one already-resolved Context/Intent scope result.

This closes the pure capture gap before any UI or S5.3 integration. It does not implement a player-facing Submit action or call an evaluator.

### 20.2 Changed-file audit

| Path | Operation | Before | After |
|---|---|---|---|
| `src/game/character_construction/submission_capture.py` | Add | No single immutable envelope joined Composition, Draft, profile, character source records, and resolved scope for one submit-time assembly | Adds `CharacterSubmissionCapture`, deterministic SHA-256 capture digest, strict source-map identity checks, and a pure pipeline from capture through Character mapping and S5.0 assembly |
| `tests/test_character_submission_capture.py` | Add | No focused capture/pipeline tests | Tests deterministic digest, defensive copying of caller mappings, stale revision rejection, cross-Scenario rejection, mapping-key identity, tamper detection, READY snapshot assembly, and incomplete mapping without snapshot |
| `src/game/character_construction/__init__.py` | Modify | Capture/pipeline API not exported | Exports capture, factory, error, pipeline, and result contracts |

### 20.3 Capture contract

The immutable capture stores:
- the exact `CompositionOutput` and its revision;
- the matching `CharacterConstructionDraft`;
- the exact Scenario-bound `CharacterConstructionProfile`;
- immutable tuples of Character Definitions and Character Source Records;
- the already-resolved Context/Intent `ResolvedScopeBinding`;
- a deterministic SHA-256 digest over the complete captured input.

Capture rejects mismatched Composition ID, revision, Scenario ID, profile Scenario, or scope Scenario. Mapping keys must match the immutable IDs inside their values. Caller-owned mappings are copied into sorted tuples; the capture retains no mutable dictionary supplied by the caller. The domain records themselves are frozen dataclasses and their nested collections are tuples.

The digest uses canonical JSON (UTF-8, sorted object keys, compact separators, exact Unicode text, and no NaN/Infinity). It covers Composition Output serialization, every explicit Draft grouping/host/order decision, profile slots and version, sorted Definition and Source Record data, and resolved scope IDs, versions, completeness, registry provenance, captured digests, and digest-match flags.

### 20.4 Pipeline behavior

`CharacterSubmissionPipeline.execute(capture)` performs exactly these pure steps for the supplied capture:
1. Revalidate the immutable capture and its digest.
2. Build the Character-to-Construction mapping from the captured Composition, Draft, profile, Definitions, and Source Records.
3. Pass the mapping result and captured resolved scope into the S5.0 snapshot assembly adapter.
4. Return the capture digest, mapping result, and snapshot assembly result together.

An incomplete Character mapping returns `NOT_READY` and no S5.0 snapshot. A structurally READY mapping may produce the existing COMPLETE/VALID or PARTIAL/NOT_EVALUATED S5.0 snapshot according to the profile requirements. The pipeline does not call S5.3, C1, an Evidence provider, a matcher, or UI code. It does not mutate Composition, Draft, Inventory, or GameSession.

This is a deterministic assembly primitive, not an exactly-once runtime guarantee. A future UI/runtime Submit coordinator must still enforce one authoritative evaluation per explicit player request and stale-result suppression.

### 20.5 Validation

Focused tests were added for the invariants listed above. The first CI pass exposed two test/package import mistakes (CharacterInventory import location and literal escaped newline text in package exports); both were corrected before this document update. The corrected commit is `d31412d2c352f07ef4a97c76a4a4357d76e42c51`. Final workflow conclusions and exact test totals will be recorded only after all three required workflows complete on that exact PR head.

### 20.6 Architecture boundaries

No Scenario Schema v1, Scenario JSON, Sentence Engine, SentenceData, GameSession, SentenceReconstructor, C1 public contract, S5.0/S5.1/S5.2/S5.3 implementation, current Submit path, gameplay UI, `gameplay_test_app.py`, `app.py`, deployment configuration, evidence source, or production scope/profile catalog was changed. The existing empty profile and scope catalogs remain empty; no particle slots, context, intent, or accepted answers were inferred from the existing Scenario dataset.

### 20.7 Remaining work

1. Wait for and verify Character Token Foundation Tests, Full Repository Test Suite, and Streamlit Gameplay Test Lab v2 on the latest PR head.
2. Add reviewed real Scenario Character Construction Profile and Context/Intent Scope Registry records; do not guess their contents.
3. Design and implement the Character Composition / Construction Workspace (inventory, spans, explicit lexical/particle designation, particle host, Construction Order, edit/undo, submit).
4. Add a submit coordinator that binds the capture digest to the exact player request, enforces stale-result invalidation after edits, and calls no evaluator outside explicit Submit.
5. Keep C1/current GameSession routing unchanged until a separate C3 migration decision and explicit approval.


## 21. Initial N5 Character Construction profiles — 2026-12-02

### 21.1 Source and derivation

The Character Construction profile catalog is no longer empty. Six records were added for the six N5 Scenarios currently present in `data/game_scenarios/n5_scenarios.json`.

These are not invented or inferred grammar rules. Each profile copies only the exact existing Scenario Schema v1 `particle_slots` values:
- `slot_id` → profile `slot_id`;
- `allowed_particles` → profile `allowed_surfaces`;
- `required` → profile `required`.

The profile intentionally does not copy the Scenario's `token_id` into a lexical host or infer a host. The player/Construction Draft must still explicitly designate the particle's lexical host. It also does not copy dialogue, context, communicative intent, accepted answers, vocabulary meanings, or evaluation status into the Character Construction Profile.

All six records use profile version `scenario-v1-particle-slots-v1`. This identifies the source contract and sidecar mapping format; any future change to a Scenario's slot facts must be reviewed and reflected in a profile-version update.

### 21.2 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `data/character_construction_profiles/profiles.json` | Modify | Add six Scenario-bound particle-slot profiles copied from the exact Scenario-v1 slot fields |
| `tests/test_character_construction_profile_repository.py` | Modify | Load the default catalog and assert every profile's slot IDs, allowed surfaces, and required flags exactly match its source Scenario |
 
### 21.3 Boundaries and risks

- Scenario Schema v1 and `data/game_scenarios/n5_scenarios.json` were not changed.
- The sidecar is a separately versioned copy, not a live fallback to Scenario data. Runtime lookup remains exact Scenario ID + profile version.
- Profile slots define allowed particle surfaces and required presence only. They do not define host lexical occurrences, accepted answers, or grammatical correctness.
- Context/Intent Scope Registry remains empty; no scope IDs, versions, or evaluation evidence were fabricated.
- A future Scenario slot edit can make the sidecar stale. The exact-source regression test will detect drift and require an explicit profile update/version decision.

### 21.4 Validation and remaining work

A focused regression test now checks the complete six-Scenario catalog against the source JSON. Final workflow status and test totals for the latest commit must be checked before release claims.

Remaining work:
1. Review whether each Scenario's existing particle slot is sufficient for the Character Construction exercise; this copy establishes a structural slot contract only.
2. Create separately reviewed Context/Intent scope profiles and registry records if approved evaluation is expected.
3. Build and test the Character Composition / Construction Workspace.
4. Implement explicit Submit coordination and then separately review S5.3 integration.


## 22. Scenario-v1 grapheme inventory fixture factory — 2026-12-02

### 22.1 Purpose

Added a deterministic factory to expand existing Scenario-v1 vocabulary surfaces into Character-level Inventory records for an isolated Character Workspace test surface.

This is a fixture/data-preparation boundary, not the autonomous World Token Movement Engine. It does not create World Pickup Entities, move Tokens, collect items, or connect to GameSession.

### 22.2 Source mapping

- Each Scenario vocabulary `text` is segmented with the project's Unicode Grapheme Cluster segmenter.
- Each grapheme becomes a distinct Character Instance with a unique acquisition sequence.
- Reusable Character Definitions are keyed by the complete grapheme code-point sequence and visual CharacterCategory.
- Scenario vocabulary `required: true` maps to source provenance `REQUIRED`; `required: false` maps to `ALTERNATIVE`.
- Scenario `particle_slots.allowed_particles` are expanded into separate ALTERNATIVE Character Instances, so the player can explicitly select the authored particle choices instead of the factory silently attaching them to a word.
- Scenario `punctuation_rules` are expanded into separate PUNCTUATION Character Instances with ALTERNATIVE provenance because Scenario v1 does not declare those rule records as mandatory.
- Punctuation embedded in a vocabulary surface (for example, an optional greeting ending in `。`) is also emitted as its own PUNCTUATION Character Instance, not kept inside a non-punctuation Character Definition.
- No Decoy records are generated because the current Scenario Schema v1 data does not author a Decoy source list.

The factory does not import meanings, infer word boundaries, assign lexical/particle roles, identify particle hosts, or alter Scenario data.

### 22.3 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `src/game/character_tokens/scenario_inventory_factory.py` | Add | Strict Scenario-v1 to grapheme-level Character Inventory fixture expansion and visual category classification |
| `src/game/character_tokens/__init__.py` | Modify | Export the fixture factory and classifier |
| `tests/test_scenario_character_inventory_factory.py` | Add | Test all current N5 scenarios, grapheme counts including explicit particle choices, required/alternative provenance, punctuation separation, category classification, and invalid inputs |

### 22.4 Validation boundaries

- The factory is deterministic for the same Scenario input and source order.
- Repeated visible graphemes remain separate Character Instances; only Character Definitions are reused.
- Definition IDs include the full grapheme code-point sequence, so canonically distinct graphemes do not collide.
- Source type remains gameplay provenance only. It is not an evaluation label.
- The factory does not synthesize Decoys or infer a source category from grammar.
- This is suitable for isolated workspace fixtures. It is not yet a production World spawn/respawn source contract.

### 22.5 Remaining work

1. Verify the factory tests and full CI on the latest commit.
2. Build the isolated Character Composition / Construction Workspace UI using this fixture factory.
3. Keep World Pickup Entity movement/acquisition lifecycle separate from the factory and from Character Composition.
4. Decide a reviewed production Scenario source contract for Decoys and any future Alternative character pools.


## 23. Isolated Character Workspace Test Lab — 2026-12-02

### 23.1 Purpose and run command

Added a standalone Streamlit developer test surface:

```bash
streamlit run character_workspace_test_app.py
```

It is intentionally separate from `gameplay_test_app.py` and `app.py`. It demonstrates Character Inventory selection, Composition editing, Text Span grouping, explicit lexical/particle mapping, explicit Particle Host selection, Construction Order editing, and immutable Submit capture through S5.0 snapshot assembly.

The page displays the Scenario context and non-player dialogue prompt only. It does not render the Scenario communicative-intent goal or the authored player answer line.

### 23.2 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `character_workspace_test_app.py` | Add | Isolated Streamlit Workspace UI using the Character Token, Composition, Construction Draft, profile, scope, capture, and S5.0 pipeline APIs |
| `tests/test_character_workspace_test_app.py` | Add | Syntax compilation and entrypoint-separation checks |

### 23.3 User-visible test flow

1. Select one of the six existing N5 Scenarios.
2. Select individual Character Instances from Inventory; each pickup creates one Character Occurrence and reserves that instance.
3. Reorder or remove Composition occurrences; removed instances return to Inventory through the existing engine.
4. Create player-authored Text Spans over contiguous Character Occurrences.
5. Explicitly designate contiguous character ranges as Lexical or Particle Construction Occurrences.
6. For a Particle, choose a profile slot and an existing Lexical Occurrence as its explicit host.
7. Build Construction Order independently from Composition Order, including punctuation occurrences.
8. Explicitly capture the current revision and build the S5.0 snapshot preview.

A Composition revision change resets the Construction Draft because its captured source revision is no longer current. This avoids accidentally submitting a stale mapping. Text Span creation also changes the Composition revision and therefore resets the Draft.

### 23.4 Explicit limitations

- This is a developer-facing test surface, not the production game UI.
- Inventory is seeded directly from Scenario-v1 vocabulary and punctuation data. It is not spawned into the World and does not test Player/Token movement, collection, spawn cadence, or encounter lifecycle.
- The current Scenario schema has no authored Decoy source pool, so the fixture factory does not generate Decoys.
- Mapping optional vocabulary and punctuation-rule records to ALTERNATIVE source provenance is a fixture-only convention. It is not a finalized production definition of Alternative Tokens and must be reviewed before the factory is reused by the production World.
- The page does not implement Challenge/Guided mode switching, dynamic hints, Undo/Redo history controls, or language evaluation.
- Submit builds S5.0 only. It does not call C1, S5.3, an Evidence Provider, or a matcher.
- No changes were made to `gameplay_test_app.py`, `app.py`, deployment settings, or the current product Submit route.

### 23.5 Validation

The app syntax test compiles the standalone file without importing or executing Streamlit UI code. Full browser interaction and manual Streamlit visual QA remain required. CI status and exact totals must be confirmed on the latest PR head.

### 23.6 Remaining work

1. Verify all CI workflows on the latest commit.
2. Run the standalone app manually and exercise all six Scenarios, including invalid/incomplete mapping paths.
3. Review whether the Workspace should become a tab in the existing Test Lab or remain standalone; do not change deployment entrypoints without approval.
4. Add Undo/Redo and mode-switch preservation if those controls are required for the first deliverable.
5. Keep production World pickup, Character source/Decoy authoring, C1 routing, and S5.3 integration as separately tested boundaries.


## 24. Real Scenario-to-S5.0 integration proof — 2026-12-02

### 24.1 Purpose

Add an end-to-end test using the real `n5_going_somewhere` Scenario rather than hand-built Character Definitions, Sources, Profiles, and Scope records. The test proves that Scenario-derived Character inventory, explicit player-style grouping, profile slot validation, explicit particle host assignment, Construction Order, immutable capture, and S5.0 snapshot assembly work together.

### 24.2 Particle-choice source correction

The Scenario inventory factory now also expands each exact `particle_slots.allowed_particles` value into its own ALTERNATIVE Character Instance. This is necessary because the existing N5 vocabulary strings do not themselves contain the standalone particle choices that Challenge-style construction requires.

Each allowed particle remains a separate selectable Character Instance. The factory does not attach it to a lexical occurrence; the Construction Draft must still explicitly assign its particle role, slot, and lexical host.

### 24.3 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `src/game/character_tokens/scenario_inventory_factory.py` | Modify | Add separately sourced Character Instances for authored Scenario particle-slot choices |
| `tests/test_scenario_character_inventory_factory.py` | Modify | Include particle-slot choice graphemes in expected counts and assert exact particle alternatives are present |
| `tests/test_character_submission_scenario_integration.py` | Add | Exercise real N5 Scenario inventory → Composition → explicit Construction Draft → capture → S5.0 snapshot |

### 24.4 Integration cases

The real Scenario test proves:
1. `に` can be explicitly selected from the authored destination slot and mapped to the `学校` lexical occurrence.
2. `へ` can be selected as the other authored alternative and mapped to the same explicit host.
3. Omitting the required destination particle while otherwise mapping every selected Character Occurrence produces a structurally READY but requirement-PARTIAL S5.0 snapshot with NOT_EVALUATED structural outcome.

The fixture also selects the period punctuation as a standalone Character Occurrence. Its source Composition sequence intentionally differs from Construction Order because the particle instance is acquired after the punctuation fixture. The adapter preserves both sequences and emits the requested constructed surface without rewriting source Composition text.

### 24.5 Validation

Character Token Foundation CI on commit `7a8649f0ffdc71c3463bca042397f1643034cd45` passed 127 tests. The Full Repository Test Suite and Streamlit Gameplay Test Lab v2 were still running at the time this section was drafted; final status must be verified on the latest PR head.

### 24.6 Boundaries

No Scenario Schema v1 or Scenario JSON was changed. No host was inferred from the Scenario's `token_id`; the test explicitly assigns the player-authored host. No Accepted Answer or evaluation status is used as a shortcut. No C1 or S5.3 runtime is invoked.

Remaining work:
1. Confirm all workflows on the latest PR head.
2. Manually run and exercise the standalone Workspace UI.
3. Review production semantics for optional vocabulary and punctuation-rule source provenance before using the fixture factory in the World.
4. Keep World movement/acquisition and C1/S5.3 routing as separate integration phases.


## 25. Dual Composition mode switching and Workspace reset behavior — 2026-12-02

### 25.1 Workspace behavior added

The isolated Workspace now exposes both Composition modes:
- **Word-first** — Text Spans are presented as the primary player-authored grouping aid.
- **Sentence-first** — players arrange Character Occurrences directly; Text Spans remain optional.

Switching between these modes calls the existing Composition Engine mode transition. Character Occurrences, Text Spans, their order, and explicit Construction Draft groupings/particle hosts/Construction Order are preserved.

Because a mode change increments Composition revision, a narrowly scoped `CharacterConstructionDraftEditor.rebind_revision()` operation now permits rebinding only when:
- the Draft and new Composition retain the same Composition ID and Scenario ID;
- the new revision is exactly one revision after the Draft;
- the latest Composition edit is explicitly a `set_mode:` operation;
- before-order, after-order, affected occurrence IDs, and current occurrence IDs all match exactly.

A reorder, selection, removal, clear, or any other Composition edit cannot use this rebind path. Such edits require a new Draft for the new revision. This prevents stale mappings from being carried across content changes while preserving user work across a pure mode switch.

The Workspace also adds a **Clear Composition and return all characters to Inventory** action. It uses the existing Composition Engine clear operation, returns reserved Character Instances to Inventory without changing their identities, creates a new Draft for the resulting revision, and invalidates any prior snapshot preview.

### 25.2 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `src/game/character_construction/draft_editor.py` | Modify | Add guarded mode-only Draft revision rebinding with exact edit-provenance checks |
| `tests/test_character_construction_draft_editor.py` | Modify | Verify explicit group/host/order preservation on mode switch and rejection after non-mode edits |
| `character_workspace_test_app.py` | Modify | Add Word-first/Sentence-first selector and Clear Composition action |
| `tests/test_character_workspace_test_app.py` | Modify | Add Streamlit AppTest initial-render smoke test; skip only when Streamlit AppTest is unavailable |

### 25.3 Validation

On commit `467d0f1c003f720462ecd3a583d6f36e23d3eb39`:
- Character Token Foundation Tests: **130 tests passed**, 1 skipped because Streamlit AppTest is not installed in that isolated test environment.
- Full Repository Test Suite: **488 tests passed**. This run includes the Streamlit AppTest initial-render smoke test, which passed.
- Streamlit Gameplay Test Lab v2: **21 tests passed**.

All three workflows completed successfully. A Streamlit bare-mode ScriptRunContext warning appeared during AppTest and was explicitly reported by Streamlit as ignorable; the app smoke test itself passed.

### 25.4 Remaining Workspace limitations

- Challenge and Guided are not yet implemented in this Workspace.
- Dynamic hints, Undo/Redo, production World spawning/collection, and production Decoy authoring remain out of scope.
- The AppTest validates initial rendering only. Full manual interaction QA across all six Scenarios remains required.
- The Workspace remains standalone and does not replace `gameplay_test_app.py` or change `app.py` / deployment entrypoints.


## 26. World Pickup Entity ↔ Character Instance boundary — 2026-12-02

### 26.1 Purpose

Implement the separation identified in the CT-0 architecture review:

- **WorldPickupEntity** is the active object that exists in the World before collection. It references one Character Definition and one Scenario Source Record and carries a discrete Cell coordinate plus spawn/lifecycle metadata.
- **CharacterInstance** is the acquired Inventory object created only after successful collection. It preserves the Definition and Source Record references and receives its own unique instance ID and acquisition sequence.

A World Pickup Entity is not itself an Inventory Character Instance. Collection is the explicit handoff between these lifecycles.

### 26.2 Contract and behavior

Added `WorldPickupEntity`, `WorldPickupStatus`, `CharacterPickupAdapter`, and `CharacterPickupResult`.

The adapter:
1. accepts only an ACTIVE World Pickup Entity;
2. validates exact player Cell equality — proximity does not collect;
3. resolves the exact Character Definition and Source Record IDs;
4. rejects mismatched mapping keys or Definition/Source references;
5. returns a new immutable result containing a COLLECTED World Pickup Entity and a new Character Instance with caller-supplied stable ID/acquisition sequence;
6. does not mutate the original pickup or Inventory. The caller explicitly adds the returned Character Instance to Inventory.

The spatial contract is intentionally a discrete two-dimensional integer Cell tuple. It does not hard-code a 5×5 board boundary; the World owns board bounds and movement. Future continuous or 3D movement must use a separate spatial contract, not widen this current discrete Cell model.

### 26.3 Changed-file audit

| Path | Operation | Responsibility |
|---|---|---|
| `src/game/character_tokens/world_pickup.py` | Add | Immutable World Pickup Entity, lifecycle statuses, exact-Cell collection adapter, and collection result |
| `src/game/character_tokens/__init__.py` | Modify | Export the World Pickup boundary API |
| `tests/test_character_world_pickup.py` | Add | Exact-cell behavior, inactive pickup rejection, source identity, 2D discrete Cell validation, no hard-coded board bounds, and Inventory acquisition handoff |

### 26.4 Protected boundaries

This is a domain handoff contract only. It does not:
- implement or change autonomous Token Movement;
- spawn, move, expire, or despawn World entities;
- replace the current World Token / TokenMotion / WorldCore models;
- modify the 5×5 Test Lab;
- modify GameSession, SentenceReconstructor, C1, S5.0, or S5.3;
- connect World collection to the Character Workspace Test Lab.

The World simulation remains responsible for deciding when an entity leaves the World, when it expires, and when a replacement should spawn. This adapter only performs the exact-cell collection transition.

### 26.5 Remaining work

1. Verify the new World Pickup tests in Character Token Foundation and Full Repository workflows.
2. Define a separately reviewed adapter from the existing WorldCore/TokenMotion event model to WorldPickupEntity; preserve current autonomous movement and Q29/Q5 rules.
3. Connect successful collection to CharacterInventory acquisition using stable instance IDs and contiguous acquisition sequences.
4. Keep World Pickup movement state separate from Character Composition and Construction state.
