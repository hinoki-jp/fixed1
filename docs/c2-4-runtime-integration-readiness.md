# Phase C2.4 — Runtime Integration Contract & Readiness

**Status:** Design-only phase; no runtime or game integration is implemented here  
**Branch:** `phase-c2-4-runtime-integration-readiness`  
**Base:** Acceptance Closure PR #16 head `342a7faf98d81e954e0f68219527e0304f5d461a`  
**Depends on:** C1 baseline, C2.1 evidence contracts, S5.0 contracts, S5.1 matcher, S5.2 policy/validator, S5.3 runtime orchestration  
**Purpose:** Define a safe, testable contract between the existing Game flow and the S5.3 Language Evaluation Runtime before any adapter or Game integration is implemented.

## 1. Phase boundary and authorization

C2.4 is a documentation and readiness phase only. It may define data contracts, mapping rules, lifecycle semantics, error semantics, and test requirements. It must not:

- modify `GameSession`, `GamePlayFlow`, `SentenceReconstructor`, Scenario Schema, C1, Sentence Engine, Sentence Reconstructor, UI, or `app.py`;
- call S5.3 from the current `GamePlayFlow.submit()`;
- add a production Evidence provider/loader, discover datasets, or approve a production Evidence source type;
- promote S4 Pilot or synthetic policy fixtures into production evidence;
- implement persistence, player accounts, scores, analytics, retries, caching, or multiplayer;
- alter the four evaluation dimensions or add aggregate scoring;
- merge any existing or new PR.

C2.5 (isolated adapter prototype) and C3 (Game integration) are separate future authorizations. Passing this design phase does not authorize either phase.

## 2. Verified baseline and integration gap

The following facts were inspected on the S5.3 branch:

1. `GamePlayFlow.submit(play)` is already an explicit submit action. It calls `GameSession.check_completion()`, `SentenceReconstructor.reconstruct()`, builds C1 `EvaluationInput`, and calls C1 `LanguageEvaluationEngine.evaluate()`. It does **not** call S5.3 `RuntimeOrchestrator`.
2. `GamePlayState` is a frozen dataclass holding Scenario, GameSession, optional progress, reconstruction, and C1 evaluation. Selection/removal/reorder/clear return new state and clear previous reconstruction/evaluation. However, `GameScenario` is only shallowly frozen: its `data` field is a nested mutable dict/list structure. The future adapter must capture a canonical deep copy at Submit and must not treat the frozen wrapper as deep immutability.
3. `GameSession` is frozen and stores ordered `SelectedTile` records, a tile bank, required token/particle-slot IDs, and a construction status. It has no implemented S5 snapshot operation.
4. `GameSession.check_completion()` determines whether required token IDs and required particle slots are present. It does not establish S5 `StructuralOutcome.VALID`.
5. `SentenceReconstructor` preserves selected tile IDs, token IDs, particle assignments, surface text, warnings, and applied punctuation-rule IDs. Its legacy `token_sequence` does not carry occurrence IDs.
6. For a repeated selected lexical `token_id`, the current reconstructor attaches a Challenge particle to the first matching token and emits a warning. This behavior is not a valid occurrence-host mapping for S5.
7. `ParticleComposer` emits separate vocabulary/particle tiles in Challenge and combined guided tiles containing vocabulary plus selected particle choices in Guided.
8. Scenario Schema v1 contains structured `context` and `communicative_intent` objects, but no explicit context/intent profile IDs or profile versions.
9. S5.0 `SubmissionSnapshot` requires explicit `TileMode`, occurrence identity, particle host occurrence identity, punctuation boundaries, and context/intent profile completeness/version.
10. S5.3 accepts immutable snapshots only. It deliberately has no GameSession/UI caller. The production Evidence source registry remains empty.

These facts mean the integration must be additive and adapter-based. Existing C1 submission behavior must not be silently rewritten during C2.4.

## 3. Target boundary

The approved target direction for a later integration is:

