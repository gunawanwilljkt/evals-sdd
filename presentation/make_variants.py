#!/usr/bin/env python3
"""Derive light + print HTML variants from the dark master.

We swap the <style> block and the <title> + body-class. Content stays
identical. Run from the presentation/ directory.
"""
from pathlib import Path
import re

HERE = Path(__file__).parent
SRC = HERE / "presentation-dark.html"

raw = SRC.read_text()

# Find the <style>...</style> block bounds
m = re.search(r"<style>(.*?)</style>", raw, re.DOTALL)
assert m, "couldn't find <style> in dark master"
pre, style_body, post = raw[: m.start()], m.group(1), raw[m.end():]

# ───────────────────────────────────────────────────────────
# LIGHT THEME — modern light, daytime/conference, high contrast
# ───────────────────────────────────────────────────────────
LIGHT_CSS = r"""
  :root {
    --bg: #fafafa;
    --bg-elevated: #ffffff;
    --bg-code: #f4f4f5;
    --surface: #ffffff;
    --border: #e4e4e7;
    --border-strong: #a1a1aa;
    --text: #18181b;
    --text-dim: #52525b;
    --text-dimmer: #71717a;
    --accent: #0d9488;
    --accent-2: #d97706;
    --accent-3: #4f46e5;
    --danger: #e11d48;
    --good: #16a34a;
    --pad: 64px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  html, body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    font-size: 16px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    scroll-behavior: smooth;
  }

  body {
    scroll-snap-type: y mandatory;
    overflow-y: scroll;
    height: 100vh;
  }

  .slide {
    min-height: 100vh;
    width: 100%;
    padding: var(--pad);
    scroll-snap-align: start;
    scroll-snap-stop: always;
    display: flex;
    flex-direction: column;
    position: relative;
    border-bottom: 1px solid var(--border);
  }

  .footer {
    position: absolute;
    bottom: 24px;
    right: var(--pad);
    left: var(--pad);
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: var(--text-dimmer);
    letter-spacing: 0.04em;
  }
  .footer .section-label { text-transform: uppercase; }
  .footer .slide-num::before { content: '— '; }

  .cover {
    justify-content: center;
    align-items: center;
    text-align: center;
    background: radial-gradient(ellipse at center, #fff 0%, var(--bg) 75%);
  }
  .cover .eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 14px;
    color: var(--accent);
    letter-spacing: 0.2em;
    text-transform: uppercase;
    margin-bottom: 32px;
  }
  .cover h1 {
    font-size: 84px;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.05;
    margin-bottom: 32px;
    background: linear-gradient(135deg, var(--text) 0%, var(--accent) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }
  .cover .tagline {
    font-size: 26px;
    color: var(--text-dim);
    max-width: 900px;
    font-weight: 300;
    margin-bottom: 48px;
  }
  .cover .meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: var(--text-dimmer);
    letter-spacing: 0.1em;
  }

  .divider {
    justify-content: center;
    background: linear-gradient(135deg, #fff 0%, var(--bg) 100%);
  }
  .divider .section-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 18px;
    color: var(--accent);
    letter-spacing: 0.3em;
    margin-bottom: 24px;
  }
  .divider h2 {
    font-size: 72px;
    font-weight: 600;
    letter-spacing: -0.02em;
    max-width: 1000px;
    margin-bottom: 24px;
  }
  .divider .section-tagline {
    font-size: 22px;
    color: var(--text-dim);
    max-width: 700px;
    font-weight: 300;
  }

  .slide h2 {
    font-size: 44px;
    font-weight: 600;
    letter-spacing: -0.015em;
    line-height: 1.15;
    margin-bottom: 16px;
  }
  .slide .eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: var(--accent);
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-bottom: 12px;
  }
  .slide .lede {
    font-size: 20px;
    color: var(--text-dim);
    font-weight: 300;
    max-width: 900px;
    margin-bottom: 40px;
  }

  .content { flex: 1; display: flex; flex-direction: column; gap: 28px; }
  .row { display: flex; gap: 32px; }
  .col { flex: 1; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 28px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }
  .card h3 {
    font-size: 20px;
    font-weight: 600;
    margin-bottom: 10px;
    color: var(--accent);
  }
  .card p {
    font-size: 15px;
    color: var(--text-dim);
    line-height: 1.55;
  }
  .card.warn h3 { color: var(--accent-2); }
  .card.danger h3 { color: var(--danger); }
  .card.good h3 { color: var(--good); }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
    background: var(--surface);
    border-radius: 10px;
    overflow: hidden;
  }
  th, td {
    padding: 12px 16px;
    text-align: left;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  th {
    font-weight: 600;
    color: var(--text-dim);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    border-bottom: 1px solid var(--border-strong);
    background: #f9fafb;
  }
  td code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: var(--accent);
    background: var(--bg-code);
    padding: 2px 6px;
    border-radius: 4px;
  }

  pre {
    background: var(--bg-code);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 20px 24px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13.5px;
    line-height: 1.65;
    overflow-x: auto;
    color: var(--text);
  }
  pre .k  { color: #7c3aed; font-weight: 500; }
  pre .s  { color: #0d9488; }
  pre .c  { color: var(--text-dimmer); font-style: italic; }
  pre .n  { color: #b45309; }
  pre .v  { color: #4f46e5; }
  pre .p  { color: var(--text-dim); }
  pre .e  { color: #e11d48; }
  pre .g  { color: #16a34a; }

  code.inline {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.92em;
    background: var(--bg-code);
    padding: 2px 7px;
    border-radius: 4px;
    color: var(--accent);
    border: 1px solid var(--border);
  }

  ul.bullets {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  ul.bullets li {
    padding-left: 28px;
    position: relative;
    font-size: 17px;
    line-height: 1.5;
    color: var(--text);
  }
  ul.bullets li::before {
    content: '';
    position: absolute;
    left: 0;
    top: 10px;
    width: 12px;
    height: 2px;
    background: var(--accent);
  }
  ul.bullets li strong {
    color: var(--accent);
    font-weight: 600;
  }
  ul.bullets li em {
    color: var(--text-dim);
    font-style: normal;
  }

  .terminal {
    background: #1e293b;
    border: 1px solid var(--border-strong);
    border-radius: 10px;
    overflow: hidden;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    line-height: 1.55;
    color: #e2e8f0;
  }
  .terminal .chrome {
    background: #0f172a;
    padding: 10px 16px;
    display: flex;
    gap: 8px;
    border-bottom: 1px solid #334155;
  }
  .terminal .chrome span {
    width: 12px; height: 12px; border-radius: 50%;
  }
  .terminal .chrome .r { background: #fb7185; }
  .terminal .chrome .y { background: #fbbf24; }
  .terminal .chrome .g { background: #4ade80; }
  .terminal .chrome .title {
    width: auto; height: auto; border-radius: 0;
    margin-left: auto; color: #94a3b8; font-size: 11px;
  }
  .terminal .body { padding: 18px 22px; }
  .terminal .prompt { color: #5eead4; }
  .terminal .user-input { color: #e2e8f0; }
  .terminal .out { color: #94a3b8; }
  .terminal .json { color: #fbbf24; }
  .terminal .ok  { color: #4ade80; }
  .terminal .err { color: #fb7185; }
  .terminal .spawn { color: #818cf8; }

  svg .stroke { stroke: var(--border-strong); stroke-width: 1.5; fill: none; }
  svg .stroke-accent { stroke: var(--accent); stroke-width: 2; fill: none; }
  svg .stroke-accent-2 { stroke: var(--accent-2); stroke-width: 2; fill: none; }
  svg .fill-surface { fill: var(--surface); }
  svg .fill-bg { fill: var(--bg); }
  svg text { fill: var(--text); font-family: 'Inter', sans-serif; font-size: 14px; }
  svg text.label { font-family: 'JetBrains Mono', monospace; font-size: 12px; fill: var(--text-dim); }
  svg text.label-accent { fill: var(--accent); }
  svg text.title { font-size: 16px; font-weight: 600; fill: var(--text); }

  .chip {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    padding: 3px 10px;
    border-radius: 999px;
    background: var(--surface);
    color: var(--text-dim);
    border: 1px solid var(--border-strong);
    letter-spacing: 0.04em;
  }
  .chip.illustrative { color: var(--accent-2); border-color: var(--accent-2); }
  .chip.accent { color: var(--accent); border-color: var(--accent); }
  .chip.danger { color: var(--danger); border-color: var(--danger); }
  .chip.good { color: var(--good); border-color: var(--good); }

  .metric {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }
  .metric .num {
    font-size: 36px;
    font-weight: 700;
    color: var(--accent);
    font-family: 'JetBrains Mono', monospace;
    line-height: 1;
    margin-bottom: 8px;
  }
  .metric .label {
    font-size: 12px;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }

  .code-with-caption .caption {
    color: var(--text-dim);
    font-size: 15px;
    line-height: 1.55;
  }
  .code-with-caption .caption strong { color: var(--accent); }

  .callout {
    background: #ecfeff;
    border-left: 3px solid var(--accent);
    padding: 18px 24px;
    border-radius: 0 8px 8px 0;
    font-size: 16px;
    color: var(--text);
  }
  .callout strong { color: var(--accent); }
  .callout.warn {
    background: #fef3c7;
    border-left-color: var(--accent-2);
  }
  .callout.warn strong { color: var(--accent-2); }

  @media print {
    body { scroll-snap-type: none; height: auto; }
    .slide { page-break-after: always; min-height: 100vh; }
  }
"""

