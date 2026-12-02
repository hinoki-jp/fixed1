# CT-4 Character-to-Construction Adapter — Compatibility and Contract Design

**Project:** Kotoba no Tsukaikata Lab / ことばの使い方ラボ  
**Phase:** CT-4 — Construction integration design  
**Date:** 2026-12-02  
**Branch:** streamlit-gameplay-realtime-v3  
**PR:** #30 — Draft / Open / Unmerged  
**Status:** Design review; no adapter implementation  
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

## 13. Open decisions blocking CT-4 implementation

1. **Character particle-slot source:** how Scenario/Encounter authoring supplies valid slot IDs and allowed particles for Character Composition without changing Scenario Schema v1.
2. **TileMode mapping:** confirm whether all Character Composition submissions use S5 SEPARATE or whether any approved representation can be ATTACHED.
3. **Construction designation UX:** confirm how the player explicitly marks character ranges as lexical or particle occurrences, especially when a Text Span contains multiple semantic units.
4. **Incomplete mapping UX:** decide whether unassigned selected characters remain in a construction draft while the rest is submitted, or whether Submit remains blocked until all selected characters are classified. The safe initial default is to block S5 submission while any selected non-punctuation occurrence is unmapped.
5. **Punctuation inside groups:** initial default is reject; no automatic split.
6. **Slot reuse and repeated particles:** initial default follows S5.0 uniqueness rules; repeated particle instances require distinct approved slot IDs and stable occurrence IDs.

These decisions must be resolved before adapter runtime implementation. Do not guess them in code.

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

The correct next step is to resolve the six implementation blockers in Section 13, then implement an isolated pure adapter that accepts CompositionOutput plus a separate explicit Construction Mapping Draft. The adapter must not modify the Composition Output v1.0 contract or current GameSession.
