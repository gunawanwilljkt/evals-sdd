# 04 — Context-Handoff Protocol

> **Date:** 2026-05-26.
> **Scope:** the concrete mechanism by which one session freezes and another resumes, without intent loss.

---

## 1. Design invariant

**After any assistant turn that mutates SDD state, the on-disk state is sufficient for a fresh session — with zero conversation history — to make the same next move.**

Everything in this document is in service of this invariant. If a proposal violates it, reject the proposal.

---

## 2. The four trigger layers (per D-004)

| Trigger | When | Who detects | What it does |
|---|---|---|---|
| **T1 — Task-boundary** | End of every spec/eval/plan/execute-task/verify | Subagent return | Writes `feature.yaml`, refreshes `handoff/current.md`, commits, returns to orchestrator |
| **T2 — Stop-hook** | Claude Code session ends for any reason while SDD state is in-progress | settings.json `Stop` hook | Fires `/sdd-handoff` skill (or fallback `sdd handoff --safe` Bash) to materialize state |
| **T3 — External orchestrator** | Factory mode: parent process spawns fresh sessions per task | `sdd-loop.sh` script | Reads manifest, spawns `claude -p`, repeats |
| **T4 — User-driven** | Operator invokes `/sdd-handoff` manually | User | Same as T1 |

T1 is the **happy path** — every well-behaved subagent ends with a handoff write. T2 is the **safety net** for crashes / context death / unexpected stops. T3 is the **factory driver**. T4 is the **escape hatch**.

The invariant in §1 holds because **every** path through the system terminates in a handoff write before the session ends.

---

## 3. The on-disk state model

```
.sdd/
├── manifest.yaml              # global state — current feature, current phase, model config, policy
├── goal.md                    # north star, never edited mid-stream
├── decisions.md               # append-only ADR log
├── handoff/
│   ├── current.md             # the dossier for the NEXT session
│   └── archive/               # YYYY-MM-DD-HHMM.md per prior handoff
├── features/
│   └── 001-feature-name/
│       ├── feature.yaml       # the single source of truth for this feature (spec+evals+tasks+verdict pointer)
│       └── evals/             # runner-specific eval files (e.g. *.spec.ts, *.maestro.yaml, rubric.md)
├── runs/
│   └── <feature-id>/
│       └── <timestamp>/
│           ├── latest.json    # verdict (PASS/FAIL/FLAG per assertion)
│           └── evidence/      # screenshots, logs, captured outputs — Read-tracked
├── hooks/
│   ├── track-read.sh
│   ├── verify-gate.sh
│   ├── commit-on-stop.sh
│   ├── kill-switch.sh
│   └── steer.sh
├── policy.yaml                # factory bounds: token caps, retry caps, escalation channel
└── state/
    ├── .evidence-reads        # counter (Anthropic-inherited)
    ├── AGENT_STOP             # kill-switch sentinel (created by operator)
    └── STEER.md               # mid-run redirect (created by operator, read-once-cleared)
```

### 3.1 manifest.yaml — global SSOT

```yaml
sdd_version: 0.1
goal: "Add user authentication with social login"  # one-line summary; full text in goal.md
current_feature: "001-google-oauth"
current_phase: "execute"                            # spec | eval-spec | plan | execute | eval-run | verify | done | escalated
last_handoff_at: "2026-05-26T14:30:00Z"
next_action: "spawn sdd-executor for task T-003"

features:
  - id: "001-google-oauth"
    title: "Google OAuth login"
    status: "in_progress"
    phase: "execute"
    spec_hash: "sha256:abc123..."
    completed_tasks: ["T-001", "T-002"]
    pending_tasks: ["T-003", "T-004", "T-005"]
    blocked_tasks: []
  - id: "002-github-oauth"
    title: "GitHub OAuth login"
    status: "pending"
    phase: "spec"

models:
  builder: claude-opus-4-7
  judge: claude-sonnet-4-6
  spec_author: claude-opus-4-7

policy_ref: .sdd/policy.yaml
```

**Atomicity:** writes to manifest.yaml are atomic (write-to-temp + rename). No partial writes ever visible.

### 3.2 handoff/current.md — the dossier

Spec from `03-variant-decision.md` M-006, refined here:

```markdown
# SDD Handoff @ 2026-05-26T14:30:00Z

## GOAL
Add user authentication with social login (Google + GitHub), preserve sessions across reload, no email/password fallback in v1.
> Full text: .sdd/goal.md

## CURRENT_PHASE
execute (on feature 001-google-oauth)

## ACTIVE_FEATURE
**001-google-oauth** — Google OAuth login
- spec_hash: sha256:abc123...
- completed tasks: T-001 (OAuth client wired), T-002 (callback route)
- pending tasks: T-003 (session persistence), T-004 (sign-out), T-005 (error states)
- blocked: none

## LAST_VERDICT
PASS — sdd-judge approved T-002 commit. All journey evals for OAuth callback green.
> Full: .sdd/runs/001-google-oauth/2026-05-26T14-28-00Z/latest.json

## NEXT_ACTION
Spawn `sdd-executor` for task T-003.
  Input dossier: .sdd/features/001-google-oauth/feature.yaml + this handoff.
  Expected output: code edits to implement session persistence, unit+contract evals green, commit, manifest updated.

## OPEN_QUESTIONS
(none currently blocking)

## DECISIONS_LOG_DELTA
- 2026-05-26 14:25: Decided to use httpOnly cookies for session token (not localStorage). Rationale: XSS resilience. Captured in decisions.md.

## POLICY_STATE
- Tokens used this run: 47,200 / 500,000 cap (9.4%)
- Retries used: 0 / 3 cap
- Wall clock: 18min / 240min cap
- Escalation channel: github-issue (configured in policy.yaml)
```

