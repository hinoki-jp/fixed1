# Tatoeba Pilot Data Map for ECP-MC

Last reviewed: 2026-12-04

## 1. Why this pilot

Tatoeba is the first candidate for a controlled text-only pilot because its official download and reuse pages describe the export formats and text licensing. This is a source-ingestion study, not a decision to use Tatoeba as the game's final answer bank.

Tatoeba provides isolated community-authored sentences and translation links. It does not, by itself, provide reliable player intent, complete dialogue context, or a guarantee that two linked sentences are semantically interchangeable.

## 2. Official export files relevant to the pilot

The official downloads page documents these fields:

| File / table | Documented fields | ECP-MC use | Cautions |
|---|---|---|---|
| sentences_detailed.csv | Sentence ID, language code, text, username, date added, date last modified | Main sentence table with contributor provenance | Preserve exact text and contributor metadata |
| sentences.csv | Sentence ID, language code, text | Basic sentence lookup | Less provenance detail than detailed export |
| links.csv | Sentence ID, translation ID | Build translation graph between sentence records | A link means translation relationship, not exact semantic equivalence |
| sentences_CC0.csv | Sentence ID, language code, text, date last modified | Identify the separate CC0 subset | Use only records actually present in this export |
| tags.csv / tags_detailed.csv | Sentence ID and tag metadata | Optional filtering and discovery | Tags are community metadata, not correctness labels |
| users_sentences.csv | Username, sentence ID, review value, date added, date last modified | Optional weak review signal | Official page says the feature is experimental; values -1, 0, 1 are not gold linguistic labels |
| sentences_with_audio.csv | Sentence ID, audio ID, username, license, attribution URL | No audio ingestion in the first pilot | Audio license is contributor-specific; exclude by default |

The weekly export index inspected on 2026-12-04 showed files dated 2026-11-28. A future importer must record the actual retrieved export date and SHA-256 values rather than assuming that snapshot remains current.

## 3. Suggested relational staging model

Do not flatten all information into one sentence row. Keep source entities separate so the original relationships remain traceable.

### source_release
- release_id
- source_name
- export_date
- retrieved_at
- file_name
- file_sha256
- source_page_url
- license_notice

### source_sentence
- source_sentence_id
- release_id
- language_code
- exact_text
- contributor_username
- date_added
- date_last_modified
- source_url
- rights_class
- attribution_text

### source_translation_link
- release_id
- sentence_id
- translation_id
- relation_type = translation_link
- source_file

### source_sentence_review
- release_id
- sentence_id
- reviewer_username
- review_value
- date_added
- date_last_modified
- review_source = community_experimental

### source_audio_reference (excluded from pilot payload)
- sentence_id
- audio_id
- contributor_username
- audio_license
- attribution_url

The staging model is a research proposal. It does not change the production SentenceData schema or ECP-MC model contracts yet.

## 4. Rights-class assignment

Tatoeba's official downloads page states that the export files are released under CC BY 2.0 FR, that some sentences are also available under CC0 1.0, and that many Japanese and English sentences are from the public-domain Tanaka Corpus.

Do not assign one universal license label to all records without retaining export membership and source lineage. At minimum, retain:
- export file name and checksum;
- whether the record occurs in the dedicated CC0 export;
- any documented Tanaka Corpus provenance;
- contributor identity and source URL;
- the attribution requirement applicable to the exact record.

For the first pilot, treat CC BY as the default export-level notice, record CC0 membership separately, and mark public-domain Tanaka lineage only when it can be established from source metadata. If the rights class cannot be determined, quarantine the row instead of guessing.

## 5. Import and filtering sequence

1. Download only Japanese sentence records and the translation-link file needed to identify English translations.
2. Record retrieval timestamp, export filename, file size and SHA-256 before parsing.
3. Parse tab-delimited rows using the official documented field order; do not assume comma-separated CSV semantics from the filename.
4. Preserve source IDs and exact text, including punctuation and Unicode code points.
5. Join Japanese sentence IDs to translation IDs; resolve the English sentence separately.
6. Keep all links, including multiple translations; do not collapse them to a single canonical English meaning.
7. Attach contributor, release and rights metadata.
8. Optionally join community reviews, but keep them as weak experimental evidence only.
9. Deduplicate for analysis using a derived key while retaining all original source IDs and contributors.
10. Run linguistic and pedagogical review before converting any record into a reviewed construction pattern.

## 6. How this can inform the game later

The useful outcome is not to show Tatoeba translations as the player's answer. Instead, source records can help researchers discover:
- alternative Japanese constructions that express related meanings;
- different sentence lengths and registers;
- vocabulary and particle patterns in attested examples;
- translation alignment that may suggest, but does not prove, semantic intent.

The game still needs its own intent/context layer. When no reliable dialogue context exists, store intent as absent or project-authored-and-reviewed; never fabricate a source speaker or scene.

For ECP-MC, each source sentence can be evidence attached to a future Pattern or Turn, but the current PatternEvidence implementation should continue to leave Grammar, Naturalness, Context, and Meaning Unverified unless a separate review process supplies appropriate evidence.

## 7. Explicit exclusions for the pilot

- No audio downloads or playback.
- No bulk ingestion from BCCWJ or CSJ.
- No raw JESC text import.
- No assumption that linked translations are equivalent accepted answers.
- No automatic Good/Acceptable/Needs improvement classification based on community review values.
- No production SentenceData schema change.
- No production Game Engine integration.

## 8. Official references

- Tatoeba downloads and documented export fields: https://tatoeba.org/en/downloads
- Tatoeba weekly export index: https://downloads.tatoeba.org/exports/
- Tatoeba reuse and text/audio license distinction: https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- Tatoeba attribution FAQ: https://en.wiki.tatoeba.org/articles/show/faq
- Tatoeba CC0 contribution limitations: https://en.wiki.tatoeba.org/articles/show/cc0-contributions
