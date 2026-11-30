# Phase C2.4 — Game-to-Snapshot Mapping Contract

**Status:** Design-only; no adapter implementation  
**Related:** `c2-4-runtime-integration-readiness.md`, S5.0 `c2_contracts.py`, S5.1 `submission_matcher.py`

## 1. Mapping principles

The adapter converts one explicit Submit-time capture of Game data into one S5.0 `SubmissionSnapshot`. Although GamePlayState/GameSession are frozen dataclasses, `GameScenario.data` is a nested mutable JSON structure and is not deeply immutable.

It must preserve player choices and traceability. It must not:

- infer or repair a Japanese sentence;
- infer particle hosts from text similarity;
- deduplicate repeated tokens or particle choices;
- infer context/intent IDs or profile versions;
- treat a complete requirement checklist as structural validation;
- change the source GameSession or SentenceReconstructor behavior.

The adapter must be deterministic: the same captured Game input and the same versioned mapping metadata produce the same snapshot fields and digest. At capture, deep-copy `GameScenario.to_dict()` and canonicalize it using `scenario-json-canonical-v1`: UTF-8 JSON, recursively sorted object keys, compact separators `(',', ':')`, `ensure_ascii=False`, and non-finite numbers rejected (`allow_nan=False`). Preserve array order and exact string code points; do not normalize Unicode or rewrite Japanese text. Compute SHA-256 over those canonical bytes. Use that exact deep copy for reconstruction, structural validation, and scope binding; do not reread mutable `scenario.data` during the same Submit. Canonicalization must be applied consistently to the whole Scenario and separately to the exact `context` and `communicative_intent` objects used by the scope registry.

## 2. Source objects inspected

Current source objects:

- `GamePlayState`: Scenario, GameSession, optional progress, ReconstructionResult, and C1 EvaluationResult.
- `GameSession`: scenario_id, `mode` (`challenge` / `guided`), tile bank, completion requirements, valid particle slot IDs, ordered `SelectedTile` values, construction status, and last progress.
- `SelectedTile`: tile_id, display_text, kind, token_id, slot_ids, assigned_slot_ids, particle_choices.
- `ParticleChoice`: slot_id and particle.
- `ReconstructionResult`: scenario_id, mode, selected_tile_ids, surface_text, token_sequence, particle_assignments, is_empty, warnings, and applied_punctuation_rule_ids.
- `GameScenario`: strict Scenario Schema v1, including context, communicative_intent, vocabulary, particle_slots, punctuation_rules, challenge/guided blueprints, and review/evaluation metadata.

The adapter must treat these source values as input facts, not as S5 judgments.

## 3. Field mapping table

| S5.0 field | Source / mapping | Required rule |
|---|---|---|
| `scenario_id` | `GamePlayState.scenario.scenario_id` and `GameSession.scenario_id` | Both must be identical; any disagreement with Scenario, GameSession, tile bank, or reconstruction is `ADAPTER_INPUT_INVALID` before S5 snapshot construction |
| `tile_mode` | Explicit mapping from play mode and actual tile representation | Challenge → SEPARATE; Guided → ATTACHED for the currently inspected composer only |
| `surface_text` | `SentenceReconstructor.reconstruct(...).surface_text` | Preserve exact text; do not normalize or rewrite |
| `construction.state` | selected tiles + completion requirements | EMPTY / PARTIAL / COMPLETE mapping below |
| `construction.structural_outcome` | New adapter structural validation | Never inferred from Game completion status |
| `construction.issue_codes` | Stable adapter validation codes | Required for INVALID_STRUCTURE; otherwise empty |
| `token_occurrences` | Selected tile instances projected into final reconstructed surface order | Unique occurrence ID and contiguous sequence index for every lexical and particle occurrence |
| `particle_assignments` | Explicit `ParticleChoice` values plus exact host tile occurrence | Every assignment resolves to one particle occurrence and one lexical host occurrence |
| `punctuation` | Explicit Scenario `punctuation_rules` actually applied by reconstruction | Preserve rule ID, exact mark, boundary index, and stable ordinal |
| `context_id` / `intent_id` | Explicit scope registry | Never derive from descriptive text |
| profile versions/completeness | Explicit scope registry | COMPLETE requires ID + version; missing registry is NOT_DEFINED/INCOMPLETE |
| `source_trust` | Live Game Submit | LIVE_SUBMISSION; S4 and synthetic data remain test-only |
| `contract_version` | Adapter constant | Versioned independently; no implicit mutation of S5.0 |

