import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import EditGate, IntegrityGuard


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.py").write_text("x = 1\n", encoding="utf-8")
        self.g = EditGate(self.root)
        self.g.begin("a.py")
        meta = self.root / ".agent_reliability"
        (meta / "gate_policy.json").write_text(
            json.dumps({"allowed_verify_commands": [r"^python -m unittest"]}),
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_disallowed_verifier_blocked(self):
        with self.assertRaises(PermissionError):
            self.g.verify("a.py", run="rm -rf /")
        res = self.g.verify("a.py", run="python -m unittest --help")
        self.assertTrue(res["ok"])

    def test_rollback_requires_confirmation(self):
        with self.assertRaises(PermissionError):
            self.g.rollback("a.py")
        out = self.root / "restore"
        out.mkdir()
        ig = IntegrityGuard(self.root, watch=["a.py"])
        ig.snapshot()
        ig.history_save("v1")
        with self.assertRaises(PermissionError):
            ig.history_restore(0, out)
        self.assertEqual(ig.history_restore(0, out, confirm=True), 1)


if __name__ == "__main__":
    unittest.main()
