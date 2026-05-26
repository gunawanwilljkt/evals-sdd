# 02 — Three Architectural Variants

> **Date:** 2026-05-26.
> **Axes:** Eval-spec binding × Subagent topology × Handoff granularity. (See `02a-variant-axes.md`.)
> **Goal:** Three genuinely divergent designs, scored on the same criteria, so advisor pass #2 can pick.

---

## Common ground (shared across all 3 variants)

These are locked decisions (`00c-locked-decisions.md`); variants do not deviate:

- Distribution: Claude Code plugin (skills + subagents + hooks).
- Mobile: stack-agnostic; journey-eval contract is a runner-agnostic interface.
- Handoff drivers: task-boundary + Stop-hook + external orchestrator + user-driven (all four).
- State on disk only; manifest.yaml is the global SSOT.
- Default-FAIL contract for eval verdicts (inherited from Anthropic).
- Fresh-context evaluator subagent for anti-collusion.
- Cost caps + escalation in factory mode.

Each variant differs on **how** these are realized.

---

# Variant A — **"Monolith"**

> One builder agent does everything in sequence inside a single SDD-aware session, with a fresh-context evaluator as the only other agent. Closest to Anthropic's published pattern, lightly extended.

## A.1 Eval-spec binding (Axis A choice: co-located YAML)

Spec and eval live in a **single YAML file** per feature. Spec assertions and evaluators are co-located in the same document so they cannot drift.

`.sdd/features/001-new-chat-button/feature.yaml`:
```yaml
id: 001-new-chat-button
title: New chat button creates a fresh conversation
status: in_progress
spec_hash: sha256:abc123...   # hash of intent + assertions; changes ⇒ /sdd-respec required

intent: |
  Users need a one-click way to start a fresh conversation without losing
  the current one. The button must be discoverable from any screen.

non_goals:
  - This does NOT delete the current conversation.
  - This does NOT prompt for confirmation.

assertions:
  - id: A1
    statement: A "New chat" button is visible in the global nav.
    evals:
      - { type: journey, runner: playwright, file: evals/A1.journey.spec.ts }
      - { type: ux,      runner: judge,     rubric: evals/A1.ux.md }
  - id: A2
    statement: Clicking the button creates a new conversation and routes to it.
    evals:
      - { type: contract, runner: vitest, file: evals/A2.contract.test.ts }
      - { type: journey,  runner: playwright, file: evals/A2.journey.spec.ts }
  - id: A3
    statement: The previous conversation is preserved and reachable from history.
    evals:
      - { type: regression, runner: vitest, file: evals/A3.regression.test.ts }

verdict_file: .sdd/runs/001/latest.json
```

The `evals/` subdirectory contains the actual runner files. The framework's `sdd-eval-runner` subagent reads the YAML, dispatches each eval to its runner, and writes verdicts to `latest.json`.

**Drift detection:** `spec_hash` is hashed over the intent + non_goals + assertions on every spec write. If a builder modifies the spec mid-flight, the hash changes; a PreToolUse hook refuses any code-touching tool call unless the user explicitly ran `/sdd-respec`.

## A.2 Subagent topology (Axis B choice: single builder + evaluator)

Two agents only:

- **Builder** — main session. Does spec authoring, plan derivation, code editing. Reads `feature.yaml`, edits files, runs evals via Bash.
- **Evaluator** — fresh-context subagent invoked between phases via Agent tool. No Write/Edit tools. Reads `feature.yaml`, the latest diff, and eval verdict files. Returns `PASS | NEEDS_WORK | BLOCKED` + findings.

The same builder writes the spec, the plan, AND the code. This is the variant's biggest risk — drift between phases is internal to the builder's context.

## A.3 Handoff granularity (Axis D choice: per-feature)

Handoff fires when:
- Feature reaches `status: done` (eval suite green).
- Stop hook fires unexpectedly mid-feature (rare).
- User runs `/sdd-handoff`.

