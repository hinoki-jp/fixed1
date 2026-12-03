# E3B Naturalness Reference Research

**Status:** Candidate-source research completed; source-neutral profile registry and E2 readiness adapter implemented in E3B.  
**Scope:** Research-only. No Naturalness score, Gold Evidence, or production approval is created here.

## 1. E2 requirement and core principle

E2 Naturalness requires all six components:
- target_text
- language
- register
- genre_or_medium
- comparison_population
- comparable_reference_basis

Naturalness must be assessed against a population and reference basis that match the target's declared register and medium. One generic "Japanese" reference population is not defensible.

Naturalness is distinct from Grammar, Meaning, Context, and error correction. Corpus frequency is evidence about observed usage, not a Naturalness score by itself.

## 2. Candidate-source findings

### 2.1 MRMP — casual multi-party text chat

Pinned source revision: e6e39cb896df88781c7a2e0451226a527c5f1e2e  
Repository: https://github.com/nu-dialogue/multi-relational-multi-party-chat-corpus

The completed full-corpus audit established 960 dialogues, 100,680 utterances, 66 interlocutor records, 477 First-time dialogues, and 483 Family dialogues. This is a candidate comparison population for the narrow profile "casual multi-party text chat".

Limits:
- The population is the 66 corpus participants, not a representative sample of all Japanese speakers.
- Native-speaker status is not asserted.
- The corpus-level source ratings (informativeness, comprehension, familiarity, interest, proactiveness, satisfaction) are not sentence-level Naturalness ratings.
- First-time and Family strata must remain separately identifiable.

**Rights metadata discrepancy — REVIEW_REQUIRED for downstream redistribution:**
- Pinned GitHub README and LICENSE: CC BY-SA 4.0.
- Hugging Face dataset card: CC BY-SA 4.0.
- Hugging Face dataset loader script: declares CC BY-ND 4.0.
- Preserve the pinned GitHub LICENSE as the rights evidence for the imported revision, but do not redistribute adapted MRMP text or use it in a public/commercial service until this distribution-metadata discrepancy is clarified.

This rights status is separate from E2 readiness and does not stop internal research.

### 2.2 CEJC — everyday spoken conversation

Official design: https://www2.ninjal.ac.jp/conversation/cejc/design.html  
Usage guidelines: https://www2.ninjal.ac.jp/conversation/cejc/guideline.html  
License options: https://chunagon.ninjal.ac.jp/offlinedataappl?lang=en&target=CEJC

CEJC is a strong candidate for "everyday spontaneous spoken Japanese":
- 200 hours, 577 conversations;
- 1,675 total speaker instances and 862 distinct speakers;
- approximately 2.4 million short-unit words and 577,885 utterance units;
- 185 hours recorded through 40 age/gender-balanced core informants in 2016–2019; 15 additional hours cover meetings and junior/senior-high-school discussions.

Keep 40 core informants, 862 distinct speakers, and 1,675 total speaker instances as separate population measures.

Access limits:
- Chūnagon provides morphological short-/long-unit information and limited conversation/speaker metadata.
- The Chūnagon version does not provide full transcription text or video; audio playback is available around search hits.
- Discourse-act and prosody annotations are available in the 20-hour core, not in the Chūnagon version.
- Therefore, Chūnagon queries can support lexical/morphological usage observations, but not full-sentence transcript matching or full discourse-context comparison.

Rights:
- Online use is governed by research/education terms and strict handling rules; corpus data, reconstructable extracts, and copies containing transcript information cannot be redistributed.
- The paid non-commercial agreement restricts derivative work to internal use and prohibits third-party services and commercial use. NINJAL lists separate commercial license options.
- Do not embed CEJC transcript/audio material or use it in a public-facing product under a non-commercial agreement. Product use requires the appropriate separate license.

CEJC is a research reference candidate, not an unrestricted dataset adapter.

### 2.3 BCCWJ1 / BCCWJ2 — published written Japanese

