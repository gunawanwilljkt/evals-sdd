# 00c — Locked Decisions (Post-Advisor #1)

> **Date:** 2026-05-26.
> **Status:** Locked. Subsequent work must conform.

These are user-confirmed constraints. Any variant or design that violates them is invalid by construction.

---

## D-001: SDD is a standalone clean-room framework

- **Decision:** Build SDD as if GSD does not exist. No reuse, no compatibility shim.
- **Implication:** SDD has freedom to design its own state model, lifecycle, vocabulary. We will not borrow naming or layout from `.planning/`. The user may run SDD and GSD side-by-side; coexistence is their problem, not ours.
- **Tradeoff accepted:** some primitives will be re-invented. The win is a cleaner, eval-first architecture unburdened by `.planning/` baggage.

## D-002: Mobile is stack-agnostic in v1

- **Decision:** SDD does not prescribe a mobile stack. It defines abstract eval tiers (unit, contract, journey, UX, regression) and ships **patterns** for how to wire each tier against whatever mobile runner the user has (Maestro, Detox, XCTest, Espresso, Playwright-mobile, etc.).
- **Implication:** the journey-eval contract is a **runner-agnostic interface**: it takes a flow spec, returns `{verdict, artifacts}`. Mobile runners are adapters.
- **Out of scope for v1:** any prescribed mobile toolchain. Patterns documented; not enforced.

## D-003: Claude Code plugin is the distribution surface

- **Decision:** SDD ships as a Claude Code plugin (`sdd-plugin/`) containing:
  - **Skills** (`.claude/skills/sdd-*.md`) for user-facing commands: `/sdd-objective`, `/sdd-spec`, `/sdd-plan`, `/sdd-execute`, `/sdd-eval`, `/sdd-handoff`, `/sdd-resume`, `/sdd-factory`, `/sdd-status`.
  - **Subagents** (`.claude/agents/sdd-*.md`) for delegated work: `sdd-spec-author`, `sdd-eval-author`, `sdd-eval-runner`, `sdd-plan-builder`, `sdd-executor`, `sdd-handoff-writer`, `sdd-judge`.
  - **Hooks** (`settings.json` snippet): a `Stop` hook that triggers `/sdd-handoff` when SDD state is "in-progress."
- **Implication:** all framework primitives compose via the Agent tool. No external runtime.

## D-004: Handoff is layered (4 triggers active simultaneously)

- **Decision:** Autonomous handoff uses **all four** mechanisms in a defense-in-depth stack:
  1. **Task-boundary handoff** (always) — end of every spec/plan/task → freeze state, exit.
  2. **Stop-hook fallback** — if the model stops for any other reason and SDD is mid-flight, the Stop hook fires `/sdd-handoff` to materialize state.
  3. **External orchestrator** — optional `sdd-loop` script that spawns fresh `claude` sessions per task. For factory mode.
  4. **User-driven** — `/sdd-handoff` slash command available any time.
- **Implication:** SDD never relies on intra-session context introspection. State always exists on disk after every commit point. A fresh session reading `.sdd/handoff/current.md` can always resume.
- **Invariant (load-bearing):** *After every assistant turn that mutates SDD state, the on-disk state is consistent and a fresh session could resume from it.* This is checked by the Stop hook.

---

## Derived constraints (corollaries)

- **C-001:** No SSOT may live only in memory. All progress state is on disk.
- **C-002:** Every framework command that mutates state ends with a write to `.sdd/state/manifest.yaml` and a corresponding handoff dossier refresh.
- **C-003:** Every subagent runs in its own context window. Handoff to subagents must include compact dossiers, not raw conversation.
- **C-004:** Eval results are durable: every eval run writes a verdict file under `.sdd/runs/`. The framework reads verdicts from disk, not from chat memory.
- **C-005:** Plugin must be installable cold: a user with a fresh Claude Code install, given only the plugin and a CLAUDE.md hint, can run `/sdd-objective "..."` and produce a working flow.

---

These four decisions collapse the design space dramatically. Variants now diverge only on **internals** (state schema, orchestration style, eval execution model), not on **scope** or **surface**. That's the right place to spend variant-thinking budget.
