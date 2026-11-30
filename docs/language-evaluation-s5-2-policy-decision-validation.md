# Phase C2.3 S5.2 — Policy and Decision Validation

**Status:** Implementation slice opened as a stacked Draft PR; not merged  
**Base:** S5.1 branch head accepted by the project  
**Dependencies:** C2.1 authoritative evidence contracts, S5.0 C2.2 decision/snapshot contracts, S5.1 exact matcher  
**Scope:** Replaceable policy interface, deterministic evidence policy, independent decision validation, isolated synthetic policy tests  
**Explicitly excluded:** Evidence loading/provider, runtime orchestration, GameSession/UI integration, C1 changes, feedback rendering/resolution, linguistic adjudication

## 1. Purpose

S5.2 is the first policy layer that interprets the structural candidate IDs emitted by S5.1. It converts only explicit, approved, verified, dimension-matched evidence outcomes into four independent dimension decisions.

A successful exact match is only a candidate link. It is not a language grade. The policy must verify evidence status and scope before considering an outcome. The policy does not infer Japanese correctness, derive a grade from similarity, or treat no-match as negative evidence.

## 2. Implemented modules

### 2.1 Replaceable policy contract

`src/game/language_evaluation/evaluation_policy.py` defines:
- `EvaluationPolicy` protocol, with an explicit immutable policy version;
- `DeterministicEvidencePolicy`, initial policy version `deterministic-evidence-policy-v1`;
- immutable `PolicyEvaluationResult`, `PolicyTrace`, `DimensionPolicyTrace`, and evidence-exclusion records.

The policy receives an immutable S5.0 `SubmissionSnapshot`, an S5.1 `MatchResult`, and one S5.0 `EvidenceBundle`. It does not read GameSession, UI state, or mutable application objects.

### 2.2 Evidence eligibility

For each dimension, only a matched record satisfying all of the following can vote:
1. EvidenceRecord exists in the exact Evidence Bundle.
2. Its scenario and context/intent scope apply to this snapshot.
3. The dimension is explicitly in `dimension_scope`.
4. `review_status == APPROVED`.
5. `evidence_status == VERIFIED`.
6. Evidence type is not `UNVERIFIED_CANDIDATE`.
7. `dimension_outcomes` explicitly contains GOOD, ACCEPTABLE, or NEEDS_IMPROVEMENT for that dimension.
8. The MatchResult contains a validated exact candidate for its Match Specification.

The policy maps the explicit dimension outcome; it does not derive or reinterpret that outcome. Draft, needs-review, rejected, unverified, candidate, out-of-scope, missing-outcome, and non-quality records are retained in diagnostic exclusions and do not vote.

### 2.3 Per-dimension precedence

| Condition for one dimension | Decision | Reason | Review |
|---|---|---|---|
| Submission EMPTY / BUILDING / PARTIAL | NOT_EVALUATED | SUBMISSION_INCOMPLETE | No |
| Construction INVALID_STRUCTURE | NOT_EVALUATED | STRUCTURE_INVALID | No |
| COMPLETE but structural outcome NOT_EVALUATED | NOT_EVALUATED | STRUCTURE_NOT_VALIDATED | No |
| Context or intent profile incomplete/undefined | UNVERIFIED | CONTEXT_SCOPE_INCOMPLETE | No |
| Source is TEST_ONLY_UNVERIFIED or SYNTHETIC_POLICY_TEST | UNVERIFIED | EVIDENCE_UNVERIFIED | No |
| No matched, applicable evidence | UNVERIFIED | NO_APPLICABLE_EVIDENCE | No |
| Only unapproved, unverified, or unverified-candidate evidence | UNVERIFIED | EVIDENCE_UNVERIFIED | No |
| Applicable approved/verified evidence has no explicit quality outcome | UNVERIFIED | EVIDENCE_INSUFFICIENT | No |
| One coherent explicit outcome | Its exact GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT value | EVIDENCE_SUPPORTED | No |
| Multiple eligible records with the same outcome | That shared outcome; all supporting IDs sorted | EVIDENCE_SUPPORTED | No |
| Multiple eligible records with different outcomes | UNVERIFIED | EVIDENCE_CONFLICT | Yes |

Precedence is applied independently to Grammar, Naturalness, Context, and Meaning in stable order. Conflicts are dimension-local. There is no implicit priority by evidence type, timestamp, insertion order, or ID. Unapproved/unverified records do not vote and cannot create a conflict against approved verified evidence.

No-match, signature mismatch, empty evidence, and unverified evidence never become NEEDS_IMPROVEMENT.

### 2.4 Decision validation

`src/game/language_evaluation/decision_validator.py` independently checks:
- exact snapshot, matcher, Evidence Bundle, and dataset provenance;
- one matcher attempt per declared Match Specification;
- exact-match claims against the actual occurrence-aware signature and scope;
- candidate/eligible/excluded Evidence ID accounting;
- approval, verification, evidence type, dimension/context/intent scope, and explicit outcome;
- coherent same-status evidence or an actual multi-status conflict;
- quality decision Evidence IDs and feedback references;
- TEST_ONLY source cannot produce a quality decision.

The validator does not silently rewrite or repair a policy result. Invalid results raise a typed validation error.

### 2.5 Test-only synthetic evidence

Synthetic policy records are isolated under `tests/fixtures/synthetic_policy/`. Their provenance explicitly identifies `synthetic_policy_test`; their rationale states that they are not Japanese linguistic evidence.