### 3.3 feature.yaml — per-feature SSOT

```yaml
id: 001-google-oauth
title: Google OAuth login
status: in_progress
phase: execute
spec_hash: sha256:abc123...
created_at: 2026-05-26T12:00:00Z

# ─── SPEC ───
intent: |
  Users sign in with Google in one click. On success, route to /dashboard
  with a server-validated session cookie. On failure, return to /login
  with a non-leaky error.

non_goals:
  - email/password fallback
  - account linking
  - persistent "remember me" beyond session cookie default

assertions:
  - id: A1
    statement: "Sign-in page shows a single 'Continue with Google' button."
    evals:
      - { tier: journey, runner: playwright, file: evals/A1.spec.ts }
      - { tier: ux,      runner: judge,     rubric: evals/A1.ux.md }

  - id: A2
    statement: "Clicking the button initiates OAuth, callback creates a session, routes to /dashboard."
    evals:
      - { tier: journey,  runner: playwright,  file: evals/A2.spec.ts }
      - { tier: contract, runner: vitest,      file: evals/A2.contract.test.ts }

  - id: A3
    statement: "Session persists across reload."
    evals:
      - { tier: journey, runner: playwright, file: evals/A3.spec.ts }

  - id: A4
    statement: "OAuth failure returns user to /login with a generic error; no token in URL."
    evals:
      - { tier: journey,   runner: playwright, file: evals/A4.spec.ts }
      - { tier: semantic,  runner: judge,      rubric: evals/A4.security.md }

# ─── PLAN (tasks) ───
tasks:
  - id: T-001
    title: "Wire OAuth client (NextAuth)"
    status: completed
    completed_at: 2026-05-26T13:10:00Z
    commit: a1b2c3d
  - id: T-002
    title: "Add callback route /api/auth/callback/google"
    status: completed
    completed_at: 2026-05-26T13:50:00Z
    commit: e4f5g6h
    blocked_by: [T-001]
  - id: T-003
    title: "Session persistence: httpOnly cookie + iron-session"
    status: pending
    blocked_by: [T-002]
    eval_ids: [A3]
  - id: T-004
    title: "Sign-out flow"
    status: pending
    blocked_by: [T-003]
  - id: T-005
    title: "Error states for OAuth denial / cancellation"
    status: pending
    eval_ids: [A4]

# ─── VERDICT POINTERS ───
latest_run: .sdd/runs/001-google-oauth/2026-05-26T14-28-00Z/
gate_state: in_progress   # one of: in_progress | spec_pass | eval_spec_pass | plan_pass | execute_pass | eval_pass | verify_pass | done
```

---

## 4. The state machine (deterministic dispatch)

`sdd next` is a Bash-callable script (Python or Node, deterministic). Given a manifest, it returns the next subagent + dossier slice.

### Transition table

| Current phase | Last verdict | Next action |
|---|---|---|
| `null` (no active feature) | — | If pending feature exists in manifest, set phase=`spec`, ACTIVE_FEATURE=that. Else, exit (done). |
| `spec` | `null` | Spawn `sdd-spec-author` |
| `spec` | `NEEDS_WORK` | Re-spawn `sdd-spec-author` with findings (retry counter +1) |
| `spec` | `PASS` | Transition to `eval-spec`. Spawn `sdd-eval-author`. |
| `eval-spec` | `PASS` | Transition to `plan`. Spawn `sdd-plan-builder`. |
| `plan` | `PASS` | Transition to `execute`. Spawn `sdd-executor` for first task. |
| `execute` | `task-done` (>0 pending) | Spawn `sdd-executor` for next pending task. |
| `execute` | `task-done` (0 pending) | Transition to `eval-run`. Spawn `sdd-eval-runner`. |
| `eval-run` | `PASS` | Transition to `verify`. Spawn `sdd-judge`. |
| `eval-run` | `FAIL` (with failing assertions) | Transition to `execute` with retry counter +1, targeting failing tasks. |
| `verify` | `PASS` | Mark feature `done`, manifest advances to next pending feature. |
| `verify` | `NEEDS_WORK` | Transition back to `execute` with judge's findings as input. |
| any | retries exhausted | Transition to `escalated`. Trigger escalation per policy.yaml. |

### Mechanical orchestrator script

`sdd-plugin/bin/sdd` (Bash dispatcher, calling Python internals):

