# 01 — Prior Art Survey

> **Date:** 2026-05-26.
> **Triggered by:** advisor pass #1 directive to research before drafting variants.
> **Purpose:** Map the existing landscape so SDD's variants are real, not imagined.

This is dense but worth it. I want every later design choice to be a conscious response to what already exists.

---

## 1. The big four references

### 1.1 GitHub Spec Kit ([github/spec-kit](https://github.com/github/spec-kit))

The canonical 2026 "SDD with AI" framework. CLI + templates + slash commands. Works with Claude Code, Copilot, Gemini, Cursor, ~30 agents.

**Pipeline:** `/speckit.specify` → `/speckit.plan` → `/speckit.tasks` → implement.

**Artifacts per feature** (in `specs/[NNN-branch-name]/`):
- `spec.md` — user stories, acceptance criteria, `[NEEDS CLARIFICATION]` markers, non-functional requirements.
- `plan.md` — implementation strategy.
- `research.md` — library/tech research.
- `data-model.md` — schemas, entities.
- `contracts/` — API specs.
- `quickstart.md` — validation scenarios.
- `tasks.md` — executable task list, `[P]` markers for parallel.

**Constitutional gates** (memory/constitution.md, 9 articles, applied at plan time):
- Library-First, CLI Interface, **Test-First (non-negotiable)**, Simplicity (≤3 projects), Anti-Abstraction (no wrapping), **Integration Testing (real services, contract tests)**.

**Strengths:**
- Clear phase separation, clear artifacts.
- Constitutional gates force checkpoint thinking.
- Wide agent compatibility.
- `[NEEDS CLARIFICATION]` markers are great UX — explicit ambiguity.

**Gaps SDD must fill:**
- **No autonomous handoff.** Sessions are stateful in the agent; if the window dies mid-feature, recovery is manual.
- **No eval contract.** Tests are mandated but eval-as-gate is informal — no machine-readable verdict file.
- **No journey/UX eval tier.** Test-First means unit + integration; no LLM-judge over screenshots, no Maestro/Playwright contracts.
- **No factory loop.** It's a per-feature toolkit, not an objective→ship orchestrator.

### 1.2 Anthropic's own pattern ([cwc-long-running-agents](https://github.com/anthropics/cwc-long-running-agents) + ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents))

This is the most important reference. Anthropic published their internal pattern. SDD must adopt or consciously deviate from each primitive.

**Primitives** (verbatim from the repo):

1. **Default-FAIL contract** — `test-results.json` has every feature `passes: false` at start. A `PreToolUse` hook (`hooks/track-read.sh` + `hooks/verify-gate.sh`) prevents writing `passes: true` unless the agent first opened **evidence** via the Read tool (screenshots, logs, test outputs). Structural, not stylistic — the hook blocks writes.

   ```json
   { "feature-1": { "passes": false }, "feature-2": { "passes": false } }
   ```

   Rule (verbatim): *"It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality."*

2. **Fresh-Context Evaluator subagent** (`agents/evaluator.md`) — separate subagent with **no Write/Edit tools**. Reviews diffs + screenshots in a context that never saw the build. Returns `PASS | NEEDS_WORK`. Builder cannot grade itself.

   On `NEEDS_WORK`, findings become the next builder's starting prompt → build→eval→rebuild loop.

3. **PROGRESS.md** — agent-maintained, re-read at session start. Format:
   ```markdown
   # Session Progress
   ## Current Feature
   ## Completed Features
   ## Next Steps
   ```

4. **CLAUDE.md** — system prompt for the builder, instructs scope/structure/handoff discipline.

5. **`hooks/commit-on-stop.sh`** — Stop hook; commits uncommitted work at session end. Safety net.

6. **`hooks/kill-switch.sh`** — halts every tool call while file `AGENT_STOP` exists. Operator emergency brake.

7. **`hooks/steer.sh`** — reads `STEER.md` once and clears it. Operator can redirect mid-run without restart.

8. **Init script** — runs dev server + e2e smoke before each session starts work; catches drift.

