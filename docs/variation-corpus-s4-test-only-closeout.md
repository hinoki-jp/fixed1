# Phase C2.2 S4-T — Test-only Closeout

**Status:** Proposed test-only closeout  
**Supersedes:** No prior S4 artifact; this document records a bounded change of development path  
**Language-review status:** Independent qualified Japanese-language review is unavailable at this time  
**Original S4 Linguistic Review Exit Gate:** NOT PASSED  
**S5 implementation status:** Not started by this document

## 1. Purpose and decision

The project will not block software development while waiting for an independent qualified Japanese-language reviewer. Instead, the existing S4 materials will be retained as provisional, test-only material, and implementation work may proceed using controlled synthetic policy fixtures.

This is a change in the development path, not a claim that the original linguistic-review gate has been satisfied.

The following distinctions are mandatory:

- **S4 test-only closeout** means the project has defined safe boundaries for using the current provisional material in software tests.
- **S4 linguistic approval** would require independent qualified review and provenance. It has not occurred.
- **Runtime implementation readiness** is established by technical contracts and tests, not by linguistic approval of the pilot sentences.

## 2. Existing artifacts remain preserved

The following artifacts remain historical inputs and must not be silently rewritten to imply approval:

- S2 Variation Corpus source and schema.
- S3 deterministic generator and its transformation trace behavior.
- S4 Preliminary Linguistic Review Ledger, including the wording amendments already applied.
- S4 Source Check Companion v0.1, v0.1.1, and v0.1.2, including the correction history and source-coverage tally.
- S4 Independent Japanese Reviewer Pack.
- S4 Blocker-focused Review Guide.

The v0.1.2 source-coverage tally is **SUP 3 / PART 14 / NSF 29 / PRJ 4**. These codes describe source coverage only; they are not linguistic grades. In particular, SUP does not mean that a candidate has been approved as an Accepted Answer.

The original S4 ledger's P-G, P-U, and P-NE dispositions remain provisional hypotheses. They must not be promoted to runtime evidence or player-facing grades by this closeout.

## 3. Permitted use of the 50-case pilot

The 50 logical cases may be used for:

- data loading and schema validation;
- referential-integrity and occurrence-identity checks;
- particle-to-host assignment preservation;
- punctuation and sentence-segment representation checks;
- ATTACHED/SEPARATE representation parity;
- construction-state handling;
- deterministic generator regression;
- evaluation-input adaptation and safety-boundary tests;
- verifying that unresolved cases remain UNVERIFIED or NOT_EVALUATED.

All 50 cases remain test-only. Their player-facing eligibility remains false. No case is promoted to an approved Accepted Answer, Reviewed Alternative, positive evidence, negative evidence, or player-facing example by this document.

The pilot is not a gold-standard Japanese corpus and must not be described as one.

## 4. Prohibited use of the pilot

The following uses are prohibited unless a future, separately recorded review authorizes them:

1. Treating P-G as an approved GOOD decision.
2. Treating P-U, NSF, or absence of a source as evidence that a sentence is wrong.
3. Treating P-NE or incomplete construction as incorrect.
4. Creating Accepted Answers or reviewed alternatives directly from provisional ledger rows.
5. Training or calibrating an automated linguistic classifier as if the pilot were adjudicated ground truth.
6. Displaying provisional dispositions or reviewer-only notes as player-facing explanations.
7. Converting structural validation success into a claim of grammaticality, naturalness, contextual fit, or meaning correctness.
8. Treating ATTACHED and SEPARATE renderings as independent linguistic judgments; they are two tile representations of the same logical candidate.

## 5. Required status semantics

The implementation must preserve the distinctions below.

| Situation | Required handling |
|---|---|
| Explicitly incomplete construction | NOT_EVALUATED / NOT_EVALUATED_INCOMPLETE, as appropriate to the contract |
| Complete structure with no approved linguistic evidence | UNVERIFIED |
| Complete structure with provisional pilot match only | UNVERIFIED |
| Approved evidence for one dimension but not another | Decide each dimension independently; do not infer missing dimensions |
| Evidence conflict or insufficient precedence | UNVERIFIED for the affected dimension unless the policy contract defines a safe, evidence-backed resolution |
| Structurally invalid construction | Handle through construction validation; do not disguise it as a linguistic judgment |

