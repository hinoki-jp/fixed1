# E4 Naturalness Evidence Decomposition

**Status:** E4.0 evidence contract and assembly layer implemented; no Naturalness quality judgment or aggregate score is produced.

## Purpose

E4 separates four independent evidence channels:

1. **Frequency** — observed query hits relative to an explicitly declared denominator, unit, corpus edition, genre, period, and query method.
2. **Dispersion** — distribution of observed hits across hashed documents, dialogues, or speakers within a declared sampling frame. It reports unit coverage and normalized Shannon entropy separately.
3. **Register/medium compatibility** — checks whether the target's declared register and genre/medium match the selected reference profile. A match only means the profile is suitable for comparison; it does not mean the sentence is natural.
4. **Norming** — aggregate human ratings with rater population, number of raters/items/ratings, scale, histogram, psychometric review state, limitations, and rights status.

No channel is converted into another channel. No weighted average, total score, single rank, or collapsed quality label exists in E4. Missing channels remain missing; they are not assigned zero.

## Contract

Implementation: `src/research/ecp_mc/linguistic_integration/naturalness_evidence.py`.

- `FrequencyEvidence`: count, denominator, denominator unit, query method, edition and strata; exposes rate and rate-per-million as descriptive normalizations only.
- `DispersionEvidence`: counts by hashed unit identifiers, with complete frame declaration; exposes coverage ratio and normalized entropy as distinct descriptive statistics.
- `RegisterFitEvidence`: `MATCH`, `PARTIAL_MATCH`, `MISMATCH`, or `UNVERIFIED`.
- `NormingEvidence`: aggregate rating histogram and population/scale/psychometric metadata; no individual rater records.
- `NaturalnessEvidenceReport`: groups the four optional channels and reports which are present/missing. It has no overall score/status field.

The BCCWJ query adapter projects only the aggregate query observation into FrequencyEvidence. Query text, KWIC and corpus excerpts remain excluded.

## Interpretation guardrails

- A high frequency is not proof of naturalness.
- A zero-hit observation is not automatically evidence of ungrammaticality or unnaturalness.
- Corpus absence can reflect sampling, genre, period, query form, or sparse coverage.
- High dispersion indicates broader distribution within the declared frame, not universal acceptability.
- Low dispersion may indicate concentration in a specific source stratum; it must be reported, not silently penalized.
- Register-fit is a profile-selection check, not a linguistic quality judgment.
- Norming ratings are only interpretable with population, scale, item coverage, uncertainty and psychometric review. A published norming study cannot be generalized beyond its task/population without justification.
- Rights status is retained as a separate constraint; a measurement does not grant permission to redistribute or commercialize source data.
- Context remains an independent E2 dimension and is not absorbed into Naturalness.

## Source-specific constraints

### MRMP

The registered chat profile can host dispersion over hashed dialogue IDs once the corpus adapter emits counts for the complete declared stratum. It must keep First-time and Family strata separate. The full-corpus audit counts do not by themselves provide lexical frequency or dispersion for a target expression; do not infer those metrics from corpus size.

### BCCWJ

Frequency can be recorded from permitted aggregate query observations. Dispersion is not calculated unless the permitted interface provides a defensible distribution over documents/sampling units and a matching denominator/frame. Never infer dispersion from aggregate hit count alone. Keep BCCWJ1 and BCCWJ2 separate and match genre and period.

### CEJC

Current Chūnagon profile is morphological-query-only and cannot be used by the E4 full-text frequency/dispersion adapters. A separately licensed corpus edition and a new rights-scoped adapter are prerequisites for sentence-level analysis.

### Norming

The collocational norming re-analysis is narrow and has known psychometric limitations; raw OSF reuse rights remain unverified. E4 does not import its raw ratings. Published aggregate findings may be cited as supplementary research, not as per-target ratings. A future norming adapter must have a verified data license and explicit rating-population/item mapping.

## Example report shape (illustrative; no quality conclusion)

```json
{
  "profile_id": "NAT-WRITTEN-BCCWJ1",
  "frequency": {
    "hit_count": 12,
    "denominator": 1000000,
    "denominator_unit": "tokens",
    "rate_per_million": 12.0
  },
  "dispersion": null,
  "register_fit": {
    "state": "MATCH",
    "target_register": "published written Japanese"
  },
  "norming": null,
  "missing_channels": ["dispersion", "norming"]
}
```

This report does not say the target is natural or unnatural. It says which kinds of evidence are currently present and which remain absent.

## E4 boundary

E4.0 is an evidence decomposition and report assembly layer. It does not create E1 `DimensionEvaluation`, `MetricMeasurement`, a Naturalness grade, Gold Evidence, Human Review approval, or production/game data. E1/E2 contracts remain unchanged. E4 evaluation decisions and human adjudication are deferred until evidence coverage, reference-population matching, and rights are independently established.
