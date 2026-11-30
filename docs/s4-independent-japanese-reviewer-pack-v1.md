# Phase C2.2 S4 — Independent Japanese-Language Reviewer Pack v1

**Status:** Reviewer preparation document; no linguistic decisions recorded  
**Corpus:** `variation-pilot-v1.1` / dataset `variation-pilot-v1.1-s2.0`  
**Specification:** Variation Corpus Specification Pilot v1.1  
**Source fixture:** `data/variation_corpus/pilot_v1_1.json` on `phase-c2-2-variation-corpus-s2-data-fixture`  
**Preliminary ledger:** Separate document; do not consult its model-generated provisional labels during the independent first pass  
**Coverage:** 50 logical candidates; 100 mode instances (50 ATTACHED + 50 SEPARATE)  
**Purpose:** Obtain independent, provenance-backed Japanese-language judgments before any evidence approval or runtime work

---

## 1. Reviewer instructions and independence

This pack is designed for a qualified Japanese-language reviewer who did not author the corpus candidates or the preliminary model-assisted ledger.

**First-pass blinding:** Review the candidate surface, source context/intent identifiers, construction classification, and review focus in this pack. Do not use the preliminary ledger's P-G / P-U / P-NE labels or observations to determine your first-pass judgment. Record and date the first pass before consulting that ledger, if comparison is later needed.

The reviewer is asked to assess the Japanese language evidence—not to approve software behavior, alter corpus data, or assign player-facing grades. A reviewer may conclude that a candidate cannot responsibly be judged without a better-defined context. In that case, retain it as **UNVERIFIED** and state exactly what information is missing.

### Reviewer qualification and provenance record

Complete before reviewing:

| Field | Reviewer entry |
|---|---|
| Reviewer ID (may be a controlled pseudonym in shared artifacts) | |
| Name / organization (store privately if needed) | |
| Japanese-language qualification / proficiency basis | |
| Relevant experience (teaching, linguistics, editing, translation, corpus review, etc.) | |
| Relationship to corpus author / project | |
| Independence / conflict-of-interest declaration | |
| Review date(s), timezone | |
| Review method (independent first pass, references consulted, consultation/adjudication) | |
| Review artifact version | |
| Tools / dictionaries / grammars / corpora consulted | |
| Signature or approval reference | |

Do not invent reviewer identity or provenance. An empty provenance record means the review is not yet independently substantiated.

## 2. Scope and non-negotiable review rules

1. Review **Grammar, Naturalness, Context, and Meaning separately**. Do not collapse them into one correctness score.
2. Do not infer that a grammatical sentence is natural, contextually suitable, or semantically equivalent to the baseline.
3. Do not infer that a sentence is wrong merely because it differs from the baseline or because no accepted answer is currently recorded.
4. Support multiple valid Japanese constructions when the relevant context and intent permit them.
5. Distinguish a genuinely unacceptable construction from a marked, register-specific, discourse-dependent, or merely different construction.
6. A context prompt is not a complete context profile. Complete speaker, listener, setting, topic, prior knowledge/presupposition, register, target interpretation, and communicative intent before approving context-dependent evidence.
7. If the candidate's intended interpretation is ambiguous, record the plausible readings and what context would license each. Do not silently choose one.
8. Punctuation is not a fifth evaluation dimension. Explain only its effect on the four named dimensions.
9. Preserve all token occurrences, particle assignments, punctuation, segmentation, and surface text as supplied. Do not repair, normalize, deduplicate, or rewrite a candidate.
10. ATTACHED and SEPARATE are two tile representations of the same logical candidate. Make one linguistic judgment per variation ID, not two. Any difference between the two representations is a structural parity issue to report separately.
11. An explicitly INCOMPLETE construction is not an incorrect completed sentence. If its incomplete state is confirmed under the task's construction contract, recommend NOT_EVALUATED for all four language dimensions under the pilot rule.
12. A complete but malformed, unresolved, or unverified construction is not automatically INCOMPLETE. Where the representation prevents a reliable judgment, state the limitation and retain UNVERIFIED rather than guessing.

