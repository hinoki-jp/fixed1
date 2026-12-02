# Multi-Sentence Composition Experiment — Planning Specification

**Project:** Japanese Example Corpus Pipeline (ECP)  
**Workstream:** ECP-MC — Multi-Sentence Composition Experiment  
**Status:** Planning specification / design baseline; implementation not yet authorized  
**Priority:** Critical — closes the current inability to test sequential multi-sentence construction  
**Date:** 2026-12-02  
**Repository branch:** `study/japanese-example-corpus-pipeline`

---

## 1. Executive decision

The ECP must not stop at collecting sentences and authoring dialogue records. It must also prepare a separate experimental environment in which a learner can physically construct **multiple Japanese sentences in sequence**, with each completed sentence remaining visible and influencing the context for the next turn.

The present single-sentence tile experience cannot validate this capability. A list of dialogue strings is also insufficient: it does not prove that the player can construct each utterance, preserve prior turns, or respond to a changing conversational context.

This workstream therefore plans a **Multi-Sentence Composition Experiment** with an isolated Composition Workspace. It is a research/test environment, not a replacement for the existing Streamlit Gameplay Test Lab, not a change to Character Token Foundation (CTF), and not a production game feature at this stage.

### Primary outcome

A player can construct a short multi-turn Japanese dialogue, one utterance at a time, using visible-character Character Tokens, and can see the dialogue develop as prior turns become context for subsequent turns.

### Required distinction

There are two separate dimensions:

1. **Within-utterance construction:** how the player assembles the characters/words of one sentence.
2. **Across-turn sequencing:** how the player constructs and retains multiple sentences in a coherent dialogue.

The experiment must test both. It must not mistake the ability to assemble one long sentence for the ability to sustain a multi-turn exchange.

---

## 2. Current gap and repository findings

The current repository has a sentence-level game architecture and a Scenario v1 data shape, but neither is sufficient for this experiment without a separate experimental contract.

### 2.1 Current sentence-level architecture

The existing game architecture proposal describes a single challenge flow: Sentence Generator returns one SentenceData record; Game Tile Builder creates tiles from chunks; the player orders tile IDs; Answer Evaluator checks one sentence's exact sequence.

That design is useful for the existing prototype but cannot by itself test dialogue continuity across several utterances.

### 2.2 Current Scenario v1 shape

The inspected `data/game_scenarios/n5_scenarios.json` records contain:

- scenario identity and context;
- a dialogue list with speaker and text;
- one scenario-level communicative intent;
- vocabulary and particle slots;
- Challenge and Guided blueprints;
- accepted and unverified answers;
- four evaluation dimensions;
- progressive-construction and punctuation rules.

The current `scenario_model.py` / validator expects this fixed structure. Dialogue lines do not currently carry their own turn IDs, addressee, per-turn intent, reply links, per-turn construction blueprint, or per-turn accepted-answer set. The current scenario-level intent and answer blueprint cannot safely be assumed to describe every dialogue line.

**Conclusion:** Do not stretch Scenario v1 or edit its validator to fit this experiment. The experiment requires a separate research fixture/contract. Any later adapter into the game must be designed and reviewed separately.

### 2.3 Explicit non-goals

- Do not edit `app.py`.
- Do not edit `gameplay_test_app.py`, `prototype_app.py`, or the current Streamlit Gameplay Test Lab UI.
- Do not modify Scenario v1 JSON, its model, or validator.
- Do not modify SentenceData v2, Sentence Engine, Dictionary Engine, or existing AnswerEvaluator.
- Do not alter CTF World, pickup rules, collision, Token lifecycle, or CT-5.
- Do not depend on `jitendex.db`.
- Do not ingest external corpus data before the applicable source/license gate.
- Do not treat a corpus sentence or an unreviewed answer as a universal correct answer.
- Do not add persistence, player accounts, multiplayer, external AI evaluation, or production scoring.

---

## 3. User experience to be tested

The experiment should show a small dialogue situation and a workspace in which the learner constructs each turn. The interface should make the relationship between the dialogue history and the current turn explicit.

### 3.1 Dialogue sequence

