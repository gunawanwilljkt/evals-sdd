# SDD — Spec-Driven Development Framework

> **Eval-first.** Every spec assertion is bound to an executable evaluator before any code is written. Code cannot ship unless evals pass.
>
> **Context-rot resilient.** Every phase runs in a fresh-context subagent. State lives on disk. Sessions are ephemeral compute; the framework's state machine is not.
>
> **Autonomous when configured, bounded by policy.** A self-running software factory with wall-clock caps, retry caps, and human escalation.

`Version: 0.1` · `Date: 2026-05-26` · See [reasoning/](./reasoning/) for the full design trail.

---

## 1. Mental model in 30 seconds

1. You declare an **objective** (north star).
2. The framework drives **features** through six phases: `spec → eval-spec → plan → execute → eval-run → verify → done`.
3. Each phase is performed by a **specialized subagent** in a fresh context window.
4. A **mechanical CLI** dispatches subagents and decides transitions — no LLM creativity in the dispatcher.
5. Every transition is **gated by passing evals**. No eval ⇒ no advance.
6. Every transition writes a **handoff dossier** to disk. Any fresh session can resume.

```
OBJECTIVE
  │
  └─► [for each feature]
        spec       (sdd-spec-author)
          │
          ▼  gate: spec-quality eval PASS
        eval-spec  (sdd-eval-author)
          │
          ▼  gate: every assertion bound, hash chain valid
        plan       (sdd-plan-builder)
          │
          ▼  gate: plan-quality eval PASS
        execute    (sdd-executor × N tasks)
          │
          ▼  gate: all tasks done, local unit/contract evals PASS
        eval-run   (sdd-eval-runner)
          │
          ▼  gate: full verdict PASS (FLAG allowed for advisory tier)
        verify     (sdd-judge)
          │
          ▼  gate: judge PASS, spec hash unchanged
        DONE
```

Each `▼` is checked deterministically by the CLI from disk state.

---

## 2. The two-layer model

| Layer | What | Where | Determinism |
|---|---|---|---|
| **Mechanical (CLI)** | State transitions, manifest writes, hash checks, gate predicates, validation, handoff materialization | `sdd` Bash-callable script (`sdd next`, `sdd validate`, `sdd commit`, `sdd handoff`, `sdd resume`) | Fully deterministic |
| **Creative (subagents)** | Spec authoring, eval authoring, code editing, judge rationale | Six Claude Code subagents, each fresh context | Non-deterministic by design |

The user's main session is the **orchestrator** that alternates between these: `sdd next` → spawn subagent → `sdd validate` → `sdd commit` → loop.

---

## 3. The six subagents

