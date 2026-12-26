# Architecture (abstracted)

This document describes the fleet/agent architecture that the gate and policy layers were
built to govern - abstracted and with all deployment specifics removed.

## 1. Roles

**Orchestrator (single point of contact).**
Exactly one agent faces the human user and owns coordination. It triages, frames tasks,
delegates to specialists, and synthesizes results. It does not do deep specialist work itself.
This keeps the user-facing channel single-owner and the context budget small.

**Specialist agents.**
Each has a narrow, declared mission (e.g. build, write, review, verify). They are strictly
scoped and are handed *one* task with context and acceptance criteria.

**Independent reviewer / compliance gate.**
A separate agent that is *not* the author of the artifact. Its job is to re-check work against
the policy before anything ships. The author never certifies its own output.

Key rule: **exactly one owner per task.** The same task is never dispatched to two agents.

## 2. Communication model

Two channels, deliberately separated:

- **Control channel** - task handover, decisions, blockers. Short by default. A handover is passed
  as **separate fields** (objective / facts / output format / deadline) through the dispatcher -
  never as one hand-built text block with invented separators or role markers. What travels as
  a line is the artifact: its absolute path, status ("new file" / "changed file") and one sentence
  on what changed.
- **Artifact channel** - the actual content (code, specs, reports, data) lives **in files**,
  never pasted into chat. The control message carries only the absolute path, a status flag
  ("new file" / "changed file") and one sentence on what changed. The receiver reads the file.

This avoids context bloat, avoids divergent copies, and makes every handover auditable.

The dispatcher renders that brief from the separate fields; a hand-built brief with invented
separators or role markers is not a valid handover.

Each run carries an **authorization record** - bot, root, permitted target paths, permitted
operations, output format, `max_turns`, run budget. A missing or invalid record fails closed:
the run does not start. Each order holds one lock for its whole run, so the same order cannot
run twice in parallel; write blocks are parsed only from the worker result and applied only to
the declared target paths.

**Direct path for tool-less orders.** A handover whose result is only a write block needs no
agent loop: the authorization record marks it as tool-less, and the dispatcher places exactly one
model call without tools for it, straight against the API. Which path a run takes is decided by
the dispatcher from the record, not by the caller.

The **budget gate** runs before the start as arithmetic, not as a model tier: a worst-case
estimate from a local price table times `max_calls`, checked against the per-run cap and the
daily cap, with a reservation per run. It fails closed when a call cannot be estimated (no
known price) while a cap is set, and also when the budget configuration itself is missing or
unreadable; there is no tier block against expensive models.

Run discipline: a sha256 baseline and a backup precede the wave; each wave gets a checkpoint and
a rollback report; at most two correction loops.

**Worktree delivery contract for development orders.** A development or writing order gets its own
git worktree from the current working state of the project, including uncommitted work. The base is
a commit object built from a temporary `GIT_INDEX_FILE` (`git add -A`, `git write-tree`,
`git commit-tree` with `HEAD` as parent), referenced as `refs/dispatch/base/<task_id>`. The bot
works in the worktree with its normal tools and does not commit or merge. The delivery is the
non-empty diff in the worktree working tree; an empty diff is a failure. The authorization schema
`dispatch-auth/3` carries no target path list and no write blocks: optional lock paths and checks
as argument lists (no shell strings). Lock paths are a hard block before landing, with defaults for
`.env*`, `api/config.php`, `*.pem`, `*.key`, `.git/`, `.github/`, `package-lock.json`,
`pnpm-lock.yaml`, `yarn.lock`, `node_modules/`, `dist/` and `build/`. The delivery evidence is
deterministic via git: `git status --porcelain`, `git diff HEAD --binary` (including `git add -N`
for new files) and a sha256 over the diff. Exit code and stdout hash of each check go into the
log, and a failing check prevents landing.