```text
explicit Submit action
    -> freeze one GamePlayState / selected-tile view
    -> Game-to-Snapshot Adapter
    -> structural validation
    -> immutable S5.0 SubmissionSnapshot
    -> S5.3 RuntimeOrchestrator
    -> immutable RuntimeExecution
    -> Result Consumer / presentation adapter
```

Responsibilities:

| Boundary | Owns | Must not |
|---|---|---|
| Game flow | Player-selected tile order, tile IDs, selected particle choices, current Challenge/Guided mode | Judge Japanese quality |
| Snapshot adapter | Map explicit game facts into S5.0 fields and preserve traceability | Guess occurrence/host/scope identity |
| Structural validator | Validate game submission structure and references before language evaluation | Infer linguistic correctness |
| S5.3 runtime | Match versioned evidence, apply policy, validate decision, serialize result | Read/mutate live GameSession or UI |
| Result consumer | Translate RuntimeExecution into display-safe state | Re-grade, reinterpret, or upgrade statuses |

The adapter must be a pure boundary over a captured input view. Frozen GameSession/SelectedTile values do not make the nested Scenario JSON immutable. The adapter must deep-copy and canonicalize Scenario data once at Submit. The runtime receives only a completed immutable snapshot; no GameSession, tile bank, callback, or mutable collection reference may cross the boundary.

## 4. Mode semantics: keep two axes separate

There are two different mode concepts:

- **Play mode:** `challenge` or `guided`, owned by `GameSession` / `ParticleComposer`. This controls the pedagogical presentation and tile construction.
- **S5 tile representation mode:** `SEPARATE` or `ATTACHED`, owned by the S5.0 snapshot contract. This describes whether particles are represented separately from or attached to their lexical host in the submitted tile representation.

For the currently inspected composer implementation, the explicit adapter mapping is:

| Game play mode | Current tile composition | S5 `TileMode` |
|---|---|---|
| `challenge` | vocabulary tiles and independently selectable particle tiles | `SEPARATE` |
| `guided` | combined guided tile display text with its explicit particle choices | `ATTACHED` |

This is a representation mapping, not an assertion that Challenge and Guided are the same learning mode. Preserve the original play mode as trace metadata outside the S5 logical language signature. If a future UI/composer changes the actual representation, the adapter must follow the tile contract and must not infer TileMode from a label alone.

Challenge must not reveal the communicative goal before Submit. Guided may show its approved hints. Both modes use the same four-dimension evaluation semantics and the same evidence/policy/runtime path after Submit; mode does not change the meaning of GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED, or NOT_EVALUATED.

## 5. Submit boundary contract

Only an explicit user Submit action may request language evaluation. Tile selection, removal, reorder, clear, progress checks, rendering, and hint display must never invoke S5.3.

At the Submit boundary:

1. Capture one immutable view of the current GamePlayState, selected tiles, tile bank identity, and play mode. Deep-copy `GameScenario.to_dict()` and canonicalize it using `scenario-json-canonical-v1`: UTF-8 JSON, recursively sorted object keys, compact separators, `ensure_ascii=False`, reject non-finite numbers, preserve array order and exact string code points, and compute SHA-256. Do not normalize Unicode/Japanese text. Use that same captured copy for reconstruction, validation, and scope-registry checks; apply the same rules to the exact context and communicative-intent objects.
2. Do not mutate the captured state.
3. Compute construction completeness separately from structural validity.
4. Build and validate all occurrence, particle-host, punctuation, context, and intent references.
5. If source identity, selected tile identity, or captured envelope integrity fails, return `ADAPTER_INPUT_INVALID` as an operational contract error; do not construct a substitute snapshot.
6. Run structural validation on every selected item/reference even when required elements are missing. Any structural defect in an otherwise consistent envelope takes precedence and produces `INVALID_STRUCTURE`; otherwise classify EMPTY, valid PARTIAL, or COMPLETE/VALID in that order.
7. Only a COMPLETE/VALID snapshot may enter the language-evaluation path.
8. Pass the snapshot once to the injected S5.3 RuntimeOrchestrator. A provider/runtime/contract failure is an operational error, not a language grade.
9. Bind the resulting RuntimeExecution to the exact snapshot digest. Never attach a result to a later edited construction.
10. Serialize only through the configured S5.3 ResultSerializer.

