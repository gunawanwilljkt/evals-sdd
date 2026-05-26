# 05 — Eval-Inline Architecture

> **Date:** 2026-05-26.
> **Scope:** the eval contract, the runner-adapter interface, the eval-author's authoring rules, and exactly how evals gate every state transition.
> **Premise:** evals are not a tail-end checkpoint. They are the **enforcement mechanism of the spec**. The framework refuses to advance any state without a passing eval at the corresponding gate.

---

## 1. First principles

### 1.1 An assertion is the unit of correctness

Each `feature.yaml` declares a list of **assertions**. An assertion is:

- A **plain-English statement** of a single behavior the feature must exhibit.
- An **ID** (A1, A2, ...) that is permanent for the lifetime of the feature.
- A **non-empty list of evaluators** ("evals") bound to it. An assertion with no evals is invalid; the framework refuses to advance past `eval-spec` phase if any assertion lacks evals.

This is the eval-as-spec principle in concrete form. Every behavior the spec asserts is also a thing the eval suite checks. You cannot have one without the other.

### 1.2 An eval is a runner adapter, not a runner

The framework does not ship test runners. It ships an **adapter contract**: any runner that produces a verdict matching the schema (§3) is a valid SDD eval. This is what makes the framework runner-agnostic and mobile-neutral (per D-002).

Concrete runner examples we support out of the box via adapters:
- **vitest / jest / pytest** for unit & contract evals.
- **playwright** (web) for journey evals.
- **maestro / detox** (mobile) for journey evals.
- **inspect-ai / promptfoo** for LLM-output evals.
- **judge** (built-in SDD judge subagent using LLM-as-judge with rubric) for UX & semantic evals.
- **regression** (custom runner reading golden datasets) for regression evals.

### 1.3 Six eval tiers, each with a default gate rule

