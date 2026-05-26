---
name: sdd-factory
description: Run the autonomous loop — spec → eval-spec → plan → execute → eval-run → verify → done, for every pending feature, bounded by policy.yaml. Stops on cap exhaustion, AGENT_STOP, or all features done.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-factory

This is the **autonomous mode**. Bounded by hard caps in policy.yaml. Will not run forever.

## Steps (the loop)

```
loop:
  # Layer 1: kill-switch
  if file_exists(".sdd/state/AGENT_STOP"):
    halt; tell user; exit

  # Layer 2: cost cap
  result = run `sdd next`
  if result.action == "halted": halt; exit
  if result.action == "escalate":
    materialize escalation per policy.yaml; halt; tell user; exit
  if result.action == "done": tell user "all features complete"; exit

  if result.action == "gate-blocked":
    tell user the reason; exit (this needs human input)

  # Layer 3: spawn and validate
  spawn result.subagent with structured dossier
  parse subagent return
  run `sdd validate --feature <id>`
  on NEEDS_WORK: write findings to STEER.md, increment retries, `sdd commit`, `sdd handoff`; continue
  on success: advance phase as appropriate, `sdd commit`, `sdd handoff`; continue
```

## Hard limits (from policy.yaml; you do NOT override)

- `caps.wall_clock_minutes` — enforced by `sdd next` returning `escalate`.
- `caps.retries_per_phase` — enforced by `sdd next` returning `escalate`.
- `caps.features_per_run` — enforced by `sdd next` returning `done` after N features.

## Anti-collusion preserved

The factory loop still routes through `sdd-judge` at every verify phase. The judge uses `policy.yaml.models.judge` (defaults different from builder). The verify gate is not skippable in factory mode.

## Escalation

When `sdd next` returns `escalate`:
1. Read `.sdd/handoff/current.md`.
2. Per policy.yaml `escalation.channel`:
   - `github-issue`: use `gh issue create` with the dossier as body and label `sdd-escalation`.
   - `slack-webhook`: POST to the webhook URL.
   - `local-file`: write to `.sdd/ESCALATIONS/<timestamp>.md`.
3. Tell user: "Factory escalated on <feature>. <channel> notified."

## What you do NOT do

- Don't run past hard caps.
- Don't override AGENT_STOP.
- Don't bypass the judge.
- Don't run if `.sdd/` is missing.
