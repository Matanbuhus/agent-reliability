import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import ErrorJournal


class BulkImportTests(unittest.TestCase):
    def test_add_many_is_atomic_and_redacted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            j = ErrorJournal(root)
            recs = [
                {"category": "code", "symptom": f"s{i}", "cause": "c", "rule": "r", "quote": "q"}
                for i in range(50)
            ]
            recs[0]["symptom"] = "leak sk-testsecret1234567890"
            added = j.add_many(recs, active=False, status="proposed")
            self.assertEqual(len(added), 50)
            self.assertTrue(all(e["active"] is False for e in added))
            self.assertTrue(all(e["status"] == "proposed" for e in added))
            self.assertEqual(len({e["id"] for e in added}), 50)
            stats = j.stats()
            self.assertEqual(stats["total"], 50)
            self.assertEqual(stats["active"], 0)
            self.assertEqual(stats["proposed"], 50)
            # index is valid JSON and contains redacted secret
            text = j.index_json.read_text(encoding="utf-8")
            json.loads(text)
            self.assertNotIn("sk-testsecret", text)
            self.assertIn("[REDACTED", text)
            # no temp files left behind
            self.assertEqual(list(j.dir.glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
