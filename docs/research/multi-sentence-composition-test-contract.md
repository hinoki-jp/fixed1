# ECP-MC-1 — Multi-Sentence Composition Test Contract

**Status:** APPROVED WITH CONDITIONS — design baseline only; implementation not authorized  
**Workstream:** Japanese Example Corpus Pipeline / Multi-Sentence Composition Experiment  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Scope:** Research-only; no production integration or current UI changes
**Project Owner decision:** APPROVED WITH CONDITIONS — 2026-12-02  
**Date:** 2026-12-02

---

## 1. Purpose and exit condition

ECP-MC-1 turns the ECP-MC planning specification into a testable contract. It must prove that a learner can:

1. construct an utterance from visible-character Character Token instances;
2. use either Word-first or Sentence-first composition;
3. preserve the same normalized utterance contract across both modes;
4. confirm one turn without losing its construction or transcript;
5. construct later turns using the dialogue state established by earlier turns;
6. distinguish an individually well-formed utterance from a response that is unsuitable for the current context;
7. revise an earlier turn without silently leaving dependent later turns trusted as if nothing changed.

**ECP-MC-1 is complete when** the data contract, fixture requirements, test matrix, expected observations, and review gates in this document are internally consistent and can guide an isolated prototype without changing existing application contracts.

This document does not authorize implementation in `app.py`, `gameplay_test_app.py`, Scenario v1, Sentence Engine, CTF, or CT-5.

## 2. Test boundary and terminology

### 2.1 Three distinct layers

| Layer | Responsibility | Must not be confused with |
|---|---|---|
| Character source inventory | Supplies individually addressable visible grapheme instances and punctuation elements | A word list or a CTF World Pickup Entity |
| Turn construction | Records how the learner arranges characters/groups into one utterance | The dialogue transcript |
| Dialogue session | Preserves confirmed turns and evolving context | A single long sentence or a flat list of strings |

### 2.2 Terms

- **Character Token instance:** one uniquely identified instance of one Unicode extended grapheme cluster.
- **Punctuation element:** separately identified punctuation, with its own position and required/optional/alternative rule.
- **Word/Phrase Group:** a temporary learner-created grouping of Character Token instances in Word-first mode. It is not a new source token.
- **Utterance:** the normalized Japanese text produced for one turn, excluding metadata.
- **Turn:** one speaker's conversational contribution. A turn may contain more than one clause or sentence if the fixture explicitly defines it that way.
- **Dialogue History:** ordered confirmed turn records, including speaker and utterance.
- **Dialogue State:** structured facts, proposals, decisions, and unresolved questions established by the dialogue so far.
- **Current Turn Intent:** the communication goal for the active turn.
- **Construction Pattern:** one reviewed way to express the turn intent in the given context.
- **Unverified:** evidence is insufficient to determine a dimension; it is not a synonym for incorrect.

### 2.3 Explicit exclusions

- No direct import of Tatoeba/JESC/BCCWJ/CSJ data in this milestone.
- No external AI evaluation.
- No dictionary lookup or dependency on `jitendex.db`.
- No persistence, accounts, multiplayer, production scoring, or player profile.
- No changes to existing Scenario v1 or current gameplay pages.
- No live CTF pickup/collection requirement.
- No automatic claim that every possible Japanese response has been enumerated.

## 3. Normative test rules

The words **MUST**, **MUST NOT**, **SHOULD**, and **MAY** express the strength of a requirement within this experiment.

### 3.1 Identity and character handling

1. Every character instance MUST have a unique `character_instance_id`, even when its visible grapheme duplicates another instance.
2. A grapheme MUST be segmented as a Unicode extended grapheme cluster. Python code-point indexing alone MUST NOT be assumed to implement this requirement.
3. The original grapheme value MUST be preserved exactly; normalization policy, if any, must be explicit and tested rather than silently applied.
4. Selecting, moving, grouping, removing, or evaluating a character MUST use its instance ID, never its displayed grapheme as a unique key.
5. A character instance can appear in at most one active location at a time: source pool, a Word/Phrase Group, or the sentence sequence.
6. Word-first grouping MUST NOT duplicate or destroy the underlying character instances.
7. Sentence-first MUST be able to arrange the same underlying source inventory without requiring word groups.

