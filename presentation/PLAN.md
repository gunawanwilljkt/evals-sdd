# SDD Presentation — Build Plan

## Format decision

**HTML slide decks (3 themed files)**, not PPTX. Rationale:

- Code snippets and YAML render correctly in HTML (mono fonts, syntax highlighting). PPTX murders code.
- Three theme variants are one CSS file each — trivial. Three PPTX files would be 3× the editing.
- Print version is a CSS `@media print` toggle on the no-background variant.
- Modern presentation aesthetic is achievable in CSS; PPTX templates fight back.
- User can view in browser, export each to PDF via Chrome's "Print to PDF" for sharing.

Output files:
- `presentation-dark.html` (dark theme — for projector / dark-mode evening)
- `presentation-light.html` (light theme — for daytime conference / well-lit rooms)
- `presentation-print.html` (no background colors — for print / B&W / accessibility)

All three share content; only theme CSS differs. Slides are scroll-snapping full-viewport sections so each slide fills the screen on Page-Down / arrow keys.

## Slide outline (target ~38 slides)

### Section 1 — Why SDD (4)
1. Title cover
2. The problem: vibe-coding, context rot, evals-after
3. The premise: code-gen is solved; spec-fidelity is the bottleneck
4. The vision: eval-first, context-rot-resilient, software factory

### Section 2 — How it works (12)
5. The six-phase lifecycle (visual flowchart)
6. The two-layer model (mechanical CLI + creative subagents)
7. The six subagents (table)
8. The single feature.yaml (annotated example)
9. The six eval tiers
10. Default-FAIL across three layers
11. Anti-collusion: fresh-context judge + different model
12. The handoff dossier (annotated)
13. Four-trigger handoff (defense in depth)
14. Hash-chain drift detection
15. Bounded autonomy: caps, escalation, kill-switch
16. Plugin architecture (skills + agents + hooks)

### Section 3 — How to use (7)
17. Install (5 commands)
18. First run: /sdd-objective
19. Authoring: /sdd-spec → /sdd-eval-spec → /sdd-plan
20. Execution: /sdd-execute loop
21. Verification: /sdd-eval → /sdd-verify
22. Resume after context death: /sdd-resume
23. Factory mode: autonomous loop

### Section 4 — Example 1: SaaS app (7)
24. Scenario: "InvoiceCloud" — invoice-management SaaS
25. Objective + feature decomposition
26. feature.yaml for "001-magic-link-signup"
27. Evals authored (4 assertions, 9 evals)
28. Execute run (4 tasks, 2 commits per session)
29. Verdict + judge review
30. Outcome: shipped feature in 1 day, 3 sessions

### Section 5 — Example 2: Payment gateway (10)
31. Scenario: "FlowPay" — merchant mobile app + backend + admin dashboard
32. Three SDD instances, shared meta-evals
33. Mobile feature: "M-001 Pay-link card scan"
34. Backend feature: "B-001 Settlement webhook"
35. Admin feature: "A-001 Fraud-flag dashboard"
36. Cross-surface eval contract
37. Factory mode across all three surfaces
38. Verdict + integration eval
39. Compliance evidence trail (PCI-relevant evals captured automatically)
40. Outcome: 3 surfaces, 11 features, 6 days

### Section 6 — Closing (3)
41. Honest v0.1 scope + v0.2 roadmap
42. Acknowledgments
43. Get started: install + try-it

## Layout discipline (per user)

- Each slide caps at a content density that fits 100vh @ 1080p with 64px base + headers.
- If a section would overflow, split into two slides. Never shrink text below 18px.
- Code blocks: max 18 lines per slide. Past that, split with `// ...` indicators.
- Tables: max 6 rows per slide. Past that, split.
- Diagrams: SVG or CSS grid, never auto-scaled images.

## Design language

- **Mono fonts for code/file names** (JetBrains Mono / SF Mono fallback).
- **Sans for prose** (Inter / system-ui).
- **Two accent colors** per theme: primary (signal: do this) + warning (signal: caveat).
- **Generous whitespace** — 64px slide padding minimum.
- **Section dividers** — full-bleed colored panel between sections.
- **Slide numbers + section labels** in a bottom-right footer.
