# 00 — Problem Space (Initial Framing, Pre-Advisor)

> **Status:** Initial framing, written before any advisor consultation.
> **Date:** 2026-05-26.
> **Goal:** Capture the problem before committing to an architecture, so we can later see what we got wrong.

---

## 1. What the user actually asked for

Restated in my own words to make sure I'm solving the right problem:

> Build a **Spec-Driven Development (SDD) framework** that I (the user) can drive from inside Claude Code. It must:
>
> 1. Support **full-stack apps including mobile** — not just backend, not just web.
> 2. Bake in an **evals suite that runs alongside, not after.** Evals are co-authored with specs.
> 3. Handle the fact that **AI sessions have a finite context window.** When context starts rotting, the framework must autonomously hand off to a **fresh session** that can pick up exactly where the last one stopped.
> 4. Maintain a **durable task list** as the SSOT of progress, so any agent — current or future — can resume.
> 5. Treat **evals as the primary correctness signal**, on par with (or above) tests. The premise: model code-gen is now so strong that the bottleneck is no longer "did it compile" but "did it match the spec and the intent."
> 6. Verbose **reasoning lives in `.md` files** so the user can follow along.
> 7. **Use advisors / peers** repeatedly with variants so we stress-test the design.
> 8. This framework is the **foundation for a self-running software factory** that takes an objective → derives spec → plans → codes → evals → ships, autonomously.

The user's last sentence is the north star: **a self-running software factory.** Everything else is means to that end.

---

## 2. Why this is hard (threat model)

Before sketching solutions, name the threats. If we don't, we'll design around the wrong problem.

### 2.1 Context rot
The bigger an AI context window grows, the worse the model performs near the tail. Beyond ~150–200k tokens of dense conversation, attention degrades; the model starts forgetting earlier decisions, contradicting itself, or repeating work. By 500k+ on a 1M model, even with the cache warm, the practical fidelity is lower than a fresh session loaded with a tight context dossier.

**Implication:** the framework cannot assume any one session will finish a non-trivial project. Sessions are **ephemeral compute units**; the framework's state must live **outside** sessions.

### 2.2 Hand-off blindness
A fresh session has zero memory. If the previous session's intent, decisions, and partial work aren't preserved in a structured, **load-bearing** artifact, the new session will silently drift — re-deciding settled questions, re-implementing finished work, or undoing prior decisions because it doesn't know they exist.

**Implication:** the handoff artifact is not a "nice summary." It is the **state machine itself**. The session is a function over that state.

### 2.3 Spec drift / intent drift
LLMs are eager. They will "improve" a spec mid-implementation, or implement code that subtly contradicts the spec, or fix a bug by changing the spec to match the bug. Without an external eval that asserts "the code does what the spec said," there is no anchor.

**Implication:** the spec must be **machine-checkable**, not just human-readable. The eval is the spec's enforcement mechanism.

### 2.4 Eval-as-afterthought
The dominant pattern today is: build the feature, then write tests, then maybe add LLM-eval after deploy. By that time the spec is gone (it lives only in the head of whoever wrote the PR), and the eval can only test the code-as-shipped, not the intent.

**Implication:** evals must be authored **before** the code, alongside the spec. They are the spec's executable counterpart. This is the single biggest leverage point in the framework.

### 2.5 Mobile + full-stack scope
Mobile adds: device-state evals, platform-specific UI contracts (iOS HIG, Material 3), simulator/emulator-based golden tests, store-submission readiness. Full-stack adds: contract evals at API boundaries, data-shape evals, end-to-end user-journey evals. The framework must handle all of this without becoming a backend-only tool dressed up.

**Implication:** evals are tiered — unit, contract, journey, UX, regression. Each tier has its own runner and its own gating rule.

### 2.6 Autonomy without runaway
A self-running factory that drifts can do real damage — bad commits, deleted branches, infinite loops, racked-up cloud costs. Autonomy requires **gates**: places where progress halts unless an eval (or human, when configured) signs off.

**Implication:** every transition between framework states is **gated by a passing eval**. No eval ⇒ no transition. This is the framework's core safety property.

---

## 3. First principles: what *is* a spec, an eval, a handoff?