### 3.2 Punctuation

1. Punctuation MUST be represented separately from ordinary character content.
2. The initial pilot MUST include Japanese comma `、` and full stop `。`.
3. A punctuation element MUST have a unique ID and a defined placement relative to the utterance sequence.
4. Punctuation requirements MUST be pattern-specific: required, optional, or alternative.
5. The renderer MAY display punctuation naturally in the final text, but the construction record MUST preserve its independent identity and position.

### 3.3 Composition modes and shared output

Word-first and Sentence-first MUST produce the same normalized output shape:

- dialogue_id, turn_id, scenario_id;
- speaker_id and addressee_id;
- composition_mode;
- ordered character instance IDs;
- ordered grapheme values;
- punctuation element IDs and positions;
- assembled utterance text;
- construction completeness;
- selected/reviewed construction pattern reference, if applicable;
- source/provenance references;
- revision number and construction history reference.

Mode-specific UI state (such as temporary group boundaries) MUST remain separate from the shared normalized utterance.

For the same character order and punctuation positions, both modes MUST produce equivalent normalized utterance data. A mode switch MUST preserve the underlying character instances. If grouping conversion is ambiguous, the system MUST request an explicit regrouping or retain the prior grouping as inactive history; it MUST NOT silently discard characters.

### 3.4 Dialogue sequencing and state

1. A dialogue MUST have a stable ordered list of turns.
2. A confirmed turn MUST be appended to Dialogue History and remain visible when the next turn opens.
3. The current turn MUST read its context from the dialogue state before that turn, not only from a hard-coded answer string.
4. Confirming a turn MUST apply only the state updates supported by that turn's reviewed fixture definition.
5. The dialogue state MUST retain the provenance of each fact/decision update, including the turn that introduced it.
6. A later turn's dependency on an earlier turn MUST be explicit (for example, `depends_on_turn_ids` or `reply_to_turn_ids`).
7. If an earlier turn is revised, all downstream turns that depend on changed facts MUST be marked stale or require reconfirmation. They MUST NOT remain silently treated as current.
8. The experiment MUST keep Transcript, Dialogue State, and Current Turn Intent as separate inspectable concepts.

### 3.5 Evaluation and review

Each turn has independent evidence/status for:

- Grammar
- Naturalness
- Context
- Meaning

Dialogue continuity observations MUST also be recorded separately (reply relation, consistency with established facts, question resolution, proposal/decision progression, and closure where relevant).

Rules:

- A construction absent from the reviewed accepted patterns MUST NOT automatically be marked wrong.
- Missing evidence MUST yield Unverified for the affected dimension.
- An incomplete construction MUST remain editable and MUST NOT be converted into a wrong-answer verdict.
- A Decoy is unsuitable for the specified fixture purpose; it is not globally ungrammatical.
- Accepted patterns MUST be scoped to dialogue + turn + intent + context version.
- Alternative patterns MUST have independent review evidence.
- AI-generated suggestions, if ever used later, MUST remain candidates until human review.

## 4. Research fixture data contract (v0.1)

This is a research-only contract. It is not Scenario v1 and is not a production JSON Schema.

### 4.1 Dialogue record

Required concepts:

| Field | Type / meaning |
|---|---|
| `fixture_schema_version` | Contract version |
| `dialogue_id` | Stable fixture ID |
| `dialogue_version` | Revision identifier |
| `title` | Human-readable title |
| `learner_level` | Intended level; pilot target is beginner/N5-compatible |
| `setting` | Place, time, situation |
| `participants` | Participant IDs, roles, relationship, register notes |
| `initial_context` | Facts known before Turn 1 |
| `dialogue_objective` | What the exchange should accomplish |
| `turn_order` | Ordered turn IDs |
| `turns` | Turn records |
| `context_snapshots` | Versioned snapshots or deterministic snapshot references for each turn boundary |
| `participant_knowledge_records` | Participant-specific communication/knowledge records with evidence |
| `provenance` | Human-authored/curated source and review history |
| `release_status` | Draft, reviewed, approved, or rejected for this experiment |