UNVERIFIED is not a synonym for WRONG. NOT_EVALUATED is not a synonym for WRONG. A missing match is not negative evidence.

## 6. Synthetic Policy Tests

Synthetic fixtures may exercise policy pathways that the provisional Japanese pilot cannot safely establish. They must be unmistakably synthetic and must not be presented as Japanese-language examples.

Synthetic fixtures may cover:

- an approved positive evidence match;
- an approved alternative answer;
- a reviewed case with dimension-specific decisions;
- incomplete evidence;
- conflicting evidence;
- unverified candidate evidence;
- no-match behavior;
- incomplete construction;
- evidence-version changes and historical-result reproducibility.

Each synthetic fixture must carry an explicit marker such as 'fixture_origin: synthetic_policy_test' and must be stored separately from the 50-case pilot. Test names and documentation must state that the fixture tests policy mechanics, not Japanese linguistic correctness.

Synthetic positive fixtures may exercise GOOD, ACCEPTABLE, or NEEDS_IMPROVEMENT pathways only when the test itself explicitly supplies the corresponding approved evidence and decision state. Such a fixture proves only that the code follows the supplied contract.

## 7. Four independent evaluation dimensions

Grammar, Naturalness, Context, and Meaning remain separate and equally important dimensions.

- A decision in one dimension must not automatically determine another.
- Evidence must identify the dimension(s) it supports.
- A case may be GOOD in one dimension and UNVERIFIED in another only when the supplied evidence explicitly supports that split.
- The engine must not manufacture a complete four-dimensional judgment from a partial match.
- No single aggregate score may conceal dimension-level uncertainty.

## 8. Outstanding linguistic and technical blockers

The existing blocker register remains intact, including PM-06, TE-02, VF-03, VF-04, PU-06, PU-07, and IM-05 through IM-08. The reviewer guide describes nine blocker groups covering ten case IDs because VF-03 and VF-04 form one paired group.

No blocker is resolved by this closeout. PU-07's source construction state must not be changed merely to make a linguistic interpretation fit; any reconciliation with the Construction Contract is a separate technical decision with explicit evidence and regression coverage.

## 9. Future reopening of linguistic review

If qualified review becomes available later, it can be performed against the preserved reviewer pack and blocker guide. The review must record reviewer qualifications, provenance, context/intent profiles, dimension-specific decisions, and reasons.

A later linguistic review may promote only the cases and dimensions it actually adjudicates. It must not retroactively imply that this test-only closeout constituted approval.

## 10. S4-T acceptance checklist

- [x] Development path no longer depends on obtaining an independent reviewer immediately.
- [x] Original S4 linguistic-review gate explicitly remains NOT PASSED.
- [x] Existing source artifacts and their history are preserved.
- [x] Pilot corpus restricted to test-only use.
- [x] Provisional statuses cannot be promoted automatically.
- [x] Synthetic policy fixtures are separated from the Japanese pilot.
- [x] Four evaluation dimensions remain independent.
- [x] Outstanding blockers remain visible and unresolved.
- [ ] Independent qualified Japanese-language review completed — not required for this test-only closeout; still outstanding for any linguistic approval.
- [ ] Linguistic evidence approved — not completed.

## 11. Scope boundary

This document changes no runtime code, C1 public contract, Scenario Schema, S2 source data, S3 generator, Game Session, Sentence Reconstructor, Sentence Engine, UI, or app.py.

It authorizes the next planning step: S5 implementation specification. It does not, by itself, authorize implementation beyond the approved S5 specification or authorize merging any pull request.


## 12. Repository-backed verification record (2026-11-30)

This section distinguishes checks that were directly verified from controls that do not yet exist.

### 12.1 S2 pilot source inspection

Inspected `data/variation_corpus/pilot_v1_1.json` on branch `phase-c2-2-variation-corpus-s2-data-fixture`.

