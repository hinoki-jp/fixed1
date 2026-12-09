# Variation Corpus Specification — Pilot v1

**Status:** Draft specification; documentation only  
**Base sentence:** 明日、学校に行きます。  
**Corpus ID:** `variation-pilot-v1`  
**Tile modes:** `ATTACHED` and `SEPARATE`  
**Scope:** Word Order, Particle Mutation, Time Expression, Topic / Subject, Verb Forms, Punctuation, Incomplete / Malformed  
**Runtime changes:** None authorized or included

## 1. Purpose

This specification defines a reproducible pilot corpus for testing Japanese sentence-construction variations and the evaluation system that receives them.

The corpus has two independent layers:

1. **Generation coverage:** enumerate controlled transformations and record exactly how each candidate was produced.
2. **Linguistic evaluation:** attach reviewed, scoped evidence and expected dimension-level outcomes only after linguistic review.

A generated candidate is not an accepted answer. A permutation is not automatically grammatical, natural, contextually suitable, or semantically equivalent. The generator must never approve candidates or create negative evidence.

## 2. Non-negotiable principles

- Evaluate Grammar, Naturalness, Context, and Meaning independently.
- Keep the four dimensions equally visible; do not collapse them into a single correctness score.
- Distinguish incorrect, unverified, and not evaluated.
- Absence of a matching answer is not evidence of incorrectness.
- Incomplete construction is not automatically an incorrect completed sentence.
- Preserve the player's ability to continue after selecting a questionable tile; do not auto-correct or force restart.
- Evaluate on Submit, not after each tile selection.
- The same normalized Japanese construction must receive the same language decision in both tile modes.
- Tile representation must not erase semantic particle attachment or sentence segmentation.
- Every candidate must retain its transformation trace, context/intent scope, and dataset version.
- Do not change C1 public contracts, Scenario Schema, Game Session, Sentence Reconstructor, Sentence Engine, UI, or `app.py` as part of this specification.

## 3. Base scenario and normalized structure

Base surface text:

> 明日、学校に行きます。

Working interpretation: “I will go to school tomorrow.” The subject is omitted and recovered from context.

| Element | Role | Attached mode | Separate mode |
|---|---|---|---|
| 明日 | Time expression | 明日 | 明日 |
| 学校 | Destination noun | 学校に | 学校 |
| に | Destination particle | Included in 学校に | に |
| 行きます | Movement verb, polite non-past | 行きます | 行きます |
| 、。 | Punctuation | Surface-text metadata | Surface-text metadata |

The base semantic structure is a working scenario representation, not a universal parse for every transformed sentence.

### 3.1 Tile modes

- `ATTACHED`: a particle is packaged with its host word (for example, `学校に`).
- `SEPARATE`: the host word and particle are distinct selectable tiles (for example, `学校` + `に`).

Both modes must normalize into a common semantic representation that preserves:
- ordered token occurrences;
- lexical token identity;
- particle identity and its host/slot assignment;
- sentence boundaries and punctuation;
- construction completeness.

Do not normalize away an incorrect attachment. Do not assume that adjacency alone proves semantic attachment.

## 4. Outcome vocabulary

### 4.1 Dimension statuses

| Status | Meaning |
|---|---|
| `GOOD` | Reviewed evidence supports the target standard for this dimension and scope. |
| `ACCEPTABLE` | Reviewed evidence explicitly permits the construction with a documented limitation or preference difference. |
| `NEEDS_IMPROVEMENT` | Reviewed corrective evidence establishes a specific shortcoming in this dimension. |
| `UNVERIFIED` | Evidence is absent, unreviewed, ambiguous, disputed, or out of scope. |
| `NOT_EVALUATED` | No language judgment was attempted, such as an incomplete construction under the current submission contract. |

`UNVERIFIED` and `NOT_EVALUATED` are epistemic/workflow states, not low grades.

### 4.2 Evidence lifecycle

| Evidence status | Meaning |
|---|---|
| `DRAFT` | Authoring only; not eligible for player-facing decisions. |
| `NEEDS_REVIEW` | Awaiting linguistic review. |
| `APPROVED_VERIFIED` | Approved and verified for its stated scope. |
| `REJECTED` | Reviewed and rejected; not eligible as positive evidence. |
| `UNVERIFIED_CANDIDATE` | Candidate retained for diagnostics/review only. |

