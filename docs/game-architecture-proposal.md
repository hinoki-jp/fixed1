# Game Architecture Proposal

## Purpose

Plan a single-player Japanese Sentence Builder prototype around the existing Sentence Engine. This document proposes boundaries and data flow only; it does not create game modules, UI, persistence, or API routes.

## Facts from the current project

- `SentenceData` Schema v2 carries sentence, translation, level, grammar point labels, chunks, chunking strategy, source, sentence type, and sentence-specific metadata. It has no vocabulary or player fields.
- `JapaneseChunker` exposes GiNZA bunsetsu, SudachiPy token, and Learning strategies. A `Chunk` contains text, trailing punctuation, and source offsets.
- `SentenceGenerator` filters the curated dataset by exact level and sentence type and by inclusion of all requested Grammar Point labels. It chunks selected candidates and returns `SentenceData`.
- `SentenceValidator` handles structural checks and chunk processing. It does not establish Japanese grammatical correctness and is not an answer checker.
- The current curated data is 12 N5 fixed records. There is no Game Engine or game-specific tile/session model in the inspected files.
- The README identifies the existing app as Streamlit. `requirements.txt` contains Streamlit, pandas, SudachiPy, GiNZA, and the `ja_ginza` model package; it does not include React, FastAPI, or a game framework. Per task scope, `app.py` was not inspected.

## Proposed component boundaries

```mermaid
flowchart LR
  UI[Game UI] -->|start challenge| CM[Challenge Manager]
  CM --> SG[SentenceGenerator]
  SG --> SR[CuratedSentenceSource]
  SG --> JC[JapaneseChunker]
  SG --> SD[SentenceData v2]
  SD --> TB[Game Tile Builder]
  TB --> CH[Challenge DTO]
  CH --> UI
  UI -->|ordered tile IDs| AE[Answer Evaluator]
  CH --> AE
  AE --> FB[Feedback]
  FB --> UI
  GS[Game Session: transient state] --> UI
  GS --> CM
```

### Challenge Manager

**Proposal:** Accept level, selected Grammar Point IDs/labels, and sentence type. Call the existing `SentenceGenerator`; return one challenge at a time. It should not query dictionaries, inspect player knowledge, or alter a sentence's chunks. Until canonical Grammar IDs are approved, requests should use the existing labels unchanged.

### Game Tile Builder

**Proposal:** Convert `SentenceData.chunks` into a new, game-owned tile representation. Never mutate `Chunk` or `SentenceData`.

Suggested tile fields:

- `tile_id`: unique within a challenge, so repeated text remains distinguishable.
- `display_text`: text shown on the tile.
- `kind`: `chunk` or `punctuation`.
- `correct_order_index`: expected position used to build/check the answer.
- `source_chunk_index`: optional trace back to the linguistic chunk for debugging/feedback.

The first prototype can create one text tile per Chunk and a separate punctuation tile whenever the Chunk has punctuation. This gives punctuation an explicit, testable position while leaving GiNZA's linguistic chunking untouched. The builder then shuffles the tile list; the answer key remains the original ordered tile IDs.

### Game Session

**Proposal:** Keep one in-memory session for the prototype. It holds `current_challenge_id`, challenge data, available tile IDs, selected tile IDs in order, answer state (`unsubmitted`, `correct`, `incorrect`), and progress through a short set of challenges. Reset/retry mutates only session state. Refresh/restart loss is acceptable for the first prototype; persistent player progress is out of scope.

### Answer Evaluator

**Proposal:** Keep this separate from `SentenceValidator`. The evaluator receives the challenge's expected tile-ID order and the player's submitted ID sequence. It checks that every tile appears once, checks order, and checks punctuation tile placement. For the first version, require an exact tile sequence; duplicate visible text remains safe because IDs identify tiles.

For future alternate answers, extend the challenge contract with explicit accepted sequences or a declared comparison policy. Do not infer alternate Japanese grammar from punctuation or from `SentenceValidator`; human-reviewed alternatives should be attached to challenge content.

### Feedback System

**Proposal:** On submission, show correct/incorrect state, assembled answer, original sentence, Thai translation, and the unchanged Grammar Point labels. On an incorrect answer, optionally reveal the target ordering after the player requests it. Feedback should not query Dictionary data in this prototype.

## Prototype gameplay flow

1. Start a challenge from the N5 fixed dataset, optionally filtered by an existing Grammar Point label.
2. Show the Thai translation and scrambled Japanese text/punctuation tiles.
3. Let the player select tiles into an answer row; support moving/removing a selected tile.
4. Submit the ordered tile IDs to the Answer Evaluator.
5. Compare the answer, including punctuation tile placement.
6. Show feedback with the target Japanese sentence, translation, and Grammar Points.
7. Advance or retry while keeping progress only in the current session.

## Invariants

- Sentence Engine has no Game Engine dependency.
- Game Engine has no Dictionary or Player Data dependency.
- Game Tiles are a projection of SentenceData, not GiNZA Chunks.
- AnswerEvaluator is not SentenceValidator.
- No persistent score, login, multiplayer, external API, Jitendex, or Yomitan integration is part of this prototype.

