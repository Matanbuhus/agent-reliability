# Changelog

## 0.8.9 — 2026-12-18

- Policy calibration for real Hyperliquid account: `fees.builder_fee_treatment`
  (not_deducted_from_spot_usdc / deducted_from_profit / unknown),
  `distribution` cadence + approval, Hyperliquid allowlist semantics.
- Ledger now reports builder fee total and can deduct it when policy says
  `deducted_from_profit`; observed Hyperliquid balance matches without deduction.
- Calibrated policy/facts saved under `finance/hyperliquid-<address>/`.
- Tests: 56 total.

## 0.8.8 — 2026-12-18

- New `finance-ledger import-hyperliquid`: read-only import from public Hyperliquid
  API (`userFills`, `userFunding`, `userNonFundingLedgerUpdates`,
  `spotClearinghouseState`, `clearinghouseState`, `openOrders`) by public address.
- Saves `raw.json`, `events.jsonl`, `summary.json`; reconciles ledger estimate
  with spot USDC; reports fills/funding/builders fees and open positions.
- Ledger supports `funding` events and includes funding in trading net.
- Read-only: no private keys, no signing, no trading.
- Tests: 55 total.

## 0.8.7 — 2026-12-18

- New `finance-ledger dry-run|summary`: JSON/JSONL events (`deposit`, `trade`
  with pnl/fee, `expense` with category), policy-validated waterfall:
  principal, trading net, expenses paid/payable, net profit/loss carryforward,
  reserve, 50/50 split and agent fund. No wallet integration.
- Example ledger and docs (`docs/FINANCIAL_LEDGER.md`).
- Tests: 52 total.

## 0.8.6 — 2026-12-18

- New `project init --out DIR [--force]`: copies `PROJECT_BRIEF.md`,
  `AGENT_RULES.md`, `ACCEPTANCE_CHECKLIST.md` (no silent overwrite).
- Templates formalize: fact vs hypothesis, plan before action, scope, acceptance
  criteria, cost budget, legal/ownership notes, financial-action restrictions.
- Agent Skill workflow now starts with `project init`; command reference updated.
- Tests: 47 total.

## 0.8.5 — 2026-12-18

- Agent financial-action policy specification (`docs/AGENT_FINANCIAL_POLICY.md`)
  and example config (`docs/financial_policy.example.json`):
  - equal 50/50 economic split after agent expenses and reserve;
  - principal protected, high-water mark / loss carryforward, realized profit only;
  - human-only withdrawals, allowlists, hot-wallet/treasury separation;
  - no wallet integration.
- New `finance-policy check --file policy.json [--strict]` validator: roles,
  split invariants, limits, approvals, no secret-like fields, allowlist warnings.
- Tests: 44 total.

## 0.8.4 — 2026-12-18

- New `journal ready --min-uses N [--cat CATEGORY]`: lists proposed rules with
  enough `uses` (or `verified_on_new_task`) for human review; read-only, never
  confirms/activates automatically.
- Ready entries include `ready_reasons`; confirmed/rejected/excluded by category.
- Tests: 40 total (4 ready tests: threshold, human gate, category, verified flag).

## 0.8.3 — 2026-12-18

- New `evidence` CLI command: local evidence pack (`manifest.json`, `README.md`,
  `hashes.sha256`) with git provenance, per-file SHA-256, license/SBOM
  detection, audit verify/tail, guard verify/history, gate audit and journal stats.
- Secret-like paths are excluded from hashing and content; pack verified by
  tests (no secrets, pack hashes, initialized audit/guard state).
- Docs: `docs/EVIDENCE_PACK.md`; skill command reference updated.
- 36 tests.

## 0.8.2 — 2026-12-17

- Active-window overflow now keeps rules with higher `uses` / more recent `last_used`
  (archives least-used/oldest first) — suggested by PIXART Studio in comments.
- Collapsing similar rules sums `uses` and carries the latest `last_used`.
- 33 tests (active-window usage preference).

## 0.8.1 — 2026-12-17

- Finance policy reference: **all** finance/trading/economy articles must carry a
  disclaimer and conflict-of-interest disclosure; `claims-check --strict` is the gate.

## 0.8.0 — 2026-12-17

- Portable **Agent Skill** (`skills/agent-reliability/SKILL.md` + commands/finance
  references) usable outside DSH (Claude Code and compatible agents).
- Finance-content checklist and disclaimer in the skill references.
- Core tooling unchanged; 32 tests.

## 0.7.0 — 2026-12-17

- `ErrorJournal.add_many()` bulk import: one index write and one FTS reindex instead of
  O(n²) per-record rewrites.
- Atomic journal index writes (`temp + fsync + os.replace`) for `index.json`,
  `INDEX.md`, `ARCHIVE.md`; fixes torn index on interrupted import.