## 3. Dimension rubric

For each dimension, choose one proposed disposition and provide a dimension-specific rationale. These are review recommendations, not runtime decisions.

| Proposed disposition | Use when |
|---|---|
| **GOOD** | The candidate meets the stated standard for this dimension and the explicitly named scope; cite the linguistic basis |
| **ACCEPTABLE** | The candidate is usable in the scope but has a documented limitation, markedness, register difference, or preference difference that should not be treated as an error |
| **NEEDS_IMPROVEMENT** | A specific shortcoming is established for this dimension in the stated scope; identify the exact issue and provide corrective evidence |
| **UNVERIFIED** | Evidence, context, intended reading, or reviewer confidence is insufficient, ambiguous, disputed, or out of scope |
| **NOT_EVALUATED** | The dimension is not evaluated under the pilot rule, notably when the construction is confirmed INCOMPLETE |

### Dimension-specific questions

- **Grammar:** Are the morphology, syntax, particle functions, argument/adjunct relations, and clause structure licensed in the stated reading? Identify the exact grammatical construction; avoid universal rules unsupported by the case.
- **Naturalness:** Would a Japanese speaker conventionally use this form in the specified register, relationship, medium, and discourse? Is it neutral, marked, formal, casual, literary, colloquial, dislocated, or repair-like?
- **Context:** Does the form fit the actual speaker/listener roles, setting, discourse topic, presuppositions, information structure, and communicative intent? What antecedent, question, contrast set, or shared knowledge is required?
- **Meaning:** What proposition, semantic roles, temporal reference, polarity, modality, and speech act does the candidate convey? Does it preserve, narrow, broaden, or change the baseline meaning?

### Required rationale for non-default decisions

For every ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED, or NOT_EVALUATED proposal, record:
- the exact linguistic feature or missing information;
- why it affects this dimension (not merely another dimension);
- the reading and context to which the judgment applies;
- what evidence or context would change the decision.

For NEEDS_IMPROVEMENT, provide a corrected or contrasting example and explain why it is preferable in the named scope. Do not use NEEDS_IMPROVEMENT as a synonym for “not the baseline.”

## 4. Context and intent completion protocol

The IDs below come from the corpus/specification. Their status is reproduced as source metadata; a `scope_prompt_in_spec` or `not_yet_defined` profile is not evidence-ready.

### Context profiles

| Context ID | Source definition status | Speaker | Listener | Setting | Topic | Prior knowledge / presupposition | Register | Target interpretation |
|---|---|---|---|---|---|---|---|---|
| `CTX-SCHOOL-PLAN-01` | defined_in_spec | A student speaking about their own plan | A classmate familiar with the school and speaker | Ordinary face-to-face conversation before the relevant day | The speaker's plan for the following day | Listener knows which school; tomorrow's plan has not yet been stated | Neutral-polite conversational Japanese | Speaker will go to the contextually salient school tomorrow |
| `CTX-ADDITIVE-TIME-01` | scope_prompt_in_spec | — | — | — | A relevant other day/event | A prior/other day or event makes additive も interpretable | — | — |
| `CTX-ADDITIVE-AGENT-01` | scope_prompt_in_spec | — | — | — | A shared plan involving another person | A comparison set or another person who will also go is salient | — | — |
| `CTX-TOPIC-CONTRAST-01` | scope_prompt_in_spec | — | — | — | Topic/contrast involving alternatives | Contrasted time/place/topic and alternatives are recoverable | — | — |
| `CTX-FOCUS-IDENTIFY-01` | scope_prompt_in_spec | — | — | — | Identifying who will go | A question or discourse gap identifies who will go | — | — |
| `CTX-INVITATION-01` | scope_prompt_in_spec | — | — | — | Proposal/invitation to joint action | Addressee and participation are relevant | — | — |
| `CTX-ABILITY-01` | scope_prompt_in_spec | — | — | — | Ability, permission, or feasibility | Ability/possibility is at issue | — | — |
| `CTX-REQUEST-01` | scope_prompt_in_spec | — | — | — | Request, command, or continuation | Participant roles and intended reading are known | — | — |
| `CTX-PAST-REFERENCE-01` | scope_prompt_in_spec | — | — | — | Past-tense report or temporal contrast | Context reconciles or deliberately contrasts temporal reference | — | — |
| `CTX-REVIEW-REQUIRED` | not_yet_defined | — | — | — | — | — | — | — |

