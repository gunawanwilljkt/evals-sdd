# 06 — Mechanics Review (Advisor Pass #3)

> **Date:** 2026-05-26.
> **Triggered by:** completion of 04 (handoff) + 05 (eval-inline).
> **Verdict:** no redesign required. Fixes applied to docs 04 and 05; net-new policy decisions captured below.

---

## Advisor verdict (compressed)

> No redesign needed. Architecture survives stress-testing. Three blockers (all fixable inline), seven HIGH spec-completeness items, and six stress-test scenarios that need explicit answers in the spec.

Full advisor response: see prior advisor() call. This doc captures the **resolutions**.

---

## Resolved blockers

### R-B1: Gate files are derived, not persisted

**Problem:** Doc 05 §6 claimed gate files written by subagents, enforced by PreToolUse hooks. But hooks see tool calls, not file semantics — they can't tell legitimate gate writes from forged ones.

**Resolution:** No persisted gate files. The `sdd next` CLI computes the gate state at read-time by reading `latest.json` and `feature.yaml`. The CLI is the only authority. Subagents have no `write-gate-file` capability.

Updated doc 04 transition logic: the state machine's "gate open?" check is a function `gate_open(feature_id, phase) -> bool` implemented by the CLI; reads verdict + spec hash + retry counter; pure function over disk state.

### R-B2: Verdict-file PreToolUse hook needs explicit path regex

**Problem:** Parameterized verdict paths (`.sdd/runs/<feature>/<run_id>/latest.json`) — hook must match reliably.

**Resolution:** Hook regex: `^\\.sdd/runs/[^/]+/[^/]+/latest\\.json$`. Test fixture in `04 §9` covers nested feature dirs and run IDs with timestamps including dashes/colons.

### R-B3: Evidence forgery closed

**Problem:** Builder could fabricate screenshots/logs that the judge then reads as "evidence."

**Resolution:** Writes to `.sdd/runs/*/evidence/` are **only allowed for the `sdd-eval-runner` subagent**. Enforced two ways:
- Per-subagent tool allowlist: only `sdd-eval-runner.md` declares Write permission for that path glob.
- Hook check (PreToolUse Write): blocks writes to evidence dir from any other agent identity. Hook reads `$CLAUDE_AGENT_NAME` env var (Claude Code provides this in subagent contexts).

The builder/executor never produces evidence directly; it produces *code*. The eval-runner *executes* that code (via Bash) and captures the resulting evidence.

---

## Resolved HIGH items

### R-H1: Two-layer model stated explicitly

The framework has **two layers**:

| Layer | What it does | Who's there | Determinism |
|---|---|---|---|
| **Mechanical (CLI)** | State transitions, manifest writes, hash checks, gate predicates, validation, handoff materialization | Bash-callable scripts (`sdd next`, `sdd validate`, `sdd commit`, `sdd handoff`, `sdd resume`) | Fully deterministic. Same inputs ⇒ same outputs. |
| **Creative (subagents)** | Spec authoring, eval authoring, code editing, judge rationale | The 6 specialized subagents, each with fresh context | LLM-based; non-deterministic by construction. |

The user's main session is the **orchestrator** that alternates between the two: invokes `sdd next` (mechanical), spawns the named subagent (creative), invokes `sdd validate` (mechanical), invokes `sdd commit` (mechanical), loops.

This is now in `FRAMEWORK.md §2`.

### R-H2: Hash canonicalization is concrete

**Rule:** to compute `spec_hash` for `feature.yaml`:
1. Load YAML to in-memory dict.
2. Remove key `spec_hash` (self-reference omission).
3. Remove keys not part of spec: `tasks`, `verdict_pointers`, `gate_state`, `latest_run`. These are not "spec" content.
4. Sort all keys recursively (deterministic order).
5. Serialize with canonical YAML (no trailing whitespace, fixed newline style, comments stripped).
6. SHA256 the bytes.
7. Write hex digest back to `spec_hash` field.

Implementation: `sdd hash-spec <feature-id>`. Pure function. Tested.

### R-H3: Retry counter has a home

Per-feature, per-phase, in manifest:

```yaml
features:
  - id: "001-google-oauth"
    retries:
      spec: 0
      eval-spec: 0
      plan: 0
      execute: 1
      eval-run: 0
      verify: 0
    retry_caps:        # override-able per feature; defaults from policy.yaml
      spec: 3
      eval-spec: 3
      execute: 5
      verify: 3
```

Increment on every NEEDS_WORK or FAIL within a phase. Reset to 0 on phase PASS transition. When `retries[phase] >= retry_caps[phase]`, transition phase to `escalated` and trigger escalation per policy.yaml.

### R-H4: Atomic write constraint stated

`.sdd/` must live on a **local POSIX filesystem**. Sync services (Dropbox, iCloud, OneDrive, network mounts) may not guarantee atomic rename and may corrupt state.

`/sdd-resume` checks: stats `.sdd/` and detects known sync paths. If detected, prints a warning and asks user to confirm. Not a hard block (user may know better), but loudly visible.

Captured in `FRAMEWORK.md §15 (Constraints)`.

### R-H5: init.sh contract

`init.sh` per project must:
1. Verify dev dependencies installed (or install them).
2. Start any services the app needs (DB, dev server) — or assert they're running.
3. Run a **30-second e2e smoke** that exercises at least one already-completed feature, or print "no completed features yet" if it's a fresh project.
4. Exit 0 only on success.

The framework ships templates: `templates/init.sh.web`, `templates/init.sh.mobile-expo`, `templates/init.sh.mobile-rn`, `templates/init.sh.backend`. `sdd objective` copies the appropriate template if missing.

### R-H6: Cost caps — honest scope for v0.1

