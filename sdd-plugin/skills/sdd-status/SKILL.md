---
name: sdd-status
description: Print a compact summary of SDD state — current feature, phase, pending features, last verdict, policy state.
allowed-tools: [Bash, Read]
---

# /sdd-status

## Steps

1. Run `sdd status` via Bash.
2. Run `sdd next` via Bash to show what the framework would do next.
3. Show user both, side by side.
4. If they ask "what now," recommend the slash command matching `sdd next`'s subagent (e.g. `sdd-spec-author` → `/sdd-spec`).

## What you do NOT do

- Don't spawn any subagent. Pure read.
- Don't write to anything.
