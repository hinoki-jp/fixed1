# Prototype Development Plan

## Current project facts

- The repository has a Python Sentence Engine: Schema v2 `SentenceData`, a curated JSON Repository, a Generator, a structural Validator, and the existing GiNZA/SudachiPy Chunking Engine.
- The current dataset contains 12 N5 fixed sentences. Grammar labels are free-form strings and must remain unchanged until the standardization proposal is reviewed.
- The README describes the existing application as Streamlit. The checked requirements include Streamlit, pandas, SudachiPy, GiNZA, and `ja_ginza`; they do not include a JavaScript frontend, FastAPI, or Phaser.
- The current scope has no game session, tile builder, answer evaluator, or feedback component. This task creates none of them.

## Technology options

| Option | Development speed | Interaction and tile handling | Python connection | Growth path |
|---|---|---|---|---|
| Streamlit, already in this repository | Fastest for a first flow because the project already uses it. | Button/tap tile selection is straightforward. Streamlit reruns the script after interactions; session state keeps values across reruns but is tied to the browser tab and is not persistent. Custom drag/drop and precise animation are less natural. | Direct Python calls to Generator and Validator; no API boundary needed. | Good for internal learning demos; a more interactive game may eventually need a dedicated frontend. |
| React + TypeScript + Vite, with FastAPI | More setup than Streamlit, but makes the UI/API boundary explicit. | React's event handlers and state suit immediate tile reorder, keyboard/touch input, and drag/drop components. Keep answer assembly local to the browser until submit. | FastAPI exposes typed JSON endpoints around existing Python modules. Use ordinary request/response for the first single-player puzzle; add WebSockets only if later gameplay needs continuous server push. | Can continue as a web client; the backend can remain Python. A separate game framework can be introduced later if gameplay needs a canvas loop. |
| Phaser client + FastAPI service | Highest initial setup for this tile-only prototype. | A 2D game canvas supports scenes, input, and continuous game rendering; it is more than the current tile-ordering loop needs. | Phaser sends challenge/answer data to the Python service through a JSON API. | Better fit if the later 5-grid character movement/arcade concept becomes part of the actual prototype. Phaser targets 2D browser games and supports JavaScript/TypeScript. |

### Recommendation

For a quick usability check of the specified sentence-builder flow, start with **Streamlit and click/tap tile selection**, since it reuses the current Python app stack and avoids adding a frontend build system. Treat drag-and-drop as optional for this first experiment; do not make an external Streamlit component a core dependency before testing the simpler selection flow.

If drag-and-drop, mobile touch layout, or highly responsive animation is a firm prototype requirement, use **React + TypeScript + Vite with a FastAPI adapter** instead. Keep Sentence Engine APIs in Python and transfer only JSON DTOs. This adds dependencies but preserves the required separation. For a later real-time 2D movement game, evaluate Phaser as the client while retaining Python for challenge data and evaluation services.

This recommendation distinguishes immediate UI responsiveness from multiplayer/server real-time communication: a single-player tile puzzle can update locally in the browser and submit an answer with a normal request; it does not need WebSockets just to feel responsive.

## Proposed implementation stages (approval required before coding)

### Stage 0 — Confirm decisions

- Approve the proposed canonical Grammar Point IDs/names or defer them; no dataset migration until approved.
- Choose Streamlit click/tap selection for the first flow, or React/FastAPI if drag-and-drop is a must-have.
- Confirm whether punctuation should be a movable tile in the prototype. Recommended default: yes, as a separate Game Tile generated from a Chunk's punctuation field.

### Stage 1 — Define game-only contracts

- Add Game Tile, Challenge DTO, Game Session, and evaluation-result data types in a game-specific package.
- Unit test IDs, target order, punctuation projection, deterministic shuffle via injected RNG, and duplicate visible tile text.
- Keep imports one-way: Game Engine may import Sentence Engine; Sentence Engine must not import Game Engine.

### Stage 2 — Challenge creation

- Add a Challenge Manager that calls the current SentenceGenerator with N5/fixed filters.
- Pass through SentenceData without editing it. Build Game Tiles from its chunks and keep the correct answer separately.
- Test missing labels, insufficient dataset matches, and stable transfer of translation/source/grammar labels.

### Stage 3 — Session and answer rules

- Implement transient current challenge, available/selected tile IDs, answer state, and challenge progress.
- Implement exact-order evaluation, missing/duplicate/unknown tile checks, and punctuation placement.
- Keep AnswerEvaluator independent from SentenceValidator. Design an extension point for human-approved alternate orders but do not auto-accept them yet.

### Stage 4 — Minimal UI

- Show the translation and scrambled tiles.
- Support selecting a tile, removing/reordering a selected tile, submit, reset, and next challenge.
- Show correct/incorrect feedback and the canonical sentence, translation, and Grammar Points.
- Include keyboard-accessible controls and a touch-friendly layout even if the first version uses click/tap instead of drag/drop.

### Stage 5 — Acceptance and handoff

- Test all 12 current records through Repository → Generator → Game Tile Builder → Evaluator.
- Cover punctuation, exact answer, wrong order, missing tile, duplicate tile ID, and repeated display strings.
- Manually play the flow in a browser at desktop and narrow/mobile widths.
- Confirm no Dictionary, Player Data, external API, login, or persistent score dependency has entered the prototype.

## Risks and limits

- Twelve sentences are enough to test the flow, not enough to judge replay value or broad N5 Grammar Point coverage.
- Grammar labels have mixed naming styles and small per-label counts. Canonical IDs need human review; generated IDs must not be mistaken for established grammar standards.
- Linguistic chunks are not necessarily ideal game tiles. The independent Game Tile Builder permits experimentation without changing Chunking output.
- Exact tile order treats the dataset's one segmentation as the answer. Learner-friendly alternate segmentations/answers require curated, reviewed answer rules.
- GiNZA model startup may cause first-request delay. Warm-up should be measured before adding caching complexity.
- In-memory session data disappears on refresh/server restart and is not shared across devices; persistence is intentionally deferred.
- React/FastAPI introduces a second toolchain and local API configuration. Streamlit is simpler but less flexible for polished drag/drop and animation.

## Official technology references

- Streamlit documents that interactions rerun the script and that Session State preserves values across reruns; it is session-scoped and non-persistent: [Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state).
- React's official guide describes event handlers and component state for updating interactive UI: [Adding Interactivity](https://react.dev/learn/adding-interactivity).
- FastAPI's official tutorial covers building Python web APIs, and its async guide describes async path operations: [Tutorial](https://fastapi.tiangolo.com/tutorial/), [Concurrency](https://fastapi.tiangolo.com/async/).
- Phaser describes itself as a 2D HTML5 browser game framework with WebGL/Canvas rendering and JavaScript/TypeScript support: [What is Phaser?](https://docs.phaser.io/phaser/getting-started/what-is-phaser), [First Phaser Game](https://docs.phaser.io/phaser/getting-started/making-your-first-phaser-game).

