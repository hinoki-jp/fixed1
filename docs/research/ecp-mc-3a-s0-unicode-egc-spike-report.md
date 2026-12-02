# ECP-MC-3A-S0 — Unicode EGC Technical Spike Report

**Date:** 2026-12-02  
**Repository:** `hinoki-jp/fixed1`  
**Branch:** `study/japanese-example-corpus-pipeline`  
**Authorization:** ECP-MC-3A-S0 only  
**Decision status:** `CLOSED_WITH_NO_GO — NOT ACCEPTED FOR ECP-MC-3A`

## 1. Executive decision

S0 is closed as a bounded technical investigation, but **it has not passed its acceptance gate**. No EGC implementation is approved or selected for Composition Core.

The evidence establishes:
- The normative target is Unicode 18.0.0 / UAX #29 Revision 49.
- The official Unicode 18.0.0 GraphemeBreakTest has 853 test cases.
- The available local Python environment (`regex 2026.5.9`, Python 3.13.5) passes the 10 focused Japanese/parser checks but fails the 10 known Unicode 18.0.0 GB9c conformance cases.
- The available JavaScript `Intl.Segmenter` diagnostic also fails those same 10 cases (843/853 pass). Its underlying ICU/Unicode version is not exposed in this runtime, so this result is diagnostic only and is not attributed to a Python candidate.
- `regex 2026.11.30` is a promising Python candidate: its PyPI documentation states Unicode 18.0.0 support; upstream records the GB9c `\\X` regression as fixed in 2026.11.15; and the 2026.11.30 upstream CI run completed successfully on Linux, macOS, and Windows. However, this spike did not execute the complete official 853-case file against that exact Python package version. Upstream's standard CI command runs `regex.tests.test_regex`, not the official Unicode conformance file.
- PyICU was not installed in the available environment.

**Decision:** do not proceed to ECP-MC-3A on the basis of this S0. A later, separately authorized verification task must run the full version-pinned Unicode 18.0.0 test file against `regex==2026.11.30` (or a later explicitly reviewed release) and record the complete result before any implementation selection.

## 2. Scope and files

Only the three S0 allowlisted files are present in the target branch:
- `research_apps/ecp_mc_spikes/unicode_egc_spike.py`
- `tests/research/ecp_mc/test_unicode_egc_spike.py`
- `docs/research/ecp-mc-3a-s0-unicode-egc-spike-report.md`

The harness does not normalize source text, classify punctuation into a future data model, create Character Token instances, or create a runtime/player-facing token bank.

No official test-data file was added to the repository.

## 3. Normative target and official test-data provenance

- Unicode version: **18.0.0**
- UAX #29 revision: **49**
- UAX #29 Revision 49 is the Unicode 18.0.0 text segmentation annex, dated 2026-09-01.
- Official test-data URL: `https://www.unicode.org/Public/18.0.0/ucd/auxiliary/GraphemeBreakTest.txt`
- The Unicode 18.0.0 components page lists `GraphemeBreakTest.txt` under Auxiliary Data for UAX #14 and UAX #29.
- The pinned Unicode Consortium GitHub mirror copy was retrieved from:
  `https://github.com/unicode-org/unicodetools/blob/013a5971c6dd7b2129a4048a58a0db38d289f2dd/unicodetools/data/ucd/18.0.0/auxiliary/GraphemeBreakTest.txt`
- Retrieved Git blob SHA: `75196cefa5ad20776d7737fc9f3a37c53c87c231`
- File header: `GraphemeBreakTest-18.0.0.txt`; declared line count: **853**; retrieved text length: **130,964 characters**.

The direct Unicode versioned endpoint was not retrievable through the available download path in this environment. The pinned Unicode Consortium repository copy was therefore used for inspection and diagnostic execution; no draft or unversioned latest file was substituted. The file was not added to this project's repository.

Normative references:
- UAX #29 Revision 49: `https://www.unicode.org/reports/tr29/tr29-49.html`
- Unicode 18.0.0 components: `https://www.unicode.org/versions/Unicode18.0.0/`
- Official GraphemeBreakTest directory listing: `https://ftp.unicode.org/Public/18.0.0/ucd/auxiliary/`

## 4. Candidate comparison