Within a feature, the builder works in a single session. If context budget is exceeded mid-feature, the Stop hook materializes whatever state exists; resumption is "best-effort continue."

**Files written at handoff:**
- `.sdd/handoff/current.md` — dossier (next-action, open questions, last-verdict).
- `.sdd/manifest.yaml` — feature statuses.
- `feature.yaml` per active feature.
- Git commit with `[SDD-handoff]` prefix.

## A.4 End-to-end walkthrough

```
0. /sdd-objective "Add new-chat button"
   → creates .sdd/, writes goal.md, manifest.yaml.

1. /sdd-spec
   → builder drafts feature.yaml with intent + assertions + eval bindings (slots empty for eval files).
   → evaluator subagent reviews: "are assertions testable? are non_goals explicit?"
   → on PASS, framework writes the evals/ skeleton files.

2. /sdd-plan
   → builder derives tasks list (live in feature.yaml under tasks: [...]).
   → evaluator subagent: "does the plan cover every assertion?"

3. /sdd-execute
   → builder works one task at a time, runs evals via Bash after each.
   → eval-runner subagent dispatches to runners, writes latest.json.
   → on every passing task, commit.

4. /sdd-eval (full)
   → runs every eval in feature.yaml.
   → emits final verdict.

5. /sdd-verify
   → evaluator subagent in fresh context reviews final diff + verdict. PASS ⇒ feature done.

6. /sdd-handoff
   → freezes state, ready for next session or human review.
```

## A.5 Failure modes

- **Builder drifts spec while coding** ⇒ spec_hash changes ⇒ PreToolUse hook blocks. Builder must `/sdd-respec` (which captures rationale and updates verdict expectations) or revert.
- **Builder lies about eval pass** ⇒ blocked by Default-FAIL contract; verdict file write requires evidence-Read hook.
- **Context dies mid-execute** ⇒ Stop hook commits + writes handoff. Fresh session reads handoff, re-runs init script, continues. Risk: builder's mental model of partial work is gone; fresh session may redo or undo small things.
- **Eval-runner subagent flake** ⇒ retry with explicit cap; on retry exhaust, mark task `BLOCKED`, escalate.

## A.6 Cost estimate (one mid-size feature, e.g. add-new-chat-button)

- ~15k tokens for spec authoring + evaluator review.
- ~30k for plan + evaluator review.
- ~80–150k for execute (single builder context).
- ~10k for final verify.
- **Total: ~130–200k tokens, mostly in one session.**

Risk: a complex feature can blow past 200k easily, hitting context rot mid-execute.

## A.7 Eval-as-gate enforcement

- `verify-gate.sh` Pre*Tool*Use hook: any tool call that advances `status` field in manifest.yaml requires the corresponding `latest.json` verdict file to show all assertions PASS.
- `track-read.sh` Pre*Tool*Use hook: writes to verdict files require prior Read of evidence file in that run's `evidence/` dir.

## A.8 Mobile/full-stack neutrality

Eval `runner:` field is open string. Anything that produces a verdict JSON works. Mobile journey-eval just sets `runner: maestro` and points at a Maestro flow YAML.

---

# Variant B — **"Pipeline"**

> A linear chain of specialized fresh-context subagents, one per phase. Each phase starts in a clean window, reads on-disk state, writes back, exits. The main session is the orchestrator only.

## B.1 Eval-spec binding (Axis A choice: prose + JSON contract, hash-linked)

Spec and evals are **separate artifacts, linked by hash and reference**.

`.sdd/features/001-new-chat-button/SPEC.md` — human-readable intent prose with explicit assertion IDs:
```markdown
# 001 — New chat button creates a fresh conversation
spec-version: 1.0
spec-hash: sha256:abc123...

## Intent
Users need a one-click way to start a fresh conversation...

## Non-goals
- Does NOT delete current conversation.
- Does NOT prompt for confirmation.

## Assertions
- **A1**: A "New chat" button is visible in the global nav.
- **A2**: Clicking the button creates a new conversation and routes to it.
- **A3**: The previous conversation is preserved.
```

