# 03 — Variant Decision (Post-Advisor #2)

> **Date:** 2026-05-26.
> **Triggered by:** completion of variant drafting + advisor pass #2.

---

## Verdict: **Variant B′ — Pipeline of specialized fresh-context subagents, with co-located YAML state**

The advisor confirmed Variant B is the right architecture but identified that combining B's specialized topology with A's single-file `feature.yaml` is strictly better than B as written. We adopt this synthesis. Calling it **Variant B′** in the reasoning corpus and **"the SDD architecture"** in the framework spec.

### Why B′ over A and C

- **vs. A (Monolith):** A's single builder cannot satisfy the anti-collusion or context-rot requirements at the scale the user described. Same builder writing spec and code is exactly the failure mode the user is paying to avoid.
- **vs. C (Swarm):** C's worktree parallelism is the right *v0.2* evolution but introduces N new failure modes (merge conflicts, slice-shard quality, cross-slice contract drift) that B′ doesn't have. Earn the right to that complexity later.

### Scoring correction (per advisor)

Eval-coverage breadth should be A=4, B=4, C=4. It's a function of the eval contract, not the file layout. B′ inherits B's score adjusted: **141 (down from 145, still highest)**.

---

## Six locked design moves (post-advisor)

### M-001: Single file per feature — `feature.yaml`

Spec, evals, plan, tasks, verdict pointers — all in one canonicalized YAML file. Hash drift detection over the canonicalized content (sorted keys, normalized whitespace, comments stripped). Other files (PLAN.md, latest.json) are derived/regeneratable.

**Why:** less drift surface than B's 3-file split. Easier to read in a fresh session. Easier to diff.

### M-002: Six specialized fresh-context subagents

| Subagent | Role | Tools | Spawn trigger |
|---|---|---|---|
| `sdd-spec-author` | Drafts intent + assertions + `[NEEDS CLARIFICATION]` markers | Read, Write (feature.yaml spec section), Grep, Glob, AskUserQuestion | `/sdd-spec` |
| `sdd-eval-author` | Adds eval bindings + creates runner skeleton files | Read, Write (feature.yaml evals section + evals/), WebSearch | After spec PASS |
| `sdd-plan-builder` | Generates tasks list, dependencies, parallelism flags | Read, Write (feature.yaml tasks section) | After eval-spec PASS |
| `sdd-executor` | Implements one task, runs unit/contract evals | Read, Write, Edit, Bash | Per task, in loop |
| `sdd-eval-runner` | Dispatches the full eval suite, writes verdict | Read, Bash, Write (.sdd/runs/) | After all tasks done |
| `sdd-judge` | Fresh-context PASS/NEEDS_WORK on diff + verdict + spec | Read only | After eval-runner |

Each spawns with the Agent tool, has its own context window, returns a structured result.

### M-003: Orchestrator is mechanical, not creative

The user's main session is a **dumb state-machine dispatcher**. State transitions are deterministic from a single read of `manifest.yaml`. The LLM orchestrator's job is:

1. Read manifest.
2. Compute next state via deterministic table.
3. Spawn the right subagent with the right dossier.
4. Validate the subagent's on-disk output (parses, schema match, hash chain intact).
5. Atomically update manifest.
6. Loop or handoff.

The state machine itself is a **Python/Node script** callable via Bash: `sdd next` returns the next subagent + dossier. The LLM orchestrator just runs it. This is what keeps the orchestrator session's own context small at scale.

### M-004: Inherit Anthropic's primitives by name

Adopt verbatim (with credit) from [cwc-long-running-agents](https://github.com/anthropics/cwc-long-running-agents):

- **Default-FAIL contract** — every verdict starts `pass: false`.
- **Evidence-Read tracking** — `track-read.sh` PreToolUse hook + `verify-gate.sh` PreToolUse hook. Writes to verdict files require prior Read of evidence file in that run's evidence/ dir.
- **`init.sh`** per-project — runs at session start, framework refuses to advance if smoke fails.
- **`STEER.md`** — operator mid-run redirect, read-once-and-clear.
- **`AGENT_STOP`** — operator kill-switch file; halts all tool calls while present.
- **`commit-on-stop.sh`** — Stop hook backstop, commits uncommitted work at session end.
- **Fresh-context evaluator** with no Write/Edit tools — our `sdd-judge` subagent.

SDD's value-add is the **layer above** these primitives (spec → eval contract → plan → execute → judge pipeline), not the primitives themselves. Don't re-derive.

### M-005: Judge can use a different model than builder

Manifest accepts `models:` config:
```yaml
models:
  builder: claude-opus-4-7
  judge: claude-sonnet-4-6
```
Anti-collusion is structurally weaker when the same model both writes code and grades it. Letting the judge run on a different model is a one-line config change with real safety value.

### M-006: Concrete handoff dossier shape

Single markdown file `.sdd/handoff/current.md`, ≤ 200 lines:

```markdown
# Handoff @ <timestamp>

## GOAL
<one paragraph from goal.md>

## CURRENT_PHASE
<one of: spec | eval-spec | plan | execute | eval-run | verify | done>

## ACTIVE_FEATURE
<id + title; null if between features>

## LAST_VERDICT
<PASS | NEEDS_WORK | FAIL>; <2-line summary>

## NEXT_ACTION
<concrete: "spawn sdd-executor for task T-003" or "run /sdd-plan">

## OPEN_QUESTIONS
- <each blocker, one line>

## DECISIONS_LOG_DELTA
<entries added since last handoff; full log on disk in decisions.md>
```

A fresh session reads this dossier first, before anything else. The framework's `sdd-resume` skill explicitly chains: read handoff → run init.sh → execute NEXT_ACTION.

---

## What this locks in

- The variant axes are decided. No more "what if we tried X" exploration.
- The subagent inventory is fixed at 6 named roles.
- The state file is one per feature + one global manifest.
- The handoff is one markdown file ≤ 200 lines.
- All Anthropic primitives are adopted by name.
- The orchestrator is mechanical.

## What's still open (to be designed in 04 + 05 + 09)

- The handoff state-machine table (exactly what NEXT_ACTION is for every (phase, verdict) combo).
- The eval contract schema (the YAML schema for the `evals:` section, the verdict JSON schema, the runner-adapter contract).
- The factory loop with cost caps + escalation paths.
- The init.sh contract (what it must verify, how failure is reported).
- The state-machine dispatcher script (Python/Node, callable as `sdd next`).

Moving to those next.