### 4.2 Turn record

Required concepts:

| Field | Type / meaning |
|---|---|
| `turn_id`, `sequence_index` | Stable identity and order |
| `speaker_id`, `addressee_id` | Who speaks to whom |
| `communicative_intent` | What the speaker needs to communicate |
| `expected_response_function` | Invite, accept, ask, answer, decline, propose, confirm, etc. |
| `context_before_turn` | Human-readable summary of the state before construction; not a canonical snapshot |
| `context_before_snapshot_id`, `context_before_snapshot_revision` | Explicit versioned snapshot reference required by MC-2A |
| `reply_to_turn_ids`, `depends_on_turn_ids` | Explicit conversational dependencies |
| `state_updates` | Facts/proposals/decisions this turn may establish; every status transition carries actor/scope/evidence metadata |
| `construction_blueprint` | Character inventory, punctuation, and grouping guidance |
| `accepted_patterns` | Reviewed patterns for this exact intent/context |
| `alternative_patterns` | Reviewed alternatives, if any |
| `decoy_specification` | Context-scoped distractors and rationale |
| `evaluation_evidence` | Separate four-dimension evidence and continuity observations |
| `review_status` | Status of this turn's content/evidence |
| `provenance` | Origin and reviewer information |

Each `state_updates` item must keep the Context Item identity separate from its `status_evidence` record (the Context Status Event):

- `context_item_id` (a fixture may retain `fact_id` as a legacy/local alias);
- `status_evidence.status_event_id` and `status_evidence.context_item_id`;
- `status_evidence.event_type` (the communicative/update action, e.g. PROPOSAL_MADE or QUESTION_RAISED);
- `status_evidence.previous_status` / `status_evidence.new_status`, using MC-2A's Context Item status taxonomy;
- `status_evidence.actor_participant_ids`, `source_turn_id`, `source_pattern_id`, and `source_utterance_segment_id` when the source Pattern/Segment is explicit;
- `status_evidence.status_scope` (PARTICIPANT_SPECIFIC / COLLECTIVE / SYSTEM_VERIFIED);
- `status_evidence.recipient_participant_ids`, `delivery_status`, and evidence refs when communication occurs;
- a separate Participant Knowledge record for each evidenced recipient/relation; delivery alone must not create BELIEVED_BY;
- `status_evidence.policy_version` and `review_status`.

Event type is not a Context Item status. For example, INFORMATION_PROVIDED can create an ASSERTED item; QUESTION_RAISED maps to QUESTIONED. Delivery to an addressee can establish `communicated_to`, but does not by itself establish belief or collective acceptance. All draft-fixture status evidence remains NEEDS_REVIEW.

### 4.3 Context Snapshot record

Each snapshot/reference MUST identify:

- `context_snapshot_id` and `snapshot_revision`;
- `dialogue_id` and `dialogue_revision`;
- `before_turn_id` or the exact event-sequence boundary;
- active `context_item_states` containing `context_item_id`, current status, and latest status-event reference;
- accessible `participant_knowledge_refs` (an empty list is valid when none is established);
- `source_status_event_ids` and the policy version used to derive the snapshot;
- review and staleness status.

A snapshot must be reproducible from initial context + ordered events + policy version. A prose `context_before_turn` field is explanatory only and cannot replace the snapshot identity/revision.

### 4.4 Pattern record

Each construction pattern MUST include:

- stable `pattern_id`;
- assembled Japanese utterance;
- ordered `utterance_segments` with stable `segment_id`, `sequence_index`, exact `text`, communicative function, and independent review status;
- concatenating Segment text in sequence MUST reconstruct the assembled utterance exactly; no Segment may be silently dropped, duplicated, or reordered;
- intended communicative function;
- required character multiset (not merely a set; duplicate graphemes matter);
- punctuation requirements and positions;
- pattern-specific grouping hints (optional);
- context assumptions;
- four independent dimension statuses/evidence;
- dialogue continuity expectations;
- reviewer/status/provenance.