Approval and verification are separate properties in the runtime evidence contract. The combined label above is shorthand for the state required before a record can support a positive or negative player-facing judgment.

### 4.3 Four-dimension notation

All matrix rows list outcomes in this order: **G / N / C / M**.

- `U` = `UNVERIFIED`
- `NE` = `NOT_EVALUATED`
- `Gd` = `GOOD`

For all unreviewed complete candidates, the safe expected runtime outcome is `U/U/U/U` until approved evidence exists. This is deliberate: the specification does not pretend that linguistic review has already happened.

For a construction classified as incomplete and not eligible for judgment, the expected outcome is `NE/NE/NE/NE`. Context may be recorded as a reviewer note, but no dimension should be graded under the incomplete-submission rule.

## 5. Pilot Variation Matrix

There are 50 logical cases. Each logical case is instantiated in both tile modes, giving 100 mode-specific test instances before additional interaction and regression tests.

### 5.1 Word Order (WO) — 6 cases

| ID | Candidate surface text / normalized order | Expected G/N/C/M | Review focus |
|---|---|---|---|
| WO-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Baseline control |
| WO-02 | 学校に明日行きます。 | U/U/U/U | Scrutinize information structure and naturalness; compare meaning to baseline |
| WO-03 | 学校に行きます、明日。 | U/U/U/U | Sentence-final time phrase, prosody/register, punctuation |
| WO-04 | 明日行きます、学校に。 | U/U/U/U | Whether the final fragment is licensed by context/prosody |
| WO-05 | 行きます、明日、学校に。 | U/U/U/U | Strongly marked order; do not accept solely because all tiles are present |
| WO-06 | 学校に、明日、行きます。 | U/U/U/U | Punctuation/prosody and information structure |

* Baseline GOOD is valid only if the actual scenario has approved, verified evidence for all four dimensions. Otherwise baseline outcomes must also remain UNVERIFIED.

### 5.2 Particle Mutation (PM) — 8 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| PM-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Baseline destination marking |
| PM-02 | 明日、学校へ行きます。 | U/U/U/U | Destination `へ`; compare nuance and scenario target with `に` |
| PM-03 | 明日、学校で行きます。 | U/U/U/U | `で` marks an action location; determine whether an action predicate/context is missing or intended |
| PM-04 | 明日、学校を行きます。 | U/U/U/U | Do not equate `を` with destination `に`; review lexical/path construction |
| PM-05 | 明日、学校は行きます。 | U/U/U/U | Topic/contrast reading; possible omitted material and context dependence |
| PM-06 | 明日、学校が行きます。 | U/U/U/U | Subject/agent interpretation changes; semantic role and intended meaning |
| PM-07 | 明日、学校にも行きます。 | U/U/U/U | Additive meaning of `も`; presupposed/additional destination |
| PM-08 | Same construction as PM-01, represented with separate particle tile | Gd/Gd/Gd/Gd* | Representation equivalence control; not a new linguistic alternative |

* Subject to verified baseline evidence.

### 5.3 Time Expression (TE) — 6 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| TE-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Baseline time expression |
| TE-02 | 明日に学校に行きます。 | U/U/U/U | `明日` commonly occurs without `に`; do not declare universally impossible without scope review |
| TE-03 | 明日は学校に行きます。 | U/U/U/U | Topic/contrast function of `は` |
| TE-04 | 明日も学校に行きます。 | U/U/U/U | Additive meaning of `も`; what prior event/group is presupposed |
| TE-05 | 明日には学校に行きます。 | U/U/U/U | Combined temporal/topic or contrastive nuance; context dependence |
| TE-06 | 明日から学校に行きます。 | U/U/U/U | Starting point meaning; not equivalent to a one-time “tomorrow” reading |

### 5.4 Topic / Subject (TS) — 6 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| TS-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Subject omission baseline |
| TS-02 | 明日、私は学校に行きます。 | U/U/U/U | Explicit topic; discourse appropriateness |
| TS-03 | 明日、私が学校に行きます。 | U/U/U/U | Focus/identification reading of `が` |
| TS-04 | 私は明日、学校に行きます。 | U/U/U/U | Topic placement and discourse flow |
| TS-05 | 私が明日、学校に行きます。 | U/U/U/U | Subject focus and contrast |
| TS-06 | 明日、私も学校に行きます。 | U/U/U/U | Additive subject; requires a relevant comparison/set |

