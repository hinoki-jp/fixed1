from __future__ import annotations
import unittest
from tests.research.ecp_mc.fixtures import sample_inventory
from research.ecp_mc.composition_operations import create_workspace
from research.ecp_mc.validation import validate_workspace, require_valid_workspace

class CompositionWorkspaceTests(unittest.TestCase):
    def test_initial_workspace_has_all_instances_in_source_pool(self):
        ws=create_workspace(sample_inventory(), "WORD_FIRST")
        self.assertEqual(ws.revision, 0)
        self.assertTrue(all(t.current_location=="SOURCE_POOL" for t in ws.tokens))\n        self.assertTrue(all(p.current_location=="PUNCTUATION_POOL" for p in ws.punctuation))
        self.assertEqual(validate_workspace(ws), [])
        require_valid_workspace(ws)

    def test_sentence_first_workspace_uses_same_inventory(self):
        inv=sample_inventory()
        ws=create_workspace(inv, "SENTENCE_FIRST")
        self.assertEqual([t.character_instance_id for t in ws.tokens],
                         [t.character_instance_id for t in inv.tokens])

    def test_invalid_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            create_workspace(sample_inventory(), "CHALLENGE")

if __name__ == "__main__":
    unittest.main()