The source `ReconstructionResult.token_sequence` is a sequence of token IDs without occurrence IDs. It is useful for traceability but is not sufficient as the S5.0 `token_occurrences` array. The Scenario digest and the exact captured Scenario JSON must be included in the adapter trace so scope metadata cannot silently bind to a later-mutated Scenario.

## 4. Construction-state mapping

The adapter must inspect the selected tiles and the current `CompletionRequirements` without relying only on `GameSession.construction_status`.

1. No selected tile instances → `EMPTY / NOT_EVALUATED`.
2. At least one selected tile, but any required token or required particle slot is absent → `PARTIAL / NOT_EVALUATED`.
3. All required token and particle-slot requirements are present → candidate `COMPLETE`; structural validation still runs.
4. Structural validation failure → `INVALID_STRUCTURE / INVALID` with one or more stable issue codes, regardless of requirement completeness.
5. Requirements complete and all structural checks pass → `COMPLETE / VALID`.

The current `GameSession.check_completion()` returns PARTIAL for an empty attempt. The adapter must explicitly map an empty selected-tile sequence to S5 EMPTY, consistent with the current `GamePlayFlow.submit()` special case.

The `BUILDING` state is a live editing state, not a Submit-time result. C2.4's Submit contract maps a non-empty incomplete attempt to PARTIAL. No S5 evaluation is invoked before explicit Submit.

## 5. Play-mode to TileMode mapping

Current implementation evidence:

- Challenge composition creates separate `vocabulary` and `particle` tiles. Particle tiles carry explicit slot choices and reference a token_id.
- Guided composition creates `guided` tiles whose display text includes the selected particle(s), and whose `particle_choices` preserve the selected slots.

Therefore the adapter mapping for the current composer is:

- `challenge` → `TileMode.SEPARATE`
- `guided` → `TileMode.ATTACHED`

Keep `play_mode` as separate trace metadata. Do not rename `challenge/guided` to `ATTACHED/SEPARATE`, and do not assume the mapping remains valid if the composer/UI changes. The actual selected tile representation must be checked against the declared mode.

## 6. Occurrence identity algorithm

### 6.1 Lexical occurrences

For each selected non-particle tile:

- retain its exact `tile_id`, `token_id`, `kind`, and `display_text` in adapter trace;
- create one lexical `TokenOccurrence` with a deterministic ID derived from the canonical tuple `["game-tile-occurrence-v1", tile_id, "lexical"]`;
- resolve the unique Scenario `vocabulary` entry by `token_id` and set `text` to that entry's exact `text` value for both Challenge and Guided;
- require the selected tile's `display_text` to equal that canonical Scenario lexical text exactly. In Challenge, a mismatch is `CHALLENGE_DISPLAY_TEXT_MISMATCH`; in Guided, a mismatch against canonical lexical text plus explicit particle choices is `GUIDED_DISPLAY_TEXT_MISMATCH`;
- never use a mismatching tile display string as lexical text or as the source for surface reconstruction;
- set `lexical_key` to the exact lexical surface text; the current Scenario vocabulary has no lemma/normalized-key field, so the adapter must not invent one or use token_id as a substitute linguistic lemma. If a future Evidence Match Specification requires a lemma key, it must be supplied by a separately reviewed, versioned lexical mapping.
- assign `sequence_index` only after the final reconstructed occurrence order is established.

The adapter must not collapse two tile instances because their text or token_id matches.

### 6.2 Particle occurrences

Each explicit `ParticleChoice` becomes one particle occurrence:

- derive its deterministic occurrence ID from the canonical tuple `["game-tile-occurrence-v1", source_tile_id, "particle", slot_id]`;
- use the exact particle string as `text`;
- set `lexical_key` to the exact particle surface string; the explicit `slot_id` remains separately represented in `ParticleHostAssignment` and the logical particle signature.
- retain the originating tile ID and slot ID in trace;
- assign a unique sequence index in final surface order.