A Turn may contain one or multiple Utterance Segments. Segment boundaries are explicit fixture data, not inferred from punctuation at runtime. Candidate segment boundaries remain `NEEDS_REVIEW` until a human reviewer approves them. A candidate Pattern with multiple Segments remains one Turn unless the fixture explicitly defines separate Turns.

The accepted-pattern list is evidence, not an exhaustive grammar of Japanese. A match can identify a reviewed example; a non-match must not imply wrongness.

### 4.5 Character inventory record

Each supplied instance MUST include:

- `character_instance_id` (unique within session + fixture revision scope; not a global canonical ID);
- `instance_scope` or an equivalent scope descriptor;
- `grapheme`;
- `source_item_id`;
- `source_role` (Required / Alternative / Decoy);
- `applicable_pattern_ids` or an explicit scope;
- `origin_ref`;
- `review_status`.

The inventory MUST preserve multiplicity. If an utterance contains two instances of the same grapheme, it needs two distinct instances. Export/import must preserve scoped source IDs and mapping under MC-2B; equal graphemes must never be deduplicated.

### 4.6 Session state record

The transient experiment session MUST keep separate:

- `dialogue_history`: learner-confirmed utterance submissions and their revisions; learner confirmation is not linguistic approval;
- `dialogue_state`: established facts/decisions and their provenance, updated only under reviewed fixture policy;
- `active_turn_id`;
- `turn_construction_state`: current character placements, groups, punctuation, and draft text;
- `evaluation_state`;
- `stale_turn_ids`: downstream turns affected by an earlier revision.

No durable player history is required in this milestone.

A learner-confirmed submission is a history event only. Context Item statuses such as ACCEPTED/CONFIRMED require separate status evidence and must not be inferred from learner confirmation.

## 5. Curated pilot dialogue specifications

The pilot uses three human-authored draft fixtures. They are deliberately small and are intended to test different kinds of sequential dependency. Their Japanese content is a draft for review, not a claim that every possible alternative has been enumerated.

### MC-D01 — Plan / Invitation

**Setting:** Two friends discuss a plan for tomorrow.  
**Objective:** Invite, accept and ask for a time, then confirm a time.  
**Turns:** 3  
**Context dependency:** Turn 2 responds to the invitation in Turn 1; Turn 3 answers the time question in Turn 2.

| Turn | Speaker | Draft utterance | Intent / function | Depends on |
|---|---|---|---|---|
| D01-T01 | A | 明日、図書館へ行きませんか。 | Invite B to go to the library tomorrow | Initial context |
| D01-T02 | B | はい、行きたいです。何時に行きますか。 | Accept the invitation and ask the time | D01-T01 |
| D01-T03 | A | 午前十時に行きましょう。 | Propose/confirm 10 a.m. | D01-T02 |

State progression:
- Initial: A and B are friends; no plan is agreed.
- After T01: a proposal exists (tomorrow, library).
- After T02: B accepts; the time remains unresolved.
- After T03: 10 a.m. is proposed as the agreed meeting time, subject to the fixture's confirmation policy.

Review focus:
- Whether T02 is a natural acceptance plus follow-up question.
- Whether T03 is a suitable response to the time question.
- Whether a valid alternative invitation or time expression can be represented without making the listed draft the only possible answer.

### MC-D02 — Asking for Directions

**Setting:** B is near a station; A asks for directions.  
**Objective:** Ask where the station is, provide a simple direction, and acknowledge the help.  
**Turns:** 3  
**Context dependency:** T02 answers the location question; T03 is an acknowledgement after receiving directions.

| Turn | Speaker | Draft utterance | Intent / function | Depends on |
|---|---|---|---|---|
| D02-T01 | A | すみません、駅はどこですか。 | Ask where the station is | Initial context |
| D02-T02 | B | この道をまっすぐ行ってください。 | Give a simple direction | D02-T01 |
| D02-T03 | A | ありがとうございます。 | Thank B for the directions | D02-T02 |