BCCWJ1: https://clrd.ninjal.ac.jp/bccwj/en/  
BCCWJ2: https://www2.ninjal.ac.jp/BCCWJ2/  
Access: https://clrd.ninjal.ac.jp/bccwj/en/subscription.html

BCCWJ1:
- 104.3 million words;
- stratified/random samples across published genres such as books, magazines, newspapers, business reports, blogs, internet forums, textbooks, and legal documents;
- approximately 1976–2006, with the main body from 1986–2006.

BCCWJ2:
- planned extension across 2006–2025, with a long-term target of about 200 million words;
- as of the 2026-03-24 release notice, about 23 million words from books published in 2006–2010 were available through Shōnagon and Chūnagon;
- this is a partial book sample, not a complete 2006–2025 contemporary written corpus.

BCCWJ1 Shōnagon is free and does not require registration. Chūnagon and paid editions require a usage subscription. Commercial use is considered individually by NINJAL. A free query interface is query access, not permission to redistribute corpus text or bulk-download the source.

BCCWJ is a strong candidate for genre-matched published written Japanese, not a proxy for spoken conversation or private chat. BCCWJ1 and BCCWJ2 must remain separate temporal/reference populations.

### 2.4 Collocational naturalness norming study — supplementary

Paper: https://www.cambridge.org/core/journals/applied-psycholinguistics/article/defining-collocational-congruency-with-expert-judgment-corpusderived-frequency-and-norming-study-data-a-re-analysis-of-wolter-and-yamashita-2018/0B73B34BAE03C8662B42220F00C69EF1  
OSF: https://osf.io/a24nw/

The 2026 re-analysis reports 59 L1 Japanese workers aged 22–76, 227 Japanese phrase/calque translations derived from 144 collocation targets, and a six-point naturalness scale. Items were placed in simple, non-context-biasing sentences. BCCWJ frequency was also obtained for all 227 translations.

This is a narrow collocational Naturalness reference, not a general sentence benchmark. It concerns L1 Japanese/L2 English collocational-congruency research.

The re-analysis found psychometric problems, including unequal rating-category distances and item misfit. It found no single proxy that adequately replaced the study's congruency classification; corpus frequency was a more effective complement than the norming ratings in that specific analysis, but frequency alone was not a definitive measure.

The article links the data and R scripts on OSF, but the OSF dataset reuse license was not verified. Use published methodology and aggregate findings only until the raw-data license is confirmed.

### 2.5 JFLEG-JA — correction/fluency evidence, not a Naturalness population

Dataset card: https://huggingface.co/datasets/ronantakizawa/jfleg-japanese  
Pinned card example: https://huggingface.co/datasets/ronantakizawa/jfleg-japanese/blob/bdcb4e6839cd939cd71f3e4ad473ce885e39361e/README.md

The dataset has 1,335 Japanese error sentences with four corrections each: 711 validation and 624 test, with no training split. The source describes most error sentences as AI-generated, followed by manual quality assurance and corrections.

It is a GEC resource focused on grammar/fluency corrections. It does not provide a defined comparison population, register-matched corpus baseline, or direct Naturalness ratings for each corrected sentence. Use as supplementary correction evidence only.

**License metadata discrepancy — REVIEW_REQUIRED:**
- Hugging Face top-level license field: MIT.
- Dataset card body and loader script: CC BY-NC-SA 4.0.
- Do not treat the MIT field as the dataset-data license. Keep the data/code rights conflict unresolved until clarified by the maintainer. The non-commercial restriction also prevents assuming future commercial use.

### 2.6 J-AESOP — out of scope for text Naturalness

Zenodo: https://zenodo.org/records/10907820

The Japanese Task 6_02 ratings measure speech foreign-accentedness and comprehensibility on a 100-point scale, using 26 native Japanese listeners. This is relevant to a future speech/pronunciation path, not text-sentence Naturalness. The inspected Zenodo record has no declared Rights/License value; do not import the raw ratings until rights are verified.

