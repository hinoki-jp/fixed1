from __future__ import annotations

import unittest

from src.game.motion_telemetry import MotionTelemetryError, build_motion_telemetry


class MotionTelemetryTests(unittest.TestCase):
    def test_summarizes_direction_outcomes_token_lifecycle_and_collection(self):
        events = [
            {
                "action": "game_started",
                "state": {
                    "active_token": {"token_id": "t1", "text": "学校", "cell": [0, 0]},
                    "active_token_age_seconds": 0,
                },
                "details": {"initial_token_id": "t1", "initial_token": "学校"},
            },
            {
                "action": "automatic_second",
                "state": {
                    "active_token": {"token_id": "t1", "text": "学校", "cell": [1, 0]},
                    "active_token_age_seconds": 1,
                },
                "details": {
                    "motion_outcome": "MOVED", "motion_direction": "right",
                    "motion_token_id": "t1", "motion_from_cell": [0, 0],
                    "motion_to_cell": [1, 0], "preferred_axis": "VERTICAL",
                },
            },
            {
                "action": "automatic_second",
                "state": {
                    "active_token": {"token_id": "t1", "text": "学校", "cell": [1, 0]},
                    "active_token_age_seconds": 2,
                },
                "details": {
                    "motion_outcome": "BLOCKED_BY_PLAYER", "motion_direction": "down",
                    "motion_token_id": "t1", "motion_from_cell": [1, 0],
                    "motion_to_cell": [1, 1], "preferred_axis": "VERTICAL",
                },
            },
            {
                "action": "player_move",
                "state": {"active_token": None, "active_token_age_seconds": 0},
                "details": {
                    "collected_token_ids": ["t1"], "collected_texts": ["学校"],
                    "collected_active_duration_seconds": 2,
                },
            },
            {
                "action": "automatic_second",
                "state": {"active_token": None, "active_token_age_seconds": 0},
                "details": {
                    "spawned_token_id": "t2", "spawned_text": "明日",
                    "motion_outcome": "EXITED_WORLD", "motion_direction": "left",
                    "motion_token_id": "t2", "motion_from_cell": [0, 3],
                    "motion_to_cell": [-1, 3], "motion_active_duration_seconds": 7,
                    "preferred_axis": "VERTICAL",
                },
            },
            {
                "action": "automatic_second",
                "state": {"active_token": None, "active_token_age_seconds": 0},
                "details": {
                    "spawned_token_id": "t3", "spawned_text": "行きます",
                    "expired_token_id": "t3", "expired_token_age_seconds": 30,
                },
            },
        ]

        result = build_motion_telemetry(events)
        self.assertEqual(result["preferred_axis"], "VERTICAL")
        self.assertEqual(result["direction_selection_counts"], {
            "up": 0, "down": 1, "left": 1, "right": 1,
        })
        self.assertEqual(result["in_bounds_moves"], 1)
        self.assertEqual(result["q29_blocked_moves"], 1)
        self.assertEqual(result["q5_world_exits"], [{
            "token_id": "t2", "direction": "left", "prior_cell": [0, 3],
        }])
        self.assertEqual(result["player_walk_over_collections"], 1)
        by_id = {item["token_id"]: item for item in result["tokens"]}
        self.assertEqual(by_id["t1"]["terminal_outcome"], "COLLECTED")
        self.assertEqual(by_id["t1"]["active_duration_seconds"], 2)
        self.assertEqual(by_id["t1"]["movement_events"], 2)
        self.assertEqual(by_id["t2"]["terminal_outcome"], "WORLD_EXIT")
        self.assertEqual(by_id["t2"]["active_duration_seconds"], 7)
        self.assertEqual(by_id["t3"]["terminal_outcome"], "EXPIRED")
        self.assertEqual(by_id["t3"]["active_duration_seconds"], 30)

    def test_empty_event_log_returns_zeroed_summary(self):
        self.assertEqual(build_motion_telemetry([]), {
            "preferred_axis": None,
            "direction_selection_counts": {"up": 0, "down": 0, "left": 0, "right": 0},
            "in_bounds_moves": 0,
            "q29_blocked_moves": 0,
            "q5_world_exits": [],
            "player_walk_over_collections": 0,
            "tokens": [],
        })

    def test_rejects_invalid_movement_direction(self):
        with self.assertRaises(MotionTelemetryError):
            build_motion_telemetry([{
                "action": "automatic_second",
                "state": {"active_token": None},
                "details": {
                    "motion_outcome": "MOVED", "motion_token_id": "t1",
                    "motion_direction": "diagonal",
                },
            }])

    def test_rejects_non_mapping_event(self):
        with self.assertRaises(MotionTelemetryError):
            build_motion_telemetry(["not-an-event"])


if __name__ == "__main__":
    unittest.main()
