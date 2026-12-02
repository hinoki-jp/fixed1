"""Isolated Unicode EGC technical spike for ECP-MC-3A-S0.

This module is research-only. It does not normalize input, classify punctuation,
create Character Token instances, or provide a runtime/player-facing token bank.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable

TARGET_UNICODE_VERSION = "18.0.0"
TARGET_UAX29_REVISION = "49"


@dataclass(frozen=True)
class Candidate:
    name: str
    package_version: str | None
    unicode_version: str | None
    available: bool
    limitation: str | None = None


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def available_candidates() -> list[Candidate]:
    """Describe optional implementations without guessing their UCD version."""
    candidates: list[Candidate] = []
    regex_version = _package_version("regex")
    candidates.append(Candidate(
        name="regex \\X",
        package_version=regex_version,
        unicode_version=None,
        available=regex_version is not None,
        limitation=("Installed package does not expose a machine-readable Unicode data version; "
                    "verify the exact release's upstream documentation/source before claiming conformance."),
    ))

    pyicu_version = _package_version("PyICU")
    icu_available = False
    icu_version = None
    if pyicu_version is not None:
        try:
            import icu  # type: ignore
            icu_available = True
            icu_version = getattr(icu, "UNICODE_VERSION", None)
        except Exception:
            pass
    candidates.append(Candidate(
        name="PyICU BreakIterator",
        package_version=pyicu_version,
        unicode_version=icu_version,
        available=icu_available,
        limitation=None if icu_available else "PyICU/ICU is not available in this environment.",
    ))
    return candidates


def segment_regex(text: str) -> list[str]:
    import regex  # type: ignore
    return regex.findall(r"\X", text)


def segment_icu(text: str) -> list[str]:
    import icu  # type: ignore
    iterator = icu.BreakIterator.createCharacterInstance(icu.Locale.getRoot())
    unicode_text = icu.UnicodeString(text)
    iterator.setText(unicode_text)
    result: list[str] = []
    start = iterator.first()
    for end in iterator:
        result.append(str(unicode_text[start:end]))
        start = end
    return result


SEGMENTERS: dict[str, Callable[[str], list[str]]] = {
    "regex \\X": segment_regex,
    "PyICU BreakIterator": segment_icu,
}


def parse_grapheme_break_test(path: str | Path) -> Iterable[tuple[int, str, list[str]]]:
    """Yield (line number, source string, expected clusters) from UCD test data."""
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, 1):
            body = raw_line.split("#", 1)[0].strip()
            if not body:
                continue
            markers = body.split()
            expected: list[str] = []
            current = ""
            for marker in markers:
                if marker == "÷":
                    if current:
                        expected.append(current)
                        current = ""
                elif marker == "×":
                    continue
                else:
                    current += chr(int(marker, 16))
            if current:
                expected.append(current)
            yield line_number, "".join(expected), expected


def run_conformance(path: str | Path, candidate: str) -> dict[str, object]:
    segmenter = SEGMENTERS[candidate]
    passed = failed = 0
    failures: list[dict[str, object]] = []
    for line_number, source, expected in parse_grapheme_break_test(path):
        actual = segmenter(source)
        if actual == expected:
            passed += 1
        else:
            failed += 1
            if len(failures) < 20:
                failures.append({"line": line_number, "source_codepoints": [f"U+{ord(c):04X}" for c in source],
                                 "expected": expected, "actual": actual})
    return {"candidate": candidate, "data_file": str(path), "passed": passed,
            "failed": failed, "total": passed + failed, "first_failures": failures}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grapheme-break-test", type=Path,
                        help="Path to the official Unicode 18.0.0 GraphemeBreakTest.txt")
    parser.add_argument("--candidate", choices=tuple(SEGMENTERS), default="regex \\X")
    args = parser.parse_args()
    report: dict[str, object] = {
        "target": {"unicode": TARGET_UNICODE_VERSION, "uax29_revision": TARGET_UAX29_REVISION},
        "candidates": [asdict(item) for item in available_candidates()],
        "selected_candidate": args.candidate,
        "conformance": None,
    }
    if args.grapheme_break_test:
        report["conformance"] = run_conformance(args.grapheme_break_test, args.candidate)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
