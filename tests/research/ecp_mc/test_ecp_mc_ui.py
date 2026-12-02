from pathlib import Path
from dataclasses import replace
import unittest
try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # The 3A/3B core workflow intentionally does not install UI dependencies.
    AppTest = None

from research.ecp_mc.composition_operations import create_workspace, place_instance, place_punctuation
from research.ecp_mc.token_inventory import TokenInventory

APP = Path(__file__).resolve().parents[3] / "research_apps" / "ecp_mc_app.py"

@unittest.skipIf(AppTest is None, "Streamlit UI dependency is isolated to the 3C workflow")
class EcpMcUiTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(APP), default_timeout=45).run()

    def test_app_starts_and_loads_paired_research_fixtures(self):
        at = self.app()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertTrue(any("ECP-MC" in x.value for x in at.title))
        self.assertTrue(any("AI_REVIEWED_RESEARCH_ONLY" in x.value for x in at.info))
        self.assertTrue(any("Dialogue History" in x.label for x in at.expander))
        self.assertTrue(any("D01-T01-P01-S01" in x.value for x in at.caption))
        self.assertTrue(any("Four Independent Linguistic Dimensions" in x.value for x in at.subheader))
        workspace = at.session_state["workspace"]
        self.assertEqual(len(workspace.tokens), len(at.session_state["active_blueprint"].character_items))
        self.assertEqual(workspace.mode, "WORD_FIRST")

    def test_duplicate_graphemes_keep_distinct_instance_ids(self):
        at = self.app()
        at.selectbox(key="turn_picker").select("D01-T02 · B → A").run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        workspace = at.session_state["workspace"]
        ids_by_grapheme = {}
        for token in workspace.tokens:
            ids_by_grapheme.setdefault(token.grapheme, set()).add(token.character_instance_id)
        self.assertTrue(any(len(ids) > 1 for ids in ids_by_grapheme.values()))
        self.assertEqual(len({t.character_instance_id for t in workspace.tokens}), len(workspace.tokens))

    def test_place_token_uses_core_revision_guarded_operation(self):
        at = self.app()
        at.button(key="place_token").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        workspace = at.session_state["workspace"]
        self.assertEqual(workspace.revision, 1)
        self.assertEqual(sum(t.current_location == "SOURCE_POOL" for t in workspace.tokens), len(workspace.tokens) - 1)

    def test_context_panel_uses_core_snapshot_and_keeps_delivery_distinct_from_knowledge(self):
        at = self.app()
        at.selectbox(key="turn_picker").select("D01-T02 · B → A").run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        snapshot = at.session_state["context_snapshot"]
        proposal = next(item for item in snapshot.items if item.context_item_id == "plan-proposal-1")
        self.assertEqual(proposal.status, "PROPOSED")
        self.assertEqual(proposal.review_status, "NEEDS_REVIEW")
        knowledge = next(
            row for row in snapshot.participant_knowledge
            if row.context_item_id == "plan-proposal-1" and row.participant_id == "B"
        )
        self.assertEqual(knowledge.delivery_status, "DELIVERED")
        self.assertEqual(knowledge.acknowledgement_status, "NOT_ACKNOWLEDGED")
        self.assertEqual(knowledge.knowledge_status, "UNKNOWN_TO")
        self.assertFalse(any(item.referent_id for item in snapshot.items))

    def test_punctuation_instances_use_place_move_and_remove_core_operations(self):
        at = self.app()
        at.button(key="place_token").click().run()
        at.number_input(key="punct_place_position").set_value(1).run()
        at.button(key="place_punctuation").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        ws = at.session_state["workspace"]
        placed = next(p for p in ws.punctuation if p.current_location == "PUNCTUATION_SEQUENCE")
        self.assertEqual(placed.position, 1)
        at.number_input(key="punct_move_position").set_value(0).run()
        at.button(key="move_punctuation").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        ws = at.session_state["workspace"]
        moved = next(p for p in ws.punctuation if p.punctuation_instance_id == placed.punctuation_instance_id)
        self.assertEqual(moved.position, 0)
        at.button(key="remove_punctuation").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        ws = at.session_state["workspace"]
        removed = next(p for p in ws.punctuation if p.punctuation_instance_id == placed.punctuation_instance_id)
        self.assertEqual(removed.current_location, "PUNCTUATION_POOL")

    def test_complete_reconstruction_is_submitted_and_learner_confirmed_separately(self):
        at = self.app()
        bp = at.session_state["active_blueprint"]
        session = at.session_state["dialogue_session"]
        inventory = replace(TokenInventory.from_blueprint(bp), session_id=session.session_id)
        ws = create_workspace(inventory, mode="WORD_FIRST")
        for token in inventory.tokens:
            ws = place_instance(ws, token.character_instance_id, len(ws.ordered_instance_ids()), expected_revision=ws.revision)
        for punctuation in inventory.punctuation:
            ws = place_punctuation(ws, punctuation.punctuation_instance_id, punctuation.suggested_position, expected_revision=ws.revision)
        at.session_state["workspace"] = ws
        at.button(key="submit_reconstruction").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        submitted_session = at.session_state["dialogue_session"]
        self.assertEqual(len(submitted_session.submissions), 1)
        self.assertEqual(len(submitted_session.learner_confirmation_events), 0)
        self.assertEqual(at.session_state["workspace"].submission_status, "SUBMITTED")
        submission_id = submitted_session.submissions[0].submission_id
        at.button(key="confirm_" + submission_id).click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        confirmed_session = at.session_state["dialogue_session"]
        self.assertEqual(len(confirmed_session.submissions), 1)
        self.assertEqual(len(confirmed_session.learner_confirmation_events), 1)
        self.assertEqual(confirmed_session.learner_confirmation_events[0].submission_id, submission_id)

    def test_reset_creates_an_empty_transient_session(self):
        at = self.app()
        at.button(key="reset_session").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertTrue(any("Session นี้ว่างอยู่หลัง Reset" in x.value for x in at.warning))
        self.assertEqual(len(at.session_state["dialogue_session"].turns), 0)
        self.assertEqual(len(at.session_state["dialogue_session"].submissions), 0)

    def test_incomplete_submission_stays_draft_and_is_not_recorded(self):
        at = self.app()
        at.button(key="submit_reconstruction").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertEqual(at.session_state["workspace"].submission_status, "DRAFT")
        self.assertEqual(len(at.session_state["dialogue_session"].submissions), 0)

    def test_mode_switch_control_runs_without_core_or_ui_exception(self):
        at = self.app()
        at.radio(key="composition_mode").set_value("SENTENCE_FIRST").run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertEqual(at.session_state["workspace"].mode, "SENTENCE_FIRST")