State progression:
- Initial: A needs to find the station; B can provide directions.
- After T01: the location question is unresolved.
- After T02: a direction has been provided; the question is answered at the level defined by this simple fixture.
- After T03: the help is acknowledged; the exchange can close.

Review focus:
- Whether the direction is sufficiently interpretable in the specified setting.
- Whether T03 is contextually appropriate and not incorrectly rejected for being short.
- Whether the experiment distinguishes grammaticality from contextual relevance.

### MC-D03 — Context Revision / Alternative Plan

**Setting:** Two friends are arranging a football activity.  
**Objective:** Invite, decline the proposed day while offering an alternative, then accept the revised day.  
**Turns:** 3  
**Context dependency:** T02 changes the proposed day; T03 must reflect the changed proposal, not repeat the original one.

| Turn | Speaker | Draft utterance | Intent / function | Depends on |
|---|---|---|---|---|
| D03-T01 | A | 土曜日に公園でサッカーをしませんか。 | Invite B to play soccer at the park on Saturday | Initial context |
| D03-T02 | B | すみません、土曜日はちょっと…。日曜日なら大丈夫です。 | Politely decline Saturday and offer Sunday instead | D03-T01 |
| D03-T03 | A | では、日曜日にしましょう。 | Accept the alternative day | D03-T02 |

State progression:
- Initial: no day has been agreed.
- After T01: Saturday is proposed for soccer at the park.
- After T02: Saturday is not suitable for B; Sunday is offered as an alternative.
- After T03: Sunday is accepted as the revised day.

Review focus:
- The ellipsis and hesitation in T02 are intentional conversational content and require punctuation handling.
- T02 must be evaluated as a response to T01, not as an isolated sentence.
- T03 must be evaluated against the revised Sunday proposal. A response that merely confirms Saturday would conflict with the updated context.
- Reviewers should consider whether the utterance is suitable for the intended beginner level; do not silently simplify the content and erase the context-revision test.

## 6. Required test matrix

| Test ID | Setup / action | Expected result | Evidence to capture |
|---|---|---|---|
| MC-01 | Arrange one utterance character by character | Exact instance order and graphemes are preserved | Instance IDs before/after |
| MC-02 | Build a word/phrase group in Word-first | Grouping changes presentation, not token identity/count | Group membership + inventory |
| MC-03 | Build the same utterance in Sentence-first | No word grouping is required | Ordered instance IDs |
| MC-04 | Construct the same pattern in both modes | Shared normalized output is equivalent | Normalized output comparison |
| MC-05 | Place `、` and `。` | Punctuation remains independently represented and correctly positioned | Punctuation IDs/positions |
| MC-06 | Include duplicate graphemes | Duplicate visible characters remain independently selectable | Distinct IDs for equal graphemes |
| MC-07 | Mix Required/Alternative/Decoy sources | Role scope is retained; Decoy is not globally labelled ungrammatical | Source role + scope |
| MC-08 | Complete three turns | All confirmed turns remain visible in correct order | Dialogue History snapshot |
| MC-09 | Advance from D01-T01 to T02 | T02 sees the invitation and can accept/ask time | Context-before snapshot |
| MC-10 | Advance D02-T01 to T02 to T03 | Question, answer, acknowledgement relation is preserved | Reply/dependency graph |
| MC-11 | Run D03 through all turns | T03 reflects Sunday, not stale Saturday | Dialogue State snapshots |
| MC-12 | Use an alternative construction | Reviewed alternative is recognized as evidence for that turn | Pattern ID + review record |
| MC-13 | Submit an incomplete turn | Draft remains editable; no wrong verdict | Construction state + statuses |
| MC-14 | Submit a non-matching construction | Unknown dimensions remain Unverified pending review | Evaluation output |
| MC-15 | Revise a prior turn after later turns exist | Dependent later turns become stale/reconfirmation-required | Stale dependency list |
| MC-16 | Switch composition mode mid-draft | Character instances are retained; ambiguous grouping is explicit | Before/after state |
| MC-17 | Restart the transient experiment session | No accidental duplicate/loss within the defined restart behavior | Session reset snapshot |
| MC-18 | Compare a grammatical but contextually conflicting response | Grammar evidence can differ from Context evidence | Four dimension statuses |

