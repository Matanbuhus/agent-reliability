import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import EditGate, ErrorJournal, IntegrityGuard


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.j = ErrorJournal(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_active_window_and_archive(self):
        for i in range(22):
            self.j.add("code", f"symptom unique{i} alpha{i}", "cause", f"rule unique{i} beta{i}")
        st = self.j.stats()
        self.assertEqual(st["total"], 22)
        self.assertEqual(st["active"], 20)
        self.assertEqual(st["archived"], 2)
        self.assertEqual(len(self.j.load()), 20)
        self.assertEqual(len(self.j.load(all=True)), 22)
        # file per entry exists; index md has 20 rows
        self.assertTrue((self.j.dir / "E-001.md").exists())
        rows = [ln for ln in self.j.index_md.read_text(encoding="utf-8").splitlines() if ln.startswith("| E-")]
        self.assertEqual(len(rows), 20)

    def test_collapse_similar(self):
        self.j.add("code", "same duplicate symptom here", "c", "same duplicate rule here")
        self.j.add("code", "same duplicate symptom here", "c", "same duplicate rule here")
        res = self.j.compact()
        self.assertGreaterEqual(res["merged"], 1)
        allr = self.j.load(all=True)
        merged = [e for e in allr if e.get("merged_into")]
        prim = [e for e in allr if e.get("merged_from")]
        self.assertTrue(merged)
        self.assertEqual(len(prim), 1)
        self.assertIn(merged[0]["id"], prim[0]["merged_from"])

    def test_invalid_max_active(self):
        with self.assertRaises(ValueError):
            self.j.compact(max_active=5)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.g = EditGate(self.root)
        self.target = self.root / "mod.py"
        self.target.write_text("x = 1\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_gate_success_and_audit(self):
        rec = self.g.begin("mod.py")
        self.assertTrue(Path(rec["backup"]).exists())
        self.target.write_text("x = 2\n", encoding="utf-8")
        chk = self.root / "check.py"
        chk.write_text("print('ok')\n", encoding="utf-8")
        res = self.g.verify("mod.py", run=f'"{sys.executable}" "{chk}"')
        self.assertTrue(res["ok"], res)
        self.assertEqual(self.g.audit(), [])
        self.assertEqual(self.g.status()["mod.py"]["hash_after"], self.g.status()["mod.py"]["hash_after"])

    def test_gate_failure_and_rollback(self):
        self.g.begin("mod.py")
        self.target.write_text("def broken(:\n", encoding="utf-8")
        res = self.g.verify("mod.py")
        self.assertFalse(res["ok"])
        self.assertTrue(self.g.audit())
        self.g.rollback("mod.py", confirm=True)
        self.assertEqual(self.target.read_text(encoding="utf-8"), "x = 1\n")
        self.assertEqual(self.g.status(), {})


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "AGENTS.md").write_text("rules v1\n", encoding="utf-8")
        (self.root / "mem").mkdir()
        (self.root / "mem" / "notes.md").write_text("note v1\n", encoding="utf-8")
        self.g = IntegrityGuard(self.root, watch=["AGENTS.md", "mem"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_snapshot_and_verify(self):
        self.g.snapshot()
        self.assertTrue(self.g.verify()["ok"])
        (self.root / "mem" / "notes.md").write_text("note v2\n", encoding="utf-8")
        res = self.g.verify()
        self.assertFalse(res["ok"])
        self.assertIn("mem/notes.md", res["changed"])

    def test_history_chain_and_restore(self):
        rec1 = self.g.history_save("v1")
        self.assertIsNotNone(rec1)
        (self.root / "mem" / "notes.md").write_text("note v2\n", encoding="utf-8")
        rec2 = self.g.history_save("v2")
        self.assertIsNotNone(rec2)
        ok, errs, n = self.g.history_verify()
        self.assertTrue(ok, errs)
        self.assertEqual(n, 2)
        out = self.root / "restored"
        cnt = self.g.history_restore(0, out, confirm=True)
        self.assertGreaterEqual(cnt, 2)
        self.assertEqual((out / "mem" / "notes.md").read_text(encoding="utf-8"), "note v1\n")
        # tamper detection
        chain = self.g.chain_file
        chain.write_text(chain.read_text(encoding="utf-8").replace("v2", "XX"), encoding="utf-8")
        ok2, errs2, _ = self.g.history_verify()
        self.assertFalse(ok2)

    def test_no_change_history_skip(self):
        self.g.history_save("v1")
        self.assertIsNone(self.g.history_save())


if __name__ == "__main__":
    unittest.main()
