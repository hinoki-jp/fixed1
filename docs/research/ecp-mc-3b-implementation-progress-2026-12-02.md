# ECP-MC-3B — Dialogue Session and Context Core Progress Report

**Date:** 2026-12-02  
**Status:** ACCEPTED_FOR_RESEARCH_ONLY — 3B ACCEPTANCE GATE CLOSED  
**Research branch:** `study/japanese-example-corpus-pipeline`  
**Latest tested commit:** `27caa038b82b8a7e0feef337cb1716f0fa35d01f`

## 1. Current evidence

Latest CI run: [Run #330](https://github.com/hinoki-jp/fixed1/actions/runs/46916570097)

| Item | Verified result |
|---|---|
| Branch | `study/japanese-example-corpus-pipeline` |
| Commit | `27caa038b82b8a7e0feef337cb1716f0fa35d01f` |
| Python | CPython 3.13.18 |
| Research dependency | exact `regex==2026.11.30` |
| Dependency check | PASS |
| `compileall` | PASS |
| ECP-MC research tests | **156 passed, 0 failed, 0 skipped** |
| Full existing repository tests | **187 passed, 0 failed, 1 skipped** (GiNZA model integration only) |
| Runtime dependencies for full suite | `regex==2026.11.30`, `SudachiPy==0.7.0`, `sudachidict-core==20261015` |
| Research artifact | ID `15625420725`; `sha256:0cb526c94ad1ecf7e5c8b9423274208ae015431873ede33a8f175cacb7293b5d` |
| Full-suite artifact | ID `15624668298`; `sha256:d24031b1744158d17753076042ac5ea759740033cabb5527246b3a48aa1cac2a` |
| Artifact inspection | Both artifacts downloaded; all 153 research results and full-suite summary/runtime/dependency records inspected |

The earlier 144-test result was an intermediate checkpoint only. Final 3B closure is based on the complete MC-08–MC-25/MC-52 matrix, O-01/O-02 invariant evidence and both successful Run #330 jobs.

## 2. Implemented 3B capabilities

### 2.1 Dialogue Session and submission history

- Transient in-memory Dialogue Session with explicit revision preconditions.
- One Turn represents one communicative contribution by one Speaker.
- Multiple Utterance Segments are explicit, ordered records; segment indexes may be sparse when the source explicitly says so.
- Learner submission stores a canonical immutable copy of the 3A ReconstructionResult, including workspace revision, assembled utterance, source references and construction history reference.
- Session validation rechecks the canonical JSON, hash, Turn/Speaker/revision metadata and exact reconstruction from the explicit Segments.
- Learner confirmation is a separate event; it does not mutate the immutable submission, Context Item lifecycle or four-dimension evaluation. Confirmation is rejected for a superseded Turn revision or a stale Turn awaiting dependency review.
- Restart creates a new empty transient Session; the old in-memory object and its snapshot remain unchanged. No persistence layer is introduced.

### 2.2 Context Engine and Participant Knowledge

- Context Items, ordered Status Events, deterministic Context Snapshots and Deltas are separate from Transcript and Dialogue Session history.
- A Context Item without a source Turn must explicitly set `initial_context=True`; initial Context Items cannot claim Turn/Pattern/Segment provenance.
- Snapshot identity is derived from canonical deterministic JSON and includes explicit policy version/inputs and content hash.
- Lifecycle statuses remain distinct: ASSERTED, PROPOSED, QUESTIONED, ANSWERED, ACCEPTED, CONFIRMED, DECLINED, RETRACTED, SUPERSEDED and UNRESOLVED.
- Dependency staleness remains a separate axis: CURRENT, STALE, STALE_REVIEW_REQUIRED and RECONFIRMED.
- Status Events preserve actor, action, target, scope, evidence, Turn/Pattern/Segment provenance and policy/review metadata.
- Follow-up Status Events must preserve exact source Turn and Pattern identity and use only source Segments belonging to the Context Item; when Segment provenance exists, the exact supporting Segment is mandatory.
- Delivery, acknowledgement, knowledge, belief, acceptance, confirmation and commitment remain separate participant-scoped states.
- Dependency invalidation uses dependency intersection; uncertain impact remains STALE_REVIEW_REQUIRED. Review resolution preserves prior lifecycle status and requires reviewer/evidence.

### 2.3 Context Bridge, Dialogue Thread and Branch

- Bridge creation requires explicit selection or exclusion for every Context Item in the exact source Snapshot.
- Bridge records pin exact source and target Dialogue revisions, Snapshot IDs and SHA-256 hashes.
- Bridge access requires the exact target Snapshot, recipient scope and a human-reviewed Bridge.
- Exact carry, summary transfer, participant handoff and reference-only semantics are distinct. Summary transfer requires an explicit source-mapped summary for each selected Item and preserves source status/provenance.
- Bridge creation/visibility does not mutate target Context or Participant Knowledge.
- Delivery and acknowledgement require separate evidence. The evidence projection never infers known, believed, accepted or confirmed from delivery/acknowledgement.
- Dialogue Branches pin an exact parent Dialogue revision and do not inherit Local Context implicitly.
- If a Bridge is attached to a Branch, its source must match the exact direct parent Dialogue/revision, and the Branch pins the Bridge's exact revision and content hash. A later Bridge revision does not silently change the Branch's historical reference.

### 2.4 Referent resolution and reusable knowledge

- Referent resolution uses only the exact supplied Context Snapshot and caller-authorized Context Item IDs; there is no Transcript fallback.
- Candidate lifecycle statuses are preserved in the resolution result; stale candidates require review, conflicting semantic values remain ambiguous, and DECLINED/RETRACTED/SUPERSEDED/UNRESOLVED candidates return NOT_CURRENT without a resolved value.
- Reusable Knowledge Candidates require examples from at least two distinct Dialogues, preserve exact source Snapshot hashes/status/evidence, and remain unapproved until human review.
- Reuse requires an approved Candidate and an exact target Snapshot. The reuse reference pins both Candidate hash and target Snapshot identity/hash.
- Reuse carries generalized content only; it does not copy event-specific dates, locations, participants or Local Context into the target Dialogue.

### 2.5 Alternative Pattern evidence

- Added an explicit Pattern Review Evidence model and exact Pattern/Dialogue/Turn/Segment matcher.
- A candidate is recognized as a reviewed alternative only when the exact source mapping matches and the relation is explicitly `alternative_draft` with human REVIEWED/APPROVED status, reviewer identity and evidence.
- AI_REVIEWED_RESEARCH_ONLY remains UNVERIFIED.
- Recognition of an alternative Pattern does not assign Grammar, Naturalness, Context or Meaning scores; all four dimensions remain Unverified.
- An integration test uses the actual Pilot alternative Pattern and verifies that it remains Unverified because no Human Review has occurred.

## 3. Key regression coverage in the 144-test suite

The suite includes tests for:
- immutable submission snapshots, exact Segment reconstruction, learner confirmation separation and transient restart;
- deterministic Context Snapshot hashes, policy inputs, event ordering, deltas and canonical payload integrity;
- distinct lifecycle and participant knowledge states;
- exact Turn/Pattern/Segment provenance on Status Events;
- dependency intersection, overlapping invalidation, upstream-first review, stale revision rejection and evidence-backed reconfirmation;
- explicit Bridge selection/exclusion, summary mapping, source/target Snapshot identity/hash, recipient scope and separate delivery/acknowledgement;
- no implicit knowledge/belief/acceptance promotion;
- isolated Branches, exact parent revisions, Bridge-to-parent matching and Bridge revision/hash pinning;
- exact referent access lists, ambiguity, stale referents and no Transcript fallback;
- cross-Dialogue Knowledge Candidate requirements, human approval, exact target hash and no event-context carry-forward;
- Pattern evidence review gates, exact alternative Pattern mapping, actual Pilot alternative status and four-dimension Unverified preservation;
- end-to-end actual Pilot Composition → submission → Dialogue History → Context → Bridge → Branch → Knowledge Reuse separation.

## 4. Scope review

The comparison from the 3A accepted baseline to the latest tested 3B commit shows changes limited to:
- `.github/workflows/ecp-mc-3a-core-tests.yml` (research test workflow only);
- `src/research/ecp_mc/`;
- `tests/research/ecp_mc/`;
- `docs/research/`.

No changes were present in `app.py`, `gameplay_test_app.py`, `prototype_app.py`, existing `src/game/`, Sentence Engine, Dictionary Engine, Scenario v1, SentenceData v2, CTF, Player Data or production requirements. No external corpus, `jitendex.db`, CT-5, persistent player data, production integration, merge or deploy was introduced.

## 5. Remaining acceptance work and limitations

**3B is not yet accepted.** Before closure, the remaining work is:

1. Complete a source-level audit against every MC-08–MC-25 and MC-52 acceptance item, recording exact test/evidence mapping and any uncovered criteria.
2. Run the full existing repository regression suite as required by the implementation plan. The first full-suite CI attempt (#293) failed during dependency installation before any repository tests ran: the unpinned existing requirements attempted to build `spacy → thinc → blis` from source under CPython 3.13.18 and Cython failed compiling `blis/py.pyx`. This is an environment/dependency-build failure, not a test assertion or 3B code failure. A second attempt on Python 3.12 failed for the same legacy dependency path: the unpinned requirements resolved to spaCy 3.6.1 / thinc 8.1.12 and failed while compiling `thinc/backends/numpy_ops.pyx` because its build environment used Cython 0.29.37 against NumPy 2 headers. To avoid turning this research milestone into a global dependency migration, the full-suite job now installs only the pinned ECP dependency plus the repository's existing Sudachi runtime packages (`sudachipy==0.7.0`, `sudachidict_core==20261015`) and runs the complete `tests/` tree. The optional real-GiNZA integration test is expected to skip because the large model is not installed; all non-GiNZA tests should execute. The ECP-MC job remains on Python 3.13.18.
3. Verify the changed-file and protected-file scope again at the final 3B candidate commit.
4. Review any remaining edge cases in Context lifecycle, Bridge recipient-level evidence, Branch revision references and Knowledge reuse invalidation.
5. Update the acceptance matrix only after the above evidence exists.

Known limitations:
- No Human Linguistic Review has been performed. Grammar, Naturalness, Context and Meaning remain Unverified for Pilot language content.
- Pilot source roles remain UNASSIGNED; no role is inferred from Pattern labels.
- AI_REVIEWED_RESEARCH_ONLY is not Human Review, linguistic approval or player-facing approval.
- The CI environment tested here is Linux CPython 3.13.18; cross-platform behavior is not established.
- ECP-MC-3C UI remains blocked until 3B acceptance. 3D and 3E remain separate staged milestones with their own scope/source/evidence gates.

## 6. Next step

The source-level review and [3B Acceptance Evidence Matrix](ecp-mc-3b-acceptance-evidence-matrix-2026-12-02.md) are complete. Under the Project Owner's instruction on 2026-12-02, the 3B Acceptance Gate is closed for Research-only scope. 3C remains blocked pending separate authorization; no merge/deploy or linguistic/factual status promotion is permitted.

### Run #330 final evidence

- ECP-MC isolated suite: 156/156 passed, 0 skipped.
- Full existing repository suite: 187 tests, 0 failures, 1 explicitly skipped optional GiNZA integration test.
- CPython 3.13.18; `compileall` passed in both jobs.
- Both Run #330 artifacts were downloaded and inspected; exact IDs and digests are listed in Section 1.
- Additional guards verified: stale/superseded Turn submissions cannot be learner-confirmed; Context Items require source Turn provenance or explicit initial-context designation; non-current referents are not returned as current values; duplicate Context Status Event replay is idempotent and conflicting replay is rejected.


### Full-repository regression attempt #293 (historical; superseded by Run #330)

- ECP-MC isolated job: PASS (144/144).
- Full repository job: BLOCKED during `pip install -r requirements.txt`, before compile or test execution.
- Failure chain: `spacy` build requirements → `thinc` → `blis`; Cython raised `CompileError: blis/py.pyx` on CPython 3.13.18.
- No full-repository test result can be claimed from this run.
- The full-repository job's Python version was changed to 3.12 only for the regression environment, aiming to use compatible binary wheels. This does not change the project's runtime requirement or the 3A/3B research dependency pin.
- Retry awaits the next workflow run.


### Full-repository regression attempts #293–#296

- #293 (CPython 3.13.18): the full-repository job failed during installation because the unpinned requirements backtracked to an older spaCy/thinc/blis build chain; no tests ran.
- #294 (CPython 3.12.16): the same dependency backtracking selected spaCy 3.6.1 and thinc 8.1.12; Cython 0.29.37 failed against the NumPy 2 build headers before test execution.
- #295/#296 confirmed the ECP-MC isolated job continued to pass, but the full-suite environment issue was not resolved by changing Python minor version alone.
- The workflow now avoids installing unrelated production/app requirements for regression tests. It installs exact `regex==2026.11.30`, `sudachipy==0.7.0`, and `sudachidict_core==20261015`, then runs all test modules under `tests/`. The optional GiNZA integration test may report a skip because its model is not installed; the skip will be explicitly recorded.
- This is a CI-only test-environment choice. No production requirements file has been changed.


## Final Acceptance Closure — Run #330

**Decision:** ECP-MC-3B **ACCEPTED_FOR_RESEARCH_ONLY**; the 3B Acceptance Gate is closed under the Project Owner's instruction in chat on 2026-12-02.

- Tested Branch: `study/japanese-example-corpus-pipeline`
- Tested Commit: `27caa038b82b8a7e0feef337cb1716f0fa35d01f`
- CI: [Run #330](https://github.com/hinoki-jp/fixed1/actions/runs/46916570097); both jobs PASS.
- Isolated ECP-MC research suite: **156 passed, 0 failed, 0 skipped**.
- Full existing repository regression: **187 tests, 0 failures, 1 explicit optional GiNZA integration skip**.
- CPython 3.13.18; exact research dependency `regex==2026.11.30`; compile checks passed.
- Research evidence artifact: `15625420725`, SHA-256 `0cb526c94ad1ecf7e5c8b9423274208ae015431873ede33a8f175cacb7293b5d`.
- Full-repository evidence artifact: `15624668298`, SHA-256 `d24031b1744158d17753076042ac5ea759740033cabb5527246b3a48aa1cac2a`.
- Acceptance matrix: [ECP-MC-3B Acceptance Evidence Matrix](ecp-mc-3b-acceptance-evidence-matrix-2026-12-02.md), including MC-08–MC-18, MC-19–MC-25, MC-52 and O-01/O-02 additional invariants.

**Limits remain binding:** Research-only; no approval of Japanese wording, Segment boundaries, factual claims, or any of the four linguistic dimensions. The actual Pilot alternative remains AI-reviewed research-only and Unverified. The GiNZA model integration test remains skipped in the minimal full-suite environment. ECP-1/source rights, player-facing use, 3C UI, Game Runtime integration, protected files, merge and deployment remain outside this acceptance.
