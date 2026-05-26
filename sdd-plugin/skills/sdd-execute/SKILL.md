---
name: sdd-execute
description: Execute pending tasks one at a time via fresh-context sdd-executor subagents. Each task is one commit. Continues until all tasks done OR a NEEDS_WORK or retry-cap-exhausted state.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-execute

## Steps (loop)

```
loop:
  result = run `sdd next`
  if result.action != "spawn" or result.subagent != "sdd-executor":
    break (out of execute phase or gated)

  spawn sdd-executor with:
    - feature_id
    - task_id (from `sdd next` output)
    - feature.yaml path
    - any prior NEEDS_WORK findings (read from .sdd/state/STEER.md)

  parse subagent return

  if status == "NEEDS_WORK":
    write findings to .sdd/state/STEER.md
    increment feature.retries.execute via in-place feature.yaml update
    if retries >= cap: transition feature.status to "escalated"; commit; break
    else: continue (will retry same task)

  if status == "completed":
    # feature.yaml's task was updated by the subagent
    run `sdd validate --feature <id>`
    run `sdd commit -m "[SDD-task] <task-id>"`
    run `sdd handoff`
    continue
```

When the loop ends:
- If all tasks done: phase advances to `eval-run`. Tell user: "Tasks complete. Run `/sdd-eval`."
- If escalated: tell user the blockers; surface .sdd/handoff/current.md.

## Hand-off discipline

This skill is **bounded by the handoff dossier write at every iteration**. If the session dies mid-loop, the next session reads handoff/current.md, runs `sdd next`, and continues. The same iteration is idempotent.

## What you do NOT do

- Don't execute tasks yourself. The executor subagent does that.
- Don't skip the validate step.
- Don't loop past the cap.
