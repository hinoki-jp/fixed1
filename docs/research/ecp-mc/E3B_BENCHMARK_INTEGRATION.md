# E3B — Pinned Benchmark Integration and E1/E2 Readiness

**Status:** IMPLEMENTED AS AN ADAPTER FOUNDATION; RAW BENCHMARK ACQUISITION AND FULL DATA RUNS REMAIN PENDING  
**Branch:** study/japanese-example-corpus-pipeline  
**Scope:** JCoLA, JBLiMP, JGLUE JSTS/JNLI, and the existing MRMP full-corpus evidence path  
**Boundary:** Research-only. No production/game/UI integration.

## 1. E3B objective

E3B connects previously researched benchmark sources to the existing E1 Common Contract, E2 Four Dimension Contracts, and Linguistic Research EvidenceReference model.

E3B performs source-pinned ingestion and readiness mapping only. It does not implement linguistic scoring, create Gold Evidence, or claim that a source annotation has been reviewed by this project.

The adapter layer is placed in src/research/ecp_mc/linguistic_integration/ so that:
- E1 remains source-neutral and does not import Research Core.
- E2 remains a readiness gate, not a linguistic evaluator.
- Existing Research Core and MRMP APIs are reused without modification.
- Cross-engine mapping is isolated in an integration layer.

## 2. Immutable source pins

All benchmark imports verify both the source commit and the Git blob SHA-1 of the exact data file. The adapter then calculates SHA-256 for the file and each evidence excerpt.

### JCoLA — Grammar

Repository: https://github.com/osekilab/JCoLA  
Pinned commit: 736d9eef3af04bb17e4cf59adf01325973234ff9  
Dataset version: v1.0  
Dataset repository license: CC BY-SA 4.0

| Split | Source path | Pinned Git blob SHA-1 |
|---|---|---|
| in_domain_train-v1.0 | data/jcola-v1.0/in_domain_train-v1.0.json | 730a0b62390f3f2834df29cfbdb8e70fbe8de578 |
| in_domain_valid-v1.0 | data/jcola-v1.0/in_domain_valid-v1.0.json | 0dd6b07c3a5896e6de62b1447d74c41b5a2b9312 |
| out_of_domain_valid-v1.0 | data/jcola-v1.0/out_of_domain_valid-v1.0.json | fa0f9a31f049f9c80ec8b24c437da6c1b16756cd |
| out_of_domain_valid_annotated-v1.0 | data/jcola-v1.0/out_of_domain_valid_annotated-v1.0.json | 47c993b9e844d11132b9827d354b6393d0b91725 |

The annotated out-of-domain file is an enriched view of the out-of-domain validation data, not an independent split. It must not be added to the other out-of-domain file when calculating aggregate counts.

The adapter requires uid, source, label, diacritic, sentence, and original. It preserves optional translation/gloss and boolean phenomenon flags. The source label mapping is retained exactly: 0 = UNACCEPTABLE, 1 = ACCEPTABLE.

The dataset repository license and publication license are separate assets. The JCoLA paper is identified by its publication venue as CC BY-NC 4.0; the repository's dataset LICENSE is CC BY-SA 4.0. The adapter records the repository dataset license and source bibliographic fields, and it does not infer that the repository license clears every underlying textbook, handbook, or journal source for unrelated redistribution.

### JBLiMP — Grammar

Repository: https://github.com/osekilab/JBLiMP  
Pinned commit: 87ea6d2c1b67e5305789f4815f3a06bd1ec37aa2  
Imported collection: author-validated 331-pair release  
Source path: data/validated/validated_minimal_pairs.jsonl  
Pinned Git blob SHA-1: 200aab6b1a013fb98def4c7bfcfc978b26a7797a  
Dataset repository license: CC BY-SA 4.0

Only the validated collection is imported. The raw 367-pair collection is not imported by this adapter. The adapter requires ID, good_sentence, and bad_sentence; it preserves all additional fields without requiring optional fields that are absent in the released JSONL rows.

The source README reports that the released 331 pairs were retained after comparing the dataset annotations with majority votes from an acceptability-judgment experiment. That source validation claim is preserved as dataset provenance. It does not set this project's HUMAN_REVIEWED status and does not mean every pair is a universal grammaticality rule.

### JGLUE JSTS and JNLI — Meaning

