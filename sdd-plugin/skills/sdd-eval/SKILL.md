---
name: sdd-eval
description: Run the full eval suite for the current feature. Spawns sdd-eval-runner, which writes verdict + evidence. Only this subagent may write to .sdd/runs/.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-eval

## Steps

1. `sdd next` → must say `sdd-eval-runner`.
2. Spawn `sdd-eval-runner` with feature.yaml path + dossier.
3. Parse return. Check `summary.overall`.
4. `sdd validate --feature <id>` (verifies the verdict file matches schema).
5. If overall is `PASS` or `FLAG-ONLY`: phase: verify; `sdd commit`; `sdd handoff`.
6. If overall is `FAIL`: increment retries.eval-run; route back to execute with findings via STEER.md; commit; handoff. Tell user.

## Note

The eval-runner has exclusive write access to `.sdd/runs/`. The verify-gate hook enforces this; do not attempt to write evidence yourself.