### Intent profiles

| Intent ID | Source definition status | Speech act / function | Discourse condition |
|---|---|---|---|
| `INTENT-INFORM-PLAN-01` | defined_in_spec | Inform listener of speaker's plan for tomorrow | Speaker reports own plan. |
| `INTENT-ADD-TIME-01` | scope_prompt_in_spec | Additive time reference | A relevant prior/other day or event is salient. |
| `INTENT-ADD-AGENT-01` | scope_prompt_in_spec | Additive agent/participant reference | Another person or comparison set is salient. |
| `INTENT-CONTRAST-01` | scope_prompt_in_spec | Topic or contrast | Relevant alternatives are recoverable from discourse. |
| `INTENT-IDENTIFY-AGENT-01` | scope_prompt_in_spec | Identify agent/participant | A question or discourse gap asks who will go. |
| `INTENT-INVITE-01` | scope_prompt_in_spec | Propose or invite joint action | Addressee participation is relevant. |
| `INTENT-ASSERT-ABILITY-01` | scope_prompt_in_spec | Assert ability, permission, or feasibility | Ability/possibility is at issue. |
| `INTENT-REQUEST-01` | scope_prompt_in_spec | Request, command, or continuation | Participant roles and intended reading are specified. |
| `INTENT-REPORT-PAST-01` | scope_prompt_in_spec | Report a past event | Past temporal reference is contextually licensed. |
| `INTENT-REVIEW-REQUIRED` | not_yet_defined | — | Reviewer must define speech act and discourse condition before evidence approval. |

For each case, complete or explicitly reject the referenced scope. If the candidate needs a different context or intent:
1. give it a case-specific profile ID or a clearly versioned profile reference;
2. define all context fields above;
3. define the speech act and discourse condition;
4. state the target interpretation and excluded interpretations;
5. explain why that context is necessary for the proposed dimension decisions.

Do not treat `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` as actual context definitions.

## 5. Candidate register — all 50 logical cases

The exact candidate strings, source construction classifications, context/intent IDs, review-focus notes, and particle-host notes below are transcribed from the S2 fixture. The `COMPLETE`, `INCOMPLETE`, and `COMPLETE_UNVERIFIED` labels are source classifications, not linguistic conclusions by this reviewer. The structural-validation field in S2 says `fixture_declared_not_runtime_validated`; do not mistake it for a runtime validation result.

### Word Order (6)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `WO-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; shared baseline control only | に → 学校 (explicit) |
| `WO-02` | 学校に明日行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `PURE_WORD_ORDER`; information structure and naturalness; punctuation/segmentation held constant | に → 学校 (explicit) |
| `WO-03` | 学校に行きます、明日。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; final time phrase plus punctuation/segmentation change; not pure word order evidence | に → 学校 (explicit) |
| `WO-04` | 明日行きます、学校に。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; marked order and punctuation/segmentation; review fragment/afterthought reading | に → 学校 (explicit) |
| `WO-05` | 行きます、明日、学校に。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; marked order and comma placement; do not infer acceptability from tile presence | に → 学校 (explicit) |
| `WO-06` | 学校に、明日、行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; lexical order plus comma placement; not pure word order evidence | に → 学校 (explicit) |

