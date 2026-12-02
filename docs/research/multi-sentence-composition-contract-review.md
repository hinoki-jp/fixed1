# ECP-MC Cross-Contract Consistency Review

**สถานะ:** Documentation review completed; contracts remain Draft for explicit user review  
**Workstream:** ECP Multi-Sentence Composition  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Review scope:** MC-1 Test Contract and Pilot Fixture, MC-2A Context and Continuity, MC-2B Engine Interoperability, MC-2C Dialogue-to-Article Transformation, MC-2D Composition Core and Workspace, Technical Architecture, Experiment Plan  
**Implementation status:** No runtime, UI, importer/exporter, corpus ingestion, or production integration implemented by this review.

---

## 1. Executive result

The cross-contract review found several semantic ambiguities and one documentation gate mismatch. The affected contracts and planning documents have been updated on this branch.

The review focused on preventing accidental authority escalation, information leakage across participants/dialogues, identity loss during exchange, incomplete article provenance, and implementation starting before all four technical contracts are reviewed.

**Result:** The identified documentation inconsistencies listed in Section 2 have been corrected. This is not approval of the contracts, fixture language, or implementation. MC-1 and MC-2A/B/C/D remain subject to explicit review and approval before ECP-MC-3.

## 2. Findings and resolutions

### CR-01 — Context visibility was too easy to confuse with Participant Knowledge

**Risk:** A Context Bridge recipient scope could be interpreted as proof that every participant in the destination Dialogue had received, understood, or believed the transferred information.

**Resolution in MC-2A:**
- Clarified that recipient scope grants access to selected Context; it does not automatically update `communicated_to`, `known_by`, or `believed_by`.
- Added an explicit `knowledge_transfer` field with `NONE / DELIVERED / ACKNOWLEDGED` semantics and participant-level evidence.
- Clarified that delivery and acknowledgement are separate events.
- Strengthened MC-20 and MC-23 to test that visibility does not silently become knowledge.

### CR-02 — Canonical Entity IDs and session-scoped Character Token IDs were not explicitly reconciled

**Risk:** MC-2B's portable canonical identity could be read as requiring every Character Token instance ID to remain globally stable across sessions, contradicting MC-2D's session/fixture-scoped instance identity.

**Resolution in MC-2B and MC-2D:**
- Added a scoped-instance identity rule.
- `character_instance_id` is unique within its declared session + fixture revision scope, not a global canonical ID.
- Export must preserve the scoped ID, scope descriptor, source blueprint/item mapping, and provenance.
- Import may create a new destination-local instance ID, but must preserve source identity and mapping.
- Equal visible graphemes remain separate instances; text-based deduplication is prohibited.
- Strengthened MC-33 to include scoped IDs, multiplicity, and source mappings in round-trip preservation.

### CR-03 — Article evidence did not explicitly cover contextual facts and participant knowledge

**Risk:** An article claim about an accepted plan, confirmed event, cross-dialogue continuity, or a participant's knowledge could be traced only to transcript text, which does not prove those context semantics.

**Resolution in MC-2C:**
- Extended Evidence Record references to include Context Item/Event IDs, Context Snapshot ID/revision, Context Bridge ID/revision, and participant-knowledge references when relevant.
- Added claim dependency references for source, context, bridge, and reusable-knowledge inputs.
- Clarified that transcript spans alone cannot prove shared knowledge or accepted/confirmed state.
- Updated source-revision invalidation to traverse content and context dependencies.
- Strengthened MC-27 and MC-38 to test context lineage and selective staleness.

### CR-04 — Learner confirmation and Context Item confirmation shared an ambiguous status name

**Risk:** MC-2D used `CONFIRMED` for a learner submission while MC-2A uses `CONFIRMED` for a Context Item lifecycle state. This could accidentally make a learner action look like evidence that an event or proposal was confirmed.

**Resolution in MC-2D:**
- Renamed the submission state to `LEARNER_CONFIRMED`.
- Reserved `Context Item.status=CONFIRMED` for MC-2A's context lifecycle.
- Explicitly stated that learner confirmation records an immutable submission/history event only.
- Context Item status changes such as `ACCEPTED` or `CONFIRMED` require separate fixture-defined evidence.
- Strengthened MC-47 and the additional invariants.

### CR-05 — ECP-MC-2D was omitted from some implementation gates and validation ranges

**Risk:** The plan and test contract described four MC-2 technical contracts, while some architecture/gate wording still named only MC-2A/B/C and the earlier MC-01–MC-34 test range.

