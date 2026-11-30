# Phase C2.2 S4 — Preliminary Linguistic Review Ledger

**Status:** Draft; preliminary desk review only; independent linguistic review required  
**Source corpus:** variation-pilot-v1.1-s2.0  
**Specification:** Variation Corpus Specification Pilot v1.1  
**Review branch base:** phase-c2-2-variation-corpus-s3-generator  
**Scope:** Linguistic review of the 50 logical candidates; no runtime, evaluator, evidence-promotion, or gameplay changes.

## 1. Purpose and review boundary

This ledger is the first S4 review pass over the 50 logical variation cases. It is deliberately separate from the S2 source fixture and S3 materialized output. It records preliminary linguistic observations, dimension-by-dimension provisional dispositions, context requirements, and items requiring independent review.

This is **not** a native-speaker certification, final expert adjudication, or approved evidence dataset. This is a model-assisted desk review. Nuanced judgments—especially naturalness, discourse context, punctuation pragmatics, and colloquial ellipsis—must be independently reviewed by a qualified Japanese-language reviewer before evidence can be approved.

This review does not modify the S2 corpus, tokenization, occurrence identity, particle-host assignments, punctuation, or transformation traces. It does not approve accepted answers, reviewed alternatives, positive evidence, or negative/corrective evidence. It does not populate evidence IDs, enable player-facing evaluation, or assign runtime grades. It does not change C1/C2 contracts, Scenario Schema, Engine, Game Session, Reconstructor, Sentence Engine, UI, or app.py.

## 2. Disposition vocabulary

The four columns always follow **G / N / C / M**: Grammar / Naturalness / Context / Meaning.

| Code | Meaning in this review |
|---|---|
| **P-G** | Preliminary positive hypothesis for this dimension and narrow scope. Not an approved GOOD decision. |
| **P-U** | Unverified: context or linguistic evidence is insufficient for a responsible positive or negative decision. |
| **P-NE** | Not evaluated because the construction is explicitly incomplete under the pilot construction contract. |

No case is assigned ACCEPTABLE or NEEDS_IMPROVEMENT in this draft. Those are evidence-backed runtime outcomes, not labels to infer from intuition or no-match. A negative/corrective case requires a specific linguistic reason, dimension scope, context, and review provenance.

All 50 cases remain needs_review / unreviewed for evidence purposes, evidence_ids empty, and player_facing_eligible false. These notes do not change those source-data safety fields.

## 3. Review rules applied

1. Grammar, Naturalness, Context, and Meaning are assessed independently. A particle or punctuation change does not automatically lower all four dimensions.
2. A grammatical construction may still be unnatural, contextually unsuitable, or convey a different proposition or speech act.
3. Context-dependent candidates are not forced into CTX-SCHOOL-PLAN-01. A scope prompt is not a fully defined evidence scope.
4. A missing destination/time expression does not by itself make a Japanese sentence incomplete. Japanese permits contextually recoverable arguments and adjuncts to be omitted.
5. A completed sentence that differs from the base proposition is not automatically wrong; Meaning and Context must be reviewed separately.
6. Punctuation is not a fifth dimension. Its effects are considered only where they bear on Naturalness, Context, or Meaning; punctuation alone does not establish a Grammar defect.
7. INCOMPLETE rows receive P-NE in all four dimensions. No language error is inferred from the absence of a completed predicate.
8. ATTACHED and SEPARATE are two representations of the same logical candidate. They must not receive separate linguistic judgments or be counted as two answers.
9. Supplemental TF-01–TF-06 are structural integrity fixtures, not part of the 50 linguistic candidates. They are excluded from this ledger.

## 4. Candidate-by-candidate preliminary review

