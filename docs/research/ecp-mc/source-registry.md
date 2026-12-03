# ECP-MC Source Registry

Last reviewed: 2026-12-04

## 1. Purpose

This registry evaluates sources that may support a Japanese example corpus for sentence-building research. The target is not merely a large collection of isolated sentences. Useful data must eventually support Japanese text with stable provenance; author attribution; translation relationships without assuming exact semantic equivalence; sentence- and turn-level context; explicit or reviewable speaker intent; multiple valid constructions for the same intent; and independent review evidence for Grammar, Naturalness, Context, and Meaning.

This is a research registry, not a permission grant. Public search or download does not automatically permit redistribution, commercial use, model training, or inclusion in a shipped application.

## 2. Candidate source register

| Source | What it offers | Potential ECP-MC value | Access / rights evidence | Current disposition |
|---|---|---|---|---|
| Tatoeba | Community-contributed multilingual sentences and translations | Useful seed source for short sentence pairs; source sentence and translation IDs can support traceability. May contain varied quality and weak/disconnected context. | Tatoeba's download page says the exports are released under CC BY 2.0 FR, that a subset of sentences is also available under CC0 1.0, and that many Japanese and English sentences originate in the public-domain Tanaka Corpus. The exact source/license class must therefore be retained at record level where available. Audio has separate, per-contributor licensing. | PILOT CANDIDATE — TEXT ONLY. Preserve sentence ID, author, language, translation link and attribution. Exclude audio unless its individual license is separately recorded. |
| JESC | About 2.8 million Japanese-English subtitle phrase pairs; colloquial and narrative language | Potentially useful for colloquial language, conversational phrasing, and translation-pair research. Subtitle fragments may lack scene context and may be difficult to map to speaker intent. | Stanford's project page says the data are released under a Creative Commons license, but the inspected page does not identify the exact license version or establish rights in the underlying subtitle material. | RESEARCH ONLY / HOLD. Do not import or redistribute corpus text until exact license, source rights, attribution, and redistribution conditions are established from the release and its provenance. |
| BCCWJ1 / BCCWJ | Balanced contemporary written Japanese across books, magazines, newspapers, reports, blogs, forums, textbooks and legal texts; morphological and structural annotations | Strong reference for written Japanese usage, register, genre and frequency/context checks. Less suitable as a direct source for casual dialogue or player intent. | NINJAL provides free Shonagon search with limited snippets; Chunagon and paid data require contracts. Commercial use is considered individually. Paid corpus data cannot be redistributed. | REFERENCE / VALIDATION ONLY. Use permitted online search and short contextual evidence. Do not bulk-extract, embed or redistribute corpus data under the current access basis. |
| CSJ | Large spontaneous-speech corpus with transcription and speech-related annotations | Valuable reference for spoken Japanese, disfluency, spoken register, prosody and conversational features. | NINJAL provides online and paid access routes; commercial use is individually handled. | REFERENCE / VALIDATION ONLY. Use official permitted access. No bulk import or redistribution without a suitable agreement. |
| First-party curated examples | Examples authored specifically for this project, with documented intent, context and review | Best fit for controlled game scenarios, accepted constructions, learner level, and review of all four evaluation dimensions. | Project-created text can be controlled directly; ensure examples are genuinely original and do not copy source sentences. | PREFERRED GAME-SEED SOURCE. Keep provenance as project-authored and maintain reviewer evidence. |

## 3. Source-specific notes

### 3.1 Tatoeba — first pilot candidate

Official download guidance says export files are released under CC BY 2.0 FR, that some sentences are also available under CC0 1.0, and that many Japanese and English sentences are from the public-domain Tanaka Corpus. Tatoeba's reuse guidance requires attribution for CC BY text; the download page also lists a separate CC0 export. Do not assume every Japanese row is public domain or CC0. Audio licensing is separate and varies by contributor.

For each pilot record, preserve at minimum:
- source name = Tatoeba;
- source sentence ID and language;
- source author username (or exact author field supplied by the dataset);
- source URL or stable reference;
- license ID = CC-BY-2.0-FR only when the record is covered by the stated default license;
- attribution text;
- translation sentence ID and translation author/license where available;
- retrieval date and dataset release/snapshot.

Do not infer that an English translation is an exact meaning-equivalent or that the pair expresses a complete dialogue intent. Keep the relation as a translation relation and review semantic alignment separately. Filter or flag sentences that need correction, are unnatural, incomplete, or context-poor.