9. **`/goal` orchestration** — Claude Code's built-in `/goal` command loops until a condition is met (`every feature in PROGRESS.md is implemented, committed, and tests pass`). Headless loop alternative:
   ```bash
   while grep -q '"passes": false' test-results.json; do
     claude -p "Read PROGRESS.md and build the next unfinished feature per CLAUDE.md."
     VERDICT=$(claude --agent evaluator -p "Review the most recent commit against its spec.")
     [ "$(echo "$VERDICT" | head -1)" = "PASS" ] || echo "$VERDICT" > NEXT_FINDINGS.md
   done
   ```

**Exit conditions:** contract has nothing failing | cycle made no changes | budget hit | `AGENT_STOP` file.

**Open question Anthropic raises:** *"Still unclear whether a single, general-purpose coding agent performs best across contexts, or if better performance can be achieved through a multi-agent architecture."* They speculate specialized agents (testing, QA, cleanup) might help.

**Anti-patterns Anthropic explicitly warns about:**
| Problem | Cause | Solution |
|--|--|--|
| One-shotting | Overly ambitious prompts | Feature list + incremental |
| Premature completion | No spec | Structured ~200-feature JSON |
| Undocumented bugs after handoff | Missing context recovery | PROGRESS + git + startup tests |
| Features marked done untested | Insufficient verification | Browser automation + e2e |
| Lost time on state | No structured init | Read progress/git/feature list first |

**Strengths:**
- **Structural enforcement via hooks** — agents can't lie about tests passing because the hook prevents the write.
- **Anti-collusion** — fresh-context evaluator with no Write tools.
- **Compactable** — PROGRESS.md is small enough to re-read every session.

**Gaps SDD must fill:**
- It's a **harness for one feature at a time** — no spec authoring phase, no plan phase, no objective→spec descent.
- Mobile is not addressed; eval tooling is Puppeteer-MCP web-only.
- Contract is binary `passes`; no tiered eval verdicts.
- No "what if the spec itself is wrong" loop — drift between intent and feature_list.json isn't detected.

### 1.3 AWS Kiro IDE ([kiro.dev](https://kiro.dev/), [intro post](https://kiro.dev/blog/introducing-kiro-autonomous-agent/))

Agentic IDE; spec-driven; **Autopilot** vs **Supervised** modes.

**Key idea:** specs are the **unit of work**. A spec drives requirements → design tasks → code. Frontier agents coordinate sub-agents: research/planning, coding, verification. Asynchronous — agent takes the time it needs.

**Strengths:**
- Sub-agent specialization is explicit (research, coding, verification).
- Spec is the unit, not the task — coarser unit aligns with eval-as-gate.
- Autopilot/Supervised toggle = bounded autonomy.

**Gaps:**
- Proprietary AWS IDE; not a portable framework.
- No published eval contract format.
- Multi-agent message-bus design is implementation-internal.

### 1.4 Claude Code extension surface (Skills + Subagents + Hooks + Plugins + MCP)