A repeated explicit Submit is a new explicit request unless a later phase defines an idempotency contract. C2.4 does not add caching or implicit retries. A subsequent edit invalidates the prior displayed result, matching the current `GamePlayFlow._after_edit()` behavior.

## 6. Construction and structural validity

The current Game completion check is a requirement-presence check. It is not the S5 structural validator.

The future adapter must map construction as follows:

| Game facts at Submit | S5.0 ConstructionState | StructuralOutcome | Runtime path |
|---|---|---|---|
| no selected tiles | EMPTY | NOT_EVALUATED | four NOT_EVALUATED / SUBMISSION_INCOMPLETE |
| invalid tile/slot/occurrence/host/punctuation/reference structure, even if other required elements are missing | INVALID_STRUCTURE | INVALID with stable issue codes | four NOT_EVALUATED / STRUCTURE_INVALID |
| no structural defects and required elements are missing | PARTIAL | NOT_EVALUATED | four NOT_EVALUATED / SUBMISSION_INCOMPLETE |
| no structural defects and all required elements are present | COMPLETE | VALID | may enter S5.3; each language dimension may still be UNVERIFIED |

The adapter must not map Game `COMPLETE` directly to S5 `COMPLETE/VALID`. It must not use a language status to represent structural invalidity. Unknown tile kinds, dangling particle hosts, duplicate slot assignment, ambiguous repeated token hosts, malformed punctuation mapping, or a surface/occurrence mismatch must fail structural validation closed.

## 7. Occurrence and particle-host identity

S5.0 matching is occurrence-based, not set-of-token-IDs matching.

- Each lexical occurrence must have a unique, deterministic occurrence ID tied to the selected game tile instance, and a contiguous sequence index based on the final reconstructed surface order.
- Repeated identical lexical text at different positions must remain distinct occurrences.
- Each particle occurrence must also have its own occurrence ID. A composed Challenge particle tile may link to multiple slots, but current `GameSession` requires explicit selection of exactly one linked slot and stores only that selected `ParticleChoice`; one selected tile therefore creates exactly one particle occurrence. Unselected slot alternatives create no occurrence.
- Each particle assignment must reference exactly one particle occurrence and exactly one lexical host occurrence.
- Challenge host resolution must be unique. Zero or multiple matching lexical host occurrences is INVALID_STRUCTURE. Do not copy the current reconstructor's "first matching token_id" fallback into the adapter.
- Guided tile particle choices must map to their explicit slot and the lexical occurrence represented by that same guided tile. The lexical text comes from the captured Scenario vocabulary entry selected by `token_id`; combined `display_text` is checked against lexical text plus the explicit particle choices but is never split heuristically.
- `ParticleComposer` rejects duplicate `token_id` entries in the Blueprint, but can create multiple Guided variants for one Blueprint token. Selecting two distinct variants with the same `token_id` is invalid (`GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`); it is not a repeated lexical occurrence. Repeated surface text is allowed when represented by distinct token IDs/Blueprint positions.
- The adapter must preserve both source tile order and final reconstructed occurrence order. They are not interchangeable: Challenge particles may be selected at a different row position but reconstructed beside their explicit host.
- No suffix stripping, guessed IDs, fuzzy text matching, dictionary lookup, automatic particle reassignment, or host repair is permitted.

The detailed mapping and failure rules are in `c2-4-game-to-snapshot-mapping.md`.

## 8. Context/Intent scope is separate from structural validity

Scenario Schema v1 provides descriptive context and communicative-intent data, but the current model does not expose the profile IDs and profile versions required by S5.0.

Keep these questions separate:

- **Structural validity:** Are selected tiles, occurrence identities, particle hosts, punctuation, and reconstructed surface internally consistent?
- **Scope completeness:** Are the Context/Intent profile IDs, profile versions, and exact scope bindings available and current enough for evidence matching?

A structurally valid complete construction remains `COMPLETE / VALID` when the registry is absent or stale. In that case, scope is `NOT_DEFINED/INCOMPLETE`; it is not a structural defect or an operational error. A defect in occurrence, particle-host, punctuation, or surface mapping remains `INVALID_STRUCTURE / INVALID`, independent of registry state.

