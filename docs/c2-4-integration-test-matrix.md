# Phase C2.4 — Integration Test Matrix

**Status:** Test design only; no tests or runtime code added in C2.4  
**Purpose:** Freeze the minimum evidence required before an isolated adapter prototype (C2.5) and later Game integration (C3).

## 1. Test-layer separation

| Layer | When executed | What it proves | What it does not prove |
|---|---|---|---|
| C2.4 design review | This phase | Contract coverage, consistency, explicit fail-closed behavior | Runtime implementation works |
| C2.5 adapter contract tests | Isolated adapter prototype | Game-like immutable input maps correctly into S5.0 snapshot and S5.3 runtime | Real GameSession/UI integration |
| C3.1 Game Submit boundary tests | Future authorized integration | Actual Game state captures the correct Submit snapshot | Linguistic correctness without approved evidence |
| C3.2/C3.3 Challenge and Guided tests | Future authorized integration | Mode-specific presentation and equivalent evaluation semantics | Production Evidence readiness |
| C3.4 result presentation tests | Future authorized integration | Result/status/provenance rendered without reinterpretation | S4 linguistic certification |
| C3.5 end-to-end and full regression | Future authorized integration | Integrated user flow and regressions | Japanese native-speaker certification |

Passing a test layer must not be described as passing a later layer.

## 2. C2.5 isolated adapter tests

C2.5 should use immutable Game-like fixtures and injected dependencies. It must not modify GameSession, GamePlayFlow, Scenario Schema, UI, C1, Sentence Engine, or Sentence Reconstructor.

### A. Submit boundary and snapshot immutability

| ID | Case | Expected |
|---|---|---|
| C25-SUB-01 | Construct snapshot from one frozen Game-like input | Snapshot fields match the captured input exactly |
| C25-SUB-02 | Mutate/replace source objects after capture, including nested `GameScenario.data` dict/list values | Snapshot, captured Scenario digest, and scope binding remain unchanged |
| C25-SUB-03 | Select/reorder/remove/clear fixture without Submit | No adapter/runtime/provider/matcher invocation |
| C25-SUB-04 | One explicit Submit | Exactly one snapshot and one runtime call on evaluable LIVE input |
| C25-SUB-05 | Two explicit Submit commands | Two independent invocations; no implicit cache/idempotency assumption |
| C25-SUB-06 | Submit result then edit attempt | Prior result is stale for current attempt and cannot be displayed as current |
| C25-SUB-07 | Scenario/session/tile-bank/reconstruction IDs disagree | `ADAPTER_INPUT_INVALID`; no S5 snapshot, provider, or matcher call |
| C25-SUB-08 | Selected tile ID absent from captured tile bank | `ADAPTER_INPUT_INVALID`; no S5 snapshot, provider, or matcher call |
| C25-SUB-09 | Two selected entries use the same tile ID | `ADAPTER_INPUT_INVALID`; source envelope rejected |
| C25-SUB-10 | Same Scenario JSON values with different object-key insertion order | Same canonical bytes and SHA-256 Scenario digest; array order remains significant |
| C25-SUB-11 | Scenario strings differ only by Unicode code-point composition | Different digest; no implicit Unicode normalization |

### B. Construction and structural validity

