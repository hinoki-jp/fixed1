import json
import unittest
from pathlib import Path

from research.ecp_mc.composition_operations import (
    create_workspace, place_instance, place_punctuation, submit,
)
from research.ecp_mc.context_engine import (
    append_context_event, build_context_snapshot, create_context_state,
    register_context_item,
)
from research.ecp_mc.context_bridge import (
    context_bridge_participant_knowledge, create_context_bridge, get_context_bridge_items,
    record_context_bridge_acknowledgement, record_context_bridge_delivery,
    review_context_bridge,
)
from research.ecp_mc.dialogue_thread import (
    create_dialogue_branch, create_dialogue_thread,
)
from research.ecp_mc.knowledge_reuse import (
    create_reusable_knowledge_candidate, review_reusable_knowledge_candidate,
    reuse_knowledge_candidate,
)
from research.ecp_mc.dialogue_session import (
    append_turn, confirm_submission, create_dialogue_session, record_submission,
    submission_snapshot,
)
from research.ecp_mc.evaluation_contract import create_unverified_evaluation
from research.ecp_mc.fixture_loader import load_character_token_blueprint
from research.ecp_mc.models.context import ContextItem, ContextPolicy, ContextStatusEvent
from research.ecp_mc.models.pattern_evidence import PatternReviewEvidence
from research.ecp_mc.pattern_evidence import evaluate_pattern_evidence
from research.ecp_mc.models.dialogue import DialogueSegment, DialogueTurn
from research.ecp_mc.token_inventory import TokenInventory
from research.ecp_mc.utterance_reconstructor import reconstruct_utterance