From [Anthropic docs](https://code.claude.com/docs/en/skills) and 2026 community write-ups:

- **Skill** — `.claude/skills/<name>/SKILL.md`. Runs in current context window. No isolation. Invoke with `/skill-name` or auto when the model judges it relevant.
- **Subagent** — `.claude/agents/<name>.md`. **Isolated context window.** Spawned via the Agent tool. Clean input, clean output. Cannot pollute main context.
- **Hook** — `settings.json` `hooks.*` config. Fires at 25 lifecycle points (PreToolUse, PostToolUse, Stop, UserPromptSubmit, etc.). **Deterministic** — runs shell, can block or modify.
- **Plugin** — bundles skills + hooks + subagents + tools. One-click install for teams.
- **MCP server** — separate process providing tools via JSON-RPC.

**2026 best practice:** start with skills; add hooks for deterministic enforcement; use subagents when context isolation matters.

---

## 2. Eval framework landscape (2026)

From [Braintrust's own 2026 comparison](https://www.braintrust.dev/articles/best-promptfoo-alternatives-2026) (acknowledging vendor bias):

**Commercial:** LangSmith ($39/seat), Braintrust ($249/mo), Promptfoo (acquired by OpenAI Mar 2026, $86M).

**Open source:** Inspect AI (UK AISI, pytest-native, public sector), DeepEval, OpenAI Evals (registry-style), RAGAS (RAG-specific).

**Two-tool pattern emerging:** lightweight CI/CD gate (DeepEval / RAGAS / Promptfoo) + observability + human annotation platform (Braintrust / LangSmith / Arize).

**Implication for SDD:** the framework should not bind to a specific eval lib. The **eval contract** is the abstraction (verdict format, evidence pointers, reproduction recipe). Concrete runners (Vitest, Pytest, Playwright, Maestro, Inspect AI, Promptfoo, ad-hoc LLM-judge) are **pluggable adapters**.

---

## 3. Context engineering ([Anthropic blog](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents))

The core problem Anthropic names: **context rot** — recall degrades as tokens grow. Their three levers:

1. **Compaction** — summarize when nearing limit, restart with summary.
2. **Structured note-taking** — write durable notes to disk during the session (PROGRESS.md style).
3. **Multi-agent architectures** — delegate noisy work to subagents; main context stays small.

SDD must use all three:
- Compaction → automatic via the harness; agent never tries to summarize its own conversation (unreliable). Instead, structured artifacts on disk *are* the compacted form.
- Structured notes → `PROGRESS.md`, `tasks.json`, `decisions.md`, the eval verdict file. All on disk, all small.
- Multi-agent → subagents for spec-authoring, eval-running, judging, planning, executing.

---

## 4. What's missing from every reference

Even with all the above combined, no published framework gives us:

1. **A spec-to-eval binding mechanism** — most frameworks treat spec and tests as parallel artifacts; SDD needs each spec assertion to point at one or more evaluators, so the eval suite is **derived from** the spec, not authored independently.

2. **Tiered eval verdicts with gating semantics** — Anthropic's pattern is binary `passes`; production-grade SDD needs `pass | fail | flag` plus tier (unit | contract | journey | UX | semantic | regression), with explicit gate rules (e.g. "advance from spec→plan iff all spec-level evals pass").

3. **Mobile-friendly journey evals** — every reference is web-first. SDD's runner-agnostic contract must work for Maestro/Detox/XCTest as cleanly as Playwright.

4. **Factory-mode orchestration with cost caps and escalation** — Anthropic's headless loop has no token budget, no retry cap, no human escalation path. Production autonomous loops need all three.

5. **Anti-spec-drift loop** — if the model "improves" the spec mid-build, no current framework catches it. SDD should hash the spec at plan time and refuse to advance if the hash drifts without an explicit `/sdd-respec` decision.

These five are the **net-new contribution** SDD makes on top of prior art. Everything else, we steal.

---

## 5. Hard lessons we should not re-learn

From the references:

- **Hooks > prompts for invariants.** The Default-FAIL contract works because a PreToolUse hook blocks the bad write. A prompt asking the model "please don't mark passing without evidence" fails. Use hooks for any non-negotiable invariant.

- **Fresh context > smart agent for evaluation.** A fresh evaluator with no Write tools beats a smart agent with the build context. Always.

- **Disk is the SSOT, not chat.** Everything observable from `cat` / `ls` / `git log`. No "Claude told me" trust.

- **One feature per session.** Anthropic's biggest finding: scope is the lever. SDD inherits this — `/sdd-execute` works on one task; handoff at boundaries.

- **Init scripts catch drift cheaply.** A 30-second smoke at session start catches the bugs that would otherwise take an hour to discover. SDD should bake an init contract in.

- **Templates constrain LLMs more reliably than prose.** Spec Kit's templates with `[NEEDS CLARIFICATION]` markers work because the model is forced to fill structured slots. SDD's spec/eval/plan templates should be slot-filling, not freeform.

---

## 6. Implications for variant design (next doc)

Given prior art, the genuine open questions for SDD are:

- **Eval format:** YAML rubric? JSON contract? Pytest-like? BAML-like? Each binds differently to runners.
- **State locus:** single JSON manifest (Anthropic-style) vs. per-spec directory tree (Spec Kit-style) vs. SQLite?
- **Subagent topology:** one builder + one evaluator (Anthropic) vs. fan-out (spec-author, plan-builder, code-gen, eval-runner, judge, all parallel)?
- **Handoff dossier shape:** single PROGRESS.md (Anthropic) vs. structured handoff with sections (richer but heavier)?
- **Factory loop driver:** built-in `/goal` (Claude Code native) vs. headless `while` shell vs. external scheduler?

These become the variant axes. Drafting them next.
