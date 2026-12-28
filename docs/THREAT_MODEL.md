# Threat model

The framework's job is to make autonomous, multi-agent workflows **accountable**. Its
threat model is therefore less about classic network attacks and more about the ways a gate
can *fail to guard*.

## Assets

- The **authorization decision** (OPEN / CLOSED / BASELINE / ERROR) in front of a consequential action.
- The **evidence** attached to each decision (why the gate opened or stayed closed).
- The **state** the release gate reads (which events it has already acted on).

## Failure modes the framework guards against

| Threat | Description | Mitigation |
|---|---|---|
| Silent autonomy | An agent acts because a heuristic fired, not because policy approved it | A gate sits in front of every consequential action; nothing acts without `GATE=OPEN` |
| Standing error | A rolling window moves and looks like a "new event", or a transient failure looks like "no change" | State is explicit (`SEEN_BEFORE` / `IN_SIGNAL_NOW`); the gate compares against stored state |
| Fail-open on ambiguity | An unreadable/unparsable signal is treated as "go" | **Fail-closed**: unreadable input -> `GATE=ERROR`, never open |
| Corrupt state read as first run | A truncated/unparsable state file is mistaken for "no prior state" (`BASELINE`), so re-initializing overwrites the seen set | An existing but unreadable/unparsable state file -> `GATE=ERROR`; only an absent file yields `BASELINE` |
| State corruption by the gate | A failed action consumes the signal and locks the system | The gate is **read-only**; the acting agent advances state only *after* success |
| Lost audit trail | Nobody can reconstruct why an action was authorized | Every run prints machine-readable evidence to stdout |
| Unauthorized publication | An unreviewed artifact is published | `compliance/prepublish_gate.py` blocks by default |

## Out of scope / assumptions

- The framework assumes the **host** and the **state file** are trusted; it does not defend against a
  local attacker who can rewrite state directly.
- It is a **reference implementation**, not a hardened service. Treat it as a pattern to adopt,
  not a drop-in that protects a network boundary.
- Detection quality depends on the signal source being meaningful; the gate decides *whether* to
  act, not *whether the action is a good idea*.
