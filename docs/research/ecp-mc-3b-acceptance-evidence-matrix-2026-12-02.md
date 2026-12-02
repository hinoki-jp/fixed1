# ECP-MC-3B Acceptance Evidence Matrix — 2026-12-02

**Status:** ACCEPTED_FOR_RESEARCH_ONLY — 3B ACCEPTANCE GATE CLOSED UNDER PROJECT OWNER DIRECTION  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Tested commit:** `27caa038b82b8a7e0feef337cb1716f0fa35d01f`  
**CI:** [Run #330](https://github.com/hinoki-jp/fixed1/actions/runs/46916570097)

## 1. Evidence baseline

- ECP-MC isolated suite: **156 passed, 0 failed, 0 skipped**.
- Existing repository suite: **187 passed, 0 failed, 1 skipped**.
- The one skip is `test_ginza_integration.GiNZAIntegrationTests`: GiNZA and the `ja_ginza` model are not installed in the minimal regression environment. The skip reason is present in the test log. No other existing repository test was skipped.
- CPython 3.13.18.
- Exact ECP research dependency `regex==2026.11.30`; full-suite test dependencies also include `SudachiPy==0.7.0` and `sudachidict-core==20261015`.
- `compileall`: PASS for isolated research package and repository Python sources.
- Research artifact ID: `15625420725`; SHA-256 `0cb526c94ad1ecf7e5c8b9423274208ae015431873ede33a8f175cacb7293b5d`.
- Full repository artifact ID: `15624668298`; SHA-256 `d24031b1744158d17753076042ac5ea759740033cabb5527246b3a48aa1cac2a`.
- Both Run #330 artifacts were downloaded and inspected; test counts and final summaries match the CI job logs.

## 2. MC-08–MC-18: Dialogue construction and evaluation

| Test | Expected behavior | Test evidence | Result |
|---|---|---|---|
| MC-08 | Three confirmed Turns remain visible in order | `test_dialogue_session.py::test_three_confirmed_turns_remain_visible_in_dialogue_history_order` | PASS |
| MC-09 | D01-T02 can use T01 proposal, accept and ask the time | `test_mc_context_integration.py::test_pilot_mc09_mc10_mc11_context_progression_tracks_each_turn_source` (D01 section) | PASS |
| MC-10 | D02 question → answer → delivery → acknowledgement remains distinct | Same integration test (D02 section); `test_context_engine.py::test_delivery_acknowledgement_belief_and_acceptance_are_separate` | PASS |
| MC-11 | D03-T03 accepts Sunday, not the declined Saturday proposal | Same integration test (D03 section) | PASS |
| MC-12 | Exact human-reviewed alternative Pattern is recognized as evidence | `test_pattern_evidence.py::test_exact_human_reviewed_alternative_mapping_is_recognized_without_language_promotion`; actual Pilot alternative remains AI-only in `test_mc_context_integration.py::test_actual_pilot_alternative_pattern_remains_unverified_without_human_review` | PASS |
| MC-13 | Incomplete construction remains editable and is not a wrong verdict | `test_composition_operations.py::test_incomplete_submission_is_not_marked_wrong`; `test_dialogue_session.py::test_rejects_incomplete_or_preconfirmed_composition_revisions` | PASS |
| MC-14 | Unknown/non-matching evidence does not become linguistically wrong | `test_pattern_evidence.py::test_pattern_evidence_requires_exact_pattern_dialogue_turn_and_segment_mapping` (all four dimensions remain Unverified); existing `tests/test_unverified_handling.py` regression cases | PASS |
| MC-15 | Revising an earlier Turn invalidates only explicit dependency descendants; old revisions remain inspectable; review is upstream-first | `test_dialogue_session.py::test_revising_prior_turn_invalidates_only_explicit_dependency_descendants`; `test_turn_revision_rejects_dependency_topology_changes`; `test_dependency_tracker.py` transitive/uncertain/upstream-first tests | PASS |
| MC-16 | Word-first/Sentence-first switch preserves IDs and does not infer groups | `test_composition_operations.py::test_mode_switch_does_not_infer_groups`; group/ungroup and normalized output tests | PASS |
| MC-17 | Restart creates an empty transient Session and leaves prior snapshot intact | `test_dialogue_session.py::test_transient_session_restart_starts_empty_and_preserves_old_session_snapshot` | PASS |
| MC-18 | Grammar and Context can have different independently reviewed statuses | `test_evaluation_contract.py::test_grammar_and_context_can_have_different_human_reviewed_statuses` | PASS |

### MC-15 implementation note

Dialogue Session now owns an explicit Turn Dependency State built only from `depends_on_turn_ids`; `reply_to_turn_ids` alone do not create dependency edges. Revising a Turn:
- stores the prior immutable `DialogueTurn` revision in transient revision history;
- preserves earlier LearnerSubmission snapshots with the exact `turn_revision` they recorded;
- invalidates only transitive dependent Turn IDs;
- blocks new submissions and learner confirmation for stale or superseded Turns;
- requires evidence-backed, upstream-first review before stale descendants can be submitted again;
- permits adding new Turn nodes/edges after review, provided all new dependency endpoints are fresh.

## 3. MC-19–MC-25: Context continuity

| Test | Expected behavior | Test evidence | Result |
|---|---|---|---|
| MC-19 | Resolve referents only from the supplied accessible Context Snapshot; no Transcript fallback; do not resolve declined/retracted/superseded/unresolved values as current | `test_context_lifecycle.py`: supplied-snapshot, no-fallback, THREAD_SHARED access-list, ambiguity, stale, exact-access-list and `test_declined_retracted_superseded_and_unresolved_referents_are_not_current` | PASS |
| MC-20 | Bridge transfers only explicitly selected Context Items with provenance; visibility is not knowledge | `test_context_bridge.py`: explicit selection/exclusion, recipient scope, reference-only, summary mapping, no implicit knowledge | PASS |
| MC-21 | New Dialogue Branch without a Bridge does not inherit Local Context | `test_dialogue_thread.py::test_new_branch_does_not_inherit_parent_local_context`; `test_thread_model_rejects_implicit_context_inheritance` | PASS |
| MC-22 | Invalidate only dependency descendants; uncertain impact requires review; preserve history | `test_dependency_tracker.py` transitive/uncertain/overlap/upstream-first tests; `test_context_engine.py::test_dependency_intersection_invalidates_only_dependent_context_item`; `test_separate_invalidation_chains_do_not_reinvalidate_existing_stale_items` | PASS |
| MC-23 | Bridge pins source/target revisions, selected Items and evidence; delivery/acknowledgement do not imply knowledge/belief/acceptance | `test_context_bridge.py` Bridge evidence tests; `test_dialogue_thread.py::test_branch_pins_exact_bridge_revision_and_hash`; Pilot Bridge integration assertions | PASS |
| MC-24 | Reusable Knowledge requires distinct Dialogue examples and Human Approval; no event-local Context is carried forward | `test_knowledge_reuse.py`: two-Dialogue source requirement, human approval, exact target, no date/place/participant carry-forward | PASS |
| MC-25 | Branch pins exact parent revision; branches remain isolated | `test_dialogue_thread.py`: parent revision, wrong revision, wrong source Dialogue, Bridge identity/hash and no-inheritance tests | PASS |

## 4. MC-52: Multi-Segment provenance

| Test | Expected behavior | Test evidence | Result |
|---|---|---|---|
| MC-52 | Each Context Status Event cites the exact source Pattern and Segment for the event; a later Turn may cite its own Segment without overwriting the Context Item's origin | `test_context_engine.py::test_initial_status_event_must_match_context_item_origin_provenance`; `test_followup_context_event_keeps_its_own_source_segment_mapping`; D01/D02/D03 assertions in `test_mc_context_integration.py::test_pilot_mc09_mc10_mc11_context_progression_tracks_each_turn_source` | PASS |

## 5. O-01/O-02 additional invariants

| Invariant | Expected behavior | Test evidence | Result |
|---|---|---|---|
| O-01 — deterministic replay | Rebuild the same Snapshot from initial Context, ordered Events and the same policy; canonical payload/hash must match | `test_context_engine.py::test_context_snapshot_replay_matches_and_late_event_creates_new_immutable_revision`; `test_snapshot_is_deterministic_and_policy_inputs_are_versioned` | PASS |
| O-01 — late events | A late Event creates a new Snapshot revision and does not mutate the prior Snapshot | `test_context_engine.py::test_context_snapshot_replay_matches_and_late_event_creates_new_immutable_revision` | PASS |
| O-01 — duplicate IDs | Exact duplicate Event replay is idempotent; conflicting payload under the same ID is rejected | `test_context_engine.py::test_duplicate_context_event_id_is_idempotent_and_conflicting_replay_is_rejected` | PASS |
| O-01 — provenance | Every Context Item has source Turn provenance or is explicitly marked as initial Context; initial Status Event must match that origin | `test_context_engine.py::test_context_item_requires_turn_provenance_or_explicit_initial_context`; `test_initial_status_event_must_match_context_item_origin_provenance` | PASS |
| O-01 — selective staleness | Only affected dependency descendants become stale; uncertain impact requires review; previous revisions remain traceable | `test_context_engine.py` selective invalidation tests; `test_dependency_tracker.py` transitive, overlap and upstream-first tests | PASS |
| O-02 — actor/scope/evidence | State transitions require actor, action, target, scope and evidence; missing authority/evidence is rejected | `test_context_engine.py::test_context_confirmation_requires_authority_and_evidence`; `test_context_engine.py::test_rejects_stale_revision_and_ambiguous_event_scope` | PASS |
| O-02 — knowledge semantics | Addressing, delivery, acknowledgement, knowledge, belief, acceptance and learner confirmation remain distinct and participant-specific | `test_context_engine.py::test_delivery_acknowledgement_belief_and_acceptance_are_separate`; `test_acknowledgement_without_delivery_is_rejected`; `test_context_bridge.py` non-promotion tests; `test_dialogue_session.py::test_learner_confirmation_is_separate_from_submission_and_context` | PASS |
| O-02 — multi-segment provenance | Each event cites its own exact source Turn/Pattern/Segment without overwriting the Context Item's origin | MC-52 evidence in Section 4 and D01/D02/D03 Pilot integration test | PASS |

## 6. Important interpretation limits

1. PASS means the coded structural/behavioral test passed. It does not mean the Japanese wording, Segment boundaries, or linguistic interpretation have received Human Linguistic Review.
2. The actual Pilot alternative Pattern remains `AI_REVIEWED_RESEARCH_ONLY` and UNVERIFIED. The synthetic human-review test fixture proves the gate behavior; it is not approval of Pilot content.
3. Grammar, Naturalness, Context and Meaning remain separate. Pattern matching does not assign Good/Acceptable/Needs improvement to any dimension.
4. The full repository regression has one explicit GiNZA integration skip because the model is not installed in this minimal environment. The separate GiNZA model integration behavior is therefore not verified by Run #330.
5. This matrix records test evidence, not final Project Owner acceptance. Run #330 additionally verifies initial-context provenance, non-current referent handling, and replay/idempotency rules alongside stale/superseded Turn confirmation guards. Source-level review and explicit owner closure remain required before 3B is marked accepted or 3C begins.