## 7. Evaluation output contract

For every submitted turn, return an evaluation record with separate dimensions:

| Dimension | Status | Evidence |
|---|---|---|
| Grammar | Good / Acceptable / Needs improvement / Unverified | Specific structural/linguistic evidence |
| Naturalness | Good / Acceptable / Needs improvement / Unverified | Register, phrasing, and conversational evidence |
| Context | Good / Acceptable / Needs improvement / Unverified | Relation to prior turns and current state |
| Meaning | Good / Acceptable / Needs improvement / Unverified | Whether intended information/function is conveyed |

Also return dialogue continuity observations as a separate record. Do not derive one dimension automatically from another. For example, a grammatically acceptable sentence can still be contextually inconsistent.

The experiment MUST NOT produce a single overall correct/incorrect flag as the sole result. A UI may show a concise summary later, but the underlying evidence remains separate.

## 8. Acceptance criteria for ECP-MC-1

ECP-MC-1 can be marked complete only when:

- [ ] Dialogue and turn-level data concepts are defined separately from Scenario v1.
- [ ] All three pilot dialogue drafts have 3 sequential turns and explicit dependencies.
- [ ] At least one fixture tests an answer-follow-up chain (D01/D02).
- [ ] At least one fixture tests context revision (D03).
- [ ] Word-first and Sentence-first share one normalized output contract.
- [ ] Character Token identity is instance-based and grapheme-aware.
- [ ] Punctuation remains separately represented.
- [ ] Required/Alternative/Decoy roles are scoped to fixture/pattern.
- [ ] Four evaluation dimensions and continuity observations remain separate.
- [ ] Unverified and incomplete states are not treated as wrong.
- [ ] Prior-turn revision has an explicit downstream invalidation/reconfirmation rule.
- [ ] Test cases cover both within-utterance construction and across-turn sequencing.
- [ ] Every candidate Pattern has explicit ordered Segment boundaries; concatenated Segment text reconstructs the exact utterance.
- [ ] Context Status Events in multi-segment Turns cite the supporting Pattern and Segment (MC-51/MC-52).
- [ ] Fixture Japanese has passed human linguistic/context review before it is used as an approval benchmark.
- [ ] No protected production files or existing architecture contracts have been modified.

## 9. Review gates before implementation

The following require explicit review before ECP-MC-3 (isolated experimental implementation). MC-2A/B/C/D record conservative technical defaults to make the design testable; those defaults remain proposals until reviewed:

1. Confirm the Turn-as-communicative-contribution rule and review the explicit Segment boundaries for multi-segment Turns (especially D01-T02 and D03-T02); a multi-segment contribution remains one Turn unless the fixture explicitly defines separate Turns.
2. Human-review all 13 candidate Patterns and 15 Segment boundaries, including Japanese wording, register, punctuation, learner level, and Context Status Event attribution, across D01–D03.
3. Decide whether the first pilot needs fully enumerated Character Token source inventories now, or whether those should be generated from reviewed pattern blueprints in ECP-MC-2.
4. Confirm the policy for revising a learner-confirmed earlier turn: invalidate all downstream turns or only those whose declared dependencies intersect changed state. Distinguish learner submission confirmation from Context Item ACCEPTED/CONFIRMED status.
5. Decide the minimal persistence boundary for a manual test session (in-memory only is the default).
6. Confirm whether mode switching is tested within the same unfinished turn or only by replaying the same fixture in separate runs.

Until these gates are resolved, the fixture content is draft evidence, not player-facing content and not approved Accepted Answers. Explicit approval must cover MC-2A participant knowledge/bridge semantics, MC-2B scoped identity mappings, MC-2C context-aware evidence lineage, and MC-2D learner-confirmation/state semantics.

