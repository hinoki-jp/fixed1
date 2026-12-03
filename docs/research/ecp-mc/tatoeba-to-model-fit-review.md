# Tatoeba-to-ECP-MC Model Fit Review

Review date: 2026-12-04
Scope: read-only compatibility review of current research models on branch study/japanese-example-corpus-pipeline. No runtime model or production schema was changed.

## 1. Executive finding

Tatoeba can supply source-identified Japanese utterance text and translation-link evidence. It cannot, by itself, supply the Dialogue, Turn, Speaker, Addressee, Context proposition, or Player Intent required by the current ECP-MC models.

Therefore the safe integration shape is:

Tatoeba source sentence → provenance-preserving source record → reviewed utterance evidence → only then, if context is independently available or project-authored and reviewed, an ECP-MC Turn / Pattern / Context record.

Do not convert every Tatoeba sentence into a synthetic Dialogue or Context Item. Do not infer a speaker, recipient, speech act, intent, or scene from a Japanese-English pair alone.

## 2. Current model contracts inspected

### CompositionPattern and UtteranceSegmentRecord

The current Pattern model can hold:
- Pattern identity and label;
- Character Item IDs and punctuation Item IDs;
- optional source Dialogue and Turn IDs;
- source utterance and ordered element IDs;
- segment records with source text, sequence index, element IDs, reconstructed text and optional communicative function;
- review status and the four evaluation dimensions.

The default review state is AI_REVIEWED_RESEARCH_ONLY and all four evaluation dimensions default to Unverified. Pattern identity or source linkage does not itself imply linguistic approval.

**Tatoeba fit:** a source sentence can be preserved as an utterance/source evidence record and may later support a Pattern. A translation link can be stored as a translation relation, but must not be treated as an approved alternative construction or a complete communicative intent.

### TurnBlueprint

TurnBlueprint requires explicit blueprint, fixture revision, session, Dialogue, Turn, and Speaker identities. It may include Addressee, character items, punctuation, patterns, source refs, and scenario linkage. Its source status is restricted to APPROVED_FOR_RESEARCH_ONLY.

**Tatoeba fit:** Tatoeba does not provide the full required turn/speaker identity structure in its sentence and translation-link exports. A sentence cannot be loaded directly as a TurnBlueprint without an independently authored/reviewed research fixture supplying the missing dialogue structure.

### ContextItem

ContextItem models an explicit proposition with actor, action, target, scope, status, evidence references, source Turn/Pattern/Segment provenance, speech act, review state and lifecycle. The model requires non-empty evidence references. Unless marked as initial context, it requires source Turn provenance; Segment provenance also requires source Turn and Pattern IDs.

**Tatoeba fit:** a sentence/translation pair alone is not enough to create a ContextItem. It does not reliably establish who asserted what, to whom, with what speech act, or whether a proposition was accepted, declined, or confirmed. Keep intent/context absent until independently supported.

### DialogueThread

DialogueThread and its nodes model root Dialogue identity, revisions, branches, exact parent revisions and optional pinned Context Bridge identity/hash. Branches do not inherit Local Context implicitly.

**Tatoeba fit:** the standard sentence export does not provide dialogue branch or turn-thread structure. Do not fabricate Thread nodes from translation links.

### ReusableKnowledgeCandidate

A ReusableKnowledgeCandidate requires at least two source examples from at least two distinct Dialogues, with provenance through Context snapshots and Context Items. Human-reviewed/approved status requires reviewer identity and evidence.

**Tatoeba fit:** isolated Tatoeba sentences cannot directly become reusable knowledge candidates. They can be source material for independently reviewed examples, but reusable knowledge needs separate evidence across distinct dialogues.

### CharacterTokenInstance

CharacterTokenInstance requires exactly one Unicode EGC, a stable instance ID, scope, source blueprint/item identity, source role, and provenance. The visible grapheme is not the instance identity.

**Tatoeba fit:** after an authorized source utterance is accepted into a research fixture, its text can be segmented into EGCs without rewriting the source. Each generated Character Token must retain source blueprint/item provenance. A source sentence does not itself specify which graphemes are Required, Alternative, Decoy, or Unassigned for a particular task; those are task-scoped design/review decisions.

## 3. Recommended staging boundaries

Keep three layers separate:

### Layer A — External source evidence
- Tatoeba sentence ID, language, exact text, contributor, export release, file hash, source URL, license class and attribution.
- Translation links and target sentence IDs.
- Optional community review records, explicitly marked experimental.

This layer describes what the source actually provides.

### Layer B — Project research annotation
- Research fixture ID and revision.
- Explicitly project-authored dialogue/turn/speaker metadata, if created.
- Context and intent with author/reviewer provenance.
- Explicit links from annotation back to source sentence IDs.
- Separate review evidence and uncertainty.

This layer describes what the project adds; it must never be represented as source-supplied metadata.

### Layer C — ECP-MC model objects
- TurnBlueprint only after the required Dialogue/Turn/Speaker identities exist.
- CompositionPattern only after construction elements and source relations are explicitly mapped.
- ContextItem only when proposition, actor, action, target, scope, evidence and provenance are present.
- ReusableKnowledgeCandidate only after evidence from at least two distinct Dialogues and the required human review.
- CharacterTokenInstance only after task-scoped source role and blueprint/item provenance are supplied.

## 4. Critical implications for game research

1. **Free sentence construction remains foundational.** Tatoeba examples can help discover constructions, but they should not impose one canonical sentence or one fixed answer.
2. **Intent is not translation.** English glosses can assist human understanding but cannot replace a reviewed player-intent representation.
3. **Context is not a property of an isolated sentence.** It must be attached through explicit evidence or project-authored, reviewed context.
4. **Alternatives require review.** Two linked translations or similar Japanese strings are not automatically interchangeable answers.
5. **Four dimensions remain independent.** A source review, translation link, or Pattern match must not automatically promote Grammar, Naturalness, Context, or Meaning.
6. **Source and task roles are separate.** EGC segmentation identifies grapheme boundaries; Required/Alternative/Decoy status is assigned by the task blueprint, not by the corpus.
7. **Keep ECP-MC research isolated.** This review does not authorize production Game Engine integration, SentenceData changes, or corpus bundling.

## 5. Recommended next research step

Before writing a Tatoeba importer, create a small, non-distributable fixture specification that contains:
- 5–10 source-identified Japanese sentences;
- their exact Tatoeba IDs and contributor/license metadata;
- linked English translation IDs kept as separate records;
- no invented dialogue or intent;
- a separate project-authored annotation example showing how a reviewer could add a Dialogue, Turn, Speaker, Context and Player Intent without confusing those additions with source facts;
- one explicit mapping example to Pattern/TurnBlueprint/ContextItem and one rejected mapping example demonstrating why a bare sentence is insufficient.

This fixture can test whether the current ECP-MC models represent the evidence cleanly before any bulk import, corpus schema, or game integration is attempted.

## 6. Files inspected

- src/research/ecp_mc/models/pattern.py
- src/research/ecp_mc/models/turn.py
- src/research/ecp_mc/models/context.py
- src/research/ecp_mc/models/dialogue_thread.py
- src/research/ecp_mc/models/reusable_knowledge.py
- src/research/ecp_mc/models/character_token.py
- src/research/ecp_mc/pattern_evidence.py
- src/research/ecp_mc/models/pattern_evidence.py