Repository: https://github.com/yahoojapan/JGLUE  
Tag: v1.2.0  
Dereferenced commit: c96c6af54200a404f31a3a4cd0b289786aa78809  
Tag object: b1dee90dfe95f970438c269f0e073c802e458c86 (unsigned)  
JGLUE dataset license: CC BY-SA 4.0

| Task / split | Source path | Pinned Git blob SHA-1 |
|---|---|---|
| JSTS train | datasets/jsts-v1.2/train-v1.2.json | 642d6e1b4de4d4429a651decc4d3b7c2eb09b34f |
| JSTS valid | datasets/jsts-v1.2/valid-v1.2.json | 8374a83973edc34788ecf0b3d52ae73048f518fe |
| JNLI train | datasets/jnli-v1.2/train-v1.2.json | 14d9948a80dc585cfd53eb358594b0722b937802 |
| JNLI valid | datasets/jnli-v1.2/valid-v1.2.json | bd1cf766540d75fb189a87a9a7c8e1a31e1565e0 |

Only train and valid are imported. The JGLUE v1.2.0 README says that test data will be made available after the leaderboard is public; no test file was found in the pinned task directories. The adapter rejects a test split rather than manufacturing one.

JSTS preserves its 0–5 semantic similarity label (5 means equivalent meaning; 0 means completely different meaning). JNLI preserves sentence1 as premise, sentence2 as hypothesis, and one of entailment, contradiction, or neutral.

The JGLUE README identifies the underlying sentence source as YJ Captions. That provenance and license layer is kept separate:
- JGLUE: CC BY-SA 4.0 at pinned commit c96c6af54200a404f31a3a4cd0b289786aa78809.
- YJ Captions: CC BY 4.0, pinned repository commit 2f2d6de87ce90b7ff1fd318efef17b1ce0e127db; its README blob is f7ec80944ef6df101747a4f41ebb804eb4ebac6f.

The adapter preserves yjcaptions_id exactly. It does not assume that the two captions have identical meaning merely because they share a source identifier or appear as a pair.

## 3. Adapter output and data mapping

The public adapter functions are:
- import_jcola_jsonl(content, split)
- import_jblimp_validated_jsonl(content)
- import_jglue_jsonl(content, task, split)

Local-file wrappers are also provided. They do not make network requests. The caller must obtain the exact source file separately; the adapter rejects content whose Git blob SHA-1 does not match the pinned manifest.

Each import returns:
- one E1 BenchmarkRef for the exact source file and split;
- source-neutral Research Core EvidenceReference records for the sentence or sentence-pair members;
- one E1 EvaluationSubject per sample;
- one E2 DimensionEligibility per sample;
- for JGLUE Meaning tasks, a separately pinned README-derived task-specification EvidenceReference used by E2 semantic_task;
- source annotations retained separately from project review status.

Each EvidenceReference preserves:
- source repository and immutable commit;
- exact file path, pinned Git blob SHA-1, line number, and source-row SHA-256;
- source record ID and field locator;
- excerpt SHA-256;
- dataset and upstream license layers;
- original row fields and source annotation in extensions_json;
- usage_scope = INTERNAL_RESEARCH_ONLY;
- project_review_status = NOT_REVIEWED.

No source data files are committed by E3B. Tests use synthetic JSONL schema fixtures and patch the expected blob hash for those fixtures; production imports still require the exact pinned upstream blob.

### Example: Grammar

A JCoLA row with uid=3924, sentence present, and source label=1 becomes:
- BenchmarkRef: JCoLA / v1.0 / in-domain train / exact pinned file hash.
- EvidenceReference: one Japanese sentence with source=Kuroda_1965, original form, diacritic, and label metadata.
- EvaluationSubject.target_unit = sentence.
- E2 grammar readiness: ELIGIBLE when target text and language evidence are present.

This means the sample has the minimum inputs for the declared Grammar method profile. It does not mean the project has independently judged the sentence Good.

### Example: JBLiMP

A validated row ID=0 becomes one minimal_pair subject with two separately locatable evidence members:
- good_sentence → MINIMAL_PAIR_GOOD_MEMBER
- bad_sentence → MINIMAL_PAIR_BAD_MEMBER

The source roles and phenomenon metadata remain attached to both references. E2 checks readiness for the pair; it does not re-judge the pair.

