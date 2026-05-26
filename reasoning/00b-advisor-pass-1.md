# 00b — Advisor Pass #1: Initial Framing Review

> **Date:** 2026-05-26.
> **Triggered by:** completion of `00-problem-space.md`.
> **Mode:** advisor() with full conversation context.

This document captures the advisor's response verbatim, then my reactions and the action items.

---

## Advisor verdict (verbatim)

> Your framing is solid in the abstract but has specific blind spots that will bite. Strongest issues first.
>
> ### 1. The GSD blind spot is the biggest one
>
> You're working in `/Users/gunawanwilljkt/harness/sdd/` while sitting on top of an extensive **GSD (Get Shit Done) skill suite** that already implements ~80% of what you're describing: `gsd-spec-phase`, `gsd-plan-phase`, `gsd-execute-phase`, `gsd-verify-work`, `gsd-eval-review`, `gsd-ai-integration-phase`, `gsd-pause-work` (handoff!), `gsd-resume-work`, `gsd-autonomous`, `gsd-ingest-docs`, plus an entire `.planning/` convention.
>
> Your problem-space doc never mentions GSD. That's not OK — you'll either reinvent it badly, or build a parallel system the user has to choose between. Before the next move, **ask the user explicitly** which of these is the goal:
>
> - **(A) Replace GSD** with a cleaner spec-driven framework (GSD's gaps motivated this task).
> - **(B) Layer on top of GSD** — add the missing pieces: eval-as-gate, eval-inline authoring, autonomous handoff, mobile, factory orchestration.
> - **(C) Extract the primitives** from GSD into a tighter, brandable "SDD" surface and deprecate the rest.
> - **(D) Build standalone** — the user knows GSD exists and wants a clean-room competitor.
>
> Don't guess. The architecture diverges massively across A/B/C/D. Use `AskUserQuestion` now.
>
> ### 2. Your pipeline order is wrong
>
> Your tasks are: write framing → advisor → research prior art → draft variants. **Research must come before variants.** You'll re-derive Spec Kit / Kiro / Aider's plan-mode / OpenAI Evals / Anthropic's published context-engineering patterns from scratch, and your variants will reflect your priors instead of the actual design space. Move task #3 ahead of task #4.
>
> Specifically, search for: GitHub Spec Kit, Kiro IDE spec mode, BAML/Pydantic-AI eval patterns, Claude Code skills + plugin architecture, Anthropic's published "effective context engineering" guidance, Inspect AI / promptfoo / Braintrust eval tooling.
>
> ### 3. The handoff trigger is fantasy as stated
>
> You wrote: *"after every N tool calls or M minutes, evaluate handoff need... approximated by tool-call count + tokens consumed."*
>
> A Claude Code session **cannot reliably introspect its own context usage** from inside the session. The realistic mechanisms are:
>
> - **Hard task boundaries** — at end of each spec/plan/task, hand off unconditionally. Deterministic, no estimation needed.
> - **Stop-hook driven** — settings.json `Stop` hook triggers a `/handoff` skill before context dies.
> - **External orchestrator** — a parent process (cron, scheduled-tasks, or a thin shell script) spawns fresh sessions per task; the session itself never decides to hand off.
> - **User-driven** — `/handoff` command the user fires when they notice degradation.
>
> Pick one (or layer them) and **commit to it in the design.** "Self-monitor at 60%" reads like a feature but won't ship.
>
> ### 4. Pin the Claude Code surface explicitly
>
> You say "slash commands `/sdd:*`" — but Claude Code's actual extension surface is: **skills** (markdown in `.claude/skills/`), **subagents** (`.claude/agents/`), **plugins** (bundling both), **hooks** (`settings.json`), **MCP servers**, and **the Agent tool** for orchestration. Custom user-namespaced slash commands aren't really a first-class thing the way skills are.
>
> Before writing artifacts: decide which surface SDD rides on. My recommendation — a **Claude Code plugin** containing skills (`/sdd-objective`, `/sdd-spec`, `/sdd-plan`, ...) + subagents (eval-runner, spec-checker, handoff-writer) + a `Stop` hook for autonomous handoff. That maps cleanly to existing primitives.
>
> ### 5. Your "variants" are already pre-decided
>
> Section 5 of `00-problem-space.md` sketches a complete architecture with conviction. When you draft "3 variants" next, they'll be cosmetic variations of this one. To force genuine divergence, define **variant axes** first:
>
> - **State locus**: filesystem (JSON/MD) vs. SQLite vs. git-branch-per-task vs. external service (Linear/Notion)
> - **Orchestration**: single-session step machine vs. multi-agent message bus vs. cron+stateless workers vs. graph executor (LangGraph-style)
> - **Eval timing**: pre-commit gate vs. post-commit verify vs. continuous-judge during generation vs. snapshot+diff
> - **Spec representation**: prose+YAML vs. Gherkin/BDD vs. type-system-as-spec (Effect Schema / Pydantic) vs. example-based (golden I/O pairs)
> - **Handoff granularity**: per-task vs. per-phase vs. per-objective vs. continuous streaming
> - **Mobile strategy**: ignore (web only) vs. wrap Expo/RN tools vs. native (Xcode/Gradle) vs. cross-platform-only (Tauri/Capacitor/Maestro)
>
> Pick 2–3 axes that matter most, generate variants by combining different choices. That gives you real comparison material.
>
> ### 6. SSOT consolidation
>
> You have `manifest.yaml` (global state), `tasks.json` (per-spec tasks), `handoff/current.md` (resumption state), `decisions/` (ADRs), `PLAN.md` (per-spec). That's 5 places state lives. They **will** drift.
>
> Pick ONE source of truth for "what is the current state of this project" — preferably `manifest.yaml` OR `tasks.json`, not both. Other files derive from it (regeneratable) or are append-only history (decisions). State this collapse rule in the framework spec.
>
> ### 7. Be honest about the "software factory"
>
> The north star is fine, but a fully autonomous loop has well-known failure modes (eval-judge collusion with code-gen, drift accumulation, blind retries, unbounded cost). Your design must include:
>
> - **Cost caps** per objective (token budget, wall-clock, retry counts) — hard stop, not soft warning.
> - **Escalation path** when the eval-fail loop hits N attempts — to whom, in what format.
> - **Anti-collusion**: when the same model both generates code AND judges it, false positives are systematic. Either use a different model as judge, or use deterministic evals for gating.
>
> Don't promise full autonomy. Promise **bounded autonomy with safe escalation.**
>
> ### 8. Mobile is currently a wave
>
> You list mobile in scope but section 5's layout has zero mobile-specific structure. Either: (a) name your mobile stack now (Expo + Maestro + EAS is the realistic 2026 choice for autonomous workflows), and design the eval/journey tier around it, or (b) descope mobile to "framework-agnostic, mobile patterns documented but not enforced" and be explicit.
>
> ### 9. Smaller flags
>
> - **Naming**: "SDD" is fine as a working name; final naming can wait. Don't burn cycles here.
> - **Verbose docs**: your `00-problem-space.md` is good — keep that quality. But cap each doc at ~600 lines or the user can't follow along either.
> - **`reasoning/` vs `.sdd/`**: your doc lives in `reasoning/`, your architecture references `.sdd/` — clarify whether these reasoning docs are part of the framework deliverable or scratch work for this design session. (I think: scratch for design; the framework itself ships separate.)
>
> ---
>
> ### Recommended next move
>
> 1. **Ask the user A/B/C/D from §1.** This is the tightest constraint — everything downstream depends on it. Don't proceed without it.
> 2. After answer: **reorder tasks** — research before variants.
> 3. Then **define variant axes** (§5) before drafting variants.
> 4. Pin the **Claude Code surface** (§4) and the **handoff trigger mechanism** (§3) as cross-cutting decisions before variants.

---

## My reaction

The advisor is right on every count. The most consequential miss is the GSD relationship — I literally have `gsd-pause-work`, `gsd-resume-work`, `gsd-autonomous`, `gsd-eval-review`, etc. listed in my available skills and I sailed past them. That's a real blind spot. Variant design without knowing where SDD sits relative to GSD is wasted work.

Secondary big ones:

- **Handoff trigger fantasy** — the "I'll monitor my own context budget" line is the kind of plausible-sounding nonsense an LLM writes when it doesn't know the real answer. The right answer is task-boundary handoffs + Stop-hook fallback + optional user-driven override. No introspection. Commit.
- **Variant axes** — I would have written three cosmetic flavors of the same architecture. The axis-first approach is genuinely better.
- **Anti-collusion in evals** — the same model generating and judging is the single biggest weakness in autonomous AI dev loops today. Must be addressed.

## Action items (committed, in order)

1. **ASK USER A/B/C/D** before doing anything else.
2. Reorder tasks: research (task #3) before variants (task #4). Done after user answers.
3. Define variant axes before drafting variants — added as new task.
4. Commit cross-cutting decisions before variants: Claude Code surface, handoff trigger.
5. Collapse SSOT — single state file principle.
6. Add cost caps + anti-collusion + escalation as first-class to factory mode.
7. Pick mobile stack (likely Expo + Maestro + EAS) or descope.

Now: ask the user.
