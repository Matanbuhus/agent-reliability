import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import ErrorJournal, redact_secrets


class RedactionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.j = ErrorJournal(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_patterns(self):
        raw = "sk-abcdefghijklmnop npm_ABCDEFGHIJKLMNOP pypi-ABCDEFGHIJKLMNOP gho_ABCDEFGHIJKLMNOPQRST password=hunter2"
        out = redact_secrets(raw)
        self.assertNotIn("sk-abcdefghijklmnop", out)
        self.assertNotIn("npm_ABCDEFGHIJKLMNOP", out)
        self.assertNotIn("pypi-ABCDEFGHIJKLMNOP", out)
        self.assertNotIn("gho_ABCDEFGHIJKLMNOPQRST", out)
        self.assertNotIn("password=hunter2", out)
        self.assertIn("[REDACTED", out)

    def test_journal_stores_and_exports_without_secrets(self):
        token = "sk-supersecret1234567890"
        e = self.j.add(
            "security", "leaked " + token, "password=verysecret", "never store " + token,
            where="chat", quote="quote " + token, source="src",
        )
        stored = (self.j.dir / "index.json").read_text(encoding="utf-8")
        self.assertNotIn(token, stored)
        self.assertNotIn("verysecret", stored)
        self.assertNotIn(token, (self.j.dir / f"{e['id']}.md").read_text(encoding="utf-8"))
        self.assertNotIn(token, self.j.export_markdown())
        self.assertNotIn(token, self.j.rules_markdown())
        hits = self.j.search("leaked")
        self.assertTrue(hits)
        self.assertNotIn(token, json.dumps(hits, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