### 5.5 Verb Forms (VF) — 9 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| VF-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Polite non-past baseline |
| VF-02 | 明日、学校に行く。 | U/U/U/U | Plain non-past; register and interlocutor |
| VF-03 | 明日、学校に行きました。 | U/U/U/U | Past form conflicts with ordinary future-time reading; review temporal interpretation |
| VF-04 | 明日、学校に行った。 | U/U/U/U | Plain past form and temporal conflict |
| VF-05 | 明日、学校に行きません。 | U/U/U/U | Polite negative; meaning changes |
| VF-06 | 明日、学校に行かない。 | U/U/U/U | Plain negative; meaning/register changes |
| VF-07 | 明日、学校に行きましょう。 | U/U/U/U | Invitation/proposal; speech act changes |
| VF-08 | 明日、学校に行けます。 | U/U/U/U | Ability/possibility meaning; context required |
| VF-09 | 明日、学校に行って。 | U/U/U/U | Te-form fragment/request/continuation; discourse context required |

### 5.6 Punctuation (PU) — 7 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| PU-01 | 明日、学校に行きます。 | Gd/Gd/Gd/Gd* | Baseline punctuation |
| PU-02 | 明日学校に行きます。 | U/U/U/U | Comma omission; separate orthographic/style judgment from syntax |
| PU-03 | 明日、学校に行きます | U/U/U/U | Missing terminal punctuation; surface convention vs language structure |
| PU-04 | 明日、学校に行きます！ | U/U/U/U | Exclamation and pragmatic force |
| PU-05 | 明日、学校に行きます？ | U/U/U/U | Question mark changes speech act/intonation |
| PU-06 | 明日。学校に行きます。 | U/U/U/U | Two sentence segments; first segment may be fragmentary |
| PU-07 | 行きます。明日に学校に、 | U/U/U/U | Two segments and trailing fragment; preserve sentence segmentation |

Punctuation is not a token-order mutation. Store sentence segmentation and punctuation independently from lexical token sequence.

### 5.7 Incomplete / Malformed (IM) — 8 cases

| ID | Candidate | Expected G/N/C/M | Review focus |
|---|---|---|---|
| IM-01 | 明日、学校に | NE/NE/NE/NE | Missing predicate; incomplete construction |
| IM-02 | 明日、行きます。 | U/U/U/U | Complete in some contexts; destination omitted relative to base |
| IM-03 | 学校に行きます。 | U/U/U/U | Complete sentence; time omitted relative to base |
| IM-04 | 明日、学校 | NE/NE/NE/NE | Missing particle/predicate; incomplete |
| IM-05 | 明日、に学校行きます。 | U/U/U/U | Particle placement and missing/omitted relation; candidate requires review |
| IM-06 | 明日、学校にに行きます。 | U/U/U/U | Duplicate particle; verify whether any context can license surface sequence (do not guess) |
| IM-07 | 明日、学校に行きます、 | U/U/U/U | Trailing punctuation; distinguish complete spoken clause from malformed written surface |
| IM-08 | 学校行きます、明日に。 | U/U/U/U | Possible colloquial particle omission plus marked time placement; context/register review |

Important: IM-02 and IM-03 are not automatically incomplete. They may be complete Japanese sentences, even though they omit information present in the base scenario. Their semantic equivalence to the base must be evaluated separately.

## 6. Two-mode expansion and equivalence tests

Every logical case is instantiated in both modes:

- `<ID>-A`: `ATTACHED`
- `<ID>-S`: `SEPARATE`

For each pair, assert:

1. The tile inventory expresses the same intended lexical and grammatical material.
2. Normalization yields equivalent token occurrences and particle-host assignments where the construction is equivalent.
3. Surface text is identical when tile order and punctuation are identical.
4. The language decision is identical for the same normalized submission, evidence set, context, intent, policy version, and dataset version.
5. A malformed or semantically different attachment remains different after normalization.
6. Missing or duplicate particles are represented explicitly; normalization must not silently repair them.

The two-mode test count is 50 × 2 = **100 mode-specific instances**. This excludes additional interaction sequences and regression tests.

## 7. Additional test layers

These tests supplement, rather than inflate, the 50 logical variation cases.