Do not fabricate `context_id`, `intent_id`, profile versions, or completeness from display text. Do not change strict Scenario Schema v1. A later adapter must resolve a separately versioned registry against canonical digests of the exact captured Scenario context/intent objects. A missing or stale binding is rejected and represented as incomplete scope, never a wildcard.

The current S5.1/S5.2 behavior is specific: if either profile is incomplete, S5.1 produces `CONTEXT_SCOPE_INCOMPLETE` match attempts and S5.2 returns four independent `UNVERIFIED` decisions with that reason. The runtime path remains valid; this is not `NOT_EVALUATED` and not an operational failure. C2.5 can prove this with a `TEST_ONLY_UNVERIFIED` snapshot and an empty test-isolated Evidence Bundle path, without profile IDs, Evidence Records, or a production-provider call.

S5.0 has no standalone registry-schema-version field. Preserve its contract by placing a deterministic qualified token in each profile-version field:
`scope-binding-version-v1:` + SHA-256 of canonical JSON `[registry_schema_version, raw_profile_version]`.
Keep raw registry/profile versions, record identity, digests, and provenance in the adapter trace. A registry version change therefore changes the qualified profile-version token and S5.0 snapshot digest, which is bound into RuntimeExecution. Match Specs must use the same qualified token.

The registry is internal evaluation-scope metadata and must not reveal the hidden communicative goal in Challenge UI before Submit. Synthetic registry records are permitted only in isolated tests and are not production Evidence.

## 9. Four-dimension result consumption

The result consumer must preserve the exact four-dimension order and separation:

1. Grammar
2. Naturalness
3. Context
4. Meaning

Allowed dimension statuses remain those defined by the S5.0/S5.2 contracts: GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED, and NOT_EVALUATED. Statuses are not interchangeable:

- GOOD / ACCEPTABLE / NEEDS_IMPROVEMENT require eligible, approved, verified, in-scope evidence.
- UNVERIFIED means no justified quality conclusion is available, including no match, excluded evidence, incomplete scope, or conflict.
- NOT_EVALUATED means the construction or structure was not eligible for language evaluation.
- No match is not negative evidence.
- No evidence must never default to NEEDS_IMPROVEMENT.
- A conflict remains UNVERIFIED with its explicit reason and review requirement.
- Structural issues remain outside the four language dimensions; do not present them as Japanese quality feedback.
- Do not average, rank, collapse, or compute a total score across dimensions.

The consumer must display the runtime result as returned. It may translate approved status/reason labels for the UI, but it must not reinterpret the evidence or manufacture feedback. S5.3 serialization and RuntimeExecution provenance remain authoritative.

## 10. Error and lifecycle contract

Three outcomes must remain distinct:

| Category | Examples | Meaning | User-facing treatment |
|---|---|---|---|
| Non-evaluable submission result | EMPTY, PARTIAL, COMPLETE/NOT_EVALUATED, INVALID_STRUCTURE | A valid evaluation result envelope with NOT_EVALUATED dimensions | Explain what is missing or structurally invalid; do not mark the Japanese answer wrong |
| Language-evaluation result | GOOD, ACCEPTABLE, NEEDS_IMPROVEMENT, UNVERIFIED per dimension | Runtime completed and returned a policy decision | Display the four dimensions and evidence-backed explanation |
| Operational/contract failure | Adapter exception, invalid snapshot, provider exception, bundle/version mismatch, validator rejection, serialization failure | Evaluation did not complete reliably | Show a non-punitive technical error; preserve the attempt; do not create a language grade or silently retry/fallback |

The complete error taxonomy, ordering, and lifecycle are in `c2-4-submit-result-lifecycle-contract.md`.

## 11. Challenge / Guided compatibility requirements

