"""Immutable workspace snapshots; each successful operation creates a new revision."""
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Literal
from .models.character_token import CharacterTokenInstance
from .models.punctuation import PunctuationInstance
from .models.pattern import CompositionPattern

CompositionMode = Literal["WORD_FIRST", "SENTENCE_FIRST"]

@dataclass(frozen=True, slots=True)
class WordGroup:
    group_id: str
    member_instance_ids: tuple[str, ...]
    revision: int = 1

@dataclass(frozen=True, slots=True)
class CompositionWorkspace:
    workspace_id: str
    session_id: str
    fixture_revision: str
    mode: CompositionMode
    tokens: tuple[CharacterTokenInstance, ...]
    punctuation: tuple[PunctuationInstance, ...]
    scenario_id: str | None = None
    dialogue_id: str = ""
    dialogue_revision: str = "r1"
    turn_id: str = ""
    turn_revision: str = "r1"
    speaker_id: str = ""
    addressee_id: str | None = None
    selected_pattern_id: str | None = None
    source_refs: tuple[str, ...] = ()
    construction_history_ref: str | None = None
    patterns: tuple[CompositionPattern, ...] = ()
    groups: tuple[WordGroup, ...] = ()
    group_order: tuple[str, ...] = ()
    word_order: tuple[str, ...] = ()
    sentence_order: tuple[str, ...] = ()
    revision: int = 0
    construction_status: str = "EMPTY"
    submission_status: str = "DRAFT"
    mode_history: tuple[str, ...] = ()

    def token_map(self) -> dict[str, CharacterTokenInstance]:
        return {token.character_instance_id: token for token in self.tokens}

    def group_map(self) -> dict[str, WordGroup]:
        return {group.group_id: group for group in self.groups}

    def ordered_instance_ids(self) -> tuple[str, ...]:
        if self.mode == "SENTENCE_FIRST":
            return self.sentence_order
        groups = self.group_map()
        result: list[str] = []
        for atom in self.word_order:
            kind, value = atom.split(":", 1)
            if kind == "token":
                result.append(value)
            elif kind == "group":
                result.extend(groups[value].member_instance_ids)
            else:
                raise ValueError(f"invalid word-order atom: {atom}")
        return tuple(result)

    def next_revision(self, **changes) -> "CompositionWorkspace":
        return replace(self, revision=self.revision + 1, **changes)