| Layer ID | Coverage | Required assertions |
|---|---|---|
| TL-01 Token occurrence identity | Repeated identical lexical tokens or particles | Each occurrence remains distinguishable; no accidental set-based deduplication |
| TL-02 Particle attachment | Move a particle between possible hosts | Host/slot assignment is explicit and preserved |
| TL-03 Construction state | Empty, partial, complete, extra tile, missing tile | State is distinct from linguistic correctness |
| TL-04 Submit lifecycle | Select, reorder, submit, revise, submit again | Evaluation occurs on Submit; no forced restart or auto-correction |
| TL-05 Mode parity | Same normalized answer in both tile modes | Same language decision and evidence references |
| TL-06 Context / intent scope | Same surface form under different contexts | Evidence cannot leak across out-of-scope context/intent |
| TL-07 Challenge / Guided | Same construction and evidence | Same underlying decision; different permitted presentation only |
| TL-08 Version reproducibility | Re-run with changed policy/dataset versions | Results retain exact versions; old results are not silently rewritten |

## 8. Corpus record schema (logical specification)

This is a conceptual data contract, not an instruction to implement a runtime model in this phase.

| Field | Required | Description |
|---|---:|---|
| `variation_id` | Yes | Stable logical ID, e.g. `WO-02` |
| `instance_id` | Yes | Stable mode-specific ID, e.g. `WO-02-S` |
| `base_scenario_id` | Yes | Scenario identifier |
| `corpus_id` | Yes | `variation-pilot-v1` |
| `transformation_type` | Yes | One of the seven groups |
| `transformation_trace` | Yes | Ordered, auditable list of transformations |
| `tile_mode` | Yes | `ATTACHED` or `SEPARATE` |
| `token_occurrences` | Yes | Ordered token occurrences with stable occurrence identity |
| `particle_assignments` | Yes | Particle-to-host/slot relationships |
| `sentence_segments` | Yes | Sentence boundaries and segment order |
| `punctuation` | Yes | Punctuation tokens/positions, separately represented |
| `surface_text` | Yes | Rendered construction |
| `context_id` | Yes | Explicit context scope; may be pending review |
| `intent_id` | Yes | Explicit communicative intent scope; may be pending review |
| `expected_dimensions` | Yes | Four dimension-level expectations; U until reviewed, NE for ineligible incomplete cases |
| `evidence_ids` | Yes | Empty until evidence exists; never fabricate IDs |
| `review_status` | Yes | Draft / Needs Review / Approved / Rejected |
| `submission_state` | Yes | Empty / Incomplete / Complete / Invalid-structure, as defined by contract |
| `dataset_version` | Yes | Immutable corpus/evidence dataset version |

The eventual serialization format and field names must be reconciled with the C2 evidence contracts before implementation. This table does not authorize changes to C1 input models.

## 9. Linguistic review protocol

Each candidate must be reviewed independently across all four dimensions.

Reviewer record should answer:

- **Grammar:** Is the construction structurally licensed? Which particle, predicate, agreement, or clause relationship is relevant?
- **Naturalness:** Would a native speaker naturally use this form in the stated register and situation? Is it marked, literary, contrastive, colloquial, or awkward?
- **Context:** What preceding discourse, speaker/listener relationship, setting, or presupposition is required?
- **Meaning:** What proposition or speech act does it express? Does it preserve, narrow, broaden, contradict, or omit the base meaning?

Review outcomes must include:
- dimension status;
- evidence rationale;
- context/intent scope;
- reviewer and source provenance;
- review status and evidence verification status;
- feedback reference, if any;
- dataset version.

If a reviewer cannot decide, retain `UNVERIFIED`. Do not force consensus by converting uncertainty into a negative case.

## 10. Evidence requirements

Use the existing C2 evidence-family concepts:

- `ACCEPTED_ANSWER`
- `REVIEWED_ALTERNATIVE`
- `REVIEWED_CASE`
- `NEGATIVE_CASE`
- `UNVERIFIED_CANDIDATE`

Rules:

