# SDD — Spec-Driven Development for Claude Code

> Build full-stack and mobile software in Claude Code, eval-first, with autonomous session handoff and bounded-autonomy factory mode.

This repository delivers both the **framework spec** and the **plugin artifacts** to run SDD inside Claude Code.

```
sdd/
├── README.md                    # this file
├── FRAMEWORK.md                 # canonical spec (start here)
├── sdd-plugin/                  # installable plugin (skills + agents + hooks + CLI)
├── reasoning/                   # verbose design trail with advisor passes and variant exploration
└── examples/                    # worked-example feature artifacts
```

## What's here

### `FRAMEWORK.md` — read first
The 400-line canonical reference for the framework. Covers:
- The six-phase lifecycle (`spec → eval-spec → plan → execute → eval-run → verify → done`).
- The two-layer model (mechanical CLI dispatcher + creative subagent cohort).
- The six subagents and twelve slash commands.
- The eval contract, the verdict schema, the gate predicates.
- Default-FAIL across three layers (verdict + skeleton + gate).
- Anti-collusion via fresh-context judge + different model.
- Layered handoff (task-boundary + Stop-hook + external orchestrator + user-driven).
- Filesystem layout and constraints.

### `sdd-plugin/` — the installable framework
A Claude Code plugin you can install into any project. Contains:
- A mechanical `sdd` CLI (Python stdlib only) for deterministic state-machine dispatch.
- 12 user-invocable skills (`/sdd-objective`, `/sdd-spec`, ..., `/sdd-factory`).
- 6 specialized subagent definitions with per-agent tool allowlists.
- 5 hook scripts (kill-switch, verify-gate, evidence-read tracker, commit-on-stop, mid-run steer).
- JSON schemas for verdict + feature.
- Runner adapter configs for Playwright, Maestro, Vitest, Pytest, and built-in LLM-as-judge.
- `init.sh` templates for web, mobile-expo, and backend projects.
- `settings.snippet.json` for hook installation.

See [sdd-plugin/README.md](./sdd-plugin/README.md) for install instructions.

### `reasoning/` — the design trail (verbose, for follow-along reading)

Written so you can see exactly how the framework was reasoned through, including every advisor challenge and the surgical fixes applied:

| Doc | What |
|---|---|
| `00-problem-space.md` | Initial framing: threat model, first principles, software-factory vision |
| `00b-advisor-pass-1.md` | Advisor #1: caught GSD blind spot, pipeline-order issue, handoff fantasy |
| `00c-locked-decisions.md` | User-confirmed constraints (standalone, stack-agnostic mobile, plugin surface, layered handoff) |
| `01-prior-art.md` | GitHub Spec Kit, Anthropic's cwc-long-running-agents, Kiro, eval-framework landscape |
| `02a-variant-axes.md` | Three axes chosen for variant divergence |
| `02-variants.md` | Three architectural variants scored on common criteria |
| `03-variant-decision.md` | Advisor #2: chose Variant B′ (pipeline + co-located YAML, mechanical orchestrator) |
| `04-handoff-protocol.md` | The 4-trigger handoff design, state-machine table, atomic write rules |
| `05-evals-inline.md` | Eval-spec binding, verdict schema, runner adapter contract, six tiers, Default-FAIL across three layers |
| `06-mechanics-review.md` | Advisor #3: closed gate-enforcement, hash self-reference, evidence forgery holes |
| `09-software-factory.md` | Autonomous mode, escalation, cost caps, multi-objective fan-out |

### `examples/`
A worked example through one feature with feature.yaml + a journey eval + a UX rubric.

---

## Quick start

```bash
# 1. Put sdd CLI on PATH
export PATH="$PWD/sdd-plugin/bin:$PATH"
pip install pyyaml  # only dependency

# 2. Initialize a project
cd /path/to/my-project
sdd objective "Build a Google OAuth login flow"

# 3. Merge hooks into Claude Code settings
# Copy sdd-plugin/settings.snippet.json into your .claude/settings.json
# Replace ${CLAUDE_PLUGIN_ROOT} with the absolute path to sdd-plugin/

# 4. Start Claude Code in the project
claude

# 5. In Claude Code:
/sdd-status              # see current state
/sdd-spec                # author the first feature
/sdd-factory             # OR run the whole loop autonomously
```

If the context dies mid-flight, start a fresh Claude Code session and run `/sdd-resume`. The handoff dossier resumes where the last session stopped.

---

## Key design properties

These are the load-bearing claims of the framework. They are designed to survive adversarial use and context decay:

1. **Eval-as-gate is structural, not stylistic.** A PreToolUse hook prevents verdict writes without evidence Reads; a CLI gate predicate refuses phase transitions without passing verdicts. Three independent invariants must all be defeated to advance a feature without doing the work.

2. **Fresh-context judge with different model.** Anti-collusion is in the architecture, not the prompting. The judge has no Write tools, no awareness of the build, and (by default) a different model than the builder.

3. **State is on disk; sessions are ephemeral.** Every assistant turn that mutates SDD state is followed by an atomic write + handoff refresh. Any fresh session can resume from disk with zero conversation history.

4. **The orchestrator is mechanical.** The `sdd` CLI is a deterministic state machine. LLM creativity happens inside fresh-context subagents. The orchestrator's job is to dispatch, not to decide.

5. **Bounded autonomy.** Wall-clock and retry caps are hard. Escalation channels surface failures to humans. `AGENT_STOP` is always available.

---

## Acknowledgments

The framework inherits primitives, by name and with credit, from Anthropic's [cwc-long-running-agents](https://github.com/anthropics/cwc-long-running-agents) and from the patterns described in [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): Default-FAIL contract, evidence-Read tracking, fresh-context evaluator, commit-on-stop hook, AGENT_STOP kill-switch, STEER.md mid-run redirect. SDD's value-add is the layer above these primitives: the spec-eval-plan-execute-verify pipeline with structural gates.

Prior-art references that shaped the design: [GitHub Spec Kit](https://github.com/github/spec-kit) (per-feature directory + constitutional gates), [Kiro IDE](https://kiro.dev) (autonomous + supervised modes, specialized subagents).
