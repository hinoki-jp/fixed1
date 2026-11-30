# Variation Corpus Specification — Pilot v1.1

**Status:** Draft for review; documentation only  
**Supersedes for future work:** v1 as the proposed working specification; v1 remains preserved as historical draft  
**Base sentence:** 明日、学校に行きます。  
**Corpus ID:** `variation-pilot-v1.1`  
**Tile modes:** `ATTACHED` and `SEPARATE`  
**Logical cases:** 50 across 7 variation groups  
**Mode-specific instances:** 100, excluding supplemental tile-integrity fixtures  
**Runtime changes:** None authorized or included

## Change summary from v1

This revision incorporates the six review findings and two additional safeguards:

1. Define an explicit base-scene context and intent instead of leaving `context_id` and `intent_id` as empty labels.
2. Separate pure word-order changes from punctuation changes; label multi-factor cases as combined variations.
3. Define punctuation review criteria independently for Grammar, Naturalness, Context, and Meaning.
4. Separate submission/construction state from linguistic evaluation, including `INCOMPLETE`, `COMPLETE`, `INVALID_STRUCTURE`, and `COMPLETE_UNVERIFIED`.
5. Specify attached/separate tile fixtures for correct attachment, missing particle, duplicate particle, wrong host, and occurrence identity.
6. Mark repeated baseline rows as one `SHARED_BASELINE_CONTROL`, not as six distinct linguistic variants.
7. Treat every unreviewed expected outcome—including the baseline—as `PROVISIONAL_EXPECTATION`; a proposed GOOD is not an approved runtime decision.
8. Make the boundary between structural validation and four-dimensional linguistic evaluation explicit.

The original 50 logical case IDs and seven variation groups are retained. Case descriptions and review controls are clarified; this revision does not claim that any candidate has received linguistic approval.

## 1. Purpose

This specification defines a reproducible pilot corpus for testing Japanese sentence-construction variations and the evaluation system that receives them.

The corpus has two independent layers:

1. **Generation and structural coverage:** enumerate controlled transformations, preserve tile/token structure, and record exactly how each candidate was produced.
2. **Linguistic evaluation:** attach reviewed, scoped evidence and dimension-level outcomes only after linguistic review.

A generated candidate is not an accepted answer. A permutation is not automatically grammatical, natural, contextually suitable, or semantically equivalent. The generator must never approve candidates or create negative evidence.

This is a corpus and evaluation specification, not a redesign of gameplay or the language engine.

## 2. Non-negotiable principles

- Evaluate Grammar, Naturalness, Context, and Meaning independently and with equal importance.
- Do not collapse the four dimensions into a single correctness score.
- Distinguish linguistic incorrectness, uncertainty, and non-evaluation.
- Absence of a matching answer is not evidence of incorrectness.
- A complete sentence that omits information from the base is not automatically incomplete.
- Structural invalidity is not, by itself, a linguistic judgment.
- Incomplete construction is not automatically an incorrect completed sentence.
- Preserve the player's ability to continue after selecting a questionable tile; do not auto-correct or force restart.
- Evaluate on Submit, not after each tile selection.
- The same normalized Japanese construction must receive the same language decision in both tile modes when context, intent, evidence, policy, and dataset versions are identical.
- Tile representation must not erase semantic particle attachment, token occurrence identity, or sentence segmentation.
- Every candidate must retain its transformation trace, context/intent scope, structural state, review state, and dataset version.
- Do not change C1 public contracts, Scenario Schema, Game Session, Sentence Reconstructor, Sentence Engine, UI, or `app.py` as part of this specification.

## 3. Base scenario and context

### 3.1 Base sentence

Base surface text:

> 明日、学校に行きます。

Working English gloss: “I will go to school tomorrow.”

The subject is omitted. The interpretation of the omitted subject is supplied by the scene, not asserted as an overt token in the sentence.

### 3.2 Base scene context — proposed control profile

The following is the explicit **pilot control context** used to interpret the baseline. It is a test fixture definition, not a claim that every sentence in the matrix is appropriate in this scene.

| Context field | Control definition |
|---|---|
| `context_id` | `CTX-SCHOOL-PLAN-01` |
| Speaker | A student speaking about their own plan |
| Listener | A classmate who is familiar with the school and the speaker |
| Setting | Ordinary, face-to-face conversation before the relevant day |
| Conversation topic | The speaker's plan for the following day |
| Prior knowledge | The listener knows which school is being discussed; the speaker's plan for tomorrow has not yet been stated in this exchange |
| Register | Neutral-polite conversational Japanese; no special formality or intimate/slang register is presupposed |
| Target proposition | The speaker will go to the contextually salient school tomorrow |
| Discourse function | Informing the listener of the speaker's plan |
| Communicative intent | `INTENT-INFORM-PLAN-01` |
| Excluded assumptions | No invitation, command, question, contrastive correction, additive presupposition, or ability claim is intended by the baseline |