- Challenge and Guided may differ in hints, tile presentation, and particle attachment representation only where the Scenario/composer contract explicitly defines it.
- Challenge must keep the communicative goal hidden until after Submit. The adapter/runtime must not send goal text to a Challenge-facing display channel.
- Guided may expose its explicitly authored training hints, but must not receive a different or easier evaluation policy merely because it is Guided.
- Both modes must produce equivalent S5 logical signatures for equivalent submitted Japanese constructions, despite their different tile representation.
- If a Challenge and Guided construction are intended to be equivalent, their occurrence sequence, particle slot/value/host mapping, and punctuation-sensitive facts must match exactly after normalization.
- If parity cannot be established, return a structural/mode-mapping error or an ordinary no-match UNVERIFIED result as appropriate; never rewrite the player's particle choice to force parity.

## 12. Compatibility and migration rules

- C1 public types, Hybrid v1 behavior, and `GamePlayFlow.submit()` remain unchanged during C2.4.
- C2.1 evidence contracts and S5.0–S5.3 contracts remain unchanged.
- Scenario Schema v1 remains strict; no new keys are added.
- GameSession, SentenceReconstructor, Sentence Engine, UI, and `app.py` remain untouched.
- The future integration must use a new additive adapter boundary. It must not retrofit occurrence identity into C1 or change the C1 matcher to consume S5 snapshots.
- The existing C1 submit path must be replaced or explicitly routed only in a separately approved C3 integration slice. There must not be two simultaneous grading paths for one Submit.
- S5.3 production source allowlist remains empty until a separate evidence-source approval decision. With no approved source, a valid live submission may still be UNVERIFIED.
- S4 Pilot and synthetic policy fixtures remain TEST_ONLY.

## 13. C2.4 deliverables

This phase records four design artifacts:

1. `c2-4-runtime-integration-readiness.md` — architecture, boundaries, decisions, and readiness conditions.
2. `c2-4-game-to-snapshot-mapping.md` — field-by-field mapping, occurrence identity, tile modes, structural validation rules, and scope registry.
3. `c2-4-submit-result-lifecycle-contract.md` — Submit semantics, result consumption, lifecycle, and operational error taxonomy.
4. `c2-4-integration-test-matrix.md` — required contract, negative, parity, lifecycle, isolation, and regression tests.

The C2.4 exit report is recorded in `c2-4-exit-report.md`.

## 14. Exit criteria

C2.4 is design-complete only when all of the following are documented and internally consistent:

- [x] Submit is explicit and evaluation is Submit-only.
- [x] Game state, adapter, structural validator, runtime, and result consumer responsibilities are separated.
- [x] Game `COMPLETE` is not conflated with S5 `COMPLETE/VALID`.
- [x] Challenge/Guided and ATTACHED/SEPARATE are distinguished and their current mapping is explicit.
- [x] Occurrence identity, particle host identity, punctuation position, and ambiguous mapping failures are specified.
- [x] Context/intent profile IDs, qualified versions, completeness, and missing-registry behavior are specified independently from structural validity without changing Scenario Schema v1.
- [x] Four-dimension statuses and their epistemic meanings are preserved.
- [x] Operational failures are distinct from non-evaluable results and language decisions.
- [x] COMPLETE/VALID with incomplete scope is explicitly allowed through S5.3 and remains four UNVERIFIED decisions under the current S5.1/S5.2 contract.
- [x] Challenge goal secrecy and Guided hint compatibility are specified.
- [x] C1/C2.1/S5.0–S5.3 compatibility and no-double-evaluation rules are explicit.
- [x] A test matrix covers positive, negative, parity, lifecycle, isolation, and regression paths.
- [x] The design identifies all known blockers for C2.5 without silently assuming they are solved.
- [x] No runtime/Game/UI/Engine code or production evidence configuration is changed.

C2.4 does **not** claim that a Game-to-Snapshot adapter exists, that GameSession is integrated, that production evidence is available, or that S4 linguistic review is complete.

## 15. Next-phase gate

C2.5 may be proposed only after review of these documents. Its scope should remain an isolated adapter prototype using immutable Game-like input fixtures and synthetic/test-only scope/evidence boundaries. It must not change GameSession or UI. Any actual GameSession or UI connection belongs to a separately approved C3 slice.

No subsequent phase starts automatically from this document.
