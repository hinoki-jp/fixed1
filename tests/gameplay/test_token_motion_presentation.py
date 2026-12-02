from __future__ import annotations

import unittest
from datetime import datetime

from src.game.token_motion_presentation import (
    TokenMotionPresentationError,
    build_token_motion_frame,
)


class TokenMotionPresentationTests(unittest.TestCase):
    NOW = int(datetime.fromisoformat("2026-12-02T12:00:00+00:00").timestamp() * 1000)

    def event(self, outcome="MOVED", token_id="t1", from_cell=(0, 1), to_cell=(1, 1)):
        return {
            "at": "2026-12-02T11:59:59.800000+00:00",
            "details": {
                "motion_outcome": outcome,
                "motion_token_id": token_id,
                "motion_token_text": "学校",
                "motion_from_cell": list(from_cell),
                "motion_to_cell": list(to_cell),
            },
        }

    def test_active_token_move_returns_interpolation_frame(self):
        frame = build_token_motion_frame([self.event()], "t1", self.NOW)
        self.assertEqual(frame, {
            "token_id": "t1",
            "text": "学校",
            "from_cell": [0, 1],
            "to_cell": [1, 1],
            "started_at_epoch_ms": self.NOW - 200,
            "duration_ms": 450,
            "outcome": "MOVED",
        })

    def test_completed_animation_returns_no_frame(self):
        self.assertIsNone(build_token_motion_frame(
            [self.event()], "t1", self.NOW + 500
        ))

    def test_stale_token_move_is_not_animated_after_replacement(self):
        self.assertIsNone(build_token_motion_frame(
            [self.event(token_id="old")], "new", self.NOW
        ))

    def test_q29_block_does_not_animate_or_reuse_previous_move(self):
        events = [
            self.event(),
            self.event(
                outcome="BLOCKED_BY_PLAYER",
                from_cell=(1, 1),
                to_cell=(2, 1),
            ),
        ]
        self.assertIsNone(build_token_motion_frame(events, "t1", self.NOW))

    def test_q5_exit_animates_only_when_no_active_replacement_exists(self):
        event = self.event(
            outcome="EXITED_WORLD",
            from_cell=(4, 2),
            to_cell=(5, 2),
        )
        frame = build_token_motion_frame([event], None, self.NOW)
        self.assertEqual(frame["outcome"], "EXITED_WORLD")
        self.assertEqual(frame["to_cell"], [5, 2])
        self.assertIsNone(build_token_motion_frame([event], "replacement", self.NOW))

    def test_no_motion_event_returns_no_frame(self):
        self.assertIsNone(build_token_motion_frame([], "t1", self.NOW))

    def test_rejects_timezone_free_timestamp(self):
        event = self.event()
        event["at"] = "2026-12-02T12:00:00"
        with self.assertRaises(TokenMotionPresentationError):
            build_token_motion_frame([event], "t1", self.NOW)

    def test_rejects_invalid_cell_coordinates(self):
        event = self.event()
        event["details"]["motion_to_cell"] = [1, True]
        with self.assertRaises(TokenMotionPresentationError):
            build_token_motion_frame([event], "t1", self.NOW)

    def test_rejects_invalid_clock_values(self):
        with self.assertRaises(TokenMotionPresentationError):
            build_token_motion_frame([], "t1", -1)
        with self.assertRaises(TokenMotionPresentationError):
            build_token_motion_frame([], "t1", self.NOW, 0)


if __name__ == "__main__":
    unittest.main()
