# E4.1 — Formal MRMP dialogue dispersion result: 自慢

**Status:** Completed from the E4.1.1 full-corpus matching result. This is a research artifact only; no production code, E1/E2 contract, or Game/UI code is changed.

## Evidence chain

The completed E4.1.1 matcher result was independently rechecked against the uploaded pinned MRMP source archive:
- Pinned revision: `e6e39cb896df88781c7a2e0451226a527c5f1e2e`
- 960 dialogue JSON files; all Git blob SHA-1 values recomputed.
- 100,680 utterances scanned.
- Exact-surface matcher: `MRMP_EXACT_SURFACE_SUBSTRING@1.0.0`.
- Recomputed dialogue-level counts and E4.1.1 HMAC fingerprints matched the original audit count maps exactly.
- The existing `build_mrmp_dispersion_from_match_result` bridge connects the complete matcher count map and target/matcher EvidenceRefs to the existing E4.1 `build_mrmp_dialogue_dispersion` adapter.

## Separate E4.1 observations

| Stratum | Complete frame | Occurrences | Dialogues with hits | Zero-hit dialogues | Coverage | Normalized entropy |
|---|---:|---:|---:|---:|---:|---:|
| First-time | 477 | 2 | 2 | 475 | 0.4193% | 1.0000 |
| Family | 483 | 8 | 5 | 478 | 1.0352% | 0.9690 |

First-time and Family are intentionally retained as two independent observations. They are not merged into one dispersion frame.

## Evidence references

- Target: `MRMP:TARGET:863c6a494c18b6aa93c5`
- Matcher process: `MRMP:MATCHER:MRMP_EXACT_SURFACE_SUBSTRING:1.0.0`
- First-time dispersion: `MRMP:DISPERSION:FIRST_TIME:f729e274f181ffdd9c43`
- Family dispersion: `MRMP:DISPERSION:FAMILY:fbda02837454d62205f9`

The serialized full evidence objects, including all 960 per-dialogue HMAC fingerprints and hit counts across both strata, are supplied in the companion evidence bundle. The repository index records the observation IDs and SHA-256 digests. The HMAC key is not included in the repository or evidence bundle.

## Contract and interpretation boundaries

Each serialized object follows the existing E4.1 `DispersionEvidence` fields: profile ID, observation references, unit type `dialogue`, unique HMAC unit fingerprints, aligned per-unit hit counts, and complete-frame description. Zero-hit dialogues remain in the frame.

Normalized entropy describes evenness among dialogue units with hits only. Neither coverage nor entropy is a Naturalness score. The evidence does not establish Grammar, Naturalness, Context, Meaning, grammaticality, register fit, or general Japanese usage.

**Rights:** `REVIEW_REQUIRED`. Internal research only pending clarification of the previously identified MRMP license metadata discrepancy. This result does not authorize redistribution or commercial use.
