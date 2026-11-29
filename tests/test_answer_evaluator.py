import unittest

from src.game.answer_evaluator import AnswerEvaluator
from src.game.game_tile import GameTile


class AnswerEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.evaluator = AnswerEvaluator()
        self.tiles = {
            "a": GameTile("a", "私は", "chunk", 0, 0),
            "comma": GameTile("comma", "、", "punctuation", 1, 0),
            "b": GameTile("b", "学生です", "chunk", 2, 1),
            "period": GameTile("period", "。", "punctuation", 3, 1),
        }
        self.expected = ("a", "comma", "b", "period")

    def test_accepts_exact_answer(self):
        result = self.evaluator.evaluate(self.expected, self.expected, self.tiles)
        self.assertTrue(result.is_correct)
        self.assertIsNone(result.reason)
        self.assertEqual(result.assembled_text, "私は、学生です。")

    def test_rejects_incorrect_order(self):
        result = self.evaluator.evaluate(self.expected, ("b", "a", "comma", "period"), self.tiles)
        self.assertFalse(result.is_correct)
        self.assertEqual(result.reason, "incorrect_order")

    def test_rejects_missing_tile(self):
        result = self.evaluator.evaluate(self.expected, ("a", "comma", "period"), self.tiles)
        self.assertEqual(result.reason, "missing_tile")

    def test_rejects_duplicate_tile_id(self):
        result = self.evaluator.evaluate(self.expected, ("a", "a", "comma", "b", "period"), self.tiles)
        self.assertEqual(result.reason, "duplicate_tile")

    def test_rejects_unknown_tile_id(self):
        result = self.evaluator.evaluate(self.expected, ("a", "comma", "missing", "period"), self.tiles)
        self.assertEqual(result.reason, "unknown_tile")

    def test_rejects_incorrect_punctuation_position(self):
        result = self.evaluator.evaluate(self.expected, ("a", "b", "comma", "period"), self.tiles)
        self.assertFalse(result.is_correct)
        self.assertEqual(result.reason, "incorrect_order")


if __name__ == "__main__":
    unittest.main()
