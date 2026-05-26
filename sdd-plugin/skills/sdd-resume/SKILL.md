---
name: sdd-resume
description: Fresh-session entry point. Runs init.sh, reads handoff dossier, validates manifest, prints NEXT_ACTION. The first command a fresh session should run.
allowed-tools: [Bash, Read]
---

# /sdd-resume

## Steps

1. Run `sdd resume` via Bash.
2. Parse the JSON line; if `ok: false`, show the user the reason and stop (the framework refuses to continue with a broken environment).
3. If `ok: true`:
   - The dossier is printed after the JSON line; surface its NEXT_ACTION to the user.
   - If `steer` is non-null, mention that operator steering was applied this turn.
4. Ask the user: "Continue from here?" Or just continue if they invoked you with intent.

## What you do NOT do

- Don't bypass `init.sh`. If it fails, the framework halts for a reason.
- Don't ignore steer messages — they're operator overrides.
- Don't speculate about state. Trust the dossier.