1. Show the scenario context, participants, relationship, setting, and the communicative goal for the current turn.
2. Show prior completed turns in a persistent Dialogue History panel.
3. Provide the current turn's Character Token source pool and punctuation elements.
4. Let the player construct the current utterance.
5. Let the player inspect, revise, and then confirm/submit the utterance.
6. Preserve the submitted utterance as a turn in the dialogue history.
7. Advance to the next turn, whose prompt/context can refer to what was just said.
8. Repeat until the dialogue reaches its defined end or the player chooses to inspect/revise an earlier turn (if that is included in the approved test scope).

A turn should not silently disappear when the next turn begins. The history is part of the experiment, not merely a final transcript.

### 3.2 Pilot length

For the first playable experiment, use:

- 2–3 curated pilot scenarios;
- 3–5 turns per scenario;
- at least two speakers where the scenario requires interaction;
- at least one turn whose best response depends on information established in an earlier turn;
- at least one scenario that supports a legitimate alternative construction.

The earlier ECP target of 20 scenarios and 5–8 turns remains a later corpus target. It is not a prerequisite for proving the first multi-turn construction loop.

---

## 4. Two composition modes

The modes represent two ways to assemble the same utterance. They must use the same underlying character source inventory and produce the same normalized Japanese utterance contract.

### 4.1 Word-first

The player first groups visible-character Character Tokens into words or meaningful word units, then arranges those units into a sentence.

Conceptual sequence:

```
Character Tokens
   -> Word / Phrase Groups
      -> Sentence Arrangement
         -> Punctuation Placement
            -> Utterance Output
```

Purpose:

- test whether the learner can recognize and construct word units;
- test word ordering at sentence level;
- allow the player to regroup or ungroup characters without losing them;
- expose the distinction between character composition and sentence ordering.

The experiment must not hard-code every Japanese word boundary as if it were universally unambiguous. The test blueprint may define expected learning groupings for a specific exercise, but the underlying character stream and final utterance remain authoritative.

### 4.2 Sentence-first

The player arranges Character Tokens directly in sentence order without first being required to create word groups.

Conceptual sequence:

```
Character Tokens
   -> Sentence Character Sequence
      -> Punctuation Placement
         -> Utterance Output
```

Purpose:

- test direct character-level composition;
- compare sentence construction without an intermediate word-grouping step;
- let learners discover or revise word boundaries without forcing a fixed segmentation.

### 4.3 Shared output contract

Both modes must produce the same output fields at the point of evaluation:

- scenario_id;
- dialogue_id;
- turn_id;
- speaker_id / addressee_id;
- selected construction mode;
- ordered character-instance IDs;
- ordered visible grapheme values;
- punctuation elements and positions;
- assembled Japanese utterance;
- construction completeness;
- source/provenance references for supplied characters;
- revision history for the current turn.

Mode-specific presentation must not create mode-specific truth. The same utterance submitted from either mode must be evaluated against the same turn-level intent, evidence, and review policy.

---

## 5. Character Token model and text handling

### 5.1 Character Token meaning

For this experiment, one Character Token represents one **visible Japanese text unit**, defined at the Unicode extended grapheme-cluster level rather than raw bytes or an unqualified code point.

This avoids splitting a displayed character into separate combining marks. It also keeps the model suitable for kanji, kana, small kana, prolonged sound marks, and combining dakuten/handakuten.

The precise segmentation library/algorithm is an implementation decision to be validated during technical design. Do not silently assume Python string indexing by code point is equivalent to visible-character segmentation.

### 5.2 Token identity

Every Character Token instance must have a unique instance ID even when multiple tokens display the same grapheme. For example, two visible `の` tokens must remain distinguishable in the workspace.

Conceptual fields:

- character_instance_id;
- grapheme;
- source_blueprint_id;
- source_role;
- source_item_id;
- origin/provenance reference;
- current location/state in the workspace;
- optional grouping/word membership.

Displayed text is not identity. Never use the grapheme string alone as the key for selection, movement, removal, or evaluation.

### 5.3 Source roles

The source pool must distinguish:

- **Required:** needed by at least one intended construction or information requirement.
- **Alternative:** can participate in one or more reviewed alternative constructions.
- **Decoy:** intentionally included for a test purpose but not supported as a valid construction in the current target context.

A Decoy is not automatically a grammatical error in every context. It is only unsuitable for the specific fixture/turn under test. Its status and rationale must be recorded.

