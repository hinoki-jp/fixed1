# ECP-MC Linguistic Evaluation — Phase E1 Contract Foundation

## Purpose and boundary

This package defines source-neutral, immutable contracts and standalone validation for reproducible linguistic evaluation. It does **not** implement Grammar, Naturalness, Context, or Meaning rules; benchmark adapters; linguistic judgments; Research Core mapping; storage; UI; or external corpus ingestion.

## Capability and input

- EvaluationSubject accepts stable references to one or more target evidence units, optional ordered context evidence, language, target unit, and canonical scope metadata.
- DimensionEligibility records whether a dimension has sufficient declared components under a named, versioned requirement profile. This is a readiness decision, not a linguistic quality judgment.
- BenchmarkRef pins benchmark identity, version, revision, split, content hash, source locator, rights basis, and provenance.
- MetricMeasurement stores one versioned metric value, sample count, and optional scale, unit, denominator, uncertainty, and comparison group.
- ReproducibilityManifest records adapter/method/preprocessing versions, exact benchmark and evidence inputs, configuration, environment, software commit, dependency-lock hash, optional tokenizer/model identity, random seed, determinism mode, and timezone-aware execution timestamps.
- DimensionEvaluation records completed, partial, or failed measurements. A skipped evaluation is represented by an eligibility record only; it is not represented as a failed or low-quality linguistic result.

All contract records are frozen dataclasses. Tuples are used for collections. Canonical JSON serialization sorts keys, preserves Unicode, uses compact separators, and rejects non-finite numbers. SHA-256 references identify exact content revisions.

## Expected result (standalone pilot)

Example: an utterance target and its dialogue context are referenced by EvaluationSubject; a dimension readiness check returns NOT_ELIGIBLE with missing_components=("dialogue_context",). The system records that decision and does not create a DimensionEvaluation. This behavior is covered by contract validation tests; it is not a linguistic evaluation result.

For an eligible example, validate_evaluation_bundle() checks exact subject, eligibility, benchmark, evidence, method, and manifest references before accepting a measurement bundle. The standalone test suite exercises valid round-trips and rejects changed hashes, incomplete readiness decisions, inconsistent references, and non-reproducible metadata.

## Integration contract

E1 remains standalone and source-neutral: it imports no Research Core models and its public contract/API is unchanged.

E3B adds a separate integration layer at `src/research/ecp_mc/linguistic_integration/`. Pinned JCoLA/JBLiMP/JGLUE adapters create source EvidenceReferences plus E1 BenchmarkRef/EvaluationSubject and E2 DimensionEligibility records. The MRMP bridge reuses existing full-corpus Research Core EvidenceReferences and maps their prior-turn, speaker, explicit-listener, participant, and dialogue-type evidence into E1/E2 Context readiness. The integration layer, not E1, owns these cross-package dependencies.

E3B does not create DimensionEvaluation, MetricMeasurement, LinguisticFinding, or linguistic approval. It verifies source identity and component readiness only. Full benchmark-file acquisition and full-corpus readiness runs remain separate acceptance steps.

Any later evaluator or Research Core mapper must preserve E1 record hashes, source revisions, exact evidence references, metric definitions, and manifest identity, and must pass Research Core graph validation.

## Limitations and status

- No benchmark dataset is downloaded, copied, licensed, or approved by this package.
- No dimension-specific sufficiency requirements or metric semantics are defined in E1.
- A manifest records declared execution inputs and configuration; it does not by itself guarantee bit-for-bit reproducibility for nondeterministic hardware, remote services, or models whose artifacts are not pinned.
- dimension_id is intentionally an opaque identifier here. The four dimension-specific contracts are deferred to the next phase.
- No linguistic judgments are produced. NOT_ELIGIBLE means only that the declared readiness profile was not satisfied; it does not mean the target is incorrect.
