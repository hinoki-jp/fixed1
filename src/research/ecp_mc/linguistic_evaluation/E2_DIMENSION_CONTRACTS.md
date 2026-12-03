# ECP-MC Linguistic Evaluation — Phase E2 Four Dimension Contracts

## Purpose and boundary

E2 defines independent minimum-input and method-conditional readiness contracts for Grammar, Naturalness, Context, and Meaning. It builds on the immutable E1 Common Contract and emits E1 `DimensionEligibility` records. E2 performs **readiness assessment only**: it does not judge correctness, naturalness, contextual fit, or meaning.

If a required component is absent, E2 returns `NOT_ELIGIBLE`. If the task is outside the dimension's declared scope, it returns `OUT_OF_SCOPE`. In either case, no `DimensionEvaluation` is created. E1's `validate_evaluation_bundle()` remains the cross-record gate and rejects every decision other than `ELIGIBLE`.

## Four independent minimum profiles

| Dimension | Minimum components | What this profile can support | Important boundary |
|---|---|---|---|
| Grammar | `target_text`, `language` | A declared grammatical-acceptability task on a complete target unit | Context is not required by default. A method that depends on tokenization, morphology, or syntax must declare the corresponding conditional feature. |
| Naturalness | `target_text`, `language`, `register`, `genre_or_medium`, `comparison_population`, `comparable_reference_basis` | Comparison of expression against a defined register/genre and comparable population/reference basis | Frequency alone is not a naturalness judgment; grammatical acceptability does not establish idiomaticity. |
| Context | `target_text`, `language`, `dialogue_context`, `speaker_identity`, `listener_identity`, `participant_roles`, `situation_or_topic` | Assessment of contextual fit or interpretation against declared discourse/situation evidence | Text-only evidence cannot support claims about prosody or visual behavior. |
| Meaning | `target_text`, `language`, `semantic_task`, `comparison_proposition_or_representation` | A declared semantic comparison task, such as equivalence, entailment, contradiction, or reference | Sentence-level semantic tasks do not automatically require dialogue. Pragmatic speaker intent has additional requirements. |

All components are explicit and evidence-backed. A component is considered present only when a `ComponentEvidence` record names it and supplies one or more E1 `EvidenceRef` values. Unknown component names are rejected.

## Conditional method requirements

Method features make additional requirements explicit rather than silently imposing them on every task:

- Grammar: `requires_tokenization` adds `tokenization`; `requires_morphosyntax` adds `morphosyntactic_analysis`; `requires_syntax` adds `syntactic_representation`.
- Naturalness: `requires_prosody` adds `audio_signal`; `requires_visual_behavior` adds `visual_signal`.
- Context: prosody requires `audio_signal`; visual behavior requires `visual_signal`; `requires_relationship_metadata` adds `participant_relationship`; `requires_cross_conversation_speaker_history` adds `cross_conversation_history`.
- Meaning: `speaker_intent` requires dialogue context, speaker and listener identities, participant roles, relationship metadata, situation/topic, and `pragmatic_evidence`; `deictic_or_anaphoric` requires dialogue context and `discourse_referent`; `ellipsis` requires dialogue context. `requires_prosody` adds `audio_signal`; `requires_visual_behavior` adds `visual_signal`; `requires_relationship_metadata` adds `participant_relationship`.

Features not declared for a dimension are rejected. The exact feature set is embedded in the eligibility record's requirement profile identifier, so downstream validation can recover and re-check conditional requirements.

## Capability and expected result

Input: an E1 `EvaluationSubject`, a dimension identifier, an immutable `DimensionInputProfile` containing evidence-backed components and declared method features, and an eligibility record identifier.

Example: a Meaning task declares `speaker_intent` but lacks `listener_identity` and `pragmatic_evidence`. The result is an E1 `DimensionEligibility` with decision `NOT_ELIGIBLE` and those components listed as missing. It is a readiness result, not a negative judgment about the utterance. Calling `require_eligible_for_evaluation()` rejects it.

When all required components are present, the result is `ELIGIBLE`; this only authorizes a later evaluation component to proceed. It does not itself produce a linguistic score or finding.

## Integration path

Current phase: E2 contract and standalone tests. No Benchmark Adapter, benchmark ingestion, metric, language model, linguistic judgment, or Research Core mapper is implemented here.

Intended future path (not yet implemented): source/benchmark adapter supplies pinned E1 evidence references → E2 builds the dimension-specific component inventory and readiness decision → a later dimension method runs only when eligible → E1 manifest and bundle validation bind the result → a future Research Core mapper may translate the verified record into Research Core structures.

Expected successful integration: the adapter's source revisions and evidence hashes remain traceable; E2's dimension/profile/features and readiness decision are retained; E1 rejects a result whose subject, eligibility, manifest, benchmark, evidence, or method references do not match.

## Limitations and status

- E2 does not download, embed, approve, or license benchmark datasets.
- The minimum profiles are operational readiness contracts, not exhaustive linguistic theories or universal claims about every evaluation method.
- A method must declare any extra modality, syntax, history, or pragmatic evidence it actually uses.
- `audio_signal` and `visual_signal` are separate evidence components. Their presence does not certify their quality or adequacy.
- `comparison_population` and `comparable_reference_basis` must be grounded by a future adapter/method; E2 does not decide comparability.
- E2 does not infer speaker intent from an isolated word or utterance. An intent task must declare the contextual and pragmatic evidence listed above.
- No benchmark adapter or real linguistic evaluation has been implemented or tested in E2.
