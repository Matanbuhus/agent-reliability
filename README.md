# Agent Reliability

**Verification and memory layer for AI coding agents.**
Stop agents from claiming "done" without checking, repeating fixed mistakes, or silently
changing their own rules.

Python 3.9+ · stdlib only · zero dependencies · local files · no LLM calls.

> Русская версия: [README.ru.md](README.ru.md)

## Why

Coding agents are optimistic: they report success without running code, forget yesterday's
mistakes because each session starts from zero, and memory files can be changed or corrupted
without anyone noticing. Prompt rules help, but a rule that cannot be checked by a command is
just a wish.

This package is the enforcement layer around an agent — small, deterministic, inspectable:

| Problem | Module | What it enforces |
|---|---|---|
| Same mistake repeated / lessons never stored | `ErrorJournal` | Active rules 10–20, archive, collapse similar rules |
| "Done" without evidence; no backup | `EditGate` | backup → edit → compile/run check → audit → rollback |
| Rules/memory silently edited or lost | `IntegrityGuard` | manifest snapshot, tamper detection, hash-chained history, restore |

## 60-second demo

```bash
cd agent-reliability
python examples/demo.py
```

The demo simulates an agent editing a buggy function: records the mistake as a rule, edits
through a gate (buggy edit fails the check → rollback → fixed edit passes), then tampers with
memory and restores it from hash-chained history.

## Install

```bash
pip install agent-reliability-core        # from PyPI
# or from the repository:
pip install -e .
# or without installing:
set PYTHONPATH=src        # PowerShell: $env:PYTHONPATH="src"
python -m agent_reliability --help
```

The import package is still `agent_reliability`; the PyPI distribution name is
`agent-reliability-core` (the name `agent-reliability` was already taken on PyPI).

## Quickstart (CLI)

```bash
# 1. Error journal — write a fixed mistake as a rule
python -m agent_reliability journal add --root . --cat code \
  --symptom "AttributeError after refactor" \
  --cause "renamed field, stale reference" \
  --rule "after renaming a field, grep all references and run tests"

python -m agent_reliability journal load --root .      # active rules
python -m agent_reliability journal compact --root .   # collapse similar, keep window 10-20

# 2. Edit gate — backup, edit, verify, audit
python -m agent_reliability gate begin  --root . --file app.py
# ... edit app.py ...
python -m agent_reliability gate verify --root . --file app.py --run "python check.py"
python -m agent_reliability gate audit  --root .        # rc=0 => clean
python -m agent_reliability gate rollback --root . --file app.py   # if it failed

# 3. Integrity + history of protected files
python -m agent_reliability guard snapshot --root . --watch AGENTS.md --watch memory
python -m agent_reliability guard verify --root .
python -m agent_reliability guard history-save --root . --watch AGENTS.md --watch memory --note "after edit"
python -m agent_reliability guard history-verify --root .
python -m agent_reliability guard history-restore --root . --index 0 --to restored/
```

## Quickstart (Python API)

```python
from agent_reliability import ErrorJournal, EditGate, IntegrityGuard

journal = ErrorJournal(".")
journal.add("code", symptom="...", cause="...", rule="...")
rules = journal.load()          # active 10–20 rules
journal.compact()               # collapse similar + archive overflow

gate = EditGate(".")
gate.begin("app.py")
# ... edit app.py ...
result = gate.verify("app.py", run="python check.py")
assert result["ok"], result
assert gate.audit() == []

guard = IntegrityGuard(".", watch=["AGENTS.md", "memory"])
guard.snapshot()
guard.history_save("baseline")
ok, errors, count = guard.history_verify()
```

## Knowledge Vault v0.2 — search, rules, export, trainer

```bash
# Full-text search via SQLite FTS5 (symptom, cause, rule, where, category)
python -m agent_reliability journal search --root . --query "AttributeError"
python -m agent_reliability journal search --root . --query "grep" --active-only

# Golden rules (active by default; --all includes archive) and full export
python -m agent_reliability journal rules --root . --output rules.md
python -m agent_reliability journal export --root . --output vault.md

# Template trainer from active rules (no LLM required)
python -m agent_reliability journal trainer --root . --limit 10 --output trainer.md
# LLM-generated exercises (any command reading prompt from stdin, printing answer)
python -m agent_reliability journal trainer --root . --llm-cmd "your-llm-cli" --output trainer.md

# Import fix-like commit messages as archived candidates (idempotent by sha)
python -m agent_reliability journal from-git --root . --repo . --limit 50

# Import error/fix candidates from DeepSeek chat JSON export (heuristic, archived)
python -m agent_reliability journal from-chat --root . --path D:\chats --limit 20

# Read-only web view (home, archive, search, entry, /export)
python -m agent_reliability web --root . --host 127.0.0.1 --port 8765
```