| Candidate | Evidence | Result |
|---|---|---|
| Python `regex 2026.5.9` | Installed locally; package version observed; local conformance probes against all 10 known changed-GB9c cases fail | **REJECT for Unicode 18.0.0** |
| Python `regex 2026.11.30` | PyPI states Unicode 18.0.0 support; upstream says the `\\X` GB9c regression was fixed in 2026.11.15; upstream added a GB9c regression test; release CI succeeded on Linux/macOS/Windows | **PROMISING, NOT CONFORMANCE-ACCEPTED** |
| PyICU / ICU BreakIterator | PyICU not installed; no local ICU/Unicode runtime version or full conformance result | **NOT EVALUATED** |
| Python standard-library `unicodedata` | Python 3.13.5 reports UCD 15.1.0; this module is not an EGC segmenter | **NOT A CANDIDATE** |
| JavaScript `Intl.Segmenter` diagnostic | Full 853-case run in the available V8 runtime; runtime ICU/Unicode version not exposed | **DIAGNOSTIC ONLY; 10 FAILURES** |

### 4.1 Critical upstream regression history for Python regex

The Unicode 18.0.0 GB9c rule changed to:

`InCB=Linker InCB=Extend* × InCB=Consonant`

Upstream issue #626 reported that `regex 2026.9.29` failed 10 of the 853 official cases, all under rule GB9c. Issue #636 then documented a regression in `regex 2026.11.7`–`2026.11.9` where `\\X` failed to apply GB9c. The maintainer explicitly confirmed that issue #636 was fixed in `regex 2026.11.15`.

The `regex 2026.11.30` source includes a regression assertion for an Indic conjunct in `regex/tests/test_regex.py`. Its tagged GitHub Actions run (run ID `46403574860`) completed successfully; the three standard test jobs (Ubuntu, macOS, Windows) all succeeded. The workflow command is `python -m unittest -v regex.tests.test_regex`; it does **not** establish that the complete official Unicode 18.0.0 GraphemeBreakTest was run.

Upstream references:
- Issue #626: `https://github.com/mrabarnett/mrab-regex/issues/626`
- Issue #636: `https://github.com/mrabarnett/mrab-regex/issues/636`
- Changelog at tag 2026.11.30: `https://github.com/mrabarnett/mrab-regex/blob/2026.11.30/changelog.txt`
- Test source at tag 2026.11.30: `https://github.com/mrabarnett/mrab-regex/blob/2026.11.30/regex/tests/test_regex.py`
- Successful upstream workflow: `https://github.com/mrabarnett/mrab-regex/actions/runs/46403574860`
- PyPI release documentation: `https://pypi.org/project/regex/2026.11.30/`

## 5. Local focused tests and conformance diagnostics

### 5.1 Local environment

- Python: `3.13.5`
- Installed `regex`: `2026.5.9`
- Python `unicodedata.unidata_version`: `15.1.0`
- PyICU: unavailable

### 5.2 Japanese golden/parser checks

The 10 focused checks were executed against the installed local `regex 2026.5.9` implementation:

- Total: **10**
- Passed: **10**
- Failed: **0**

Coverage:
1. Hiragana, Katakana, Kanji, and small kana boundaries
2. Prolonged sound mark preservation
3. Combining dakuten preservation without normalization
4. Combining handakuten preservation without normalization
5. Half-width kana plus voiced mark preservation
6. Duplicate grapheme values remain duplicate entries
7. Japanese punctuation boundaries remain visible
8. Unpaired surrogate round-trip preservation
9. Empty input
10. Conformance-format parser behavior using an authored mini fixture

These checks establish the limited Japanese golden behavior only. They do not establish Unicode 18.0.0 conformance.

### 5.3 Known Unicode 18.0.0 GB9c cases

The official issue #626 identifies these 10 failing official test lines: **179, 180, 659, 660, 859, 860, 871, 875, 876, 879**.

A local Python probe using `regex 2026.5.9` against the 10 corresponding GB9c sequences produced:
- Passed: **0**
- Failed: **10**

This confirms that the locally installed package is not suitable for the Unicode 18.0.0 target.

### 5.4 Full official-data diagnostic using JavaScript Intl.Segmenter

The pinned Unicode Consortium mirror file was parsed and compared against the available JavaScript `Intl.Segmenter`:
- Total official cases: **853**
- Passed: **843**
- Failed: **10**
- Failed cases: the same 10 GB9c lines listed above

This is not a Python candidate test. The runtime did not expose its ICU/Unicode version, so no Unicode-version claim is made for this JavaScript implementation. The diagnostic demonstrates why an actual version-pinned candidate run is essential.

## 6. Acceptance matrix — final S0 decision