- Source blob SHA: `839c365d24b214f927b3b09cee7478276e040d1e`.
- Top-level corpus status: `data_only_fixture_unreviewed`.
- Dataset version: `variation-pilot-v1.1-s2.0`.
- 50 logical cases; 100 mode-specific instances (50 ATTACHED and 50 SEPARATE).
- All 100 instances have `player_facing_eligible=false`.
- All 100 instances have `review_status=unreviewed`.
- All 100 instances have empty `evidence_ids`.
- All expected outcomes are provisional according to the corpus safety contract.
- Construction-state counts across the 100 instances: COMPLETE 88, INCOMPLETE 4, COMPLETE_UNVERIFIED 8.

- All 100 instances declare structural validation status as `fixture_declared_not_runtime_validated` with empty diagnostics. The corpus does not claim that its COMPLETE or COMPLETE_UNVERIFIED rows have passed the runtime structural validator.
- Accordingly, the S5 test-only adapter maps COMPLETE and COMPLETE_UNVERIFIED to construction COMPLETE plus structural outcome NOT_EVALUATED; it must not map them directly to VALID.
- The source uses mode-specific occurrence IDs (for example, ATTACHED and SEPARATE IDs differ) while preserving the same logical variation and mode-equivalence key. A future adapter must validate a one-to-one ordered occurrence correspondence; it must not assume raw occurrence IDs are identical across modes or strip suffixes heuristically.
- Context/intent profiles are not uniformly complete. The baseline profiles are defined, while other profiles include `scope_prompt_in_spec` or `not_yet_defined` and null fields. A context_id/intent_id alone therefore does not prove that a complete context profile exists.

### 12.2 Current repository boundary inspection

Inspected the default-branch tree at baseline commit `bbec721052cabc65b779c5506d3cfbd402a094fd`.

- The default branch contains the C1 `src/game/language_evaluation` modules and tests.
- It does not contain the S2 variation corpus, a C2 Evidence Snapshot Loader, a C2 production evidence loader, or synthetic policy fixture files.
- PR #2 adds C2.1 evidence/decision contracts only; its changed-file list does not include a runtime loader.
- PR #10 itself changes this closeout document only.
- PR #11 changes the S5 specification document only.

This is a point-in-time repository inspection, not a claim that a future loader has been proven safe. There is currently no C2 production evidence loader whose isolation behavior can be tested. The loader boundary must be implemented and tested in a later S5 slice before any synthetic fixture can be considered safely isolated from production loading.

### 12.3 Verification status matrix

| Requirement | Evidence observed | Status |
|---|---|---|
| Preserve original S2 source | S2 source remains on its own branch; this PR changes no S2 file | Verified for this PR's scope |
| All pilot instances remain player-ineligible | 100/100 false in inspected source | Verified |
| Pilot has no approved evidence IDs | 100/100 evidence ID arrays empty; review_status unreviewed | Verified |
| Provisional statuses are not promoted by this PR | Documentation-only change; no runtime changes | Verified for this PR's scope |
| Synthetic fixtures stored separately | No synthetic policy fixtures currently exist in default branch or this PR | Not yet applicable; future work |
| Production loader cannot ingest synthetic fixtures | No C2 production evidence loader currently exists | Not yet testable; S5 requirement |
| No automatic pilot-to-evidence promotion | No C2 runtime loader/promotion path currently exists on baseline | No promotion path observed; enforce with S5 tests |
| C1 remains unchanged | PR #10 changes documentation only | Verified for this PR's scope |

### 12.4 S4-T closeout decision

S4-T is **documentation and source-boundary verified**, but it is **not a complete runtime-isolation closeout**. The 50-case pilot's current source flags and review/evidence fields support test-only handling. However, synthetic fixtures have not yet been created, and production-loader isolation cannot be verified before such a loader exists.

The S4-T document may be accepted as the policy boundary for S5 planning. The operational isolation criteria remain open and must become explicit S5 implementation tests. This does not pass the original S4 Linguistic Review Exit Gate.
