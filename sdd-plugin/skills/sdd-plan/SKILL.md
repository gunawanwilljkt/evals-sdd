---
name: sdd-plan
description: Decompose spec+evals into ordered tasks. Spawns sdd-plan-builder; produces tasks list with eval_id bindings.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-plan

## Steps

1. `sdd next` → must say `sdd-plan-builder`.
2. Spawn `sdd-plan-builder` with feature.yaml + dossier.
3. Parse return; check `uncovered_assertions` is empty.
4. `sdd validate --feature <id>`.
5. On valid: phase: execute; `sdd commit`; `sdd handoff`.
6. Tell user: "Plan ready (N tasks, M parallel-eligible). Run `/sdd-execute` next."

## Notes

- If the plan over-shards (>15 tasks) or under-shards (1 mega-task), that's a quality signal. Trust the builder; the executor will surface real issues.