Required/Alternative/Decoy are content-design labels, not linguistic evaluation statuses.

### 5.4 Punctuation

Punctuation must be represented separately from ordinary character content.

At minimum, the pilot should test Japanese comma `、` and full stop `。` as separately selectable/positionable elements. The plan must specify whether a punctuation item is required, optional, or alternative for each accepted construction.

Punctuation must not be silently embedded into the preceding character token. The final renderer may display the assembled utterance naturally, but the internal construction representation must retain the punctuation element and its position.

### 5.5 Character sources and CTF boundary

A World Pickup Entity is not the same thing as a Character Token instance in the Composition Workspace.

For this experiment, Character Token instances may be created from an approved, static Test Blueprint/Curated Fixture. The experiment does not require a live pickup world or actual CTF collection mechanics. If a later experiment uses CTF pickups, an explicit adapter must translate collected source entities into workspace character instances; that is not part of this plan's initial scope.

This preserves the existing CTF distinction and prevents ECP from changing World or pickup semantics.

---

## 6. Multi-turn dialogue data contract

The experiment requires a research-only data contract separate from Scenario v1. This section defines required concepts, not a final JSON Schema.

### 6.1 Dialogue-level fields

- dialogue_id and version;
- title and scenario_id;
- setting and shared context;
- participants, roles, relationship, and register expectations;
- initial known facts;
- dialogue objective;
- ordered turn references;
- provenance/review/release status.

### 6.2 Turn-level fields

Each turn must define:

- turn_id and sequence_index;
- speaker_id and addressee_id;
- communicative_intent;
- information required, optional, and already established;
- context_before_turn;
- references to relevant prior turns (reply_to / depends_on);
- expected response function (e.g. answer, accept, clarify, propose, explain);
- character source blueprint;
- punctuation blueprint;
- accepted construction patterns;
- alternative patterns and their review evidence;
- common but contextually unsuitable patterns (where needed for testing);
- four-dimension evaluation evidence;
- turn completion criteria;
- review status and provenance.

### 6.3 Context progression

Context must be represented as a state that can be inspected and tested, not inferred only from the concatenated transcript.

For each turn, define:

- facts available before the turn;
- facts introduced by prior utterances;
- unresolved questions or proposals;
- speaker knowledge and addressee knowledge where relevant;
- the expected conversational relation to the preceding turn.

The plan must distinguish:
- **Transcript:** what has been said.
- **Dialogue state:** what information/commitments are now established.
- **Current turn intent:** what the player needs to communicate now.

These are related but not interchangeable.

### 6.4 Example of a three-turn test shape

The following is only a structural example, not approved Japanese content:

| Turn | Speaker | Function | Dependency |
|---|---|---|---|
| 1 | A | Propose a plan | Establishes proposed activity/time/place |
| 2 | B | Accept or negotiate | Must respond to Turn 1 |
| 3 | A or B | Confirm revised plan | Must reflect the decision in Turn 2 |

The actual utterances and alternatives must be curated and reviewed before being used as a linguistic test.

---

## 7. Construction state and progressive interaction

The workspace must preserve the learner's work across both construction levels and dialogue turns.

### 7.1 State layers

Separate at least these state layers:

1. **Dialogue Session State:** active dialogue, current turn, completed turns, dialogue state/context.
2. **Turn Construction State:** available characters, selected characters, word groups, punctuation, current assembled utterance.
3. **Evaluation State:** evidence and status for Grammar, Naturalness, Context, Meaning.
4. **Review State:** whether the fixture/answer evidence is draft, reviewed, approved, or unverified.

Do not collapse these into one boolean such as correct/incorrect.

### 7.2 Progressive construction

- An incomplete construction is incomplete, not automatically incorrect.
- A partially assembled turn remains editable.
- An unrecognized or unreviewed construction is Unverified, not Wrong.
- Submitting an incomplete turn must not erase the learner's work.
- If the player revises a prior turn, the experiment must define whether later turns become stale and need review/reconfirmation; do not silently rewrite downstream turns.
- Moving between Word-first and Sentence-first should preserve as much construction information as can be represented safely; if conversion is ambiguous, ask/mark the regrouping explicitly rather than silently discarding it.

### 7.3 Dialogue continuity

