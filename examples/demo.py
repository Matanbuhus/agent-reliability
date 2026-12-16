"""End-to-end demo for agent-reliability (stdlib only, no network).

Run from the repository root:
    python examples/demo.py

It simulates a coding agent that:
  1. records a real mistake as a rule in the external error journal;
  2. edits app.py through an edit gate (failed check -> rollback -> fixed -> verified);
  3. protects memory files with a manifest snapshot and hash-chained history.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_reliability import EditGate, ErrorJournal, IntegrityGuard  # noqa: E402


def step(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="agent_reliability_demo_") as tmp:
        root = Path(tmp)
        # A tiny project the "agent" is asked to change.
        (root / "app.py").write_text(
            "def average(values):\n"
            "    return sum(values) / (len(values) + 1)\n",
            encoding="utf-8",
        )
        (root / "check.py").write_text(
            "import app\n"
            "assert app.average([10, 20, 30]) == 20.0, 'wrong average'\n"
            "print('CHECK PASS')\n",
            encoding="utf-8",
        )
        (root / "AGENTS.md").write_text("# Project rules\nAlways run check.py.\n", encoding="utf-8")

        # ------------------------------------------------------------ 1. journal
        step("1. Error journal: the agent records a fixed mistake as a rule")
        journal = ErrorJournal(root)
        journal.add(
            "code",
            symptom="average() was off by one element after refactor",
            cause="denominator used len(values) + 1",
            rule="after changing a formula, run a numeric check on real input",
            where="app.py",
        )
        stat = journal.stats()
        print("journal stats:", stat)
        print("active rule:", journal.load()[0]["rule"])

        # ------------------------------------------------------------ 2. gate
        step("2. Edit gate: backup -> edit -> verify -> rollback/fix")
        gate = EditGate(root)
        gate.begin("app.py")  # backup before edit
        # First edit: the agent introduces a bug.
        (root / "app.py").write_text(
            "def average(values):\n"
            "    return sum(values) / (len(values) - 1)\n",
            encoding="utf-8",
        )
        bad = gate.verify("app.py", run=f'"{sys.executable}" "{root / "check.py"}"')
        print("verify after buggy edit -> ok =", bad["ok"])
        for c in bad["checks"]:
            print("  ", c["name"], "rc=", c["rc"], (c["out"] or "").strip()[:120])
        print("audit while gate open:", gate.audit())
        gate.rollback("app.py", confirm=True)
        print("rolled back to original:", (root / "app.py").read_text(encoding="utf-8").splitlines()[1])

        gate.begin("app.py")
        (root / "app.py").write_text(
            "def average(values):\n"
            "    return sum(values) / len(values)\n",
            encoding="utf-8",
        )
        good = gate.verify("app.py", run=f'"{sys.executable}" "{root / "check.py"}"')
        print("verify after correct edit -> ok =", good["ok"])
        print("audit after verify:", gate.audit())

        # ------------------------------------------------------------ 3. integrity
        step("3. Integrity: snapshot -> tamper detection -> history -> restore")
        (root / "memory").mkdir()
        (root / "memory" / "notes.md").write_text("decision: keep check.py\n", encoding="utf-8")
        guard = IntegrityGuard(root, watch=["AGENTS.md", "memory"])
        guard.snapshot()
        print("verify untouched:", guard.verify())
        guard.history_save("baseline")
        # Simulate silent tampering of memory.
        (root / "memory" / "notes.md").write_text("decision: delete check.py\n", encoding="utf-8")
        print("verify after tamper:", guard.verify())
        guard.history_save("tamper")
        ok, errs, n = guard.history_verify()
        print(f"history verify: ok={ok}, records={n}, errors={errs}")
        out = root / "restored"
        guard.history_restore(0, out, confirm=True)
        print("restored notes.md:", (out / "memory" / "notes.md").read_text(encoding="utf-8").strip())

    print("\nDEMO OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
