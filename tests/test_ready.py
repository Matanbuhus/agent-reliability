import tempfile
import unittest
from pathlib import Path

from agent_reliability.journal import ErrorJournal


class ReadyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.j = ErrorJournal(Path(self.tmp.name))
        self.e1 = self.j.add("code", "s1", "c1", "r1", active=False, quote="q1", source="s")
        self.e2 = self.j.add("code", "s2", "c2", "r2", active=False, quote="q2", source="s")

    def tearDown(self):
        self.tmp.cleanup()

    def test_ready_threshold_and_human_gate(self):
        self.j.use([self.e1["id"]], count=1)
        self.j.use([self.e2["id"]], count=2)
        rows = self.j.ready(min_uses=2)
        self.assertEqual([r["id"] for r in rows], [self.e2["id"]])
        self.assertEqual(rows[0]["ready_reasons"], ["uses>=2"])
        # ready is read-only: still proposed, not confirmed/activated
        self.assertFalse(rows[0].get("confirmed_at"))
        entry = next(e for e in self.j.load(all=True) if e["id"] == self.e2["id"])
        self.assertEqual(entry["status"], "proposed")
        self.assertFalse(entry["active"])

    def test_ready_excludes_confirmed_and_rejected(self):
        self.j.use([self.e1["id"]], count=3)
        self.j.confirm([self.e1["id"]], confirm=True)
        self.j.use([self.e2["id"]], count=3)
        self.j.reject([self.e2["id"]])
        self.assertEqual(self.j.ready(min_uses=2), [])

    def test_ready_category_filter_and_min_uses(self):
        self.j.use([self.e1["id"]], count=2)
        self.j.use([self.e2["id"]], count=2)
        rows = self.j.ready(min_uses=2, category="infra")
        self.assertEqual(rows, [])
        self.assertEqual(len(self.j.ready(min_uses=2, category="code")), 2)
        self.assertEqual(len(self.j.ready(min_uses=1, category="code")), 2)

    def test_ready_verified_flag_counts(self):
        items = self.j._read()
        for item in items:
            if item["id"] == self.e2["id"]:
                item["verified_on_new_task"] = True
        self.j._write(items)
        rows = self.j.ready(min_uses=2)
        self.assertEqual([r["id"] for r in rows], [self.e2["id"]])
        self.assertIn("verified_on_new_task", rows[0]["ready_reasons"])


if __name__ == "__main__":
    unittest.main()
