from pathlib import Path
import unittest
try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # The 3A/3B core workflow intentionally does not install UI dependencies.
    AppTest = None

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