| Subagent | Role | Tools | Returns |
|---|---|---|---|
| `sdd-spec-author` | Draft intent + assertions + `[NEEDS CLARIFICATION]` markers in `feature.yaml` spec section | Read, Write (feature.yaml spec section only), Grep, Glob, AskUserQuestion | `{assertions_count, open_clarifications, decision_log_entries}` |
| `sdd-eval-author` | Add eval bindings + create runner skeleton files (default-fail) | Read, Write (feature.yaml evals section + evals/), WebSearch | `{evals_authored, assertions_covered, missing_assertions}` |
| `sdd-plan-builder` | Generate tasks with eval_ids, dependencies, parallelism flags | Read, Write (feature.yaml tasks section) | `{tasks, dependency_graph, decision_log_entries}` |
| `sdd-executor` | Implement one task, run local unit/contract evals | Read, Write, Edit, Bash | `{task_id, commit_sha, local_evals_passed, decision_log_entries}` |
| `sdd-eval-runner` | Dispatch full eval suite, write verdict + evidence | Read, Bash, Write (.sdd/runs/* only) | `{run_id, summary, failed_assertions}` |
| `sdd-judge` | Fresh-context PASS/NEEDS_WORK on diff + verdict + spec | Read only | `{verdict: PASS\|NEEDS_WORK, findings, rationale}` |

Each subagent's full system prompt + tool allowlist + return schema lives at `sdd-plugin/agents/<name>.md`.

---

## 4. The single feature.yaml

One file per feature is the source of truth for spec + evals + plan. Layout:

```yaml
id: 001-google-oauth
title: Google OAuth login
status: in_progress        # pending | in_progress | done | escalated
phase: execute             # spec | eval-spec | plan | execute | eval-run | verify | done
spec_hash: sha256:abc123...
created_at: 2026-05-26T12:00:00Z

# ─── SPEC ───
intent: |
  Users sign in with Google in one click...

non_goals:
  - email/password fallback

assertions:
  - id: A1
    statement: "Sign-in page shows a single 'Continue with Google' button."
    evals:
      - { tier: journey, runner: playwright, file: evals/A1.spec.ts, gate: required, evidence: [screenshots/A1.png] }
      - { tier: ux,      runner: judge,     rubric: evals/A1.ux.md, gate: flag }

# ─── PLAN ───
tasks:
  - id: T-001
    title: "Wire OAuth client"
    status: completed
    commit: a1b2c3d
    eval_ids: [A1, A2]
  - id: T-002
    title: "Session persistence"
    status: pending
    blocked_by: [T-001]
    eval_ids: [A3]

# ─── VERDICT POINTERS ───
latest_run: .sdd/runs/001-google-oauth/2026-05-26T14-28-00Z/

# ─── RETRY STATE ───
retries:
  spec: 0
  eval-spec: 0
  plan: 0
  execute: 1
  eval-run: 0
  verify: 0
```

### Hash canonicalization (load-bearing)

To compute `spec_hash`:
1. Load YAML → dict.
2. Remove `spec_hash`, `tasks`, `latest_run`, `retries`, `phase`, `status` (non-spec fields).
3. Sort keys recursively.
4. Serialize canonical YAML (no trailing whitespace, fixed newlines, comments stripped).
5. SHA256 the bytes.

`sdd hash-spec <feature-id>` is the only authoritative implementation. Hash drift detection compares stored `spec_hash` against re-computed hash; mismatch blocks transitions until `/sdd-respec` runs.

---

## 5. The six eval tiers

| Tier | Checks | Default runner | Default gate |
|---|---|---|---|
| `unit` | Pure function correctness | vitest / pytest / xctest | required |
| `contract` | API & data-shape conformance | vitest + zod / pytest + pydantic | required |
| `journey` | End-to-end user flow | playwright / maestro / detox | required |
| `ux` | Visual / interaction quality vs. rubric | judge subagent (LLM-as-judge) | flag (advisory) |
| `semantic` | Freeform output meets a rubric | judge subagent | required iff assertion involves LLM output |
| `regression` | Golden-dataset pass rate stable | custom diff runner | required |

Gates per assertion: `required` (FAIL blocks), `flag` (FAIL surfaces but allows), `advisory` (always allows).

---

## 6. The verdict file (`latest.json`)

One per eval run. Schema in `sdd-plugin/schemas/verdict.schema.json`. Key fields:

```json
{
  "feature_id": "001-google-oauth",
  "spec_hash": "sha256:abc123...",
  "run_id": "2026-05-26T14-28-00Z",
  "summary": { "total_evals": 12, "passed": 11, "flagged": 1, "failed": 0, "overall": "PASS" },
  "per_assertion": [
    { "id": "A1", "verdict": "PASS", "evals": [{ "tier": "journey", "runner": "playwright", "verdict": "PASS", "duration_ms": 2450, "evidence_present": ["screenshots/A1.png"], "log_path": "logs/A1.txt" }] }
  ],
  "anti_collusion": { "builder_model": "claude-opus-4-7", "judge_model": "claude-sonnet-4-6", "different_models": true }
}
```

The gate predicate `gate_open(feature, phase)` is a pure function over `latest.json` + `feature.yaml`. The CLI reads it; no persisted gate files.

---

## 7. Default-FAIL across three layers

1. **Verdict-level:** every assertion starts FAIL. Flipping to PASS requires runner output + evidence-Read hook (inherited from Anthropic's `cwc-long-running-agents`).
2. **Skeleton-level:** eval-author writes runner files that fail by default (`expect(true).toBe(false)` placeholder + `TODO: implement after spec freeze`). The first executor task is to make the corresponding eval pass.
3. **Gate-level:** the CLI's gate predicate defaults FAIL. Returns PASS only when its precondition is met by disk state.

Three independent invariants. All must succeed for advance. The hallucinating builder cannot defeat all three.

---

## 8. Anti-collusion: evidence + fresh judge + different model

- **Evidence-Read hook** (`hooks/track-read.sh` + `hooks/verify-gate.sh`, inherited from Anthropic). Writes to verdict files require prior Read of evidence file. Counter resets on gated write.
- **Evidence-dir write restriction.** Writes to `.sdd/runs/*/evidence/` allowed ONLY for `sdd-eval-runner` (per-subagent tool allowlist + PreToolUse hook keyed on `CLAUDE_AGENT_NAME`). The builder cannot fabricate its own pass evidence.
- **Fresh-context judge** (`sdd-judge` subagent), no Write/Edit tools, no awareness of the build.
- **Different-model judge** (recommended): `policy.yaml: models.judge` defaults to a model different from `models.builder`. Same-model is allowed but emits a warning.

---

## 9. The handoff dossier (`.sdd/handoff/current.md`)

≤ 200 lines, regenerated from manifest after every commit point. A fresh session reads only this dossier + the manifest + the active feature.yaml.

```markdown
# SDD Handoff @ 2026-05-26T14:30:00Z

## GOAL
<one paragraph from goal.md>

## CURRENT_PHASE
execute (on 001-google-oauth)

## ACTIVE_FEATURE
**001-google-oauth** — Google OAuth login
- spec_hash: sha256:abc123...
- completed: T-001, T-002
- pending: T-003, T-004, T-005

## LAST_VERDICT
PASS — judge approved T-002 commit. Full: .sdd/runs/.../latest.json

## NEXT_ACTION
Spawn `sdd-executor` for task T-003 (session persistence).
Dossier: .sdd/features/001-google-oauth/feature.yaml + this handoff.

## OPEN_QUESTIONS
(none)

## DECISIONS_LOG_DELTA
- 14:25: chose httpOnly cookies for session token (XSS resilience).

## POLICY_STATE
Tokens (soft): 47,200 / 500,000
Wall clock (hard): 18min / 240min
Retries (hard): execute 1 / 5
Escalation: github-issue
```

---

## 10. Factory bounds (`policy.yaml`)

```yaml
caps:
  wall_clock_minutes: 240          # hard; checked by `sdd next`
  retries_per_phase: 5             # hard; per (feature, phase)
  total_tokens_soft: 500000        # soft; surfaced in dossier, not enforced
  features_per_run: 10             # hard; factory stops after N features

models:
  builder: claude-opus-4-7
  judge: claude-sonnet-4-6
  spec_author: claude-opus-4-7

escalation:
  channel: github-issue            # github-issue | slack-webhook | local-file
  github:
    repo: "user/project"
    label: sdd-escalation

triggers:
  enable_stop_hook: true
  enable_external_orchestrator: false  # set true to allow `sdd loop`
```

When a hard cap is hit, the framework transitions the affected feature to `escalated`, materializes a handoff dossier pointing at the escalation channel, and exits.

---

## 11. The four handoff triggers

| Trigger | When | Mechanism |
|---|---|---|
| Task-boundary | End of every subagent return | Subagent writes; orchestrator runs `sdd commit` |
| Stop-hook | Session exits for any reason while SDD state is in-progress | `settings.json` Stop hook runs `sdd handoff --safe` |
| External orchestrator | Factory mode | `sdd loop` shell script spawns `claude -p` per turn |
| User-driven | Operator invokes `/sdd-handoff` | Manual override |

All four active simultaneously by default. Defense in depth.

---

## 12. Operator controls

- **`.sdd/state/AGENT_STOP`** — touch to kill. PreToolUse hook halts all tool calls while file exists.
- **`.sdd/state/STEER.md`** — write to redirect mid-run. UserPromptSubmit hook prepends contents + deletes (read-once).
- **`/sdd-respec`** — deliberate path to change a frozen spec. Bumps hash, regenerates evals, resets downstream gates.
- **`/sdd-handoff`** — manual freeze.
- **`/sdd-resume`** — fresh session entry.
- **`/sdd-status`** — print manifest + dossier summary.

---

## 13. The slash commands

| Command | Skill file | What it does |
|---|---|---|
| `/sdd-objective <goal>` | `skills/sdd-objective/SKILL.md` | Creates `.sdd/`, writes `goal.md`, `manifest.yaml`. |
| `/sdd-spec` | `skills/sdd-spec/SKILL.md` | Spawns `sdd-spec-author` for current pending feature. |
| `/sdd-eval-spec` | `skills/sdd-eval-spec/SKILL.md` | Spawns `sdd-eval-author`. |
| `/sdd-plan` | `skills/sdd-plan/SKILL.md` | Spawns `sdd-plan-builder`. |
| `/sdd-execute` | `skills/sdd-execute/SKILL.md` | Loop: spawn `sdd-executor` for each pending task. |
| `/sdd-eval` | `skills/sdd-eval/SKILL.md` | Spawns `sdd-eval-runner`. |
| `/sdd-verify` | `skills/sdd-verify/SKILL.md` | Spawns `sdd-judge`. |
| `/sdd-handoff` | `skills/sdd-handoff/SKILL.md` | Materializes dossier. |
| `/sdd-resume` | `skills/sdd-resume/SKILL.md` | Fresh-session entry; runs init.sh; reads dossier. |
| `/sdd-factory` | `skills/sdd-factory/SKILL.md` | Autonomous loop until done or escalated. |
| `/sdd-status` | `skills/sdd-status/SKILL.md` | Print state summary. |
| `/sdd-respec` | `skills/sdd-respec/SKILL.md` | Deliberate spec re-freeze. |

---

## 14. Filesystem layout

```
project-root/
├── .sdd/
│   ├── manifest.yaml              # global SSOT
│   ├── goal.md                    # north star
│   ├── decisions.md               # append-only ADR log
│   ├── policy.yaml                # factory bounds
│   ├── init.sh                    # per-project smoke
│   ├── handoff/
│   │   ├── current.md             # next-session dossier
│   │   └── archive/               # prior handoffs
│   ├── features/
│   │   └── 001-feature/
│   │       ├── feature.yaml       # spec + evals + plan
│   │       └── evals/             # runner-specific files
│   ├── runs/
│   │   └── 001-feature/
│   │       └── <run_id>/
│   │           ├── latest.json
│   │           └── evidence/      # written only by sdd-eval-runner
│   ├── runners/                   # adapter configs (playwright.yaml, ...)
│   ├── hooks/                     # PreToolUse + Stop hook scripts
│   └── state/
│       ├── .evidence-reads        # gated-write counter (Anthropic-inherited)
│       ├── AGENT_STOP             # operator kill-switch
│       └── STEER.md               # operator redirect
├── sdd-plugin/                    # the plugin itself
│   ├── skills/                    # 12 skills above
│   ├── agents/                    # 6 subagent definitions
│   ├── bin/
│   │   └── sdd                    # mechanical CLI (Python)
│   ├── schemas/                   # JSON schemas
│   ├── templates/                 # init.sh per project type
│   └── settings.snippet.json      # hooks to merge into user settings
└── (your app code)
```

---

## 15. Constraints (read before installing)

- `.sdd/` must live on a **local POSIX filesystem.** Sync services (Dropbox, iCloud, OneDrive, NFS) may corrupt state under concurrent writes.
- The framework requires **git**. Every commit point is a real commit.
- Subagents require a Claude Code version that supports per-subagent tool allowlists and `CLAUDE_AGENT_NAME` env exposure.
- Cost caps in v0.1 are wall-clock + retries (hard). Token caps are soft (best-effort post-hoc).
- v0.1 runs **one feature at a time** (pipeline topology). Parallel feature slices are a v0.2 evolution (Variant C in design notes).

---

## 16. Quick-start

```bash
# 1. Install the plugin (one-time)
cp -r sdd-plugin ~/.claude/plugins/
# Merge sdd-plugin/settings.snippet.json into your settings.json hooks block.

# 2. In any project:
cd my-project
/sdd-objective "Build the user-facing OAuth login flow"
# (Creates .sdd/, writes goal.md, manifest.yaml. Copies init.sh template.)

/sdd-spec
# (Spawns sdd-spec-author for the first feature. Authors feature.yaml's spec section.)

/sdd-eval-spec
# (Spawns sdd-eval-author. Writes evals/ and binds them to assertions.)

/sdd-plan
/sdd-execute     # may invoke multiple times across multiple sessions
/sdd-eval
/sdd-verify
# (Each phase may run in a fresh session; handoff dossier resumes state.)

# OR: autonomous mode
/sdd-factory
# (Runs the whole loop with policy.yaml bounds.)
```

If the context dies mid-flight:
```bash
# Start a fresh Claude Code session
/sdd-resume
# (Reads handoff/current.md, runs init.sh, prints next action, you continue.)
```

---

## 17. What SDD is NOT

- **Not a test runner.** Bring your own (vitest, pytest, playwright, maestro, ...). SDD adapts.
- **Not a project tracker.** Use Linear/GitHub Issues for cross-feature roadmapping; SDD owns the per-feature state machine.
- **Not magic.** It's a structured discipline plus a state machine plus six subagents. If your spec is vague, your code will be too.
- **Not a replacement for human judgment.** The judge subagent is a defense-in-depth check, not a substitute for code review.

---

## 18. Where to go next

- `reasoning/00–06` — the design trail. Read in order if you want to understand why decisions were made.
- `reasoning/09-software-factory.md` — autonomous mode in depth.
- `sdd-plugin/` — the actual installable framework.
- `examples/` — a worked example through every phase.
