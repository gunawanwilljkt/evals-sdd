---
name: sdd-verify
description: Independent fresh-context judge review of the feature's diff + verdict. The anti-collusion check. Only this gate flips a feature to done.
allowed-tools: [Bash, Read, Write, Edit, Agent]
---

# /sdd-verify

## Steps

1. `sdd next` → must say `sdd-judge`.
2. Spawn `sdd-judge` (NOTE: this subagent uses a different model than the builder by default).
   Pass: feature.yaml path, latest.json path, the list of changed files (read via `git diff --name-only HEAD~N HEAD` where N is the number of task commits for this feature).
3. Parse return.
4. If `verdict == "PASS"`:
   - Set feature.yaml `phase: done`, `status: done`.
   - `sdd commit -m "[SDD-done] <id>"`.
   - `sdd handoff`. Tell user: "Feature done. Next feature (if any) starts on `/sdd-spec`."
5. If `verdict == "NEEDS_WORK"`:
   - Write findings to `.sdd/state/STEER.md`.
   - Increment retries.verify.
   - If under cap: route phase back to `execute`, commit, handoff. Tell user.
   - If over cap: phase: escalated, commit, handoff. Tell user with escalation path from policy.yaml.

## Note

The judge has no Write tools and (by recommended config) a different model than the builder. This is the strongest anti-collusion check in the framework. Trust its NEEDS_WORK verdicts; they catch things the builder couldn't see.
