---
name: sdd-spec
description: Author the spec section of the current pending feature. Spawns the sdd-spec-author subagent in a fresh context, validates its output, commits.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-spec

## Your steps

1. Run `sdd next` via Bash. Parse the JSON output.
2. If `action != "spawn"` or `subagent != "sdd-spec-author"`, tell the user what state the framework is actually in and stop. (Example: "The framework says phase is `plan`, not `spec`. Run `/sdd-plan` instead.")
3. Spawn `sdd-spec-author` via the Agent tool with:
   - **subagent_type:** `sdd-spec-author`
   - **prompt:** include feature_id, the path to `feature.yaml`, the path to the handoff dossier, and any prior NEEDS_WORK findings (from retry).
4. Parse the subagent's structured JSON return.
5. If `status == "NEEDS_WORK"`, write findings to `.sdd/state/STEER.md` (so on next retry the steer hook surfaces them), increment `retries.spec` in feature.yaml, and stop. Tell the user.
6. If ready_for is set: run `sdd hash-spec --write <feature-id>` then `sdd validate --feature <feature-id>`. If validation passes:
   - Update feature.yaml: `phase: eval-spec`.
   - Run `sdd commit -m "[SDD-spec] <feature-id> spec authored"`.
   - Run `sdd handoff`.
7. Print the new state to the user; tell them to run `/sdd-eval-spec` next, OR run it yourself if the user said "go autonomous."

## What you do NOT do

- Don't write code yourself. You orchestrate, the subagent creates.
- Don't change subagent return data — pass it through to the framework.
- Don't ignore a NEEDS_WORK. Surface it.
