from __future__ import annotations

from pathlib import Path
import unittest


class CharacterWorkspaceTestAppSyntaxTests(unittest.TestCase):
    def test_isolated_workspace_app_compiles(self):
        app_path = Path(__file__).resolve().parents[1] / "character_workspace_test_app.py"
        source = app_path.read_text(encoding="utf-8")
        compile(source, str(app_path), "exec")

    def test_existing_entrypoints_remain_present_and_separate(self):
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "gameplay_test_app.py").is_file())
        self.assertTrue((root / "app.py").is_file())
        self.assertTrue((root / "character_workspace_test_app.py").is_file())


if __name__ == "__main__":
    unittest.main()
