# Language Evaluation: Changeable Policy & Decision Contract

**Status:** Phase C2 design handoff  
**Baseline commit:** `bbec721052cabc65b779c5506d3cfbd402a094fd`  
**Scope:** Language Evaluation only. This document does not authorize changes to Game Session, Sentence Reconstructor, Sentence Engine, Scenario gameplay flow, or UI.

## 1. Non-negotiable design principle

Player evaluation is revisable by design. A judgment made today must be replaceable when linguistic evidence, expert review, scenario context, or evaluation policy changes. Updating a policy or evidence dataset must not require rewriting the Game Engine, Sentence Reconstructor, or the evaluation input contract.

The system must preserve the distinction between:

- **Incorrect:** positive, reviewed evidence supports that the construction violates a relevant criterion.
- **Unverified:** available evidence is insufficient, incomplete, ambiguous, disputed, or not yet reviewed.
- **Not evaluated:** no language judgment was attempted (for example, an incomplete construction under the current game contract).

Never convert absence of a matching accepted answer into proof that a player's Japanese is wrong.

## 2. Current C1 baseline and gaps

The C1 implementation already provides useful seams:

- `LanguageEvaluationEngine` orchestrates matching and delegates judgment to an injected `EvaluationPolicy`.
- `HybridEvaluationPolicy` is separate from orchestration and exposes policy/evidence version identifiers.
- `EvaluationInput` is immutable and independent of GameSession mutation.
- Results are immutable, carry four stable dimensions (grammar, naturalness, context, meaning), and serialize policy and evidence versions.
- Exact matching ignores UI tile identity and compares ordered token IDs plus semantic particle assignments.

The following are deliberate C1 limitations, not grounds for silently changing current behavior:

1. C1 only matches `accepted_answers` and `unverified_answers`; `REVIEWED_CASE_MATCH` exists in the enum but has no evidence path yet.
2. The current policy can emit `GOOD` or `UNVERIFIED`; `ACCEPTABLE` and `NEEDS_IMPROVEMENT` exist in the status enum but have no policy rules.
3. Scenario evaluation metadata currently supports only `verified` / `unverified`.
4. Exact structural matching cannot recognize an unlisted but linguistically valid alternative.
5. The engine currently returns no feedback items.
6. Duplicate token occurrences are intentionally not matched because the current token/particle contract has no occurrence identity.

Do not treat these limitations as reasons to relax evidence requirements.

## 3. Responsibility boundaries

Keep the following responsibilities separate:

| Component | Responsibility | Must not do |
|---|---|---|
| Evaluation contract | Normalize and validate the submitted construction and progress snapshot | Assign language grades or infer linguistic correctness |
| Evidence collectors / matchers | Find applicable evidence and explain how it matched | Decide GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT |
| Evidence model | Carry provenance, review state, scope, dimension relevance, and match details | Contain policy-specific final judgments |
| Evaluation policy | Interpret evidence and produce per-dimension decisions | Read UI state, mutate a session, or perform hidden language guesses |
| Evaluation engine | Coordinate input, evidence collection, policy selection, and result assembly | Hard-code status thresholds or linguistic rules |
| Result contract | Return stable, serializable outcomes with provenance and versions | Depend on UI presentation |
| Feedback resolver | Resolve reviewed feedback references for each decision | Change the underlying decision |

The current `EvaluationPolicy` Protocol and constructor injection should remain the extension point. Future policies must be swappable without changing the engine's public evaluation call.

## 4. Status semantics

Statuses are dimension-level outcomes, not whole-answer labels. A single submission may be GOOD in Grammar, ACCEPTABLE in Naturalness, GOOD in Context, and UNVERIFIED in Meaning.

