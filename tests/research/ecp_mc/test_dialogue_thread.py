import unittest

from research.ecp_mc.context_bridge import (
    create_context_bridge, record_context_bridge_delivery, review_context_bridge,
)
from research.ecp_mc.context_engine import build_context_snapshot, create_context_state
from research.ecp_mc.dialogue_thread import (
    create_dialogue_branch, create_dialogue_thread,
    get_dialogue_branch_context_bridge_id, revise_dialogue_thread_node,
    validate_dialogue_branch_context_bridge,
)
from research.ecp_mc.models.context import ContextPolicy
from research.ecp_mc.models.dialogue_thread import DialogueThreadNode


def reviewed_reference_bridge(source_dialogue_id, source_revision, target_dialogue_id, target_revision):
    source = build_context_snapshot(
        create_context_state(source_dialogue_id, source_revision), ContextPolicy(),
    )
    target = build_context_snapshot(
        create_context_state(target_dialogue_id, target_revision), ContextPolicy(),
    )
    bridge = create_context_bridge(
        source, target,
        context_bridge_id=f"bridge:{source_dialogue_id}:{target_dialogue_id}",
        bridge_type="HANDOFF",
        selected_context_item_ids=(),
        excluded_context_item_ids=(),
        transformation="EXACT_CARRY",
        recipient_scope=("participant-b",),
        reason="Pin the source Dialogue revision without carrying Local Context",
    )
    return review_context_bridge(
        bridge, reviewer_id="human-reviewer",
        evidence_refs=("bridge-review:thread-test",),
    )


class DialogueThreadTests(unittest.TestCase):
    def test_new_branch_does_not_inherit_parent_local_context(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        thread = create_dialogue_branch(
            thread,
            dialogue_id="dialogue-b", dialogue_revision="r1",
            branch_id="branch-b", parent_dialogue_id="dialogue-a",
            parent_revision="r1", expected_revision=1,
        )
        branch = next(node for node in thread.nodes if node.dialogue_id == "dialogue-b")
        self.assertEqual(branch.parent_dialogue_id, "dialogue-a")
        self.assertEqual(branch.parent_revision, "r1")
        self.assertEqual(branch.inherited_local_context_ids, ())
        self.assertIsNone(branch.context_bridge_id)
        self.assertIsNone(get_dialogue_branch_context_bridge_id(thread, "dialogue-b"))

    def test_branch_pins_parent_revision_even_after_parent_advances(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        thread = revise_dialogue_thread_node(
            thread, "dialogue-a", "r2", expected_revision=1,
        )
        thread = create_dialogue_branch(
            thread,
            dialogue_id="dialogue-b", dialogue_revision="r1",
            branch_id="branch-b", parent_dialogue_id="dialogue-a",
            parent_revision="r1", expected_revision=2,
        )
        branch = next(node for node in thread.nodes if node.dialogue_id == "dialogue-b")
        self.assertEqual(branch.parent_revision, "r1")
        self.assertEqual(
            next(node for node in thread.nodes if node.dialogue_id == "dialogue-a").revision_history,
            ("r1", "r2"),
        )

    def test_bridge_is_the_only_explicit_context_connection_for_a_branch(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        bridge = reviewed_reference_bridge("dialogue-a", "r1", "dialogue-b", "r1")
        thread = create_dialogue_branch(
            thread,
            dialogue_id="dialogue-b", dialogue_revision="r1",
            branch_id="branch-b", parent_dialogue_id="dialogue-a",
            parent_revision="r1", expected_revision=1,
            context_bridge=bridge,
        )
        self.assertEqual(
            get_dialogue_branch_context_bridge_id(thread, "dialogue-b"),
            bridge.context_bridge_id,
        )
        branch = next(node for node in thread.nodes if node.dialogue_id == "dialogue-b")
        self.assertEqual(branch.inherited_local_context_ids, ())

    def test_branch_pins_exact_bridge_revision_and_hash(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        bridge = reviewed_reference_bridge("dialogue-a", "r1", "dialogue-b", "r1")
        thread = create_dialogue_branch(
            thread,
            dialogue_id="dialogue-b", dialogue_revision="r1",
            branch_id="branch-b", parent_dialogue_id="dialogue-a",
            parent_revision="r1", expected_revision=1,
            context_bridge=bridge,
        )
        branch = next(node for node in thread.nodes if node.dialogue_id == "dialogue-b")
        self.assertEqual(branch.context_bridge_revision, bridge.revision)
        self.assertEqual(branch.context_bridge_sha256, bridge.content_sha256)
        self.assertTrue(validate_dialogue_branch_context_bridge(
            thread, "dialogue-b", bridge,
        ))

        delivered = record_context_bridge_delivery(
            bridge, actor_id="speaker-a", recipient_id="participant-b",
            evidence_refs=("delivery:bridge-revision",),
        )
        with self.assertRaises(ValueError):
            validate_dialogue_branch_context_bridge(
                thread, "dialogue-b", delivered,
            )

    def test_branch_rejects_bridge_with_wrong_target_revision(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        bridge = reviewed_reference_bridge("dialogue-a", "r1", "dialogue-b", "r2")
        with self.assertRaises(ValueError):
            create_dialogue_branch(
                thread,
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-a",
                parent_revision="r1", expected_revision=1,
                context_bridge=bridge,
            )

    def test_branch_rejects_bridge_from_another_dialogue_in_the_same_thread(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        thread = create_dialogue_branch(
            thread,
            dialogue_id="dialogue-c", dialogue_revision="r1",
            branch_id="branch-c", parent_dialogue_id="dialogue-a",
            parent_revision="r1", expected_revision=1,
        )
        bridge = reviewed_reference_bridge("dialogue-a", "r1", "dialogue-b", "r1")
        with self.assertRaises(ValueError):
            create_dialogue_branch(
                thread,
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-c",
                parent_revision="r1", expected_revision=2,
                context_bridge=bridge,
            )

    def test_branch_rejects_bridge_from_a_different_parent_revision(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        thread = revise_dialogue_thread_node(
            thread, "dialogue-a", "r2", expected_revision=1,
        )
        bridge = reviewed_reference_bridge("dialogue-a", "r1", "dialogue-b", "r1")
        with self.assertRaises(ValueError):
            create_dialogue_branch(
                thread,
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-a",
                parent_revision="r2", expected_revision=2,
                context_bridge=bridge,
            )

    def test_branch_requires_exact_parent_revision_and_expected_thread_revision(self):
        thread = create_dialogue_thread("thread-1", "dialogue-a", "r1")
        with self.assertRaises(ValueError):
            create_dialogue_branch(
                thread,
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-a",
                parent_revision="r2", expected_revision=1,
            )
        with self.assertRaises(ValueError):
            create_dialogue_branch(
                thread,
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-a",
                parent_revision="r1", expected_revision=0,
            )

    def test_thread_model_rejects_implicit_context_inheritance(self):
        with self.assertRaises(ValueError):
            DialogueThreadNode(
                dialogue_id="dialogue-b", dialogue_revision="r1",
                branch_id="branch-b", parent_dialogue_id="dialogue-a",
                parent_revision="r1", inherited_local_context_ids=("ctx-1",),
            )


if __name__ == "__main__":
    unittest.main()
