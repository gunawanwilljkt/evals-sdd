---
name: sdd-objective
description: Initialize the SDD framework in the current project and capture the north-star objective. Creates .sdd/ skeleton, writes goal.md, manifest.yaml, policy.yaml, init.sh, and an initial handoff dossier.
allowed-tools: [Bash, Read, Write, Edit]
---

# /sdd-objective

User invokes: `/sdd-objective "<the goal>"`

## Your steps

1. Run `sdd objective "<the goal>"` via Bash.
2. Inspect the output JSON; confirm `initialized: true`.
3. Read `.sdd/handoff/current.md` and print a brief summary to the user.
4. Ask the user (via plain text — NOT AskUserQuestion unless they need to choose):
   - "What's the first feature to build? I'll add it to the pending list and start `/sdd-spec`."
   - Or, if they've already described features in the objective text, **derive** a feature list and write it to `manifest.yaml` under `features:`.

## Adding features to manifest

When the user names features, append entries like:
```yaml
features:
  - id: "001-feature-slug"
    title: "Human readable title"
    status: "pending"
    phase: null
```

IDs are zero-padded 3-digit numbers, prefix-incrementing. Slug is kebab-case from the title.

## What you do NOT do

- Don't run any subagent. That's the job of `/sdd-spec` next.
- Don't ask the user 17 questions. Keep this command lightweight.
- Don't touch any project source code.

## Hand off

After this command, tell the user:

> "SDD initialized. Goal captured. Next: run `/sdd-spec` to author the first feature, or edit `.sdd/manifest.yaml` to add more features to the pending list."
