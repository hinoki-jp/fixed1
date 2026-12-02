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
        self.assertTrue(any("Dialogue History" in x.value for x in at.expander))
        self.assertTrue(any("Four Independent Linguistic Dimensions" in x.value for x in at.subheader))

    def test_reset_creates_an_empty_transient_session(self):
        at = self.app()
        at.button(key="reset_session").click().run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
        self.assertTrue(any("Session นี้ว่างอยู่หลัง Reset" in x.value for x in at.warning))

    def test_mode_switch_control_runs_without_core_or_ui_exception(self):
        at = self.app()
        at.radio(key="composition_mode").set_value("SENTENCE_FIRST").run()
        self.assertEqual(len(at.exception), 0, [e.message for e in at.exception])
