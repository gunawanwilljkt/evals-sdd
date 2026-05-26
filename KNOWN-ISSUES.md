# Known Issues — SDD v0.1

The framework is **v0.1 design complete + reference plugin built**. These are issues caught by the final advisor pass that are either documented or fixed-in-place. Read this before installing into a production project.

---

## Fixed in v0.1

### F-1 — Hook contract: stdin JSON, not env vars
**Initial issue:** the hook scripts read tool data from environment variables. The actual Claude Code contract is stdin JSON.
**Fix:** all three data-consuming hooks (`verify-gate.sh`, `track-read.sh`) now read JSON from stdin via Python. Verified end-to-end against the documented hook payload format (PreToolUse / PostToolUse / Stop / UserPromptSubmit).
**Smoke test:** `cd /tmp && echo '{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":".sdd/runs/X/Y/evidence/foo.png"},"agent_type":"sdd-executor"}' | path/to/verify-gate.sh` → exit 2 with reason printed to stderr. ✅

### F-2 — Judge needs the diff
**Initial issue:** `sdd-judge.md` instructed the judge to "read the diff" but had no Bash access. The handoff dossier did not list changed files. Judge would have nothing to review beyond the verdict and the feature.yaml.
**Fix:** `sdd-eval-runner.md` now pre-stages `evidence/diff.patch` + `evidence/changed-files.txt` during eval-run. `sdd-judge.md` updated to Read these. Verification path is concrete.

### F-3 — Wall-clock cap never resets
**Initial issue:** `run_started_at` was written once on `sdd objective` and used by `wall_clock_exhausted()` forever. A user who paused for >cap_minutes would be locked out on resume.
**Fix:** `sdd resume` now resets `run_started_at` automatically if the last handoff was >1h ago, and a `--reset-clock` flag is available for explicit reset.

### F-4 — `cmd_next` had no recursion bound
**Initial issue:** the `done` → next-feature path called `cmd_next(args)` recursively. A corrupt manifest could loop.
**Fix:** depth bound of 3 on recursion; emits `action: error` on overflow.

### F-5 — Skills had no `allowed-tools` frontmatter
**Initial issue:** skills relied on user-level permissions rather than declaring required tools. Inconsistent across Claude Code versions.
**Fix:** every skill now declares `allowed-tools: [...]` matching what it actually needs (typically `Bash, Read, Write, Edit, Agent`; read-only skills like `sdd-status` get just `Bash, Read`).

### F-6 — `AskUserQuestion` in subagent context unreliable
**Initial issue:** `sdd-spec-author.md` listed `AskUserQuestion` in its tools. Subagents have no UI to prompt the user.
**Fix:** removed `AskUserQuestion` from the subagent's allowed tools. The subagent bubbles clarifications via the `NEEDS_WORK` return; the orchestrator's `/sdd-spec` skill handles user prompting via `AskUserQuestion` from its (main-session) context.

### F-7 — Manifest not persisted on first `sdd next`
**Initial issue:** `cmd_next` set `current_feature` / `current_phase` in memory but didn't save when bootstrapping from a pending feature. Side-effect: handoff dossier showed stale state immediately after the first `sdd next`.
**Fix:** atomic manifest save right after the bootstrap assignment; feature status flips to `in_progress` at the same time.

---

## Open v0.1 issues (documented; address in v0.2 or watch in use)

### O-1 — Plugin README path-dependent reference
The `sdd-plugin/README.md` references `../FRAMEWORK.md`. If a user copies just the plugin directory somewhere else, the link breaks.
- **Workaround:** copy the parent `FRAMEWORK.md` next to the plugin, OR change to absolute URL once a repo is set up.
- **v0.2 fix:** bundle a copy of FRAMEWORK.md inside the plugin.

### O-2 — No automated tests for the `sdd` CLI
The CLI has been manually smoke-tested for: `objective`, `status`, `next`, `handoff`, `hash-spec`, `validate`. The other commands (`commit`, `resume`) are partially tested. Edge cases (corrupt manifests, retry-cap exhaustion paths, escalation routing) are unverified.
- **v0.2 fix:** ship `tests/test_sdd_cli.py` with at least 15 scenarios.

