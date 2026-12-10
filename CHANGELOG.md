# Changelog

All notable changes to this project are documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