| Status | Required meaning | Minimum evidence requirement |
|---|---|---|
| `GOOD` | The construction meets the relevant dimension's target standard for this context | Explicitly approved evidence that supports this dimension and this context |
| `ACCEPTABLE` | The construction is valid and usable for the intended communication, but has a reviewed limitation or is less preferred than the target | Reviewed evidence explicitly authorizing acceptable treatment for this dimension; cannot be inferred merely from a partial match |
| `NEEDS_IMPROVEMENT` | A specific, teachable shortcoming is positively established for this dimension | Reviewed negative/corrective evidence identifying the affected dimension and the reason; never assigned from no-match alone |
| `UNVERIFIED` | The system cannot responsibly determine the dimension outcome | Default for missing, unapproved, conflicting, ambiguous, or out-of-scope evidence |
| `NOT_EVALUATED` | No judgment was made | Incomplete/not-submitted/unsupported construction state; distinguish from a completed but unverified attempt |

### Rules

- `UNVERIFIED` is not a low score and must not be counted as failure.
- `NOT_EVALUATED` is not a language judgment.
- `ACCEPTABLE` is not a synonym for “close enough” and must not be awarded by fuzzy similarity.
- `NEEDS_IMPROVEMENT` requires a specific supported reason; it is not the fallback for unmatched answers.
- A policy may define additional statuses in the future, but each new status must have documented semantics, UI-safe meaning, aggregation behavior, and migration/serialization rules before use.
- Do not assume a single universal ordering of statuses. In particular, UNVERIFIED and NOT_EVALUATED are epistemic states, not points on a quality scale.

## 5. Evidence model required for C2

C2 should introduce an explicit evidence abstraction rather than adding more hard-coded branches to the policy. Each evidence record should have, at minimum:

- `evidence_id`: stable unique identifier.
- `evidence_type`: accepted answer, reviewed alternative, reviewed case, negative/corrective case, or other explicitly supported type.
- `scenario_scope`: scenario ID and any relevant context/intent scope.
- `dimension_scope`: one or more of grammar, naturalness, context, meaning.
- `review_status`: draft, needs_review, approved, rejected (reuse the existing vocabulary where possible).
- `evidence_status`: verified / unverified or a clearly documented equivalent; keep distinct from review status.
- `match_method`: exact structural, explicit reviewed-case match, or another named deterministic method.
- `matched_submission_facts`: the token order, semantic particle assignments, and other normalized facts actually used.
- `rationale`: concise reviewer-authored explanation.
- `feedback_refs`: optional references to approved dimension-specific feedback.
- `source/version`: evidence dataset version and provenance.

Evidence must be immutable within a single evaluation run. Corrections create a new evidence revision or dataset version; they must not silently rewrite the provenance of an old result.

### Evidence families

1. **Accepted answer:** explicitly approved construction. May support GOOD, or another status only if the evidence explicitly encodes that decision per dimension.
2. **Reviewed alternative:** linguistically valid alternative not necessarily identical in wording/order to a canonical answer. Must be reviewed and scoped; should support multiple valid Japanese constructions.
3. **Reviewed case:** a specifically reviewed construction with dimension-level outcomes and rationale. This is the future path for `REVIEWED_CASE_MATCH`.
4. **Negative/corrective case:** a reviewed example of a specific error or limitation. May support NEEDS_IMPROVEMENT only for the dimensions it actually addresses.
5. **Unverified candidate:** useful for diagnostics and reviewer queues only. It must never be promoted to a positive or negative judgment automatically.

## 6. Decision procedure

The policy should evaluate each dimension independently:

1. Validate scenario identity and submission completeness.
2. If the construction is incomplete and the current mode's rules say not to judge it, return NOT_EVALUATED for all dimensions. Do not call it incorrect.
3. Collect all applicable evidence through deterministic matchers.
4. Discard evidence that is rejected, out of scenario/context scope, or not approved for player-facing judgments.
5. For each dimension, consider only evidence whose dimension scope includes that dimension.
6. If approved evidence is conflicting, ambiguous, or cannot be resolved by an explicit policy rule, return UNVERIFIED and expose the conflict for review.
7. If a reviewed case explicitly supports GOOD, ACCEPTABLE, or NEEDS_IMPROVEMENT for that dimension, apply that decision and attach the supporting evidence IDs.
8. If there is no applicable approved evidence, return UNVERIFIED. No-match is not a negative judgment.
9. Resolve feedback only from approved feedback references attached to the decision.
10. Stamp the result with the exact policy version and evidence dataset version used.