A turn can be individually grammatical but fail to respond to the dialogue state. Conversely, a fragment or elliptical answer can be contextually natural. Evaluation must therefore consider the turn in context, not only compare its final string to one canonical sentence.

---

## 8. Evaluation and evidence model

Keep the four established dimensions distinct:

- **Grammar**
- **Naturalness**
- **Context**
- **Meaning**

Each dimension needs its own status and evidence. Do not collapse them into a single score during this experiment.

### 8.1 Dialogue-level continuity checks

In addition to the four dimensions, the experiment needs explicit dialogue continuity observations, such as:

- response relation to prior turn;
- consistency with established time/place/person/facts;
- contradiction or repair of prior information;
- unresolved question handling;
- whether the turn advances or appropriately closes the exchange.

These observations should inform the Context and Meaning evidence where appropriate, but the experiment should preserve the raw dialogue-level observations separately so reviewers can see why a turn was considered contextually suitable or not.

### 8.2 Evidence policy

- Approved answers must be tied to a specific dialogue and turn.
- A construction can be valid in general Japanese but unsuitable for this specific scenario.
- A construction missing from the accepted set is not automatically wrong.
- Unknown constructions remain Unverified until reviewed.
- Alternative patterns must be explicit and reviewed, not guessed from token overlap.
- AI may assist discovery/review, but human approval is required for accepted linguistic evidence.

---

## 9. Pilot test design

### 9.1 Minimum pilot fixtures

Before building a full corpus, prepare 2–3 small, human-authored or rights-cleared fixtures:

1. **Plan / Invitation:** propose, accept or negotiate, confirm.
2. **Information Exchange:** ask, answer with relevant information, follow-up based on that answer.
3. **Context Revision:** initial proposal, changed information, revised response/confirmation.

Each should have 3–5 turns. Use only language content that has been reviewed for the intended learner level and scenario.

### 9.2 Required test cases

| Test ID | Test purpose | Expected observation |
|---|---|---|
| MC-01 | Build one sentence character by character | Character identity and order are preserved |
| MC-02 | Word-first composition | Character groups can form words and then sentence |
| MC-03 | Sentence-first composition | Same utterance can be composed without word grouping |
| MC-04 | Shared output contract | Both modes produce equivalent normalized utterance data |
| MC-05 | Punctuation separation | Punctuation remains independently selectable and correctly positioned |
| MC-06 | Duplicate grapheme instances | Identical visible characters remain independently addressable |
| MC-07 | Required/Alternative/Decoy sources | Roles remain distinct; decoys are not mistaken for universal errors |
| MC-08 | Three or more sequential turns | Completed sentences remain in history |
| MC-09 | Context dependency | Later turn prompt and evidence use facts established earlier |
| MC-10 | Alternative construction | More than one reviewed construction can satisfy the same intent |
| MC-11 | Particle/word change | A change can alter grammar, meaning, or context evidence without blanket rejection |
| MC-12 | Incomplete construction | Work remains editable and is not labelled wrong |
| MC-13 | Unrecognized construction | Status remains Unverified pending review |
| MC-14 | Prior-turn revision | Downstream dependency is surfaced rather than silently ignored |
| MC-15 | Restart / next turn behavior | No accidental loss or duplication within the transient experiment session |

### 9.3 First manual test script

A reviewer should be able to:

1. Open the isolated experiment entry point.
2. Select a pilot dialogue.
3. Read the setting, participant relationship, and initial context.
4. Construct Turn 1 in Word-first mode.
5. Inspect the assembled utterance and punctuation.
6. Complete/confirm Turn 1 and verify it appears in history.
7. Construct Turn 2 in Sentence-first mode, using the updated dialogue context.
8. Confirm Turn 2 and verify Turn 1 remains visible.
9. Construct Turn 3, including a reviewed alternative where available.
10. Inspect the final dialogue transcript, turn statuses, and four evaluation dimensions.
11. Revisit an incomplete/unverified construction and verify it was preserved without being called wrong.

The pilot is not successful if it only shows three pre-written sentences or lets the user click “next” without constructing them.

---

## 10. Architecture proposal — isolated experimental layers

This is a conceptual separation, not an approved file tree.

