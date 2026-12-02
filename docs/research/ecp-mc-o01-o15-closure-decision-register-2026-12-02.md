# ECP-MC O-01–O-15 — Design Closure Decision Register

**วันที่:** 2026-12-02  
**สถานะ:** ALL O-ITEMS CLOSED FOR DESIGN — ACCEPTANCE GATES REMAIN  
**Repository / Branch:** hinoki-jp/fixed1 / study/japanese-example-corpus-pipeline  
**Authority:** Project Owner instruction in chat on 2026-12-02 to execute closure of all O-01–O-15 to the level required to proceed.  
**Scope:** conservative, reversible design decisions and explicit scope restrictions; no runtime implementation or test execution is claimed.

---

## 1. Closure outcome

O-01 through O-15 are **CLOSED_FOR_DESIGN** by adopting the normative rules and scope restrictions below. This closes the design questions sufficiently to prepare a separately authorized implementation/verification phase. It does **not** mean runtime acceptance has passed, nor that every factual, linguistic, source, or Unicode condition has been verified.

| ID | Design decision | Design status | Separate acceptance / use gate |
|---|---|---|---|
| O-01 | Immutable, deterministic, versioned Context Snapshot derived only from ordered events and explicit policy inputs | CLOSED_FOR_DESIGN | MC-2A runtime determinism tests |
| O-02 | Explicit actor/action/target/recipient/scope/evidence transitions; knowledge remains participant-specific | CLOSED_FOR_DESIGN | MC-2A multi-participant runtime tests |
| O-03 | Canonical IDs are opaque, issuer-namespaced identities; local mappings are scoped/revisioned; collisions abort | CLOSED_FOR_DESIGN | MC-2B identity/exchange tests |
| O-04 | Staged replacement with old adapter retained until verified commit; uncertain outcomes require reconciliation | CLOSED_FOR_DESIGN | MC-2B fault-injection/rollback tests |
| O-05 | Required dependency closure is mandatory; missing required references fail export by default | CLOSED_FOR_DESIGN | MC-2B export/import tests |
| O-06 | Unknown extension data is opaque-preserved only when safe; otherwise reject or report explicit loss | CLOSED_FOR_DESIGN | MC-2B round-trip/migration tests |
| O-07 | Claim support is evidence-relational and uncertainty-explicit; no uncalibrated scalar confidence | CLOSED_FOR_DESIGN | MC-2C contradictory/missing-evidence tests |
| O-08 | Transformations preserve proposition dimensions and trace source lineage; unsupported changes remain review-required | CLOSED_FOR_DESIGN | MC-2C transformation tests and linguistic review |
| O-09 | Workspace mutations use revision preconditions and atomic logical operations; stale concurrent edits reject | CLOSED_FOR_DESIGN | MC-2D concurrency tests |
| O-10 | Punctuation remains separate, anchor-positioned and deterministically ordered; alternatives are explicit | CLOSED_FOR_DESIGN | MC-2D reconstruction/ordering tests |
| O-11 | Unicode 18.0.0 / UAX #29 Revision 49 adopted as research design target; library choice and conformance are implementation gates | CLOSED_FOR_DESIGN | Official GraphemeBreakTest + Japanese golden tests before runtime inventory |
| O-12 | Source roles are task-scoped; no role inferred from pattern labels; absent task evidence means UNASSIGNED | CLOSED_FOR_DESIGN | Task Blueprint review before task-specific inventory |
| O-13 | D02 is dialogue-response research only; route accuracy is explicitly excluded and remains UNVERIFIED | CLOSED_FOR_DESIGN | Verified navigation use blocked until independent spatial evidence |
| O-14 | Pilot punctuation policy is preserve-exact-source; default new authored Japanese uses 、 and 。; no punctuation scoring/normalization in Pilot | CLOSED_FOR_DESIGN | Human editorial approval before scored style activity |
| O-15 | Only “N5-compatible target (internal provisional rubric v0.1)” may be used; no official/exhaustive JLPT claim | CLOSED_FOR_DESIGN | Separate evidence and owner approval before any official claim |

**Meaning of CLOSED_FOR_DESIGN:** normative rule, boundary, test intent and failure/recovery behavior are specified. It is not CLOSED_FOR_ACCEPTANCE.