1. `ACCEPTED_ANSWER` requires explicit approval and verification for its scenario and dimensions.
2. `REVIEWED_ALTERNATIVE` must record why the alternative is acceptable and which meaning/context scope it covers.
3. `REVIEWED_CASE` should be used for marked, context-dependent, or dimension-mixed examples.
4. `NEGATIVE_CASE` must state the exact issue and affected dimension; it cannot be inferred from no-match.
5. `UNVERIFIED_CANDIDATE` is diagnostic/review-only and cannot generate grades or feedback.
6. Evidence must be scoped by scenario, context, intent, and dimension as applicable.
7. Conflicting equally scoped approved evidence must produce an explicit conflict and `UNVERIFIED` until resolved.
8. A decision's feedback references must be drawn only from evidence supporting that decision and dimension.

## 11. Acceptance criteria

### Gate G1 — Coverage
- All 7 variation groups are represented.
- All 50 logical IDs are unique and traceable.
- Each logical case has both tile-mode instances (100 total).
- Every candidate has a transformation trace and declared review focus.

### Gate G2 — Linguistic review discipline
- No generated candidate is automatically approved.
- All player-facing GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT outcomes have approved, verified, dimension-scoped evidence.
- Negative evidence includes a specific reviewed reason.
- Context-dependent forms declare their required context/intent scope.
- Unresolved cases remain UNVERIFIED.

### Gate G3 — Four-dimension isolation
- Every result contains exactly the four canonical dimensions.
- Each dimension has independent status, evidence IDs, rationale, and feedback references.
- A status in one dimension cannot silently determine another dimension.

### Gate G4 — Incomplete safety
- IM-01 and IM-04 are not graded as incorrect while incomplete.
- IM-02 and IM-03 are not mislabeled incomplete merely because they differ from the base.
- Incomplete construction remains editable and does not force restart or auto-correction.

### Gate G5 — Unknown safety
- No-match never implies NEEDS_IMPROVEMENT.
- Unverified candidates never produce player-facing quality grades or feedback.
- Missing, conflicting, or out-of-scope evidence yields UNVERIFIED.

### Gate G6 — Tile-mode parity
- Equivalent normalized submissions in ATTACHED and SEPARATE modes produce equivalent language decisions.
- Incorrect attachment, missing particle, and duplicate particle are not silently normalized away.
- Surface text and punctuation are preserved.

### Gate G7 — Reproducibility and regression
- Every result records policy and evidence dataset versions.
- Context/intent and dimension scope are checked before evidence is applied.
- Historical results are immutable; re-evaluation creates a new result.
- Existing C1 and C2.1 tests remain unchanged unless a separately reviewed compatibility change is approved.

## 12. Execution plan and exit criteria

| Step | Work | Exit criteria |
|---|---|---|
| S1 | Approve this corpus specification | IDs, scope, semantics, and acceptance gates reviewed |
| S2 | Build a data-only corpus fixture | 50 logical cases / 100 mode instances validate structurally |
| S3 | Build deterministic variation generator | Generator reproduces candidates and transformation traces; emits no grades |
| S4 | Linguistic review | Each candidate has reviewed dimension outcomes or remains explicitly unverified |
| S5 | Evaluation regression matrix | Evidence/policy produce expected dimension decisions; conflicts and no-match are safe |
| S6 | Game integration proposal | Compatibility impact documented before any runtime changes |

Do not begin S2 until the specification is accepted. Do not begin runtime integration until S4 and S5 are complete and the C1/C2 compatibility boundary is reviewed.

## 13. Non-goals

This pilot does not attempt to enumerate all possible Japanese sentences. It exhaustively covers the declared transformations and cases for this single base scenario. It does not authorize:

- LLM/AI grading or external APIs;
- fuzzy similarity as a correctness oracle;
- automatic promotion of generated candidates;
- automatic negative evidence;
- changes to the Game Session, Sentence Reconstructor, Sentence Engine, Scenario Schema, UI, or `app.py`;
- migration of existing scenario data;
- a global Japanese grammar or naturalness engine.

## 14. Known limitations and follow-up

- The 50 cases are a controlled pilot, not a complete Japanese grammar test suite.
- Some candidate forms require native-speaker review with explicit context and register.
- The baseline's four GOOD outcomes are conditional on real approved/verified scenario evidence.
- Duplicate-token occurrence identity may require a later compatible extension to the evaluation input contract; this specification records the requirement but does not implement it.
- The corpus schema is logical and must be mapped to the existing C2 contracts only after compatibility review.

**Current completion state:** specification draft prepared; no runtime code changed; no tests claimed or run.
