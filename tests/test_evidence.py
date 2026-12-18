import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent_reliability.audit import AuditLog
from agent_reliability.evidence import build_evidence
from agent_reliability.integrity import IntegrityGuard


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "demo-project"
        self.root.mkdir()
        (self.root / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src" / "app.py").write_text("print('ok')\n", encoding="utf-8")
        (self.root / "LICENSE").write_text("MIT\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_evidence_hashes_no_secrets_and_pack_hashes(self):
        (self.root / ".env").write_text("SECRET_TOKEN=do-not-leak\n", encoding="utf-8")
        out = Path(self.tmp.name) / "pack"
        manifest = build_evidence(self.root, out, use_git=False)
        self.assertTrue((out / "manifest.json").exists())
        self.assertTrue((out / "README.md").exists())
        self.assertTrue((out / "hashes.sha256").exists())
        hashes = manifest["files"]["hashes"]
        self.assertIn("README.md", hashes)
        self.assertIn("src/app.py", hashes)
        self.assertNotIn(".env", hashes)
        self.assertIn(".env", manifest["files"]["skipped_sensitive"])
        text = (out / "manifest.json").read_text(encoding="utf-8")
        self.assertNotIn("SECRET_TOKEN", text)
        self.assertNotIn("do-not-leak", text)
        self.assertNotIn(str(self.root), text)
        self.assertTrue(manifest["warnings"])
        # hashes.sha256 must verify README.md and manifest.json
        for line in (out / "hashes.sha256").read_text(encoding="utf-8").splitlines():
            digest, name = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)

    def test_build_evidence_with_audit_and_guard(self):
        AuditLog(self.root).log("test_action", "files", {"ok": True})
        guard = IntegrityGuard(self.root, watch=["README.md"])
        guard.snapshot()
        guard.history_save("initial")
        out = Path(self.tmp.name) / "pack2"
        manifest = build_evidence(self.root, out, use_git=False)
        ar = manifest["agent_reliability"]
        self.assertTrue(ar["present"])
        self.assertTrue(ar["audit"]["ok"])
        self.assertTrue(ar["guard"]["verify_ok"])
        self.assertTrue(ar["guard"]["history_ok"])
        self.assertGreaterEqual(ar["guard"]["history_records"], 1)
        self.assertTrue(manifest["ok"], manifest["warnings"])

    def test_cli_evidence(self):
        from agent_reliability.cli import main
        out = Path(self.tmp.name) / "cli-pack"
        rc = main(["evidence", "--root", str(self.root), "--out", str(out), "--no-git"])
        self.assertEqual(rc, 0)
        self.assertTrue((out / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
