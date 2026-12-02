# ECP-MC Pilot v0.1 — Research Finding Resolution Register

**Date:** 2026-12-02  
**Status:** AI_REVIEWED_RESEARCH_ONLY  
**Source fixture:** multi-sentence-composition-pilot-v0.1.json  
**Related artifacts:** AI review report, AI-only review policy, N5-compatible target rubric, Character Token Blueprint v0.1

This register records non-destructive resolutions to F-01–F-07. It does not certify linguistic correctness or authorize player-facing use.

## F-01 — D01 objective overstates agreement

**Status:** RESOLVED — METADATA CLARIFICATION ONLY

The dialogue contains an invitation, B's willingness and follow-up question, then A's proposal of 10:00. There is no B confirmation after the proposal.

The fixture objective was narrowed to: invite B, receive a response, ask about the time and propose 10:00; the proposed time remains unconfirmed.

- No Japanese utterance changed.
- No new Turn or participant action was invented.
- meeting-time-1 remains PROPOSED.
- Mutual agreement is not claimed.

## F-02 — D02 route-to-station evidence

**Status:** PARTIALLY RESOLVED — ROUTE ACCURACY REMAINS UNVERIFIED

The original question asks where the station is; B provides a direction using the road in front of them. MC-2A defines ANSWERED as a response having been provided, not as proof that the response is factually correct.

Therefore:
- retain the event that a direction response was provided;
- retain the question response status only in the sense of response received;
- record route-to-station accuracy as UNVERIFIED;
- do not add a fictional map, landmark, distance or spatial fact;
- do not treat the thank-you as proof that the route is correct or that A reached the station.

This is sufficient to test dialogue response and acknowledgement semantics, but not route accuracy.

## F-03 — D03 Sunday alternative is implied

**Status:** RESOLVED — PRAGMATIC FORCE ANNOTATED

The second Segment says that Sunday is okay/available. In the context of declining Saturday, it can function as an availability-based alternative, but it is not an explicit question or direct proposal.

The fixture now records:
- Segment 1: indirect refusal / Saturday constraint;
- Segment 2: explicit Sunday availability;
- alternative proposal: contextually implied;
- no mutual agreement until A responds in D03-T03.

The original utterance remains unchanged.

## F-04 — Register of では / じゃあ

**Status:** RESOLVED FOR PILOT ANNOTATION

The two D03-T03 candidate patterns now carry separate register notes:
- では: comparatively more formal/neater;
- じゃあ: more conversational/casual.

They remain alternatives for the core communicative action, but are not represented as register-identical.

## F-05 — “N5-compatible” lacks internal rubric

**Status:** RESOLVED — INTERNAL RUBRIC CREATED; LEVEL LABEL REMAINS PROVISIONAL

Created [ECP Internal Learner-Level Rubric — N5-Compatible Research Target](ecp-internal-n5-compatible-target-rubric.md).

The official JLPT describes N5 through broad reading/listening competence and does not publish a current exhaustive vocabulary/kanji/grammar specification. The project's rubric therefore treats script, vocabulary, grammar, pragmatic load and context inference as internal review dimensions.

No pattern is certified as official N5 content. The Pilot's level remains an internal target, not an official JLPT classification.

## F-06 — Punctuation convention

**Status:** PARTIALLY RESOLVED — DATA MODEL RULE CONFIRMED; HOUSE STYLE OPEN

Confirmed:
- punctuation is stored as separate instances from Character Token instances;
- source order and exact punctuation must reconstruct the source utterance;
- punctuation style is not a grammar pass/fail criterion.

Still open:
- house style for Japanese comma, full stop, ellipsis, and combined ellipsis/full-stop sequences;
- whether style variants are accepted as equivalent in any later learning activity.

The Blueprint preserves punctuation instances without normalizing or rewriting them.

## F-07 — Willingness, acceptance, commitment and confirmation

**Status:** RESOLVED AS A REQUIRED SEMANTIC DISTINCTION

The Pilot and Context contracts must preserve these as separate concepts:
- willingness/desire (e.g. 行きたい);
- response/acceptance of an invitation;
- proposal of a time or plan;
- acceptance of a proposal;
- mutual confirmation/commitment.

For D01, B's 行きたいです is recorded as willingness/acceptance of the invitation, not confirmation of the later 10:00 proposal. The time remains PROPOSED until a subsequent confirmation exists.

## Character Token Blueprint readiness

The provisional Blueprint is generated for all 13 candidate Patterns:
- 177 Character Token instances;
- 24 separate punctuation instances;
- 61 distinct grapheme values;
- all 13 pattern strings and 15 segment strings reconstruct exactly;
- duplicate graphemes retain distinct instance IDs;
- source roles remain unassigned;
- Unicode 18.0.0 is proposed as a target version, but conformance tests have not been run.

The Blueprint is suitable for structural research and test design only. It is not an approved runtime token bank.

## Remaining open gates

1. Punctuation house style.
2. Route accuracy for D02 if this dialogue is ever used to teach verified navigation.
3. Unicode 18.0.0 implementation/library choice and full GraphemeBreakTest conformance.
4. Explicit source-role assignment (REQUIRED / ALTERNATIVE / DECOY) per task blueprint.
5. Project Owner review of MC-1 and MC-2A/B/C/D contracts.
6. ECP-1 license clearance for any external corpus.
7. Explicit authorization before ECP-MC-3 implementation.

All four linguistic dimensions remain Unverified. Human review was not performed. No player-facing or benchmark approval is granted.


## 10. O-12 / O-13 / O-14 / O-15 Design Closure — 2026-12-02

**Status:** These design questions are CLOSED_FOR_DESIGN by explicit scope restrictions. This does not promote any Pilot linguistic or factual status.

- **O-12 Source roles:** REQUIRED / ALTERNATIVE / DECOY are task-scoped. No role can be inferred from primary/alternative Candidate Pattern labels. Current Blueprint roles remain UNASSIGNED until a task target and evidence exist.
- **O-13 D02:** D02 is restricted to dialogue-response, response-receipt, acknowledgement and context-semantics research. Route accuracy, landmarks, distance and successful arrival remain UNVERIFIED. It is excluded from verified navigation instruction and player-facing route-learning use.
- **O-14 Punctuation:** preserve exact Pilot source punctuation. New Pilot-authored Japanese defaults to 、 and 。; other marks are source/register/intent-driven. No normalization or punctuation scoring until human editorial approval of a versioned style guide.
- **O-15 Level label:** permitted label is “N5-compatible target (internal provisional rubric v0.1)” only. No official/exhaustive JLPT claim. The rubric is an internal heuristic, and items without adequate evidence remain LEVEL_UNVERIFIED.

No source utterance, route fact, role assignment or linguistic evaluation status is changed by this closure.