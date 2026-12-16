import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import ErrorJournal
from agent_reliability.journal import quote_in_source


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.j = ErrorJournal(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_quote_normalization(self):
        self.assertTrue(quote_in_source("  После   переименования\nполя ", "после переименования поля в парсере"))
        self.assertFalse(quote_in_source("нет такой цитаты", "другой текст"))

    def test_default_add_confirmed_and_proposed(self):
        a = self.j.add("code", "s1", "c1", "r1", quote="q1", source="src.md")
        self.assertEqual(a["status"], "confirmed")
        self.assertTrue(a["active"])
        b = self.j.add("code", "s2", "c2", "r2", active=False, quote="q2", source="src.md")
        self.assertEqual(b["status"], "proposed")
        self.assertFalse(b["active"])
        # only confirmed active rule is in the active view
        self.assertEqual([e["id"] for e in self.j.rules()], [a["id"]])

    def test_confirm_use_reject(self):
        p = self.j.add("code", "s", "c", "r", active=False, quote="q", source="src.md")
        with self.assertRaises(PermissionError):
            self.j.confirm([p["id"]])
        confirmed = self.j.confirm([p["id"]], confirm=True)
        self.assertEqual(confirmed[0]["status"], "confirmed")
        self.assertTrue(confirmed[0]["active"])
        used = self.j.use([p["id"]], 3)
        self.assertEqual(used[0]["uses"], 3)
        self.assertEqual(self.j.stats()["confirmed"], 1)
        rejected = self.j.reject([p["id"]])
        self.assertEqual(rejected[0]["status"], "rejected")
        self.assertFalse(rejected[0]["active"])
        self.assertEqual(self.j.rules(), [])


if __name__ == "__main__":
    unittest.main()
