# 09 — The Software Factory (Autonomous Mode)

> **Premise:** the framework has been hardened in interactive mode. Now we wire the autonomous loop. The factory is what makes "the user describes an objective → working software ships" plausible without a human in the loop.
>
> **Constraint (user-stated):** *bounded* autonomy. Hard caps. Safe escalation. The factory's job is to make confident moves under uncertainty, not to be infallible. When it can't be confident, it escalates.

---

## 1. What "factory mode" actually is

`/sdd-factory` is a single skill that loops the entire SDD pipeline:

```
while True:
  result = `sdd next`
  if result.action == "done": print "all features shipped"; exit
  if result.action == "halted" or "escalate": handle; exit
  if result.action == "gate-blocked": surface and exit (human needed)
  spawn subagent → validate → commit → handoff
```

It is **the same lifecycle as interactive mode**, with one critical change: the **orchestrator does not pause between phases** to ask the user. The loop runs.

This is dangerous **only** if the gates and caps are weak. The framework has been designed precisely so that "let it run" is safe:

- The Default-FAIL contract means no eval = no advance.
- The fresh-context judge with different model means anti-collusion is structural.
- Retry caps mean no infinite loop on a stubborn failure.
- Wall-clock caps mean no runaway cost.
- AGENT_STOP file means the operator can kill it any time.
- Escalation channel means failures surface to a human, not to silence.

---

## 2. The three modes of autonomy

The framework supports three deployment shapes:

### 2.1 In-session factory

```
claude
> /sdd-factory
```

A single Claude Code session runs the loop. Best for: small features, single-machine work, watching it run.

**Failure mode:** the session's own context window will eventually fill from accumulated tool output, even with subagent isolation. After many features, the main session degrades.

**Mitigation:** the loop's orchestrator is mechanical — it only reads subagent JSON returns, not subagent transcripts. Per-feature context overhead is small (≤2k tokens). Practical capacity: ~10–20 features before the orchestrator session itself should be restarted (which the Stop hook + `/sdd-resume` cleanly support).

### 2.2 Headless external loop

```bash
# sdd-loop.sh (shipped under sdd-plugin/bin/sdd-loop.sh — or write your own)
while true; do
  RESULT=$(sdd next)
  ACTION=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin).get('action',''))")

  case "$ACTION" in
    done|halted)        echo "loop: $ACTION"; break ;;
    escalate|gate-blocked) echo "loop: needs human"; break ;;
    spawn)
      # Spawn a fresh claude session for this turn (headless)
      claude -p "/sdd-resume" --max-turns 50
      ;;
    *) echo "unknown action: $ACTION"; break ;;
  esac

  # Light back-off to avoid hammering rate limits
  sleep 5
done
```

Each turn runs in a **fresh `claude -p` session**, so the main orchestrator never accumulates context. The handoff dossier is the only carrier of state between turns.

Best for: large objectives, multi-feature work, hands-off operation.

### 2.3 Scheduled remote agents

