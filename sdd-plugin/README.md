# sdd-plugin

The Claude Code plugin that delivers the SDD (Spec-Driven Development) framework.

See the parent directory's [FRAMEWORK.md](../FRAMEWORK.md) for the canonical spec, and [reasoning/](../reasoning/) for the design trail.

## What's in the box

```
sdd-plugin/
├── README.md                    # this file
├── settings.snippet.json        # hooks block to merge into your Claude Code settings
├── bin/
│   └── sdd                      # mechanical CLI (Python stdlib only)
├── skills/                      # 12 user-invocable skills
│   ├── sdd-objective/SKILL.md
│   ├── sdd-spec/SKILL.md
│   ├── sdd-eval-spec/SKILL.md
│   ├── sdd-plan/SKILL.md
│   ├── sdd-execute/SKILL.md
│   ├── sdd-eval/SKILL.md
│   ├── sdd-verify/SKILL.md
│   ├── sdd-handoff/SKILL.md
│   ├── sdd-resume/SKILL.md
│   ├── sdd-factory/SKILL.md
│   ├── sdd-status/SKILL.md
│   └── sdd-respec/SKILL.md
├── agents/                      # 6 specialized subagents
│   ├── sdd-spec-author.md
│   ├── sdd-eval-author.md
│   ├── sdd-plan-builder.md
│   ├── sdd-executor.md
│   ├── sdd-eval-runner.md
│   └── sdd-judge.md
├── hooks/                       # deterministic enforcement
│   ├── kill-switch.sh           # AGENT_STOP file halts everything
│   ├── verify-gate.sh           # blocks unauthorized verdict/evidence writes
│   ├── track-read.sh            # counts evidence Reads
│   ├── commit-on-stop.sh        # session-end safety net
│   └── steer.sh                 # operator mid-run redirect
├── schemas/                     # JSON schemas
│   ├── feature.schema.json
│   └── verdict.schema.json
├── runners/                     # adapter configs
│   ├── playwright.yaml
│   ├── maestro.yaml
│   ├── vitest.yaml
│   ├── pytest.yaml
│   └── judge.yaml
└── templates/                   # init.sh per project type
    ├── init.sh.web
    ├── init.sh.mobile-expo
    └── init.sh.backend
```

## Install

```bash
# 1. Get the plugin somewhere stable
git clone <this-repo> ~/sdd-plugin   # or copy this directory

# 2. Put `sdd` on PATH
export PATH="$HOME/sdd-plugin/bin:$PATH"   # also add to your shell rc

# 3. Install deps (one-time)
pip install pyyaml

# 4. Merge settings.snippet.json into your Claude Code settings
# Either: project .claude/settings.json (recommended for SDD-using projects)
# Or:     ~/.claude/settings.json (global)
# Replace ${CLAUDE_PLUGIN_ROOT} with the absolute path to this plugin.

# 5. Verify
sdd status
# (no .sdd/ state) — that's expected before /sdd-objective
```

## First run

In a target project:

```bash
cd my-project
claude    # start Claude Code
```

Then in Claude Code:

```
/sdd-objective "Build a Google OAuth login flow with session persistence"
/sdd-spec        # authors feature 001's spec
/sdd-eval-spec   # binds evals
/sdd-plan        # produces tasks
/sdd-execute     # runs through tasks one at a time
/sdd-eval        # full eval suite
/sdd-verify      # judge final review
```

Or autonomously:

```
/sdd-factory     # runs the whole loop, bounded by policy.yaml
```

## Resuming after a session dies

```bash
# fresh Claude Code session
claude
```

Then:
```
/sdd-resume
```

The framework runs `init.sh`, reads the handoff dossier, and prints the next action.

## Operator controls

- **Kill switch:** `touch .sdd/state/AGENT_STOP` halts every tool call.
- **Mid-run steer:** write a message into `.sdd/state/STEER.md`; the steer hook injects it into the next user prompt and deletes the file.
- **Force re-spec:** `/sdd-respec` deliberately re-freezes a spec and regenerates evals.

## Where to read more

- **[FRAMEWORK.md](../FRAMEWORK.md)** — the canonical spec.
- **[reasoning/](../reasoning/)** — the design trail with verbose rationale, advisor passes, and variant explorations.
- **[examples/](../examples/)** — a worked example through every phase.
