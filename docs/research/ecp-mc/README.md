# ECP-MC Research Documentation

This directory records research decisions for the isolated ECP-MC (Example Corpus Pipeline / Multi-Sentence Composition) workstream.

## Current documents
- Source Registry (source-registry.md): candidate Japanese-language sources, usefulness, access model, provenance requirements, and current disposition.
- License and Data-Handling Policy (license-policy.md): conservative handling rules for source text, translations, metadata, derived examples, and redistribution.
- Tatoeba Pilot Data Map (tatoeba-pilot-data-map.md): official export files, field mapping, provenance staging, and a research-only import sequence.
- Tatoeba-to-ECP-MC Model Fit Review (tatoeba-to-model-fit-review.md): compatibility analysis against the current Pattern, TurnBlueprint, ContextItem, DialogueThread, ReusableKnowledgeCandidate, and CharacterTokenInstance models.

## Linguistic evaluation E3B

- Pinned benchmark integration and E1/E2 readiness: E3B_BENCHMARK_INTEGRATION.md.
- Naturalness reference populations, implemented profile registry, BCCWJ aggregate-query adapter, and CEJC access constraints: E3B_NATURALNESS_REFERENCE_RESEARCH.md.
- E3B adapters are research-only and do not create linguistic scores or Human Review approvals.

## Scope
ECP-MC research is separate from the production Japanese sentence-building game. The research may inform future capabilities: free sentence construction, multiple candidate constructions with provenance, sentence-to-context and sentence-to-player-intent relationships, multi-turn dialogue, reviewable evidence for Grammar/Naturalness/Context/Meaning, and source-preserving tokenization.

No corpus is imported into production by these documents. Public search or download does not automatically permit redistribution.

## Current decision
Proceed with source evaluation and provenance design. Tatoeba text is the first practical candidate for a controlled pilot because its stated text license and attribution guidance are explicit. JESC is research-only pending exact license and upstream-rights verification. BCCWJ and CSJ are reference/validation resources through permitted access methods, not bulk-import sources under the current evidence.

Last reviewed: 2026-12-04.