### Particle Mutation (8)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `PM-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; destination marking | に → 学校 (explicit) |
| `PM-02` | 明日、学校へ行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Destination `へ`; compare nuance and target scope with `に` | へ → 学校 (explicit) |
| `PM-03` | 明日、学校で行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `で` marks an action location; determine whether predicate/context is missing or intended | で → 学校 (explicit) |
| `PM-04` | 明日、学校を行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Do not equate `を` with destination `に`; review lexical/path construction | を → 学校 (explicit) |
| `PM-05` | 明日、学校は行きます。 | `COMPLETE` | `CTX-TOPIC-CONTRAST-01` / `INTENT-CONTRAST-01` | Topic/contrast reading; possible omitted material and context dependence | は → 学校 (explicit) |
| `PM-06` | 明日、学校が行きます。 | `COMPLETE` | `CTX-FOCUS-IDENTIFY-01` / `INTENT-IDENTIFY-AGENT-01` | Subject/agent interpretation changes; semantic role and intended meaning | が → 学校 (explicit) |
| `PM-07` | 明日、学校にも行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Additive meaning of `も`; presupposed/additional destination | に → 学校 (explicit); も → 学校 (explicit) |
| `PM-08` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | Representation-equivalence control; not a new linguistic alternative; same `BASE-CTRL-01` | に → 学校 (explicit) |

### Time Expression (6)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `TE-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; baseline time expression | に → 学校 (explicit) |
| `TE-02` | 明日に学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `明日` commonly occurs without `に`; scope review, no universal claim | に → 明日 (explicit); に → 学校 (explicit) |
| `TE-03` | 明日は学校に行きます。 | `COMPLETE` | `CTX-TOPIC-CONTRAST-01` / `INTENT-CONTRAST-01` | Topic/contrast function of `は`; use explicit contrast context if applicable | は → 明日 (explicit); に → 学校 (explicit) |
| `TE-04` | 明日も学校に行きます。 | `COMPLETE` | `CTX-ADDITIVE-TIME-01` / `INTENT-ADD-TIME-01` | Additive `も`; requires relevant prior event/set and distinct context scope | も → 明日 (explicit); に → 学校 (explicit) |
| `TE-05` | 明日には学校に行きます。 | `COMPLETE` | `CTX-TOPIC-CONTRAST-01` / `INTENT-CONTRAST-01` | Temporal/topic or contrastive nuance; context dependence | に → 明日 (explicit); は → 明日 (explicit); に → 学校 (explicit) |
| `TE-06` | 明日から学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Starting-point meaning; not automatically equivalent to one-time “tomorrow” reading | から → 明日 (explicit); に → 学校 (explicit) |

### Topic / Subject (6)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `TS-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; omitted-subject baseline | に → 学校 (explicit) |
| `TS-02` | 明日、私は学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Explicit topic; discourse appropriateness and register | は → 私 (explicit); に → 学校 (explicit) |
| `TS-03` | 明日、私が学校に行きます。 | `COMPLETE` | `CTX-FOCUS-IDENTIFY-01` / `INTENT-IDENTIFY-AGENT-01` | Focus/identification reading of `が`; context may require a question/discourse gap | が → 私 (explicit); に → 学校 (explicit) |
| `TS-04` | 私は明日、学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Topic placement and discourse flow | は → 私 (explicit); に → 学校 (explicit) |
| `TS-05` | 私が明日、学校に行きます。 | `COMPLETE` | `CTX-FOCUS-IDENTIFY-01` / `INTENT-IDENTIFY-AGENT-01` | Subject focus and contrast | が → 私 (explicit); に → 学校 (explicit) |
| `TS-06` | 明日、私も学校に行きます。 | `COMPLETE` | `CTX-ADDITIVE-AGENT-01` / `INTENT-ADD-AGENT-01` | Additive subject; requires salient comparison/set and distinct context scope | も → 私 (explicit); に → 学校 (explicit) |