```
Curated / Rights-cleared Test Fixtures
             |
             v
Dialogue Fixture Loader
             |
             v
Dialogue State / Turn Sequencer
             |
             v
Turn Construction Blueprint
             |
             v
Character Source Adapter
             |
             v
Composition Workspace
    |                    |
    v                    v
Word-first           Sentence-first
    |                    |
    +---------+----------+
              |
              v
      Shared Utterance Output
              |
              v
     Turn Evaluation / Evidence
              |
              v
      Dialogue History + State
              |
              +----> next turn
```

### Responsibilities

- **Dialogue Fixture Loader:** loads only explicitly selected experiment fixtures.
- **Dialogue State / Turn Sequencer:** tracks current turn and prior established facts.
- **Turn Construction Blueprint:** declares character sources, alternatives, decoys, punctuation and turn goals.
- **Character Source Adapter:** creates unique Character Token instances from approved blueprint data; it does not create tokens from arbitrary raw corpus text.
- **Composition Workspace:** owns character instances, grouping, ordering, punctuation and revision state.
- **Word-first / Sentence-first presenters:** provide different assembly interactions while sharing the same output contract.
- **Turn Evaluation / Evidence:** reports dimension-specific status and evidence without changing the construction state.
- **Dialogue History + State:** retains confirmed turns and updates context for the next turn.

No ECP component may mutate CTF World state. No CTF component should need to know about dialogue intent or corpus provenance.

---

## 11. Separation from current app and CTF

### 11.1 Separate experimental surface

When implementation is later approved, the experiment must have a new isolated entry point or research surface. The exact filename and UI framework integration are not decided in this planning document.

The current Streamlit Gameplay Test Lab remains unchanged. The existing `app.py`, `prototype_app.py`, `gameplay_test_app.py`, and current game modules remain outside the change set unless separately authorized.

### 11.2 No premature CTF integration

The initial Composition Workspace can use a static, deterministic character source fixture. It does not need:

- autonomous Token movement;
- World pickup entities;
- collision or boundary logic;
- spawn/despawn lifecycle;
- CT-5;
- live game-world mechanics.

If later required, a dedicated adapter can connect the CTF collection output to the composition source inventory. That integration must preserve the distinction between a World Pickup Entity and a Character Token instance.

### 11.3 No corpus-to-token shortcut

External corpus records are not game blueprints. A source sentence must first pass license/provenance checks, then curation, dialogue/turn authoring, linguistic review, and blueprint generation. Only the resulting approved Test Blueprint can supply character instances to this experiment.

---

## 12. Work packages and gates

This workstream is named **ECP-MC** and runs beside ECP source research. It does not replace ECP-1 through ECP-8.

### ECP-MC-0 — Planning and requirements (current step)

- document the user-visible goal and current gap;
- distinguish within-sentence construction from across-turn sequencing;
- define Word-first and Sentence-first;
- define Character Token identity and Unicode segmentation requirements;
- define punctuation and Required/Alternative/Decoy roles;
- define dialogue state and turn dependencies;
- define evaluation and Unverified policy;
- define boundaries from current app and CTF.

**Deliverable:** this planning specification.

**Exit gate:** design review confirms all required behaviors and no protected component is in scope.

### ECP-MC-1 — Test Contract and Fixture Design

- write precise fixture format (research-only, not Scenario v1);
- author 2–3 pilot dialogues with 3–5 turns each;
- define each turn's context, intent, dependencies and completion criteria;
- define character inventory and punctuation blueprint;
- define at least one alternative construction per suitable scenario;
- define decoy rationale and reviewer evidence;
- define expected outputs and test cases.

**Deliverable:** versioned pilot fixture package and Test Contract.

**Exit gate:** every turn has enough context, provenance, construction data and review evidence to run a deterministic experiment.

### ECP-MC-2 — Technical contracts and architecture design

แบ่งเป็นสี่สัญญาที่แยกความรับผิดชอบและเชื่อมกันผ่าน canonical contracts:

- **ECP-MC-2A — Context and Continuity:** Transcript, Dialogue State, Participant Knowledge, Context Item, Snapshot/Delta, dependency/staleness และ Context Bridge
- **ECP-MC-2B — Engine Interoperability:** Adapter Manifest, capability negotiation, canonical IDs, connection lifecycle, exchange package, import/export, conflicts, migration และ loss reporting
- **ECP-MC-2C — Dialogue-to-Article Transformation:** Editorial Brief, Evidence/Claim graph, source traceability, contradiction/inference policy และ derived-content revisions
- **ECP-MC-2D — Composition Core and Workspace:** Character Token lifecycle, Unicode EGC, inventory invariants, Word-first/Sentence-first, mode switching, state transitions และ shared utterance output