## 2. Cross-cutting decision authority and constraints

The Project Owner's instruction authorizes completion of the O-item design work. Where approved contracts already contained conservative defaults, those defaults are adopted. Where evidence is absent, this register closes the design question by restricting use rather than inventing evidence.

Binding constraints:
- RG-01 through RG-10 and the approved MC-1 / MC-2A/B/C/D design baseline.
- RG-04 dependency-intersection invalidation; uncertain impact becomes STALE_REVIEW_REQUIRED.
- RG-05 transient/in-memory Pilot boundary.
- RG-06 mode-switch preservation of IDs, multiplicity, order and punctuation.
- RG-07 Unicode EGC requirement.
- RG-10 and ECP-1 source/license gate.
- Blueprint v0.1 remains APPROVED_FOR_RESEARCH_ONLY and AI_REVIEWED_RESEARCH_ONLY; Human Review NOT_PERFORMED; all four linguistic dimensions UNVERIFIED; roles UNASSIGNED; runtime/player-facing use NOT_APPROVED.
- No changes to protected game systems, app.py, gameplay_test_app.py, prototype_app.py, Scenario v1, SentenceData v2, Sentence Engine, Dictionary Engine, CTF or Player Data.
- No jitendex.db; no CT-5.
- No external corpus acquisition/import, runtime/UI, importer/exporter, Article Engine, production integration, merge or deploy.

---

## 3. Normative decisions

### O-01 — Context Snapshot determinism

**Decision**
1. A Snapshot is an immutable, revisioned derived artifact, not a mutable “latest state” record.
2. Its deterministic inputs are ordered source event IDs/revisions, parent snapshot revision when applicable, explicit context-policy version and explicit parameters. Wall-clock time, unordered iteration, hidden ambient state and nondeterministic tie-breaking MUST NOT affect semantic content.
3. Event order MUST use an explicit stable sequence/causal order. Duplicate event IDs are idempotent; missing, malformed, unknown or causally inconsistent events MUST produce an incomplete/error result, not a silently repaired complete Snapshot.
4. A late event creates a new Snapshot revision. It MUST NOT rewrite an earlier Snapshot. RG-04 determines affected descendants.
5. Canonical serialization/hash may be used for comparison, but a hash alone is not proof of semantic correctness.

**Failure/recovery:** retain last valid Snapshot; failed recomputation cannot replace it. Uncertain downstream impact becomes STALE_REVIEW_REQUIRED.

**Tests/evidence required:** replay equality; causal reorder handling; policy-version provenance; duplicate idempotency; missing/unknown-event rejection; late-event revision and selective staleness. Specified, not executed.

### O-02 — Actor / scope / recipient semantics

**Decision**
1. Every state-changing Context Status Event MUST identify actor, action, target item, scope, evidence, source Turn/Segment and resulting transition.
2. Authored/uttered, addressed-to, delivered-to, acknowledged-by, known-by, believed-by, accepted-by and confirmed-by are distinct semantic relations.
3. Participant Knowledge is participant-specific. Dialogue membership does not imply shared knowledge.
4. Delivery MUST NOT imply acknowledgement, knowledge, belief or acceptance. Acknowledgement MUST NOT imply belief or acceptance. Learner confirmation MUST NOT imply linguistic approval.
5. Missing actor, target, scope or required evidence prevents the transition; preserve the event and surface a validation issue.
6. Scope defaults to explicitly named participant(s). Dialogue/thread-wide propagation requires an explicit Context Bridge with selected items, recipients, evidence and revision.

**Failure/recovery:** reject or leave transition unresolved; never repair by promoting to global knowledge.

**Tests/evidence required:** addressed vs delivered; delivered vs acknowledged; acknowledgement vs belief; per-recipient scope; missing evidence; multi-segment provenance; Context Bridge non-promotion.

### O-03 — Canonical ID / local ID collision and stale mapping