Claude Code does not expose live token usage to skills/hooks in a way that supports hard caps. Options:

- **Optimistic:** parse session log files post-hoc. Imprecise; can't hard-stop mid-task.
- **Process-level:** wrap subagent spawns in the `sdd` CLI which tracks `claude` CLI usage outputs. Works if Anthropic surfaces usage.
- **Wall-clock cap:** simple `start_time` in manifest; each `sdd next` checks `now - start_time > cap` and refuses. **This works today.** Less precise than tokens but real.
- **Retry cap:** already covered (R-H3).

**v0.1 decision:** ship wall-clock cap + retry cap as hard limits; cost-in-tokens is a **soft** counter (best-effort post-hoc parse, surfaced in dossier, not enforced). `policy.yaml` lets the user tune both.

Documented honestly in `FRAMEWORK.md §10 (Factory bounds)`.

### R-H7: Subagent return schemas

Each subagent's `.md` declares a JSON return schema. `sdd validate` checks the subagent's last write conforms. Schemas live in `sdd-plugin/schemas/`:

- `spec-author.return.schema.json`
- `eval-author.return.schema.json`
- `plan-builder.return.schema.json`
- `executor.return.schema.json`
- `eval-runner.return.schema.json`
- `judge.return.schema.json`

Schema validation failure ⇒ retry with findings. Three consecutive validation failures ⇒ escalate.

---

## Resolved MEDIUM/LOW items

### R-M1: State file paths

All operator-state under `.sdd/state/`:
- `.sdd/state/.evidence-reads` — counter file (inherited from Anthropic).
- `.sdd/state/AGENT_STOP` — operator kill-switch.
- `.sdd/state/STEER.md` — operator mid-run redirect.

Hooks reference these exact paths.

### R-M2: Per-subagent tool allowlists

Each subagent `.md` has a `tools:` frontmatter declaring exact allowed tools and (where applicable) path globs:

```yaml
---
name: sdd-eval-runner
tools:
  - Read
  - Bash
  - Write:
      allow_paths:
        - ".sdd/runs/*/latest.json"
        - ".sdd/runs/*/evidence/**"
---
```

Per Claude Code subagent spec; framework relies on Claude Code enforcing the allowlist.

### R-M3: Feature ID namer

`sdd objective "<text>"` is the namer. It computes the next available `NNN-slug` and writes it to manifest's pending list. **Single source of truth.** Two parallel `/sdd-objective` calls serialize through a file lock on manifest.yaml.

### R-M4: Decisions log write triggers

A decision log entry is appended any time a subagent makes a **non-trivial choice**:
- eval-author picks a runner for an assertion → append `Chose <runner> for <assertion>: <rationale>`.
- plan-builder splits tasks → append `Split feature into <N> tasks: <rationale>`.
- judge issues NEEDS_WORK → append `NEEDS_WORK on <feature>: <findings summary>`.
- Hash drift detected → append `Hash drift on <feature>; respec required`.
- Retry cap hit → append `Escalated <feature> after <N> retries on <phase>`.

Subagent return schemas include an optional `decision_log_entries: []` field. `sdd commit` appends them.

### R-M5: Models config = recommendation

`policy.yaml`:
```yaml
models:
  builder: claude-opus-4-7   # or whatever the user has
  judge: claude-sonnet-4-6   # recommended different from builder
  spec_author: claude-opus-4-7
```

If `judge == builder`, `sdd next` prints a warning once: *"Builder and judge using the same model. Anti-collusion is weaker; consider configuring a different judge_model in policy.yaml."* Not a hard block.

---

## Stress-test answers (added to doc 04)

| # | Scenario | Answer |
|---|---|---|
| A | Operator kills session mid-eval-run, before latest.json written. | `/sdd-resume`: detects in-progress run via manifest's `current_phase=eval-run` + missing `latest.json` for the run_id. Recovery: delete the partial run dir, retry eval-run from scratch (counts against retry cap). |
| B | Runner adapter file missing on this machine. | `sdd validate` catches missing adapter before run starts. Reports as `BLOCKED` with `missing_runner: <name>`. Does not count as a retry. Escalates to user with "install <runner>" instruction. |
| C | Subagent writes malformed feature.yaml. | `sdd validate` catches parse failure. Recovery: `git checkout -- .sdd/features/<id>/feature.yaml` (revert to last committed state), then retry subagent (counts against retry cap). |
| D | Two features pending — parallel or sequential? | Sequential, FIFO by feature ID. Variant C (Swarm) is the future parallel mode; v0.1 is pipeline (sequential). |
| E | Judge subagent times out. | `sdd validate` treats timeout as NEEDS_WORK with rationale "judge timeout (>5min)." Counts against retry cap. |
| F | `policy.yaml` missing. | Use embedded defaults; warn once on first `/sdd-resume`. Defaults shipped with the plugin. |

---

## Net effect on docs

- Doc 04 §6 (Resumption): now references stress-test answers.
- Doc 04 §3 (state model): retries field added to feature schema; gate files removed (derived, not persisted).
- Doc 05 §6 (Gate semantics): rewritten — gates are derived predicates, not files. Hook enforcement is on the verdict-file writes (evidence-Read) and on the manifest's `current_phase` transitions (the CLI is the only writer to that field).
- Doc 05 §10: evidence-dir writes restricted to eval-runner.
- New section in FRAMEWORK.md: the two-layer model (mechanical CLI vs. creative subagents).

These updates inline into the relevant docs are listed in `06-fix-checklist.md` (next).

---

## Take-away

The architecture is **sound**. The advisor's blockers were spec-completeness gaps, not design holes. After applying the fixes, every transition has a deterministic enforcer (CLI predicate or hook) and no agent identity can short-circuit the gate.

**Cleared to write FRAMEWORK.md and start artifacts.**
