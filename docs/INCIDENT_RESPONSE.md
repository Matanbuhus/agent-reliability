# Incident response playbook (lightweight)

1. **Stop** the affected agent/tool. Do not delete evidence.
2. **Preserve**: copy `.agent_reliability/audit/actions.jsonl`, `head.json`,
   `public_key.pem`, journal and gate state. Run `audit verify` and `guard history-verify`.
3. **Assess**: which actions (journal_confirm/rollback/restore/import) happened,
   which files/credentials were touched; check secret exposure with `redact_secrets`
   and rotate any exposed keys.
4. **Contain**: revoke tokens, restore from a known-good backup (`gate rollback --confirm`,
   `guard history-restore ... --confirm`), isolate the workspace.
5. **Recover**: re-run tests, `gate audit`, `audit verify`, `guard verify`; confirm
   active journal only contains reviewed rules.
6. **Learn**: add a proposed error entry with `quote`/`source` and confirm after
   review; update threat model/risk register if a new class appeared.
7. **Report**: record timeline and impact; do not hide errors.

Escalation: human owner must confirm all destructive recovery actions.