No hidden LLM judgment, unreviewed heuristic, string similarity score, or token-order proximity may independently award a status in this phase. A future probabilistic evaluator would require a separate proposal, explicit confidence/abstention behavior, review process, and tests.

## 7. Conflict and precedence rules

C2 must define deterministic conflict handling before implementation. Recommended default:

- Rejected evidence is never player-facing evidence.
- Draft / needs-review / unverified evidence is diagnostic only.
- Approved evidence scoped to the exact scenario and dimension outranks broad generic guidance.
- More specific context evidence may override general evidence only when the policy explicitly defines that precedence.
- Two equally scoped approved records with incompatible outcomes produce UNVERIFIED plus a review-required conflict record; do not choose whichever record happens to appear first.
- Negative evidence must not cancel a positive answer match unless the negative evidence explicitly applies to the same construction, context, and dimension and the conflict rule has been reviewed.
- Dataset order, JSON order, or matcher iteration order must never decide the player's grade.

## 8. Versioning and revisability

Every result must retain:

- `evaluation_policy_version`
- `evidence_dataset_version`
- ideally `evaluation_contract_version` and `evaluator_build_version` in a later compatible result extension
- per-dimension evidence IDs and feedback IDs
- the decision status and explanation

Policy changes and evidence changes are independent:

- New linguistic examples or expert corrections -> new evidence dataset version.
- New thresholds, precedence, or decision interpretation -> new policy version.
- Input shape/meaning changes -> new evaluation contract version.
- Matching algorithm changes -> matcher version, recorded in provenance.

Never silently reinterpret historical results. If historical re-evaluation is introduced later, it must be an explicit operation that produces a new result with new versions while preserving the original result.

Policy selection should eventually be injectable/configurable by a registry or factory keyed by policy version. Do not make the engine import a concrete policy implementation as its only possible policy. Keep a safe explicit default for the prototype.

## 9. Result contract and compatibility

Keep the four dimensions and their stable ordering. Extend the result only additively where possible.

Each dimension result should include:

- status
- evidence IDs
- explanation / rationale
- feedback IDs
- optional machine-readable reason code
- optional conflict/review-needed marker

The overall result should include:

- scenario ID and submission state
- match classification (or a future evidence-resolution classification)
- matched evidence reference(s), not only a single answer ID
- all four dimension results
- policy and evidence versions
- optional evaluator/matcher/contract versions

Avoid making a single overall score the source of truth. If a summary score is later needed, it must be a separately versioned presentation/aggregation policy and must not erase per-dimension uncertainty.

## 10. Challenge and Guided behavior

The underlying language decision should be consistent across Challenge and Guided for the same construction and evidence set. The modes may differ in what feedback, hints, and explanations are shown, but must not silently grade the same Japanese differently.

- Challenge: do not reveal the communicative goal before submission; show only permitted post-submit feedback.
- Guided: may show hints and explanatory support; retries do not mutate evidence or policy.
- Evaluation still occurs on Submit, not after every tile selection.
- Incomplete construction remains non-incorrect under the current progressive-construction principle.

## 11. C2 implementation slices

Implement in this order; keep each slice independently testable.

### C2.1 — Evidence and decision contracts
- Add immutable evidence records and explicit evidence collections.
- Add a per-dimension policy outcome representation.
- Preserve C1 public input contract and adapter.
- Add NOT_EVALUATED as an explicit status only with a compatibility review of serialization and callers.
- Validate evidence IDs, dimensions, review states, provenance, and version strings.

