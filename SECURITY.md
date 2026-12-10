# Security Policy

## Reporting a vulnerability

Please report suspected vulnerabilities **privately** - do not open a public issue.

- Preferred: GitHub's [private vulnerability reporting](https://github.com/scopesfrank/hermes-governance-framework/security/advisories/new).
- Alternatively, reach out via [LinkedIn](https://linkedin.com/in/scotti-frank).

## Scope

In scope: the gate implementations under `gate/` and `compliance/`, and their
command-line interfaces.

## Design properties relevant to security

- The gate is **read-only**: it never writes state, so it cannot be tricked into consuming a
  signal or locking itself open.
- On any ambiguity the gate is **fail-closed** (`ERROR`), never fail-open.
- The framework is **dependency-light** (standard library only where possible) to keep the
  audit surface small.

## What this repository is not

This is a **reference architecture and reusable extract**, not a product. It contains no
production code, data or credentials. See `DISCLAIMER.md`.