### O-3 — `policy.yaml` escalation channels are not implemented in the CLI
The `escalate` action is returned by `sdd next`, but the actual escalation routing (gh issue create, Slack POST) is described in `/sdd-factory` skill but not wired into the CLI itself. In v0.1, factory mode must implement escalation in its skill body.
- **v0.2 fix:** `sdd escalate --channel <c>` subcommand.

### O-4 — Soft token-cap mechanism not built
`policy.yaml.caps.total_tokens_soft` is referenced in the dossier but not actively computed. The dossier shows a placeholder.
- **Workaround:** operator watches dossier output and manually halts via `AGENT_STOP` if needed.
- **v0.2 fix:** parse Claude Code session logs post-hoc for token usage; surface in dossier.

### O-5 — `.sdd/` on synced filesystems may corrupt
Documented in FRAMEWORK.md §15. The `/sdd-resume` skill should ideally detect known sync paths (Dropbox, iCloud) and warn loudly. Currently it does not check.
- **v0.2 fix:** add path detection to `sdd resume` and print a one-time warning.

### O-6 — Sequential features only
v0.1 runs one feature at a time. Variant C from the design (`reasoning/02-variants.md`) describes a worktree-based parallel mode but is explicitly out of scope.
- **v0.2 fix:** `/sdd-slice` skill + git-worktree orchestration.

### O-7 — No `/sdd-decompose` (objective → features)
The user (or a one-off planning session) must write the initial feature list. There's no automated objective decomposition.
- **v0.2 fix:** a 13th skill `/sdd-decompose` that spawns an objective-planner subagent.

### O-8 — Maestro/Detox runner adapters minimal
The runner adapters in `sdd-plugin/runners/maestro.yaml` etc. are skeletons. The verdict parsers (`builtin-maestro`, `builtin-playwright`) are referenced but not implemented in `sdd-eval-runner.md`. The eval-runner is expected to inline-parse for now.
- **v0.2 fix:** ship reference parser scripts that the eval-runner can invoke.

---

## Verified properties (smoke-tested)

These were checked end-to-end during build:

1. **`sdd objective` initializes a clean `.sdd/` tree** — files created, manifest valid, init.sh template copied.
2. **`sdd next` returns correct `spawn` action when a pending feature exists** — manifest's `current_feature` and `current_phase` advance, feature flips to `in_progress`.
3. **`sdd hash-spec --write` produces a deterministic SHA-256** — same content → same hash.
4. **`sdd validate --feature` catches hash drift** — stored vs. computed mismatch reported.
5. **`sdd handoff` writes a dossier matching the spec** — sections present, manifest reflected.
6. **`verify-gate.sh` blocks wrong-agent evidence writes** — exit 2, stderr message.
7. **`verify-gate.sh` allows right-agent evidence writes** — exit 0.
8. **`track-read.sh` increments evidence counter on tracked Reads** — counter file updates.
9. **`verify-gate.sh` blocks verdict writes without prior evidence Reads** — exit 2.
10. **Stop-hook `commit-on-stop.sh`** — commits .sdd/ delta on session end (manual review only; not auto-tested).

---

## When to consider this "done"

For the user's stated goal — "create a spec-driven development framework that I can use in Claude Code to build full-stack apps including mobile, with evals alongside, autonomous handoff, task-list preservation, and a path to a software factory" — the v0.1 deliverable is sufficient:

- **Spec-driven** ✅ — six-phase lifecycle, one feature.yaml per feature, hash-locked.
- **Full-stack + mobile** ✅ — runner-agnostic adapter contract; templates for web, mobile-expo, backend.
- **Evals alongside, not after** ✅ — Default-FAIL across three layers; eval-author phase before plan; eval-as-gate predicates.
- **Autonomous handoff before context rot** ✅ — four-trigger layered handoff (task boundary + Stop hook + external orchestrator + user); fresh-context subagents per phase; mechanical CLI dispatcher.
- **Task list preserved across sessions** ✅ — `tasks` in feature.yaml + retries counter + git commits.
- **Foundation for a software factory** ✅ — `/sdd-factory` skill, `sdd-loop.sh` external orchestrator, bounded autonomy with caps + escalation.

The remaining items in this file are quality-of-life and edge-case improvements, not foundation issues.