**Decision**
1. canonical_id is an opaque stable identifier in the exchange domain and MUST be paired with owner_namespace/issuer and entity_type. It MUST NOT be derived from visible text alone.
2. Adapter-local identity is the tuple (engine_id, adapter_id/version or epoch, local_id); it is never a canonical ID.
3. Mapping records are revisioned and retain ACTIVE, HISTORICAL, UNRESOLVED or CONFLICT status and provenance.
4. A canonical ID mapped to incompatible entity type, revision lineage or provenance is a hard conflict. Reused local IDs after adapter reset/epoch change are stale until revalidated.
5. No automatic merge, alias, last-write-wins or overwrite. Explicit resolution creates a new mapping revision and preserves prior mapping history.

**Failure/recovery:** abort the affected operation with conflict report; destination and existing mapping remain unchanged.

**Tests/evidence required:** canonical collision; cross-adapter local-ID reuse; epoch reset; stale mapping; explicit alias; idempotent retry after resolution.

### O-04 — Replace / Reconnect rollback

**Decision**
1. Replace follows PREPARE → VALIDATE → STAGE → ACTIVATE → VERIFY → COMMIT → FINALIZE.
2. The currently active adapter and its historical mappings remain intact until the replacement has passed verification and commit.
3. Reconnect always renegotiates adapter/engine/schema versions and capabilities.
4. Every mutating operation has an operation ID and idempotency key where supported.
5. Timeout or connection loss with uncertain remote outcome is UNKNOWN_OUTCOME; reconcile before retry.
6. Atomicity is guaranteed only within a declared transaction boundary. If an external side effect cannot be rolled back, report PARTIAL / RECOVERY_REQUIRED per affected entity and retain a recovery journal.

**Failure/recovery:** pre-commit failure preserves the old active adapter. Failed rollback freezes further destructive replacement until reconciliation. Never claim global all-or-nothing when the adapter cannot provide it.

**Tests/evidence required:** failures at each stage; injected activation/commit failure; partial external side effects; idempotent reconnect; rollback-journal recovery.

### O-05 — Dependency closure / missing references in export

**Decision**
1. Export MUST classify dependencies as REQUIRED, OPTIONAL or EXTERNAL.
2. Required dependency closure is calculated before package creation. Missing required references fail export by default.
3. Partial export is permitted only when explicitly requested and labeled PARTIAL, with every missing reference enumerated; it MUST NOT be represented as complete.
4. Optional missing references are reported. External references are pointers only and MUST NOT be described as bundled.
5. Validate-only is non-mutating. Import rejects or quarantines packages with missing required references according to declared package policy; it does not silently drop dangling references.

**Failure/recovery:** retain original scope/package; no auto-delete or silent omission.

**Tests/evidence required:** closure success; missing required failure; optional missing report; cycles; external pointers; validate-only no mutation; incomplete import rejection/quarantine.

### O-06 — Unknown extensions / fields / version migration

**Decision**
1. Core schema, package format, adapter contract, engine and extension versions are separately declared.
2. Unknown namespaced extension fields are preserved byte/value-equivalently as opaque payload only when the destination contract can safely retain them without interpreting them.
3. If opaque preservation is unsupported or unsafe, reject the operation or emit an explicit Loss Report before mutation. Silent field dropping is prohibited.
4. Unsupported future major schema versions are rejected before destination mutation.
5. Migration is an explicit versioned transformation with source/target version, deterministic mapping where possible, provenance, before/after report and loss list. Original package remains immutable.
6. Migration/import MUST NOT promote review, approval, source/license or linguistic status.

**Failure/recovery:** failed migration leaves destination unchanged; original package and recovery report are retained.

**Tests/evidence required:** opaque round-trip; unsafe unknown field rejection; old-version migration; future-major rejection; extension mismatch; status/provenance preservation; rollback.

### O-07 — Evidence uncertainty for Claims

**Decision**
1. Each Claim-to-Evidence relation is stored individually with relation SUPPORTS, CONTRADICTS, QUALIFIES or CONTEXTUALIZES, plus source revision, exact locator and rationale.
2. Claim editorial status uses existing vocabulary SUPPORTED, QUALIFIED, INFERRED, CONTESTED, UNSUPPORTED, WITHDRAWN, NEEDS_REVIEW.
3. Contradictory or differently scoped evidence is displayed as such; it MUST NOT be averaged away or hidden.
4. No scalar confidence score is used in this baseline because no calibration dataset or validated calibration method exists.
5. AI-generated inference and proposals remain explicitly inferred/proposed; they do not become confirmed facts through synthesis or editorial rewriting.
6. Evidence quality and source approval status remain separate from Claim editorial status.

