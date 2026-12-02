# ECP-MC Short Article Length Policy v1.0

**Policy ID:** ECP-MC-SHORT-ARTICLE-LENGTH  
**Version:** 1.0  
**Owner decision date:** 2026-12-03  
**Status:** OWNER-APPROVED POLICY VALUE — runtime enforcement implemented and CI-verified on 2026-12-03  
**Applies to:** ECP-MC-3E Short Article  
**Normative unit:** Unicode extended grapheme clusters

## 1. Decision

A Short Article must contain **no more than 400 characters**, operationally counted as no more than **400 Unicode extended grapheme clusters** in its plain-text article body.

The maximum is inclusive: 400 passes; 401 fails.

## 2. Counting rules

1. Count the complete plain-text body of the Short Article.
2. Count Japanese characters, Latin letters, digits, punctuation, symbols, spaces and line breaks.
3. Count each Unicode extended grapheme cluster as one character unit. A visible character composed of multiple Unicode code points (for example, a base character plus combining marks) counts as one grapheme cluster.
4. Do not count Markdown syntax, UI decoration, article metadata, IDs, headings generated only by the display layer, or editorial notes that are not part of the article body.
5. Do not silently truncate, rewrite, omit or compress content to meet the limit.
6. The policy is applied to the assembled Short Article body, not independently to each Section or Paragraph.

## 3. Expected outcomes

| Plain-text body length | Expected result |
|---:|---|
| 250 grapheme clusters | PASS |
| 400 grapheme clusters | PASS |
| 401 grapheme clusters | FAIL with `LENGTH_LIMIT_EXCEEDED` |

A failure must report the measured length, maximum (400), counting unit and policy version. It must preserve the candidate for review rather than silently modifying it.

## 4. Capability and integration contract

**What the policy enables:** It gives Editorial Brief validation, Short Article composition and acceptance tests one stable, versioned maximum length.

**Expected input → output:** A Short Article body containing 400 grapheme clusters → accepted by the length check; a body containing 401 → `LENGTH_LIMIT_EXCEEDED`.

**System integration:** Editorial Brief declares this policy ID/version → Short Article Composer measures the assembled body using the defined grapheme-cluster unit → Acceptance Tests verify the 400/401 boundary. Any downstream internal Engine/Adapter receiving the Article must preserve the policy ID/version and measured-length metadata when those fields are part of the exchange contract.

**Verified implementation status (2026-12-03):** `ShortArticleComposer` measures the assembled plain-text body with the pinned `segment_graphemes` adapter (Unicode EGC segmentation) and rejects values above 400 with `LENGTH_LIMIT_EXCEEDED`. The exception retains the unmodified ShortArticle candidate, measured count, maximum, counting unit and policy version. CI tests verified 400 EGC → PASS, 401 EGC → FAIL with the original 401-cluster body preserved, and a base character plus combining mark → one EGC. These tests passed as part of the 282-test ECP-MC Research Core run on commit `934faacfdc7d2b8d03f65735b11ec36bda938940`. The policy still does not establish factual, linguistic, human-review or publication approval.

## 5. Change control

- The maximum is 400 grapheme clusters for v1.0.
- Any change requires a new policy version and explicit Project Owner decision.
- A policy version used by an Article must be stored in its Editorial Brief and Transformation Record.
- Existing Article revisions must retain the policy version under which they were created; a new policy must not silently rewrite historical records.

## 6. Scope and limitations

This policy defines length only. It does not establish source eligibility, factual accuracy, linguistic quality, review approval, publication permission or player-facing eligibility. The source/provenance and review gates remain independent.