### 3.1 A spec is
A **versioned, machine-checkable description** of what a slice of software must do, expressed in three tightly-coupled artifacts:

1. **Intent prose** (markdown) — why this exists, what the user-visible behavior is, what it explicitly is NOT.
2. **Acceptance contract** (structured: assertions, examples, golden cases) — concrete inputs/outputs/states the implementation must satisfy.
3. **Eval bindings** (pointers from each acceptance assertion to one or more evaluators that will check it).

A spec without (2) and (3) is just a wish.

### 3.2 An eval is
A **deterministic or LLM-judged check** that returns a verdict (`pass | fail | flag`) for a given spec assertion against the current implementation. Evals are themselves versioned artifacts. They live in the same directory as the spec they enforce. Eval types:

- **Unit eval** — pure function check, no LLM needed.
- **Contract eval** — API/data-shape conformance, schema-driven.
- **Journey eval** — user-flow check, may use Playwright / simulator / Detox / Maestro.
- **UX eval** — LLM-judge over screenshots/recordings vs. design spec.
- **Semantic eval** — LLM-judge over freeform output (text, prompt response, generated content) vs. rubric.
- **Regression eval** — golden-dataset check, asserts no drop in eval-suite pass rate.

### 3.3 A handoff is
The act of one session **freezing the world** into a serialized, self-contained dossier that another session can deserialize and continue from with zero questions. The dossier contains:

1. The **goal** (north-star objective) — never changes.
2. The **task graph** with current statuses (the SSOT).
3. The **active spec** under construction and its eval state.
4. The **decisions log** — every settled question, with rationale.
5. The **next action** — exactly what the next session should do first.
6. **Quarantined uncertainty** — questions that need human input (or a deeper agent) and are blocking progress.

A handoff is "good" iff a fresh session, given only the dossier and the codebase, makes the same next move as the current session would have.

---

## 4. The software factory vision

Working backward from the end state:

```
OBJECTIVE  (human prose, ambiguous)
     │
     ▼
[Objective→Spec agent]  ──── eval: "spec is unambiguous, testable, scoped"
     │
     ▼
SPEC + EVALS (co-authored)
     │
     ▼
[Spec→Plan agent]       ──── eval: "plan covers spec, slices are tracer-bullet"
     │
     ▼
PLAN (graph of tasks)
     │
     ▼
[Plan→Code agent(s)]    ──── eval: per-task evals run on every commit
     │
     ▼
CODE
     │
     ▼
[Verify agent]          ──── eval: full eval suite green, journey evals pass
     │
     ▼
SHIPPED
```

Each box can be an independent session. The arrows between boxes are **handoffs** with frozen state. Each `──── eval` is a **gate** — no eval pass, no transition.

The factory is autonomous when:
- Every box has a default agent that can run unattended.
- Every gate has an eval that is mechanically (not heuristically) decidable.
- Failure of any gate routes to a **bounded retry loop** with hard-stop after N attempts → human escalation.

This is achievable. It's just a lot of plumbing.

---

## 5. My initial architectural intuition

I'm intentionally writing this before consulting the advisor so we can later see how my first instinct lined up with stronger analysis.

### 5.1 Layout
```
.sdd/
├── manifest.yaml              # global state — current phase, active session, factory cursor
├── goal.md                    # the north star, never edited mid-stream
├── decisions/                 # ADR-style decision log, append-only
├── specs/
│   └── 001-feature-name/
│       ├── SPEC.md            # intent + acceptance contract
│       ├── evals/
│       │   ├── unit.yaml
│       │   ├── contract.yaml
│       │   ├── journey.yaml
│       │   └── semantic.yaml
│       ├── PLAN.md            # task graph
│       └── tasks.json         # durable task SSOT (machine-readable)
├── handoff/
│   ├── current.md             # the dossier the next session reads
│   └── archive/               # prior handoffs, for forensics
└── factory/
    ├── policy.yaml            # autonomy bounds, retry caps, gate rules
    └── runs/                  # per-objective factory runs, ledgered
```

