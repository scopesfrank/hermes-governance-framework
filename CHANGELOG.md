# Changelog

All notable changes to this project are documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Documented the current architecture delta (2026-12-24): a shared knowledge store with per-agent
  write scopes and page metadata/hygiene; a dispatch core with a per-run authorization record and
  a direct path for tool-less write-block orders (one model call without tools, chosen by the
  dispatcher from the record); a fail-closed budget gate (worst-case estimate from a local price
  table against the per-run and daily cap) and run discipline (baseline hash, backup,
  checkpoint/rollback per wave); a guard layer of pre-tool-call hooks with a default-deny
  allowlist policy engine per profile, a central path resolver, a secret read boundary, a
  terminal write boundary limited to safe roots, git state protection and self-protection; and
  the orchestrator's script boundary.
  Files: `ARCHITECTURE.md`, `README.md`, `README.de.md`.

### Changed
- Aligned the handover and escalation rules with the current team protocol: a task handover is
  passed as **separate fields** (objective / facts / output format / deadline) instead of a
  hand-built `TASK: ... | OWNER: ... | DUE: ...` string, and escalation now goes to the
  **orchestrator** rather than directly to the human - triggered by budget overrun, the loop limit
  or an unresolved conflict between two specialists, with **two correction loops per task by
  default** (raisable by the requester) and a per-task budget in tokens **and** time.
  Files: `ARCHITECTURE.md`, `docs/governance-policy.md`, `README.md`, `README.de.md`.

## [0.1.0] - 2026-12-10
Initial public snapshot (sanitized). The repository does not contain the original private
commit history - see "Development & provenance" in the README.

### Added
- `gate/release_gate.py` - a dependency-free, read-only, fail-closed gate state machine
  (BASELINE / OPEN / CLOSED / ERROR).
- `compliance/` - two fail-closed gates (pre-publish artifact gate, workflow data-quality +
  attestation conformance) with a unified runner (`compliance/gates.py`).
- `docs/` - formal gate definition, governance policy, AI-Act Article 50 mapping, production hardening notes.
- `examples/demo_gate.py` - a runnable demonstration of all four gate states.