| ID | Case | Expected |
|---|---|---|
| C25-STR-01 | Empty selection | EMPTY / NOT_EVALUATED; provider and matcher not called |
| C25-STR-02 | Missing required lexical token | PARTIAL / NOT_EVALUATED; provider and matcher not called |
| C25-STR-03 | Missing required particle slot | PARTIAL / NOT_EVALUATED; provider and matcher not called |
| C25-STR-04 | All required elements present but the adapter's structural validator did not execute | Operational adapter/configuration error; do not construct or submit a COMPLETE snapshot to S5.3 |
| C25-STR-05 | Fully valid construction | COMPLETE / VALID; may enter runtime |
| C25-STR-06 | Invalid tile kind for play mode | INVALID_STRUCTURE with stable issue code |
| C25-STR-07 | Unknown token or particle slot | INVALID_STRUCTURE |
| C25-STR-08 | Particle not allowed for its slot | INVALID_STRUCTURE |
| C25-STR-08A | Submission is missing a required element and also contains a resolvable invalid particle/slot reference | INVALID_STRUCTURE takes precedence over PARTIAL; provider/matcher not called |
| C25-STR-08B | Submission is incomplete but every supplied tile/reference is structurally valid | PARTIAL / NOT_EVALUATED |
| C25-STR-09 | Duplicate particle slot assignment | INVALID_STRUCTURE; no deduplication |
| C25-STR-10 | Orphan particle tile | INVALID_STRUCTURE; no fallback placement |
| C25-STR-11 | Ambiguous repeated token host | INVALID_STRUCTURE; never attach to first matching token |
| C25-STR-12 | Surface differs from structured occurrences/punctuation | INVALID_STRUCTURE |
| C25-STR-13 | Unknown reconstruction warning that signals ambiguous structure | Must not be ignored |

### C. Occurrence and particle-host identity

| ID | Case | Expected |
|---|---|---|
| C25-OCC-01 | Two identical lexical strings at different positions | Distinct occurrence IDs and sequence indices |
| C25-OCC-02 | Two tile IDs share one token_id | Preserve both tile instances; reject ambiguous host mapping if a particle must resolve by token_id |
| C25-OCC-03 | Challenge particle tile selected before/after host tile | Logical particle occurrence appears beside its explicit host in reconstructed surface order; source selection order retained in trace |
| C25-OCC-04 | One composed Challenge particle tile links to multiple slots | Selecting it requires explicit `slot_id`; only the chosen slot becomes one particle occurrence/host assignment; unselected alternatives create none |
| C25-OCC-05 | Guided tile has multiple particle choices | Each slot choice has a distinct particle occurrence and same-tile host |
| C25-OCC-05A | Guided combined display text is `学校に`; Scenario vocabulary text is `学校`; explicit particle choice is `に` | Lexical occurrence text is read from Scenario vocabulary (`学校`); particle occurrence is `に`; concatenation is exactly `学校に` |
| C25-OCC-05B | Guided display text does not equal Scenario lexical text plus explicit particle choices | `INVALID_STRUCTURE` with `GUIDED_DISPLAY_TEXT_MISMATCH`; never split display text heuristically |
| C25-OCC-05C | Two selected Guided variants have different tile IDs but the same `token_id` | `INVALID_STRUCTURE / GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`; they compete for one Blueprint position |
| C25-OCC-05D | Two legitimate Scenario Blueprint positions use different token IDs but identical lexical surface text | Preserve two distinct lexical occurrences and their distinct particle hosts; no deduplication |
| C25-OCC-05E | Challenge vocabulary tile has a valid token_id but display_text differs from the captured Scenario vocabulary text | Use Scenario vocabulary text as lexical source; reject with `CHALLENGE_DISPLAY_TEXT_MISMATCH`; do not reconstruct from tile display text |
| C25-OCC-06 | Particle host points to absent occurrence | INVALID_STRUCTURE |
| C25-OCC-07 | Particle host points to particle occurrence | INVALID_STRUCTURE |
| C25-OCC-08 | Repeated identical particle values in different slots | Distinct occurrences and assignments; no deduplication |
| C25-OCC-09 | ATTACHED and SEPARATE logical equivalents | Same logical signature after normalization; raw IDs/mode remain traceable |
| C25-OCC-10 | Different particle host occurrence or slot | Signature mismatch; no host reassignment |

### D. Punctuation

| ID | Case | Expected |
|---|---|---|
| C25-PUN-01 | Explicit punctuation rule after unique token | Exact punctuation mark and boundary preserved |
| C25-PUN-02 | Multiple marks at same boundary | Stable ordinal follows explicit rule order |
| C25-PUN-03 | Scenario has no punctuation rules | No punctuation inferred; empty punctuation sequence |
| C25-PUN-04 | Rule references unknown token | INVALID_STRUCTURE |
| C25-PUN-05 | Rule maps to repeated/ambiguous token occurrence | INVALID_STRUCTURE |
| C25-PUN-06 | Punctuation moved to a different boundary | Punctuation-sensitive signature mismatch |
| C25-PUN-07 | Punctuation-insensitive Match Specification | Only the explicitly declared punctuation-insensitive behavior is applied |
| C25-PUN-08 | Punctuation follows a lexical host with one or more attached particle occurrences | Boundary index is after the host and all attached particle occurrences; reconstructed surface matches exactly |