This control profile is intentionally narrow. If a candidate changes the speech act, presupposition, register, topic, or proposition, the reviewer must assign a different context/intent scope or mark the candidate out of scope. Do not force all candidates into the baseline context.

### 3.3 Context and intent profiles for variants

A context profile must identify at least: speaker, listener, setting, conversation topic, prior knowledge/presupposition, register, target interpretation, and communicative intent. An intent profile must identify the speech act/function and any required discourse condition.

The following are **scope prompts**, not pre-approved readings:

| Profile ID | When needed | Minimum context distinction |
|---|---|---|
| `CTX-SCHOOL-PLAN-01` / `INTENT-INFORM-PLAN-01` | Baseline and candidates that retain the informing-a-plan reading | Speaker's own plan; listener knows the school; neutral-polite informing |
| `CTX-ADDITIVE-TIME-01` / `INTENT-ADD-TIME-01` | e.g. 明日も… | A relevant prior/other day or event must make the additive `も` interpretable |
| `CTX-ADDITIVE-AGENT-01` / `INTENT-ADD-AGENT-01` | e.g. 私も… | A comparison set or another person who will also go must be salient |
| `CTX-TOPIC-CONTRAST-01` / `INTENT-CONTRAST-01` | Topic/contrast readings such as 明日は… or 学校は… | The contrasted time/place/topic and alternatives must be recoverable |
| `CTX-FOCUS-IDENTIFY-01` / `INTENT-IDENTIFY-AGENT-01` | Focused subject such as 私が… | A question or discourse gap identifying who will go |
| `CTX-INVITATION-01` / `INTENT-INVITE-01` | e.g. 行きましょう | Speaker proposes or invites joint action; addressee and participation are relevant |
| `CTX-ABILITY-01` / `INTENT-ASSERT-ABILITY-01` | e.g. 行けます | Ability, permission, or feasibility is at issue |
| `CTX-REQUEST-01` / `INTENT-REQUEST-01` | e.g. 行って | A request/command/continuation reading is intended and participant roles are known |
| `CTX-PAST-REFERENCE-01` / `INTENT-REPORT-PAST-01` | Past-tense candidates | A context must reconcile or deliberately contrast the temporal reference; do not silently force the baseline future reading |

For each case, reviewers may define a more precise context profile or conclude that the candidate is not suitable for the baseline scene. Context IDs are not interchangeable labels: their definitions and scope must be stored with the fixture/review record.

### 3.4 Normalized base structure

| Element | Role | Attached mode | Separate mode |
|---|---|---|---|
| 明日 | Time expression | 明日 | 明日 |
| 学校 | Destination noun | 学校に | 学校 |
| に | Destination particle | Included in 学校に | に |
| 行きます | Movement verb, polite non-past | 行きます | 行きます |
| 、。 | Punctuation | Surface-text metadata | Surface-text metadata |

This is a working representation for the base scenario, not a universal parse for every transformed sentence.

## 4. Tile modes and structural representation

### 4.1 Mode definitions

- `ATTACHED`: a particle is packaged with its host word (for example, `学校に`).
- `SEPARATE`: the host word and particle are distinct selectable tiles (for example, `学校` + `に`).

Both modes must normalize into a common representation that preserves:

- ordered token **occurrences**, not merely a set of token IDs;
- lexical token identity and occurrence identity;
- particle identity and its explicit host/slot assignment;
- sentence boundaries and punctuation positions;
- construction completeness and structural validation result;
- original tile identity and mode for traceability.

Do not normalize away an incorrect attachment. Do not assume adjacency alone proves semantic attachment. Do not silently insert, remove, duplicate, or move a particle during normalization.

### 4.2 Supplemental tile-integrity fixture set

These fixtures are required in addition to the 50 logical variation cases. They are structural test fixtures, not additional linguistic variation IDs and do not change the 50 × 2 count.

| Fixture ID | Mode coverage | Fixture condition | Required structural assertion |
|---|---|---|---|
| `TF-01` | ATTACHED and SEPARATE | Correct host attachment: 学校に / 学校 + に | Both representations preserve the same particle-to-学校 host relation |
| `TF-02` | Primarily SEPARATE; equivalent attached representation documented | Missing destination particle: 学校 without に | Missing particle remains missing; normalization does not repair it |
| `TF-03` | ATTACHED and SEPARATE where representable | Duplicate particle: 学校にに / 学校 + に + に | Both occurrences remain identifiable; no deduplication |
| `TF-04` | SEPARATE; ATTACHED equivalent only if tile model can express it | Wrong host assignment: に attached/assigned to a different host | Host identity is preserved and the wrong relation is not rewritten as correct |
| `TF-05` | ATTACHED and SEPARATE | Repeated identical lexical token or particle occurrences | Occurrence IDs remain distinct even when lexical IDs/text are identical |
| `TF-06` | ATTACHED and SEPARATE | Same lexical order with punctuation moved/changed | Punctuation positions and sentence segmentation remain distinct from lexical token order |

