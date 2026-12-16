import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import EditGate, ErrorJournal, IntegrityGuard
from agent_reliability.audit import AuditLog


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.al = AuditLog(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_chain_verify_and_tail(self):
        self.al.log("test_one", "t1", {"secret": "sk-supersecret1234567890"})
        self.al.log("test_two", "t2", {"n": 2})
        ok, errs, n = self.al.verify()
        self.assertTrue(ok, errs)
        self.assertEqual(n, 2)
        raw = self.al.file.read_text(encoding="utf-8")
        self.assertNotIn("sk-supersecret", raw)
        self.assertEqual([r["action"] for r in self.al.tail(5)], ["test_one", "test_two"])

    def test_tamper_and_truncation_detected(self):
        self.al.log("a", "t")
        self.al.log("b", "t")
        lines = self.al.file.read_text(encoding="utf-8").splitlines()
        rec = json.loads(lines[0])
        rec["target"] = "tampered"
        lines[0] = json.dumps(rec, ensure_ascii=False)
        self.al.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok, errs, _ = self.al.verify()
        self.assertFalse(ok)
        self.assertTrue(any("hash mismatch" in e for e in errs))

        # fresh log for truncation test
        al2 = AuditLog(self.root / "other")
        al2.log("a", "t")
        al2.log("b", "t")
        recs = al2.file.read_text(encoding="utf-8").splitlines()
        al2.file.write_text(recs[0] + "\n", encoding="utf-8")
        ok2, errs2, _ = al2.verify()
        self.assertFalse(ok2)
        self.assertTrue(any("head anchor mismatch" in e for e in errs2))

    def test_components_write_audit_events(self):
        j = ErrorJournal(self.root)
        e = j.add("code", "s", "c", "r", active=False)
        j.confirm([e["id"]], confirm=True)
        j.use([e["id"]])
        f = self.root / "a.py"
        f.write_text("x = 1\n", encoding="utf-8")
        g = EditGate(self.root)
        g.begin("a.py")
        f.write_text("x = 2\n", encoding="utf-8")
        g.verify("a.py", run="python -c 'print(1)'")
        g.rollback("a.py", confirm=True)
        ig = IntegrityGuard(self.root, watch=["a.py"])
        ig.snapshot()
        ig.history_save("note")
        ok, errs, n = self.al.verify()
        self.assertTrue(ok, errs)
        actions = [r["action"] for r in self.al.tail(50)]
        for expected in ("journal_add", "journal_confirm", "journal_use", "gate_begin", "gate_verify", "gate_rollback", "guard_snapshot", "guard_history_save"):
            self.assertIn(expected, actions)


if __name__ == "__main__":
    unittest.main()