เอกสารสัญญา:
- [MC-2A — Context and Continuity Contract](multi-sentence-context-continuity-contract.md)
- [MC-2B — Engine Interoperability and Exchange Contract](engine-interoperability-contract.md)
- [MC-2C — Dialogue-to-Article Transformation Contract](dialogue-to-article-transformation-contract.md)
- [MC-2D — Composition Core and Workspace Contract](composition-core-workspace-contract.md)

งานออกแบบเพิ่มเติมก่อน implementation:
- specify Character Token instance lifecycle in the workspace;
- specify grouping/ungrouping and ordering operations;
- specify turn state transitions and revision behavior;
- specify shared output contract and mode parity;
- specify Unicode grapheme segmentation test strategy;
- specify deterministic test strategy.

**Deliverable:** reviewed contracts for continuity, interoperability, article transformation and composition core/workspace, plus cross-contract consistency review, Segment-level provenance tests (MC-51/MC-52), pilot linguistic/context review, and explicit design approval.

**Consistency review record:** [Multi-Sentence Composition Cross-Contract Consistency Review](multi-sentence-composition-contract-review.md). Findings recorded there are documentation corrections, not automatic approval of the contracts or fixture.

**Open decision register:** [ECP-MC Review Gate Decision Register](multi-sentence-composition-review-gate-register.md). Proposed defaults and human-review requirements are tracked separately from implementation authorization.

**AI-assisted linguistic pre-review:** [Pilot Linguistic Pre-Review](multi-sentence-pilot-linguistic-pre-review.md). This is a review aid only; it does not pass the human-review gate or approve any pattern.

**Exit gate:** MC-2A/B/C/D contracts are internally consistent and reviewed; core composition can be tested without dependency on the current UI or CTF World. This gate does not itself authorize implementation.

### ECP-MC-3 — Isolated experimental implementation

Only after ECP-MC-1 and all ECP-MC-2 contracts/designs are reviewed and explicitly approved:

- implement the composition core;
- add an isolated experimental UI/entry point;
- load only pilot fixtures;
- keep all state transient for the first test;
- add automated tests for the contract.

**Deliverable:** isolated Multi-Sentence Composition Lab.

### ECP-MC-4 — Manual learning/gameplay validation

- test complete multi-turn construction;
- test multi-segment Turn reconstruction and Segment-level Context Status Event provenance (MC-51/MC-52);
- test both composition modes;
- observe learner confusion and correction behavior;
- verify context dependence and turn history;
- record failures separately from language uncertainty;
- do not treat unreviewed answers as wrong.

**Deliverable:** test report and prioritized adjustments.

### ECP-MC-5 — Corpus-backed expansion

Only after the experiment proves useful and ECP source/license gates are satisfied:

- replace or supplement human-authored fixtures with approved source-backed material;
- preserve provenance at sentence and turn level;
- expand scenario variety based on observed coverage gaps;
- prepare a later integration proposal.

**Deliverable:** reviewed, rights-cleared expanded dialogue fixtures.

---

## 13. Acceptance criteria for the first successful experiment

The first experiment is considered functionally successful only when all of the following are demonstrated:

1. A learner can construct each utterance from Character Tokens, not merely select a pre-written sentence.
2. The learner can build a word grouping and sentence from characters in Word-first mode.
3. The learner can build the same or an equivalent utterance directly in Sentence-first mode.
4. Both modes emit the same shared utterance contract.
5. Punctuation is separately represented and positioned.
6. Duplicate visible graphemes have distinct instance identities.
7. Required, Alternative and Decoy sources are visibly and structurally distinguishable.
8. At least three utterances can be constructed sequentially in one dialogue.
9. Completed prior turns remain visible and are available to the next turn's context.
10. At least one later turn requires or benefits from information established earlier.
11. At least one intent accepts multiple reviewed constructions.
12. Incomplete construction is preserved and is not labelled wrong.
13. Unrecognized construction is Unverified until reviewed.
14. Four evaluation dimensions remain distinct.
15. The current Streamlit Gameplay Test Lab, Sentence Engine, Scenario v1, CTF World and CT-5 remain unchanged.

