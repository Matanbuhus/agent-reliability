# agent-reliability command map

All commands accept `--root <dir>` where shown; state lives in `<root>/.agent_reliability/`.

## Journal

- `journal rules --root .` — active rules (what the agent must apply).
- `journal load --root . --all` — active + archived.
- `journal add ... --status proposed --quote "..." --source "..."` — add candidate only.
- `journal confirm --root . --ids E-001,E-002 --confirm` — human-approved activation.
- `journal use --root . --ids E-001 --count 1` — usage counter.
- `journal reject --root . --ids E-003` — reject candidate.
- `journal search --root . --query "..."` — FTS search.
- `journal export --root . --output golden_rules.md` — golden rules.
- `journal compact --root . --max-active 20` — archive/collapse active window.

## Gate

- `gate begin <file> --root .` — backup + open gate.
- `gate verify <file> --root . --run "<command>" [--cwd dir]` — py_compile + real check.
- `gate audit --root .` — no open/failed gates (rc=0).
- `gate rollback <file> --root . --confirm` — destructive, human approval only.

## Integrity / audit

- `guard snapshot --root . --watch file1 dir2`
- `guard verify --root .`
- `guard history save --root . --note "..."`
- `guard history verify --root .`
- `guard history restore --root . --index N --to out --confirm` — human approval only.
- `audit verify --root .`
- `audit tail --root . --n 20`

## Readiness

- `journal ready --root . --min-uses 2 [--cat code]` — proposed candidates with
  `uses >= min_uses` (or `verified_on_new_task`); read-only, never auto-confirms
  or activates. Human confirmation still uses `journal confirm --confirm`.

## Financial ledger (dry-run)

- `finance-ledger dry-run --policy policy.json --events events.jsonl [--out summary.json]`
- `finance-ledger summary --policy policy.json --ledger ledger.jsonl`
- Events: `deposit`, `trade` (`pnl`, `fee`), `funding` (`amount`), `expense` (`amount`, `category`).
- `finance-ledger import-hyperliquid --address 0x... --out DIR --policy policy.json`
  — read-only public Hyperliquid import (`raw.json`, `events.jsonl`, `summary.json`);
  no keys, no trading, reconciliation against spot USDC.
- Computes principal, trading net (incl. funding), agent expense payable, net profit,
  reserve, 50/50 split; no wallet integration. See `docs/FINANCIAL_LEDGER.md`.

## Project start

- `project init --out . [--force]` — create `PROJECT_BRIEF.md`,
  `AGENT_RULES.md`, `ACCEPTANCE_CHECKLIST.md`; refuses to overwrite without
  `--force`. Fill the brief and get the plan approved before coding.

## Financial action policy

- `finance-policy check --file policy.json [--strict]` — validate an agent
  financial-action policy (waterfall, 50/50 split after reserve, principal
  protected, human-only withdrawals, no secrets). Spec only: no wallet
  integration. See `docs/AGENT_FINANCIAL_POLICY.md` and
  `docs/financial_policy.example.json`.

## Evidence pack

- `evidence --root . --out evidence-pack [--no-git]` — manifest with git
  provenance, file hashes, licenses/SBOMs, audit/guard/gate status plus
  `README.md` and `hashes.sha256`. Secret-like paths are excluded. Evidence,
  not a title document.

## Keys / sealing / profiles

- `keys generate --out path/private.pem --public path/public.pem`
- `seal --source dir --out file.sealed --password-file pw.txt`
- `unseal --source file.sealed --out dir --password-file pw.txt`
- `security init --root . --profile strict`
- `security show --root .`

## DSH

The `agent_reliability` tool exposes the same actions. Destructive actions (`journal_confirm`, confirmed `journal_add`, `gate_rollback`, `guard_history_restore`, protected-path edits) return a DSH `ask` approval decision.
