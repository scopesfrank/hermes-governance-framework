#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end demo of the fail-closed release gate.

Drives the *real* ``gate/release_gate.py`` through all four FSM states
(BASELINE -> CLOSED -> OPEN -> ERROR), including an unreadable state file,
using only temporary files, so the transition behaviour can be observed
without any external feed.

It does not re-implement the gate - it calls the shipped gate as a subprocess
and reports the state it emitted on stdout, exactly as a pipeline consumer
would. Exit code is 0 only if every expected state was observed.

Run:
    python examples/demo_gate.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / "gate" / "release_gate.py"


def run_gate(source: Path, state: Path, mode: str = "lines") -> tuple[str, str]:
    """Call the shipped gate and return (emitted_state, full_stdout)."""
    proc = subprocess.run(
        [sys.executable, str(GATE),
         "--source", str(source), "--state", str(state), "--mode", mode],
        capture_output=True, text=True,
    )
    out = proc.stdout
    state_line = next((l for l in out.splitlines() if l.startswith("GATE=")), "GATE=?")
    return state_line.split("=", 1)[1].strip(), out


def main() -> int:
    results: list[tuple[str, str, bool]] = []  # (scenario, observed, ok)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        signal = tmp / "signal.txt"
        state = tmp / "state.json"

        # --- Scenario 1: first ever run -> BASELINE -------------------------
        signal.write_text("vid-001\nvid-002\n", encoding="utf-8")
        observed, _ = run_gate(signal, state)
        results.append(("1. first run (no state yet)", observed, observed == "BASELINE"))
        # The acting agent records the baseline state once (no action in BASELINE):
        state.write_text(json.dumps({"seen_ids": ["vid-001", "vid-002"]}), encoding="utf-8")

        # --- Scenario 2: same signal again -> CLOSED ------------------------
        observed, _ = run_gate(signal, state)
        results.append(("2. same signal, nothing new", observed, observed == "CLOSED"))

        # --- Scenario 3: a genuinely new event -> OPEN ----------------------
        signal.write_text("vid-001\nvid-002\nvid-003\n", encoding="utf-8")
        observed, out3 = run_gate(signal, state)
        results.append(("3. one new event (vid-003)", observed, observed == "OPEN"))

        # --- Scenario 4: signal unreachable -> ERROR (fail-closed) ----------
        observed, _ = run_gate(tmp / "does-not-exist.txt", state)
        results.append(("4. signal unreachable", observed, observed == "ERROR"))

        # --- Scenario 5: state file exists but is corrupt -> ERROR ----------
        # A truncated/unparsable state file must NOT be treated as a first run
        # (BASELINE), otherwise re-initializing would overwrite the seen set.
        broken_state = tmp / "broken_state.json"
        broken_state.write_text('{"seen_ids": ["vid-001", ', encoding="utf-8")
        observed, out5 = run_gate(signal, broken_state)
        unchanged = broken_state.read_text(encoding="utf-8") == '{"seen_ids": ["vid-001", '
        results.append((
            "5. unreadable state file",
            observed,
            observed == "ERROR" and "REASON=" in out5 and unchanged,
        ))

    # --- Report -------------------------------------------------------------
    width = max(len(s) for s, _, _ in results)
    print("Gate FSM demo - observed transitions")
    print("-" * (width + 22))
    for scenario, observed, ok in results:
        print(f"  {scenario:<{width}}  ->  GATE={observed:<8} [{'OK' if ok else 'FAIL'}]")

    print("\nRaw gate output for scenario 3 (the OPEN transition):")
    print("-" * 60)
    for line in out3.splitlines():
        print(f"  {line}")

    ok_all = all(ok for _, _, ok in results)
    print("\nRESULT:", "all five scenarios matched" if ok_all else "MISMATCH - see FAIL above")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
