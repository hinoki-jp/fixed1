"""Bridge evaluation to the existing Dictionary Lookup modules when configured."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any

from jitendex_turso import DictionaryServiceError, JitendexRepository
from sentence_analyzer import AnalyzerUnavailable, SudachiSentenceAnalyzer


class SharedDictionaryService:
    def __init__(self):
        project_path = os.environ.get("DICTIONARY_PROJECT_PATH", "").strip()
        self.shared = False
        self.dictionary_module = None
        self.prepare_dictionary_data = None
        if project_path:
            if not os.environ.get("TURSO_DATABASE_URL", "").strip() \
                    or not os.environ.get("TURSO_AUTH_TOKEN", "").strip():
                raise DictionaryServiceError("Backend Turso credentials are not configured")
            root = Path(project_path).resolve()
            if not root.is_dir():
                raise AnalyzerUnavailable("DICTIONARY_PROJECT_PATH does not exist")
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            self.dictionary_module = importlib.import_module("src.dictionary")
            translator = importlib.import_module("src.translator")
            self.prepare_dictionary_data = translator.prepare_dictionary_data
            self.shared = True
            return
        self.analyzer = SudachiSentenceAnalyzer()
        self.jitendex = JitendexRepository()

    def analyze_and_lookup(self, text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        tokens, _lookup_results, evidence = self.lookup_text(text)
        return tokens, evidence

    def lookup_text(self, text: str) -> tuple[list[dict[str, Any]], Any, list[dict[str, Any]]]:
        """Return tokens, raw lexical matches, and flattened Jitendex evidence."""
        if self.shared:
            tokens = self.dictionary_module.analyze_word(text)
            lexical_results = self.dictionary_module.lookup_text(text)
            evidence = self.prepare_dictionary_data(lexical_results)
            return tokens, lexical_results, evidence
        tokens = self.analyzer.analyze(text)
        entries = self.jitendex.lookup_tokens(tokens)
        return tokens, {"tokens": tokens, "entries": entries}, entries