**Resolution in the Experiment Plan, Technical Architecture, and Test Contract:**
- All four contracts MC-2A/B/C/D are required for cross-contract review and explicit approval before ECP-MC-3.
- ECP-MC-4 validation now covers MC-01–MC-52 and the end-to-end growth test.
- The MC-1 review gate explicitly includes MC-2D learner-confirmation/state semantics.

### CR-06 — Capability spelling defect in MC-2B

**Risk:** The capability name `preserve_relations` had a malformed closing delimiter.

**Resolution:** Corrected the capability spelling.

### CR-07 — Context status transitions needed explicit actor and scope evidence

**Risk:** A Context Item status such as ACCEPTED could be interpreted as a collective agreement even when the source utterance only evidenced one participant's acceptance.

**Resolution in MC-2A and the pilot fixture:**
- Added Context Status Event references with previous/new status, actor participants, source Turn/Segment, status scope, evidence, and policy version.
- Clarified that participant-specific acceptance does not imply collective agreement.
- Added actor-scoped draft evidence to each pilot state update, using the enclosing Turn's Speaker as the draft actor.
- All added status evidence remains `NEEDS_REVIEW`; this is structural provenance, not linguistic approval.

### CR-08 — Pilot fixture needed explicit snapshot references and aligned question/proposal lifecycles

**Risk:** The fixture used prose-only `context_before_turn` descriptions without stable snapshot IDs, and some question/proposal states remained open or proposed after the dialogue transition summary treated them as answered, declined, or accepted.

**Resolution in MC-2A, MC-1 Test Contract, and Pilot Fixture:**
- Added versioned Context Snapshot references before each Turn and deterministic snapshot records at each turn boundary.
- Added active Context Item state references, source Status Event IDs, Participant Knowledge references, and policy/review metadata to snapshots.
- Added Participant Knowledge records for evidenced `COMMUNICATED_TO` delivery only; no automatic `KNOWN_BY` or `BELIEVED_BY` promotion.
- Added `ANSWERED` as a Context Item status distinct from `ACCEPTED`, and separated event_type from status.
- Aligned the pilot transitions: invitation/proposal acceptance, question answering, Saturday proposal decline, and Sunday proposal acceptance now have explicit actor/scope/evidence events.
- All fixture records remain `NEEDS_REVIEW`; snapshots being structurally present does not approve their linguistic or contextual interpretation.

### CR-09 — Multi-segment Turn provenance was not explicit enough for Context Events

**Risk:** D01-T02 contains an acceptance followed by a time question in one Turn, and D03-T02 contains a decline followed by a Sunday alternative. Turn-level provenance alone cannot prove which segment supports each Context Status Event.

**Resolution in MC-1, MC-2A, and Pilot Fixture:**
- Added explicit ordered `utterance_segments` to every candidate Pattern, with stable Segment IDs, sequence, exact text, communicative function, and `NEEDS_REVIEW` status.
- Added a reconstruction invariant: ordered Segment text must concatenate to the exact candidate utterance.
- Added `source_pattern_id` and `source_utterance_segment_id` to each applicable Context Status Event and linked Participant Knowledge records to the same source.
- D01-T02 acceptance maps to Segment 1 and the time question maps to Segment 2.
- D03-T02 Saturday decline/constraint maps to Segment 1 and Sunday alternative maps to Segment 2.
- Added MC-51 and MC-52 for multi-segment reconstruction and event-level segment provenance.
- All Segment boundaries remain `NEEDS_REVIEW`; this structural addition is not a human linguistic approval.

## 3. Test ID allocation and coverage map

The current allocation is non-overlapping and intentionally grouped by behavior:

| Contract | Test IDs | Coverage |
|---|---:|---|
| MC-1 base contract | MC-01–MC-18 | Character construction, two modes, punctuation, multi-turn sequence, alternatives, uncertainty, revision |
| MC-2A Context and Continuity | MC-19–MC-25 | Context scope, Participant Knowledge, Bridges, dependencies, staleness, branches |
| MC-2C Article Transformation | MC-26–MC-28, MC-35–MC-40 | Evidence/Claim traceability, synthesis, inference, contradictions, derived revisions, article exchange |
| MC-2B Interoperability | MC-29–MC-34 | Adapter capabilities, lifecycle, identity mapping, package exchange, loss handling |
| MC-2D Composition Core and Workspace | MC-41–MC-50 | Token identity, inventory, grouping, mode parity, state transitions, grapheme segmentation |\n| Cross-contract Segment Provenance | MC-51–MC-52 | Multi-segment Turn reconstruction and Context Status Event source attribution |

The numerical order is not the implementation order. MC-2C's test group is intentionally split around MC-2B's interoperability tests.

