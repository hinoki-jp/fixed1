"""Japanese sentence chunking for the sentence-building engine.

The API keeps linguistic analysis separate from learner-facing chunk policies.
GiNZA is the default strategy; SudachiPy and rule-adjusted learning chunks are
also available for comparison and future game settings.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Literal

Strategy = Literal["ginza", "sudachi", "learning"]
_PUNCTUATION = "。．.!！?？、，,;；:：」』】）》)]}〉》"


class ChunkingError(RuntimeError):
    """Raised when an analyzer cannot be loaded or the text cannot be chunked."""


@dataclass(frozen=True)
class Chunk:
    text: str
    punctuation: str = ""
    start: int = 0
    end: int = 0


@dataclass(frozen=True)
class ChunkingResult:
    sentence: str
    strategy: str
    chunks: tuple[Chunk, ...]

    @property
    def reconstructed(self) -> str:
        return "".join(chunk.text + chunk.punctuation for chunk in self.chunks)

    def to_dict(self) -> dict:
        return {"sentence": self.sentence, "strategy": self.strategy,
                "chunks": [asdict(chunk) for chunk in self.chunks]}


class JapaneseChunker:
    """Reusable chunker; model loading is lazy and one model is cached per instance."""

    def __init__(self, strategy: Strategy = "ginza", *, nlp=None, ginza_module=None,
                 sudachi_tokenizer=None):
        if strategy not in ("ginza", "sudachi", "learning"):
            raise ValueError(f"Unsupported chunking strategy: {strategy}")
        self.strategy = strategy
        self._nlp, self._ginza = nlp, ginza_module
        self._sudachi = sudachi_tokenizer

    def _load_ginza(self):
        if self._nlp is not None and self._ginza is not None:
            return self._nlp, self._ginza
        try:
            import ginza
            import spacy
            self._nlp = spacy.load("ja_ginza")
            self._ginza = ginza
        except (ImportError, OSError) as exc:
            raise ChunkingError(
                "GiNZA/model ja_ginza is unavailable. Install ginza and ja_ginza."
            ) from exc
        return self._nlp, self._ginza

    def _load_sudachi(self):
        if self._sudachi is None:
            try:
                from sudachipy import Dictionary, SplitMode
                dictionary = Dictionary()
                tokenizer_factory = getattr(dictionary, "tokenizer", None)
                self._sudachi = (tokenizer_factory(mode=SplitMode.C) if tokenizer_factory
                                 else dictionary.create(mode=SplitMode.C))
            except ImportError as exc:
                raise ChunkingError("SudachiPy is unavailable. Install sudachipy and sudachidict_core.") from exc
        return self._sudachi

    def chunk(self, sentence: str) -> ChunkingResult:
        sentence = sentence.strip()
        if not sentence:
            raise ValueError("sentence must not be empty")
        if self.strategy == "sudachi":
            raw = self._sudachi_spans(sentence)
        else:
            raw = self._ginza_spans(sentence)
            if self.strategy == "learning":
                raw = self._apply_learning_rules(sentence, raw)
        chunks = tuple(self._make_chunks(sentence, raw))
        result = ChunkingResult(sentence, self.strategy, chunks)
        if result.reconstructed != sentence:
            raise ChunkingError("Chunk output did not preserve the original sentence")
        return result

    def _ginza_spans(self, sentence: str) -> list[tuple[int, int]]:
        nlp, ginza = self._load_ginza()
        doc = nlp(sentence)
        spans = [(span.start_char, span.end_char) for span in ginza.bunsetu_spans(doc)]
        return self._validate_spans(sentence, spans)

    def _sudachi_spans(self, sentence: str) -> list[tuple[int, int]]:
        tokenizer = self._load_sudachi()
        return self._validate_spans(sentence, [(m.begin(), m.end()) for m in tokenizer.tokenize(sentence)])

    @staticmethod
    def _validate_spans(sentence: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
        if not spans or spans[0][0] != 0 or spans[-1][1] != len(sentence):
            raise ChunkingError("Analyzer spans do not cover the complete sentence")
        previous = 0
        for start, end in spans:
            if start != previous or end <= start:
                raise ChunkingError("Analyzer returned overlapping or incomplete spans")
            previous = end
        return spans

    @staticmethod
    def _apply_learning_rules(sentence: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """Merge adjective negative-polite endings (e.g. 難しく / ないです)."""
        if len(spans) < 2:
            return spans
        # GiNZA generally emits these as adjacent bunsetsu. Keep this rule
        # deliberately narrow so the linguistic strategy remains available.
        merged = []
        index = 0
        while index < len(spans):
            start, end = spans[index]
            if index + 1 < len(spans):
                next_start, next_end = spans[index + 1]
                left = sentence[start:end]
                right = sentence[next_start:next_end]
                if left.endswith("く") and re.match(r"^(?:ない|ありません|なかった|なく)", right):
                    merged.append((start, next_end))
                    index += 2
                    continue
            merged.append((start, end))
            index += 1
        return merged

    @staticmethod
    def _make_chunks(sentence: str, spans: list[tuple[int, int]]) -> list[Chunk]:
        chunks = []
        for start, end in spans:
            text = sentence[start:end]
            core = text.rstrip(_PUNCTUATION)
            punctuation = text[len(core):]
            if core:
                chunks.append(Chunk(core, punctuation, start, end))
            elif chunks:
                previous = chunks[-1]
                chunks[-1] = Chunk(previous.text, previous.punctuation + punctuation, previous.start, end)
            else:
                chunks.append(Chunk(text, "", start, end))
        return chunks