# ───────────────────────────────────────────────────────────
# PRINT THEME — pure white, line-art only, page-break per slide
# ───────────────────────────────────────────────────────────
PRINT_CSS = r"""
  :root {
    --bg: #ffffff;
    --bg-elevated: #ffffff;
    --bg-code: #ffffff;
    --surface: #ffffff;
    --border: #000000;
    --border-strong: #000000;
    --text: #000000;
    --text-dim: #000000;
    --text-dimmer: #000000;
    --accent: #000000;
    --accent-2: #000000;
    --accent-3: #000000;
    --danger: #000000;
    --good: #000000;
    --pad: 56px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  html, body {
    background: #fff;
    color: #000;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    font-size: 16px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    scroll-behavior: smooth;
  }

  body {
    scroll-snap-type: y mandatory;
    overflow-y: scroll;
    height: 100vh;
  }

  .slide {
    min-height: 100vh;
    width: 100%;
    padding: var(--pad);
    scroll-snap-align: start;
    scroll-snap-stop: always;
    display: flex;
    flex-direction: column;
    position: relative;
    border-bottom: 2px solid #000;
  }

  .footer {
    position: absolute;
    bottom: 24px;
    right: var(--pad);
    left: var(--pad);
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: #000;
    letter-spacing: 0.04em;
    border-top: 1px solid #000;
    padding-top: 12px;
  }
  .footer .section-label { text-transform: uppercase; font-weight: 600; }
  .footer .slide-num::before { content: '— '; }

  .cover, .divider {
    justify-content: center;
    align-items: center;
    text-align: center;
    background: #fff;
  }
  .cover .eyebrow, .divider .section-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 14px;
    color: #000;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    margin-bottom: 32px;
    font-weight: 600;
  }
  .cover h1 {
    font-size: 84px;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.05;
    margin-bottom: 32px;
    color: #000;
  }
  .cover .tagline {
    font-size: 26px;
    color: #000;
    max-width: 900px;
    font-weight: 400;
    margin-bottom: 48px;
  }
  .cover .meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: #000;
    letter-spacing: 0.1em;
  }

  .divider h2 {
    font-size: 64px;
    font-weight: 700;
    letter-spacing: -0.02em;
    max-width: 1000px;
    margin-bottom: 24px;
    color: #000;
  }
  .divider .section-tagline {
    font-size: 22px;
    color: #000;
    max-width: 700px;
    font-weight: 400;
  }

  .slide h2 {
    font-size: 40px;
    font-weight: 700;
    letter-spacing: -0.015em;
    line-height: 1.15;
    margin-bottom: 16px;
    color: #000;
  }
  .slide .eyebrow {
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: #000;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-bottom: 12px;
    font-weight: 600;
  }
  .slide .lede {
    font-size: 19px;
    color: #000;
    font-weight: 400;
    max-width: 900px;
    margin-bottom: 32px;
  }

  .content { flex: 1; display: flex; flex-direction: column; gap: 24px; }
  .row { display: flex; gap: 28px; }
  .col { flex: 1; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }

  .card {
    background: #fff;
    border: 1px solid #000;
    border-radius: 0;
    padding: 20px;
  }
  .card h3 {
    font-size: 18px;
    font-weight: 700;
    margin-bottom: 8px;
    color: #000;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .card p {
    font-size: 14px;
    color: #000;
    line-height: 1.5;
  }
  .card.warn h3::before { content: '⚠ '; }
  .card.danger h3::before { content: '✕ '; }
  .card.good h3::before { content: '✓ '; }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    border: 1px solid #000;
  }
  th, td {
    padding: 10px 14px;
    text-align: left;
    border: 1px solid #000;
    vertical-align: top;
  }
  th {
    font-weight: 700;
    color: #000;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    background: #f4f4f5;
  }
  td code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: #000;
    background: transparent;
    padding: 0;
    font-weight: 600;
  }

  pre {
    background: #fff;
    border: 1px solid #000;
    border-radius: 0;
    padding: 16px 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    line-height: 1.6;
    overflow-x: auto;
    color: #000;
  }
  pre .k  { color: #000; font-weight: 700; }
  pre .s  { color: #000; }
  pre .c  { color: #000; font-style: italic; }
  pre .n  { color: #000; font-weight: 600; }
  pre .v  { color: #000; font-weight: 600; }
  pre .p  { color: #000; }
  pre .e  { color: #000; font-weight: 700; text-decoration: underline; }
  pre .g  { color: #000; font-weight: 700; }

  code.inline {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.92em;
    background: transparent;
    padding: 0 2px;
    border-radius: 0;
    color: #000;
    font-weight: 600;
    border-bottom: 1px solid #000;
  }

  ul.bullets {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  ul.bullets li {
    padding-left: 24px;
    position: relative;
    font-size: 16px;
    line-height: 1.45;
    color: #000;
  }
  ul.bullets li::before {
    content: '▸';
    position: absolute;
    left: 0;
    top: 0;
    color: #000;
    font-weight: 700;
  }
  ul.bullets li strong { color: #000; font-weight: 700; }
  ul.bullets li em { color: #000; font-style: italic; }

  /* Terminal mockup — line-art rendering for print */
  .terminal {
    background: #fff;
    border: 1px solid #000;
    border-radius: 0;
    overflow: hidden;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    line-height: 1.55;
    color: #000;
  }
  .terminal .chrome {
    background: #fff;
    padding: 8px 14px;
    display: flex;
    gap: 8px;
    border-bottom: 1px solid #000;
  }
  .terminal .chrome span {
    width: 10px; height: 10px; border-radius: 50%;
    border: 1px solid #000; background: #fff;
  }
  .terminal .chrome .title {
    width: auto; height: auto; border: 0;
    margin-left: auto; color: #000; font-size: 11px;
  }
  .terminal .body { padding: 14px 18px; }
  .terminal .prompt { color: #000; font-weight: 700; }
  .terminal .user-input { color: #000; font-weight: 600; text-decoration: underline; }
  .terminal .out { color: #000; }
  .terminal .json { color: #000; font-style: italic; }
  .terminal .ok  { color: #000; font-weight: 700; }
  .terminal .err { color: #000; font-weight: 700; text-decoration: underline; }
  .terminal .spawn { color: #000; font-weight: 700; }

  /* SVG: line-art only — strokes, no fills, all black */
  svg .stroke { stroke: #000; stroke-width: 1.5; fill: none; }
  svg .stroke-accent { stroke: #000; stroke-width: 2; fill: none; }
  svg .stroke-accent-2 { stroke: #000; stroke-width: 2; fill: none; stroke-dasharray: 4 3; }
  svg .fill-surface { fill: #fff; stroke: #000; stroke-width: 1.5; }
  svg .fill-bg { fill: #fff; stroke: #000; stroke-width: 1; }
  svg text { fill: #000; font-family: 'Inter', sans-serif; font-size: 14px; }
  svg text.label { font-family: 'JetBrains Mono', monospace; font-size: 12px; fill: #000; }
  svg text.label-accent { fill: #000; font-weight: 600; }
  svg text.title { font-size: 15px; font-weight: 700; fill: #000; }

  .chip {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    padding: 3px 10px;
    border-radius: 0;
    background: #fff;
    color: #000;
    border: 1px solid #000;
    letter-spacing: 0.04em;
    font-weight: 600;
  }
  .chip.illustrative::before { content: '⚠ '; }

  .metric {
    background: #fff;
    border: 1px solid #000;
    border-radius: 0;
    padding: 18px;
    text-align: center;
  }
  .metric .num {
    font-size: 34px;
    font-weight: 700;
    color: #000;
    font-family: 'JetBrains Mono', monospace;
    line-height: 1;
    margin-bottom: 6px;
  }
  .metric .label {
    font-size: 11px;
    color: #000;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 600;
  }

  .callout {
    background: #fff;
    border-left: 3px solid #000;
    border-top: 1px solid #000;
    border-bottom: 1px solid #000;
    border-right: 1px solid #000;
    padding: 16px 22px;
    border-radius: 0;
    font-size: 15px;
    color: #000;
  }
  .callout strong { color: #000; font-weight: 700; }
  .callout::before { content: '▶ '; font-weight: 700; }
  .callout.warn::before { content: '⚠ '; }

  @media print {
    body {
      scroll-snap-type: none;
      height: auto;
      overflow: visible;
    }
    .slide {
      page-break-after: always;
      /* DO NOT page-break-inside: avoid — let oversized slides flow to a
         second page rather than clip content. Each slide still starts a new page. */
      min-height: auto;
      height: auto;
      border-bottom: none;
      padding: 24px 32px;
      /* Tighter typography in print */
      font-size: 12px;
    }
    .footer {
      position: static;
      margin-top: 16px;
      padding-top: 8px;
      font-size: 10px;
    }
    .cover h1 { font-size: 56px; margin-bottom: 24px; }
    .cover .tagline { font-size: 20px; margin-bottom: 24px; }
    .slide h2 { font-size: 26px; margin-bottom: 10px; }
    .slide .lede { font-size: 16px; margin-bottom: 20px; }
    .slide .eyebrow { font-size: 11px; margin-bottom: 8px; }
    .divider h2 { font-size: 42px; }
    .divider .section-tagline { font-size: 18px; }
    .content { gap: 16px; }
    .row { gap: 20px; }
    .grid-2 { gap: 18px; }
    .grid-3 { gap: 14px; }
    .card { padding: 14px; }
    .card h3 { font-size: 14px; }
    .card p { font-size: 12px; line-height: 1.45; }
    pre {
      font-size: 10.5px;
      line-height: 1.5;
      padding: 12px 14px;
    }
    table { font-size: 11px; }
    th, td { padding: 7px 10px; }
    ul.bullets li { font-size: 13px; padding-left: 18px; }
    ul.bullets { gap: 8px; }
    .callout { font-size: 13px; padding: 12px 16px; }
    .metric { padding: 12px; }
    .metric .num { font-size: 26px; }
    .metric .label { font-size: 10px; }
    .terminal { font-size: 10.5px; }
    .terminal .body { padding: 12px 14px; }
    .terminal .chrome { padding: 6px 12px; }
    svg text { font-size: 12px; }
    svg text.title { font-size: 13px; }
    svg text.label { font-size: 10px; }
    @page { size: A4 landscape; margin: 12mm; }
  }
"""

def derive(name: str, css: str, title_suffix: str) -> None:
    """Write a variant file with the given style block."""
    raw_pre = pre
    # Replace the <title>
    raw_pre_new = re.sub(
        r"<title>.*?</title>",
        f"<title>SDD — Spec-Driven Development for Claude Code · {title_suffix}</title>",
        raw_pre,
        count=1,
    )
    out = raw_pre_new + "<style>" + css + "</style>" + post
    (HERE / f"presentation-{name}.html").write_text(out)
    print(f"wrote presentation-{name}.html")


derive("light", LIGHT_CSS, "Light")
derive("print", PRINT_CSS, "Print")