### 3.2 JESC — useful linguistic domain, unresolved reuse basis

JESC is described as a large Japanese-English subtitle corpus and includes casual language and colloquialisms. However, the inspected project description only says “Creative Commons (CC) license” without specifying the exact version. It also says the data were created by crawling movie and television subtitles.

Before use, inspect the exact downloaded release and repository for an explicit license identifier and full text; license scope; upstream source and rights information; attribution and share-alike/non-commercial conditions; and redistribution/commercial permissions.

Until those checks are documented, keep JESC as a research reference only. Do not place raw JESC text in the game dataset.

### 3.3 BCCWJ — strong written-language reference, not an open dump

BCCWJ1 covers many written registers and contains morphological and structural information. Shonagon is available without registration and provides limited context; Chunagon and the paid edition require a usage contract. NINJAL states commercial use is considered individually. The paid data cannot be redistributed.

BCCWJ is valuable for checking whether a written expression appears in a particular genre or context, but it is not a practical bulk seed corpus under the current access model.

### 3.4 CSJ — spoken-language reference under controlled access

CSJ is relevant for spoken Japanese, including transcription and prosodic information. NINJAL offers online and offline access routes, and commercial use is handled individually. Use it as a reference source unless an agreement explicitly covers the intended downstream use.

## 4. Data suitability is separate from license suitability

Assess each candidate on two independent axes:
- Rights/access: can this exact item be accessed, stored, transformed, displayed, and redistributed for the intended purpose?
- Linguistic/game suitability: does it represent a complete and useful Japanese construction, with enough context to infer intent and judge naturalness?

A permissive license does not make a sentence linguistically correct. A linguistically excellent example does not make its source license permissive.

## 5. Pilot recommendation

The official weekly export index exposes separate files including sentences_detailed, sentences_CC0, links, tags, users_sentences, and sentences_with_audio. The official downloads page documents sentence rows as Sentence ID, language code, and text; detailed rows also include username and date metadata; translation links map a sentence ID to a translation ID. The export index inspected on 2026-12-04 showed a 2026-11-28 snapshot. These files provide the provenance and linkage needed for a small pilot, but the license class and source lineage must remain explicit.

Start a small Tatoeba text-only pilot, but do not treat its sentences as approved game answers automatically.

1. Obtain official text sentence and translation files.
2. Record exact release date/version and file checksums.
3. Parse sentence IDs, language IDs, text, author IDs, and translation links.
4. Keep original source text unchanged.
5. Attach attribution and license metadata at record level.
6. Filter Japanese-English pairs and detect duplicates without deleting provenance.
7. Flag incomplete, low-quality, or context-poor examples for review.
8. Add project-authored intent/context only when a reviewer can support it; do not fabricate intent from translation alone.
9. Create reviewed construction patterns and alternatives as separate records, preserving source evidence links.
10. Keep all four language evaluation dimensions Unverified until the relevant evidence has actually been reviewed.

## 6. Official references
- Tatoeba, Using the Tatoeba Corpus for Your Own Projects: https://en.wiki.tatoeba.org/articles/show/using-the-tatoeba-corpus
- Tatoeba FAQ (text attribution and audio license distinction): https://en.wiki.tatoeba.org/articles/show/faq
- Tatoeba CC0 contributions (CC0 is opt-in and limited to original sentences): https://en.wiki.tatoeba.org/articles/show/cc0-contributions
- Stanford, JESC: https://nlp.stanford.edu/projects/jesc/
- NINJAL, BCCWJ summary: https://clrd.ninjal.ac.jp/bccwj/en/index.html
- NINJAL, BCCWJ access: https://clrd.ninjal.ac.jp/bccwj/en/subscription.html
- NINJAL, BCCWJ paid edition restrictions: https://clrd.ninjal.ac.jp/bccwj/en/dvd-index.html
- NINJAL, CSJ overview: https://clrd.ninjal.ac.jp/csj/en/
- NINJAL, CSJ usage fees: https://clrd.ninjal.ac.jp/csj/en/fee.html

## 7. Open research questions
- Verify the exact license and provenance files shipped with the current JESC release.
- Identify additional Japanese sources with explicit item-level licensing and enough conversational context.
- Determine whether a source contains stable speaker, dialogue, turn, or scene identifiers.
- Define a reproducible quality-review protocol for sentence completeness, naturalness, and translation alignment.
- Evaluate whether source data can be transformed into abstract linguistic evidence without retaining or redistributing protected expression.
