# C2.5 Project Acceptance Record

**Status: ACCEPTED**  
**Acceptance date:** 2026-11-30  
**Accepted scope:** Phase C2.5 — Isolated Adapter Prototype  
**Acceptance authority:** Explicit user approval in the project conversation on 2026-11-30.

## 1. Acceptance decision

C2.5 is accepted as an isolated adapter prototype, within the scope and limitations documented by PR #18 and the latest independent review.

This acceptance confirms the project-level design and implementation direction for the prototype. It does not assert that the adapter is connected to the live application Submit path, and it does not certify linguistic correctness or production evidence readiness.

## 2. Source and validation identity

| Item | Recorded value |
|---|---|
| C2.5 implementation PR | [PR #18](https://github.com/hinoki-jp/fixed1/pull/18) |
| PR #18 base commit | `8f6f0363f3287d6712664a9766ee959efe39bb5d` |
| Latest PR #18 documentation head at acceptance | `67c486548a28199cbc1d1b7d5b20973f092a2c34` |
| Source/test code head validated by CI | `50aa0369a2041dff8c91a19d613f810591f750e4` |
| PR-event merge ref checked out by CI | `db87bf5c4a464b226c506f02037280598d41fa29` |
| Difference after validated source/test head | Documentation-only update to `docs/c2-5-isolated-adapter-prototype.md`; no subsequent source, test, or workflow changes were recorded. |

The CI jobs validated the PR merge ref, which contained the validated code/test head merged with the stated base. The latest PR head additionally contains documentation updates only.

## 3. CI evidence

The following GitHub Actions runs were reported and checked for the validated code/test head and corresponding PR merge ref:

| Validation | Workflow run | Result | Artifact |
|---|---:|---:|---:|
| C2.5 focused adapter tests | [46420400236](https://github.com/hinoki-jp/fixed1/actions/runs/46420400236) | **36 passed** | `15378104794` |
| Full repository test suite | [46420400239](https://github.com/hinoki-jp/fixed1/actions/runs/46420400239) | **347 passed** | `15378486667` |

Both runs used the PR-event merge ref `db87bf5c4a464b226c506f02037280598d41fa29`.

### Recorded validation environment

- Python 3.12.16
- spaCy 3.8.18
- GiNZA 5.3.1
- ja_ginza 5.3.0
- SudachiPy 0.6.11
- SudachiDict-core 20260723
- `pip check` passed
- The real `ja_ginza` model loaded and its version metadata was checked.

The workflow artifacts have a 30-day retention period. This acceptance record preserves the run IDs, artifact IDs, commit identities, test counts, and environment summary so the acceptance evidence remains traceable after artifact expiry. The artifacts themselves are not copied or represented as permanent repository files.

## 4. Verified dependency-manifest alignment

The repository `requirements.txt` at the accepted PR head lists these six runtime packages:

- `streamlit`
- `pandas`
- `sudachipy`
- `sudachidict_core`
- `ginza`
- `ja_ginza`

The C2.5 focused workflow and full-suite workflow install the same package set in stages: Streamlit and pandas first, followed by explicit pinned versions of spaCy and the Japanese NLP stack. The five NLP packages (spaCy plus the four Japanese NLP packages) are version-checked; Streamlit and pandas are installed without exact version pins. The workflows do not invoke `pip install -r requirements.txt`, but the inspected manifest's six declared packages are explicitly covered by their install steps.

This is sufficient to establish package-name coverage for the inspected manifest, not a fully locked/reproducible dependency environment. The generated `pip freeze` artifact is the run-specific environment snapshot. Maintaining a committed lock/constraints strategy and pinning the remaining application dependencies is a follow-up reproducibility improvement, not a C2.5 acceptance blocker.

## 5. Accepted implementation boundaries

C2.5 remains an isolated adapter prototype with these boundaries:

- It does not wire `GamePlayFlow.submit()` or replace the live Submit path.
- The current application Submit path remains on C1.
- It does not modify C1 contracts, S5.0–S5.3 runtime contracts, Scenario Schema v1, GameSession, GamePlayFlow, SentenceReconstructor, Sentence Engine, UI, or `app.py`.
- It does not enable production evidence. The production evidence allowlist remains empty.
- S4 pilot and synthetic policy fixtures remain test-only and are not promoted to runtime evidence.
- Structural validation is not linguistic certification.
- C3 Game integration has not been authorized by this acceptance.

## 6. Review conclusions and regression evidence

The acceptance incorporates the latest review findings and the corresponding implementation/CI evidence recorded for PR #18:

1. Raw construction information and duplicate particle-slot assignment dispositions are retained in the adapter trace rather than silently discarded.
2. Incomplete Context/Intent scope is tested as distinct from structural validity; the regression verifies four UNVERIFIED dimension decisions and no production evidence-provider call.
3. Malformed captured Scenario JSON is treated as operational `ADAPTER_INPUT_INVALID`, not misreported as a language or structural judgment.
4. Scope registry versioning and deterministic identity are documented as part of the adapter contract.
5. No C1 fallback is introduced.
6. Focused and full-suite CI results are recorded above.

The user's independent review covered documentation and workflows, not direct source-code/test-code inspection or independent execution. The implementation/test conclusions above therefore rely on the recorded CI evidence and implementation report, and are not described as an independent source-code audit by the user.

## 7. Follow-up safeguards (non-blocking)

The following recommendations are accepted as maintenance safeguards. They are not new blockers and do not change the approved architecture:

### 7.1 Preserve end-to-end raw-to-diagnostic traceability

When extending the adapter trace, preserve a navigable relationship across:

`Raw Tile → Occurrence → Particle Choice → Assignment → Rejected disposition → Diagnostic Issue`

Where an assignment or choice is rejected, retain the rejection reason and stable references to the relevant Tile, Slot, and Occurrence IDs. Do not silently normalize or erase rejected source information.

### 7.2 Keep dependency coverage and reproducibility explicit

The current workflow package coverage was compared with the root `requirements.txt` and is documented in Section 4. Future dependency changes must update the workflows and manifest together. Consider a committed constraints/lock strategy and pinning currently unpinned application dependencies; do not mistake `pip freeze` artifacts with 30-day retention for a permanent lock file.

### 7.3 Preserve acceptance evidence in repository records

For each future phase acceptance, record at minimum the validated code/test commit, PR merge ref where relevant, workflow run IDs, test counts, Python/package environment, and artifact IDs. Keep the durable summary in the repository even when CI artifacts expire.

## 8. Explicit non-authorizations

This acceptance does **not** authorize:

- Merging PR #18 or any other pull request.
- Starting C3 design or implementation.
- Wiring the adapter into the live Submit flow.
- Promoting pilot/synthetic evidence to production.
- Enabling a production evidence provider or changing the empty production allowlist.
- Changing C1 or other protected architecture/contracts.

Each item requires a separate explicit decision and authorization.