### Verb Forms (9)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `VF-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; polite non-past baseline | に → 学校 (explicit) |
| `VF-02` | 明日、学校に行く。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Plain non-past; register and interlocutor | に → 学校 (explicit) |
| `VF-03` | 明日、学校に行きました。 | `COMPLETE` | `CTX-PAST-REFERENCE-01` / `INTENT-REPORT-PAST-01` | Past form with future-time phrase; review temporal interpretation/context | に → 学校 (explicit) |
| `VF-04` | 明日、学校に行った。 | `COMPLETE` | `CTX-PAST-REFERENCE-01` / `INTENT-REPORT-PAST-01` | Plain past form and temporal interpretation | に → 学校 (explicit) |
| `VF-05` | 明日、学校に行きません。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Polite negative; proposition changes | に → 学校 (explicit) |
| `VF-06` | 明日、学校に行かない。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Plain negative; proposition/register changes | に → 学校 (explicit) |
| `VF-07` | 明日、学校に行きましょう。 | `COMPLETE` | `CTX-INVITATION-01` / `INTENT-INVITE-01` | Invitation/proposal; distinct speech act and context | に → 学校 (explicit) |
| `VF-08` | 明日、学校に行けます。 | `COMPLETE` | `CTX-ABILITY-01` / `INTENT-ASSERT-ABILITY-01` | Ability/possibility meaning; context required | に → 学校 (explicit) |
| `VF-09` | 明日、学校に行って。 | `COMPLETE` | `CTX-REQUEST-01` / `INTENT-REQUEST-01` | Te-form fragment/request/continuation; discourse context required | に → 学校 (explicit) |

### Punctuation (7)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `PU-01` | 明日、学校に行きます。 | `COMPLETE` | `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | `SHARED_BASELINE_CONTROL`; baseline punctuation | に → 学校 (explicit) |
| `PU-02` | 明日学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `PURE_PUNCTUATION`; comma omission; Grammar is not automatically reduced | に → 学校 (explicit) |
| `PU-03` | 明日、学校に行きます | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `PURE_PUNCTUATION`; terminal punctuation omission; written convention vs language structure | に → 学校 (explicit) |
| `PU-04` | 明日、学校に行きます！ | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `PURE_PUNCTUATION`; exclamation and pragmatic force | に → 学校 (explicit) |
| `PU-05` | 明日、学校に行きます？ | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `PURE_PUNCTUATION`; question mark may change speech act/intonation | に → 学校 (explicit) |
| `PU-06` | 明日。学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; sentence segmentation changes; first segment may be fragmentary | に → 学校 (explicit) |
| `PU-07` | 行きます。明日に、 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | `COMBINED_VARIATION`; lexical order, segmentation, and punctuation change; not pure punctuation evidence | に → 明日 (explicit) |

### Incomplete / Malformed (8)

| ID | Candidate surface | Source construction classification | Context / Intent IDs | Corpus review focus | Particle-host note |
|---|---|---|---|---|---|
| `IM-01` | 明日、学校に | `INCOMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Missing predicate; do not grade as incorrect completed sentence | に → 学校 (explicit) |
| `IM-02` | 明日、行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Complete in some contexts; destination omitted relative to base; evaluate meaning/context separately | — |
| `IM-03` | 学校に行きます。 | `COMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Complete sentence; time omitted relative to base | に → 学校 (explicit) |
| `IM-04` | 明日、学校 | `INCOMPLETE` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Missing predicate and required relation for the intended construction; classify based on construction contract | — |
| `IM-05` | 明日、に学校行きます。 | `COMPLETE_UNVERIFIED` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Particle placement and missing/omitted relation; structural and linguistic review required | に → UNRESOLVED (unresolved) |
| `IM-06` | 明日、学校にに行きます。 | `COMPLETE_UNVERIFIED` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Duplicate particle; preserve both occurrences; do not guess or auto-correct | に → 学校 (explicit); に → 学校 (duplicate) |
| `IM-07` | 明日、学校に行きます、 | `COMPLETE_UNVERIFIED` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Trailing comma; distinguish complete clause from malformed written surface | に → 学校 (explicit) |
| `IM-08` | 学校行きます、明日に。 | `COMPLETE_UNVERIFIED` | `CTX-REVIEW-REQUIRED` / `INTENT-REVIEW-REQUIRED` | Possible colloquial particle omission plus marked time placement; register/context review | に → 明日 (explicit) |