### 4.1 Word Order

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| WO-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Canonical control in the explicitly defined student-plan scene: destination marked by に, neutral-polite non-past predicate, and intended tomorrow plan. One shared baseline control, not a separate approval for each group occurrence. |
| WO-02 | 学校に明日行きます。 | P-G / P-U / P-U / P-G | Grammatically possible and preserves the core proposition. Placing the destination before 明日 can alter information focus and may be natural in suitable discourse, but the baseline profile does not specify that focus. Review naturalness and discourse fit rather than treating the order as intrinsically wrong. |
| WO-03 | 学校に行きます、明日。 | P-U / P-U / P-U / P-U | Final 明日 may be an afterthought or delayed clarification, but the comma and segmentation are part of the candidate. It cannot be treated as isolated word-order evidence. Review the spoken-style afterthought reading and written punctuation. Background only: elements placed after the predicate are attested in spoken Japanese and are analyzed as discourse-driven (S17, S18, S19). This does not establish that this specific string is natural; it stays P-U. |
| WO-04 | 明日行きます、学校に。 | P-U / P-U / P-U / P-U | Final 学校に is detached from its expected predicate relation and may be an afterthought, repair, or fragment. The relation is recoverable only under suitable discourse. Do not call it simply ungrammatical without reviewing the dislocation/repair reading. Background only: elements placed after the predicate are attested in spoken Japanese and are analyzed as discourse-driven (S17, S18, S19). This does not establish that this specific string is natural; it stays P-U. |
| WO-05 | 行きます、明日、学校に。 | P-U / P-U / P-U / P-U | Verb-first order with two detached post-verbal elements is highly marked in ordinary neutral prose. A spoken repair or fragment sequence may be possible, but no such discourse is defined. Combined order and comma changes prevent a pure word-order conclusion. Background only: elements placed after the predicate are attested in spoken Japanese and are analyzed as discourse-driven (S17, S18, S19). This does not establish that this specific string is natural; it stays P-U. The sources show that multiple post-predicate elements can occur; they do not cover this exact verb-first form with two comma-separated trailing elements. |
| WO-06 | 学校に、明日、行きます。 | P-G / P-U / P-U / P-G | Lexical relations can be parsed and the core proposition is retained. The comma after 学校に and around 明日 create marked pauses; naturalness and discourse organization require review. Comma placement alone is not a grammar error. |

### 4.2 Particle Mutation

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| PM-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Same canonical destination construction as the shared baseline. Count only as a reference to BASE-CTRL-01. |
| PM-02 | 明日、学校へ行きます。 | P-G / P-G / P-U / P-U | へ is a grammatical directional/destination marker with 行く and is ordinarily natural. The nuance difference between に and へ is discussed in the literature but not settled; do not apply a fixed endpoint-versus-direction rule. Equivalence to the exact target nuance requires review. |
| PM-03 | 明日、学校で行きます。 | P-U / P-U / P-U / P-U | で marks a location where an action occurs, not the ordinary destination of 行く. The string may be interpreted with an omitted event/object (do something at school), but that predicate meaning is not supplied. It is not equivalent to 学校に行きます. |
| PM-04 | 明日、学校を行きます。 | P-U / P-U / P-U / P-U | を can mark a path/route with certain motion predicates, but 学校を行く is not the ordinary way to mark the destination “go to school.” A path or special lexical/discourse reading would need to be established. Do not equate を with destination に. |
| PM-05 | 明日、学校は行きます。 | P-G / P-U / P-U / P-U | は can mark 学校 as a topic or contrastive frame, with omitted/recoverable material possible. It may be usable in a contrastive discourse (“as for school, [I] will go”), but that reading and omitted arguments are not defined by the current context prompt. |
| PM-06 | 明日、学校が行きます。 | P-G / P-U / P-U / P-U | が marks 学校 as grammatical subject, not the omitted speaker as agent. The sentence suggests that the school/institution itself goes unless personification or an institutional-agent reading is intended. The current focus-identification context does not resolve this semantic mismatch. |
| PM-07 | 明日、学校にも行きます。 | P-G / P-G / P-U / P-U | にも gives a grammatical additive-destination reading. It presupposes another relevant destination/event or additive alternative. Naturalness is plausible when that set is salient; Context and Meaning need a defined antecedent. |
| PM-08 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Representation-equivalence control only. It points to BASE-CTRL-01; it is not a seventh shared-baseline case or an additional linguistic alternative. |