Landing is done only by the dispatcher, as compare-and-swap: if the live working tree has diverged
from the base snapshot, the order becomes `needs-rebase` and nothing is overwritten automatically.
Otherwise the dispatcher applies the delivered diff to the live working tree (`git apply --3way`)
and then compares the hashes of the affected targets. A checkpoint precedes landing: ref
`refs/dispatch/landed/<task_id>`, the patch file and a manifest under `<repo>/_dispatch/<task_id>/`.
Rollback reverts the patch with `git apply -R` or resets the ref, verified via hashes. Worktrees are
kept for 7 days and cleaned up only through the dispatcher manifest; the dispatcher is the only
writer to the live repository. Deliberately open: OS isolation of the runs is deferred, and landing
as a commit plus merge (variant 2) is not implemented yet.

## 3. Shared state discipline

- Before touching shared state, an agent re-reads it - never works from its own last snapshot.
  (Another agent or session may have changed it.)
- Obsolete processes (watchers, duplicate dispatches) are stopped **before** a new version starts.
- Ordering rule for start/stop jobs: put the **stop** job in place *before* the start job
  ("bar the door before opening it"); the start job re-checks the stop flag when it wakes.
- **Shared knowledge store with write scopes.** One shared knowledge store (a Markdown wiki with
  an FTS5 index); every agent reads the same content with its own index. Write access exists only
  in the agent's own namespace `memory/<profile>`; the curated central pages are changed only by
  the orchestrator within the approved scope; the read-only analyst has no write access, not even
  through the wiki write tool. The boundary is set by a per-profile `memory_dir` and by tool
  hooks, not by rule text alone. Knowledge hygiene: durable pages carry metadata (title, owner,
  status `verified|draft|superseded`, `last_verified`, source, `review_interval_days`, tags);
  overdue pages (`last_verified + review_interval_days < today`) are reported in the regular
  report.

## 4. Release control

Consequential actions (publishing, deploying, spending) pass through the gate
(`docs/gate-state-machine.md`):

1. The gate reads the external signal and emits `BASELINE | OPEN | CLOSED | ERROR`.
2. The agent acts **only** on `OPEN`.
3. On `CLOSED`/`BASELINE` it reports and stops. On `ERROR` it fails closed and reports honestly.
4. State is advanced **only after** a successful action.
5. A human approval step is the final gate for anything public.

Delegated ethics reviews (`ETH-01`, `ETH-02`, `ETH-03`) are dispatched to the `previewer` profile
instead of a separate compliance reviewer. Version-bound attestations with declared `scope_columns`
are hashed only over the projected columns, so run bookkeeping (IDs, status, timestamps) does not
invalidate a review, while a change to the reviewed content does.

## 5. Safety invariants (non-negotiable)

- **Never delete the user's files.** No destructive options/defaults in tools pointing at user folders.
- **No sensitive data in generated media or uploads.**
- **No communication with agents outside the local environment** (the human-facing chat bridge is not an agent).
- **UI / end-to-end checks are deterministic and headless** - no injected synthetic desktop input.
- **Shipped scripts pin their interpreter** (the ambient `python` on `PATH` is not the project venv).
- Read-only analysis agents stay read-only; their fixes are applied by the owning agent.

## 6. Self-correction

- On a failed tool call, the retry **must change the arguments** - no identical blind retry.
- **Two correction loops per task by default** - the requester may raise the limit - plus a per-task
  budget in tokens **and** time. On budget overrun, loop limit, or an unresolved conflict between
  two specialists, escalate to the **orchestrator** (the single point of contact), which decides
  whether to re-frame the task or involve the human.
- Success is measured by *effect* (did the external state change as intended?), not by a
  tool's "ok" message.

## 7. Guard layer

A pre-tool-call hook layer applies the boundaries per profile at the tool level, independent of
what the model decides. The dispatcher declares the effective toolset before the run starts and
hands only permitted tools to the run; the hook then enforces the policy below. Tools are grouped
into capability classes (read, write, execute, delegate, browser, cron, skill, connections, GUI
and others), so a control is attached to a capability, not to a single tool name:

- **Default-deny policy engine per profile.** Each profile has a base allowlist plus additive
  overrides. Any tool that is not on the profile's list is blocked before execution, with the
  tool name, the reason and the path to approval. Inner calls made through the generic
  tool-bridge tool are checked against the same allowlist; nested calls are not permitted.
  Per-profile deny rules are enforced before that allowlist: the mutating kanban write tools
  are withheld from the read-only profile even where the base list carries them.
- **Central path resolver.** Before every path check (safe roots, protected paths,
  self-protection) the path is resolved: environment variables, the user home, drive-letter
  form, `.` and `..`, symlinks and case. A path that cannot be resolved is refused; so is a
  path whose leaf carries a bracket, placeholder or mask token (`[NUM]`, `<name>`, `~H-NUMB~`).
- **Secret read boundary.** Reading known secret files is blocked. In terminal commands, any
  secret reference is blocked with every verb.
- **Terminal write boundary.** Redirects, copy/move, in-place editors and `tee` resolve their
  target and are blocked outside the safe roots (scratch/temp); the contract path for file
  changes remains the file-write tool. The same boundary covers where the network tools
  write: the local destinations of `curl -o/-O/--output`, `wget -O/--output-document` and
  `scp` resolve against the same roots and are blocked outside them.
- **Git state protection.** History or state destruction, force/delete/mirror/index pushes,
  hook-path bypasses and bypass forms of the secret scan are blocked.
- **Self-protection.** The guard, its configuration and the rule files cannot be written by an
  agent.
- **No approval bypass.** Call sites that would disable approval (yolo-style flags, approval-mode
  overrides, auto-accept hooks) are scanned for and reported; the guard carries no in-band
  override, so no file an agent can create turns a control off.
- **Skill/allowlist-bypass protection.** Skill files are scanned for instructions that prescribe an
  approval bypass: a prescriptive hit is a finding, a stated prohibition is not.
- **Dispatch-path guard.** Call sites that start a bot directly instead of through the approved
  dispatcher are located and reported.
- **Read-only guard for the analysis agent.** The analysis profile runs under a read-only
  allowlist; every mutating or executing tool is hard-blocked before it runs, regardless of the
  toolset list.
- **Pod/render guard for the 3D run.** A hook keeps the 3D profile off the local renderer and
  names the approved remote path in the block message.
- **Masking before the model context.** Long tool outputs are sanitized before they enter the model
  context: secrets and PII patterns (e-mail, phone, IBAN, card-like numbers) are
  replaced, with explicit exemptions for UUIDs, hashes, ISO timestamps and technical IDs, and long
  file listings collapse to a single summary line.

## 8. Orchestrator script boundary

The orchestrator does not author fleet or pipeline scripts and does not change their logic.
Every script creation and every logic change goes to the build specialist. The orchestrator
executes the scripts and sets at most configuration values (for example caps and switches).

## 9. What this buys you

- A single accountable owner per action.
- Every consequential action authorized by an explicit, inspectable state - never by a heuristic.
- A written trail of *why* each action was allowed, refused, or failed closed.

## 10. Known limits (and why we publish them)

The gate is a reference implementation, not a finished production service. Three
failure modes appear at the state boundary once the pattern runs live - and each has
a standard mitigation:

1. **Non-atomic action + state write** (at-least-once): a crash between a successful
   side effect and the state write re-fires the action. Mitigation: an idempotency
   key, or a `PENDING → COMMITTED` intent log.
2. **Unbounded state growth & concurrency**: `seen_ids` grows monotonically and
   concurrent writers race. Mitigation: atomic `.tmp → os.replace()` swap, a single
   writer, or SQLite in WAL mode.
3. **Art. 50 marking persistence**: embedded EXIF/XMP/C2PA is often stripped on
   upload, so the check uses the platform's native flag and verifies the *published*
   item. "Flag set" is still not "perceivable at first exposure" - that stays the
   `OPEN` finding K1.

Full detail and mitigations: [`docs/production-hardening.md`](docs/production-hardening.md).
Recording these is the same discipline as keeping K1 open: a gate that advertises
only its strengths is marketing, not evidence.