Passing automated tests alone is insufficient; the manual multi-turn workflow must also be completed.

---

## 14. Risks and controls

| Risk | Why it matters | Control |
|---|---|---|
| Treating dialogue as a list of independent sentences | No real sequential-context test | Turn-level context and dependency state |
| Testing only prewritten dialogue | Does not test composition | Require character-level construction for every turn |
| Confusing word-first with multi-turn | They test different skills | Keep construction mode and dialogue sequencing as separate axes |
| Splitting Japanese graphemes incorrectly | Visible characters can be corrupted | Unicode grapheme-cluster segmentation and tests |
| Duplicate characters collide | Player cannot select correct instance | Unique instance IDs |
| Punctuation hidden in adjacent tile | Cannot test punctuation choices | Separate punctuation elements |
| Decoys treated as globally wrong | Context-sensitive alternatives are lost | Scope decoy status to fixture/turn and record rationale |
| Exact-match answer gate | Valid unseen answers rejected | Approved alternatives plus Unverified state |
| Previous turn revised without updating later turns | Dialogue context becomes inconsistent | Explicit dependency invalidation/reconfirmation |
| Corpus license unclear | Redistribution/product risk | Source/license gate before fixture release |
| Experimental work leaks into current app | Existing work destabilized | Separate branch, entry point, and file-change allowlist |
| ECP gets coupled to CTF | Research data changes world/game invariants | Static fixture adapter; no World mutation |

---

## 15. Decisions still requiring review before implementation

This plan intentionally does not silently settle every UI detail. The following must be decided in ECP-MC-1 or ECP-MC-2:

- whether the first test lets the player revise an already confirmed earlier turn, or only restart the dialogue;
- whether Word-first supports nested phrase groups or only flat word groups;
- whether all Character Tokens are visible from the start or are revealed in staged batches;
- how optional/alternative punctuation is displayed;
- whether a turn can be completed with a valid elliptical fragment where Japanese conversation permits it;
- how the interface visually distinguishes required, alternative and decoy sources without revealing the answer;
- the exact Unicode grapheme segmentation implementation;
- whether the first manual pilot uses Thai prompts, English glosses, or both;
- whether the first prototype is built in Streamlit as a separate entry point or another isolated surface. The current project uses Streamlit, but this is a planning decision, not permission to alter existing app pages.

These decisions must be resolved in the Test Contract before coding, except for decisions that can safely remain configurable in the fixture.

---

## 16. Relationship to ECP and CT-5 schedule

The workstreams remain independent:

| Workstream | Next action | Status |
|---|---|---|
| ECP Source Research | ECP-1 Source Registry and License Policy | Planned |
| ECP Multi-Sentence Composition | ECP-MC-0 planning recorded; ECP-MC-1 contract/fixtures drafted for review; ECP-MC-2A/B/C/D contracts drafted | Planning started |
| Current Gameplay Test Lab | Preserve current state; no edits from ECP | Protected |
| CTF / PR #30 | Manual visual verification remains its own gate | Separate |
| CT-5 | Continue after its existing prerequisite is satisfied | Not started by ECP |

ECP-MC is prioritized because the missing multi-sentence composition ability is a major testing gap. It does not cancel, replace, or silently reorder the existing CTF/CT-5 work.

---

## 17. Final planning principle

**The experiment must test the learner constructing a dialogue, not merely reading one.**

The learner must build each sentence from character-level pieces, preserve it as a turn, understand how it changes the dialogue state, and then construct the next sentence in response to that evolving context.

The central proof is not that the application can display several Japanese sentences. It is that the learner can create several connected utterances in sequence, through both Word-first and Sentence-first construction, while the system preserves the work and evaluates each turn with context-sensitive evidence.

**Current status:** Planning specification recorded. No implementation, UI modification, corpus import, CTF change, or CT-5 work has been performed under this workstream.


## 13. Review Gate Decision Update — 2026-12-02

The Project Owner explicitly approved the proposed defaults for RG-01 and RG-04–RG-09. The authoritative per-gate decisions, scope limits and approval provenance are recorded in the [Review Gate Decision Register](multi-sentence-composition-review-gate-register.md).