| Tier | What it checks | Default runner | Default gate |
|---|---|---|---|
| `unit` | Pure function correctness | vitest/pytest/etc. | Required to advance per-task |
| `contract` | API/data-shape conformance | vitest + zod / pytest + pydantic | Required to advance per-task |
| `journey` | End-to-end user flow | playwright / maestro | Required to advance `execute` → `eval-run` |
| `ux` | Visual / interaction quality vs. design spec | judge subagent on screenshots + rubric | Required to advance `eval-run` → `verify` (FLAG allowed; doesn't block, but surfaces) |
| `semantic` | Freeform output meets a rubric | judge subagent on text + rubric | Required if assertion involves LLM output; FAIL blocks |
| `regression` | Golden-dataset pass rate stable | custom diff runner | Required for `verify` to PASS |

Gates may be overridden per-assertion via `gate:` field on the eval entry.

---

## 2. Eval bindings in feature.yaml

The `evals:` section of an assertion is a list of bindings. Each binding declares one eval against the assertion:

```yaml
assertions:
  - id: A2
    statement: "Clicking the button initiates OAuth, callback creates a session, routes to /dashboard."
    evals:
      - tier: journey
        runner: playwright
        file: evals/A2.spec.ts
        gate: required     # default; FAIL blocks state transition
        evidence:
          - screenshots/A2.png
          - logs/A2.console.txt
        retry: 2           # max retries before judge call
      - tier: contract
        runner: vitest
        file: evals/A2.contract.test.ts
        gate: required
        evidence:
          - logs/A2.contract.txt
      - tier: ux
        runner: judge
        rubric: evals/A2.ux.rubric.md
        gate: flag         # FAIL surfaces but doesn't block
        evidence:
          - screenshots/A2.png
```

Fields:
- `tier` — one of the six tiers above.
- `runner` — the adapter name (matches an entry in `runners/`).
- `file` or `rubric` — the path to the runner-specific eval file.
- `gate` — one of `required` (FAIL blocks), `flag` (FAIL surfaces but allows advance), `advisory` (always allows advance; informational only).
- `evidence` — relative paths the runner is expected to produce; the framework checks these exist after the run.
- `retry` — max retries before escalation; default 2.

---

## 3. The verdict JSON schema (`latest.json`)

This is the single load-bearing artifact for "did the evals pass." Schema:

```json
{
  "$schema": "https://sdd.dev/schemas/verdict-v1.json",
  "feature_id": "001-google-oauth",
  "spec_hash": "sha256:abc123...",
  "run_id": "2026-05-26T14-28-00Z",
  "started_at": "2026-05-26T14:25:00Z",
  "finished_at": "2026-05-26T14:28:00Z",
  "summary": {
    "total_evals": 12,
    "passed": 11,
    "flagged": 1,
    "failed": 0,
    "skipped": 0,
    "overall": "PASS"
  },
  "per_assertion": [
    {
      "id": "A1",
      "statement": "Sign-in page shows a single 'Continue with Google' button.",
      "verdict": "PASS",
      "evals": [
        {
          "tier": "journey",
          "runner": "playwright",
          "file": "evals/A1.spec.ts",
          "verdict": "PASS",
          "duration_ms": 2450,
          "evidence_present": ["screenshots/A1.png"],
          "log_path": "logs/A1.playwright.txt"
        },
        {
          "tier": "ux",
          "runner": "judge",
          "rubric": "evals/A1.ux.rubric.md",
          "verdict": "PASS",
          "judge_model": "claude-sonnet-4-6",
          "judge_rationale": "Button is centered, labeled clearly, contrast is sufficient.",
          "evidence_present": ["screenshots/A1.png"]
        }
      ]
    },
    {
      "id": "A2",
      "verdict": "PASS",
      "evals": [...]
    },
    {
      "id": "A3",
      "verdict": "FLAG",
      "evals": [
        {
          "tier": "ux",
          "runner": "judge",
          "verdict": "FLAG",
          "gate": "flag",
          "judge_rationale": "Loading spinner appears on second click; minor distraction but not blocking."
        }
      ]
    }
  ],
  "anti_collusion": {
    "builder_model": "claude-opus-4-7",
    "judge_model": "claude-sonnet-4-6",
    "different_models": true
  },
  "cost": {
    "tokens_input": 47200,
    "tokens_output": 8400,
    "wall_clock_seconds": 180
  }
}
```

The framework's "is the eval gate passed" check is:

```python
def gate_passed(verdict: dict, required_only: bool = True) -> bool:
    for assertion in verdict["per_assertion"]:
        for ev in assertion["evals"]:
            gate = ev.get("gate", "required")
            if required_only and gate != "required":
                continue
            if ev["verdict"] not in ("PASS", "FLAG"):
                return False
            if ev["verdict"] == "FAIL":
                return False
    return verdict["summary"]["overall"] in ("PASS", "FLAG-ONLY")
```

This is deterministic; no LLM is involved in deciding whether the gate is passed.

---

## 4. The runner adapter contract

A runner adapter is a single file at `.sdd/runners/<name>.yaml` describing:

```yaml
name: playwright
language: typescript
cmd: "npx playwright test {file}"
verdict_parser: ".sdd/runners/playwright.parse.js"   # script that reads stdout/stderr and produces the per-eval JSON
evidence_dir: "test-results/{run_id}"                # where the runner writes screenshots, logs
artifact_globs:
  - "test-results/{run_id}/**/*.png"
  - "test-results/{run_id}/**/*.txt"
timeout_seconds: 120
```

The `sdd-eval-runner` subagent's loop for each binding:

1. `mkdir -p .sdd/runs/<feature>/<run_id>/evidence`
2. Substitute placeholders, run `cmd`.
3. Run `verdict_parser` on the runner's output.
4. Move evidence per `artifact_globs` to the run's evidence dir.
5. Append the per-eval result to the run's `latest.json`.

If the adapter file is missing or the parser fails, the eval is marked `SKIPPED` and the framework treats SKIPPED as FAIL at any `required` gate.

### 4.1 Adapter for the `judge` runner (LLM-as-judge)

Built-in. Reads a rubric (`evals/<assertion>.rubric.md`) + the evidence files (screenshots, output text), then spawns the `sdd-judge` subagent with prompt:

> Given this rubric: <rubric.md>
> And this evidence: <evidence.png, evidence.txt, ...>
> Return PASS/FLAG/FAIL plus a one-paragraph rationale.

The judge subagent has no Write tools and is configured to run on `models.judge` (which should differ from `models.builder` per M-005).

### 4.2 Adapter for `regression`

Reads a golden dataset (`evals/<assertion>.golden.json`), runs the current code over the dataset, compares. Verdict is FAIL if any case differs, PASS otherwise. Used for: "no regression in feature X's behavior."

---

## 5. The eval-author subagent's rules

`sdd-eval-author` is the subagent invoked at `/sdd-eval-spec`. Its system prompt enforces:

1. **Read SPEC section of feature.yaml.** For each assertion, propose at least 1 eval. For journey-flavored assertions, propose 1 journey eval. For semantic assertions, propose 1 semantic eval. For everything, propose 1 contract or unit eval where applicable.
2. **Never write code that implements the feature.** Eval-author can only write to `evals/*` and the `evals:` section of feature.yaml.
3. **Each eval skeleton must fail by default.** No happy-path stub that accidentally passes. Use `expect(true).toBe(false)` or equivalent placeholder, with a `TODO: implement after spec freeze` comment. The first executor task is to make the corresponding eval pass.
4. **Bind every assertion.** If any assertion has zero evals after authoring, return `NEEDS_WORK` with the missing assertion IDs.
5. **Output structured.** Return JSON: `{"assertions_covered": [...], "evals_authored": [...], "open_questions": [...]}`. The orchestrator validates against schema.

### 5.1 Why default-fail in the eval skeleton matters

If the eval-author writes a placeholder eval that passes by default, the executor can ship code that doesn't satisfy the assertion and the verdict will still be PASS. By forcing the skeleton to fail, we make "no eval = no progress" the structural reality, not just policy. This is Anthropic's Default-FAIL principle extended one level upstream: not just the verdict file, but the eval skeleton itself starts in the FAIL state.

---

## 6. Gate semantics by phase

| Phase transition | Required gate |
|---|---|
| `null` → `spec` | Goal.md exists; feature in pending list. |
| `spec` → `eval-spec` | Spec quality eval (judge subagent) returns PASS on the spec section. Checks: all assertions testable, non-goals explicit, no remaining `[NEEDS CLARIFICATION]`. |
| `eval-spec` → `plan` | Every assertion has ≥1 eval bound. Every eval skeleton file exists. Hash chain valid. |
| `plan` → `execute` | Plan-quality eval (judge subagent) PASS. Checks: tasks cover all assertions, each task has clear acceptance, parallelism flags correct. |
| `execute task done` | All `required` unit/contract evals for that task's `eval_ids` PASS. |
| `execute` → `eval-run` | All planned tasks `completed`. |
| `eval-run` → `verify` | Full verdict file produced. All `required` evals PASS. FLAG/advisory permitted. |
| `verify` → `done` | sdd-judge PASS. spec_hash unchanged since `eval-spec`. |

Every transition writes a **gate file** (`.sdd/runs/<feature>/gates/<phase>.passed`). A PreToolUse hook (`verify-gate.sh`) refuses to update the manifest's `current_phase` unless the corresponding gate file exists. Gate files are only writable by their corresponding subagent (enforced by SDD's hooks via tool-call interception).

