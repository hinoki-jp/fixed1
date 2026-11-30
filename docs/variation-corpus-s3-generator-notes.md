# Phase C2.2 S3 — Deterministic variation generator

**Status:** Implementation draft; stacked on S2  
**Generator:** \`scripts/generate_variation_corpus.py\`  
**Source:** \`data/variation_corpus/pilot_v1_1.json\` (S2 data-only fixture)  
**Scope:** Deterministic materialization of tile-mode representations; no runtime integration.

## Generation model

S2 remains the authoritative declarative source for the 50 linguistic candidate cases, their occurrence-aware token order, particle-host assignments, punctuation, segmentation, context/intent scope, construction state, and transformation traces. S3 does not attempt to infer Japanese morphology or tokenize arbitrary Japanese text.

For each of the 50 logical cases:
1. Read the ATTACHED instance as the canonical occurrence-aware representation.
2. Preserve its lexical and particle occurrence sequence, surface order, punctuation, sentence segments, assignments, context/intent, construction state, provisional expectations, and transformation trace.
3. Derive the SEPARATE tile presentation by splitting every occurrence into its own tile in surface order.
4. Rewrite only mode-bearing identifiers and tile-group presentation; compare the generated record against the paired S2 SEPARATE record exactly.
5. Emit instances in the original deterministic S2 order.

For supplemental TF fixtures, the same derivation is applied to paired ATTACHED/SEPARATE variants. TF-02 and TF-04 remain SEPARATE-only because the approved fixture specification defines them that way. The generator does not invent an unrepresentable ATTACHED counterpart.

## Safety guarantees

- The generator is deterministic: no random values, timestamps, network access, or external linguistic services.
- Existing transformation traces are preserved exactly; no new linguistic transformations are inferred.
- It does not create accepted answers, evidence IDs, review approvals, negative evidence, quality grades, or player-facing eligibility.
- All four dimensions remain separate and in canonical order. Existing provisional expectations are retained as fixture metadata only; runtime-safe statuses remain UNVERIFIED or NOT_EVALUATED.
- Unresolved, wrong-host, missing, and duplicate particle representations are preserved. No host is inferred, repaired, deduplicated, or synthesized.
- Punctuation and sentence segmentation remain independent from lexical token order.
- Both tile modes preserve occurrence identity and particle-to-host assignments.
- Structural validation is not linguistic evaluation.

## Commands

From the repository root:

\`\`\`bash
python scripts/generate_variation_corpus.py
python -m unittest discover -s tests -p "test_variation_corpus_s3.py"
python scripts/validate_variation_corpus.py
\`\`\`

To write a materialized copy without overwriting the S2 source:

\`\`\`bash
python scripts/generate_variation_corpus.py --output /tmp/variation-pilot-v1.1-generated.json
\`\`\`

To compare against a saved generated artifact:

\`\`\`bash
python scripts/generate_variation_corpus.py --check path/to/generated-corpus.json
\`\`\`

## Explicit limitations

This is a deterministic tile-mode materializer over the reviewed S2 fixture, not a general Japanese sentence permutation engine. The 50 candidate surfaces and their transformation traces remain authored in S2. Expanding the candidate matrix or adding a new linguistic transformation requires a separately reviewed source-case definition; the generator must not improvise it. No linguistic review is performed in S3.

## Not included

- S4 linguistic review or evidence promotion;
- S5 evaluation regression matrix;
- C1/C2 contracts, Scenario Schema, Language Evaluation Engine, Game Session, Sentence Reconstructor, Sentence Engine, UI, or \`app.py\` changes;
- runtime corpus loading or player-facing use.
