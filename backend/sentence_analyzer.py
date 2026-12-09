"""Lazy SudachiPy adapter so Backend startup remains available without optional NLP."""


class AnalyzerUnavailable(RuntimeError):
    pass


class SudachiSentenceAnalyzer:
    def __init__(self):
        try:
            from sudachipy import dictionary, tokenizer
            self.tokenizer = dictionary.Dictionary().create()
            self.mode = tokenizer.Tokenizer.SplitMode.C
        except (ImportError, OSError) as exc:
            raise AnalyzerUnavailable("SudachiPy is not installed in this backend environment") from exc

    def analyze(self, text: str) -> list[dict]:
        result = []
        for token in self.tokenizer.tokenize(text, self.mode):
            surface = token.surface()
            if not surface.strip():
                continue
            result.append({
                "surface": surface,
                "base_form": token.dictionary_form(),
                "reading": token.reading_form(),
                "part_of_speech": list(token.part_of_speech()),
            })
        return result