If a mode cannot express a particular malformed fixture without changing the tile inventory, record that limitation explicitly. Do not claim parity for an unrepresentable case. The fixture must still test the closest valid representation and document the mode-specific constraint.

### 4.3 Structural invariants

1. Each token occurrence has a stable occurrence identifier within the submission.
2. Each particle occurrence has an explicit host/slot relation or an explicit unresolved/unassigned state.
3. Duplicate occurrences are not collapsed.
4. Missing occurrences are not synthesized.
5. Wrong-host assignments are not repaired.
6. Punctuation and sentence boundaries are represented independently from lexical order.
7. Both tile modes must reconstruct the same surface text for equivalent ordered constructions.
8. Structural validation output must not be converted directly into a linguistic status.

## 5. Separate construction state, structural validation, and linguistic evaluation

These are three different concepts and must not be conflated.

### 5.1 Submission/construction state

| State | Definition | Evaluation handling |
|---|---|---|
| `INCOMPLETE` | Player has not supplied the elements required to form a submitted complete construction under the task's construction contract | Do not grade the four linguistic dimensions; return `NOT_EVALUATED` for all four under this pilot rule |
| `COMPLETE` | A construction has been submitted with the required construction elements present | Eligible to proceed to structural validation and then linguistic evaluation |
| `INVALID_STRUCTURE` | The submitted representation violates a declared structural invariant (for example, impossible tile/occurrence reference or malformed attachment representation) | Record structural failure separately; do not automatically label the Japanese language incorrect |
| `COMPLETE_UNVERIFIED` | The construction is complete and structurally processable, but the relevant linguistic evidence/context has not been verified | Evaluate only to the extent supported; unsupported dimensions remain `UNVERIFIED` |

`COMPLETE_UNVERIFIED` is a workflow/evidence state, not a synonym for invalid or incorrect. A complete Japanese sentence can be structurally processable and still lack evidence.

The implementation mapping between these conceptual states and existing runtime contracts must be reviewed later. This specification does not authorize changing C1's `construction_status` or any public model.

### 5.2 Structural validation

Structural validation answers questions such as:

- Are all referenced tile/token occurrences valid?
- Are occurrence IDs unique and preserved?
- Are particle-host assignments explicit and internally representable?
- Are required construction elements present?
- Are sentence segments and punctuation positions representable?
- Is the normalized representation faithful to the submitted tiles?

It does **not** answer whether a Japanese sentence is grammatical, natural, contextually appropriate, or semantically equivalent.

### 5.3 Linguistic evaluation

Only after a construction is eligible for evaluation should the evaluator consider the four independent dimensions:

- **Grammar:** linguistic structure, particle function, predicate/clause relations.
- **Naturalness:** conventionality and natural use for the stated register and situation.
- **Context:** fit with the explicitly scoped discourse, speaker/listener relationship, presupposition, and intent.
- **Meaning:** proposition, semantic roles, temporal reference, and speech act conveyed.

A structural failure may block evaluation if the representation cannot be interpreted reliably. It must not be translated into `NEEDS_IMPROVEMENT` without separate reviewed linguistic evidence.

## 6. Outcome vocabulary and provisional expectations

### 6.1 Dimension statuses

| Status | Meaning |
|---|---|
| `GOOD` | Reviewed evidence supports the target standard for this dimension and scope |
| `ACCEPTABLE` | Reviewed evidence explicitly permits the construction with a documented limitation or preference difference |
| `NEEDS_IMPROVEMENT` | Reviewed corrective evidence establishes a specific shortcoming in this dimension |
| `UNVERIFIED` | Evidence is absent, unreviewed, ambiguous, disputed, or out of scope |
| `NOT_EVALUATED` | No language judgment was attempted, such as an incomplete construction under the current submission contract |

`UNVERIFIED` and `NOT_EVALUATED` are not low grades.

### 6.2 Evidence lifecycle

| State | Meaning |
|---|---|
| `DRAFT` | Authoring only; not eligible for player-facing decisions |
| `NEEDS_REVIEW` | Awaiting linguistic review |
| `APPROVED_VERIFIED` | Approved and verified for its stated scope |
| `REJECTED` | Reviewed and rejected; not eligible as positive evidence |
| `UNVERIFIED_CANDIDATE` | Diagnostic/review-only candidate |

Approval and verification remain separate properties in the C2 evidence contract. `APPROVED_VERIFIED` is shorthand for the combined state required before evidence can support a player-facing quality judgment.

### 6.3 Provisional expectation notation

All expected outcomes in the matrix are **provisional review expectations**, not runtime decisions.

| Notation | Meaning |
|---|---|
| `P-U` | Provisional expectation: `UNVERIFIED` until reviewed evidence supports another status |
| `P-NE` | Provisional expectation: `NOT_EVALUATED` under the incomplete-submission rule |
| `P-G` | Provisional linguistic hypothesis that may become `GOOD` only after explicit approved and verified evidence exists for that dimension and scope |