For truly long-running objectives, wire the loop to a scheduler (cron, Claude Code's `scheduled-tasks` MCP, GitHub Actions, etc.):

```yaml
# .github/workflows/sdd-factory.yml
on:
  schedule: [{ cron: "*/30 * * * *" }]
  workflow_dispatch:

jobs:
  sdd-tick:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run one SDD turn
        run: |
          export PATH="$PWD/sdd-plugin/bin:$PATH"
          # Run one turn; commit and push if anything advanced.
          claude -p "/sdd-resume" --max-turns 30
          git push
```

Each cron tick = one SDD turn. State lives in the repo. Best for: persistent factory across days/weeks.

---

## 3. Bounded autonomy: the cap matrix

`policy.yaml` declares the bounds. The framework enforces them via `sdd next`'s pre-checks.

| Cap | Default | Mechanism | What happens at exhaustion |
|---|---|---|---|
| `wall_clock_minutes` | 240 | `sdd next` reads `run_started_at` from manifest | `action: escalate, reason: wall-clock-cap` |
| `retries_per_phase` | 5 | `sdd next` reads `feature.retries[phase]` | `action: escalate, reason: retry-cap-exhausted-on-<phase>` |
| `features_per_run` | 10 | `sdd next` counts features done in this run | `action: done, reason: features-cap-reached` |
| `total_tokens_soft` | 500000 | Best-effort post-hoc parse (not enforced) | Surfaced in dossier; no hard stop |

Caps **cannot be raised from inside a subagent**. They live in `policy.yaml` which subagents have no write access to. Operator must edit and commit deliberately.

---

## 4. Escalation: where failures go

When `sdd next` returns `escalate`, the `/sdd-factory` skill routes the failure per `policy.yaml.escalation.channel`:

### 4.1 `github-issue` (recommended for teams)

```yaml
escalation:
  channel: github-issue
  github:
    repo: "user/project"
    label: sdd-escalation
    assignees: [user]
```

The factory:
1. Reads `.sdd/handoff/current.md`.
2. Runs `gh issue create --label sdd-escalation --title "<feature-id>: <phase> exhausted" --body "<dossier>"`.
3. Marks the feature `status: escalated` in manifest.
4. Exits.

The next operator looks at the issue, decides what to do, manually runs `/sdd-respec` or `/sdd-execute` with `STEER.md` containing guidance.

### 4.2 `slack-webhook`

For real-time alerts:
```yaml
escalation:
  channel: slack-webhook
  slack:
    webhook: "https://hooks.slack.com/services/..."
```

Same flow, but POSTs to Slack with the dossier and a link to the repo.

### 4.3 `local-file` (default, no setup)

```yaml
escalation:
  channel: local-file
```

Writes `.sdd/ESCALATIONS/<timestamp>-<feature-id>.md` with the dossier. Operator finds it on their next session.

---

## 5. The "fix the spec, not the code" anti-pattern

This is the failure mode most likely to bite a self-running factory: the model keeps making the wrong code change, then "improves" the spec to match the wrong code, then the eval suite still passes, but the feature now doesn't deliver the intent.

SDD's defense against this:

1. **`spec_hash` drift detection.** Hash chains across phases. If the spec text changes without `/sdd-respec`, `sdd next` returns `gate-blocked` — does not advance.
2. **Judge re-reads `goal.md` + `intent`.** The judge is asked: "does this code deliver the spec's *intent*?" — not "does it pass the evals?" The judge is the only check that grounds against intent, not against tests.
3. **Hash-validated handoff.** A fresh session reading the handoff dossier sees the locked spec_hash. The next subagent's first read is feature.yaml; any mutation invalidates the hash and the next `sdd next` blocks.

This is layered defense. The factory cannot silently drift because three independent checks all have to fail.

---

## 6. Cost-aware factory loop

The wall-clock cap is the hard limit. But during a run, the dossier surfaces soft cost signals:

```
## POLICY_STATE
- Wall clock: 47min / 240min (OK)
- Tokens (soft, est.): 124,200 / 500,000
- Retries: spec 0, eval-spec 0, execute 1, eval-run 0, verify 0
```

The operator (or a wrapper script) can watch these. A simple wrapper:

```bash
# watch-factory.sh
while true; do
  cat .sdd/handoff/current.md | grep -A1 POLICY_STATE
  sleep 60
done
```

If the soft token budget is approaching its cap and progress is slow, the operator can `touch .sdd/state/AGENT_STOP` to halt.

---

## 7. Multi-objective factories

For a "ship a startup" or "build the whole product" scope, run multiple SDD instances in parallel — one per logical product surface — each with its own `.sdd/` and its own factory loop:

```
project-root/
├── frontend/
│   ├── .sdd/                    # factory loop for the frontend
│   └── (frontend code)
├── backend/
│   ├── .sdd/                    # factory loop for the backend
│   └── (backend code)
└── mobile/
    ├── .sdd/                    # factory loop for mobile
    └── (mobile code)
```

Each loop is independent. Cross-surface evals (e.g. frontend journey + backend contract) live in a shared `.sdd-meta/` directory and run as a regression eval tier.

This is the **fan-out path** to multi-team, multi-machine factories without needing the framework itself to know about parallelism.

---

## 8. The "objective-to-features" gap

The framework's current floor is **a list of features in `manifest.yaml`**. The factory loop pumps each feature through. But "objective in human prose → list of features" is itself a planning step.

Today, `/sdd-objective` captures the goal but doesn't decompose. The user (or a one-off planning subagent) writes the initial feature list.

A future `/sdd-decompose` skill would close this loop: spawn a fresh-context "objective-planner" subagent that reads goal.md and proposes the initial feature list. We do not ship this in v0.1 because:
- The decomposition is the highest-leverage step; getting it wrong is the most expensive failure.
- Most users will want to think about it themselves at first.
- It's easy to add later — drop in a 13th skill.

For now: operator-driven feature seeding, factory-driven feature execution.

---

## 9. Operator workflow for factory mode

The canonical autonomous-with-supervision workflow:

```bash
# 1. Set up the project
cd my-project
claude
> /sdd-objective "Build a SaaS landing page with auth and a billing page"
> # Edit .sdd/manifest.yaml to add 3-5 features to the pending list

# 2. Kick off the factory (in-session or headless)
> /sdd-factory          # or: exit Claude, run sdd-loop.sh

# 3. Walk away. Or watch:
$ watch -n 30 'tail -40 .sdd/handoff/current.md'

# 4. The factory will EITHER:
#    a. Finish all features → exits "done"
#    b. Hit a cap → escalates per policy.yaml
#    c. Hit AGENT_STOP → halts (operator intervention)

# 5. On escalation, the issue/Slack/file tells you what's wrong.
#    Common cases:
#    - Eval-author couldn't bind an assertion → /sdd-respec with clarification
#    - Executor retried 5x on a task → look at evals, may need eval edit + /sdd-execute
#    - Judge keeps NEEDS_WORK → spec may be wrong; /sdd-respec
```

---

## 10. What the factory does NOT do

- **Architectural decisions.** Choosing Next.js vs Remix vs SvelteKit is an operator decision, captured in goal.md or in an early feature spec.
- **Visual design.** UX rubrics check correctness, not creativity. A factory ships *correct* UI; it doesn't ship *beautiful* UI without operator guidance via rubrics.
- **Product strategy.** "Which feature next" is the operator's job (the pending list). The factory pumps the list.
- **Disaster recovery.** If git history gets mangled or the local FS corrupts, the factory halts. Recovery is a human task.
- **Cost negotiation.** The factory respects caps; it doesn't negotiate them.

The factory is **a tireless, disciplined, evidence-driven implementor.** It is not a strategist.

---

## 11. The vision the factory makes plausible

```
Day 1, 09:00: operator captures objective in goal.md
              + seeds 5 features in manifest.yaml
Day 1, 09:05: /sdd-factory starts. Spec author drafts feature 001.
              Eval author binds evals. Plan-builder produces 5 tasks.
Day 1, 09:45: feature 001 first execute task lands, T-002 begins.
...
Day 1, 13:00: feature 003 in eval-run, factory pauses on UX flag
              for operator review. Operator reviews, /sdd-resume.
Day 2, 10:00: feature 004 escalated — eval-author cannot bind A2
              (an LLM-output assertion). Operator clarifies rubric,
              runs /sdd-respec, /sdd-factory continues.
Day 3, 14:00: factory exits "done." All 5 features shipped.
              Operator reviews git log, opens PR, deploys.
```

This is achievable today with the v0.1 framework. The bottleneck is not the framework — it's the quality of the operator's initial decomposition. SDD ships the discipline; the operator ships the intent.

---

## 12. Path to v0.2 (out of scope here, but worth naming)

- **/sdd-decompose** — objective-to-features planner.
- **Parallel feature slices** (Variant C from `02-variants.md`) — multiple features in flight via git worktrees.
- **Cross-surface eval orchestration** — when frontend feature 001 + backend feature 002 must compose, a meta-eval gates their integration.
- **Richer cost tracking** — when Claude Code exposes usage hooks, wire hard token caps.
- **Visual-mode UI authoring** — a frontend-design subagent layered on the SDD UX eval rubric.

These are evolutions, not redesigns. The architecture supports them all.