## 6. Special handling and escalation items

These items are called out because the corpus/specification already identifies them as needing careful treatment. They are not suggested answers. Review them independently and record your own rationale.

- **PM-06 — 明日、学校が行きます。** Check the semantic role created by が. The corpus candidate marks 学校, not 私, as the subject. Do not silently rewrite it as 私が.
- **TE-02 — 明日に学校に行きます。** Assess the actual temporal reading and markedness. Do not apply an unsupported absolute rule that 明日 can never take に.
- **VF-03 / VF-04 — past predicate with 明日.** State whether ordinary deictic 明日 is intended or whether a shifted/past narrative viewpoint is required. If the latter is not supplied, keep the scope limitation explicit.
- **PU-06 — 明日。学校に行きます。** Assess the two written segments together. Consider whether the first segment is a fragment, an answer, an afterthought, or a separate discourse unit; do not infer context.
- **PU-07 — 行きます。明日に、.** The source declares `COMPLETE` although the final segment is a detached temporal phrase followed by a comma. The language reviewer should describe the linguistic/discourse reading, but must **not** change the source construction state. A separate technical owner must reconcile the declared state with the task's construction contract. The current C1 `GameSession.check_completion()` computes COMPLETE from required token/particle-slot presence; it does not certify grammaticality, punctuation completeness, or discourse completeness. Therefore neither the trailing comma nor the source label alone settles the technical classification. Keep this item open until the actual task requirements and runtime mapping are checked.
- **IM-05 — 明日、に学校行きます。** Particle host is explicitly unresolved in both modes. Do not infer a host from adjacency or repair it.
- **IM-06 — 明日、学校にに行きます。** Preserve both に occurrences. If proposing a negative judgment, state the exact dimension and cite a corrective linguistic basis; do not deduplicate.
- **IM-07 — 明日、学校に行きます、.** Distinguish the complete clause from the trailing-comma continuation / unfinished-turn interpretation. Do not equate a trailing comma automatically with a grammar defect.
- **IM-08 — 学校行きます、明日に。** State the register and discourse conditions under which particle omission or the detached final time phrase could be licensed. Do not assume neutral-polite standard prose if the source has not defined that scope.

### PU-07 technical reconciliation record (not a language judgment)

| Question | Technical owner response / reference |
|---|---|
| What exact task construction requirements apply to this candidate? | |
| Which required token and particle-slot elements are present/missing? | |
| Is `COMPLETE` merely construction-element completion, or is a separate submission/segmentation rule relevant? | |
| Does the current source classification match the contract? | |
| If not, what source-level correction or explicit exception is justified, and who approved it? | |
| Runtime / contract version and test evidence | |

No source-state edit is authorized by this reviewer pack.

## 7. Reviewer result matrix

Use the following codes in each dimension cell: `GOOD`, `ACCEPTABLE`, `NEEDS_IMPROVEMENT`, `UNVERIFIED`, or `NOT_EVALUATED`. The matrix is intentionally blank; do not copy model-generated preliminary dispositions into it.

| ID | Context/intent scope complete? | Grammar | Naturalness | Context | Meaning | Rationale record ID |
|---|---|---|---|---|---|---|
| `WO-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `WO-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `WO-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `WO-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `WO-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `WO-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-07` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PM-08` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TE-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `TS-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-07` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-08` | ____ | ____ | ____ | ____ | ____ | ____ |
| `VF-09` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `PU-07` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-01` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-02` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-03` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-04` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-05` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-06` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-07` | ____ | ____ | ____ | ____ | ____ | ____ |
| `IM-08` | ____ | ____ | ____ | ____ | ____ | ____ |

