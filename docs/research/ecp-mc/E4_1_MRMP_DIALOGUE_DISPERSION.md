# E4.1 MRMP Dialogue-level Dispersion Adapter

**Status:** Adapter and focused tests implemented; no Naturalness quality judgment or aggregate score is produced.

## Purpose

E4.1 adds a source-specific adapter from pinned MRMP dialogue records to the E4.0 DispersionEvidence channel. It measures how an externally matched target expression is distributed across dialogues in one declared MRMP stratum.

It does not perform Japanese tokenization, lexical matching, or grammatical/naturalness evaluation. The caller supplies counts produced by a separately identified matcher and evidence references for the target expression and matcher process.

## Frame and strata

- FIRST_TIME covers only pinned files under A_first_time.
- FAMILY covers only pinned files under B_family.
- The two strata are never combined into one result.
- The adapter requires every pinned dialogue file in the selected stratum, with verified raw-artifact provenance and exact Git blob identities.
- The count mapping must contain exactly one non-negative integer for every dialogue in that stratum. A zero is required for a dialogue in which the matcher found no occurrence.
- A partial corpus, incomplete count mapping, extra dialogue IDs, or cross-stratum records are rejected.

The adapter derives its frame from MRMP_PINNED_DIALOGUE_BLOBS; it does not infer frame size from the number of records passed by the caller. Current corpus documentation reports 477 First-time and 483 Family dialogues, but the implementation derives these counts from the pinned manifest at runtime.

## Input contract

build_mrmp_dialogue_dispersion requires:
1. verified MRMPDialogueRecord values from the pinned raw artifacts;
2. one stratum (FIRST_TIME or FAMILY);
3. match_counts_by_dialogue, with complete per-dialogue counts, including zeros;
4. target_expression_ref, identifying the expression evidence without storing the expression text;
5. matcher_process_ref and matcher_method, identifying the exact matching procedure/version;
6. a caller-held secret fingerprint_key of at least 32 bytes.

The adapter does not accept or store query text, utterance text, KWIC, titles, participant identifiers, or individual utterance locators.

## Privacy and pseudonymous unit IDs

Dialogue IDs are predictable source identifiers. Plain SHA-256 would not be an adequate privacy measure because the ID space is enumerable. E4.1 therefore uses HMAC-SHA256 with a secret key supplied at runtime and domain-separated by adapter version, corpus, and stratum.

- The key must be generated and held outside the repository (for example, in a local secret manager or CI secret).
- Never commit the key, write it into logs, or include it in an artifact.
- The resulting 64-character fingerprints are stable only for the same key and scope.
- Losing or rotating the key changes the fingerprints; preserve the key securely if longitudinal comparison is required.
- HMAC fingerprints are pseudonymous, not a guarantee of anonymity. Access to keys and outputs must remain controlled.

The aggregate observation reference hashes the frame manifest digest, matcher metadata, evidence references, and fingerprint/count pairs. It contains no raw dialogue ID or source text.

## Output and interpretation

The adapter returns MRMPDialogueDispersionResult, including:
- the selected stratum and pinned source revision;
- matcher method;
- dialogue count, dialogues with hits, and total hits;
- E4 DispersionEvidence;
- the profile's separate rights status.

E4 DispersionEvidence continues to expose:
- dialogue coverage rate;
- normalized Shannon entropy;
- per-dialogue hit counts aligned with opaque HMAC fingerprints.

Coverage and entropy remain separate descriptive measures. Neither is a Naturalness score. A high coverage rate means the observed expression was found in more dialogues within this specific corpus stratum; it does not establish broad Japanese usage or appropriateness. Entropy describes the balance of hits across dialogues with hits; it is not a quality measure.

If the selected stratum has zero hits, dispersion is undefined and the adapter rejects the request. Record the zero-hit observation through a separate frequency/absence observation with its denominator and query method; do not fabricate a zero dispersion score.

## Rights boundary

MRMP rights metadata remains REVIEW_REQUIRED for downstream redistribution/adaptation until the previously documented CC BY-SA / CC BY-ND distribution metadata discrepancy is clarified. E4.1 carries the profile rights status separately from the dispersion measurements. Internal research may continue under the existing scope; this adapter does not grant redistribution or commercial-use permission.

## E4 boundary

E4.1 does not modify E1/E2 contracts, create DimensionEvaluation, MetricMeasurement, Gold Evidence, Human Review approval, or production/game data. It does not create an overall Naturalness score/status. Results can be attached to the existing E4.0 report as its independent dispersion channel after the caller has supplied source-backed matcher evidence.