### Structural verification of Pilot Fixture v0.1

The fixture was parsed and its references checked after the context-state updates:

- 3 Dialogues and 9 Turns;
- 14 Context state updates and 14 unique Status Event IDs;
- 12 versioned Context Snapshots (initial + after each Turn);
- 14 Participant Knowledge records, limited to `COMMUNICATED_TO` evidence;
- all Turn and transition snapshot references resolve;\n- all 13 candidate Patterns have 15 explicit Segment records whose text reconstructs the original utterances;\n- all 14 Context Status Events and their Participant Knowledge records resolve to a source Pattern and Segment;
- all snapshot Status Event and Participant Knowledge references resolve;
- no duplicate or missing MC-01–MC-52 test IDs;
- all Turn review statuses remain `NEEDS_REVIEW`;
- all four evaluation dimensions remain `Unverified`.

This is structural consistency verification only. It does not certify Japanese grammar, naturalness, context suitability, meaning, or release rights.

## 4. Cross-contract invariants now made explicit

1. Transcript, Dialogue State, and Participant Knowledge remain separate.
2. Context Bridge transfers only explicitly selected Context; it does not silently make all participants know or believe it.
3. Event Context and reusable learning knowledge remain separate.
4. Canonical Entity IDs and scoped instance IDs are different identity classes.
5. Character Token instances with equal graphemes remain independently addressable.
6. Word-first and Sentence-first use the same inventory and normalized output contract.
7. Learner submission confirmation is not linguistic approval and is not Context Item confirmation.
8. Context Delta application follows reviewed fixture policy; unverified/incomplete work cannot silently establish confirmed facts.
9. Article claims preserve both content provenance and contextual provenance when the claim depends on context.
10. Source revision invalidates only derived claims/sections that depend on changed revisions; unaffected sections remain current.
11. Import/export cannot auto-promote review or approval status.
12. Context status changes carry actor, scope, and evidence; participant-specific acceptance is not collective agreement.
13. Every Turn references a versioned Context Snapshot; snapshots retain status-event and participant-knowledge lineage.
14. Question ANSWERED, proposal ACCEPTED/DECLINED, and learner submission confirmation remain distinct states.
15. Multi-segment Turn provenance is validated by MC-51/MC-52; Segment boundaries remain draft until human review.\n16. MC-1 and all MC-2A/B/C/D contracts must be reviewed and explicitly approved before ECP-MC-3.

## 5. Decisions still requiring explicit review

This review corrected documentation inconsistencies; it did not decide the following open product/research choices:

- Whether each Turn in the first pilot is limited to one utterance or may contain multiple utterance segments.
- Human linguistic review of all Japanese content, register, punctuation, and intended learner level in D01–D03.
- Whether the first pilot's complete Character Token inventories are enumerated manually or generated from reviewed pattern blueprints.
- The exact scope of prior-turn editing/reconfirmation in the first manual pilot.
- Whether in-memory-only persistence is sufficient for the first manual test.
- Whether mid-draft mode switching is included in the first pilot or tested separately; MC-2D currently proposes mid-draft switching.
- Exact Unicode EGC segmentation implementation and versioned test corpus.
- The first pilot's prompt language and display policy.
- The isolated prototype's UI technology and entry point.

These choices must be reviewed against the existing MC-1 gates. A technical default in a Draft contract is not a user approval.

## 6. Preserved boundaries

This review did not:
- modify `app.py`, `gameplay_test_app.py`, or `prototype_app.py`;
- modify Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, AnswerEvaluator, CTF, Player Data, or CT-5;
- use or add `jitendex.db`;
- ingest external corpus data or bypass ECP-1 license research;
- create Runtime, UI, Engine Adapter, Importer, Exporter, Article Engine, or persistent storage;
- approve the Japanese pilot fixture;
- merge or deploy any branch.

The three pilot dialogues remain `NEEDS_REVIEW`, and all four evaluation dimensions remain `Unverified`.

## 7. Recommended next sequence

1. Review this consistency report and the updated MC-2A/B/C/D contracts.
2. Use the [ECP-MC Review Gate Decision Register](multi-sentence-composition-review-gate-register.md) to resolve open decisions and organize the human review of the pilot fixture.
3. Record explicit approval or requested changes for the full contract set.
4. Only after approval, prepare the ECP-MC-3 implementation plan and isolated research-sandbox allowlist.
5. Keep ECP-1 source/license research separate; do not import corpus data until its gate is complete.

**Exit statement:** The cross-contract documentation review is complete for the issues listed above. The design remains Draft. No implementation authorization is implied.
