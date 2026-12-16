# Risk register (living document)

Scale: likelihood/impact 1–5; owner: project maintainer.

| ID | Risk | L | I | Mitigation | Status |
|---|---|---:|---:|---|---|
| R1 | Unreviewed proposed rule becomes active | 2 | 4 | imports stay proposed; `confirm --confirm`; DSH human approval | mitigated |
| R2 | Quote/rule hallucinated by LLM | 3 | 3 | verbatim quote check against source; field validation | mitigated |
| R3 | Prompt injection via chats/web/MCP | 4 | 4 | untrusted delimiters; MCP allowlist; sandbox/approval | partial |
| R4 | Secrets leak into journal/logs | 2 | 5 | redaction + keep keys in DSH secret manager | partial (old files) |
| R5 | Tampering with local audit/history | 2 | 4 | hash chain + head anchor + Ed25519 option | partial (no external anchor) |
| R6 | Agent self-approves destructive action | 2 | 5 | DSH approval at tools/pre-execute; CLI --confirm | mitigated in DSH; local CLI still flag-based |
| R7 | Malicious dependency/artifact | 2 | 4 | SLSA provenance/SBOM, CI, minimal deps | partial |
| R8 | Runaway resource usage | 3 | 2 | timeouts, max tokens, allowlist | partial |
| R9 | Data loss from rollback/restore | 2 | 3 | backup + audit + confirmation | mitigated |
| R10 | Old vault entries lack quote/source | 4 | 2 | review/legacy flag; new entries grounded | known |

Review cadence: on each release and after every incident.