- 32 tests (bulk import + redaction + atomic temp cleanup).

## 0.6.0 — 2026-12-17

- Signed commits/tags enforced; CI verifies SSH signatures; branch protection
  requires signed commits and linear history.
- CodeQL + Dependabot workflows; expanded fuzz tests (31 core + 7 pipeline).
- SBOM uploaded as release asset alongside provenance attestations.
- Audit signing config via `security.json`; legacy unsigned audit prefix accepted.
- GitHub private vulnerability reporting enabled; security drill script/report.
- Legal/compliance templates prepared on disk (`D:\agent-reliability-stage-c\legal`).

## 0.5.0 — 2026-12-17

Stage A/B security hardening:

- DSH plugin requests **real human approval** via `tools/pre-execute` (`ask`) for
  destructive actions and protected paths; MCP allowlist enforced; prompt injection
  guidance added; `journal_add` defaults to proposed.
- Ed25519 signing for audit log (`keys generate`, `AGENT_RELIABILITY_SIGNING_KEY`).
- AES-256-GCM + PBKDF2 sealing (`seal` / `unseal`) with optional `cryptography` extra.
- Security profiles (`security.json`: explore/standard/strict), `security show/init`.
- Prompt-pipeline wraps untrusted input and caps record field lengths.
- Threat model, risk register, incident response playbook, SECURITY.md.
- 28 tests.

## 0.4.0 — 2026-12-16

Security hardening follow-up to research of OWASP LLM Top 10 / NIST / SLSA:

- Verification: journal entries store `quote`, `source`, `status` (`proposed|confirmed|rejected`)
  and `uses`; `confirm(ids, confirm=True)`, `use(ids, count)`, `reject(ids)`;
  prompt-pipeline requires verbatim `quote` and validates it against the source text
  before writing `records.json`; imports stay `proposed` until confirmed.
- Secret redaction (`redact_secrets`) for journal fields, exports, trainer and audit details.
- Append-only hash-chained audit log (`audit verify`, `audit tail`) for journal/gate/guard actions.
- Dangerous-action policy: `gate_policy.json` allowlist for `verify` commands;
  explicit confirmation for rollback, history restore and journal confirmation.
- Supply chain: SLSA build provenance + CycloneDX SBOM attestations in PyPI/npm
  workflows; new `docs/SUPPLY_CHAIN.md`.
- 25 tests.

## 0.3.0 — 2026-12-16

- `ErrorJournal.from_chat()` + CLI `journal from-chat`: import error/fix candidates from DeepSeek chat JSON exports as archived candidates (heuristic, idempotent by `where`).
- `trainer_markdown(llm_cmd=...)` + CLI `journal trainer --llm-cmd "..."`: LLM-generated exercises per active rule with template fallback.
- Read-only web view: `python -m agent_reliability web --root . --host 127.0.0.1 --port 8765` (home, archive, search, entry, /export).
- DSH plugin actions: `journal_from_chat`, `llm_cmd` parameter for `journal_trainer`.
- 3 new tests (15 total).

## 0.2.2 — 2026-12-16

- Fix `agent_reliability.__version__` to match package metadata (was 0.1.0).

## 0.2.1 — 2026-12-16

- PyPI distribution name: `agent-reliability-core` (import package stays `agent_reliability`).
- Fix Windows console encoding in CLI: UTF-8 stdout/stderr reconfigure (prevents
  `UnicodeEncodeError` on Russian text / symbols such as ≈ or → in `journal load`).

## 0.2.0 — 2026-12-16

- **Knowledge Vault v0.2** in `ErrorJournal`:
  - SQLite FTS5 full-text `search()` over symptom/cause/rule/where/category (with fallback scan);
  - `rules()` / `rules_markdown()` golden-rules view;
  - `export_markdown()` full journal export;
  - `trainer_markdown()` exercise generator;
  - `from_git()` importer for fix-like commit messages (archived candidates, idempotent by sha);
  - `cause` is now stored in the journal index.
- CLI: `journal search|rules|export|trainer|from-git`.
- DSH plugin: new tool actions `journal_search|journal_rules|journal_export|journal_trainer|journal_from_git`.
- 4 new tests (12 total).

## 0.1.0 — 2026-12-16

- Initial public release.
- `ErrorJournal`: active window 10–20, archive, similarity collapse, stats.
- `EditGate`: backup → verify (py_compile + real run) → audit → rollback.
- `IntegrityGuard`: manifest snapshot, tamper detection, hash-chained history, restore.
- CLI (`python -m agent_reliability`) and Python API.
- `examples/demo.py` end-to-end demo, 8 unit tests, MIT license.