### 4.3 Time Expression

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| TE-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Same canonical time expression and baseline proposition. Shared baseline control only. |
| TE-02 | 明日に学校に行きます。 | P-U / P-U / P-U / P-U | 明日 commonly functions as a time adverb without に, but the presence of に is not universally impossible. This form is more marked and can suggest a specified temporal point or contrastive/deadline-like reading. Avoid a blanket rule that 明日 can never take に. Sources indicate に is not required with relative time words and may be disfavored by deictic properties (S10, S11, S12). This is stated as a tendency, not a prohibition. |
| TE-03 | 明日は学校に行きます。 | P-G / P-G / P-U / P-U | は can mark tomorrow as topic/contrast and the clause is grammatically well formed. It is natural where tomorrow is contrasted with other days/plans. The contrast set is not fully defined and the focus differs from the baseline. |
| TE-04 | 明日も学校に行きます。 | P-G / P-G / P-U / P-U | も gives an additive “tomorrow too” reading and is grammatical/natural when a prior day, event, or comparison set is salient. The additive context is only a scope prompt, so Context and Meaning remain unverified. |
| TE-05 | 明日には学校に行きます。 | P-G / P-U / P-U / P-U | には can carry temporal/topic/contrastive nuance, including a “by tomorrow / at least tomorrow” flavor depending on context. It is not a neutral interchangeable substitute for bare 明日. |
| TE-06 | 明日から学校に行きます。 | P-G / P-G / P-U / P-U | から marks a starting point: “starting tomorrow, [I] will go to school” or “from tomorrow onward.” Grammatical and natural, but not necessarily the same one-time tomorrow proposition as the baseline. |

### 4.4 Topic / Subject

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| TS-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Omitted-subject baseline. Japanese permits the subject to remain unexpressed when recoverable; the defined scene supplies the speaker as intended agent. Shared baseline only. |
| TS-02 | 明日、私は学校に行きます。 | P-G / P-U / P-U / P-G | Explicit 私は is grammatical and preserves the core proposition. Whether overt 私 is natural or contrastive depends on what the listener knows and why the speaker makes self-reference explicit. |
| TS-03 | 明日、私が学校に行きます。 | P-G / P-U / P-U / P-G | が marks 私 as focused subject/agent. Grammatical and natural as an answer to “who will go?” or where agent identification matters. That question/discourse gap must be supplied before Context is approved. |
| TS-04 | 私は明日、学校に行きます。 | P-G / P-G / P-U / P-G | Topic-first 私は is grammatical and natural where the speaker is the topic or contrasted with others. It retains the basic proposition but shifts information structure. |
| TS-05 | 私が明日、学校に行きます。 | P-G / P-U / P-U / P-G | が marks the speaker as focused/identified agent. Grammatically plausible, but information-structural focus requires a question or contrast set. Do not treat が as a generic replacement for は. |
| TS-06 | 明日、私も学校に行きます。 | P-G / P-G / P-U / P-U | も gives an additive-agent reading: the speaker will also go. Grammatical and natural when another person or comparison group is salient. The additive antecedent is not fully specified. |

