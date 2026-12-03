# ECP-MC License and Data-Handling Policy

Last reviewed: 2026-12-04

## 1. Purpose

This policy establishes conservative handling rules for ECP-MC research data. It allows source research to proceed without treating unresolved licensing questions as permission to copy or ship source text. This is an engineering data-handling policy, not legal advice.

## 2. Core rules

1. Record provenance before transformation. Every imported item retains source, item ID, source author where supplied, URL/reference, release/snapshot, retrieval date, and license identifier.
2. Preserve the original. Keep source text unchanged when storage is permitted. Store normalized or segmented forms as derived fields and retain a reversible mapping.
3. Apply licenses at item level when required. Do not assume all rows, translations, or audio files share one license unless the source explicitly says so.
4. Treat text, translation, audio, annotations, and software as separate assets with potentially different rights.
5. Access is not redistribution permission. Search access, free online access, or downloadable files do not automatically grant permission to embed or redistribute the corpus.
6. A generic “Creative Commons” statement is insufficient to identify a specific license version and conditions.
7. Corpus inclusion does not establish grammaticality, naturalness, contextual fit, or meaning alignment.
8. Do not merge examples from multiple sources without retaining per-item provenance.
9. Quarantine uncertain material. Unknown or incomplete rights metadata means research-only; do not include it in a distributable game dataset.
10. Keep research dependencies and corpora outside production by default. Promote only after a separate design, rights, and test decision.

## 3. Record-level minimum metadata

Source metadata:
- record ID;
- source name and release;
- source item ID and URL;
- source author ID/name when supplied;
- source language and exact source text;
- license ID and license URL;
- attribution text;
- retrieval date and content SHA-256;
- source relation (original, translation, subtitle segment, transcription, quotation, derived);
- parent source item IDs;
- rights status and notes.

Keep game/evaluation metadata separate:
- dialogue, turn, speaker and context IDs only when supported by source or explicitly authored as project data;
- player intent only when supported by reliable context or created and reviewed as project-authored metadata;
- pattern IDs and accepted alternatives as separate construction records;
- Grammar, Naturalness, Context and Meaning statuses with reviewer evidence.

## 4. Rights status definitions

| Status | Meaning | Allowed handling |
|---|---|---|
| CONFIRMED_FOR_INTENDED_USE | Exact item/license and intended use have been checked | Only documented uses and conditions |
| RESTRICTED_REFERENCE_ONLY | Search/reference access is permitted, but corpus copying/redistribution is not established | Consult official interface; retain only permitted notes/citations |
| RESEARCH_ONLY | Potentially useful source with unresolved exact rights or provenance | Metadata-only registry and non-reproducing analysis; no source-text import into distributable data |
| UNKNOWN | Insufficient license or provenance information | Do not ingest source text |
| EXCLUDED | Source/item is unsuitable or incompatible | Do not use |

## 5. Source-specific handling decisions

### Tatoeba
- Tatoeba's downloads page states that export files are under CC BY 2.0 FR, that some sentences are also available under CC0 1.0, and that many Japanese and English sentences originate in the public-domain Tanaka Corpus. The exact class must be retained at record level; do not infer CC0 or public-domain status for an arbitrary row. CC BY text requires attribution.
- Attribution should identify Tatoeba, link to the source, identify the license, and preserve contributor attribution where available.
- Translation records retain their own IDs and contributor information; do not assume translations are exact semantic equivalents.
- Audio is excluded by default. Verify each recording and contributor license separately.
- CC0 is not the default. Tatoeba says CC0 access is opt-in and currently applies only to original sentences, not translations or audio. The dedicated CC0 export should be treated as the evidence for membership in that subset; do not infer CC0 from sentence language or wording.
- Do not remove attribution from derived records.

### JESC
- The inspected Stanford project page identifies a Creative Commons license generically but does not identify the exact version in the page text.
- Until the exact release license, scope, and underlying subtitle rights are verified, assign RESEARCH_ONLY.
- Do not redistribute JESC text or include it in the game corpus based only on the generic CC statement.

### BCCWJ
- Free Shonagon access is a search/reference route with limited snippets, not permission for bulk corpus extraction.
- Chunagon and paid editions are contract-controlled.
- NINJAL states commercial use is considered individually.
- The paid edition states that data cannot be redistributed.
- Assign RESTRICTED_REFERENCE_ONLY unless a specific agreement changes the permitted scope.

### CSJ
- Use only through the access route and contract that apply to the user.
- Commercial use is separately handled and may require a commercial agreement.
- Do not bulk import, embed, or redistribute the corpus without an agreement covering that exact use.
- Assign RESTRICTED_REFERENCE_ONLY unless a specific agreement changes the permitted scope.

## 6. Attribution format

For Tatoeba-derived text, use a record-level attribution string and product-level source notice. Example template (fill only from actual record data; do not invent author names):

Sentence [sentence_id] by [contributor], from Tatoeba (https://tatoeba.org), licensed under CC BY 2.0 FR: [source_sentence_url].

The product-level notice should link to Tatoeba and identify CC BY 2.0 FR. If attribution is unavailable for a record, flag it for review instead of silently omitting it.

## 7. Transformation and derived-data rules

- Preserve source text exactly; Unicode normalization, tokenization, chunking, punctuation handling, and transliteration are separate derived representations.
- Keep a deterministic mapping from derived segments/tokens back to source offsets.
- A translation pair is evidence of a translation relationship, not proof of identical meaning or interchangeable accepted answers.
- Do not invent dialogue turns, speaker identities, scene descriptions, or player intents and label them as source facts.
- Project-authored context or intent must be marked as project-authored and reviewed.
- Do not promote Grammar, Naturalness, Context, or Meaning to Good/Acceptable based only on corpus membership or automatic matching.

## 8. Release gate

A source-derived item may enter a distributable game dataset only when:
- exact source and item identity are recorded;
- exact license and scope are identified;
- intended storage, transformation, display, distribution and commercial uses are covered;
- attribution and share-alike conditions can be met;
- translation/audio/annotation rights are separately accounted for;
- provenance survives transformation and packaging;
- the item passes linguistic and pedagogical review;
- all four evaluation dimensions have evidence appropriate to their assigned statuses.

If any condition is unknown, keep the item out of the distributable dataset.

## 9. References
- Tatoeba text reuse: https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- Tatoeba attribution FAQ: https://en.wiki.tatoeba.org/articles/show/faq
- Tatoeba CC0 limitations: https://en.wiki.tatoeba.org/articles/show/cc0-contributions
- Tatoeba official downloads and file formats: https://tatoeba.org/en/downloads
- Tatoeba weekly export index: https://downloads.tatoeba.org/exports/
- JESC project description: https://nlp.stanford.edu/projects/jesc/
- BCCWJ access terms: https://clrd.ninjal.ac.jp/bccwj/en/subscription.html
- BCCWJ paid edition restrictions: https://clrd.ninjal.ac.jp/bccwj/en/dvd-index.html
- CSJ access overview: https://clrd.ninjal.ac.jp/csj/en/
- CSJ usage fees: https://clrd.ninjal.ac.jp/csj/en/fee.html