## 10. Relationship to adjacent work

- ECP-MC-1 defines the experiment's data/test contract; ECP-1 source/license research remains separate.
- No corpus importer or candidate store is created here.
- No automatic Corpus-to-Character-Token conversion is introduced.
- The fixture blueprint is the only planned initial source for experiment character instances.
- Scenario v1 remains unchanged.
- CTF World and pickup semantics remain unchanged.
- PR #30 remains independent; CT-5 remains a separate later workstream and is not started by this milestone.

---

**Status summary:** ECP-MC-1 contract and pilot dialogue drafts are documented for review. They are not yet linguistically approved fixtures, production schemas, or implementation authorization.


## 11. ECP-MC-2 Technical Contract Extensions

**Cross-contract review record:** [Multi-Sentence Composition Cross-Contract Consistency Review](multi-sentence-composition-contract-review.md). This report records consistency findings and corrections; it does not replace explicit review/approval.

**Open review gates:** [ECP-MC Review Gate Decision Register](multi-sentence-composition-review-gate-register.md).

ECP-MC-1 retains MC-01–MC-18 for character construction and multi-turn dialogue behavior. The following companion contracts define the next test groups:

| Contract | Scope | Test IDs |
|---|---|---|
| [ECP-MC-2A — Context and Continuity](multi-sentence-context-continuity-contract.md) | Context items, participant knowledge, dependency, staleness, Dialogue Thread and Context Bridge | MC-19–MC-25 |
| [ECP-MC-2B — Engine Interoperability](engine-interoperability-contract.md) | Adapter negotiation, connection lifecycle, canonical exchange, import/export and loss handling | MC-29–MC-34 |
| [ECP-MC-2C — Dialogue-to-Article Transformation](dialogue-to-article-transformation-contract.md) | Evidence/Claim traceability, article synthesis, contradiction, inference and derived revisions | MC-26–MC-28, MC-35–MC-40 |
| [ECP-MC-2D — Composition Core and Workspace](composition-core-workspace-contract.md) | Token instance lifecycle, workspace locations, mode switching, turn state and shared output | MC-41–MC-50 |
| Cross-contract Segment Provenance | Multi-segment Turn reconstruction and Status Event source attribution | MC-51–MC-52 |

The numbering is intentionally grouped by behavior, not by implementation order. MC-2C may use MC-2B exchange behavior for its portability tests, but neither contract authorizes runtime implementation. The original MC-01–MC-18 remain the base construction/dialogue tests and are not replaced.

### Cross-contract Segment Provenance tests

| Test ID | Setup / action | Expected result | Evidence to capture |
|---|---|---|---|
| MC-51 | Load a Pattern with multiple Utterance Segments (including D01-T02 and D03-T02) | Ordered Segment text reconstructs the exact utterance; one Turn identity is retained; Segment IDs/functions remain stable | Pattern ID, ordered Segment IDs/text, reconstructed utterance, Turn ID |
| MC-52 | Apply Context Status Events to a multi-segment Turn | Each event references the exact source Segment and Pattern; acceptance/question/decline/alternative events do not all collapse to Turn-level provenance | Status Event ID, source Pattern ID, source Segment ID, Context Item ID |

MC-51/52 are cross-contract tests. They do not add a new implementation dependency and do not approve any Segment boundary or Japanese candidate.


## AI-Only Research Review Clarification — 2026-12-02

The Project Owner authorized AI-only review for isolated research when no human language reviewer is available. See ai-only-research-review-policy.md.

A Turn/Pattern/Segment may carry AI_REVIEWED_RESEARCH_ONLY metadata while its original review_status remains NEEDS_REVIEW and its four evaluation dimensions remain Unverified. This is intentional: AI research status is not linguistic approval.

The Pilot Blueprint may be used for structural research and test planning only. Candidate Patterns remain non-exhaustive; unknown or unapproved answers are not Wrong by default. No AI-reviewed fixture is automatically an Accepted Answer, benchmark gold item or player-facing content.

This clarification does not approve the MC-1 test contract or authorize implementation.