### E. Context and intent scope

| ID | Case | Expected |
|---|---|---|
| C25-SCP-01 | Registry contains matching context/intent digests and versions | Snapshot carries exact IDs, versions, COMPLETE profile states |
| C25-SCP-02 | No registry entry | NOT_DEFINED/INCOMPLETE; never synthesize IDs |
| C25-SCP-03 | Context digest differs from captured Scenario | Reject binding; scope incomplete |
| C25-SCP-03A | Mutate Scenario context/intent after Submit capture | The captured digest and scope binding remain tied to the original deep copy; no mixed-version snapshot |
| C25-SCP-04 | Intent digest differs from Scenario | Reject binding; scope incomplete |
| C25-SCP-05 | ID present but profile version missing | Cannot be COMPLETE |
| C25-SCP-06 | Profile explicitly marked incomplete | Preserve INCOMPLETE; no wildcard matching |
| C25-SCP-06A | Context/intent objects have same values but different JSON object-key insertion order | Same canonical digest; array order and exact string code points remain significant |
| C25-SCP-07 | Challenge display path receives internal intent metadata | Goal text remains hidden before Submit |
| C25-SCP-08 | Guided hint shown | No runtime invocation; same evaluation contract after Submit |
| C25-SCP-09 | Same Context/Intent digests and raw profile versions, but registry schema version changes | Qualified profile-version token and snapshot digest change; RuntimeExecution binds the changed snapshot digest; raw registry provenance remains traceable |
| C25-SCP-10 | Same captured Scenario and identical registry record/version inputs are resolved repeatedly | Qualified profile-version tokens, snapshot digest, and RuntimeExecution provenance are byte-for-byte deterministic |
| C25-SCP-11 | COMPLETE/VALID snapshot has missing Context profile and/or Intent profile; use TEST_ONLY_UNVERIFIED trust and no Evidence Records | S5.3 provider bypassed; S5.1 match attempts are CONTEXT_SCOPE_INCOMPLETE; S5.2 returns four UNVERIFIED decisions with CONTEXT_SCOPE_INCOMPLETE; no IDs/Evidence Records fabricated |

### F. Runtime isolation and result consumption

| ID | Case | Expected |
|---|---|---|
| C25-RT-01 | EMPTY/PARTIAL/INVALID/COMPLETE-unvalidated snapshot | Provider and matcher not called |
| C25-RT-02 | TEST_ONLY_UNVERIFIED or SYNTHETIC_POLICY_TEST | Production provider bypassed; no production Evidence |
| C25-RT-03 | LIVE_SUBMISSION with empty production allowlist | No approved evidence; dimensions remain UNVERIFIED where evaluable |
| C25-RT-04 | Provider raises | Operational error; no fallback bundle or language grade |
| C25-RT-05 | Provider returns wrong scenario/version/bundle | Operational contract failure |
| C25-RT-06 | Matcher or validator rejects | Operational error; no unvalidated grade |
| C25-RT-07 | No matching Evidence | UNVERIFIED, never NEEDS_IMPROVEMENT |
| C25-RT-08 | Multiple same-status eligible evidence | Same status, all supporting IDs in deterministic order |
| C25-RT-09 | Conflicting eligible evidence | UNVERIFIED + EVIDENCE_CONFLICT + review required |
| C25-RT-10 | Serialize identical execution twice | Byte-identical canonical JSON |
| C25-RT-11 | Tamper with snapshot digest/result provenance | Reject result binding |
| C25-RT-12 | Result contains four dimensions | Preserve all dimensions and order without aggregate score |
| C25-RT-13 | Serialization fails | Operational error; no success result |
| C25-RT-14 | Provider, matcher, policy, validator, or serializer fails after S5.3 path selected | C1 spy remains uncalled; no C1 fallback; preserve attempt and return operational error without a language grade |
| C25-RT-15 | Result reaches consumer | Snapshot digest, four decisions, structural issues, Evidence/Feedback IDs, reason codes, review flags, and all component/version provenance are preserved exactly |