`.sdd/features/001-new-chat-button/EVALS.json` — machine-readable eval contract:
```json
{
  "spec_hash": "sha256:abc123...",
  "assertions": {
    "A1": {
      "evals": [
        { "tier": "journey", "runner": "playwright", "file": "evals/A1.journey.spec.ts", "weight": 1.0 },
        { "tier": "ux",      "runner": "judge",     "rubric": "evals/A1.ux.md",         "weight": 0.5 }
      ],
      "gate": "all_required_pass"
    },
    "A2": { ... },
    "A3": { ... }
  },
  "global_gate": "every_assertion_passes",
  "verdict": null
}
```

When SPEC.md changes, its hash changes; EVALS.json's spec_hash must be updated by a deliberate `/sdd-respec` invocation (which re-prompts the eval-author subagent). Hash mismatch blocks all downstream phases.

## B.2 Subagent topology (Axis B choice: specialized fresh-context cohort)

Six specialized subagents, all spawned with the Agent tool, each with a fresh context:

| Subagent | Role | Tools |
|---|---|---|
| `sdd-spec-author` | Reads goal.md + objective; produces SPEC.md drafts with `[NEEDS CLARIFICATION]` markers | Read, Write (SPEC.md only), Grep, Glob, AskUserQuestion |
| `sdd-eval-author` | Reads SPEC.md; produces EVALS.json + skeleton runner files in evals/ | Read, Write (EVALS.json + evals/*), Grep, Glob, WebSearch |
| `sdd-plan-builder` | Reads SPEC.md + EVALS.json; produces PLAN.md + tasks.json | Read, Write (PLAN.md, tasks.json), Grep, Glob |
| `sdd-executor` | Reads next pending task; edits code; runs unit/contract evals | Read, Write, Edit, Bash (test runners), Grep, Glob |
| `sdd-eval-runner` | Reads EVALS.json; dispatches all evals; writes latest.json | Read, Bash, Write (latest.json + evidence/) |
| `sdd-judge` | Fresh context; reads SPEC.md + diff + latest.json + screenshots; returns PASS/NEEDS_WORK + findings | Read only |

The main Claude Code session is the **orchestrator**: it reads state, picks the next subagent, spawns it via Agent, processes the result. It does no edits itself.

## B.3 Handoff granularity (Axis D choice: per-phase)

Handoff fires after **every phase**:
- After spec-author → handoff.
- After eval-author → handoff.
- After plan-builder → handoff.
- After every executor task → handoff.
- After eval-runner → handoff.
- After judge verdict → handoff.

Each handoff is cheap: the orchestrator's context stays small (it never sees raw subagent work, only summaries), so handoffs are mostly state-file refreshes.

The session can run many phases before needing a fresh Claude Code session, because the orchestrator's context grows slowly.

## B.4 End-to-end walkthrough

```
0. /sdd-objective "Add new-chat button"
   → orchestrator writes .sdd/goal.md, manifest.yaml.

1. /sdd-spec → orchestrator spawns sdd-spec-author
   → sdd-spec-author drafts SPEC.md, may use AskUserQuestion for [NEEDS CLARIFICATION] markers.
   → returns "SPEC.md ready, hash=abc123, 0 open clarifications"
   → orchestrator writes manifest update, fires handoff hook.

2. (auto-chain) /sdd-eval-spec → orchestrator spawns sdd-eval-author
   → reads SPEC.md, writes EVALS.json + skeleton runner files.
   → returns "EVALS.json ready, 8 evals authored across 3 assertions"
   → handoff.

3. /sdd-plan → orchestrator spawns sdd-plan-builder
   → reads SPEC.md + EVALS.json, writes PLAN.md + tasks.json.
   → returns "5 tasks, 2 parallel"
   → handoff.

4. /sdd-execute (loop until all tasks done) → orchestrator spawns sdd-executor per task
   → each task: executor edits code, runs local unit/contract evals, commits, returns.
   → handoff after each task.

5. /sdd-eval → orchestrator spawns sdd-eval-runner
   → runs ALL evals, writes latest.json.
   → handoff.

6. /sdd-verify → orchestrator spawns sdd-judge
   → judge in fresh context reviews diff + verdicts + spec.
   → on PASS, manifest updated to done.
   → on NEEDS_WORK, findings written; loop back to executor.
   → handoff.
```

## B.5 Failure modes

- **Subagent return drift** — subagent claims completion but state isn't actually written. Mitigation: orchestrator validates state files exist + parse correctly before advancing manifest.
- **Hash mismatch between SPEC.md and EVALS.json** — blocks /sdd-plan and beyond. Recovery: explicit /sdd-respec re-runs sdd-eval-author with the new spec.
- **Judge collusion is structurally impossible** — judge has read-only access, fresh context, different prompt than executor. Strongest anti-collusion of all variants.
- **Cascade failure** — if spec-author drafts a vague spec, eval-author writes weak evals, plan-builder builds a weak plan. Mitigation: each phase has its own evaluator gate (e.g. spec-quality eval before advance).
- **Orchestrator context still grows** — even with subagents, the orchestrator sees every summary. After ~30 phases, may need a fresh session. Mitigation: orchestrator handoff dossier is itself compact (just manifest + next-action).

## B.6 Cost estimate (one mid-size feature)

- Each subagent invocation: 5–40k input (state files) + 10–30k output. Plus orchestrator overhead: 2–5k per phase.
- Spec phase: ~25k.
- Eval-spec phase: ~30k.
- Plan phase: ~20k.
- Execute (5 tasks): ~5 × 60k = 300k.
- Eval-run phase: ~40k.
- Verify phase: ~25k.
- **Total: ~440k tokens across many fresh sessions.**

Higher total tokens than Variant A, but **distributed across many fresh sessions** — no single session is at risk of context rot.

## B.7 Eval-as-gate enforcement

Same Default-FAIL contract + evidence-Read hooks as Variant A. Additionally:

- **Phase-gate hooks**: PreToolUse hook intercepts `manifest.yaml` status transitions; the new status is only allowed if the corresponding gate file (e.g. `gates/spec.passed`, `gates/eval-spec.passed`) exists, which is only written by the appropriate evaluator subagent after PASS verdict.

## B.8 Mobile/full-stack neutrality

EVALS.json's `runner:` field is open, same as Variant A. Subagent-per-phase makes adapting to platform specifics easier: a future `sdd-eval-runner-mobile` can be a drop-in replacement that knows about Maestro/Detox.

---

# Variant C — **"Swarm"**

> Multiple builder/judge pairs work on parallel feature slices in git worktrees. A thin orchestrator merges. Spec-as-types where possible; example-driven where types don't apply.

## C.1 Eval-spec binding (Axis A choice: type-system-as-spec + example tables)

Specs are expressed in two complementary forms:

**Form 1 — Schema-bound types** for everything that fits a type system. Example: API contracts, data shapes, prop interfaces.
```typescript
// .sdd/features/001-new-chat-button/spec.types.ts
import { z } from "zod";

export const NewChatButtonProps = z.object({
  onClick: z.function().args(z.void()).returns(z.promise(z.string())),  // returns new convo ID
  visible: z.boolean(),
});

export const CreateConversationResponse = z.object({
  conversation_id: z.string().uuid(),
  created_at: z.string().datetime(),
  previous_conversation_preserved: z.literal(true),
});
```
A Zod parse failure on any code path that crosses these boundaries IS an eval failure. Contract evals are derived automatically.

**Form 2 — Example tables** (golden I/O pairs) for behaviors not type-encodable.
```yaml
# .sdd/features/001-new-chat-button/examples.yaml
- id: A1
  description: New chat button visible on dashboard
  precondition: user is logged in, on /dashboard
  action: { tool: playwright, script: "page.locator('[data-testid=new-chat-btn]').isVisible()" }
  expected: true
  tier: journey

- id: A2.1
  description: Click creates new conversation
  precondition: user is on /dashboard, current convo_id=X
  action: { tool: playwright, script: "page.click('[data-testid=new-chat-btn]'); await page.waitForURL(/chat/.*/); return page.url();" }
  expected_matches: /\/chat\/[a-f0-9-]{36}/
  tier: journey

