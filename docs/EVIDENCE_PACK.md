# Evidence pack

A local, self-contained package that records project provenance and integrity
state. It is useful for audits, investor questions, disputes and preparation
for voluntary registration — **it is evidence, not a title document**.

## Command

```powershell
python -m agent_reliability evidence --root <project> --out <dir>
```

Options:
- `--no-git` — do not query git provenance;
- `--max-files N` — cap hashed files (default 5000).

## Output

- `manifest.json`:
  - `schema`, `generated_at`, `tool`, `project`;
  - `git`: HEAD, branch, dirty state, tags (if available);
  - `files.hashes`: relative path → sha256 + size;
  - `licenses`, `sboms`: detected files;
  - `agent_reliability`: audit verify/tail, guard verify/history, gate audit, journal stats;
  - `warnings`, `ok`, `note`.
- `README.md`: human-readable summary and warnings;
- `hashes.sha256`: SHA-256 of `README.md` and `manifest.json` (pack integrity).

## Safety

- Secret-like paths (`.env*`, `*.pem`, `*.key`, `id_rsa*`, `tokens.json`,
  `credentials*`, `secrets*`) are **not hashed and never read into the pack**;
  only their path names appear in `skipped_sensitive`.
- Private keys, passwords, tokens and full absolute project paths are not
  included.
- Audit tail records come from the redacted audit log.

## Verification semantics

- `warnings` reports missing/broken `.agent_reliability` state, audit
  signature/chain errors, guard/history errors, gate problems, missing git,
  or file-list truncation.
- `ok` is `true` only when there are no warnings.
- A clean pack does not prove ownership or non-infringement; contracts,
  employee/contractor terms and license compliance must be checked separately.