**Failure/recovery:** missing, inaccessible, stale or contradictory evidence moves affected claims to NEEDS_REVIEW / CONTESTED as appropriate; preserve all evidence links.

**Tests/evidence required:** unequal evidence quality; support+contradiction; proposal non-promotion; selective staleness; inference labeling; inaccessible source handling.

### O-08 — Translation / paraphrase / simplification proposition preservation

**Decision**
1. Every transformation declares type DIRECT, PARAPHRASE, SYNTHESIS, INFERENCE or EDITORIAL_CONNECTIVE, source proposition IDs and source revisions.
2. The transformation review checklist MUST cover agent/actor, action/state, polarity, modality/commitment, time, location, quantity, condition, comparison, attribution, uncertainty and speech-act force.
3. Simplification may change syntax/register but MUST preserve truth-conditional and pragmatic constraints. Essential negation, conditions, quantities, modality, attribution or commitment cannot be omitted.
4. Ambiguity is preserved or explicitly annotated as unresolved; it MUST NOT be silently resolved by adding facts.
5. AI-only review is research-only and cannot substitute for Human Linguistic Review where a gate requires it.

**Failure/recovery:** failed transformations return to draft/NEEDS_REVIEW; source evidence is never altered to justify target prose.

**Tests/evidence required:** polarity/modality/time/actor preservation; register-only paraphrase; nonessential omission trace; essential omission rejection; proposal-to-commitment rejection; ambiguity preservation; synthesis lineage.

### O-09 — Concurrent Group references during ungroup / reorder

**Decision**
1. Every workspace mutation declares the workspace revision and expected membership/order revision it was based on.
2. A Character Token instance has exactly one active location. Grouping is a reference/organization over existing instances, never a token copy.
3. Ungroup/reorder validates the complete affected membership set before applying. The logical operation is atomic: either all intended changes commit or none do.
4. A stale concurrent operation is rejected with a conflict result; no automatic merge/retry unless the operation is proven idempotent and intent-preserving.
5. Duplicate grapheme values remain separate instance IDs.

**Failure/recovery:** restore/preserve last valid workspace revision; do not clone or discard tokens to resolve conflict.

**Tests/evidence required:** group/ungroup round-trip; simultaneous reorder+ungroup; move during pending group; invalidated reference; partial failure; refresh/retry; duplicate grapheme identity.

### O-10 — Deterministic punctuation ordering / alternatives

**Decision**
1. Punctuation remains a separate entity with its own ID, source provenance, anchor/placement rule and position; it is never folded into Character Token identity.
2. Ordering is determined by explicit source-relative anchors/positions. Ties use stable source order and stable punctuation instance ID as final deterministic tie-breaker; no renderer-dependent ordering.
3. Alternative punctuation candidates are explicit alternatives scoped to a pattern/segment. They are mutually exclusive by default unless a fixture explicitly declares a composable sequence.
4. Reconstruction preserves exact source order and exact punctuation instances. Normalization is a separate transformation with its own provenance and is not performed in the Pilot.

**Failure/recovery:** missing/conflicting anchors remain unresolved and preserve the source sequence; no auto-normalization.

**Tests/evidence required:** before/after anchor; same-anchor tie; alternative compatibility; duplicate punctuation identity; invalid anchor; serialization/reconstruction.

### O-11 — Unicode EGC target / library / runtime / conformance

**Decision**
1. The research design target is Unicode 18.0.0, UAX #29 Revision 49, Extended Grapheme Clusters (EGC). This adopts the already proposed target for contract planning; it is not a claim that any current runtime conforms.
2. The normative definition is the Unicode Consortium's versioned UAX #29 Revision 49. The official Unicode 18.0.0 GraphemeBreakTest.txt is the conformance input.
3. No segmentation library is selected in this design closure. Library/runtime selection belongs to a separately authorized technical spike and MUST state the exact Unicode data version, be pinned, and pass the official conformance file plus Japanese golden tests.
4. Golden tests include kana/kanji, small kana, prolonged sound mark, combining dakuten/handakuten, half-width kana, variation selectors/ZWJ where applicable, emoji sequences, isolated combining marks, empty input and source-offset mapping.
5. Preserve original source sequence; no silent Unicode normalization. Any normalization for comparison is a separately declared transformation retaining original value.
6. Any Unicode/library upgrade requires a segmentation diff, inventory impact report and explicit migration decision.

