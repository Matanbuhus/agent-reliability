# Threat model (working document)

Assets: journal/Knowledge Vault, policy and audit state, protected files, credentials,
release artifacts, and the truthfulness of "done" claims.

## Trust boundaries

- **Agent process / DSH host**: the host owns human approval and sandbox policy.
  The agent may be influenced by untrusted text (prompt injection).
- **Workspace vs meta**: `.agent_reliability/` holds policy, audit, approvals and
  integrity history; editing it requires DSH human approval.
- **Local credentials**: API keys must never enter journal/export/audit; redaction
  is best-effort plus process control (keep keys in the DSH secret manager).

## Main threats → controls

| Threat | Examples (OWASP / ATLAS) | Controls implemented | Remaining gap |
|---|---|---|---|
| Prompt injection / tool poisoning | LLM01, MCP tool descriptions | untrusted `<untrusted_input>` delimiters; journal statuses; MCP allowlist; active rules | full prevention impossible; no semantic scanner yet |
| Excessive agency | LLM06 | DSH approval for destructive actions; verify allowlist; defaults | OS-level sandbox must be configured in DSH |
| Memory/knowledge poisoning | LLM04 | quote grounding, proposed/confirmed, audit trail | old vault entries may predate grounding; human review needed |
| Secret disclosure | LLM02 | `redact_secrets`; keep keys out of prompts | old files/logs are not retroactively scrubbed |
| Improper output handling | LLM05 | JSON/schema validation, field length caps, escaping | model-generated text in custom renderers needs review |
| Supply chain | LLM03 | provenance/SBOM attestations, CI, pins | SBOM is a workflow artifact, not yet a release asset |
| Unbounded consumption | LLM10 | timeouts, per-tool timeouts, verify policy | no global token/cost budget yet |
| Tampering with local audit | integrity | hash chain + head anchor + optional Ed25519 | no external timestamp/transparency log yet |
| Identity / multi-tenant | — | none locally | RBAC/SSO/OIDC for hosted version later |

## Out of scope (for the local tool)

Network isolation, container runtime security, OS account separation, external
SIEM, and legal/compliance certification. These belong to DSH/OS deployment or the
future hosted service.