## 3. Proposed Naturalness reference profiles

| Profile ID | Target scope | Comparison population | Comparable reference basis | Status |
|---|---|---|---|---|
| NAT-CHAT-MRMP | Casual multi-party text chat | 66 MRMP participants; native status not asserted | 960 pinned dialogues / 100,680 utterances; separate First-time and Family strata | Candidate; rights metadata REVIEW_REQUIRED |
| NAT-SPOKEN-CEJC | Everyday face-to-face spoken conversation | 862 distinct speakers; 1,675 total speaker instances; 40 core informants are a separate subset | 200 hours / 577 conversations; Chūnagon morphological queries unless full edition is licensed | Research-only / access restricted |
| NAT-WRITTEN-BCCWJ1 | Published written Japanese, genre matched | Stratified publication sample, not a rater panel | 104.3m words, genre-specific counts, 1976–2006 | Query-based candidate |
| NAT-WRITTEN-BCCWJ2 | Published books, 2006–2010 | Stratified book sample, not a rater panel | Approximately 23m words currently released | Partial query-based candidate |
| NAT-COLLOCATION-NORMING | Phrase/collocation naturalness | 59 L1 Japanese crowdworkers | 227 phrase/calque translations, six-point ratings, BCCWJ frequency | Supplementary; OSF license REVIEW_REQUIRED |
| NAT-JFLEG-JA-CORRECTION | Error correction / fluency alternatives | Annotator population insufficiently specified | 1,335 error sentences with four corrections | Supplementary GEC only; license REVIEW_REQUIRED |
| NAT-JAESOP-SPEECH | Spoken pronunciation | 26 native Japanese listeners | 100-point speech foreign-accentedness and comprehensibility | Out of scope for text Naturalness |

The comparison_population field may describe a corpus population or a rater population, but the type must be explicit. Do not call MRMP participants native speakers without evidence. Do not call BCCWJ authors a native-speaker rating panel.

## 4. E2 Naturalness readiness policy

A target is E2 Naturalness-eligible only when all six components are present and evidence-backed: target_text, language, register, genre_or_medium, comparison_population, comparable_reference_basis.

The scenario must declare its intended register and medium. If it says only "Japanese sentence" without specifying spoken conversation, text chat, or written genre, no reference profile can be selected and E2 must return NOT_ELIGIBLE.

Source-rights status is a separate gate:
- E2 ELIGIBLE means the declared input components exist.
- It does not mean the sentence is natural.
- It does not clear the source for redistribution or commercial use.
- A profile may be E2-ready while its rights status remains REVIEW_REQUIRED.

### Example — one sentence, different reference populations

Illustrative target: 明日は学校に行きます。

**Casual family text chat**
- register: casual conversational chat;
- genre_or_medium: multi-party text chat;
- comparison_population: 66 MRMP corpus participants (restricted sample; native status not asserted);
- comparable_reference_basis: pinned MRMP corpus, 960 dialogues and 100,680 utterances, filtered to the Family stratum;
- after source-backed references are supplied, E2 could return ELIGIBLE for the MRMP chat profile;
- rights status remains REVIEW_REQUIRED until the CC BY-SA / CC BY-ND metadata discrepancy is clarified;
- no Naturalness quality result is created yet.

**Everyday face-to-face speech**
- use the CEJC spoken profile;
- Chūnagon can support morphological usage queries, but not full transcript matching;
- full transcript/context use requires the appropriate licensed edition;
- without that access, the full-sentence comparable reference basis remains incomplete.

**Published written Japanese**
- use BCCWJ1/BCCWJ2 with a matching genre and period;
- compare within that publication stratum, not against spoken or chat frequencies;
- low frequency alone is not proof of unnaturalness.

**No register or medium specified**
- E2 returns NOT_ELIGIBLE;
- missing components include register, genre_or_medium, comparison_population, and comparable_reference_basis;
- no Naturalness score is created.

