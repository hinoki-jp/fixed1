import random
import unittest

from src.chunking import Chunk, ChunkingResult
from src.game.challenge_manager import ChallengeManager, NoAvailableChallengeError
from src.game.grammar_catalog import GRAMMAR_POINTS
from src.sentence_generator import SentenceGenerator
from src.sentence_model import SentenceData
from src.sentence_repository import CuratedSentenceSource


class TestChunker:
    strategy = "ginza"

    def chunk(self, sentence):
        core = sentence.rstrip("。？！?!")
        punctuation = sentence[len(core):]
        return ChunkingResult(sentence, self.strategy,
                              (Chunk(core, punctuation, 0, len(sentence)),))


class MemorySource:
    def __init__(self, records):
        self.records = records

    def load(self):
        return list(self.records)


class ChallengeManagerTests(unittest.TestCase):
    def setUp(self):
        generator = SentenceGenerator(CuratedSentenceSource(), TestChunker(), rng=random.Random(5))
        self.manager = ChallengeManager(generator, rng=random.Random(6))

    def test_creates_n5_fixed_challenge_from_existing_dataset(self):
        challenge = self.manager.next_challenge()
        self.assertEqual(challenge.sentence_data.level, "N5")
        self.assertEqual(challenge.sentence_data.sentence_type, "fixed")
        self.assertEqual(challenge.sentence_data.to_dict()["schema_version"], 2)
        self.assertTrue(challenge.sentence_data.chunks)
        self.assertEqual(challenge.tile_set.reconstruct_answer_key(), challenge.sentence_data.sentence)

    def test_filters_by_existing_label_and_preserves_translation_and_labels(self):
        challenge = self.manager.next_challenge("NはNです")
        self.assertIn("NはNです", challenge.sentence_data.grammar_points)
        self.assertTrue(challenge.sentence_data.translation)
        self.assertEqual(challenge.sentence_data.source, "curated_n5_v1")

    def test_returns_only_original_dataset_labels_as_filter_options(self):
        options = self.manager.available_grammar_labels()
        self.assertEqual(len(options), 17)
        self.assertIn("を particle", options)
        self.assertNotIn("n5.particle.wo_object", options)

    def test_catalog_uses_all_approved_canonical_ids(self):
        self.assertEqual(len(GRAMMAR_POINTS), 17)
        self.assertEqual(len({point.canonical_id for point in GRAMMAR_POINTS}), 17)
        self.assertEqual(len({point.dataset_label for point in GRAMMAR_POINTS}), 17)
        self.assertEqual(
            {point.canonical_id for point in GRAMMAR_POINTS},
            {
                "n5.pattern.noun_copula", "n5.particle.no_modifier",
                "n5.question.interrogative_word", "n5.pattern.time_object_predicate",
                "n5.pattern.time_place_action", "n5.verb.imasu_existence",
                "n5.particle.ka_question", "n5.particle.ga_subject",
                "n5.demonstrative.kore_sore_are", "n5.particle.de_action_location",
                "n5.particle.to_comitative", "n5.particle.ni_existence_location",
                "n5.particle.e_direction", "n5.verb.mashita_past_affirmative",
                "n5.verb.masu_nonpast_affirmative", "n5.verb.masen_nonpast_negative",
                "n5.particle.wo_object",
            },
        )

    def test_handles_missing_label_and_exhausted_matches(self):
        with self.assertRaises(NoAvailableChallengeError):
            self.manager.next_challenge("not an approved label")

        self.manager.reset()
        for _ in range(3):
            self.manager.next_challenge("NはNです")
        with self.assertRaisesRegex(NoAvailableChallengeError, "No more unused"):
            self.manager.next_challenge("NはNです")

    def test_handles_known_filter_with_no_matching_candidate(self):
        record = SentenceData(sentence="私は学生です。", level="N5", source="test",
                              grammar_points=("NはNです",))
        generator = SentenceGenerator(MemorySource([record]), TestChunker())
        manager = ChallengeManager(generator, rng=random.Random(1))
        with self.assertRaisesRegex(NoAvailableChallengeError, "No N5 sentence matches"):
            manager.next_challenge("NのN")

    def test_does_not_repeat_a_sentence_within_session(self):
        challenges = [self.manager.next_challenge("NはNです") for _ in range(3)]
        self.assertEqual(len({item.sentence_data.sentence for item in challenges}), 3)


if __name__ == "__main__":
    unittest.main()
