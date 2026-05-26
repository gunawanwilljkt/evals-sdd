# SDD Presentation

A detailed slide deck explaining how SDD works, how to use it, and two end-to-end examples (SaaS app + payment gateway with mobile / backend / admin surfaces).

**31 slides** across 6 sections.

## Three versions

| File | When to use |
|---|---|
| [`presentation-dark.html`](./presentation-dark.html) | Projector / dimly-lit rooms / dark-mode preference. Default. |
| [`presentation-light.html`](./presentation-light.html) | Bright rooms / outdoor / accessibility for contrast-preferring viewers. |
| [`presentation-print.html`](./presentation-print.html) | Print and handouts. Pure white background, all-black line-art rendering, no fills or gradients. |

All three share identical content; only theme CSS differs.

## How to view

```bash
# Option A — open directly in browser
open presentation-dark.html

# Option B — serve locally so font CDN works reliably
python3 -m http.server 8765 --directory .
# then visit http://localhost:8765/presentation-dark.html
```

## Navigation

- **Down arrow / Page Down / Space** — next slide
- **Up arrow / Page Up / Shift+Space** — previous slide
- **Scroll wheel / trackpad** — smooth scroll-snap to next/previous slide

Each slide is full-viewport (100vh) with snap behavior. Tested clean at **1920×1080** (canonical) and **1440×900** (MacBook). At lower resolutions like 1280×720, denser content slides may overflow slightly — that's expected; presentations target 1080p.

## Printing the print version

```bash
open presentation-print.html
# In Chrome / Edge: Cmd+P → "Save as PDF" or print
# Layout: Landscape · Paper: A4 (auto-set by @page rule)
# Margins: 12mm (auto-set)
```

**Behavior notes:**
- Each slide starts on a new page (`page-break-after: always`).
- Slides denser than one A4 page may spill to a second page rather than clip content. This was a deliberate trade-off: information completeness over strict one-slide-per-page.
- Fonts, padding, and gaps are reduced in `@media print` for paper readability.
- SVG diagrams render as line-art (black strokes, white fills, dashed retry-loops).
- Slide footers convert to bordered bottom-bars.

If you need every slide to fit on one page exactly, see "Tightening the print further" below.

## Sections

| § | Slides | Content |
|---|---|---|
| 1 | 01–03 | Why SDD — the problem, the premise, the vision |
| 2 | 04–14 | How it works — six-phase lifecycle, two-layer model, six subagents, eval contract, default-FAIL, anti-collusion, handoff dossier, four-trigger handoff, bounded autonomy, plugin layout, terminal mockup |
| 3 | 15–20 | How to use — install, first run, authoring, execute loop, resume + factory |
| 4 | 21–24 | Example 1 — InvoiceCloud SaaS (illustrative) |
| 5 | 25–30 | Example 2 — FlowPay payment gateway with mobile + backend + admin (illustrative) |
| 6 | 31 | Closing — v0.1 vs v0.2, get started |

## Files

```
presentation/
├── README.md                    # this file
├── PLAN.md                      # build plan + advisor decisions
├── presentation-dark.html       # dark theme (primary)
├── presentation-light.html      # light theme
├── presentation-print.html      # print theme (no background, line-art)
└── make_variants.py             # build script: derives light + print from dark
```

The `make_variants.py` script is included for reproducibility — if you edit the dark master, run `python3 make_variants.py` to regenerate the other two. The content lives only in `presentation-dark.html`; the script swaps the `<style>` block to produce the variants.

## Examples are illustrative

Both **InvoiceCloud** (SaaS) and **FlowPay** (payment gateway) are **illustrative scenarios**, not real shipped products. They demonstrate how SDD's lifecycle, eval tiers, and multi-surface coordination apply to realistic project shapes. The metrics shown (days, evals, retries) are representative not measured.

## Tightening the print further

If you need stricter one-slide-per-page printing:

1. Open `make_variants.py`.
2. In the `PRINT_CSS` block, change the `.slide` rule under `@media print` to add:
   ```css
   max-height: 100vh;
   overflow: hidden;       /* hides any spill — content loss risk */
   ```
   or
   ```css
   page-break-inside: avoid; /* may force overlapping or compression */
   ```
3. Re-run `python3 make_variants.py`.

Either approach trades content completeness for strict pagination. The shipped default favors completeness.