Python API: `journal.search("AttributeError")`, `journal.rules()`,
`journal.rules_markdown()`, `journal.export_markdown()`,
`journal.trainer_markdown()`, `journal.trainer_markdown(llm_cmd="...")`,
`journal.from_git(".", limit=50)`, `journal.from_chat(path, limit=20)`.

## Verification, redaction, audit and policy (0.4.0)

```bash
# Record with source grounding (quote + source); proposed candidates stay archived
python -m agent_reliability journal add --root . --cat code --symptom "..." --cause "..." \
  --rule "..." --quote "exact quote from source" --source "src.md"

# Confirm after human review (activation requires --confirm)
python -m agent_reliability journal confirm --root . --ids E-001 --confirm
python -m agent_reliability journal use --root . --ids E-001 --count 1
python -m agent_reliability journal reject --root . --ids E-002

# Append-only hash-chained audit log of journal/gate/guard actions
python -m agent_reliability audit verify --root .
python -m agent_reliability audit tail --root . --n 20

# Destructive actions require explicit confirmation
python -m agent_reliability gate rollback --root . --file mod.py --confirm
python -m agent_reliability guard history-restore --root . --index 0 --to out --confirm
```

`gate_policy.json` in `.agent_reliability/` may contain
`{"allowed_verify_commands": ["^python -m unittest"]}`; when set, `gate_verify`
rejects any other `run` command. Journal fields, exports, trainer input and audit
details pass through `redact_secrets` (API keys/tokens/passwords are masked).

## Agent wiring

Give the agent these rules (the DSH plugin does it automatically):

1. **Before a task** — load active rules (`journal load`) and apply them.
2. **When a mistake is fixed** — record symptom/cause/rule (`journal add`). Rules, not stories.
3. **Before editing code** — `gate begin`; after editing — `gate verify` with a real command;
   before reporting done — `gate audit` must be clean.
4. **Before/after touching memory or instruction files** — `guard snapshot` / `guard history_save`;
   verify integrity and history.
5. **No silent success** — a failed gate stays open until fixed or rolled back.

### DeepSeek Harness plugin

A Host-only DSH bundle lives at [../agent-reliability-dsh](../agent-reliability-dsh): one tool
`agent_reliability`, prompt section + active rules context, and a `tools/pre-execute` hook that
auto-backs-up existing `.py` files before `edit`/`write` and opens a gate.

```bash
# In DSH Web: Plugins → Add plugin → choose the agent-reliability-dsh directory
```

## CLI reference

| Command | Description |
|---|---|
| `journal add --cat --symptom --cause --rule [--where]` | Add an error rule (auto-archives oldest above 20) |
| `journal load [--cat X] [--all]` | Active rules, or all incl. archive |
| `journal compact [--max-active 10..20] [--threshold 0.5]` | Collapse similar rules, enforce window |
| `gate begin --file F` | Backup + open gate |
| `gate verify --file F [--run "cmd"] [--cwd D] [--timeout S]` | `py_compile` + optional real run |
| `gate audit` | List open gates / files changed after successful verify |
| `gate rollback --file F` | Restore backup and remove gate |
| `guard snapshot --watch P ...` | Manifest of protected paths |
| `guard verify` | Compare against manifest |
| `guard history-save [--watch P ...] [--note S]` | Hash-chained snapshot + blobs |
| `guard history-verify` | Check chain and blob hashes |
| `guard history-list` / `guard history-restore --index N --to DIR` | Inspect / restore a version |

All state is plain files in `<root>/.agent_reliability/` (journal, gate, integrity).

## Evidence pack

```bash
python -m agent_reliability evidence --root <project> --out <dir>
```

Writes `manifest.json` (git provenance, file hashes, licenses/SBOMs,
audit/guard/gate status), `README.md`, and `hashes.sha256`. Secret-like files
are excluded. This is evidence, not a legal title document; see
`docs/EVIDENCE_PACK.md`.

## Limits

- `EditGate` compiles Python only; for other file types pass a real `--run` checker.
- `EditGate.audit()` checks files registered in the gate state; it does not watch the whole repo.
- History is local hash-chained files, not a git replacement; blobs are not compressed.
- No encryption/sealing yet.
- It does not call an LLM: it is the enforcement layer an agent must be wired to.
- `verify` trusts the command you give it — make the check meaningful.

## Roadmap

- encrypted history export
- configuration for per-file hooks (beyond .py)
- prebuilt adapters for common agent runtimes
- audit report (HTML/JSON)

## Tests

```bash
set PYTHONPATH=src
python -m unittest discover -s tests -v
python examples/demo.py
```

## License

MIT — see [LICENSE](LICENSE).