### Example: Meaning

A JSTS row with sentence_pair_id=1 and label=3.8 becomes one sentence_pair subject with two EvidenceReferences and the original 3.8 label preserved. A JNLI row with sentence_pair_id=0 and label=neutral preserves the ordered roles premise and hypothesis.

E2 Meaning readiness is ELIGIBLE when the pair and task representation are present. The semantic_task component cites a separately stored, explicitly derived task-summary EvidenceReference tied to the pinned JGLUE README; the comparison_proposition_or_representation component cites the pair members. No new similarity score, entailment decision, or semantic correctness claim is generated by E3B.

## 4. MRMP full-corpus Context bridge

The existing MRMP adapter and full-corpus ingestion are reused. E3B does not re-download, re-ingest, or replace the 960-dialogue pinned source path.

New bridge: iter_mrmp_context_readiness(bundle, evidence_references=None).

For each target utterance, it:
1. references the target utterance as target_text;
2. references only preceding utterances from the same dialogue as dialogue_context;
3. references the source speaker ID as speaker_identity;
4. uses mention_to for listener_identity only when the source explicitly supplies one;
5. uses the source participant list plus target speaker/mention metadata for participant_roles;
6. uses source dialogue_type as the broad situation category, without inventing a specific topic;
7. adds a separate dialogue-metadata EvidenceReference that points to the pinned raw dialogue artifact;
8. asks E2 for Context readiness.

The context policy is ALL_PRECEDING_UTTERANCES_ONLY. No future utterance is included. An empty mention_to is not converted into an assumed listener. Relationship metadata is optional evidence and is not treated as a substitute for explicit listener identity.

Example from the existing B10501 fixture:
- Utterance 22 is by りんご and explicitly mentions てばさき.
- Its context includes utterances 0–21 only.
- The source dialogue type is Family.
- E2 Context readiness can be ELIGIBLE because the fixture provides prior context, speaker, explicit listener, participant information, and dialogue type.

Contrast:
- B10501 utterance 0 has no preceding utterance and no explicit mention_to.
- E2 returns NOT_ELIGIBLE, with dialogue_context and listener_identity missing.
- This is not a negative Context judgment. No Context DimensionEvaluation is created.

The bridge is a generator so full-corpus readiness can be consumed incrementally. The full pinned corpus was subsequently processed in GitHub Actions Run #12: 960 dialogues, 66 interlocutors, and 100,680 utterances produced 100,680 E2 Context readiness records. The result was 20,483 ELIGIBLE and 80,197 NOT_ELIGIBLE, with zero future-turn or cross-dialogue context leakage. This is a readiness distribution, not a Context quality score. The per-utterance report records component availability without exporting utterance text or speaker demographic/persona data.

## 5. E2 boundaries and Naturalness gap

E3B creates readiness records only for:
- JCoLA and JBLiMP → Grammar;
- JSTS and JNLI → Meaning;
- MRMP → Context.

It does not assign any of these sources to Naturalness.

Naturalness remains NOT_ELIGIBLE until a subject has all E2 minimum components:
- target_text;
- language;
- register;
- genre_or_medium;
- comparison_population;
- comparable_reference_basis.

A syntactically acceptable label, a similarity score, or a dialogue corpus record is not a substitute for a comparable Naturalness reference basis.

E3B does not create DimensionEvaluation, MetricMeasurement, Gold Evidence, or HUMAN_REVIEWED Findings. The source annotations remain source annotations; project review status remains NOT_REVIEWED.

## 6. Review Required / no human reviewer policy

REVIEW_REQUIRED is retained as a research status and does not stop adapter implementation or deterministic checks. The adapters can verify source pins, schemas, IDs, hashes, provenance, and E2 component availability without a human reviewer.

They must not convert:
- dataset author labels into project Human Review;
- an author-reported validation experiment into this project's HUMAN_REVIEWED;
- a passing test into linguistic approval;
- ELIGIBLE into a quality judgment.

Where source evidence or contextual components are missing, E2 returns NOT_ELIGIBLE; the adapter does not fill the gap with model-generated assumptions.

## 7. E3B acceptance criteria and current results

### Full pinned benchmark import — PASS

GitHub Actions Run #47210354834 fetched all four pinned source revisions into the runner's temporary directory, verified 7 documentation/license Git blobs and every data-file Git blob, ran the complete supported splits, built E1/E2 records, and uploaded an aggregate report plus a per-sample readiness index.

