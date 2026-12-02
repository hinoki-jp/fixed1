import unittest
from dataclasses import replace

from research.ecp_mc.dependency_tracker import (
    DependencyStatus, add_dependency, add_dependency_node, create_dependency_state,
    invalidate_dependents, resolve_stale_node,
)


class DependencyTrackerTests(unittest.TestCase):
    def _graph(self):
        state = create_dependency_state(("source", "affected-a", "affected-b", "unrelated"))
        state = add_dependency(state, "source", "affected-a", expected_revision=0)
        state = add_dependency(state, "affected-a", "affected-b", expected_revision=1)
        return state

    def test_dependency_nodes_can_be_added_after_history_at_the_current_revision(self):
        state = create_dependency_state(("turn-1",))
        state = add_dependency_node(state, "turn-2", expected_revision=0)
        state = invalidate_dependents(
            state, ("turn-1",), expected_revision=1, impact_known=True,
        )
        state = add_dependency_node(state, "turn-3", expected_revision=2)
        self.assertEqual(
            tuple(item.node_id for item in state.statuses),
            ("turn-1", "turn-2", "turn-3"),
        )
        self.assertEqual(len(state.history), 1)

    def test_dependency_status_must_match_immutable_audit_history(self):
        state = create_dependency_state(("node",))
        with self.assertRaises(ValueError):
            replace(state, statuses=(DependencyStatus("node", status="STALE"),))
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        stale_statuses = tuple(
            replace(item, revision=1) if item.node_id == "affected-a" else item
            for item in state.statuses
        )
        with self.assertRaises(ValueError):
            replace(state, statuses=stale_statuses)

    def test_only_transitive_dependents_are_invalidated(self):
        state = self._graph()
        result = invalidate_dependents(state, ("source",), expected_revision=2)
        statuses = {item.node_id: item.status for item in result.statuses}
        self.assertEqual(statuses["source"], "FRESH")
        self.assertEqual(statuses["affected-a"], "STALE")
        self.assertEqual(statuses["affected-b"], "STALE")
        self.assertEqual(statuses["unrelated"], "FRESH")
        self.assertEqual(result.history[-1].invalidated_node_ids, ("affected-a", "affected-b"))
        self.assertEqual(
            result.history[-1].prior_statuses,
            (("affected-a", "FRESH", 1), ("affected-b", "FRESH", 1)),
        )

    def test_uncertain_impact_requires_review_without_global_staleness(self):
        state = self._graph()
        result = invalidate_dependents(
            state, ("source",), expected_revision=2, impact_known=False
        )
        statuses = {item.node_id: item.status for item in result.statuses}
        self.assertEqual(statuses["affected-a"], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses["affected-b"], "STALE_REVIEW_REQUIRED")
        self.assertEqual(statuses["unrelated"], "FRESH")
        self.assertEqual(result.history[-1].invalidated_node_ids, ())

    def test_stale_resolution_requires_human_reviewer_and_evidence(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        with self.assertRaises(ValueError):
            resolve_stale_node(
                state, "affected-a", expected_revision=3, reviewer_id="", evidence_refs=()
            )
        result = resolve_stale_node(
            state, "affected-a", expected_revision=3,
            reviewer_id="reviewer-1", evidence_refs=("review:case-1",),
        )
        status = next(item for item in result.statuses if item.node_id == "affected-a")
        self.assertEqual(status.status, "FRESH")
        self.assertIn("HUMAN_REVIEWED", status.reason)
        self.assertEqual(result.review_history[-1].prior_status, "STALE")
        self.assertEqual(result.review_history[-1].evidence_refs, ("review:case-1",))

    def test_cannot_add_dependency_edges_to_stale_nodes(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        with self.assertRaises(ValueError):
            add_dependency(state, "affected-a", "unrelated", expected_revision=3)

    def test_downstream_stale_node_waits_for_upstream_review(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        with self.assertRaises(ValueError):
            resolve_stale_node(
                state, "affected-b", expected_revision=3,
                reviewer_id="reviewer-1", evidence_refs=("review:b",),
            )
        state = resolve_stale_node(
            state, "affected-a", expected_revision=3,
            reviewer_id="reviewer-1", evidence_refs=("review:a",),
        )
        state = resolve_stale_node(
            state, "affected-b", expected_revision=4,
            reviewer_id="reviewer-1", evidence_refs=("review:b",),
        )
        statuses = {item.node_id: item.status for item in state.statuses}
        self.assertEqual(statuses["affected-a"], "FRESH")
        self.assertEqual(statuses["affected-b"], "FRESH")

    def test_dependency_topology_can_extend_after_all_prior_stale_nodes_are_reviewed(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        state = resolve_stale_node(
            state, "affected-a", expected_revision=3,
            reviewer_id="reviewer-1", evidence_refs=("review:a",),
        )
        state = resolve_stale_node(
            state, "affected-b", expected_revision=4,
            reviewer_id="reviewer-1", evidence_refs=("review:b",),
        )
        state = add_dependency_node(state, "new-turn", expected_revision=5)
        state = add_dependency(
            state, "unrelated", "new-turn", expected_revision=6,
        )
        self.assertEqual(len(state.history), 1)
        self.assertEqual(
            {(edge.source_id, edge.dependent_id) for edge in state.edges},
            {
                ("source", "affected-a"),
                ("affected-a", "affected-b"),
                ("unrelated", "new-turn"),
            },
        )

    def test_stale_node_cannot_be_used_as_a_new_change_source_before_review(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        with self.assertRaises(ValueError):
            invalidate_dependents(state, ("affected-a",), expected_revision=3)

    def test_overlapping_invalidation_waits_for_existing_stale_dependents(self):
        state = self._graph()
        state = invalidate_dependents(state, ("source",), expected_revision=2)
        with self.assertRaises(ValueError):
            invalidate_dependents(state, ("source",), expected_revision=3)

    def test_rejects_cycles_and_stale_revision(self):
        state = self._graph()
        with self.assertRaises(ValueError):
            add_dependency(state, "affected-b", "source", expected_revision=2)
        with self.assertRaises(ValueError):
            invalidate_dependents(state, ("source",), expected_revision=1)


if __name__ == "__main__":
    unittest.main()