Four-dimension order is always **G / N / C / M** (Grammar / Naturalness / Context / Meaning).

No matrix row—including the baseline—may be loaded as approved evidence or produce player-facing `GOOD` merely because the specification labels it `P-G`. Until review and evidence approval, the runtime-safe outcome is `UNVERIFIED`.

## 7. Pilot Variation Matrix

There are 50 logical cases. Each logical case is instantiated in both tile modes, yielding 100 mode-specific instances before supplemental structural fixtures and interaction/regression tests.

### 7.1 Shared baseline control

The following rows refer to the **same single linguistic control sentence**, not six independent variations:

- WO-01
- PM-01
- TE-01
- TS-01
- VF-01
- PU-01

All six must carry the marker `SHARED_BASELINE_CONTROL` and point to the same canonical baseline case/evidence scope. They remain in their original groups for matrix organization and coverage accounting, but must not be counted as six distinct linguistic alternatives or six independent baseline approvals.

Canonical control ID: `BASE-CTRL-01`  
Surface text: 明日、学校に行きます。  
Context: `CTX-SCHOOL-PLAN-01`  
Intent: `INTENT-INFORM-PLAN-01`

The attached/separate instances of this shared control test representation parity, not two different linguistic answers.

### 7.2 Word Order (WO) — 6 cases

Pure word-order cases hold lexical material, particle-host assignment, punctuation inventory, and sentence segmentation constant as far as the case permits. If punctuation or segmentation also changes, the case must be tagged `COMBINED_VARIATION` and must not be used as isolated evidence for word order alone.

| ID | Candidate surface text / normalized order | Expected G/N/C/M | Variation tag and review focus |
|---|---|---|---|
| WO-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; shared baseline control only |
| WO-02 | 学校に明日行きます。 | P-U/P-U/P-U/P-U | `PURE_WORD_ORDER`; information structure and naturalness; punctuation/segmentation held constant |
| WO-03 | 学校に行きます、明日。 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; final time phrase plus punctuation/segmentation change; not pure word order evidence |
| WO-04 | 明日行きます、学校に。 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; marked order and punctuation/segmentation; review fragment/afterthought reading |
| WO-05 | 行きます、明日、学校に。 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; marked order and comma placement; do not infer acceptability from tile presence |
| WO-06 | 学校に、明日、行きます。 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; lexical order plus comma placement; not pure word order evidence |

### 7.3 Particle Mutation (PM) — 8 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| PM-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; destination marking |
| PM-02 | 明日、学校へ行きます。 | P-U/P-U/P-U/P-U | Destination `へ`; compare nuance and target scope with `に` |
| PM-03 | 明日、学校で行きます。 | P-U/P-U/P-U/P-U | `で` marks an action location; determine whether predicate/context is missing or intended |
| PM-04 | 明日、学校を行きます。 | P-U/P-U/P-U/P-U | Do not equate `を` with destination `に`; review lexical/path construction |
| PM-05 | 明日、学校は行きます。 | P-U/P-U/P-U/P-U | Topic/contrast reading; possible omitted material and context dependence |
| PM-06 | 明日、学校が行きます。 | P-U/P-U/P-U/P-U | Subject/agent interpretation changes; semantic role and intended meaning |
| PM-07 | 明日、学校にも行きます。 | P-U/P-U/P-U/P-U | Additive meaning of `も`; presupposed/additional destination |
| PM-08 | Same construction as PM-01, represented with separate particle tile | P-G/P-G/P-G/P-G | Representation-equivalence control; not a new linguistic alternative; same `BASE-CTRL-01` |

### 7.4 Time Expression (TE) — 6 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| TE-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; baseline time expression |
| TE-02 | 明日に学校に行きます。 | P-U/P-U/P-U/P-U | `明日` commonly occurs without `に`; scope review, no universal claim |
| TE-03 | 明日は学校に行きます。 | P-U/P-U/P-U/P-U | Topic/contrast function of `は`; use explicit contrast context if applicable |
| TE-04 | 明日も学校に行きます。 | P-U/P-U/P-U/P-U | Additive `も`; requires relevant prior event/set and distinct context scope |
| TE-05 | 明日には学校に行きます。 | P-U/P-U/P-U/P-U | Temporal/topic or contrastive nuance; context dependence |
| TE-06 | 明日から学校に行きます。 | P-U/P-U/P-U/P-U | Starting-point meaning; not automatically equivalent to one-time “tomorrow” reading |

