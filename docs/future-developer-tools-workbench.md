# Future Direction — Separate Developer Tools Workbench

**Status:** Recorded as a future architectural direction only. This document does not authorize implementation or change the current B1 scope.
**Project:** Kotoba no Tsukaikata Lab / ことばの使い方ラボ

## 1. Intent

In addition to the learner-facing application, the project should eventually have a separate suite of developer/authoring tools used to create, inspect, validate, test, and maintain the application and its learning content.

These tools are for the project builder, reviewers, and content authors. They are not learner-facing game features and should not be mixed into the normal player interface.

The goal is to make app development and content maintenance safer and more repeatable without turning the learner application into an administration console.

## 2. Separation principle

Treat the future tools suite as a distinct development workbench with its own entry points and clearly bounded responsibilities.

- Keep learner-facing app entry points separate from tool entry points.
- Do not place authoring or diagnostic controls inside Challenge or Guided player views.
- Do not expose answer keys, hidden intent, reviewer notes, internal IDs, evidence provenance, or diagnostic data to ordinary players.
- Tools may call the project's public/domain interfaces, repositories, validators, and test services; avoid duplicating business rules or implementing competing versions of core logic.
- Keep Sentence Engine, Scenario data, Game Engine, Language Evaluation, and future Dictionary/Vocabulary components behind their existing contracts.
- Do not let a tool silently rewrite production data. Prefer preview, explicit confirmation, backups/versioning, and auditable output for any future write operation.
- Keep developer-only dependencies and optional utilities out of the learner app's minimal runtime dependency set where practical.
- Keep tools runnable locally and independently of production deployment. Do not require a hosted service merely to author or validate content.

## 3. Candidate tool categories — proposals, not approved implementation

The following are possible categories to evaluate when the project reaches an appropriate phase. They are not a commitment to build every item.

1. **Scenario Authoring Tool** — create and edit scenario definitions, dialogue, player intent, word banks, particle slots, accepted patterns, alternatives, and hint content through a guided interface.
2. **Scenario / Data Validator** — validate schemas, required fields, references, token/slot relationships, duplicate identifiers, missing translations, and approval metadata before data enters the app.
3. **Construction Preview Tool** — preview Challenge and Guided presentations from the same scenario, compare attached/separate particle presentation, and inspect valid construction paths without exposing authoring data to players.
4. **Evaluation Evidence Review Tool** — inspect the four independent dimensions (Grammar, Naturalness, Context, Meaning), review cases, approval status, provenance, confidence, and policy/version information. It must not auto-approve or turn unknown answers into wrong answers.
5. **Dataset / Import-Export Tool** — import and export versioned scenario/content files, produce diffs, detect destructive changes, and support controlled migration.
6. **Test & Regression Runner** — run focused and full test suites, report dependency/interpreter versions, and produce reproducible validation reports.
7. **Diagnostic / Inspection Tool** — inspect reconstruction traces, particle-host relations, occurrence identity, scope digests, and adapter snapshots in a developer-only environment. Sensitive fields must never be exposed through the public player app.
8. **Release / Compatibility Check Tool** — check dependency pins, Python compatibility, data schema versions, and release readiness before packaging.

## 4. Suggested repository organization — provisional

No directories are created by this note. When implementation is separately authorized, consider an isolated structure such as:

```text
tools/
  README.md
  scenario_authoring/
  scenario_validation/
  construction_preview/
  evaluation_review/
  data_io/
  diagnostics/
  release_checks/
```

Possible local entry points could be scripts or a separate developer-only Streamlit app. The final choice should be made after identifying which tools need a UI and which are better as command-line utilities. Do not assume the whole suite should be another Streamlit app.

## 5. Dependency and environment separation

The current confirmed local environment is Windows with **Python 3.14.6**, which the user requires to remain unchanged.

The user confirmed this installation sequence works and it must be preserved exactly unless the user explicitly approves a change:

```powershell
python --version
python -m venv .venv-b1
.\.venv-b1\Scripts\Activate.ps1

python -m pip install --upgrade pip setuptools wheel
python -m pip install --only-binary=:all: spacy==3.8.18

python -m pip install SudachiPy==0.6.11 SudachiDict-core==20260723 ginza==5.3.1 ja_ginza==5.3.0

python -m pip check
python -c "import spacy; nlp = spacy.load('ja_ginza'); print(spacy.__version__); print([(token.text, token.pos_) for token in nlp('私は学校へ行きます。')])"
```

For future tool development:
- Prefer a separate development environment (for example, `.venv-tools`) if tool-only dependencies grow beyond the learner app requirements.
- Reuse the confirmed Python 3.14.6 and Japanese NLP package pins where required; do not assume every tool needs to load GiNZA.
- Avoid installing large authoring, visualization, packaging, or inspection dependencies into the learner runtime unless there is a clear runtime need.
- Record and test dependency versions for each environment independently.
- Do not add `jitendex.db` or other large data assets to routine source transfers unless a specific tool requires them.

## 6. Data safety and governance

- Treat authored Scenario and evaluation evidence as versioned project data.
- Separate draft, reviewed, and approved content states.
- Preserve provenance and reviewer decisions; never fabricate reviewer approval.
- Show diffs before replacing existing data.
- Make destructive or bulk changes explicit and recoverable.
- Do not allow tools to bypass current schema validation, evidence policy, or approval gates.
- Do not change Scenario Schema v1, C1 contracts, S5 contracts, production allowlists, or accepted-answer semantics as a side effect of tool development.

## 7. Current boundaries

This is a future-planning note only. It does not authorize:
- creating the `tools/` directory or implementing any tool;
- changing the current B1 Test Lab or its approved scope;
- changing `app.py`, `prototype_app.py`, or `prototype_app_v2.py`;
- modifying Sentence Engine, SentenceData, Scenario Schema v1, C1, S5, or production Evidence policy;
- adding AI/API evaluation, Dictionary/Vocabulary Engine, user accounts, persistent player data, scores, or multiplayer;
- merging any pull request or starting a later project phase.

Before implementation, agree on the first tool's purpose, users, inputs/outputs, data-write permissions, security boundary, and acceptance tests. Build only the smallest useful tool first, separately from the learner app.