### C2.2 — Reviewed alternatives and reviewed cases
- Add a deterministic matcher for reviewed alternatives/cases.
- Support multiple valid constructions without requiring one canonical token order.
- Do not use fuzzy matching to infer equivalence.
- Preserve exact token/particle semantics until a reviewed alternative explicitly authorizes a different structure.
- Defer duplicate-token occurrence matching until the input contract can represent occurrence identity safely.

### C2.3 — Versioned decision policies
- Implement Hybrid v2 as a new policy, not an in-place semantic rewrite of Hybrid v1.
- Implement GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT / UNVERIFIED / NOT_EVALUATED only where the evidence schema supports them.
- Keep per-dimension outcomes independent.
- Add explicit conflict handling and policy selection.
- Keep Hybrid v1 behavior reproducible for existing tests and historical comparisons.

### C2.4 — Feedback and auditability
- Attach approved dimension-specific feedback by ID.
- Preserve rationale and provenance.
- Ensure unverified candidates never become feedback or player-facing judgments.

### C2.5 — Regression and integration
- Test all existing accepted answers in Challenge and Guided.
- Test unverified and unmatched answers remain non-negative judgments.
- Test reviewed valid alternatives can be accepted even when not canonical exact answers.
- Test each status per dimension and mixed outcomes across dimensions.
- Test conflicts, rejected/draft evidence, missing evidence, context mismatch, and version propagation.
- Test that policy/data changes do not require GameSession, Reconstructor, or UI changes.
- Run the full test suite and report actual results; do not infer test success from source inspection.

## 12. Required decision matrix for tests

| Evidence condition (per dimension) | Expected outcome |
|---|---|
| Exact approved answer + dimension verified | GOOD under Hybrid v1 compatibility |
| Exact approved answer + dimension unverified | UNVERIFIED |
| Approved reviewed alternative explicitly marked acceptable | ACCEPTABLE |
| Approved reviewed case explicitly marks dimension good | GOOD |
| Approved corrective case identifies a specific dimension issue | NEEDS_IMPROVEMENT |
| Only draft / needs-review / rejected evidence | UNVERIFIED |
| Unverified candidate match | UNVERIFIED |
| No match / no applicable evidence | UNVERIFIED |
| Conflicting equally scoped approved evidence | UNVERIFIED + review conflict |
| Incomplete submission not eligible for judgment | NOT_EVALUATED (or current C1 compatibility behavior until migration is implemented) |

## 13. Acceptance criteria for C2 handoff

C2 is ready to be implemented when:

- The evidence schema and decision matrix are approved and represented in tests.
- The meaning of each status is documented and not conflated with confidence or completion state.
- All judgment is isolated in replaceable, versioned policies.
- Matchers only collect evidence; they do not assign player grades.
- Multiple reviewed valid Japanese constructions can be recognized.
- No-match and missing evidence never imply incorrectness.
- Per-dimension outcomes and provenance are preserved.
- Existing C1 behavior remains reproducible through Hybrid v1.
- Full regression and integration test results are recorded.

## 14. Explicit non-goals

This work does not authorize:

- AI / LLM grading or external API calls.
- Automatic linguistic inference from similarity alone.
- Login, player profiles, persistent scores, leaderboards, or multiplayer.
- Replacing the existing app framework or changing the Game Session / Sentence Engine architecture.
- Changing the Challenge/Guided gameplay contract.
- Treating unverified answers as wrong or automatically promoting them.
- Rewriting existing scenario data wholesale before the new schema and migration tests are ready.

## 15. Handoff note

The C1 baseline is a useful deterministic foundation, but it is not yet a complete evaluator for natural Japanese. The next safe step is to implement C2.1 contracts and tests, then C2.2 reviewed alternatives/cases, then C2.3 Hybrid v2. Keep Hybrid v1 intact as a reproducible baseline. Do not expand UI or gameplay until the evidence and decision layers are stable.
