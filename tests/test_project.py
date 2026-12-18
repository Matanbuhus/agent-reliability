import tempfile
import unittest
from pathlib import Path

from agent_reliability.project import TEMPLATES, init_project


class ProjectTemplateTests(unittest.TestCase):
    def test_init_creates_three_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proj"
            res = init_project(out)
            self.assertEqual(set(res["files"]), set(TEMPLATES))
            for name in TEMPLATES:
                text = (out / name).read_text(encoding="utf-8")
                self.assertTrue(text.startswith("#"), name)
            self.assertIn("критери", (out / "PROJECT_BRIEF.md").read_text(encoding="utf-8").lower())
            self.assertIn("правила", (out / "AGENT_RULES.md").read_text(encoding="utf-8").lower())
            self.assertIn("чек-лист", (out / "ACCEPTANCE_CHECKLIST.md").read_text(encoding="utf-8").lower())

    def test_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proj"
            init_project(out)
            (out / "PROJECT_BRIEF.md").write_text("changed", encoding="utf-8")
            with self.assertRaises(ValueError):
                init_project(out)
            self.assertEqual((out / "PROJECT_BRIEF.md").read_text(encoding="utf-8"), "changed")
            init_project(out, force=True)
            self.assertNotEqual((out / "PROJECT_BRIEF.md").read_text(encoding="utf-8"), "changed")

    def test_cli_project_init(self):
        from agent_reliability.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cli-proj"
            self.assertEqual(main(["project", "init", "--out", str(out)]), 0)
            self.assertTrue((out / "AGENT_RULES.md").exists())


if __name__ == "__main__":
    unittest.main()
