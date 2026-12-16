"""Security drill: run local reliability controls end-to-end in a temp workspace.

Checks: journal quote/status, gate fail->rollback, integrity tamper detect -> restore,
audit tamper detect -> restore from backup, secret redaction, optional sealing.
Exit 0 only when all checks pass. Safe: uses a temp directory only.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_reliability import EditGate, ErrorJournal, IntegrityGuard  # noqa: E402
from agent_reliability.audit import AuditLog  # noqa: E402


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="agent_rel_drill_"))
    try:
        # 1. journal + redaction + statuses
        jr = ErrorJournal(tmp)
        e = jr.add("code", "leak sk-drillsecret1234567890", "cause", "rule",
                   quote="exact quote", source="src.md", active=False)
        assert e["status"] == "proposed"
        assert "sk-drillsecret" not in (jr.dir / "index.json").read_text(encoding="utf-8")
        jr.confirm([e["id"]], confirm=True)
        assert jr.stats()["active"] == 1

        # 2. gate failure -> rollback -> fixed -> verify
        mod = tmp / "app.py"
        mod.write_text("def f():\n    return 1\n", encoding="utf-8")
        gate = EditGate(tmp)
        gate.begin("app.py")
        mod.write_text("def f():\n    return 2\n", encoding="utf-8")
        r = gate.verify("app.py", run='python -c "import app,sys; sys.exit(0 if app.f()==2 else 1)"')
        if not r["ok"]:
            raise RuntimeError("expected verification success")
        gate.begin("app.py")
        mod.write_text("def f():\n    return 3\n", encoding="utf-8")
        r2 = gate.verify("app.py", run='python -c "import app,sys; sys.exit(0 if app.f()==2 else 1)"')
        if r2["ok"]:
            raise RuntimeError("expected failure")
        gate.rollback("app.py", confirm=True)
        assert mod.read_text(encoding="utf-8").strip().endswith("return 2")

        # 3. integrity tamper -> detect -> restore
        mem = tmp / "memory"
        mem.mkdir()
        (mem / "notes.md").write_text("v1", encoding="utf-8")
        ig = IntegrityGuard(tmp, watch=["memory"])
        ig.snapshot()
        ig.history_save("v1")
        (mem / "notes.md").write_text("tampered", encoding="utf-8")
        assert not ig.verify()["ok"]
        out = tmp / "restored"
        ig.history_restore(0, out, confirm=True)
        assert (out / "memory" / "notes.md").read_text(encoding="utf-8") == "v1"

        # 4. audit tamper -> verify fails -> restore from backup
        al = AuditLog(tmp)
        al.log("drill_step", "test")
        backup = tmp / "audit_backup"
        shutil.copytree(al.dir, backup)
        ok, errs, n = al.verify()
        assert ok, errs
        lines = al.file.read_text(encoding="utf-8").splitlines()
        for idx, line in enumerate(lines):
            if "drill_step" in line:
                lines[idx] = line.replace("drill_step", "tampered_step")
                break
        al.file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok2, errs2, _ = al.verify()
        assert not ok2
        shutil.rmtree(al.dir)
        shutil.copytree(backup, al.dir)
        ok3, errs3, _ = al.verify()
        assert ok3, errs3

        # 5. optional sealing roundtrip
        try:
            from agent_reliability import sealing
            if sealing.AVAILABLE:
                pw = tmp / "pw.txt"
                pw.write_text("drill-password", encoding="utf-8")
                src = tmp / "srcdir"
                src.mkdir()
                (src / "x.txt").write_text("secret", encoding="utf-8")
                sealed = sealing.seal_path(src, tmp / "out.sealed", pw)
                restored = tmp / "sealed_out"
                sealing.unseal_path(sealed, restored, pw)
                assert (restored / "srcdir" / "x.txt").read_text(encoding="utf-8") == "secret"
        except Exception:
            raise

        print("DRILL OK: journal/gate/guard/audit/sealing")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