## 3. C3 integration test matrix (future phase only)

### C3.1 — Game Submit boundary

- Real `GamePlayState` and GameSession values are captured without mutation.
- Submit is the only trigger; select/remove/reorder/clear/progress/render do not evaluate.
- Game Session construction status and S5 structural outcome remain separate.
- Existing C1 submission path is not called in parallel with S5.3 for the same Submit.
- The RuntimeExecution digest matches the exact captured construction.
- Any edit invalidates the prior result view.

### C3.2 — Challenge

- Communicative goal and hidden completion criteria are not shown before Submit.
- Challenge uses separate particle tiles and explicit slot selection.
- Particle host occurrence mapping is exact and ambiguity fails closed.
- No wrong-tile auto-correction or forced restart occurs.

### C3.3 — Guided

- Guided hints are available only from authored Scenario guidance.
- Guided attached tiles preserve every explicit particle choice.
- Hint display does not invoke evaluation.
- Challenge and Guided equivalent constructions produce the same logical S5 signature and dimension decisions for the same evidence/runtime versions.

### C3.4 — Result presentation

- Four dimensions are displayed separately and in stable order.
- UNVERIFIED and NOT_EVALUATED are never rendered as incorrect.
- Structural issues are separate from language quality.
- Evidence-backed explanations/references are shown only when supplied by validated result data.
- No aggregate score or hidden grade is calculated by the UI.
- Operational errors preserve the attempt and do not produce a grade.

### C3.5 — End-to-end and regression

- Complete player flow from scenario start through submit and result display.
- Empty, incomplete, invalid, valid-with-no-evidence, evidence-supported, and evidence-conflict paths.
- Mixed incomplete-plus-structurally-invalid input follows the frozen precedence: structural invalidity wins after source-envelope validation.
- Challenge/Guided parity and hidden-goal behavior.
- ATTACHED/SEPARATE parity including duplicate occurrences, particle hosts, and punctuation.
- Full repository suite in the approved pinned environment, including real GiNZA model integration.
- C1 contract, Hybrid v1, Scenario Schema, Sentence Engine, and Sentence Reconstructor regression suites remain unchanged and pass.
- No new test is treated as Japanese linguistic certification.

## 4. Required CI reporting

For C2.5 and each later implementation slice, report separately:

- exact tested commit SHA;
- exact base commit SHA;
- workflow run URL and result;
- focused test counts by suite;
- full repository test count and outcome;
- Python, spaCy, GiNZA, ja_ginza, SudachiPy, and dictionary versions;
- confirmation that `pip check` and the real `ja_ginza` model load passed;
- artifact ID and digest when logs/artifacts are uploaded;
- whether runtime/test code changed after the validated commit.

Do not call focused tests a full-suite pass. Do not call CI a linguistic review.

## 5. C2.4 test-design exit conditions

- [x] C2.5 adapter tests are separated from future C3 integration tests.
- [x] Positive and negative construction paths are covered.
- [x] Occurrence identity, ambiguous host mapping, and particle slot multiplicity are covered.
- [x] ATTACHED/SEPARATE parity and deliberate mismatch cases are covered.
- [x] Punctuation-sensitive and punctuation-insensitive cases are covered.
- [x] Context/intent registry missing, stale, and incomplete cases are covered, including COMPLETE/VALID with incomplete scope, Challenge lexical display consistency, and registry-version determinism.
- [x] Provider isolation, empty allowlist, conflicts, and no-evidence behavior are covered.
- [x] Submit-only lifecycle, immutable snapshot, stale result, operational errors, and serialization are covered.
- [x] Challenge goal secrecy and Guided hint non-evaluation are covered.
- [x] C1 and full repository regressions are included in the future test plan.

No tests are executed by this design document.
