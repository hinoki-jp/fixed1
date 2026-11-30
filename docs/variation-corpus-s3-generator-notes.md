# Phase C2.2 S3 — Deterministic variation generator

**Status:** Correction draft; stacked on S2  
**Generator:** \`scripts/generate_variation_corpus.py\`  
**Source:** \`data/variation_corpus/pilot_v1_1.json\` (S2 data-only fixture)  
**Default output:** \`build/variation_corpus/pilot_v1_1.generated.json\`  
**Scope:** Deterministic materialization of tile-mode representations; no runtime integration.

## Generation model

S2 remains authoritative for the 50 linguistic candidate cases, occurrence-aware token order, particle-host assignments, punctuation, segmentation, context/intent scope, construction state, provisional expectations, and transformation traces.

ATTACHED is the canonical source representation **for tile materialization only**. It does not imply linguistic superiority or correctness over SEPARATE. Both are presentation modes for the same occurrence-aware language structure.

For each logical variation, the generator:
1. Indexes source rows by the explicit pair \`(variation_id, tile_mode)\`; it rejects duplicate or missing mode pairs.
2. Uses the ATTACHED row only as the canonical tile-materialization source.
3. Rewrites mode markers only in schema-defined identifier/reference fields (for example \`occurrence_id\`, \`particle_occurrence_id\`, \`host_occurrence_id\`, punctuation references, and tile IDs). It does not recursively rewrite descriptive strings or transformation-trace prose.
4. Derives SEPARATE tile groups by splitting every occurrence into its own tile in surface order.
5. Compares the generated row with the explicit SEPARATE row selected by \`variation_id\` and mode, not by guessing its ID suffix.
6. Preserves the input row order in the output.

For supplemental TF fixtures, each fixture instance ID must be unique, and each \`(tile_mode, variant)\` pair must be unique. Paired SEPARATE rows are derived from the matching ATTACHED variant. A declared SEPARATE-only fixture is permitted only for the explicitly specified TF-02 and TF-04 exceptions and is retained exactly; no counterpart is synthesized. Declared modes must match the actual fixture rows.

## Identity and relationship preservation

The generator preserves token \`occurrence_id\`, \`particle_occurrence_id\`, \`host_occurrence_id\`, \`host_text\`, punctuation references, sentence-segment references, surface-order references, and all non-identifier content. The ATTACHED source designation is strictly a tile-presentation implementation detail; it does not rank or validate the language represented by either mode.

## Safety guarantees

- No random values, timestamps, network access, external linguistic services, or inferred Japanese forms.
- No accepted answers, evidence IDs, review approvals, negative evidence, quality grades, or player-facing eligibility are created.
- Logical instances must carry empty evidence IDs, \`player_facing_eligible=false\`, \`review_status=needs_review\`, and \`linguistic_review_status=unreviewed\`. Four dimensions remain separate and runtime-safe statuses remain UNVERIFIED or NOT_EVALUATED.
- Supplemental TF rows are structural fixtures and do not currently define evidence/review fields or transformation traces in the S2 schema. If optional safety metadata is present, unsafe values are rejected. If a fixture family supplies a transformation trace, every row in that family must supply a non-empty trace and materialization must preserve it exactly; the current S2 TF fixture families supply no trace field.
- Unresolved, wrong-host, missing, and duplicate particle representations are preserved. No host is inferred, repaired, deduplicated, or synthesized.
- Punctuation and sentence segmentation remain independent from lexical token order.
- Structural validation is not linguistic evaluation.

## Output and commands

A normal run writes a materialized JSON file by default and never overwrites the S2 source:

\`\`\`bash
python scripts/generate_variation_corpus.py
\`\`\`

Default destination: \`build/variation_corpus/pilot_v1_1.generated.json\`.

To choose another destination:

\`\`\`bash
python scripts/generate_variation_corpus.py --output /tmp/variation-pilot-v1.1-generated.json
\`\`\`

To compare the deterministic result with a saved artifact:

\`\`\`bash
python scripts/generate_variation_corpus.py --check path/to/generated-corpus.json
\`\`\`

Validation commands:

\`\`\`bash
python scripts/validate_variation_corpus.py
python -m unittest discover -s tests -p "test_variation_corpus_s2.py"
python -m unittest discover -s tests -p "test_variation_corpus_s3.py"
\`\`\`

## Explicit limitations

This is a deterministic tile-mode materializer over the authored S2 fixture, not a general Japanese tokenizer or unconstrained sentence permutation engine. Candidate surfaces and transformation traces remain authored in S2. Expanding the candidate matrix or adding a linguistic transformation requires a separately reviewed source-case definition; the generator must not improvise it. No linguistic review is performed in S3.

## Not included

- S4 linguistic review or evidence promotion;
- S5 evaluation regression matrix;
- C1/C2 contracts, Scenario Schema, Language Evaluation Engine, Game Session, Sentence Reconstructor, Sentence Engine, UI, or \`app.py\` changes;
- runtime corpus loading or player-facing use.