### 4.5 Verb Forms

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| VF-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Neutral-polite non-past baseline, appropriate to the defined ordinary conversation. Shared baseline only. |
| VF-02 | 明日、学校に行く。 | P-G / P-U / P-U / P-G | Plain non-past is grammatical and expresses the same broad future plan under the right temporal context. It changes register/relationship expectations; the baseline specifies neutral-polite Japanese. |
| VF-03 | 明日、学校に行きました。 | P-G / P-U / P-U / P-U | Past morphology is grammatical, but 明日 conflicts with ordinary present-time reference to tomorrow. A past narrative viewpoint or shifted deictic center could license it; that viewpoint is not defined. |
| VF-04 | 明日、学校に行った。 | P-G / P-U / P-U / P-U | Plain past has the same temporal-reference issue as VF-03 and also changes register. It may be interpretable under a shifted/past narrative viewpoint, but the current context does not establish one. |
| VF-05 | 明日、学校に行きません。 | P-G / P-G / P-U / P-U | Polite negative is grammatically well formed and natural in a suitable neutral-polite context. It negates the proposition rather than affirming the baseline plan. |
| VF-06 | 明日、学校に行かない。 | P-G / P-G / P-U / P-U | Plain negative is grammatically well formed and natural in an appropriate casual context. It changes both polarity and register relative to the baseline. |
| VF-07 | 明日、学校に行きましょう。 | P-G / P-G / P-U / P-U | ましょう is a grammatical proposal/invitation form, not a simple report of the speaker's individual plan. It is typically an invitation or proposal for joint action; some contexts may allow a speaker-intent reading. Reviewer to confirm. |
| VF-08 | 明日、学校に行けます。 | P-G / P-G / P-U / P-U | Potential form is grammatical and can express ability, permission, or feasibility. It does not simply assert that the speaker will go. |
| VF-09 | 明日、学校に行って。 | P-G / P-U / P-U / P-U | The te-form can function as a casual request/command or as a connective form awaiting continuation. Punctuation alone does not decide which reading is intended. |

### 4.6 Punctuation

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| PU-01 | 明日、学校に行きます。 | P-G / P-G / P-G / P-G | Baseline punctuation control. Shared baseline only. |
| PU-02 | 明日学校に行きます。 | P-G / P-G / P-G / P-G | Omission of the comma does not alter lexical/particle structure or basic proposition. Japanese comma placement is flexible and often depends on readability/style; it is not a Grammar error by itself. |
| PU-03 | 明日、学校に行きます | P-G / P-U / P-G / P-G | Omission of terminal punctuation is compatible with informal messages, headings, and some display styles. Naturalness depends on writing medium/style; the underlying sentence and proposition remain intact. |
| PU-04 | 明日、学校に行きます！ | P-G / P-U / P-U / P-U | Exclamation adds expressive emphasis or affect. The clause remains grammatical, but pragmatic force and naturalness depend on speaker stance and situation. |
| PU-05 | 明日、学校に行きます？ | P-G / P-U / P-U / P-U | A question mark can mark a question/confirmation reading in writing even though the predicate is declarative in form. Intonation and discourse determine whether this is a genuine question, surprised echo, or confirmation request. |
| PU-06 | 明日。学校に行きます。 | P-U / P-U / P-U / P-U | The first segment 明日。 is a fragment unless it is a contextually licensed answer/afterthought. The second sentence is complete. Review the two-sentence discourse together. |
| PU-07 | 行きます。明日に、 | P-U / P-U / P-U / P-U | Combines changed lexical order, sentence segmentation, a detached temporal phrase, and a trailing comma. 明日に、 strongly suggests an unfinished continuation or fragment. Source state is COMPLETE, but that classification requires review against the construction contract. |

### 4.7 Incomplete / Malformed