**Failure/recovery:** no production/runtime inventory until conformance evidence exists. The existing Blueprint remains research-only and is not invalidated by this target decision.

**Authoritative references:** UAX #29 Revision 49 (Unicode 18.0.0): https://www.unicode.org/reports/tr29/tr29-49.html ; Unicode 18.0.0 release page: https://www.unicode.org/versions/Unicode18.0.0/ ; official test data: https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt

**Tests/evidence required:** library/version manifest; full official GraphemeBreakTest result; Japanese golden suite; reproducibility; upgrade diff. Not run in this documentation-only closure.

### O-12 — Required / Alternative / Decoy source-role assignment

**Decision**
1. Roles are task/pattern/segment-scoped annotations, never global properties of a grapheme, word or particle.
2. REQUIRED means necessary for at least one declared target construction in that task.
3. ALTERNATIVE requires an independently reviewed/accepted alternative construction and its evidence reference.
4. DECOY means intentionally offered as a distractor for that task only. It does not mean globally ungrammatical, unnatural or incorrect.
5. Every assignment records task/target scope, token/source IDs, applicable pattern IDs, rationale, evidence, reviewer, status and revision.
6. If the task target or evidence is absent, role stays UNASSIGNED. Pattern labels such as primary/alternative draft do not assign roles.

**Failure/recovery:** ambiguous roles remain UNASSIGNED; source revision stales only affected assignments.

**Tests/evidence required:** cross-task role difference; no inference from Candidate Pattern; decoy non-promotion to grammar verdict; alternative evidence; selective staleness; duplicate token provenance.

**Current Blueprint:** all roles remain UNASSIGNED; no assignment is made by this closure.

### O-13 — D02 route accuracy

**Decision**
1. D02 remains eligible only for research on asking for and providing a direction response, response receipt, acknowledgement and context semantics.
2. Route-to-station factual accuracy, distance, landmarks, arrival and navigation success remain UNVERIFIED.
3. No map, landmark, route fact or successful arrival may be inferred from the existing dialogue or thank-you.
4. D02 MUST NOT be used as verified navigation instruction, answer key or player-facing route-learning content.
5. If verified navigation use is proposed later, it requires an independently checkable spatial source, exact origin/destination, route/landmark evidence, source revision and separate factual review.

**Failure/recovery:** without such evidence, retain Unverified and restrict use to dialogue-response semantics. This closes the Pilot scope question, not the real-world route fact.

### O-14 — Japanese punctuation house style

**Decision**
1. For the existing Pilot, preserve exact source punctuation, order and multiplicity. No normalization or rewriting.
2. For newly authored Japanese Pilot examples, the default house style is Japanese full-width comma 、 and full stop 。. ？, ！, ellipsis … and mixed sequences are used only when source/register/communicative intent calls for them and the fixture records that choice.
3. This is a project editorial convention, not a claim that all Japanese writing follows one universal punctuation rule.
4. Punctuation is not a grammar pass/fail criterion in the Pilot. No punctuation/style scoring, equivalence auto-mapping or automatic correction is allowed until a Japanese editorial reviewer approves a versioned style guide and examples.
5. Source form, display form and any future normalized form remain distinct fields/revisions.

**Failure/recovery:** unknown variants are preserved and marked style-unreviewed/Unverified; never silently convert Japanese punctuation to ASCII or vice versa.

**Tests/evidence required:** raw round-trip; exact punctuation order; declared style application to new examples; variant remains unscored; no implicit equivalence; register-sensitive cases.

### O-15 — N5-compatible level label