- id: A2.2
  description: New conversation is not the previous one
  derived_from: A2.1
  assertion: new_url_path != `/chat/X`
  tier: contract
```

Specs are intent-prose + types + examples, all hashed together.

## C.2 Subagent topology (Axis B choice: parallel swarm with merge orchestrator)

For a feature broken into N independent slices:

- **Spec-author** (single subagent) — drafts spec.md + types + examples.
- **Slice planner** (single subagent) — splits feature into N slices, each with its own SLICE-spec hash. Writes a slice manifest.
- **Per-slice swarm** (N pairs): each slice gets a **builder** (Write/Edit/Bash in its worktree) + **judge** (read-only, fresh context). Run in parallel.
- **Integrator** (single subagent) — merges slice worktrees onto main, runs cross-slice integration evals.
- **Final judge** (single subagent) — reviews integrated result against the original feature spec.

Each slice's builder works in a **git worktree** (`.sdd/worktrees/slice-A`, `slice-B`, ...) so they don't step on each other. The orchestrator spawns each builder+judge pair with `isolation: "worktree"` and waits for both completions.

## C.3 Handoff granularity (Axis D choice: per-slice)

Each slice is a "feature" in the lifecycle sense — its own spec hash, its own evals, its own handoff dossier. Handoff fires:
- After spec + slice plan.
- After each slice completes its build+judge cycle.
- After integration eval.
- After final judge.

The orchestrator itself only ever sees summaries; it can run for many slices before needing its own handoff.

## C.4 End-to-end walkthrough

```
0. /sdd-objective "Add new-chat button" → goal.md, manifest.yaml.