| ID | Candidate | G/N/C/M | Preliminary linguistic observation |
|---|---|---|---|
| IM-01 | 明日、学校に | P-NE / P-NE / P-NE / P-NE | Explicitly INCOMPLETE because the predicate is absent under the pilot construction contract. Not a completed incorrect sentence; no negative language judgment. |
| IM-02 | 明日、行きます。 | P-G / P-G / P-U / P-U | Complete, grammatical sentence; Japanese can omit a recoverable destination. Whether it communicates the salient school destination depends on discourse recovery. Omission is not automatic incompleteness or a Grammar error. |
| IM-03 | 学校に行きます。 | P-G / P-G / P-U / P-U | Complete, grammatical sentence; the time expression is omitted. Whether it answers the current tomorrow-plan question depends on discourse. Omission does not make it incomplete. |
| IM-04 | 明日、学校 | P-NE / P-NE / P-NE / P-NE | Explicitly INCOMPLETE under the pilot construction contract: no predicate and no completed destination relation. Do not grade it as an incorrect completed sentence. |
| IM-05 | 明日、に学校行きます。 | P-U / P-U / P-U / P-U | Particle occurrence has no resolved host in the fixture, and the surface places に before 学校 after a comma. Do not infer or repair its host. Structural uncertainty blocks a reliable linguistic decision. |
| IM-06 | 明日、学校にに行きます。 | P-U / P-U / P-U / P-U | Duplicate に occurrences must remain distinct. The surface is strongly anomalous in ordinary standard Japanese, but a runtime negative requires a reviewed corrective record and precise dimension rationale. Do not deduplicate or auto-correct. |
| IM-07 | 明日、学校に行きます、 | P-G / P-U / P-U / P-G | The clause before the final comma is grammatically complete and preserves the baseline proposition. The trailing comma signals continuation or an unfinished written sequence, so Naturalness and Context depend on whether more text was intended. |
| IM-08 | 学校行きます、明日に。 | P-U / P-U / P-U / P-U | Omission of に after 学校 may occur in colloquial speech, but register and construction must be established. Final 明日に is a detached temporal afterthought and is marked; punctuation, omitted relation, and discourse repair interact. |

## 5. Cross-case findings and review blockers

### 5.1 Context profiles are not evidence-ready

Only CTX-SCHOOL-PLAN-01 and INTENT-INFORM-PLAN-01 are fully defined in the specification. Most variant profiles are scope prompts with null speaker, listener, setting, or register fields. A scope prompt can guide a reviewer but cannot support approved evidence by itself.

Before a context-dependent case is approved, complete speaker/listener roles, setting and relationship, discourse topic and presuppositions, register, target interpretation, speech act/discourse function, and explicit exclusions.

### 5.2 Candidate-specific issues requiring explicit resolution

1. **PM-06 (明日、学校が行きます。):** the surface marks 学校 as subject/agent. The assigned focus-identification profile concerns identifying who goes, but the candidate does not say 私が. Confirm this is intentional; do not silently rewrite the candidate.
2. **TE-02 (明日に学校に行きます。):** distinguish a marked temporal に construction from an absolute prohibition. Avoid a universal “明日 never takes に” rule.
3. **VF-03 / VF-04:** define whether the temporal reference is ordinary present-time 明日 or a shifted/past narrative viewpoint.
4. **PU-06:** define whether 明日。 is a fragment, answer to a prior question, or separate discourse unit.
5. **PU-07:** source construction state is COMPLETE although the surface ends with 明日に、 after a sentence boundary. Reconcile this with the construction-state contract before S5; this ledger does not mutate the source state.
6. **IM-05:** preserve unresolved particle-host identity. No adapter or reviewer may infer a host from adjacency.
7. **IM-06:** preserve both に occurrences. Any future negative decision must be explicit, dimension-scoped, and supported by reviewed corrective evidence.
8. **IM-07:** distinguish a complete clause from an unfinished conversational/written turn.
9. **IM-08:** define colloquial register and intended afterthought reading before assessing naturalness or equivalence.

### 5.3 Baseline identity

WO-01, PM-01, TE-01, TS-01, VF-01, and PU-01 refer to the single shared baseline control BASE-CTRL-01. PM-08 is a separate representation-equivalence control referencing the same baseline. These rows must not become multiple independent positive evidence records for the same answer.

### 5.4 Tile-mode parity

All linguistic dispositions apply to the logical candidate, not separately to ATTACHED and SEPARATE. Once normalized construction, context, intent, and evidence are identical, the language decision must be identical in both modes. Tile mode must not be used as a linguistic feature.

## 6. S4 acceptance checklist

This draft does **not** pass the S4 linguistic-review exit gate yet. The following remain required:

- [ ] Independent qualified Japanese-language review of all 50 logical cases.
- [ ] Explicit review provenance (reviewer identity/role, date, method, and review version) stored outside runtime evidence until approved.
- [ ] Complete context and intent definitions for each case that needs a distinct reading.
- [ ] Resolution or explicit retention as unverified of all blockers in Section 5.2.
- [ ] Independent outcomes for all four dimensions, with a reason for each non-default outcome.
- [ ] Any ACCEPTABLE or NEEDS_IMPROVEMENT proposal supported by reviewed evidence and dimension-specific rationale; no no-match fallback.
- [ ] Evidence IDs remain empty and player-facing eligibility remains false until a separate evidence-approval step.
- [ ] ATTACHED/SEPARATE parity checked at the logical-candidate level.
- [ ] Supplemental TF fixtures remain structural-only and outside linguistic grading.
- [ ] Review data validated against a closed schema and checked for complete 50-case coverage before S5.

## 7. Recommended next work after this draft

1. Obtain independent Japanese-language review of this ledger, prioritizing the nine blockers in Section 5.2.
2. Finalize context/intent profiles and candidate scope; cases that cannot be scoped remain P-U.
3. Record reviewer-approved outcomes in a separate, versioned S4 review artifact. Do not overwrite S2 or the S3 generated output.
4. Only after S4 review is accepted, design S5 evaluation regression cases from approved evidence. Do not begin S5 by treating these preliminary hypotheses as runtime decisions.

**Current result:** a first-pass, 50-case linguistic review ledger has been prepared. It is a review aid, not an approved linguistic evidence dataset and not authorization for runtime integration.
## 8. Wording amendment trace

The following wording-only amendments were applied from **S4 Preliminary Ledger — Wording Amendments v0.1** after comparison with the exact ledger text. They refine the preliminary observations; they do not change any candidate, source fixture, context profile, construction state, or disposition.

| Amendment | Ledger rows | Change recorded | Disposition impact |
|---|---|---|---|
| A-1 | VF-07 | Softens the categorical joint-action claim: ましょう is typically an invitation/proposal for joint action, while some contexts may permit a speaker-intent reading; reviewer confirmation remains required. | None; remains P-G / P-G / P-U / P-U. |
| A-2 | PM-02 | Removes the fixed endpoint-versus-direction characterization of に and へ; records that the nuance distinction is discussed but not settled and requires review for the target nuance. | None; remains P-G / P-G / P-U / P-U. |
| A-3 | WO-03, WO-04, WO-05 | Adds S17–S19 as background for discourse-driven post-predicate elements in spoken Japanese. Explicitly states that this does not establish the naturalness of the specific candidates; WO-05 also notes that the exact verb-first, two-trailing-element form is not covered. | None; each remains P-U / P-U / P-U / P-U. |
| A-4 | TE-02 | Retains the existing qualified observation and adds that S10–S12 describe に as not required with relative time words and potentially disfavored by deictic properties, as a tendency rather than a prohibition. | None; remains P-U / P-U / P-U / P-U. |

### Amendment safeguards

- The source-check codes SUP / PART / NSF / PRJ describe source coverage only; they are not linguistic grades or evidence approvals.
- The companion Source Check v0.1.2 reclassifies PM-03 from SUP to PART. That source-coverage correction is not part of these wording amendments and does not alter this ledger's PM-03 observation or its P-U / P-U / P-U / P-U disposition.
- No G/N/C/M disposition changed anywhere in the 50-case ledger.
- No evidence ID, accepted answer, reviewed alternative, corrective case, player-facing eligibility, or runtime outcome was created or approved.
- The amendments do not resolve the nine blockers in Section 5.2. Those remain open for independent qualified review or explicit retention as unverified.
- S17–S19 and S10–S12 are cited as source-check references only. Their inclusion here does not imply that the underlying sources have been independently re-reviewed or that they certify the exact candidate strings.