### 7.5 Topic / Subject (TS) — 6 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| TS-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; omitted-subject baseline |
| TS-02 | 明日、私は学校に行きます。 | P-U/P-U/P-U/P-U | Explicit topic; discourse appropriateness and register |
| TS-03 | 明日、私が学校に行きます。 | P-U/P-U/P-U/P-U | Focus/identification reading of `が`; context may require a question/discourse gap |
| TS-04 | 私は明日、学校に行きます。 | P-U/P-U/P-U/P-U | Topic placement and discourse flow |
| TS-05 | 私が明日、学校に行きます。 | P-U/P-U/P-U/P-U | Subject focus and contrast |
| TS-06 | 明日、私も学校に行きます。 | P-U/P-U/P-U/P-U | Additive subject; requires salient comparison/set and distinct context scope |

### 7.6 Verb Forms (VF) — 9 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| VF-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; polite non-past baseline |
| VF-02 | 明日、学校に行く。 | P-U/P-U/P-U/P-U | Plain non-past; register and interlocutor |
| VF-03 | 明日、学校に行きました。 | P-U/P-U/P-U/P-U | Past form with future-time phrase; review temporal interpretation/context |
| VF-04 | 明日、学校に行った。 | P-U/P-U/P-U/P-U | Plain past form and temporal interpretation |
| VF-05 | 明日、学校に行きません。 | P-U/P-U/P-U/P-U | Polite negative; proposition changes |
| VF-06 | 明日、学校に行かない。 | P-U/P-U/P-U/P-U | Plain negative; proposition/register changes |
| VF-07 | 明日、学校に行きましょう。 | P-U/P-U/P-U/P-U | Invitation/proposal; distinct speech act and context |
| VF-08 | 明日、学校に行けます。 | P-U/P-U/P-U/P-U | Ability/possibility meaning; context required |
| VF-09 | 明日、学校に行って。 | P-U/P-U/P-U/P-U | Te-form fragment/request/continuation; discourse context required |

### 7.7 Punctuation (PU) — 7 cases

Punctuation is evaluated as a written-form and discourse signal. It is not automatically a grammar error and it must not change the lexical token order unless a case is explicitly tagged combined.

Dimension-specific review rules:

- **Grammar:** Do not lower Grammar solely because a comma or terminal punctuation mark is omitted, added, or changed. A Grammar change requires a separately identified syntactic/structural effect, not punctuation preference alone.
- **Naturalness:** Assess conventional written Japanese, readability, prosody cues, register, and whether the punctuation is marked or awkward for the intended medium.
- **Context:** Change Context only when punctuation changes discourse function, stance, turn interpretation, or contextual fit (for example, question vs assertion).
- **Meaning:** Change Meaning only when punctuation changes interpretation, scope, segmentation, or speech act. Do not assume every punctuation difference changes the proposition.
- No fifth “Punctuation” evaluation dimension is introduced.

| ID | Candidate | Expected G/N/C/M | Variation tag and review focus |
|---|---|---|---|
| PU-01 | 明日、学校に行きます。 | P-G/P-G/P-G/P-G | `SHARED_BASELINE_CONTROL`; baseline punctuation |
| PU-02 | 明日学校に行きます。 | P-U/P-U/P-U/P-U | `PURE_PUNCTUATION`; comma omission; Grammar is not automatically reduced |
| PU-03 | 明日、学校に行きます | P-U/P-U/P-U/P-U | `PURE_PUNCTUATION`; terminal punctuation omission; written convention vs language structure |
| PU-04 | 明日、学校に行きます！ | P-U/P-U/P-U/P-U | `PURE_PUNCTUATION`; exclamation and pragmatic force |
| PU-05 | 明日、学校に行きます？ | P-U/P-U/P-U/P-U | `PURE_PUNCTUATION`; question mark may change speech act/intonation |
| PU-06 | 明日。学校に行きます。 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; sentence segmentation changes; first segment may be fragmentary |
| PU-07 | 行きます。明日に、学校 | P-U/P-U/P-U/P-U | `COMBINED_VARIATION`; lexical order, segmentation, and punctuation change; not pure punctuation evidence |

The matrix's provisional `P-U` values mean “not reviewed yet”; they do not predict that every dimension will ultimately be unverified or negatively affected. Reviewers must set each dimension independently.

### 7.8 Incomplete / Malformed (IM) — 8 cases

The group name is retained for compatibility with the v1 matrix. It contains incomplete constructions, complete but altered sentences, and structurally/linguistically questionable forms. The group label itself is not a classification.