For each row, the reviewer must also create a rationale record with:
- variation ID and dataset version;
- exact surface text reviewed;
- final context ID / intent ID and their full definitions or immutable references;
- proposed status for each dimension;
- a separate reason for each dimension;
- example(s), counterexample(s), and linguistic explanation where relevant;
- evidence references (grammar/reference work, dictionary, corpus examples, or other reproducible sources);
- confidence and unresolved questions;
- reviewer ID, date, method, and artifact version.

A blank cell is not GOOD, not a pass, and not an implicit approval.

## 8. Evidence and provenance standard

The reviewer should cite reproducible support where a decision is non-obvious or potentially contested. Suitable references may include named reference grammars, dictionaries, published teaching references, or corpus examples with enough information to retrieve them. Record edition/version, entry/page/section or query, access date, and the exact proposition supported. Do not cite an entire resource without identifying the relevant support.

For corpus examples, record source, query, retrieval date, example context, and whether the example is independent of the candidate authoring process. Avoid using an isolated search hit as proof of universal acceptability.

If two qualified reviewers disagree:
- preserve both original judgments and rationales;
- record the point of disagreement and context assumptions;
- seek a documented adjudication by a qualified reviewer, or retain the affected dimension as UNVERIFIED;
- never erase the minority view or convert unresolved disagreement into NEEDS_IMPROVEMENT.

## 9. ATTACHED / SEPARATE parity protocol

The 50 cases each have one ATTACHED and one SEPARATE instance. This yields 100 structural instances but only 50 linguistic candidates.

For each variation ID:
- verify that both mode instances present the same surface string and intended logical candidate;
- issue one language judgment for the logical candidate;
- record any mode-specific structural discrepancy separately, with instance IDs and evidence;
- do not use tile mode as a feature in the language judgment;
- do not duplicate evidence IDs or count the same baseline sentence as independent positive evidence.

The six baseline rows `WO-01`, `PM-01`, `TE-01`, `TS-01`, `VF-01`, and `PU-01` refer to the one shared `BASE-CTRL-01` linguistic control. `PM-08` is a representation-equivalence control referencing the same baseline, not a new linguistic alternative.

Supplemental TF-01–TF-06 are structural integrity fixtures and are outside this 50-case linguistic review.

## 10. Completion criteria for the independent review pass

The reviewer pass is ready for project adjudication only when:
- all 50 unique variation IDs have a recorded disposition in all four dimensions or an explicit UNVERIFIED / NOT_EVALUATED rationale;
- every context-dependent case has a completed context/intent scope, or is explicitly retained UNVERIFIED / out of scope;
- every non-default disposition has dimension-specific reasoning;
- PM-06, TE-02, VF-03/VF-04, PU-06, PU-07, and IM-05–IM-08 are explicitly addressed;
- the PU-07 technical reconciliation is separately recorded, without the language reviewer changing the source state;
- ATTACHED/SEPARATE parity is checked at the logical-case level;
- reviewer qualifications, independence, date, method, and evidence provenance are complete;
- disagreements and unresolved points remain visible.

This completion checklist does **not** itself pass the S4 Exit Gate. Project review, evidence-contract validation, closed-schema validation, coverage validation, and a separate evidence-approval decision remain necessary.

## 11. Explicit non-goals

This pack does not:
- certify Japanese linguistic correctness;
- create accepted answers, reviewed alternatives, positive evidence, or negative/corrective evidence;
- assign runtime GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT outcomes;
- populate evidence IDs or enable player-facing evaluation;
- change S2 source data, S3 generated data, Scenario Schema, C1/C2 contracts, Game Session, Sentence Reconstructor, Sentence Engine, UI, or `app.py`;
- authorize S5 or runtime integration.

**Current state:** reviewer pack prepared for independent use. No independent reviewer has completed it; no linguistic evidence has been promoted; S4 Exit Gate remains open.
