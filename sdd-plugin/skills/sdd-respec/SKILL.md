---
name: sdd-respec
description: Deliberately re-freeze a feature's spec. Bumps spec_hash, archives prior evals, re-runs eval-author to regenerate bindings, and resets downstream gates. Use when intent has genuinely changed.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-respec

## Steps

1. Confirm with the user: "This will re-author evals for `<feature-id>` and reset its phase to `eval-spec`. Continue? (y/n)"
2. On confirm:
   - Archive current feature.yaml: `cp feature.yaml feature.yaml.respec-<timestamp>` (or git tag).
   - Spawn `sdd-spec-author` for the feature with prior intent as context.
   - On return: `sdd hash-spec --write`; `sdd validate`.
   - Reset feature.yaml `phase: eval-spec`, clear `tasks`, clear `latest_run`, reset `retries`.
   - Append to decisions.md: `<timestamp>: /sdd-respec on <feature-id> — rationale from user`.
   - `sdd commit -m "[SDD-respec] <feature-id>"`.
   - `sdd handoff`.
3. Tell user: "Spec re-frozen. Re-run `/sdd-eval-spec` to bind evals."

## What you do NOT do

- Don't allow respec on a feature in `done` status — those are immutable. (User must create a new feature.)
- Don't preserve old evals — they may no longer be valid against the new spec.
- Don't lose history — every respec is captured in decisions.md.
