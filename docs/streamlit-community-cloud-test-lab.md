# Streamlit Community Cloud Test Lab

**Branch:** `streamlit-cloud-test-lab`  
**Entrypoint:** `construction_test_app.py`  
**Base:** `phase-c2-6-b1-local-streamlit-test-lab` at B1 head `547f1c388a5047f60235457db9c8077856d23201`  
**Main branch:** untouched; this branch is not merged into `main`.

## Purpose

This branch prepares the existing C2.6-B1 Construction Test Lab for a user-owned Streamlit Community Cloud deployment. It reuses the B1 player harness and the real Scenario / GamePlayFlow / GameSession / SentenceReconstructor path. It does not implement a new game engine.

## Scope and boundaries

- `construction_test_app.py` is the Streamlit entrypoint. Do not change `app.py`.
- The existing B1 app records visible player actions for multiple runs during the current app visit.
- The player can download one JSON export containing the runs and tester notes.
- The export excludes hidden communicative intent, Accepted Answers, evaluation records, and internal Token / Tile / Slot IDs.
- There is no database, account system, cross-visit history, or background telemetry in this branch.
- Streamlit session state and its test log are temporary. Download the JSON before closing or refreshing the app. A durable cross-visit store requires a separately designed database and access-control layer; do not treat this JSON download as cloud database persistence.
- No changes to Sentence Engine, SentenceData, Scenario Schema v1, C1/S5 contracts, production evaluation, or gameplay engine.
- No merge into `main`.

## Runtime

The application dependency file pins the user's confirmed Japanese NLP versions:

- Python target: 3.14 (CI was run on Python 3.14.6)
- spaCy 3.8.18
- SudachiPy 0.6.11
- SudachiDict-core 20260723
- GiNZA 5.3.1
- ja_ginza 5.3.0

Streamlit Community Cloud asks for a Python version in its Advanced settings. Select Python 3.14 if it is available. The cloud service chooses its own patch release; the CI's exact 3.14.6 patch is not guaranteed to be selectable there.

## Deployment steps (performed by the repository owner)

1. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in to your own account.
2. Connect/authorize the GitHub account that has admin access to `hinoki-jp/fixed1`.
3. Choose **Create app** → **Yup, I have an app**.
4. Select repository `hinoki-jp/fixed1`.
5. Select branch `streamlit-cloud-test-lab`.
6. Set the main file path to `construction_test_app.py`.
7. Open **Advanced settings** and choose Python 3.14 if available. No secrets are required by this branch.
8. Check the app's visibility/access settings before sharing the URL. The GitHub repository is public; do not assume the app is private.
9. Deploy. Wait for the build to finish, then open the app and test both Challenge and Guided.

Do not deploy until the remaining developer-owned pre-deployment security gate below is explicitly closed.

## Pre-deployment gate

The B1 implementation report states that browser / Streamlit WebSocket payload inspection is still required before any deployment-readiness claim. The Challenge view uses an allowlisted projection, but the full Scenario remains in server-side Python state. Source-level tests and CI do not replace an actual browser-payload inspection.

This branch preparation does not claim that this gate has passed. The developer must complete and record the inspection before the user deploys the app.

## How to play-test and send results back

1. Open the deployed app URL.
2. Choose a Scenario and play Challenge or Guided. Switching Scenario or mode starts another recorded run.
3. If something confusing happens, open **บันทึกและส่งออกผลการทดสอบ** and write a short note describing what you expected and what happened.
4. Download **บันทึกการเล่น (.json)** before leaving the app. The export includes all runs retained during that app visit.
5. Attach that JSON file in the ChatGPT conversation. Add screenshots only when the issue is visual; mention the Scenario and mode if they are not clear from the note.
6. I can inspect the exported action sequence, identify where the experience diverged from the intended flow, and prepare a focused issue / fix proposal.

The JSON is a player-interaction trace, not a linguistic correctness verdict or a complete technical diagnostic dump. Do not manually edit hidden or internal fields into it.

## Durable game-data storage (future decision)

If the requirement is to retain play history across browser visits, app restarts, or multiple testers, this branch is not sufficient. We will need a separate approval for:
- a database provider and ownership (for example, a user-owned managed Postgres service);
- private credentials stored in Streamlit secrets, never in Git;
- an explicit data schema and retention/export policy;
- access control so one tester cannot read another tester's records;
- a migration and deletion strategy.

Until those decisions are made, the safe first-test workflow is JSON export followed by uploading the file here.


## What this build lets you test

This is the C2.6-B1 **sentence-construction** Test Lab for Challenge and Guided. It is not yet the 2D 5×5 character-and-moving-word-token gameplay described in the separate Gameplay design / World Core branches. Character movement, token spawning, and the integrated 2D encounter loop are not part of this Streamlit app yet.
