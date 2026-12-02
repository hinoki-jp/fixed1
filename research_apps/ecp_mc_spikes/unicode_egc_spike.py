"""Isolated Unicode EGC technical spike for ECP-MC-3A-S0.

Research-only harness. It does not normalize input, classify punctuation,
create Character Token instances, or provide a runtime/player-facing token bank.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable

TARGET_UNICODE_VERSION = "18.0.0"
TARGET_UAX29_REVISION = "49"
EXPECTED_GRAPHEME_BREAK_CASES = 853
EXPECTED_TEST_DATA_HEADER = f"GraphemeBreakTest-{TARGET_UNICODE_VERSION}.txt"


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
        name=r"regex \\X",
        package_version=regex_version,
        unicode_version=None,
        available=regex_version is not None,
        limitation=(
            "Installed package does not expose a machine-readable Unicode data version; "
            "verify the exact release's upstream documentation/source and run the pinned "
            "official conformance suite before claiming conformance."
        ),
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
    return regex.findall(r"\\X", text)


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
    r"regex \\X": segment_regex,
    "PyICU BreakIterator": segment_icu,
}


def parse_grapheme_break_test(path: str | Path) -> Iterable[tuple[int, str, list[str]]]:
    """Yield (line number, source string, expected clusters) from UCD test data."""
    with Path(path).open("r", encoding="utf-8", newline="") as stream:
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
            if expected:
                yield line_number, "".join(expected), expected


def inspect_test_data(path: str | Path) -> dict[str, object]:
    """Return byte-level provenance and parsed case count for a pinned UCD file."""
    data = Path(path).read_bytes()
    decoded = data.decode("utf-8")
    header = next(
        (line.lstrip("# ").strip() for line in decoded.splitlines()
         if "GraphemeBreakTest-" in line),
        None,
    )
    case_count = sum(1 for _ in parse_grapheme_break_test(path))
    return {
        "header": header,
        "case_count": case_count,
        "sha256": hashlib.sha256(data).hexdigest(),
        "byte_count": len(data),
    }


def validate_test_data(
    path: str | Path,
    expected_unicode_version: str = TARGET_UNICODE_VERSION,
    expected_case_count: int = EXPECTED_GRAPHEME_BREAK_CASES,
) -> dict[str, object]:
    """Fail closed when supplied test data is not the expected pinned corpus."""
    metadata = inspect_test_data(path)
    expected_header = f"GraphemeBreakTest-{expected_unicode_version}.txt"
    if metadata["header"] != expected_header:
        raise ValueError(
            f"Unexpected GraphemeBreakTest header: {metadata['header']!r}; "
            f"expected {expected_header!r}"
        )
    if metadata["case_count"] != expected_case_count:
        raise ValueError(
            f"Unexpected GraphemeBreakTest case count: {metadata['case_count']}; "
            f"expected {expected_case_count}"
        )
    return metadata


def run_conformance(
    path: str | Path,
    candidate: str,
    expected_unicode_version: str = TARGET_UNICODE_VERSION,
    expected_case_count: int = EXPECTED_GRAPHEME_BREAK_CASES,
) -> dict[str, object]:
    """Run only after validating the test-data version and expected case count."""
    metadata = validate_test_data(path, expected_unicode_version, expected_case_count)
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
                failures.append({
                    "line": line_number,
                    "source_codepoints": [f"U+{ord(c):04X}" for c in source],
                    "expected": expected,
                    "actual": actual,
                })
    return {
        "candidate": candidate,
        "data_file": str(path),
        "data_metadata": metadata,
        "passed": passed,
        "failed": failed,
        "skipped": 0,
        "total": passed + failed,
        "first_failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--grapheme-break-test", type=Path,
        help="Path to the official Unicode 18.0.0 GraphemeBreakTest.txt",
    )
    parser.add_argument("--candidate", choices=tuple(SEGMENTERS), default=r"regex \\X")
    parser.add_argument("--expected-unicode-version", default=TARGET_UNICODE_VERSION)
    parser.add_argument("--expected-case-count", type=int, default=EXPECTED_GRAPHEME_BREAK_CASES)
    args = parser.parse_args()
    report: dict[str, object] = {
        "target": {
            "unicode": TARGET_UNICODE_VERSION,
            "uax29_revision": TARGET_UAX29_REVISION,
        },
        "candidates": [asdict(item) for item in available_candidates()],
        "selected_candidate": args.candidate,
        "conformance": None,
    }
    if args.grapheme_break_test:
        report["conformance"] = run_conformance(
            args.grapheme_break_test,
            args.candidate,
            args.expected_unicode_version,
            args.expected_case_count,
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    result = report.get("conformance")
    if isinstance(result, dict) and result.get("failed", 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