Synthetic approved/verified records are used only to exercise policy mechanics and the three quality statuses. They do not enter `data/variation_corpus`, production modules, or a production Evidence loader. The S4 pilot remains `TEST_ONLY_UNVERIFIED`; even if a test bundle contains approved-looking synthetic records, its complete submission result remains UNVERIFIED.

No production Evidence loader is added in S5.2. Loader/provider isolation belongs to the later runtime composition work and must be implemented with a separate explicit boundary and tests.

## 3. Versioning and determinism

- Base policy ID: `deterministic-evidence-policy-v1`.
- Effective policy version: `deterministic-evidence-policy-v1+source-allowlist-<12-hex-sha256-prefix>`, derived deterministically from the sorted configured source-type allowlist (including the empty default allowlist). The exact effective value is stored in every decision and trace; different allowlist configurations therefore have different policy versions.
- Matcher version remains the S5.1 `exact-structural-v1`.
- Decision contract remains S5.0 `evaluation-decision-v2`.
- Evidence dataset version is taken from the exact Evidence Bundle.
- Decision and trace bind to snapshot digest, Evidence Bundle ID/digest, policy version, and matcher version.
- Evidence IDs, feedback IDs, dimension order, exclusions, and traces are serialized deterministically.
- Historical C1/C2.1 decisions and contracts are not modified.

## 4. Focused test matrix

`tests/test_s5_policy_decision_validation.py` covers:
- replaceable policy protocol and explicit policy version;
- independent outcomes across all four dimensions;
- direct mapping of GOOD, ACCEPTABLE, and NEEDS_IMPROVEMENT from explicit evidence;
- multiple coherent same-status records;
- conflicting approved/verified outcomes and review-required flag;
- dimension-local conflicts;
- unapproved records excluded from voting;
- DRAFT, NEEDS_REVIEW, REJECTED, UNVERIFIED, and UNVERIFIED_CANDIDATE exclusions;
- no-match and signature mismatch remain UNVERIFIED;
- EMPTY/BUILDING/PARTIAL, INVALID_STRUCTURE, and COMPLETE/NOT_EVALUATED gates;
- S4 test-only source cannot become quality evidence;
- incomplete context/intent is not a wildcard;
- feedback references limited to supporting evidence;
- deterministic serialization and digest;
- forged snapshot/matcher provenance and unsupported Evidence references rejected.

Synthetic fixtures are not used to claim Japanese correctness. Passing these tests proves only that the declared policy contract is implemented.

## 5. Validation workflow and exit gate

The S5.2 focused workflow runs, in order:
1. S5.2 policy/decision tests;
2. S5.1 Snapshot/Matcher regressions;
3. S5.0 contract regressions;
4. C2.1 evidence-contract regressions;
5. unchanged C1 compatibility regressions.

The Full Repository Test Suite workflow is extended to run on the S5.2 branch and PRs targeting the S5.1 branch, using the pinned Python 3.12 NLP environment and real GiNZA model validation.

S5.2 technical exit requires:
- all S5.2 focused tests pass;
- S5.1, S5.0, C2.1, and C1 compatibility suites pass unchanged;
- Full Repository Test Suite passes at the latest S5.2 PR head;
- independent validator rejects forged match claims and unsupported decision evidence;
- all precedence/conflict/source-trust rules above are covered by tests;
- S4 pilot remains test-only and no production loader/UI/GameSession path is introduced.

S5.3 Runtime Orchestration remains blocked until S5.2 is explicitly accepted.

## 6. Non-goals

S5.2 does not add:
- production Evidence loader, provider, or dataset discovery;
- runtime orchestration or application dependency injection wiring;
- UI, Challenge/Guided, GameSession, Sentence Reconstructor, Sentence Engine, or app.py changes;
- feedback text rendering or feedback resolver;
- AI/API, fuzzy matching, dictionary lookup, linguistic inference, or pilot linguistic approval;
- changes to C1 public contracts, Hybrid v1, C2.1 contracts, or S5.0 contracts;
- player accounts, scores, analytics, persistence, multiplayer, or aggregate scoring.


## S5.2 Hardening — Evidence source trust boundary

The policy now uses an explicit, versioned evidence-source allowlist. The default allowlist is empty (fail closed): an EvidenceRecord cannot support a quality decision merely because it is APPROVED, VERIFIED, in scope, and exactly matched. Its `provenance.source_type` must also be explicitly allowed by the configured policy.

The S5.2 unit-test harness explicitly allows only `synthetic_policy_test` so that the policy's GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT pathways can still be exercised with synthetic fixtures. That configuration produces a distinct policy-version fingerprint. The default policy and default DecisionValidator reject this source and all unregistered source types. The test-only allowlist must never be copied into production runtime configuration. No production source type is approved by this S5.2 change; S5.3 must define and review that allowlist before any production evidence can be used.

The DecisionValidator independently checks source-type eligibility. It also requires every conflict decision to be UNVERIFIED, carry no quality Evidence IDs or feedback IDs, set `requires_review=True`, and have at least two distinct eligible outcomes in its trace. C2.2 contract behavior remains unchanged; regression tests verify the existing contract constraints.

Additional tests cover independent Context and Intent completeness, wrong Context/Intent scopes, combined exclusion precedence, forged exclusion reasons, forged quality claims over conflicting evidence, and synthetic/unregistered sources under the default fail-closed configuration.