| ID | Candidate | Construction classification | Expected G/N/C/M | Review focus |
|---|---|---|---|---|
| IM-01 | 明日、学校に | `INCOMPLETE` | P-NE/P-NE/P-NE/P-NE | Missing predicate; do not grade as incorrect completed sentence |
| IM-02 | 明日、行きます。 | `COMPLETE` | P-U/P-U/P-U/P-U | Complete in some contexts; destination omitted relative to base; evaluate meaning/context separately |
| IM-03 | 学校に行きます。 | `COMPLETE` | P-U/P-U/P-U/P-U | Complete sentence; time omitted relative to base |
| IM-04 | 明日、学校 | `INCOMPLETE` | P-NE/P-NE/P-NE/P-NE | Missing predicate and required relation for the intended construction; classify based on construction contract |
| IM-05 | 明日、に学校行きます。 | `COMPLETE_UNVERIFIED` pending structural parse | P-U/P-U/P-U/P-U | Particle placement and missing/omitted relation; structural and linguistic review required |
| IM-06 | 明日、学校にに行きます。 | `COMPLETE_UNVERIFIED` pending structural parse | P-U/P-U/P-U/P-U | Duplicate particle; preserve both occurrences; do not guess or auto-correct |
| IM-07 | 明日、学校に行きます、 | `COMPLETE_UNVERIFIED` | P-U/P-U/P-U/P-U | Trailing comma; distinguish complete clause from malformed written surface |
| IM-08 | 学校行きます、明日に。 | `COMPLETE_UNVERIFIED` | P-U/P-U/P-U/P-U | Possible colloquial particle omission plus marked time placement; register/context review |

The construction classification is provisional and must be confirmed against the declared construction contract and structural representation. In particular, a linguistically unusual or malformed surface form is not automatically an `INVALID_STRUCTURE` record: it may be representable and therefore eligible for linguistic review. Conversely, a representation that cannot be parsed faithfully may be structurally invalid without proving that the intended Japanese is linguistically incorrect.

## 8. Two-mode expansion and equivalence tests

Every logical case is instantiated in both modes:

- `<ID>-A`: `ATTACHED`
- `<ID>-S`: `SEPARATE`

For each pair, assert:

1. The tile inventory expresses the same intended lexical and grammatical material where the two modes can represent the same construction.
2. Normalization preserves token occurrences and particle-host assignments.
3. Surface text is identical when tile order, punctuation, and segmentation are identical.
4. The language decision is identical for the same normalized submission, evidence set, context, intent, policy version, and dataset version.
5. A malformed or semantically different attachment remains different after normalization.
6. Missing or duplicate particles are represented explicitly; normalization must not silently repair them.
7. If a malformed condition cannot be represented in one mode, mark the parity assertion as not applicable with a reason; do not fabricate an equivalent tile inventory.

The two-mode count is 50 × 2 = **100 mode-specific instances**. Supplemental TF fixtures and interaction/regression tests are counted separately.

## 9. Additional test layers

These tests supplement, rather than inflate, the 50 logical variation cases.

| Layer ID | Coverage | Required assertions |
|---|---|---|
| TL-01 Token occurrence identity | Repeated identical lexical tokens or particles | Each occurrence remains distinguishable; no set-based deduplication |
| TL-02 Particle attachment | Move a particle between possible hosts | Host/slot assignment is explicit and preserved |
| TL-03 Construction state | Empty, partial, complete, extra tile, missing tile | Construction state is distinct from structural validity and linguistic correctness |
| TL-04 Submit lifecycle | Select, reorder, submit, revise, submit again | Evaluation occurs on Submit; no forced restart or auto-correction |
| TL-05 Mode parity | Same normalized answer in both tile modes | Same language decision and evidence references for equivalent representations |
| TL-06 Context / intent scope | Same surface form under different contexts | Evidence cannot leak across out-of-scope context/intent |
| TL-07 Challenge / Guided | Same construction and evidence | Same underlying decision; different permitted presentation only |
| TL-08 Version reproducibility | Re-run with changed policy/dataset versions | Results retain exact versions; old results are not silently rewritten |
| TL-09 Structural/language boundary | Missing/duplicate/wrong-host/unparseable representations | Structural result is stored separately; no automatic linguistic negative grade |
| TL-10 Punctuation isolation | Same lexical sequence with punctuation-only changes | Lexical order is constant; each of four dimensions is reviewed independently |

## 10. Corpus record schema (logical specification)

This is a conceptual data contract, not an instruction to implement a runtime model in this phase.

| Field | Required | Description |
|---|---:|---|
| `variation_id` | Yes | Stable logical ID, e.g. `WO-02` |
| `instance_id` | Yes | Stable mode-specific ID, e.g. `WO-02-S` |
| `base_scenario_id` | Yes | Scenario identifier |
| `canonical_control_id` | Conditional | `BASE-CTRL-01` for shared baseline rows |
| `case_tags` | Yes | Includes `SHARED_BASELINE_CONTROL`, `PURE_WORD_ORDER`, `PURE_PUNCTUATION`, or `COMBINED_VARIATION` as applicable |
| `corpus_id` | Yes | `variation-pilot-v1.1` |
| `transformation_type` | Yes | One of the seven groups |
| `transformation_trace` | Yes | Ordered, auditable list of transformations |
| `tile_mode` | Yes | `ATTACHED` or `SEPARATE` |
| `token_occurrences` | Yes | Ordered token occurrences with stable occurrence identity |
| `particle_assignments` | Yes | Particle-to-host/slot relationships, including unresolved state |
| `sentence_segments` | Yes | Sentence boundaries and segment order |
| `punctuation` | Yes | Punctuation tokens/positions, separately represented |
| `surface_text` | Yes | Rendered construction |
| `context_id` | Yes | Explicit context scope; definition must be available |
| `intent_id` | Yes | Explicit communicative intent scope; definition must be available |
| `construction_state` | Yes | `INCOMPLETE`, `COMPLETE`, `INVALID_STRUCTURE`, or `COMPLETE_UNVERIFIED` as applicable |
| `structural_validation` | Yes | Separate structural result and diagnostic details |
| `expected_dimensions` | Yes | Four provisional dimension expectations; never treated as approved evidence |
| `evidence_ids` | Yes | Empty until real evidence exists; never fabricate IDs |
| `review_status` | Yes | Draft / Needs Review / Approved / Rejected |
| `dataset_version` | Yes | Immutable corpus/evidence dataset version |

