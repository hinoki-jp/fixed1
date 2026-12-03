"""End-to-end Research-only interoperability tests for the pinned MRMP fixture."""

import json
import unittest
from pathlib import Path

from research.ecp_mc.article.dependency_tracker import (
    ArticleDependencyError,
    adapt_context_bridge_dependency,
    derived_node_id,
    source_node_id,
)
from research.ecp_mc.context_bridge import (
    authorize_context_bridge_research_only,
    create_context_bridge,
    get_context_bridge_items,
    record_context_bridge_delivery,
)
from research.ecp_mc.context_engine import (
    build_context_snapshot,
    create_context_state,
    register_context_item,
)
from research.ecp_mc.dependency_tracker import (
    add_dependency,
    create_dependency_state,
    invalidate_dependents,
)
from research.ecp_mc.models.context import (
    ContextItem,
    ContextPolicy,
    ContextStatusEvent,
)


FIXTURE_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "research"
    / "fixtures"
    / "mrmp-context-bridge-derived-test-fixture-v0.1.json"
)


def _load_fixture():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert fixture["fixture_id"] == "ECP-MC-MRMP-CONTEXT-BRIDGE-DERIVED-01"
    assert fixture["source_corpus"]["revision"]["git_commit"] == (
        "e6e39cb896df88781c7a2e0451226a527c5f1e2e"
    )
    return fixture


def _context_item(
    *,
    dialogue_id,
    item_id,
    subject,
    predicate,
    value,
    evidence_refs,
):
    target = f"{subject} {predicate} {value}"
    return ContextItem(
        context_item_id=item_id,
        dialogue_id=dialogue_id,
        proposition_type="speaker_relationship" if predicate == "mother_of" else "dialogue_topic",
        actor_id="source:MRMP",
        action="assert",
        target=target,
        recipient_id=None,
        scope="internal Research-only context; no cross-dialogue event continuity",
        evidence_refs=tuple(evidence_refs),
        status="ASSERTED",
        review_status="AI_REVIEWED_RESEARCH_ONLY",
        kind="FACT",
        subject=subject,
        predicate=predicate,
        value=value,
        scope_type="THREAD_SHARED" if predicate == "mother_of" else "DIALOGUE_LOCAL",
        attribution=(
            "MRMP interlocutors.json reciprocal pair_information; "
            f"{dialogue_id} is only the repeated-pair anchor, not the origin of the kinship fact."
            if predicate == "mother_of"
            else "MRMP selected utterance excerpt; exact source locator retained."
        ),
        initial_context=True,
    )


def _snapshot(dialogue_id, revision, items=()):
    state = create_context_state(dialogue_id, revision)
    for index, item in enumerate(items):
        event = ContextStatusEvent(
            event_id=f"{dialogue_id}:mrmp-initial:{index}",
            dialogue_id=dialogue_id,
            sequence_index=index,
            context_item_id=item.context_item_id,
            actor_id=item.actor_id,
            action="ASSERT",
            target_id=item.target,
            recipient_id=item.recipient_id,
            scope=item.scope,
            evidence_refs=item.evidence_refs,
            new_status="ASSERTED",
            status_scope="PARTICIPANT_SPECIFIC",
            review_status="AI_REVIEWED_RESEARCH_ONLY",
        )
        state = register_context_item(
            state, item, event, expected_revision=state.revision,
        )
    return build_context_snapshot(state, ContextPolicy())


def _research_authorize(bridge, fixture):
    return authorize_context_bridge_research_only(
        bridge,
        authorization_ref=(
            f"project-owner-authorization:{fixture['fixture_id']}:"
            "internal-research-and-testing"
        ),
    )


class MRMPContextBridgeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = _load_fixture()
        cls.commit = cls.fixture["source_corpus"]["revision"]["git_commit"]
        cls.metadata_path = cls.fixture["primary_case"]["context_evidence_source"]["path"]
        cls.metadata_blob = next(
            row["git_blob_sha"]
            for row in cls.fixture["source_artifacts"]
            if row["path"] == cls.metadata_path
        )

    def _primary_relationship_item(self, dialogue_id="B10501", item_id=None):
        evidence = tuple(
            f"git:{self.commit}:{self.metadata_path}#speaker={row['speaker_id']}"
            f";pair={row['pair_interlocutor_id']};blob={self.metadata_blob}"
            for row in self.fixture["primary_case"]["context_evidence_source"]["reciprocal_pair_metadata"]
        )
        supported = self.fixture["primary_case"]["context_evidence_source"]["supported_context_item"]
        return _context_item(
            dialogue_id=dialogue_id,
            item_id=item_id or supported["context_item_id"],
            subject=supported["subject"],
            predicate=supported["relation"],
            value=supported["object"],
            evidence_refs=evidence,
        )

    def test_primary_relationship_context_crosses_real_2a_bridge_and_3e_adapter(self):
        case = self.fixture["primary_case"]
        source_item = self._primary_relationship_item()
        source = _snapshot(
            case["source_dialogue"]["dialogue_id"],
            f"mrmp:{self.commit}:B10501",
            (source_item,),
        )
        target = _snapshot(
            case["target_dialogue"]["dialogue_id"],
            f"mrmp:{self.commit}:B10901",
        )

        bridge = create_context_bridge(
            source,
            target,
            context_bridge_id=case["proposed_bridge"]["bridge_id"],
            bridge_type="RELATIONSHIP_CONTEXT",
            selected_context_item_ids=(source_item.context_item_id,),
            excluded_context_item_ids=(),
            transformation="EXACT_CARRY",
            recipient_scope=("research:mrmp-context-bridge-test",),
            reason=(
                "Carry only the source-pinned reciprocal mother-daughter metadata "
                "for interpreting the same speaker pair in B10901; no session or "
                "event continuity is asserted."
            ),
        )
        self.assertEqual(bridge.review_status, "NEEDS_REVIEW")
        with self.assertRaises(PermissionError):
            get_context_bridge_items(
                bridge,
                target_snapshot=target,
                recipient_id="research:mrmp-context-bridge-test",
            )
        with self.assertRaises(ArticleDependencyError):
            adapt_context_bridge_dependency(
                bridge,
                context_item_evidence_map=((
                    source_item.context_item_id,
                    ("MRMP-EVIDENCE:mother-daughter-context",),
                ),),
            )

        authorized = _research_authorize(bridge, self.fixture)
        payloads = get_context_bridge_items(
            authorized,
            target_snapshot=target,
            recipient_id="research:mrmp-context-bridge-test",
        )
        self.assertEqual(len(payloads), 1)
        self.assertEqual(payloads[0].source_item.subject, "えのき")
        self.assertEqual(payloads[0].source_item.predicate, "mother_of")
        self.assertEqual(payloads[0].source_item.value, "てばさき")
        self.assertEqual(payloads[0].source_item.dialogue_id, "B10501")
        self.assertEqual(payloads[0].source_refs, source_item.evidence_refs)
        self.assertEqual(authorized.review_status, "AI_REVIEWED_RESEARCH_ONLY")
        self.assertIsNone(authorized.reviewer_id)
        self.assertEqual(authorized.review_evidence_refs, ())
        self.assertTrue(authorized.research_authorization_ref)
        self.assertEqual(authorized.knowledge_transfer_status, "NONE")
        with self.assertRaises(PermissionError):
            record_context_bridge_delivery(
                authorized,
                actor_id="research:mrmp-context-bridge-test",
                recipient_id="research:mrmp-context-bridge-test",
                evidence_refs=("delivery-must-not-be-implied-by-research-access",),
            )

        evidence_id = "MRMP-EVIDENCE:mother-daughter-context"
        dependency = adapt_context_bridge_dependency(
            authorized,
            context_item_evidence_map=((source_item.context_item_id, (evidence_id,)),),
        )
        self.assertEqual(dependency.kind, "CONTEXT_BRIDGE")
        self.assertEqual(dependency.reference_id, authorized.context_bridge_id)
        self.assertEqual(
            dependency.revision,
            f"{authorized.revision}:{authorized.content_sha256}",
        )
        self.assertEqual(dependency.evidence_ids, (evidence_id,))
        self.assertFalse(dependency.reference_only)

        bridge_node = source_node_id(
            "CONTEXT_BRIDGE",
            f"{dependency.reference_id}@{dependency.revision}",
        )
        evidence_node = derived_node_id("EVIDENCE", evidence_id)
        state = create_dependency_state()
        state = add_dependency(
            state, bridge_node, evidence_node, expected_revision=state.revision,
        )
        self.assertIn((bridge_node, evidence_node), {
            (edge.source_id, edge.dependent_id) for edge in state.edges
        })

        invalidated = invalidate_dependents(
            state,
            (bridge_node,),
            expected_revision=state.revision,
            impact_known=False,
        )
        status_by_id = {row.node_id: row.status for row in invalidated.statuses}
        self.assertEqual(status_by_id[bridge_node], "FRESH")
        self.assertEqual(status_by_id[evidence_node], "STALE_REVIEW_REQUIRED")
        self.assertIn(evidence_node, invalidated.history[-1].review_required_node_ids)

        target_utterances = case["target_dialogue"]["relevant_utterances"]
        self.assertEqual(
            tuple(row["text"] for row in target_utterances),
            ("父には叩きつける予定です", "お父さんかわいそう・・・"),
        )
        hypothesis = next(
            row for row in case["hypotheses_not_confirmed"]
            if row["hypothesis_id"] == "MRMP-HYPOTHESIS-SHARED-FATHER-REFERENCE"
        )
        self.assertEqual(hypothesis["status"], "UNCONFIRMED_HYPOTHESIS")
        self.assertFalse(case["proposed_bridge"]["asserts_same_session"])
        self.assertFalse(case["proposed_bridge"]["asserts_event_continuity"])
        self.assertFalse(case["proposed_bridge"]["asserts_chronological_order"])

    def test_comparison_case_is_reference_only_and_never_carries_sports_topic(self):
        case = self.fixture["comparison_case"]
        relationship = self._primary_relationship_item(
            dialogue_id="B10008",
            item_id="MRMP-CONTEXT-ENOKI-TEBASAKI-RELATIONSHIP-CONTROL",
        )
        sport_utterance = case["source_dialogue"]["selected_utterance"]
        sport_blob = next(
            row["git_blob_sha"]
            for row in self.fixture["source_artifacts"]
            if row["path"] == "multi_relational_multi_party_chat_corpus/dialogues/B_family/B10008.json"
        )
        sport_item = _context_item(
            dialogue_id="B10008",
            item_id="MRMP-CONTEXT-B10008-SPORTS-TOPIC",
            subject="B10008",
            predicate="introduced_topic",
            value="sports",
            evidence_refs=(
                f"git:{self.commit}:multi_relational_multi_party_chat_corpus/dialogues/B_family/B10008.json"
                f"#utterances[{sport_utterance['utterance_id']}];blob={sport_blob}",
            ),
        )
        source = _snapshot(
            "B10008",
            f"mrmp:{self.commit}:B10008",
            (relationship, sport_item),
        )
        target = _snapshot(
            "B10010",
            f"mrmp:{self.commit}:B10010",
        )
        bridge = create_context_bridge(
            source,
            target,
            context_bridge_id=case["proposed_bridge"]["bridge_id"],
            bridge_type="REFERENCE_ONLY",
            selected_context_item_ids=(),
            excluded_context_item_ids=(
                relationship.context_item_id,
                sport_item.context_item_id,
            ),
            transformation="REFERENCE_ONLY",
            recipient_scope=(),
            reason=(
                "Retain a source-addressable comparison between repeated speakers "
                "without transferring dialogue-local sports context into B10010."
            ),
        )
        authorized = _research_authorize(bridge, self.fixture)
        self.assertEqual(authorized.selected_context_item_ids, ())
        self.assertEqual(
            set(authorized.excluded_context_item_ids),
            {relationship.context_item_id, sport_item.context_item_id},
        )
        dependency = adapt_context_bridge_dependency(authorized)
        self.assertTrue(dependency.reference_only)
        self.assertEqual(dependency.evidence_ids, ())
        with self.assertRaises(ArticleDependencyError):
            adapt_context_bridge_dependency(
                authorized,
                context_item_evidence_map=((
                    sport_item.context_item_id,
                    ("MRMP-EVIDENCE:must-not-transfer",),
                ),),
            )

        bridge_node = source_node_id(
            "CONTEXT_BRIDGE",
            f"{dependency.reference_id}@{dependency.revision}",
        )
        article_node = derived_node_id("ARTICLE", "MRMP-CB-CONTROL-ARTICLE")
        state = create_dependency_state()
        state = add_dependency(
            state, bridge_node, article_node, expected_revision=state.revision,
        )
        invalidated = invalidate_dependents(
            state,
            (bridge_node,),
            expected_revision=state.revision,
            impact_known=False,
        )
        status_by_id = {row.node_id: row.status for row in invalidated.statuses}
        self.assertEqual(status_by_id[article_node], "STALE_REVIEW_REQUIRED")
        self.assertFalse(any(
            node_id.startswith("EVIDENCE:")
            for node_id in status_by_id
        ))
        self.assertEqual(sport_item.value, "sports")
        self.assertEqual(target.dialogue_id, "B10010")
        self.assertEqual(authorized.knowledge_transfer_status, "NONE")


if __name__ == "__main__":
    unittest.main()