```bash
sdd next        # prints: SUBAGENT=<name> DOSSIER=<path> ACTION=<spawn|skip|escalate>
sdd validate    # validates last subagent output (schema + hash check)
sdd commit      # writes manifest delta, commits, refreshes handoff/current.md
sdd handoff     # produces handoff/current.md; archive previous; ready for new session
sdd resume      # runs init.sh, reads handoff/current.md, prints NEXT_ACTION
```

The LLM orchestrator's prompt is essentially:

> Run `sdd next`. If it says `spawn`, use the Agent tool with the named subagent and the dossier path. After the subagent returns, run `sdd validate`. If valid, run `sdd commit`. Loop until `sdd next` says `done` or `escalate`.

---

## 5. The five handoff write-points

Every handoff write does **all of these atomically** (write-to-temp + rename + git add):

1. Update `manifest.yaml` (current_feature, current_phase, last_handoff_at, next_action, feature task statuses).
2. Rewrite `handoff/current.md` from the manifest + last verdict.
3. Archive the *previous* `handoff/current.md` to `handoff/archive/YYYY-MM-DD-HHMM.md`.
4. Append to `decisions.md` if any new decisions were made (atomic append).
5. Git commit with message `[SDD-handoff] <phase> <feature-id> -> <next_action>`.

**On step 5 failure** (pre-commit hook fails, etc.), the handoff write is considered failed; the framework escalates rather than leaving a partial state. The Stop hook will retry once with `--no-verify=false`; if still failing, escalate.

---

## 6. Resumption protocol (`/sdd-resume`)

When a fresh session starts and runs `/sdd-resume`:

1. **Verify environment** — run `init.sh`. If non-zero exit, halt and escalate (do not silently continue with a broken env).
2. **Verify kill-switch** — check for `.sdd/state/AGENT_STOP`. If present, exit immediately.
3. **Apply steer** — check for `.sdd/state/STEER.md`. If present, load its contents into the orchestrator's prompt and delete the file (read-once semantics).
4. **Load goal** — read `goal.md` (the north star; never changes).
5. **Load handoff** — read `handoff/current.md`. This is the dossier.
6. **Validate manifest integrity** — run `sdd validate --manifest`. Verify all referenced files exist, all hashes match. On failure, halt and escalate.
7. **Print NEXT_ACTION** — display the dossier's NEXT_ACTION verbatim.
8. **Begin orchestration loop** — `sdd next` and proceed.

The fresh session never reads any prior conversation. It works exclusively from disk state.

---

## 7. What makes this resilient

- **No session-to-session memory dependency.** The handoff dossier + manifest is the entire interface.
- **Multiple triggers ensure coverage.** Even if a subagent crashes mid-write (T1 failed), the Stop hook (T2) catches it. Even if Stop hook fails, the external orchestrator (T3) inspects state on next loop iteration and notices the manifest is stale.
- **Deterministic dispatch.** Two fresh sessions reading the same state produce the same NEXT_ACTION. No "creative interpretation."
- **Atomic writes.** Partial states never exist on disk. A fresh session either sees the old state or the new state, never an in-between.
- **Validation gate.** `sdd validate` runs after every subagent return; malformed output cannot poison the manifest.

---

## 8. What can still go wrong (acknowledged risks)

| Risk | Mitigation |
|---|---|
| Subagent returns "PASS" but writes garbage to feature.yaml | `sdd validate` checks YAML parses, required fields present, hashes intact. Garbage triggers retry. |
| Hash thrash on whitespace | Canonicalize before hashing (sorted keys, normalized whitespace, comments stripped). |
| Init script flaky (intermittent dev server failure) | init.sh has 3-retry built in; on persistent failure, escalate (do not advance). |
| Two operators run `/sdd-resume` concurrently | Manifest write uses an exclusive file lock; second loser exits with "resume in progress." |
| Decisions log grows unbounded | Acceptable; it's append-only history, not load-bearing on session start. The handoff dossier carries only the *delta* since last handoff. |
| handoff/current.md grows unbounded across many phases | The dossier is regenerated from the manifest each time, not appended. Stays ≤ 200 lines. |
| External orchestrator runs into rate limits | policy.yaml has retry-with-backoff config; on cap exhaustion, escalate. |

---

## 9. Test plan (for the framework itself)

Eat our own dog food: the framework's own development should run through SDD once it's bootstrapped. But for v0.1 we need synthetic tests:

1. **Replay test:** create a fixture `.sdd/` at every phase boundary; verify `sdd next` returns the expected NEXT_ACTION.
2. **Crash test:** simulate Stop hook firing mid-subagent; verify the commit-on-stop hook produces a coherent handoff.
3. **Concurrency test:** two `/sdd-resume` invocations in parallel; verify file lock prevents corruption.
4. **Drift test:** modify SPEC text in feature.yaml without bumping hash; verify the next phase blocks until `/sdd-respec` is run.
5. **Init failure test:** make init.sh exit nonzero; verify `/sdd-resume` halts and escalates rather than continuing.

---

## 10. Next document

`05-evals-inline.md`: the eval contract schema, the verdict JSON schema, the runner-adapter interface, the eval-author subagent's authoring rules, how every assertion gets bound to evals before code is written.
