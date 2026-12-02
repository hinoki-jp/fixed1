import unittest
from dataclasses import replace

from research.ecp_mc.context_engine import (
    build_context_snapshot, create_context_state, register_context_item,
)
from research.ecp_mc.knowledge_reuse import (
    create_reusable_knowledge_candidate, review_reusable_knowledge_candidate,
    reuse_knowledge_candidate, validate_knowledge_reuse_candidate,
    validate_knowledge_reuse_target,
)
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent


def snapshot_with_item(dialogue_id, item_id, event_local_value, revision):
    state = create_context_state(dialogue_id, revision)
    item = ContextItem(
        context_item_id=item_id,
        dialogue_id=dialogue_id,
        proposition_type="meeting_proposal",
        actor_id=f"speaker:{dialogue_id}",
        action="propose",
        target=event_local_value,
        recipient_id=f"recipient:{dialogue_id}",
        scope=dialogue_id,
        evidence_refs=(f"source:{dialogue_id}:{item_id}",),
        source_turn_id=f"turn:{dialogue_id}",
        status="PROPOSED",
    )
    event = ContextStatusEvent(
        event_id=f"event:{dialogue_id}:{item_id}",
        dialogue_id=dialogue_id,
        sequence_index=0,
        context_item_id=item_id,
        actor_id=item.actor_id,
        action="PROPOSE",
        target_id=item.target,
        recipient_id=item.recipient_id,
        scope=item.scope,
        evidence_refs=item.evidence_refs,
        new_status="PROPOSED",
        status_scope="PARTICIPANT_SPECIFIC",
        source_turn_id=item.source_turn_id,
    )
    state = register_context_item(state, item, event, expected_revision=0)
    return build_context_snapshot(state, ContextPolicy())


class KnowledgeReuseTests(unittest.TestCase):
    def _candidate(self):
        first = snapshot_with_item(
            "dialogue-a", "ctx-a", "Sunday 10:00 at library", "r3",
        )
        second = snapshot_with_item(
            "dialogue-b", "ctx-b", "Monday 14:00 at station", "r8",
        )
        candidate = create_reusable_knowledge_candidate(
            "knowledge-date-proposal",
            "COMMUNICATION_PATTERN",
            "When proposing an alternative date, state a specific day and ask whether it works.",
            "Japanese scheduling dialogue; proposal phrasing only",
            ((first, "ctx-a"), (second, "ctx-b")),
            limitations=("Does not establish availability or agreement.",),
            counterexample_refs=("counterexample:indirect-proposal",),
        )
        return first, second, candidate

    def test_candidate_requires_two_distinct_dialogues_and_preserves_source_provenance(self):
        first, second, candidate = self._candidate()
        self.assertEqual(candidate.review_status, "NEEDS_REVIEW")
        self.assertEqual(
            {item.dialogue_id for item in candidate.source_examples},
            {"dialogue-a", "dialogue-b"},
        )
        self.assertEqual(
            {item.snapshot_id for item in candidate.source_examples},
            {first.snapshot_id, second.snapshot_id},
        )
        self.assertEqual(
            {item.source_status for item in candidate.source_examples},
            {"PROPOSED"},
        )
        self.assertEqual(candidate.limitations, ("Does not establish availability or agreement.",))
        self.assertEqual(candidate.counterexample_refs, ("counterexample:indirect-proposal",))

    def test_candidate_cannot_be_reused_before_human_approval(self):
        _, _, candidate = self._candidate()
        target = build_context_snapshot(
            create_context_state("dialogue-c", "r1"), ContextPolicy(),
        )
        with self.assertRaises(PermissionError):
            reuse_knowledge_candidate(
                candidate,
                reuse_id="reuse-1",
                target_snapshot=target,
                reuse_scope="new dialogue scheduling support",
            )

    def test_approved_candidate_reuses_only_generalized_knowledge_not_event_context(self):
        first, second, candidate = self._candidate()
        approved = review_reusable_knowledge_candidate(
            candidate,
            reviewer_id="human-reviewer",
            evidence_refs=("review:independent-examples", "review:limitations"),
            approve=True,
        )
        target = build_context_snapshot(
            create_context_state("dialogue-c", "r1"), ContextPolicy(),
        )
        reused = reuse_knowledge_candidate(
            approved,
            reuse_id="reuse-1",
            target_snapshot=target,
            reuse_scope="new dialogue scheduling support",
        )
        self.assertEqual(reused.source_review_status, "APPROVED")
        self.assertEqual(reused.source_dialogue_ids, ("dialogue-a", "dialogue-b"))
        self.assertEqual(reused.target_dialogue_id, "dialogue-c")
        self.assertEqual(reused.target_snapshot_id, target.snapshot_id)
        self.assertEqual(reused.target_snapshot_sha256, target.content_sha256)
        self.assertTrue(validate_knowledge_reuse_target(reused, target))
        self.assertTrue(validate_knowledge_reuse_candidate(reused, approved))
        wrong_hash_same_revision = build_context_snapshot(
            create_context_state("dialogue-c", "r1"),
            ContextPolicy(policy_version="context-policy-v2"),
        )
        with self.assertRaises(ValueError):
            validate_knowledge_reuse_target(reused, wrong_hash_same_revision)
        changed_candidate = replace(
            approved, generalized_content="A changed candidate revision.",
            revision=approved.revision + 1,
        )
        with self.assertRaises(ValueError):
            validate_knowledge_reuse_candidate(reused, changed_candidate)
        self.assertEqual(reused.generalized_content, approved.generalized_content)
        self.assertNotIn("Sunday", reused.generalized_content)
        self.assertNotIn("10:00", reused.generalized_content)
        self.assertNotIn("library", reused.generalized_content)
        self.assertFalse(hasattr(reused, "participant_id"))
        self.assertFalse(hasattr(reused, "event_date"))
        self.assertFalse(hasattr(reused, "place"))
        self.assertEqual(first.items[0].target, "Sunday 10:00 at library")
        self.assertEqual(second.items[0].target, "Monday 14:00 at station")
        self.assertEqual(candidate.review_status, "NEEDS_REVIEW")

    def test_approval_requires_human_identity_and_evidence(self):
        _, _, candidate = self._candidate()
        with self.assertRaises(ValueError):
            review_reusable_knowledge_candidate(
                candidate, reviewer_id="", evidence_refs=("review:1",), approve=True,
            )
        with self.assertRaises(ValueError):
            review_reusable_knowledge_candidate(
                candidate, reviewer_id="reviewer", evidence_refs=(), approve=True,
            )

    def test_candidate_reuse_target_must_be_a_distinct_dialogue(self):
        first, _, candidate = self._candidate()
        approved = review_reusable_knowledge_candidate(
            candidate, reviewer_id="reviewer",
            evidence_refs=("review:cross-dialogue",), approve=True,
        )
        with self.assertRaises(ValueError):
            reuse_knowledge_candidate(
                approved,
                reuse_id="reuse-same",
                target_snapshot=first,
                reuse_scope="same source Dialogue",
            )

    def test_candidate_rejects_examples_from_only_one_dialogue(self):
        first, _, _ = self._candidate()
        with self.assertRaises(ValueError):
            create_reusable_knowledge_candidate(
                "one-dialogue-only",
                "COMMUNICATION_PATTERN",
                "A reusable pattern.",
                "limited scope",
                ((first, "ctx-a"), (first, "ctx-a")),
            )


if __name__ == "__main__":
    unittest.main()
