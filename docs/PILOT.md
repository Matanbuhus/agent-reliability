# Pilot kit — measuring value in a real project

Goal: verify in 2 weeks that the layer changes agent behavior, using the project's own
artifacts (no telemetry, no network).

## Setup

1. Choose one repository and one agent workflow (e.g. bug-fix or feature tasks).
2. Install:
   `pip install -e /path/to/agent-reliability` (or use `PYTHONPATH=src`).
3. DSH users: install the `agent-reliability-dsh` bundle (auto local backup before edit/write
   on existing `.py`, journal rules in prompt).
4. Ask the agent to follow the workflow:
   - start: `python -m agent_reliability journal load --root .`
   - after fixing a mistake: `journal add` (symptom / cause / rule)
   - after editing: `gate verify --file ... --run "<real check>"`, then `gate audit`
   - after editing protected memory/docs: `guard snapshot` / `guard history-save` + `verify`.
5. Protect the instruction/memory files:
   `guard snapshot --root . --watch AGENTS.md --watch memory`.

## Baseline (week 0) vs pilot (weeks 1–2)

Record for each task (same agent + same project):

| Metric | How to count |
|---|---|
| "Done" without a real check | Tasks where the final answer claimed success while `gate audit` had an open gate or no verify was run |
| Repeated mistakes | Same root cause appearing twice (journal entries or reviewer notes) |
| Rollbacks | `gate_rollback` calls / failed verifies that required rollback |
| Review time per change | Minutes from "done" to accepted diff |
| Silent memory edits | `guard verify` failures not made by the owner |
| Journal rules added | Active rules and archive size (`journal load --all`) |

Open gates at the end of a session can be listed with:

```bash
python -m agent_reliability gate audit --root .
```

Integrity snapshot at the end of the pilot:

```bash
python -m agent_reliability guard verify --root .
python -m agent_reliability guard history-verify --root .
```

## Success criteria (suggested)

- "Done" without check: down by at least 50% vs baseline.
- Repeated mistakes: at least one previously repeated mistake not repeated because of an
  active rule.
- Any attempt to change protected memory is detected by `guard verify`.
- Review time does not grow (no bureaucracy overhead).

## What to send back

- `gate audit` output at end of each day.
- Counts from the table (baseline vs pilot).
- 2–3 anonymized examples of rules added / gates that caught a bad edit.