1. /sdd-spec → spec-author → spec.md + spec.types.ts + examples.yaml.

2. /sdd-slice → slice-planner reads spec, produces:
   .sdd/features/001/slices.yaml
   - slice-A: UI component (NewChatButton)
   - slice-B: Backend endpoint (POST /conversations)
   - slice-C: Route + state management (history preservation)

3. /sdd-execute → orchestrator spawns slice-A, slice-B, slice-C in parallel.
   Each in its own worktree, each has builder + judge pair.
   Each writes per-slice latest.json verdict.

4. /sdd-integrate → integrator merges worktrees, resolves conflicts,
   runs cross-slice integration evals (journey evals that touch all 3 slices).

5. /sdd-verify → final-judge reviews integrated result vs. original spec.
```

## C.5 Failure modes

- **Slice planner over-shards or under-shards** — produces too many tiny slices or one mega-slice. Mitigation: planner's output gated by a "slice-quality" eval that checks max-N slices, min coverage per slice.
- **Slices have hidden dependencies** — slice-B's endpoint format changes, slice-A's hardcoded fetch breaks. Mitigation: integration eval phase catches it. Cost: one round of rework. Severe in worst case.
- **Merge conflicts** — multiple slices touch the same file. Mitigation: slice planner's output declares "owned files" per slice; if collisions, planner must re-shard.
- **Parallel builders each run their own evals; eval load is N×** — cost spikes during execute phase. Mitigation: cost cap in factory mode short-circuits if combined slice-build cost exceeds budget.
- **Judge collusion still possible per slice** — but each judge sees only its slice's spec, not the global state, so collusion is contained.

## C.6 Cost estimate (one mid-size feature, 3 slices)

- Spec authoring: ~30k.
- Slice plan: ~15k.
- Per slice (×3): builder ~80k + judge ~25k = 105k each = ~315k.
- Integration: ~50k.
- Final judge: ~25k.
- **Total: ~440k, with N-fold parallelism cutting wall-clock.**

Wall-clock advantage: builder phase finishes in `max(slice times)` rather than `sum(slice times)`. For a 3-slice feature, ~3× faster wall-clock than Variant B.

## C.7 Eval-as-gate enforcement

- Per-slice latest.json must show PASS before that slice is mergeable.
- Integrator refuses to merge if any slice's verdict is missing or fail.
- Final judge must PASS before manifest marks feature done.
- Hash chain: spec_hash → slice_hashes → integrated_hash. Any mismatch blocks.

## C.8 Mobile/full-stack neutrality

Excellent fit — slices naturally split by stack (backend slice, web slice, mobile slice). Each slice can use its own runner ecosystem. Cross-slice journey eval becomes the integration contract.

---

# Comparison table (advisor pass #2 starting point)

| Criterion (weight) | A — Monolith | B — Pipeline | C — Swarm |
|---|:-:|:-:|:-:|
| Context-rot resilience (×5) | 2 (one big session) | 5 (every phase fresh) | 5 (every slice fresh) |
| Anti-collusion (×5) | 3 (builder writes spec & code) | 5 (every phase a different agent) | 4 (per-slice judge, contained) |
| Eval coverage breadth (×4) | 4 (co-located, easy to add tiers) | 5 (dedicated eval-author phase) | 4 (types + examples hybrid) |
| Authoring friction (×3) | 4 (one file per feature) | 3 (multiple artifacts, more ceremony) | 2 (types + examples + worktrees, steepest) |
| Recovery story (×4) | 3 (mid-feature recovery is best-effort) | 5 (every phase is a recovery point) | 4 (per-slice recovery good; cross-slice harder) |
| Factory-mode feasibility (×5) | 3 (single agent, must self-orchestrate) | 5 (orchestrator pattern matches factory perfectly) | 4 (parallelism is great, integration is the bottleneck) |
| Implementation effort (×3) | 5 (smallest, closest to Anthropic ref) | 3 (most subagents to write) | 2 (worktrees + planner + integrator) |
| Mobile/full-stack neutrality (×3) | 4 (open `runner:` field) | 4 (subagent-per-phase scales) | 5 (slice = natural stack boundary) |
| **Weighted total** | **2×5+3×5+4×4+4×3+3×4+3×5+5×3+4×3 = 10+15+16+12+12+15+15+12 = 107** | **5×5+5×5+5×4+3×3+5×4+5×5+3×3+4×3 = 25+25+20+9+20+25+9+12 = 145** | **5×5+4×5+4×4+2×3+4×4+4×5+2×3+5×3 = 25+20+16+6+16+20+6+15 = 124** |

**Initial verdict (mine, before advisor):** Variant B (Pipeline) scores highest at 145. Variant C is interesting for the future when parallelism actually matters, but the integration complexity and worktree ceremony is too much for v0.1. Variant A is the minimum viable but is weakest exactly where the user said it must be strong (context-rot resilience, eval-as-first-class).

**My prior, but the advisor may push back.** Going to ask the advisor next.

---

## Open questions for advisor pass #2

1. Is the scoring fair, or am I biasing toward complexity?
2. Variant B introduces orchestrator overhead — does the orchestrator itself become the context-rot bottleneck after many features?
3. Is there a "Variant D" that combines B's per-phase fresh agents with A's lighter ceremony — e.g., specialized agents but co-located YAML?
4. Variant C's worktree approach — is parallelism worth the complexity at v0.1, or is it the right v0.2 evolution path from B?
5. Are any of the failure modes I listed actually showstoppers I'm underweighting?
6. Hash-based drift detection across all variants — does it actually work in practice, or will hashes thrash on benign whitespace/formatting changes?
