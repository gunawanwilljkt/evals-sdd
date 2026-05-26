---
name: sdd-handoff
description: Manually materialize the handoff dossier. Use this when you want to pause SDD or before stepping away from the terminal.
allowed-tools: [Bash, Read]
---

# /sdd-handoff

## Steps

1. Run `sdd handoff` via Bash.
2. Read `.sdd/handoff/current.md` and show the user a one-paragraph summary.
3. Tell user: "Handoff written. A fresh session can resume with `/sdd-resume`."
4. (Optional) If the user said "I'm done for now," nothing else to do.

## What this does NOT do

- It does NOT commit pending uncommitted .sdd/ changes — that would conflate user intent with autosave. The Stop hook handles that.
- It does NOT advance phase.
