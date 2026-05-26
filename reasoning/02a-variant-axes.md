# 02a — Variant Axes (Before Drafting Variants)

> **Date:** 2026-05-26.
> **Why:** Advisor pass #1 caught that my initial "variants" would have been cosmetic. To force real divergence, define the axes the variants must differ on **before** writing any variant.

---

## Axis menu (full)

From prior-art research, the genuine open questions are:

| Axis | Choices | Architectural impact |
|---|---|---|
| **A. Eval-spec binding** | (a) co-located YAML; (b) prose + JSON contract hash-linked; (c) type-system-as-spec (Zod/Pydantic/Effect); (d) example-driven (golden I/O) | High — changes authoring UX, runner integration, drift detection |
| **B. Subagent topology** | (a) single builder + evaluator; (b) specialized fresh-context cohort; (c) linear pipeline of fresh agents; (d) parallel swarm | High — changes context-rot resilience, anti-collusion strength, orchestration cost |
| **C. State locus** | (a) single global manifest (Anthropic-style); (b) per-spec directory tree (Spec Kit); (c) global + per-spec; (d) SQLite/DB | Medium — changes drift surface, diff-friendliness |
| **D. Handoff granularity** | (a) per-task; (b) per-phase; (c) per-feature; (d) context-budget triggered | Medium — changes resumption fidelity, end-to-end latency |
| **E. Factory loop driver** | (a) Claude Code `/goal`; (b) headless shell `while`; (c) Stop-hook chained; (d) external scheduler | Low — tactical, can support multiple |

## Selection rule

Per advisor: pick **2–3** axes that matter most. The others get conservative defaults shared across variants.

**Chosen axes for variant divergence:**
1. **Axis A — Eval-spec binding.** This is the eval-first principle in concrete form. Different bindings produce different frameworks. Cannot be deferred.
2. **Axis B — Subagent topology.** This is the context-rot defense in concrete form. Different topologies produce different orchestration stories.
3. **Axis D — Handoff granularity.** Tightly coupled to (B). Different granularities change what "resume" means.

**Defaults shared across all variants** (so we're not comparing apples to oranges):
- **Axis C (State locus):** global manifest + per-feature directory hybrid. Best of both — single SSOT for project state, per-feature dossiers for working state. All disk-based. This is non-negotiable per `00c-locked-decisions.md` C-001/C-002.
- **Axis E (Factory loop driver):** all variants support the layered handoff (task-boundary + Stop-hook + external orchestrator + user-driven). Per `D-004`. The variants differ in *what* each driver invokes, not in which drivers exist.

## Variant skeleton

Each variant must specify:

1. **Eval-spec binding** — concrete file format(s), how a spec assertion maps to an eval, how drift is detected.
2. **Subagent topology** — list of agents, when each spawns, what each reads/writes, who grades whom.
3. **Handoff granularity** — exactly when state freezes to disk and a new session can take over.
4. **End-to-end walkthrough** — a 10-step happy path: objective → spec → plan → code → eval → ship.
5. **Failure modes** — what breaks first, what's the recovery story.
6. **Cost estimate** — rough token / wall-clock for shipping one mid-size feature.
7. **Eval-as-gate enforcement** — exactly how the framework refuses to advance without a passing eval.

## Evaluation criteria for variant comparison

Variants will be scored on:

| Criterion | Why it matters | Weight |
|---|---|---|
| **Context-rot resilience** | Core threat model. Sessions must hand off cleanly. | 5 |
| **Anti-collusion strength** | If builder grades itself, evals are theater. | 5 |
| **Eval coverage breadth** | Must support unit/contract/journey/UX/semantic/regression. | 4 |
| **Authoring friction** | Higher friction = lower adoption. | 3 |
| **Recovery story** | When something fails, how does the framework get back to a known-good state? | 4 |
| **Factory-mode feasibility** | Path to autonomous loop with bounded retry + escalation. | 5 |
| **Implementation effort** | How much plumbing to ship a v0.1. | 3 |
| **Mobile/full-stack neutrality** | Per D-002, no prescribed stack. | 3 |

Max score: 32. Variant with highest score wins, unless advisor flags a fatal flaw in the winner.

---

Three variants follow in `02-variants.md`.