The eventual serialization format and field names must be reconciled with C2 evidence contracts before implementation. This logical schema does not authorize changes to C1 input models or public contracts.

## 11. Linguistic review protocol

Each candidate must be reviewed independently across all four dimensions, within an explicit context and intent scope.

Reviewer record should answer:

- **Grammar:** Is the construction linguistically licensed? Which particle, predicate, clause, or argument relation is relevant? Is a concern truly grammatical, or only orthographic/punctuation-related?
- **Naturalness:** Would a native speaker naturally use this form in the stated register and situation? Is it marked, literary, contrastive, colloquial, awkward, or medium-dependent?
- **Context:** What preceding discourse, speaker/listener relationship, setting, presupposition, or communicative intent is required?
- **Meaning:** What proposition or speech act does it express? Does it preserve, narrow, broaden, contradict, or omit the base meaning? Does punctuation change the interpretation?

Review outcomes must include:

- independent status for each dimension;
- evidence rationale and affected linguistic feature;
- context/intent scope and their definitions;
- reviewer and source provenance;
- review status and evidence verification status;
- feedback reference, if any;
- dataset version;
- construction state and structural validation result, recorded separately.

If a reviewer cannot decide, retain `UNVERIFIED`. Do not force consensus by converting uncertainty into a negative case. Do not assume that all four dimensions must share one status.

## 12. Evidence requirements

Use the existing C2 evidence-family concepts:

- `ACCEPTED_ANSWER`
- `REVIEWED_ALTERNATIVE`
- `REVIEWED_CASE`
- `NEGATIVE_CASE`
- `UNVERIFIED_CANDIDATE`

Rules:

1. `ACCEPTED_ANSWER` requires explicit approval and verification for its scenario, context/intent scope, and dimensions.
2. `REVIEWED_ALTERNATIVE` must record why the alternative is acceptable and which meaning/context scope it covers.
3. `REVIEWED_CASE` should be used for marked, context-dependent, or dimension-mixed examples.
4. `NEGATIVE_CASE` must state the exact issue and affected dimension; it cannot be inferred from no-match, a structural error alone, or a provisional matrix expectation.
5. `UNVERIFIED_CANDIDATE` is diagnostic/review-only and cannot generate player-facing grades or feedback.
6. Evidence must be scoped by scenario, context, intent, and dimension as applicable.
7. Conflicting equally scoped approved evidence must produce an explicit conflict and `UNVERIFIED` until resolved.
8. A decision's feedback references must be drawn only from evidence supporting that decision and dimension.
9. Shared baseline rows must reference one canonical control/evidence scope; they must not create duplicate independent approvals.
10. Provisional expectations are planning metadata, never evidence records and never substitutes for review.

## 13. Acceptance criteria

### Gate G1 — Coverage and identity

- All 7 variation groups are represented.
- All 50 logical IDs are unique and traceable.
- The six baseline rows are explicitly marked as references to one `SHARED_BASELINE_CONTROL`.
- Each logical case has both tile-mode instances (100 total).
- Every candidate has a transformation trace, case tag, context/intent scope, and declared review focus.
- Supplemental TF fixtures are counted separately.

### Gate G2 — Context and linguistic review discipline

- Base scene context is fully defined.
- Context-changing candidates declare their own context/intent profile or remain out of scope.
- No generated candidate is automatically approved.
- All player-facing GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT outcomes have approved, verified, dimension-scoped evidence.
- Negative evidence includes a specific reviewed reason.
- Unresolved cases remain UNVERIFIED.

### Gate G3 — Four-dimension isolation

- Every language result contains exactly the four canonical dimensions.
- Each dimension has independent status, evidence IDs, rationale, and feedback references.
- A status in one dimension cannot silently determine another dimension.
- Punctuation alone does not automatically reduce Grammar.
- No fifth punctuation dimension is introduced.

### Gate G4 — Construction and incomplete safety

