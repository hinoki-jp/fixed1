# ECP-MC-3A-S0 — Unicode EGC Technical Spike Report

**Date:** 2026-12-02  
**Repository:** \`hinoki-jp/fixed1\`  
**Branch:** \`study/japanese-example-corpus-pipeline\`  
**Authorization:** ECP-MC-3A-S0 only  
**Status:** \`PARTIAL — OFFICIAL CONFORMANCE NOT RUN; CANDIDATE VERSION NOT VERIFIED\`

## 1. Executive result

The isolated spike harness and Japanese-focused golden tests have been implemented. The focused test suite passes **10/10** tests in the available execution environment.

This is not an S0 pass. The available \`regex\` package is version \`2026.5.9\`, but its exact Unicode data version could not be established from installed package metadata or local introspection. \`PyICU\` is not installed. The official Unicode 18.0.0 \`GraphemeBreakTest.txt\` was not successfully retrieved into the execution environment, so the full official conformance suite has **not** been run.

No candidate is selected for implementation. The result is a reproducible harness plus an evidence-backed blocker list for the next isolated verification step.

## 2. Scope and files

Only the three S0 allowlisted files are in scope:

- \`research_apps/ecp_mc_spikes/unicode_egc_spike.py\`
- \`tests/research/ecp_mc/test_unicode_egc_spike.py\`
- \`docs/research/ecp-mc-3a-s0-unicode-egc-spike-report.md\`

The harness does not normalize source text, classify punctuation into a future data model, create Character Token instances, or create a runtime/player-facing token bank.

## 3. Normative target

- Unicode version: **18.0.0**
- UAX #29 revision: **49**
- UAX #29 Revision 49 is identified by Unicode as the Unicode 18.0.0 text segmentation annex, dated 2026-09-01.
- Official test data target: \`https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt\`

The Unicode web retrieval path available during this spike rewrote the versioned test-data URL to a \`Public/draft\` URL and exposed only its header, not the complete file. The complete version-pinned data file was therefore not available to the test runner. No substitute or unverified mirror was treated as the official test input.

## 4. Candidate comparison

| Candidate | Observed environment state | Unicode 18.0.0 evidence | S0 assessment |
|---|---|---|---|
| Python \`regex\` using \`\\X\` | Installed, version \`2026.5.9\` | Installed package does not expose a machine-readable Unicode data version; exact version support remains unverified | Useful candidate for further testing; not approved |
| PyICU \`BreakIterator\` | Not installed | No local ICU runtime/version evidence | Candidate unavailable in this environment |
| Python standard-library \`unicodedata\` | Python 3.13.5; UCD \`15.1.0\` | UCD is older than target and this module is not itself an EGC segmenter | Not a conforming segmenter candidate for this target |

The current PyPI project documentation for a later \`regex\` release (\`2026.11.30\`) states Unicode 18.0.0 support. That statement does not establish the Unicode version used by the installed \`2026.5.9\` package and is not treated as evidence that the installed version conforms. A disposable-environment test of a pinned release may be considered within S0, without changing project/global dependencies.

## 5. Local test evidence

### Environment

- Python: \`3.13.5\`
- \`regex\`: \`2026.5.9\`
- Python standard-library \`unicodedata.unidata_version\`: \`15.1.0\`
- PyICU: unavailable

### Exact command

\`\`\`bash
python -m unittest discover -s tests/research/ecp_mc -p 'test_*.py' -v
\`\`\`

### Result

- Total: **10**
- Passed: **10**
- Failed: **0**
- Skipped: **0**

### Covered cases

1. Hiragana, Katakana, Kanji, and small kana code-point boundaries
2. Prolonged sound mark preservation
3. Combining dakuten preservation without normalization
4. Combining handakuten preservation without normalization
5. Half-width kana plus voiced mark preservation
6. Duplicate grapheme values remain duplicate list entries
7. Japanese punctuation boundaries remain visible in the segmentation output
8. Unpaired surrogate preservation as an edge-input check
9. Empty input
10. Parser behavior against a small, authored conformance-format fixture

These are focused golden/structural tests, not a substitute for the official Unicode conformance suite.

## 6. Invariants observed in the harness

- Segmentation output concatenates back to the exact original input for tested cases.
- No NFC/NFD/NFKC/NFKD normalization is applied.
- Duplicate grapheme values remain duplicate output entries; no deduplication occurs.
- Punctuation boundaries are visible in the EGC sequence. A future punctuation-instance model remains outside S0.
- The official test parser reads explicit \`÷\` and \`×\` markers and records source line numbers for failure reporting.
- Candidate Unicode versions are reported as unknown when they cannot be established; the harness does not infer a version from a package release date.

## 7. Acceptance matrix

| S0 acceptance item | Result | Evidence / limitation |
|---|---|---|
| Identify Unicode version for each candidate | **PARTIAL** | Python UCD is 15.1.0; installed \`regex\` version is known but its Unicode data version is not; PyICU unavailable |
| Establish UAX #29 Revision 49 / Unicode 18 target | **PASS** | Official Unicode UAX #29 Revision 49 reference |
| Run official Unicode 18.0.0 GraphemeBreakTest | **NOT RUN** | Versioned data retrieval did not provide the complete file to the test runner |
| Japanese golden coverage | **PASS — focused set** | 10 local tests; coverage listed above |
| No silent source normalization | **PASS — tested cases** | Combining and half-width input exact round-trip checks |
| Punctuation boundaries preserved | **PASS — focused structural check** | \`猫、犬。\` remains four visible EGCs; punctuation data model not implemented |
| Record counts, versions, commands | **PASS — local evidence** | Sections 5 and 8 |
| No global dependency changes | **PASS** | No project dependency file changed; no package installed |
| No runtime/player-facing token bank | **PASS** | No runtime or player-facing code created |
| Candidate recommendation with trade-offs | **PARTIAL** | \`regex \\X\` is a testable candidate but cannot be selected before version-pinned official conformance |

## 8. Reproducibility and references

Normative and candidate references consulted:

- UAX #29 Revision 49: \`https://www.unicode.org/reports/tr29/tr29-49.html\`
- Unicode 18.0.0 release information: \`https://www.unicode.org/versions/Unicode18.0.0/\`
- Official test-data URL: \`https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt\`
- \`regex\` project documentation: \`https://pypi.org/project/regex/2026.11.30/\`
- Python 3.13 \`unicodedata\` documentation: \`https://docs.python.org/3.13/library/unicodedata.html\`

No checksum is reported because the exact versioned official test-data bytes were not obtained. No external corpus was acquired or imported.

## 9. Risks and next verification steps within S0

1. Obtain the exact Unicode 18.0.0 \`GraphemeBreakTest.txt\` bytes from the version-pinned official endpoint in a controlled environment; record SHA-256 and file header before running it.
2. Test a version-pinned \`regex\` release whose upstream documentation explicitly states Unicode 18.0.0 support in an isolated temporary environment; do not modify repository/global dependency files.
3. If available without broad environment changes, compare an ICU/PyICU build whose ICU and Unicode versions can be reported explicitly.
4. Run the full official suite for each candidate and record total/pass/fail/skipped plus first failing source lines.
5. Select no implementation until the Unicode version and official conformance evidence are established.

## 10. Scope and change-control statement

- No \`requirements.txt\` or global dependency changes.
- No protected game, Sentence Engine, Dictionary Engine, CTF, Player Data, or application entry-point changes.
- No \`jitendex.db\`, CT-5, external corpus, persistence, runtime token bank, merge, or deploy.
- No files outside the three S0 allowlisted paths are intended to be created or modified.

**Final S0 status: PARTIAL — HARNESS AND JAPANESE GOLDEN TESTS COMPLETE; OFFICIAL UNICODE 18.0.0 CONFORMANCE AND CANDIDATE VERSION VERIFICATION REMAIN OPEN.**
