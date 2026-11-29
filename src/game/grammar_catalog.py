"""Game-facing canonical IDs mapped to unchanged dataset Grammar Point labels."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GrammarPoint:
    canonical_id: str
    dataset_label: str
    display_name: str


GRAMMAR_POINTS = (
    GrammarPoint("n5.pattern.noun_copula", "NはNです", "Noun topic + polite copula"),
    GrammarPoint("n5.particle.no_modifier", "NのN", "Noun modifier with の"),
    GrammarPoint("n5.question.interrogative_word", "question words", "Interrogative word"),
    GrammarPoint("n5.pattern.time_object_predicate", "time + object + verb", "Time + object + predicate pattern"),
    GrammarPoint("n5.pattern.time_place_action", "time + place + action", "Time + place + action pattern"),
    GrammarPoint("n5.verb.imasu_existence", "います", "Polite existence verb (animate subject)"),
    GrammarPoint("n5.particle.ka_question", "か question", "Sentence-final question marker か"),
    GrammarPoint("n5.particle.ga_subject", "が particle", "Particle が: subject/existence use"),
    GrammarPoint("n5.demonstrative.kore_sore_are", "これ/それ/あれ", "Demonstrative pronouns: これ・それ・あれ"),
    GrammarPoint("n5.particle.de_action_location", "で particle", "Particle で: action location"),
    GrammarPoint("n5.particle.to_comitative", "と particle", "Particle と: comitative use"),
    GrammarPoint("n5.particle.ni_existence_location", "に particle", "Particle に: location of existence"),
    GrammarPoint("n5.particle.e_direction", "へ particle", "Particle へ: direction/destination"),
    GrammarPoint("n5.verb.mashita_past_affirmative", "ました past", "Polite affirmative past form"),
    GrammarPoint("n5.verb.masu_nonpast_affirmative", "ます form", "Polite non-past affirmative form"),
    GrammarPoint("n5.verb.masen_nonpast_negative", "ません negative", "Polite non-past negative form"),
    GrammarPoint("n5.particle.wo_object", "を particle", "Particle を: direct object"),
)

BY_ID = {point.canonical_id: point for point in GRAMMAR_POINTS}
BY_DATASET_LABEL = {point.dataset_label: point for point in GRAMMAR_POINTS}

if len(BY_ID) != len(GRAMMAR_POINTS) or len(BY_DATASET_LABEL) != len(GRAMMAR_POINTS):
    raise RuntimeError("Grammar catalog IDs and dataset labels must be unique")