- INCOMPLETE, COMPLETE, INVALID_STRUCTURE, and COMPLETE_UNVERIFIED are distinguished.
- IM-01 and IM-04 are not graded as incorrect while incomplete.
- IM-02 and IM-03 are not mislabeled incomplete merely because they differ from the base.
- Complete but unverified cases remain eligible only for evidence-supported evaluation.
- Incomplete construction remains editable and does not force restart or auto-correction.

### Gate G5 — Structural validation / linguistic evaluation boundary

- Structural validation is stored separately from linguistic outcomes.
- Invalid representation does not automatically produce NEEDS_IMPROVEMENT.
- Missing, duplicate, and wrong-host particles are preserved and diagnosable.
- A structural failure blocks linguistic evaluation only when reliable interpretation is impossible; it does not itself establish a linguistic negative.

### Gate G6 — Unknown and evidence safety

- No-match never implies NEEDS_IMPROVEMENT.
- Unverified candidates never produce player-facing quality grades or feedback.
- Missing, conflicting, or out-of-scope evidence yields UNVERIFIED.
- Provisional matrix expectations are not loaded as approved evidence.

### Gate G7 — Tile-mode parity and integrity

- Equivalent normalized submissions in ATTACHED and SEPARATE modes produce equivalent language decisions.
- Correct attachment, missing particle, duplicate particle, wrong host, and repeated occurrence fixtures are covered.
- Incorrect attachment, missing particle, and duplicate particle are not silently normalized away.
- Surface text, punctuation, and segmentation are preserved.
- Unrepresentable mode-specific cases are explicitly marked, not falsely claimed as parity passes.

### Gate G8 — Reproducibility and regression

- Every result records policy and evidence dataset versions.
- Context/intent and dimension scope are checked before evidence is applied.
- Historical results are immutable; re-evaluation creates a new result.
- Existing C1 and C2.1 tests remain unchanged unless a separately reviewed compatibility change is approved.
- Any occurrence-identity incompatibility with current C1/C2 contracts is documented before runtime integration.

## 14. Execution plan and exit criteria

| Step | Work | Exit criteria |
|---|---|---|
| S1 | Review and approve v1.1 specification | Context, all 50 cases, shared baseline, structural states, tile fixtures, and acceptance gates reviewed |
| S2 | Build a data-only corpus fixture | 50 logical cases / 100 mode instances validate structurally; supplemental TF fixtures validate separately |
| S3 | Build deterministic variation generator | Generator reproduces candidates and transformation traces; emits no grades or evidence |
| S4 | Linguistic review | Each candidate has reviewed dimension outcomes or remains explicitly unverified with scope |
| S5 | Evaluation regression matrix | Evidence/policy produce expected dimension decisions; conflicts, no-match, context leakage, and structural failures are safe |
| S6 | Game integration proposal | Compatibility impact documented before any runtime changes; explicit approval required |

Do not begin S2 until v1.1 is accepted. Do not begin runtime integration until S4 and S5 are complete and the C1/C2 compatibility boundary is reviewed.

### Compatibility checkpoint before S2/S6

Before implementing a fixture or adapter, inspect whether current C1/C2 contracts can preserve:

- token occurrence identity for duplicate lexical tokens/particles;
- explicit particle-to-host/slot assignments;
- context and intent scope;
- separate construction state and structural validation;
- punctuation and sentence segmentation.

If any field cannot be represented, document a compatibility gap and propose the smallest additive adapter/contract change for review. Do not modify C1 public contracts as an unreviewed side effect of corpus work.

## 15. Non-goals

This pilot does not attempt to enumerate all possible Japanese sentences. It exhaustively covers only the declared transformations and cases for this single base scenario. It does not authorize:

- LLM/AI grading or external APIs;
- fuzzy similarity as a correctness oracle;
- automatic promotion of generated candidates;
- automatic negative evidence;
- changes to the Game Session, Sentence Reconstructor, Sentence Engine, Scenario Schema, UI, or `app.py`;
- migration of existing scenario data;
- a global Japanese grammar or naturalness engine;
- treating structural validation as a fifth language dimension;
- starting S2 or runtime integration before the relevant approval gates.

## 16. Known limitations and follow-up

- The 50 cases are a controlled pilot, not a complete Japanese grammar test suite.
- Some candidate forms require native-speaker review with explicit context, intent, and register.
- Baseline `P-G` entries are provisional hypotheses only; they become GOOD only with actual approved and verified evidence for all relevant dimensions.
- The shared baseline appears in six group tables for traceability but is one canonical linguistic control.
- Pure word-order and pure punctuation evidence must be drawn only from isolated cases; combined cases cannot support single-factor conclusions.
- Duplicate-token occurrence identity may require a later compatible extension to evaluation input; this specification records the requirement but does not implement it.
- The construction-state vocabulary is conceptual until mapped to current runtime contracts.
- The corpus schema is logical and must be reconciled with C2 contracts only after compatibility review.

**Current completion state:** v1.1 draft specification prepared for review; documentation only; no runtime code changed; no corpus fixture/generator created; no tests claimed or run.