This approval closes only those product/architecture decisions. It does **not** close RG-02 Human linguistic/context review, RG-03 Character Token Blueprint review, MC-1/MC-2A/B/C/D design approval, or the ECP-1 source/license gate. ECP-MC-3 remains blocked until those remaining gates are completed and separately approved. No Runtime, Workspace UI, Importer/Exporter, or existing game integration is authorized by this decision.


## 14. AI Review and ECP-MC-3 Planning Update — 2026-12-02

The AI-assisted linguistic/context pre-review of the Pilot Fixture is complete. See [AI-Assisted Pilot Review](multi-sentence-pilot-ai-review-2026-12-02.md). It covers 13 Candidate Patterns, 15 Segments and 9 Turns, with external research references and non-destructive findings F-01–F-07.

The review identified two fixture blockers before Character Token Blueprint work:
- D01 currently proposes 10:00 but does not contain a response confirming the time; either revise the objective or add a confirmation Turn.
- D02 gives a direction to continue straight but does not yet establish that the station is actually along that road.

D03's Sunday availability is a contextually implied alternative and must not be represented as an explicit proposal without recording that pragmatic inference. Pattern register and internal learner-level criteria also need explicit treatment.

A draft [ECP-MC-3 Isolated Implementation Plan](ecp-mc-3-implementation-plan-draft.md) now records:
- separate milestones for Composition Core, Dialogue/Context, isolated UI, Interoperability and Article Transformation;
- a proposed source/test file allowlist;
- MC-01–MC-52 test grouping and acceptance gates;
- Unicode EGC implementation research requirements;
- protected files, data and integration boundaries.

**Status:** Research/pre-review and implementation planning for this pass are complete. RG-02 remains PENDING HUMAN REVIEW; RG-03 remains BLOCKED; MC-1 and MC-2A/B/C/D still require explicit design approval; ECP-1 source/license gate remains open. No code, UI, runtime, importer/exporter, article engine, corpus ingestion or game integration is authorized.


## 15. MC Contract Readiness Audit — 2026-12-02

The AI technical consistency review of MC-1 and MC-2A/B/C/D is recorded in [MC Contract Readiness Review](multi-sentence-contract-readiness-review-2026-12-02.md).

The audit verified that MC-01–MC-52 are all represented across the base and companion contracts, and found no new cross-contract contradiction requiring a documentation rewrite in this pass. It also records implementation risks for Context Snapshot determinism, scoped identity mapping, exchange rollback/loss reporting, Article claim uncertainty, Workspace location invariants and Unicode EGC conformance.

**This does not mark the contracts approved.** The MC-2A/B/C/D Acceptance Criteria remain unchecked pending Project Owner design review. RG-02 remains pending Human Review; RG-03 remains blocked; ECP-1 remains open. ECP-MC-3 is still not authorized.


## 16. Project Owner Authorization — AI-Only Research Review and Blueprint — 2026-12-02

The Project Owner authorized continuing without a human language reviewer under a separate `AI_REVIEWED_RESEARCH_ONLY` status. See [AI-Only Research Review Policy](ai-only-research-review-policy.md).

The Pilot now has:
- explicit AI review metadata for 9 Turns, 13 Candidate Patterns and 15 Segments;
- unchanged original Japanese utterances and provenance;
- all 36 evaluation dimension entries retained as `Unverified`;
- a non-destructive resolution record for F-01–F-07;
- an internal N5-compatible target rubric;
- a provisional Character Token Blueprint with 177 Character Token instances and 24 separate punctuation instances.

The Blueprint reconstructs all 13 Candidate Patterns and 15 Segments exactly. Duplicate graphemes remain distinct instances. Source roles remain unassigned. Unicode 18.0.0 is proposed as a target, but conformance tests and implementation-library selection are still pending.

**Superseding gate state:** RG-02 = `AI_REVIEWED_RESEARCH_ONLY`; RG-03 = research Blueprint draft ready, Project Owner approval pending. This is not Human Review, linguistic certification or player-facing approval.

**Still not authorized:** MC-1/MC-2A/B/C/D implementation, ECP-MC-3 code, Runtime, Workspace UI, Importer/Exporter, Article Engine, external corpus acquisition, game integration, merge or deployment.
