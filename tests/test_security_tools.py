import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability.security import init_profile, load_security
from agent_reliability import signing, sealing
from agent_reliability.audit import AuditLog


class SecurityToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_security_profiles(self):
        init_profile(self.root, "strict")
        cfg = load_security(self.root)
        self.assertEqual(cfg["profile"], "strict")
        self.assertTrue(cfg["approval"]["require_human"])
        self.assertIn(".agent_reliability/**", cfg["protected_paths"])
        init_profile(self.root, "explore")
        self.assertFalse(load_security(self.root)["approval"]["require_human"])

    @unittest.skipUnless(signing.AVAILABLE, "cryptography not installed")
    def test_audit_signing(self):
        priv, pub = signing.generate_keypair(self.root / "keys" / "audit.pem")
        al = AuditLog(self.root, private_key_path=priv)
        al.log("a", "t")
        al.log("b", "t")
        ok, errs, n = al.verify()
        self.assertTrue(ok, errs)
        self.assertEqual(n, 2)
        self.assertTrue((al.dir / "public_key.pem").exists())
        # signature tampering is detected
        lines = al.file.read_text(encoding="utf-8").splitlines()
        import json
        rec = json.loads(lines[1])
        rec["sig"] = "AAAA"
        lines[1] = json.dumps(rec, ensure_ascii=False)
        al.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok2, errs2, _ = al.verify()
        self.assertFalse(ok2)
        self.assertTrue(any("signature mismatch" in e for e in errs2))

    @unittest.skipUnless(signing.AVAILABLE, "cryptography not installed")
    def test_legacy_unsigned_prefix_then_signed(self):
        root = self.root / "mixed"
        AuditLog(root).log("legacy", "t")
        priv, _ = signing.generate_keypair(root / "keys" / "a.pem")
        al = AuditLog(root, private_key_path=priv)
        al.log("signed", "t")
        ok, errs, n = al.verify()
        self.assertTrue(ok, errs)
        self.assertEqual(n, 2)

    @unittest.skipUnless(sealing.AVAILABLE, "cryptography not installed")
    def test_seal_unseal(self):
        src = self.root / "vault"
        (src / "sub").mkdir(parents=True)
        (src / "a.txt").write_text("secret data", encoding="utf-8")
        (src / "sub" / "b.txt").write_text("more", encoding="utf-8")
        pw = self.root / "pw.txt"
        pw.write_text("correct horse battery staple", encoding="utf-8")
        sealed = sealing.seal_path(src, self.root / "vault.sealed", pw)
        out = self.root / "restored"
        sealing.unseal_path(sealed, out, pw)
        self.assertEqual((out / "vault" / "a.txt").read_text(encoding="utf-8"), "secret data")
        wrong = self.root / "wrong.txt"
        wrong.write_text("bad", encoding="utf-8")
        with self.assertRaises(sealing.SealingError):
            sealing.unseal_path(sealed, out, wrong)


if __name__ == "__main__":
    unittest.main()
