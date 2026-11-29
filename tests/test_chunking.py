import unittest

from src.chunking import ChunkingError, JapaneseChunker


class FakeSpan:
    def __init__(self, start, end):
        self.start_char = start
        self.end_char = end


class FakeDoc:
    def __init__(self, sentence):
        self.text = sentence


class FakeNlp:
    def __call__(self, sentence):
        return FakeDoc(sentence)


class FakeGinza:
    @staticmethod
    def bunsetu_spans(doc):
        sentence = doc.text
        desired = {
            "私は学生です。": ["私は", "学生です", "。"],
            "この本は難しくないです。": ["この", "本は", "難しく", "ないです", "。"],
            "昨日は雨が降っていました。": ["昨日は", "雨が", "降っていました", "。"],
        }[sentence]
        spans = []
        cursor = 0
        for part in desired:
            spans.append(FakeSpan(cursor, cursor + len(part)))
            cursor += len(part)
        return spans


class FakeMorpheme:
    def __init__(self, start, surface):
        self._start = start
        self._surface = surface

    def begin(self):
        return self._start

    def end(self):
        return self._start + len(self._surface)


class FakeSudachi:
    def tokenize(self, sentence):
        pieces = ["私は", "学生", "です", "。"]
        cursor = 0
        result = []
        for part in pieces:
            result.append(FakeMorpheme(cursor, part))
            cursor += len(part)
        return result


class ChunkingTests(unittest.TestCase):
    def make_chunker(self, strategy):
        return JapaneseChunker(strategy, nlp=FakeNlp(), ginza_module=FakeGinza,
                               sudachi_tokenizer=FakeSudachi())

    def test_ginza_chunks_separate_punctuation_and_reconstruct(self):
        result = self.make_chunker("ginza").chunk("私は学生です。")
        self.assertEqual([chunk.text for chunk in result.chunks], ["私は", "学生です"])
        self.assertEqual([chunk.punctuation for chunk in result.chunks], ["", "。"])
        self.assertEqual(result.reconstructed, "私は学生です。")
        self.assertEqual(result.to_dict()["strategy"], "ginza")

    def test_learning_policy_merges_adjective_negative(self):
        result = self.make_chunker("learning").chunk("この本は難しくないです。")
        self.assertEqual([chunk.text for chunk in result.chunks], ["この", "本は", "難しくないです"])
        self.assertEqual(result.chunks[-1].punctuation, "。")
        self.assertEqual(result.reconstructed, "この本は難しくないです。")

    def test_sudachi_strategy_exposes_word_tokens(self):
        result = self.make_chunker("sudachi").chunk("私は学生です。")
        self.assertEqual([chunk.text for chunk in result.chunks], ["私は", "学生", "です"])
        self.assertEqual(result.reconstructed, "私は学生です。")

    def test_rejects_empty_input_and_unknown_strategy(self):
        with self.assertRaises(ValueError):
            self.make_chunker("ginza").chunk("  ")
        with self.assertRaises(ValueError):
            JapaneseChunker("unknown")

    def test_rejects_incomplete_analyzer_spans(self):
        class BrokenGinza:
            @staticmethod
            def bunsetu_spans(doc):
                return [FakeSpan(1, len(doc.text))]

        chunker = JapaneseChunker("ginza", nlp=FakeNlp(), ginza_module=BrokenGinza)
        with self.assertRaises(ChunkingError):
            chunker.chunk("私は学生です。")


if __name__ == "__main__":
    unittest.main()
