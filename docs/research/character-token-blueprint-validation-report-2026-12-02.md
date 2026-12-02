# Character Token Blueprint v0.1 — Structural Validation Report

**Date:** 2026-12-02  
**Status:** STRUCTURAL VALIDATION PASSED — PROJECT OWNER APPROVED FOR RESEARCH-ONLY USE — NOT APPROVED FOR RUNTIME  
**Blueprint:** fixtures/multi-sentence-character-token-blueprint-v0.1.json  
**Source fixture:** fixtures/multi-sentence-composition-pilot-v0.1.json

## 1. Scope

This report validates the internal structure of the provisional Character Token Blueprint generated from the Pilot fixture. It does not validate Japanese linguistic correctness, approve source roles, or certify Unicode conformance of a selected runtime library.

## 2. Validation results

| Check | Result |
|---|---:|
| Dialogues | 3 |
| Turns | 9 |
| Candidate Patterns | 13 |
| Utterance Segments | 15 |
| Character Token instances | 177 |
| Separate punctuation instances | 24 |
| Distinct grapheme values | 61 |
| Unique Character/Punctuation instance IDs | PASS |
| Every Character Token has source Pattern and Segment provenance | PASS |
| Every punctuation instance has source Pattern and Segment provenance | PASS |
| Duplicate grapheme values remain separate instances | PASS |
| All 13 Pattern strings reconstruct exactly | PASS |
| All 15 Segment strings reconstruct exactly | PASS |
| Punctuation remains separate from Character Token instances | PASS |
| Source roles inferred from primary/alternative labels | NO — intentionally unassigned |

## 3. Identity and provenance checks

- Character Token IDs are unique within the Blueprint and scoped to their source Pattern.
- Identical grapheme values in different positions retain separate instance IDs.
- Punctuation has its own instance IDs and is represented separately from character content.
- Each instance points back to the exact source Segment and Pattern.
- The ordered element stream reconstructs the original Segment and Pattern strings.
- No Word Group or Sentence Group is created by this source Blueprint; grouping belongs to Workspace operations.

## 4. Unicode EGC limitation

The draft Blueprint was generated with ECMAScript Intl.Segmenter using Japanese locale and grapheme granularity. The runtime's exact Unicode data version is not exposed in this artifact. Therefore this validation proves internal reconstruction and identity consistency only; it does not prove conformance to a pinned UAX #29 release.

Unicode 18.0.0 is proposed as the project target based on the official Unicode 18.0.0 release and UAX #29 Revision 49:
- UAX #29: https://www.unicode.org/reports/tr29/tr29-49.html
- Official Unicode 18.0.0 GraphemeBreakTest: https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt
- UAX #41 references for versioned conformance data: https://www.unicode.org/reports/tr41/

The conformance test has **not** been run. No segmentation library has been selected. The Blueprint must not be used as a production token inventory until:
1. the Project Owner locks the Unicode target version;
2. an implementation library/runtime with a known Unicode data version is selected;
3. the official GraphemeBreakTest for that exact version passes;
4. Japanese golden tests and combining-mark/variation-selector/ZWJ edge cases pass;
5. source offsets are documented and tested.

## 5. Source-role limitation

The fixture's primary_draft / alternative_draft relationship does not determine task-level REQUIRED / ALTERNATIVE / DECOY roles. These roles remain unassigned pending an explicit task Blueprint that defines the learner's target and distractor pool. A decoy must never be interpreted as a globally incorrect word or particle.

## 6. Approval boundary

- Blueprint status: AI_REVIEWED_RESEARCH_ONLY
- Approval status: APPROVED_FOR_RESEARCH_ONLY
- Runtime/player-facing approval: NOT_APPROVED
- Project Owner decision date: 2026-12-02
- Human Review: NOT_PERFORMED
- Four linguistic dimensions: Unverified
- Player-facing use: NOT_APPROVED
- Runtime token generation: NOT_AUTHORIZED
- ECP-MC-3 implementation: NOT_AUTHORIZED

**Conclusion:** The provisional Blueprint passes structural reconstruction, instance identity and provenance checks for this Pilot fixture. Unicode conformance, role assignment, linguistic approval and implementation authorization remain separate gates.


## 7. Project Owner approval update — 2026-12-02

The Project Owner approved this Blueprint for research-only use. This approval is limited to research fixtures and test-design artifacts. It does not alter the validation scope or results above.

Human Review remains NOT_PERFORMED. Grammar, Naturalness, Context and Meaning remain Unverified. Source-role assignment remains open. Unicode 18.0.0 remains a proposed target and official GraphemeBreakTest conformance has not been run. Runtime token generation and player-facing use remain NOT_APPROVED; ECP-MC-3 implementation remains NOT_AUTHORIZED.
