# Grammar Standardization Proposal

## Purpose and guardrails

This is an audit and proposal only. It does not rename labels in the dataset, change SentenceData Schema v2, or add runtime alias resolution. The canonical names and IDs below are proposed identifiers for a later, reviewed catalog. Keep each existing label as an input alias during any future migration so current records and generator filters continue to work.

## Facts from the current project

- `data/sentences/n5_fixed.json` contains 12 records. Every record has `level: N5` and `sentence_type: fixed`.
- The dataset uses 17 distinct Grammar Point labels, with 31 total label-to-sentence assignments. Counts below are the number of records containing each label; a record may count toward multiple labels.
- The current dataset stores labels as free-form strings. `sentence_validator.py` has an allowlist based on those strings; it does not decide whether a label is grammatically correct.
- No labels were changed as part of this audit.

## Label inventory and proposed catalog

All levels below mean **N5 in this dataset**. This reflects the data fields, not independent certification against an official JLPT syllabus. The existing spelling is listed as an alias to preserve compatibility.

| Existing label | Count | Proposed canonical name | Proposed canonical ID | Alias to preserve | Proposed scope | Human review |
|---|---:|---|---|---|---|---|
| `NはNです` | 3 | Noun topic + polite copula | `n5.pattern.noun_copula` | `NはNです` | Polite nominal assertion/classification in the examples. | Confirm whether this label means only affirmative `NはNです` or also questions/negation. |
| `NのN` | 1 | Noun modifier with の | `n5.particle.no_modifier` | `NのN` | Connects one noun to a following noun; the example expresses possession. | Confirm whether the intended scope includes broader association and material/attribute uses. |
| `question words` | 1 | Interrogative word | `n5.question.interrogative_word` | `question words` | Applied to `何` in an information question. | Decide whether this belongs in Grammar Points or a separate question-word vocabulary tag. |
| `time + object + verb` | 1 | Time + object + predicate pattern | `n5.pattern.time_object_predicate` | `time + object + verb` | Describes the order in `毎日日本語を勉強します`. | Confirm that this is an intentional word-order target rather than a sentence note. |
| `time + place + action` | 1 | Time + place + action pattern | `n5.pattern.time_place_action` | `time + place + action` | Describes part of the order in the long daily-life example. | High priority: the sentence also contains a topic, comitative phrase, object, and past predicate, so the exact target is unclear. |
| `います` | 1 | Polite existence verb (animate subject) | `n5.verb.imasu_existence` | `います` | Existence of an animate entity, as in `猫が部屋にいます`. | Decide whether this identifies a verb/form or a grammar construction; confirm coverage beyond this one example. |
| `か question` | 1 | Sentence-final question marker か | `n5.particle.ka_question` | `か question` | Polite question ending in `か`. | Confirm whether this should be distinct from the broader “question words” label. |
| `が particle` | 1 | Particle が: subject/existence use | `n5.particle.ga_subject` | `が particle` | Marks `猫` in the existence sentence. | が has several functions; confirm the intended function and avoid using this ID for every が occurrence. |
| `これ/それ/あれ` | 1 | Demonstrative pronouns: これ・それ・あれ | `n5.demonstrative.kore_sore_are` | `これ/それ/あれ` | Demonstrative reference; only `これ` appears in this record. | Confirm whether the label is meant to teach all three forms despite one example. |
| `で particle` | 2 | Particle で: action location | `n5.particle.de_action_location` | `で particle` | Marks the place where studying/eating takes place in the examples. | Confirm whether other uses of で require separate IDs. |
| `と particle` | 3 | Particle と: comitative use | `n5.particle.to_comitative` | `と particle` | Marks a companion (`友達と`) in all current examples. | Confirm whether coordination (“and”) should use a different ID. |
| `に particle` | 1 | Particle に: location of existence | `n5.particle.ni_existence_location` | `に particle` | Marks the location where the cat exists. | Confirm that destination/time uses of に will be separate labels. |
| `へ particle` | 1 | Particle へ: direction/destination | `n5.particle.e_direction` | `へ particle` | Marks direction toward Japan in the travel example. | Confirm whether a human-facing name should say “direction” or “destination.” |
| `ました past` | 3 | Polite affirmative past form | `n5.verb.mashita_past_affirmative` | `ました past` | Past affirmative predicates ending in ました. | Confirm whether the target is verb conjugation only or all polite predicates. |
| `ます form` | 2 | Polite non-past affirmative form | `n5.verb.masu_nonpast_affirmative` | `ます form` | Non-past affirmative predicates ending in ます. | Confirm how habitual and future readings should be described for learners. |
| `ません negative` | 1 | Polite non-past negative form | `n5.verb.masen_nonpast_negative` | `ません negative` | Negative predicate ending in ません. | Confirm whether this is limited to verbs and how adjectives/copulas are catalogued. |
| `を particle` | 7 | Particle を: direct object | `n5.particle.wo_object` | `を particle` | Marks the object in the current food, study, and movie examples. | Confirm whether movement-path uses of を need another ID later. |

## Human review before adopting IDs

1. Confirm the boundary between grammar constructions, inflection forms, vocabulary categories, and sentence-order notes. This especially affects `question words`, `これ/それ/あれ`, `います`, and the two `time + …` labels.
2. Review polysemous particles before treating a proposed ID as universal. Current evidence for が, に, と, で, へ, and を is limited to the uses shown in this small dataset.
3. Approve display names and IDs with a Japanese instructor or trusted grammar reference. The IDs are stable naming proposals, not claims that the current dataset has already been pedagogically validated.
4. If adopted, add an explicit migration table from each original string to its approved ID. Continue accepting the original strings while old datasets and generator requests may still contain them.

## Compatibility approach (proposal)

- Leave all 17 strings in Schema v2 dataset records unchanged for now.
- Store approved IDs in a separate catalog/adapter in a future implementation; do not silently rewrite saved records.
- During a later migration, support both old labels and canonical IDs at the boundary, and measure/resolve collisions before deprecating an alias.
- Do not make the Sentence Engine depend on Dictionary entries to interpret Grammar Points.