class ContextIntegrationTests(unittest.TestCase):
    def test_actual_pilot_alternative_pattern_remains_unverified_without_human_review(self):
        repo_root = Path(__file__).resolve().parents[3]
        blueprints = load_character_token_blueprint(
            repo_root / "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json",
            repo_root / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json",
        )
        blueprint = next(
            item for item in blueprints
            if any(pattern["relation"] == "alternative_draft" for pattern in item.patterns)
        )
        pattern = next(
            value for value in blueprint.patterns
            if value["relation"] == "alternative_draft"
        )
        segment_ids = tuple(
            segment["segment_id"] for segment in pattern["segment_records"]
        )
        evidence = PatternReviewEvidence(
            pattern_id=pattern["pattern_id"],
            source_dialogue_id=blueprint.dialogue_id,
            source_turn_id=blueprint.turn_id,
            relation=pattern["relation"],
            source_segment_ids=segment_ids,
            review_status="AI_REVIEWED_RESEARCH_ONLY",
        )
        result = evaluate_pattern_evidence(
            evidence,
            submitted_pattern_id=pattern["pattern_id"],
            source_dialogue_id=blueprint.dialogue_id,
            source_turn_id=blueprint.turn_id,
            source_segment_ids=segment_ids,
        )
        self.assertEqual(result.status, "UNVERIFIED")
        self.assertEqual(result.review_status, "AI_REVIEWED_RESEARCH_ONLY")
        self.assertIsNone(result.reviewer_id)
        self.assertEqual(result.evidence_refs, ())
        self.assertTrue(all(
            status == "Unverified" for _, status in result.evaluation_status
        ))

    def test_pilot_mc09_mc10_mc11_context_progression_tracks_each_turn_source(self):
        repo_root = Path(__file__).resolve().parents[3]
        pilot = json.loads(
            (repo_root / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json")
            .read_text(encoding="utf-8")
        )
        dialogues = {value["dialogue_id"]: value for value in pilot["dialogues"]}
        policy = ContextPolicy()

        def source(dialogue_id, turn_id, segment_index=0):
            dialogue = dialogues[dialogue_id]
            turn = next(value for value in dialogue["turns"] if value["turn_id"] == turn_id)
            pattern = next(
                value for value in turn["candidate_patterns"]
                if value["relation"] == "primary_draft"
            )
            segment = pattern["utterance_segments"][segment_index]
            return turn, pattern, segment

        def session_for(dialogue_id):
            dialogue = dialogues[dialogue_id]
            session = create_dialogue_session(f"session-{dialogue_id}", dialogue_id)
            for sequence_index, raw_turn in enumerate(dialogue["turns"]):
                pattern = next(
                    value for value in raw_turn["candidate_patterns"]
                    if value["relation"] == "primary_draft"
                )
                segments = tuple(
                    DialogueSegment(
                        segment_id=segment["segment_id"],
                        sequence_index=segment["sequence_index"],
                        text=segment["text"],
                        communicative_function=segment["communicative_function"],
                        source_refs=(pattern["pattern_id"],),
                        review_status="AI_REVIEWED_RESEARCH_ONLY",
                    )
                    for segment in pattern["utterance_segments"]
                )
                turn = DialogueTurn(
                    turn_id=raw_turn["turn_id"], sequence_index=sequence_index,
                    speaker_id=raw_turn["speaker_id"],
                    addressee_id=raw_turn.get("addressee_id"),
                    segments=segments,
                    source_refs=(pattern["pattern_id"],),
                    provenance=(("pattern_id", pattern["pattern_id"]),),
                    reply_to_turn_ids=tuple(raw_turn.get("reply_to_turn_ids", ())),
                    depends_on_turn_ids=tuple(raw_turn.get("depends_on_turn_ids", ())),
                )
                session = append_turn(
                    session, turn, expected_revision=session.revision,
                )
            return session

        def register(state, dialogue_id, item_id, turn_id, segment_index,
                     actor_id, target, proposition_type, action, status,
                     recipient_id=None):
            turn, pattern, segment = source(dialogue_id, turn_id, segment_index)
            segment_id = segment["segment_id"]
            evidence = (f"pilot:{turn_id}:{pattern['pattern_id']}:{segment_id}",)
            item = ContextItem(
                context_item_id=item_id, dialogue_id=dialogue_id,
                proposition_type=proposition_type, actor_id=actor_id,
                action=action.lower(), target=target, recipient_id=recipient_id,
                scope=dialogue_id, evidence_refs=evidence, status=status,
                source_turn_id=turn_id, source_pattern_id=pattern["pattern_id"],
                source_segment_ids=(segment_id,),
            )
            event = ContextStatusEvent(
                event_id=f"{item_id}:initial", dialogue_id=dialogue_id,
                sequence_index=len(state.events), context_item_id=item_id,
                actor_id=actor_id, action=action, target_id=target,
                recipient_id=recipient_id, scope=dialogue_id,
                evidence_refs=evidence, source_turn_id=turn_id,
                source_pattern_id=pattern["pattern_id"],
                source_segment_ids=(segment_id,), source_segment_id=segment_id,
                previous_status=None, new_status=status,
                status_scope="PARTICIPANT_SPECIFIC",
            )
            return register_context_item(state, item, event, expected_revision=state.revision)

        def transition(state, dialogue_id, item_id, turn_id, segment_index,
                       actor_id, action, previous_status, new_status,
                       acceptance_value=None, recipient_id=None):
            _, pattern, segment = source(dialogue_id, turn_id, segment_index)
            segment_id = segment["segment_id"]
            current = next(item for item in state.items if item.context_item_id == item_id)
            event = ContextStatusEvent(
                event_id=f"{item_id}:{turn_id}:{action.lower()}",
                dialogue_id=dialogue_id, sequence_index=len(state.events),
                context_item_id=item_id, actor_id=actor_id, action=action,
                target_id=current.target, recipient_id=recipient_id,
                scope=dialogue_id,
                evidence_refs=(f"pilot:{turn_id}:{pattern['pattern_id']}:{segment_id}",),
                acceptance_value=acceptance_value,
                previous_status=previous_status, new_status=new_status,
                status_scope="PARTICIPANT_SPECIFIC",
                source_turn_id=turn_id, source_pattern_id=pattern["pattern_id"],
                source_segment_ids=(segment_id,), source_segment_id=segment_id,
            )
            return append_context_event(
                state, event, expected_revision=state.revision, policy=policy,
            )

        # MC-09: D01-T02 sees the T01 invitation, accepts it and asks about time.
        d01 = "MC-D01"
        d01_history = session_for(d01)
        d01_turns = {turn.turn_id: turn for turn in d01_history.turns}
        self.assertEqual(d01_turns["D01-T02"].reply_to_turn_ids, ("D01-T01",))
        self.assertEqual(d01_turns["D01-T02"].depends_on_turn_ids, ("D01-T01",))
        state = create_context_state(d01)
        state = register(
            state, d01, "plan-proposal-1", "D01-T01", 0, "A",
            "go to the library tomorrow", "PROPOSAL", "PROPOSE", "PROPOSED", "B",
        )
        before_t02 = build_context_snapshot(state, policy)
        self.assertEqual(before_t02.items[0].status, "PROPOSED")
        state = transition(
            state, d01, "plan-proposal-1", "D01-T02", 0, "B",
            "ACCEPT", "PROPOSED", "ACCEPTED", "ACCEPTED",
        )
        state = register(
            state, d01, "meeting-time-question-1", "D01-T02", 1, "B",
            "what time to go", "UNRESOLVED_QUESTION", "QUESTION", "QUESTIONED", "A",
        )
        state = transition(
            state, d01, "meeting-time-question-1", "D01-T03", 0, "A",
            "ANSWER", "QUESTIONED", "ANSWERED",
        )
        state = register(
            state, d01, "meeting-time-1", "D01-T03", 0, "A",
            "10:00 a.m.", "PROPOSAL", "PROPOSE", "PROPOSED", "B",
        )
        d01_snapshot = build_context_snapshot(state, policy)
        d01_items = {item.context_item_id: item for item in d01_snapshot.items}
        self.assertEqual(d01_items["plan-proposal-1"].status, "ACCEPTED")
        self.assertEqual(d01_items["meeting-time-question-1"].status, "ANSWERED")
        self.assertEqual(d01_items["meeting-time-1"].status, "PROPOSED")
        acceptance = next(event for event in state.events if event.event_id.endswith(":accept"))
        self.assertEqual(
            (acceptance.source_turn_id, acceptance.source_pattern_id, acceptance.source_segment_id),
            ("D01-T02", "D01-T02-P01", "D01-T02-P01-S01"),
        )
        answer = next(event for event in state.events if event.event_id.endswith(":answer"))
        self.assertEqual(
            (answer.source_turn_id, answer.source_pattern_id, answer.source_segment_id),
            ("D01-T03", "D01-T03-P01", "D01-T03-P01-S01"),
        )

        # MC-10: D02 preserves question -> answer -> delivery -> acknowledgement.
        d02 = "MC-D02"
        d02_history = session_for(d02)
        d02_turns = {turn.turn_id: turn for turn in d02_history.turns}
        self.assertEqual(d02_turns["D02-T02"].reply_to_turn_ids, ("D02-T01",))
        self.assertEqual(d02_turns["D02-T02"].depends_on_turn_ids, ("D02-T01",))
        self.assertEqual(d02_turns["D02-T03"].reply_to_turn_ids, ("D02-T02",))
        self.assertEqual(d02_turns["D02-T03"].depends_on_turn_ids, ("D02-T02",))
        state = create_context_state(d02)
        state = register(
            state, d02, "station-location-question", "D02-T01", 0, "A",
            "station location", "UNRESOLVED_QUESTION", "QUESTION", "QUESTIONED", "B",
        )
        state = transition(
            state, d02, "station-location-question", "D02-T02", 0, "B",
            "ANSWER", "QUESTIONED", "ANSWERED",
        )
        state = register(
            state, d02, "station-direction", "D02-T02", 0, "B",
            "walk straight along this road", "INFORMATION", "ASSERT", "ASSERTED", "A",
        )
        _, direction_pattern, direction_segment = source(d02, "D02-T02", 0)
        delivery = ContextStatusEvent(
            event_id="station-direction:delivered-to-A",
            dialogue_id=d02, sequence_index=len(state.events),
            context_item_id="station-direction", actor_id="B", action="DELIVER",
            target_id="A", recipient_id="A", scope=d02,
            evidence_refs=("pilot:D02-T02:delivery",),
            source_turn_id="D02-T02", source_pattern_id=direction_pattern["pattern_id"],
            source_segment_ids=(direction_segment["segment_id"],),
            source_segment_id=direction_segment["segment_id"],
        )
        state = append_context_event(
            state, delivery, expected_revision=state.revision, policy=policy,
        )
        _, acknowledgement_pattern, acknowledgement_segment = source(d02, "D02-T03", 0)
        acknowledgement = ContextStatusEvent(
            event_id="station-direction:acknowledged-by-A",
            dialogue_id=d02, sequence_index=len(state.events),
            context_item_id="station-direction", actor_id="A", action="ACKNOWLEDGE",
            target_id="station-direction", recipient_id="A", scope=d02,
            evidence_refs=("pilot:D02-T03:acknowledgement",),
            source_turn_id="D02-T03",
            source_pattern_id=acknowledgement_pattern["pattern_id"],
            source_segment_ids=(acknowledgement_segment["segment_id"],),
            source_segment_id=acknowledgement_segment["segment_id"],
        )
        state = append_context_event(
            state, acknowledgement, expected_revision=state.revision, policy=policy,
        )
        d02_snapshot = build_context_snapshot(state, policy)
        direction_knowledge = next(
            row for row in d02_snapshot.participant_knowledge
            if row.context_item_id == "station-direction" and row.participant_id == "A"
        )
        self.assertEqual(direction_knowledge.delivery_status, "DELIVERED")
        self.assertEqual(direction_knowledge.acknowledgement_status, "ACKNOWLEDGED")
        self.assertEqual(direction_knowledge.knowledge_status, "UNKNOWN_TO")
        self.assertEqual(direction_knowledge.belief_status, "UNKNOWN")
        self.assertEqual(direction_knowledge.acceptance_status, "UNKNOWN")
        self.assertEqual(acknowledgement.source_turn_id, "D02-T03")
        self.assertEqual(acknowledgement.source_pattern_id, "D02-T03-P01")
        self.assertEqual(acknowledgement.source_segment_id, "D02-T03-P01-S01")

        # MC-11: D03-T03 accepts Sunday; Saturday remains explicitly declined.
        d03 = "MC-D03"
        d03_history = session_for(d03)
        d03_turns = {turn.turn_id: turn for turn in d03_history.turns}
        self.assertEqual(d03_turns["D03-T02"].reply_to_turn_ids, ("D03-T01",))
        self.assertEqual(d03_turns["D03-T03"].reply_to_turn_ids, ("D03-T02",))
        self.assertEqual(d03_turns["D03-T03"].depends_on_turn_ids, ("D03-T02",))
        state = create_context_state(d03)
        state = register(
            state, d03, "soccer-plan-proposal", "D03-T01", 0, "A",
            "play soccer at the park on Saturday", "PROPOSAL", "PROPOSE", "PROPOSED", "B",
        )
        state = transition(
            state, d03, "soccer-plan-proposal", "D03-T02", 0, "B",
            "ACCEPT", "PROPOSED", "DECLINED", "DECLINED",
        )
        state = register(
            state, d03, "sunday-alternative", "D03-T02", 1, "B",
            "play soccer at the park on Sunday", "PROPOSAL", "PROPOSE", "PROPOSED", "A",
        )
        state = transition(
            state, d03, "sunday-alternative", "D03-T03", 0, "A",
            "ACCEPT", "PROPOSED", "ACCEPTED", "ACCEPTED",
        )
        d03_snapshot = build_context_snapshot(state, policy)
        d03_items = {item.context_item_id: item for item in d03_snapshot.items}
        self.assertEqual(d03_items["soccer-plan-proposal"].status, "DECLINED")
        self.assertEqual(d03_items["sunday-alternative"].status, "ACCEPTED")
        final_acceptance = next(
            event for event in state.events
            if event.event_id == "sunday-alternative:D03-T03:accept"
        )
        self.assertEqual(
            (final_acceptance.source_turn_id, final_acceptance.source_pattern_id,
             final_acceptance.source_segment_id),
            ("D03-T03", "D03-T03-P01", "D03-T03-P01-S01"),
        )

    def test_actual_pilot_composition_submission_dialogue_history_and_context_remain_separate(self):
        repo_root = Path(__file__).resolve().parents[3]
        blueprints = load_character_token_blueprint(
            repo_root / "docs/research/fixtures/multi-sentence-character-token-blueprint-v0.1.json",
            repo_root / "docs/research/fixtures/multi-sentence-composition-pilot-v0.1.json",
        )
        blueprint = next(
            item for item in blueprints
            if len(item.patterns[0]["segment_records"]) > 1
        )
        pattern = blueprint.patterns[0]
        segment_records = pattern["segment_records"]
        self.assertGreater(len(segment_records), 1)

        inventory = TokenInventory.from_blueprint(blueprint)
        self.assertTrue(all(token.source_role == "UNASSIGNED" for token in inventory.tokens))
        workspace = create_workspace(inventory, "SENTENCE_FIRST")
        tokens = sorted(
            inventory.tokens,
            key=lambda token: int(dict(token.provenance)["source_sequence_index"]),
        )
        for token in tokens:
            workspace = place_instance(
                workspace, token.character_instance_id, len(workspace.sentence_order),
                expected_revision=workspace.revision,
            )
        punctuation = sorted(
            inventory.punctuation,
            key=lambda item: int(dict(item.provenance)["source_sequence_index"]),
        )
        for item in punctuation:
            workspace = place_punctuation(
                workspace, item.punctuation_instance_id, item.suggested_position,
                expected_revision=workspace.revision,
            )
        workspace = submit(
            workspace, expected_revision=workspace.revision,
            structural_policy_passed=True,
        )
        reconstruction = reconstruct_utterance(workspace)
        self.assertEqual(reconstruction.assembled_utterance, pattern["source_utterance"])
        self.assertEqual(
            reconstruction.ordered_character_instance_ids,
            tuple(token.character_instance_id for token in tokens),
        )

        session = create_dialogue_session(
            blueprint.session_id, blueprint.dialogue_id, blueprint.dialogue_revision,
        )
        turn_segments = tuple(
            DialogueSegment(
                segment_id=segment["segment_id"],
                sequence_index=segment["sequence_index"],
                text=segment["source_text"],
                communicative_function=segment["communicative_function"],
                source_refs=(pattern["pattern_id"],),
                review_status="AI_REVIEWED_RESEARCH_ONLY",
            )
            for segment in segment_records
        )
        turn = DialogueTurn(
            turn_id=blueprint.turn_id, sequence_index=0,
            speaker_id=blueprint.speaker_id, addressee_id=blueprint.addressee_id,
            segments=turn_segments, turn_revision=blueprint.turn_revision,
            source_refs=blueprint.source_refs,
            provenance=(
                ("pattern_id", pattern["pattern_id"]),
                ("source_dialogue_id", blueprint.dialogue_id),
                ("source_turn_id", blueprint.turn_id),
                ("fixture_revision", blueprint.fixture_revision),
            ),
        )
        self.assertEqual("".join(segment.text for segment in turn.segments), reconstruction.assembled_utterance)
        session = append_turn(session, turn, expected_revision=0)
        session = record_submission(
            session, reconstruction, submission_id="pilot-submission-1",
            expected_revision=1,
        )
        stored_before = session.submissions[0].snapshot_json
        self.assertEqual(
            submission_snapshot(session.submissions[0])["ordered_character_instance_ids"],
            list(reconstruction.ordered_character_instance_ids),
        )
        self.assertEqual(len(session.submissions[0].snapshot_sha256), 64)

        session = confirm_submission(
            session, event_id="learner-confirm-1",
            submission_id="pilot-submission-1",
            learner_id=blueprint.speaker_id, expected_revision=2,
        )
        self.assertEqual(session.submissions[0].snapshot_json, stored_before)
        self.assertEqual(session.learner_confirmation_events[0].learner_id, blueprint.speaker_id)

        context = create_context_state(blueprint.dialogue_id, blueprint.dialogue_revision)
        segment_ids = tuple(segment["segment_id"] for segment in segment_records)
        context_item = ContextItem(
            context_item_id="pilot-context-proposal-1",
            dialogue_id=blueprint.dialogue_id,
            proposition_type="utterance_record",
            actor_id=blueprint.speaker_id, action="utter",
            target=pattern["source_utterance"],
            recipient_id=blueprint.addressee_id,
            scope=blueprint.dialogue_id,
            evidence_refs=blueprint.source_refs,
            source_turn_id=blueprint.turn_id,
            source_pattern_id=pattern["pattern_id"],
            source_segment_ids=segment_ids,
            speech_act="INFORMATION",
        )
        proposal = ContextStatusEvent(
            event_id="pilot-context-event-1",
            dialogue_id=blueprint.dialogue_id, sequence_index=0,
            context_item_id="pilot-context-proposal-1",
            actor_id=blueprint.speaker_id, action="PROPOSE",
            target_id=pattern["source_utterance"],
            recipient_id=blueprint.addressee_id,
            scope=blueprint.dialogue_id,
            evidence_refs=blueprint.source_refs,
            source_turn_id=blueprint.turn_id,
            source_pattern_id=pattern["pattern_id"],
            source_segment_ids=(segment_ids[0],),
            source_segment_id=segment_ids[0],
            previous_status=None,
            new_status="PROPOSED",
            status_scope="PARTICIPANT_SPECIFIC",
        )
        context = register_context_item(context, context_item, proposal, expected_revision=0)
        snapshot = build_context_snapshot(context, ContextPolicy())
        self.assertEqual(snapshot.items[0].status, "PROPOSED")
        self.assertEqual(snapshot.items[0].source_pattern_id, pattern["pattern_id"])
        self.assertEqual(snapshot.items[0].source_segment_ids, segment_ids)
        self.assertEqual(snapshot.items[0].source_turn_id, blueprint.turn_id)
        self.assertEqual(context.events[0].source_turn_id, blueprint.turn_id)
        self.assertEqual(context.events[0].source_pattern_id, pattern["pattern_id"])
        self.assertEqual(context.events[0].source_segment_id, segment_ids[0])
        self.assertEqual(context.events[0].source_segment_ids, (segment_ids[0],))

        followup_dialogue_id = "pilot-follow-up-dialogue"
        followup_snapshot = build_context_snapshot(
            create_context_state(followup_dialogue_id, "r1"), ContextPolicy(),
        )
        bridge = create_context_bridge(
            snapshot, followup_snapshot,
            context_bridge_id="pilot-context-bridge-1",
            bridge_type="HANDOFF",
            selected_context_item_ids=("pilot-context-proposal-1",),
            excluded_context_item_ids=(),
            transformation="EXACT_CARRY",
            recipient_scope=(blueprint.addressee_id,),
            reason="Explicitly hand off the selected Pilot utterance record",
        )
        bridge = review_context_bridge(
            bridge, reviewer_id="research-human-reviewer",
            evidence_refs=("pilot-bridge-review:1",),
        )
        selected_bridge_items = get_context_bridge_items(
            bridge, target_snapshot=followup_snapshot,
            recipient_id=blueprint.addressee_id,
        )
        self.assertEqual(selected_bridge_items[0].status, "PROPOSED")
        self.assertEqual(selected_bridge_items[0].source_pattern_id, pattern["pattern_id"])
        bridge = record_context_bridge_delivery(
            bridge, actor_id=blueprint.speaker_id,
            recipient_id=blueprint.addressee_id,
            evidence_refs=("pilot-bridge-delivery:1",),
        )
        bridge = record_context_bridge_acknowledgement(
            bridge, recipient_id=blueprint.addressee_id,
            evidence_refs=("pilot-bridge-ack:1",),
        )
        self.assertEqual(bridge.knowledge_transfer_status, "ACKNOWLEDGED")
        bridge_knowledge = context_bridge_participant_knowledge(bridge)
        self.assertEqual(len(bridge_knowledge), 1)
        self.assertEqual(bridge_knowledge[0].delivery_status, "DELIVERED")
        self.assertEqual(bridge_knowledge[0].acknowledgement_status, "ACKNOWLEDGED")
        self.assertEqual(bridge_knowledge[0].knowledge_status, "UNKNOWN_TO")
        self.assertEqual(bridge_knowledge[0].acceptance_status, "UNKNOWN")
        self.assertEqual(followup_snapshot.items, ())
        self.assertEqual(followup_snapshot.participant_knowledge, ())

        thread = create_dialogue_thread(
            "pilot-dialogue-thread", blueprint.dialogue_id,
            blueprint.dialogue_revision,
        )
        thread = create_dialogue_branch(
            thread,
            dialogue_id=followup_dialogue_id,
            dialogue_revision="r1",
            branch_id="pilot-follow-up-branch",
            parent_dialogue_id=blueprint.dialogue_id,
            parent_revision=blueprint.dialogue_revision,
            expected_revision=1,
            context_bridge=bridge,
        )
        followup_branch = next(
            node for node in thread.nodes if node.dialogue_id == followup_dialogue_id
        )
        self.assertEqual(followup_branch.context_bridge_id, bridge.context_bridge_id)
        self.assertEqual(followup_branch.inherited_local_context_ids, ())

        knowledge_source_state = create_context_state("pilot-knowledge-example", "r4")
        knowledge_item = ContextItem(
            context_item_id="pilot-knowledge-source-item",
            dialogue_id="pilot-knowledge-example",
            proposition_type="communication_pattern_example",
            actor_id="example-speaker", action="propose",
            target="a separate proposed option",
            recipient_id="example-recipient",
            scope="pilot-knowledge-example",
            evidence_refs=("knowledge-source:example-1",),
            source_turn_id="knowledge-turn-1",
            status="PROPOSED",
        )
        knowledge_event = ContextStatusEvent(
            event_id="knowledge-source:event-1",
            dialogue_id="pilot-knowledge-example", sequence_index=0,
            context_item_id="pilot-knowledge-source-item",
            actor_id="example-speaker", action="PROPOSE",
            target_id="a separate proposed option",
            recipient_id="example-recipient",
            scope="pilot-knowledge-example",
            evidence_refs=("knowledge-source:example-1",),
            source_turn_id="knowledge-turn-1",
            new_status="PROPOSED",
            status_scope="PARTICIPANT_SPECIFIC",
        )
        knowledge_source_state = register_context_item(
            knowledge_source_state, knowledge_item, knowledge_event,
            expected_revision=0,
        )
        knowledge_source_snapshot = build_context_snapshot(
            knowledge_source_state, ContextPolicy(),
        )
        candidate = create_reusable_knowledge_candidate(
            "pilot-reusable-knowledge-1",
            "COMMUNICATION_STRUCTURE",
            "A proposal remains a proposal until a separate explicit acceptance or confirmation event.",
            "Context lifecycle interpretation; not a factual claim about either Pilot event",
            (
                (snapshot, "pilot-context-proposal-1"),
                (knowledge_source_snapshot, "pilot-knowledge-source-item"),
            ),
            limitations=("Does not infer acceptance from delivery or repetition.",),
        )
        approved_candidate = review_reusable_knowledge_candidate(
            candidate, reviewer_id="research-human-reviewer",
            evidence_refs=("pilot-knowledge-review:1",),
            approve=True,
        )
        reuse_reference = reuse_knowledge_candidate(
            approved_candidate,
            reuse_id="pilot-knowledge-reuse-1",
            target_snapshot=followup_snapshot,
            reuse_scope="context-status interpretation",
        )
        self.assertEqual(reuse_reference.source_review_status, "APPROVED")
        self.assertEqual(reuse_reference.target_dialogue_id, followup_dialogue_id)
        self.assertEqual(reuse_reference.source_dialogue_ids, (
            blueprint.dialogue_id, "pilot-knowledge-example",
        ))
        self.assertEqual(followup_snapshot.items, ())
        self.assertEqual(followup_snapshot.participant_knowledge, ())

        evaluation = create_unverified_evaluation("pilot-evaluation-1", "pilot-submission-1")
        self.assertEqual(
            {item.dimension: item.status for item in evaluation.assessments},
            {"Grammar": "Unverified", "Naturalness": "Unverified",
             "Context": "Unverified", "Meaning": "Unverified"},
        )
        self.assertEqual(len(session.learner_confirmation_events), 1)
        self.assertEqual(snapshot.items[0].status, "PROPOSED")
        self.assertTrue(session.transient)
        self.assertTrue(context.transient)


if __name__ == "__main__":
    unittest.main()