| S0 acceptance item | Final result | Evidence / limitation |
|---|---|---|
| Identify Unicode version for each candidate | **PARTIAL** | Local regex 2026.5.9 known; regex 2026.11.30 documented as Unicode 18.0.0; ICU unavailable |
| Establish UAX #29 Revision 49 / Unicode 18.0.0 target | **PASS** | Unicode normative publication |
| Obtain and identify official Unicode 18.0.0 GraphemeBreakTest | **PASS WITH PROVENANCE NOTE** | Pinned Unicode Consortium mirror; blob SHA and header recorded; direct official download route unavailable |
| Run full official suite on selected Python candidate | **NOT RUN** | No isolated install/run of regex 2026.11.30 available in this environment |
| Japanese golden coverage | **PASS — FOCUSED ONLY** | 10/10 local checks |
| No silent source normalization | **PASS — TESTED CASES** | Combining and half-width cases preserve exact input |
| Punctuation boundaries preserved | **PASS — FOCUSED STRUCTURAL CHECK** | Japanese punctuation boundaries visible; punctuation model remains out of scope |
| Record counts, versions, commands/evidence | **PASS WITH LIMITATION** | Local versions and counts recorded; no full Python-candidate conformance command/result |
| No global dependency changes | **PASS** | No project dependency file changed or package installed |
| No runtime/player-facing token bank | **PASS** | None created |
| Candidate recommendation with trade-offs | **PASS — PROVISIONAL ONLY** | regex 2026.11.30 is the next candidate to verify, not an accepted implementation |

### Final decision

**S0 is CLOSED WITH NO-GO for ECP-MC-3A.**

This is a decision closure, not a successful conformance acceptance. The evidence is sufficient to reject the locally installed `regex 2026.5.9` and to identify `regex 2026.11.30` as the best next candidate to verify. It is not sufficient to claim that any Python candidate has passed the complete official Unicode 18.0.0 suite.

No implementation library is selected. No ECP-MC-3A work is authorized by this result.

## 7. Conditions for any future re-opening of S0

A future, separately authorized verification must:
1. Create a disposable Python environment; do not change project/global dependencies.
2. Install an exact pinned package version, initially `regex==2026.11.30`.
3. Verify the installed version at runtime.
4. Supply the exact Unicode 18.0.0 `GraphemeBreakTest.txt` from the version-pinned source above.
5. Run all 853 cases with the S0 harness and record exact command, environment, total/pass/fail/skipped, first failing lines, and SHA-256 of the actual test-data bytes.
6. Require **853/853 pass** before accepting the candidate. Any failure blocks selection.
7. Optionally compare an explicitly versioned ICU/PyICU candidate using the same test file.
8. Return the evidence to the Project Owner for a separate decision before ECP-MC-3A.

## 8. Scope and change-control statement

- No `requirements.txt` or global dependency changes.
- No protected game, Sentence Engine, Dictionary Engine, CTF, Player Data, or application entry-point changes.
- No `jitendex.db`, CT-5, external corpus, persistence, runtime token bank, merge, or deploy.
- No files outside the three S0 allowlisted paths were created or modified.

**Terminal status: CLOSED_WITH_NO_GO — S0 INVESTIGATION CLOSED; UNICODE 18.0.0 PYTHON CONFORMANCE NOT ACCEPTED; ECP-MC-3A MUST NOT START.**



## 9. Post-closure harness hardening — 2026-12-02

After the S0 decision was closed, the Project Owner requested proactive document and technical consistency work. The existing S0 research harness and its focused tests were hardened within the original three-file S0 research area. This maintenance does **not** reopen S0, change its NO-GO decision, or establish Unicode conformance.

### 9.1 Harness changes

The harness now:
- validates the exact `GraphemeBreakTest-18.0.0.txt` header before a full run;
- validates the expected **853** parsed cases before segmentation begins;
- records SHA-256 and byte count for the exact test-data bytes;
- includes explicit `passed`, `failed`, `skipped` and `total` fields;
- returns a non-zero process exit code when conformance failures occur;
- keeps candidate Unicode-version claims conservative when runtime/package metadata cannot establish them.

The test suite now contains **13 focused tests**, including checks that incorrect test-data headers and case counts fail closed.

### 9.2 Focused test result

The updated focused test suite was executed in the available Python 3.13.5 environment with `regex 2026.5.9`:

- Total: **13**
- Passed: **13**
- Failed: **0**
- Skipped: **0**

This result verifies the research harness and its metadata guards only. It is not a full GraphemeBreakTest run and does not rehabilitate `regex 2026.5.9`, which remains rejected for Unicode 18.0.0 due to the 10 known GB9c failures.

### 9.3 Next verification gate

The next candidate task is documented in [ECP-MC-3A-S0V1 — Unicode 18.0.0 Full-Conformance Verification Plan](ecp-mc-3a-s0-follow-up-verification-plan-2026-12-02.md).

S0V1 must run the exact pinned `regex==2026.11.30` package against the exact pinned Unicode 18.0.0 test data and require **853/853 pass, 0 fail, 0 skipped**. The package was not installed and this full run has not yet occurred.

**Current decision remains unchanged: `CLOSED_WITH_NO_GO`; no library selected; ECP-MC-3A MUST NOT START.**