---

## 7. The Default-FAIL contract in SDD

Three layers of Default-FAIL:

1. **Feature-level:** every assertion's verdict starts FAIL. The eval-runner flips it only after evidence Read + runner PASS.
2. **Eval-skeleton-level:** every authored eval file fails until the executor implements the feature. Prevents passive PASS.
3. **Gate-level:** every gate file is absent until the corresponding subagent explicitly writes it after PASS. Prevents passive advance.

These three layers compose: an attacker (or hallucinating model) trying to advance a feature without doing the work has to (a) write evidence files that pass the evidence-Read hook, (b) make eval skeletons return PASS, (c) write gate files. Any one failure halts. Multiple independent invariants must all be defeated.

---

## 8. The eval-author → executor handshake

At `eval-spec → plan` boundary, the eval-author has:
- Written `evals/*` skeleton files (all failing).
- Added eval bindings to feature.yaml.
- Authored a `rubric.md` for any `judge`-runner evals.

At `plan → execute` boundary, the plan-builder has:
- Written tasks with `eval_ids: [A1, A2, ...]` pointing at the assertions each task is responsible for.

During `execute`, the executor's local loop is:
```
for each task:
  read feature.yaml task
  read its eval_ids' eval files
  edit code until those evals PASS locally (run via Bash)
  commit
  return to orchestrator
```

The executor cannot mark a task done until the local evals PASS. The orchestrator validates this via `sdd validate --task <id>`.

---

## 9. The eval-as-spec safety net

If, at any phase boundary, **the spec_hash has changed without an explicit `/sdd-respec` call**, the framework refuses to advance. The eval bindings are invalidated; eval-author must re-run. This catches:

- Builder "improving" the spec mid-execute.
- Spec drift across sessions.
- Accidental whitespace/formatting changes (handled by canonicalization; only meaningful changes trip the hash).

`/sdd-respec` is the **deliberate** path: it captures the rationale, archives the old spec, regenerates evals, and resets all downstream gates.

---

## 10. What this gives us

- **Specs are executable.** Every assertion has at least one machine-checkable eval, authored before the code.
- **Coverage is provable.** The framework can answer "is every spec assertion covered by an eval?" with a deterministic check.
- **Pass/fail is auditable.** `latest.json` contains every verdict + evidence pointer + judge rationale; nothing is in the agent's head.
- **The gate is structural.** Hooks + state-machine + Default-FAIL ensure no advancement without passing eval, with no path for the model to short-circuit.
- **Runner-agnostic.** Adapter contract means SDD supports any runner (Maestro for mobile, Playwright for web, Pytest for backend, Promptfoo for LLM output, custom JSON-emitting runners for anything else).
- **Anti-collusion is structural.** Judge subagent has no Write tools, fresh context, optionally different model.

---

## 11. Next document

`06-mechanics-review.md`: send the handoff protocol (`04`) and eval-inline architecture (`05`) to the advisor for stress-test against failure modes I haven't considered.
