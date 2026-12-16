import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import ErrorJournal


class KnowledgeVaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.j = ErrorJournal(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_search_finds_symptom_cause_and_rule(self):
        self.j.add(
            "code",
            symptom="AttributeError after refactor of parser",
            cause="renamed field without updating references",
            rule="grep all references after renaming a field",
            where="parser.py",
        )
        self.j.add("infra", symptom="disk full on backup", cause="retention bug", rule="check free space before backup")
        self.assertEqual([e["id"] for e in self.j.search("AttributeError")], ["E-001"])
        self.assertEqual([e["id"] for e in self.j.search("retention")], ["E-002"])
        self.assertEqual([e["id"] for e in self.j.search("grep references")], ["E-001"])
        self.assertEqual(self.j.search("nonsenseword"), [])

    def test_search_archived_and_active_only(self):
        for i in range(21):
            self.j.add("code", f"unique symptom x{i}", "cause", f"rule x{i}")
        # E-001 was pushed to archive by the active window
        self.assertTrue(any(e["id"] == "E-001" for e in self.j.search("unique symptom x0")))
        active_only = self.j.search("unique symptom x0", include_archived=False)
        self.assertEqual(active_only, [])

    def test_rules_export_and_trainer(self):
        self.j.add("code", "bug one", "cause one", "rule one")
        rules = self.j.rules_markdown()
        self.assertIn("rule one", rules)
        self.assertIn("E-001", rules)
        export = self.j.export_markdown()
        self.assertIn("**Симптом:** bug one", export)
        self.assertIn("**Причина:** cause one", export)
        trainer = self.j.trainer_markdown()
        self.assertIn("какое правило предотвращает", trainer)
        self.assertIn("rule one", trainer)

    def test_from_git_imports_fix_commits_only(self):
        repo = self.root / "repo"
        repo.mkdir()
        git_bin = shutil.which("git")
        if not git_bin:
            for cand in (r"C:\Program Files\Git\cmd\git.exe", r"C:\Program Files (x86)\Git\cmd\git.exe"):
                if Path(cand).exists():
                    git_bin = cand
                    break
        if not git_bin:
            self.skipTest("git executable not found")
        def git(*args):
            subprocess.run([git_bin, "-C", str(repo), *args], check=True, capture_output=True, text=True)
        git("init")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        (repo / "a.txt").write_text("1", encoding="utf-8")
        git("add", "a.txt")
        git("commit", "-m", "initial commit")
        (repo / "a.txt").write_text("2", encoding="utf-8")
        git("add", "a.txt")
        git("commit", "-m", "fix: crash on empty input")
        (repo / "b.txt").write_text("x", encoding="utf-8")
        git("add", "b.txt")
        git("commit", "-m", "docs: update readme")

        added = self.j.from_git(repo, limit=10)
        self.assertEqual(len(added), 1)
        self.assertIn("fix: crash on empty input", added[0]["symptom"])
        self.assertFalse(added[0]["active"])
        self.assertEqual(self.j.stats()["active"], 0)
        self.assertEqual(self.j.stats()["archived"], 1)
        # idempotent by commit sha
        self.assertEqual(self.j.from_git(repo, limit=10), [])
        found = self.j.search("crash empty")
        self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
