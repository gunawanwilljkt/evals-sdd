---
name: sdd-eval-spec
description: Bind every spec assertion to executable evals. Spawns sdd-eval-author to produce eval skeleton files and YAML bindings. Default-FAIL by design.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-eval-spec

## Steps

1. Run `sdd next`. Verify `subagent == "sdd-eval-author"`.
2. Spawn `sdd-eval-author` with the feature.yaml path + dossier.
3. Parse return JSON.
4. If `missing_assertions` is non-empty, that's NEEDS_WORK. Surface, increment retries.
5. If ready: run `sdd validate --feature <id>` (it checks every assertion has ≥1 eval and that referenced skeleton files exist on disk).
6. On valid: feature.yaml `phase: plan`, then `sdd commit -m "[SDD-eval-spec] <id> evals bound"` and `sdd handoff`.
7. Tell user: "Eval bindings authored, all skeletons fail by default. Run `/sdd-plan` next."

## What you do NOT do

- Don't add evals yourself.
- Don't let an assertion be unbound.
- Don't let the runner skeleton files passively pass — they MUST fail until the executor implements.
