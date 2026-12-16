# Security policy

## Reporting

Report vulnerabilities privately through GitHub Security Advisories
(**Security → Report a vulnerability** on the repository page) for
`Matanbuhus/agent-reliability` or `Matanbuhus/agent-reliability-dsh`. Do not open
a public issue for an exploitable problem. Please include affected version,
reproduction steps and impact; do not include real secrets in reports.

## Security model (short)

This toolkit is a local layer. It provides:

- edit gates with backup, `py_compile`, real-command verification and rollback;
- knowledge entries with `quote`/`source`, `proposed → confirmed` statuses and usage counts;
- secret redaction in journal fields, exports, trainer and audit details;
- an append-only hash-chained audit log (optional Ed25519 signatures);
- safe defaults for destructive actions (human approval through DSH; CLI `--confirm`);
- optional AES-256-GCM sealing for exports with PBKDF2-SHA256;
- supply-chain provenance/SBOM for releases.

It does **not** replace OS-level isolation, DSH sandboxing/approval configuration,
or code review. A process with full filesystem access can modify local files unless
the host/OS enforces a boundary; use DSH approval/sandbox and proper file
permissions for real separation. Prompt-injection defenses reduce risk but cannot
guarantee immunity.

## Configuration

`.agent_reliability/security.json` profiles: `explore`, `standard`, `strict`
(see `python -m agent_reliability security init --profile strict`).
`gate_policy.json` can restrict `verify` commands and timeouts.
Signing key: `AGENT_RELIABILITY_SIGNING_KEY` (PEM Ed25519; keep it outside the
workspace, ideally in the DSH env/secret manager).