## 5. Constraints for the future Naturalness Engine

Report evidence types separately:
- corpus frequency normalized by the relevant denominator;
- dispersion across documents, conversations, or speakers;
- register/genre/medium match;
- collocation and construction distribution;
- published norming ratings when licensed and psychometrically suitable;
- usage-guide or reference-book evidence.

Frequency is supporting evidence, not a definitive Naturalness score. A phrase absent from one corpus may be rare, genre-specific, recent, or outside the sampling frame. A frequent phrase can still be inappropriate for the target register or context.

Context remains a separate dimension. Naturalness may use the declared target profile and matched corpus evidence, but must not silently absorb Context evaluation.

When coverage is weak or the population does not match the target, preserve UNVERIFIED. Do not convert low frequency, missing corpus hits, or correction references into Needs improvement without sufficient evidence.

## 6. Next implementation step

Implement a source-neutral Naturalness Reference Profile Registry and E2 readiness adapter without changing E1/E2 contracts:
1. define profile metadata and evidence requirements;
2. add MRMP as a narrow chat-profile candidate using existing pinned full-corpus evidence, while preserving its separate rights-review status;
3. add BCCWJ query-observation support that stores only permitted aggregate counts and query metadata, not corpus excerpts;
4. define CEJC as research-only/query-limited until the required license/access is obtained;
5. keep collocation norming, JFLEG-JA, and J-AESOP as supplementary/out-of-scope candidates;
6. run full profile-specific E2 readiness tests and ensure no DimensionEvaluation is created.

Do not start E4 scoring until reference profiles and their evidence/rights boundaries are explicit. Do not change Game/UI or the production application.


## 7. Implemented profile registry and adapters

Implementation: `src/research/ecp_mc/linguistic_integration/naturalness_profiles.py`.

- `NAT-CHAT-MRMP`: registered as a narrow casual multi-party text-chat profile using the pinned full-corpus counts. Its rights status remains `REVIEW_REQUIRED`; E2 readiness is not blocked by this status, and no public/commercial use is authorized by the adapter.
- `NAT-WRITTEN-BCCWJ1` and `NAT-WRITTEN-BCCWJ2`: distinct edition profiles. The BCCWJ observation adapter accepts a query fingerprint, method, edition, genre/period strata, aggregate hit count, denominator, interface, timestamp, and source locator. It stores no query string, KWIC, excerpt, or corpus sentence text. Observations are evidence of a query result, not a Naturalness score.
- `NAT-SPOKEN-CEJC`: registered as `MORPHOLOGICAL_QUERY_ONLY`, with `full_sentence_comparison=false` and `RESTRICTED_ACCESS`. Chūnagon query observations cannot be used by this E2 full-sentence readiness adapter. Full transcript matching/context analysis requires a separately licensed edition and a new explicitly scoped adapter; non-commercial access must not be used in a public-facing or commercial product.
- E2 adapter uses the unchanged six-component Naturalness contract. The registry evidence backs language/register/medium/population/reference-basis declarations; the target text is still cited from the EvaluationSubject.
- Rights status is metadata separate from E2. `ELIGIBLE` is input sufficiency only, not permission to redistribute or a positive Naturalness judgment.
- No DimensionEvaluation, score, Gold Evidence, or Human Review approval is generated.

BCCWJ query observation example (illustrative metadata only):

```json
{
  "profile_id": "NAT-WRITTEN-BCCWJ1",
  "corpus_edition": "BCCWJ1",
  "genre_stratum": "books",
  "period_stratum": "1986-2006",
  "hit_count": 18,
  "denominator": 104300000,
  "denominator_unit": "words",
  "query_fingerprint_sha256": "<sha256-of-query-not-query-text>"
}
```

The denominator above is a corpus-scale illustration, not a substitute for the actual denominator returned for a specific genre/period/query. The adapter requires the caller to record the correct denominator and strata from the interface. Do not compare raw counts across unmatched strata or editions.