A composed Challenge particle tile may list more than one linked `slot_id`/`ParticleChoice` when the same displayed particle is allowed in multiple slots. However, the current `GameSession._selection_for()` requires the player to choose exactly one `slot_id` when a tile links to multiple slots, and the selected `SelectedTile` retains only that one matching `ParticleChoice`. The tile itself can be selected only once. Therefore, one selected Challenge particle tile produces exactly one particle occurrence and one host assignment; it must not be expanded into occurrences for unselected slot alternatives. Distinct source tiles/choices selected for distinct slots produce distinct particle occurrences, even if their particle strings are identical.

For Guided, each `guided` tile's particle choices become particle occurrences associated with the lexical occurrence from that same tile. The lexical text MUST come from the `text` field of the matching entry in the captured Scenario `vocabulary`, resolved by the tile's `token_id`. It MUST NOT come from the combined `SelectedTile.display_text`, and the adapter MUST NOT split Japanese text to remove a particle. The `display_text` is used only as a consistency check: it must exactly equal the Scenario lexical text followed by the exact `particle_choices` strings in their declared order. If it differs, fail structural validation with `GUIDED_DISPLAY_TEXT_MISMATCH`. This prevents counting a particle once inside a combined lexical string and again as a separate particle occurrence.

### 6.3 Final occurrence order

The S5 occurrence sequence must represent the exact reconstructed surface order, not raw selection order.

- Preserve the player's original selected tile order separately in adapter trace.
- For Challenge, place each explicitly assigned particle occurrence immediately after its uniquely resolved lexical host, following the selected tile order. A multi-slot source tile contributes only the one slot choice actually selected in `SelectedTile.particle_choices`; unselected alternatives contribute no occurrence.
- For Guided, place the lexical occurrence followed by its explicit attached particle occurrences in the exact order represented by the tile's `particle_choices` and display text.
- Validate that concatenating the ordered occurrence texts and punctuation boundaries reproduces the reconstruction surface exactly.
- If exact order cannot be established from structured fields, reject the mapping. Do not parse Japanese surface text to guess token boundaries. For punctuation after a Guided combined tile or Challenge host with attached particles, the boundary is after the lexical occurrence AND all particle occurrences explicitly hosted by it; `boundary_index` counts those occurrence items, not characters or source tile indices.

## 7. Particle-host resolution

### Challenge

A separate particle tile's `token_id` identifies the lexical token it was composed for. At Submit, the adapter must find exactly one selected lexical tile instance with that token_id.

- Zero matching lexical occurrences → INVALID_STRUCTURE (`PARTICLE_HOST_MISSING`).
- More than one matching lexical occurrence → INVALID_STRUCTURE (`PARTICLE_HOST_AMBIGUOUS`).
- Exactly one matching lexical occurrence → map the particle occurrence to that lexical occurrence ID.

This deliberately differs from the current SentenceReconstructor's first-match behavior. The adapter must not inherit its fallback when occurrence identity is ambiguous.

### Guided

A selected `guided` tile carries its own `token_id` and particle choices. Each particle choice is hosted by the lexical occurrence generated from that same selected tile instance. The lexical occurrence text is resolved from the captured Scenario vocabulary entry, never parsed from `display_text`.

The current `ParticleComposer` enforces unique `token_ids` within the mode Blueprint, so the Scenario defines at most one logical lexical position for a given `token_id` in that mode. However, the composer may generate several Guided tile variants for that one token (for example, different allowed particle combinations). `GameSession` prevents selecting the same `tile_id` twice, but it does not prevent selecting two different Guided variants with the same `token_id`. The adapter MUST reject a Submit containing more than one selected Guided tile instance for the same `token_id` as `GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`; those are competing variants for one Blueprint position, not two legitimate repeated occurrences. A legitimate repeated lexical surface must be represented by distinct Scenario `token_id` entries/Blueprint positions and therefore distinct selected tile instances. The adapter must preserve those distinct occurrences even when their surface text is identical. Duplicate particle slot assignment remains invalid.

### Global invariants

- Every particle occurrence is referenced by exactly one `ParticleHostAssignment`.
- Every particle assignment references an existing particle occurrence and an existing lexical host occurrence.
- Slot IDs are unique across particle assignments in one snapshot.
- Particle occurrence IDs are unique.
- A particle may never host itself.
- A particle host must be lexical.
- No automatic reassignment, slot substitution, or repair is permitted.

## 8. Structural validation rules

The adapter must first validate the source envelope before structural validation:

- Scenario ID equality across Scenario, GameSession, tile bank, and reconstruction (when present); mismatch is `ADAPTER_INPUT_INVALID`.
- Tile bank IDs are unique; every selected tile ID exists in the captured bank and appears at most once; violations are `ADAPTER_INPUT_INVALID`.

Only after that envelope passes, the structural validator must check at least:

1. Every selected tile kind is valid for the current play mode.
2. Every selected tile token_id exists in the Scenario vocabulary.
3. Every selected particle choice references a valid slot and an allowed particle for that slot.
4. Challenge particle tile links agree with the tile bank and Scenario slot definitions.
5. Every required token and particle slot is represented before declaring COMPLETE.
6. Every particle host resolves uniquely to one lexical occurrence.
7. No duplicate particle slot or particle occurrence is present.
8. Guided tiles do not create duplicate lexical occurrences or conflicting slot choices; Challenge and Guided lexical display text exactly matches the canonical Scenario vocabulary source.
9. Punctuation rule IDs are unique and each applied rule references an existing token.
10. Punctuation is placed at the explicit boundary after its host token and its attached particles; no punctuation is inferred when the Scenario has no rule.
11. Ordered lexical/particle occurrences plus punctuation reproduce the exact reconstruction surface.
12. No reconstruction warning that indicates ambiguous or orphaned structure is ignored.
13. Scope-registry payload shape and digest inputs are well-formed for the separate scope-binding step; profile completeness itself is not a structural-validity condition.

Stable structural issue codes should include, at minimum:

- `INVALID_TILE_KIND_FOR_MODE`
- `UNKNOWN_TOKEN_REFERENCE`
- `UNKNOWN_PARTICLE_SLOT`
- `PARTICLE_NOT_ALLOWED_FOR_SLOT`
- `PARTICLE_HOST_MISSING`
- `PARTICLE_HOST_AMBIGUOUS`
- `DUPLICATE_PARTICLE_SLOT`
- `DUPLICATE_PARTICLE_OCCURRENCE`
- `GUIDED_TOKEN_OCCURRENCE_AMBIGUOUS`
- `GUIDED_DISPLAY_TEXT_MISMATCH`
- `CHALLENGE_DISPLAY_TEXT_MISMATCH`
- `PUNCTUATION_REFERENCE_INVALID`
- `PUNCTUATION_BOUNDARY_INVALID`
- `SURFACE_RECONSTRUCTION_MISMATCH`
- `UNSUPPORTED_TILE_REPRESENTATION`

These are design-level identifiers, not implemented constants. A future implementation must freeze and version the code set before exposing it to UI or persisted records.

## 9. Punctuation mapping

Scenario punctuation rules are explicit metadata. The adapter must not use SentenceValidator, GiNZA, or general language heuristics to infer punctuation.

For each applied punctuation rule:

- `punctuation_id` = exact `rule_id`;
- `mark` = exact rule text;
- `boundary_index` = number of occurrence items preceding the mark in the final S5 occurrence sequence, including the lexical host and every particle occurrence attached to that host;
- `ordinal` = stable order among marks at the same boundary, following the Scenario rule order;
- verify the rule's `after_token_id` maps to exactly one lexical occurrence.

If no punctuation rule applies, the punctuation list is empty. A warning that no punctuation rules exist is not itself structural invalidity. A rule that cannot be attached unambiguously is invalid structure.

## 10. Context / intent scope registry

The current strict Scenario Schema v1 has:

- `context.setting`, `context.description`, `context.participants`;
- `communicative_intent.goal`, `required_information`, `optional_information`, `completion_criteria`.

It does not have S5 context/intent profile IDs or profile versions. The adapter must not synthesize those values.

A later additive scope registry must contain, at minimum:

- `scenario_id`;
- canonical digest of the exact Scenario `context` object;
- canonical digest of the exact Scenario `communicative_intent` object;
- explicit `context_id`, raw context profile version, and completeness;
- explicit `intent_id`, raw intent profile version, and completeness;
- registry schema/version and provenance.

### 10.1 Structural validity is independent from scope completeness

Structural validation answers whether the selected tiles, occurrence sequence, particle-host references, punctuation, and reconstructed surface are internally valid. It does **not** require a Context/Intent registry entry and must not convert missing scope metadata into `INVALID_STRUCTURE`.

Scope binding is a separate metadata-resolution step performed against the same captured Scenario copy:

- **COMPLETE / VALID + no registry entry:** retain the structurally valid construction; set the affected profile completeness to `NOT_DEFINED` (or `INCOMPLETE` where a registry record explicitly says incomplete), with no fabricated profile ID or version. This snapshot may enter S5.3.
- **COMPLETE / VALID + stale/mismatched digest:** reject the old binding; treat the affected profile as `NOT_DEFINED/INCOMPLETE`; do not reuse its ID/version. This snapshot may enter S5.3 with incomplete scope.
- **Invalid occurrence, particle host, punctuation, or surface mapping:** `INVALID_STRUCTURE / INVALID`, regardless of scope registry availability.

Thus `COMPLETE/VALID` describes Game structure only; it does not assert that Context/Intent scope is complete or that language quality can be decided.

### 10.2 Version binding and deterministic provenance

S5.0 is a fixed contract and has no standalone registry-schema-version fields. Do not change S5.0 for C2.4/C2.5. Instead, qualify each non-empty S5 profile-version field with the registry schema version:

`qualified_profile_version = "scope-binding-version-v1:" + SHA256(UTF8(canonical_json([registry_schema_version, raw_profile_version])))`

Use the existing canonical JSON rules: UTF-8, recursively sorted object keys, compact separators, exact string code points, array order preserved, and non-finite numbers rejected. Keep the raw registry schema version, raw profile version, registry record ID, source digests, and provenance in the adapter trace. The qualified version token is placed in `context_profile_version` / `intent_profile_version`, so a registry schema-version change changes the S5.0 snapshot digest and is visible to S5.1/S5.2/RuntimeExecution provenance without adding S5.0 fields. Evidence Match Specs must use the same qualified version token.

For identical registry values and version inputs, qualification and the resulting snapshot digest are deterministic. Changing only registry schema version while keeping the Context/Intent digests and raw profile versions fixed must change the qualified version token and snapshot digest.

### 10.3 Runtime semantics for incomplete scope

The existing S5.1 matcher returns `CONTEXT_SCOPE_INCOMPLETE` when either Context or Intent profile is not COMPLETE. The existing S5.2 policy maps that condition to four independent `UNVERIFIED` decisions with `CONTEXT_SCOPE_INCOMPLETE`; it does not create a structural error or an operational failure. No Evidence match is accepted under an incomplete scope.

A C2.5 runtime test can use `SourceTrust.TEST_ONLY_UNVERIFIED` with an empty, test-isolated Evidence Bundle path. This proves the decision semantics without creating profile IDs, Evidence Records, or invoking a production provider. The S5.3 runtime may still create its deterministic no-evidence bundle envelope; that envelope is not an Evidence Record and does not confer evidence approval.

- Do not infer profile completeness from descriptive text.
- Do not expose intent goal text to Challenge presentation before Submit.
- Test-only fixtures may supply explicit synthetic profiles for positive binding/version tests, but those profiles cannot become production Evidence.

## 11. Source trust and dataset provenance

A normal player Submit maps to `SourceTrust.LIVE_SUBMISSION`. The source is the live attempt, not an Evidence record.

S4 Pilot rows must retain `TEST_ONLY_UNVERIFIED` and their legacy source metadata. Synthetic policy fixtures remain `SYNTHETIC_POLICY_TEST`. Neither may be relabelled LIVE_SUBMISSION to reach a production provider.

The current production Evidence source registry is empty. This mapping document does not approve a source type or enable a production Evidence load.

## 12. Traceability envelope

The adapter should retain a deterministic trace envelope alongside the S5 snapshot, containing:

- adapter contract/version;
- scenario ID and Scenario schema version;
- play mode and mapped TileMode;
- selected tile IDs in original player order;
- tile IDs and kinds used for each lexical/particle occurrence;
- token_id and slot_id source references;
- exact particle-host mapping;
- applied punctuation rule IDs and resulting boundaries;
- context/intent registry version and source digests;
- structural issue codes (empty for valid snapshot);
- resulting snapshot digest.

This trace is diagnostic provenance, not a second evaluation result. It must not include hidden goal text in a Challenge-facing payload.

## 13. Explicit non-goals

This contract does not implement the adapter, change the reconstructor, modify GameSession, add occurrence fields to C1, change Scenario Schema v1, create a production scope registry, load evidence, or connect the UI. Those actions require later phase approval.