### 5.2 Lifecycle (Claude Code commands)
- `/sdd:objective "..."` — capture a goal, create `.sdd/` if absent
- `/sdd:spec` — interactive spec authoring; produces SPEC.md + evals/
- `/sdd:plan` — derives PLAN.md + tasks.json from spec + evals
- `/sdd:execute` — runs the next task, halts on eval fail or context budget
- `/sdd:eval` — runs the eval suite for current scope; emits verdict
- `/sdd:handoff` — freezes state into `handoff/current.md`, exits cleanly
- `/sdd:resume` — fresh session entry point; reads dossier; resumes
- `/sdd:factory` — autonomous mode; loops objective → spec → ... → ship

### 5.3 The handoff trigger
Two triggers:
1. **Context budget exceeded** — session has consumed > X% of its window (e.g. 60%). Stop before quality degrades.
2. **Phase boundary** — natural stopping points: spec done, plan done, task done, eval failed needing investigation.

Trigger 1 needs the session to **self-monitor** — it must know roughly how much context it has used. In Claude Code today this is approximated by tool-call count + tokens consumed in tool returns + assistant-message length. We'll codify a heuristic: e.g. "after every N tool calls or M minutes, evaluate handoff need."

### 5.4 The eval-as-gate principle
No state transition without a passing eval at the corresponding gate. The framework refuses to advance. This is the single most important rule.

### 5.5 The task-SSOT principle
`tasks.json` is the only authoritative record of what's done, in progress, or blocked. Markdown files are human-readable mirrors of the JSON, but the JSON is the source. Reason: machine-parseable, diff-friendly, queryable, immune to format drift.

---

## 6. Things I'm uncertain about (will hand to advisor)

1. **Is markdown + YAML + JSON the right substrate, or should specs be a single bespoke format?** Tradeoff: portability vs. expressiveness.
2. **Should evals be co-located with specs or live in a parallel tree?** Co-location is simpler; parallel tree may be necessary if eval data sets are heavy.
3. **How does the framework integrate with existing test runners** (vitest, jest, pytest, XCTest, Detox, Maestro)? Wrap them, or ignore them?
4. **What's the minimal viable eval-judge?** Does the framework ship a default LLM-judge wrapper, or does the user wire one up?
5. **Context-budget detection** — is there a clean way to know "I am at 60% of my window" from inside Claude Code, or do we have to approximate?
6. **The handoff dossier format** — single mega-markdown, or structured + index? Mega is easier to load; structured is easier to diff.
7. **Mobile specifics** — does the framework prescribe iOS/Android tools (Xcode CLI, Gradle, Maestro, Detox, EAS) or stay tool-agnostic?
8. **Factory orchestration** — is there a long-running orchestrator process, or does each phase boot a fresh agent that reads the manifest and decides what to do?
9. **Failure recovery** — when an eval fails, does the framework retry automatically, escalate to a "debug" specialist, or halt for human?
10. **Naming.** I'm calling it "SDD" — but is there a better short brand? Spec Forge? Spec Kit? Eval-First? Need to think.

---

## 7. What "done" looks like for this design exercise

A delivery package containing:

1. **Reasoning corpus** (`reasoning/*.md`) — this file and its successors. Verbose, advisor-stamped, captures every decision.
2. **Framework spec** (`FRAMEWORK.md`) — the canonical, terse description of how SDD works.
3. **Reference artifacts** — templates for SPEC.md, evals/*.yaml, tasks.json schema, handoff/current.md, manifest.yaml.
4. **Slash command files** — `.claude/commands/sdd-*.md` ready to drop into a Claude Code project.
5. **A worked example** — a tiny end-to-end pass through the framework for a toy feature, with all artifacts present, so the user can see it move.
6. **Factory-mode appendix** — how to flip from interactive to autonomous, with safety rails.

If the user opens `FRAMEWORK.md` cold and can within 10 minutes (a) understand the lifecycle, (b) start a new project with `/sdd:objective`, and (c) trust the eval gates, we've succeeded.

---

## 8. Next step

Call the advisor with this document loaded. Ask:

- Is the framing right, or am I solving the wrong problem?
- Is the eval-as-gate principle correctly stated?
- Is the handoff design plausible, or does it have a hidden failure mode?
- Should I look at any specific prior art (Kiro, GitHub Spec Kit, Anthropic's own SDD work) before going further?
- What's my biggest blind spot?

Then write `01-prior-art.md` after a web research pass, then variants.