**Decision**
1. The only permitted label in this scope is “N5-compatible target (internal provisional rubric v0.1)”.
2. The label describes an internal learner-level design target only. It MUST NOT be shortened in public-facing claims to “official N5”, “JLPT-certified N5”, “complete N5” or “official N5 grammar/vocabulary”.
3. The rubric is a project heuristic covering script/reading, vocabulary, grammar/morphology, pragmatic/interactional load and context/inference load. It is not an official JLPT specification or exhaustive item list.
4. Each assessed Turn retains reviewer type, rationale, borderline flags and unresolved status. Unreviewed or insufficiently evidenced items remain LEVEL_UNVERIFIED.
5. Any future official JLPT-alignment claim requires a new evidence package and separate Project Owner approval.

**Failure/recovery:** remove unsupported official/exhaustive wording and restore the qualified internal label; preserve previous rubric assessments and revision history.

**Evidence basis:** internal rubric v0.1 and JLPT published broad competence descriptors/FAQ. No official exhaustive grammar/vocabulary list is claimed.

---

## 4. Acceptance and evidence ledger

The following are not claimed complete by this design closure:

| Evidence domain | Current fact | Required before corresponding acceptance |
|---|---|---|
| O-01–O-10 runtime behavior | Test cases specified; no runtime implementation/test run in this closure | Execute O-item tests in the authorized milestone; capture logs, fixtures, environment and recovery proof |
| O-11 Unicode | Target locked for design; no library selected; official conformance not run | Authorized technical spike, pinned runtime/library and complete official + Japanese test reports |
| O-12 roles | Role ontology closed; Blueprint roles remain UNASSIGNED | Task-specific target blueprint and reviewed evidence before inventory |
| O-13 route | D02 route accuracy UNVERIFIED | Independent spatial source and factual review before navigation-learning use |
| O-14 punctuation | Pilot house-style boundary defined; no human editorial approval | Versioned editorial guide and human review before any scored punctuation/style task |
| O-15 level label | Qualified internal rubric only | Item-level evidence/review; separate owner decision for any official claim |
| ECP-1 | Source/license gate remains open | Complete source-specific license/rights audit and explicit approval before external acquisition/import |
| Linguistic approval | Human Review not performed; four dimensions Unverified | Human linguistic review if required by intended benchmark/player-facing use |

Test IDs in this register and companion contracts are test specifications, not executed test results.

## 5. Milestone readiness

### Ready for next planning step
- O-01–O-15 design questions have explicit rules, scope restrictions, test intent and failure/recovery semantics.
- MC-1 / MC-2A/B/C/D remain the approved conditional design baseline.
- A separate ECP-MC-3 authorization package can now be prepared against these closed design rules.

### Still blocked
- Runtime implementation, UI, token inventory generation for player-facing use, importer/exporter, Article Engine and production integration.
- External corpus acquisition/import under ECP-1.
- Verified navigation teaching using D02.
- Scored punctuation/style activities without human editorial review.
- Official JLPT/N5 claims.
- Runtime Unicode inventory until library selection and conformance evidence.
- Any protected game-system changes, CT-5, merge or deploy.

## 6. Change control

A later change to any normative decision requires a new revision of this register, rationale and affected contract IDs, RG-04 dependency impact analysis, updated tests/evidence and Project Owner approval where policy/scope changes.

No previous decision or review record is deleted. This register supersedes the proposed-resolution state in ecp-mc-o01-o15-closure-plan-2026-12-02.md for O-item design decisions only.

---

## 7. Final status

- O-01–O-15: **CLOSED_FOR_DESIGN**
- MC-1 / MC-2A/B/C/D: **APPROVED_WITH_CONDITIONS — DESIGN BASELINE**
- RG-10 / ECP-1: **OPEN / NON-NEGOTIABLE**
- Blueprint v0.1: **APPROVED_FOR_RESEARCH_ONLY**
- Human Review: **NOT_PERFORMED**
- Grammar / Naturalness / Context / Meaning: **UNVERIFIED**
- Source roles: **UNASSIGNED**
- Unicode runtime conformance: **NOT_RUN**
- ECP-MC-3 implementation: **NOT_AUTHORIZED**
- Protected systems: **UNCHANGED / OUT OF SCOPE**
- Merge / deploy: **NOT PERFORMED / NOT AUTHORIZED**
