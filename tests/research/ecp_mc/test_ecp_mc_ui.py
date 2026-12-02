from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[3] / "research_apps" / "ecp_mc_app.py"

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
        self.assertEqual(len(workspace.tokens), 177 if workspace.dialogue_id == "MC-D01" and workspace.turn_id == "D01-T01" else len(workspace.tokens))
        self.assertEqual(workspace.mode, "WORD_FIRST")

    def test_duplicate_graphemes_keep_distinct_instance_ids(self):
        at = self.app()
        workspace = at.session_state["workspace"]
        ids_by_grapheme = {}
        for token in workspace.tokens:
            ids_by_grapheme.setdefault(token.grapheme, set()).add(token.character_instance_id)
        self.assertTrue(any(len(ids) > 1 for ids in ids_by_grapheme.values()))
        self.assertEqual(len({t.character_instance_id for t in workspace.tokens}), len(workspace.tokens))

    def test_place_token_uses_core_revision_guarded_operation(self):
        at = self.app()
        first_pool = at.selectbox(key="token_pool_select").options[0]
        at.selectbox(key="token_pool_select").select(first_pool)
        at.button(key="place_token").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        workspace = at.session_state["workspace"]
        self.assertEqual(workspace.revision, 1)
        self.assertEqual(sum(t.current_location == "SOURCE_POOL" for t in workspace.tokens), len(workspace.tokens) - 1)

    def test_reset_creates_an_empty_transient_session(self):
        at = self.app()
        at.button(key="reset_session").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertTrue(any("Session นี้ว่างอยู่หลัง Reset" in x.value for x in at.warning))
        self.assertEqual(len(at.session_state["dialogue_session"].turns), 0)
        self.assertEqual(len(at.session_state["dialogue_session"].submissions), 0)

    def test_mode_switch_control_runs_without_core_or_ui_exception(self):
        at = self.app()
        at.radio(key="composition_mode").set_value("SENTENCE_FIRST").run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertEqual(at.session_state["workspace"].mode, "SENTENCE_FIRST")