| Dataset | Imported primary samples | Split breakdown | Source annotation summary |
|---|---:|---|---|
| JCoLA | 8,469 | 6,919 train; 865 in-domain valid; 685 annotated out-of-domain valid | 6,997 ACCEPTABLE; 1,472 UNACCEPTABLE |
| JBLiMP | 331 | validated release only | 331 minimal pairs; 662 sentence-member EvidenceReferences |
| JSTS | 13,908 | 12,451 train; 1,457 valid | similarity labels range 0–5; mean 2.282284 |
| JNLI | 22,507 | 20,073 train; 2,434 valid | contradiction 6,739; entailment 3,225; neutral 12,543 |

The plain JCoLA out-of-domain validation file contains the same IDs as the annotated view and is retained as a comparison-only source view, not counted twice. No JCoLA or JGLUE test split was present at the pinned repository revisions; none was inferred or imported.

Aggregate results:
- 45,215 unique benchmark samples.
- 81,961 target EvidenceReferences.
- 4 unique pinned task-specification EvidenceReferences, cited by 36,415 JGLUE sample readiness records.
- 45,215 E2 readiness records; all 45,215 were ELIGIBLE for their declared Grammar or Meaning input profile.
- 7 documentation/license references verified.
- All project review states remain NOT_REVIEWED.
- No DimensionEvaluation, MetricMeasurement, Gold Evidence, or Human Review approval was created.

The artifact includes benchmark-import-audit.json, benchmark-import-audit.md, and benchmark-readiness-index.jsonl. The JSONL index contains exactly 45,215 sample records with sample IDs, source locators, hashes, source annotations, E1/E2 references, and readiness status, but no Japanese sentence text. Raw source files were fetched only into the CI runner's temporary directory and were not committed. See [Benchmark Import Audit Run #47210717127](https://github.com/hinoki-jp/fixed1/actions/runs/47210717127) for the successful run and downloadable artifact.

### MRMP full-corpus Context readiness — PASS

The pinned MRMP corpus produced 100,680 E2 Context readiness records across 960 dialogues and 66 interlocutors: 20,483 ELIGIBLE and 80,197 NOT_ELIGIBLE, with zero future-turn or cross-dialogue context leakage. This is readiness, not Context quality. The per-utterance report does not export utterance text or speaker demographic/persona data. See [MRMP Full-corpus Audit Run #12](https://github.com/hinoki-jp/fixed1/actions/runs/47209612356).

**Rights metadata follow-up:** the pinned GitHub README/LICENSE and Hugging Face dataset card state CC BY-SA 4.0, while the Hugging Face loader script declares CC BY-ND 4.0. Preserve the pinned GitHub LICENSE as the current imported-source evidence, but keep downstream redistribution/adaptation at REVIEW_REQUIRED until the distribution metadata is clarified.

### E3B status and remaining work

Completed for the current pinned source set:
- immutable source revision and data-file blob pins;
- JCoLA, JBLiMP, JSTS, and JNLI full supported-split imports;
- source row, file, excerpt, license, and upstream provenance preservation;
- E1 BenchmarkRef and EvaluationSubject construction;
- E2 readiness construction for Grammar and Meaning;
- MRMP full-corpus utterance-to-Context readiness bridge;
- synthetic schema tests, full-source import audit, and dedicated CI workflows.

The Naturalness candidate research is documented in [E3B_NATURALNESS_REFERENCE_RESEARCH.md](E3B_NATURALNESS_REFERENCE_RESEARCH.md). The proposed profiles are MRMP for multi-party chat, CEJC for everyday spoken conversation, BCCWJ1/BCCWJ2 for genre-matched written Japanese, and a limited collocation norming study as supplementary evidence. JFLEG-JA is correction evidence only; J-AESOP is speech-only and out of scope for text Naturalness.

The remaining Naturalness work is to implement a source-neutral Reference Profile Registry and profile-specific E2 readiness. No single source covers all registers/media, and no E4 score should be produced until the comparison population, comparable reference basis, and source-rights boundaries are explicit.

E4 metric/evaluation methods and E5 cross-engine outcome tests remain separate future phases after the Naturalness gap is addressed. No production or game integration is included.
