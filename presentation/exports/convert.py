"""Convert presentation-{dark,light,print}.html into .pptx and .pdf.

Strategy:
- For PPTX: inject CSS forcing each .slide to exactly 1920x1080, drive headless
  Chrome to take one full-page screenshot, slice into 31 per-slide PNGs, then
  assemble a 16:9 python-pptx deck with each PNG as a full-bleed image.
- For PDF: inject @page CSS sized to 1920x1080 and use Chrome --print-to-pdf.
  The 'print' variant already has @page A4 landscape, so we let it use its own.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Emu

HERE = Path(__file__).parent
SRC = HERE.parent
TMP = HERE / "tmp"
TMP.mkdir(parents=True, exist_ok=True)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SLIDE_W = 1920
SLIDE_H = 1080
N_SLIDES = 31

# CSS injected for screenshot capture — forces every slide to exactly 1080px
# tall, disables scroll-snap (irrelevant in headless), removes the border that
# would otherwise add 1px between slices.
SHOT_CSS = """
html, body { height: auto !important; overflow: visible !important;
             scroll-snap-type: none !important; }
.slide { min-height: %dpx !important; height: %dpx !important;
         max-height: %dpx !important; overflow: hidden !important;
         border-bottom: none !important; scroll-snap-align: none !important;
         page-break-after: always; }
""" % (SLIDE_H, SLIDE_H, SLIDE_H)

# CSS injected for PDF rendering of dark/light variants — page size matches
# 16:9 viewport so slides land one-per-page.
PDF_CSS_SCREEN = """
@page { size: %dpx %dpx; margin: 0; }
html, body { height: auto !important; overflow: visible !important;
             scroll-snap-type: none !important; }
.slide { min-height: %dpx !important; height: %dpx !important;
         max-height: %dpx !important; overflow: hidden !important;
         border-bottom: none !important; page-break-after: always;
         break-after: page; }
.slide:last-child { page-break-after: auto; }
""" % (SLIDE_W, SLIDE_H, SLIDE_H, SLIDE_H, SLIDE_H)


def inject_css(src_html: Path, extra_css: str, out_html: Path) -> None:
    """Append extra_css inside the last </style> tag of src_html and write out."""
    text = src_html.read_text(encoding="utf-8")
    # Insert extra_css right before the closing </style>
    new_text, n = re.subn(
        r"</style>",
        extra_css + "\n</style>",
        text,
        count=1,
    )
    if n == 0:
        raise RuntimeError(f"no </style> found in {src_html}")
    out_html.write_text(new_text, encoding="utf-8")


def chrome_screenshot(html_path: Path, out_png: Path,
                       width: int = SLIDE_W, height: int = SLIDE_H) -> None:
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-sandbox",
        "--force-device-scale-factor=1",
        f"--window-size={width},{height}",
        f"--screenshot={out_png}",
        "--virtual-time-budget=10000",
        "--run-all-compositor-stages-before-draw",
        f"file://{html_path.resolve()}",
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def chrome_pdf(html_path: Path, out_pdf: Path) -> None:
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--virtual-time-budget=10000",
        "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={out_pdf}",
        f"file://{html_path.resolve()}",
    ]
    subprocess.run(cmd, check=True, capture_output=True)


SLIDE_RE = re.compile(
    r'<section class="slide[^"]*"[^>]*>.*?</section>', re.DOTALL,
)


def split_into_per_slide_html(src_html: Path, out_dir: Path,
                                extra_css: str) -> list[Path]:
    """Write one HTML file per slide. Each file is the original page with all
    other slides removed and forced to a single 1920x1080 viewport."""
    text = src_html.read_text(encoding="utf-8")
    matches = list(SLIDE_RE.finditer(text))
    if len(matches) != N_SLIDES:
        raise RuntimeError(
            f"expected {N_SLIDES} slides in {src_html}, found {len(matches)}"
        )
    # Inject extra_css into the <style> block.
    text_with_css, n = re.subn(
        r"</style>", extra_css + "\n</style>", text, count=1,
    )
    assert n == 1
    # Recompute slide positions inside text_with_css.
    matches = list(SLIDE_RE.finditer(text_with_css))

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, m in enumerate(matches):
        only_this = (
            text_with_css[: matches[0].start()]
            + m.group(0)
            + text_with_css[matches[-1].end():]
        )
        p = out_dir / f"slide-{i+1:02d}.html"
        p.write_text(only_this, encoding="utf-8")
        paths.append(p)
    return paths


def slice_screenshot(png_path: Path, out_dir: Path) -> list[Path]:
    img = Image.open(png_path)
    w, h = img.size
    # img should be SLIDE_W x (N_SLIDES * SLIDE_H), but tolerate slight diffs
    # (e.g. Chrome reports actual content height). Snap to nearest slide.
    expected_h = N_SLIDES * SLIDE_H
    if abs(h - expected_h) > 50:
        print(f"  warn: screenshot is {w}x{h}, expected {SLIDE_W}x{expected_h}")
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(N_SLIDES):
        top = i * SLIDE_H
        bot = top + SLIDE_H
        if bot > h:
            bot = h
        crop = img.crop((0, top, w, bot))
        # Ensure exactly SLIDE_W x SLIDE_H (pad with whatever the last row is)
        if crop.size != (SLIDE_W, SLIDE_H):
            canvas = Image.new("RGB", (SLIDE_W, SLIDE_H), (255, 255, 255))
            canvas.paste(crop, (0, 0))
            crop = canvas
        p = out_dir / f"slide-{i+1:02d}.png"
        crop.convert("RGB").save(p, "PNG", optimize=True)
        paths.append(p)
    return paths


def build_pptx(slide_pngs: list[Path], out_pptx: Path) -> None:
    prs = Presentation()
    # 16:9 at standard PowerPoint scale: 13.333" x 7.5"
    prs.slide_width = Emu(12192000)   # 13.333"
    prs.slide_height = Emu(6858000)   # 7.5"
    blank = prs.slide_layouts[6]  # blank layout
    for png in slide_pngs:
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(
            str(png), 0, 0, width=prs.slide_width, height=prs.slide_height,
        )
    prs.save(str(out_pptx))


def process(variant: str) -> None:
    print(f"\n=== {variant} ===")
    src_html = SRC / f"presentation-{variant}.html"
    if not src_html.exists():
        print(f"  skip: {src_html} missing")
        return

    out_pptx = HERE / f"presentation-{variant}.pptx"
    out_pdf = HERE / f"presentation-{variant}.pdf"

    # ── per-slide HTML → per-slide PNG → pptx ─────────────────────────────
    slide_html_dir = TMP / f"{variant}-html"
    if slide_html_dir.exists():
        shutil.rmtree(slide_html_dir)
    slide_dir = TMP / f"{variant}-slides"
    if slide_dir.exists():
        shutil.rmtree(slide_dir)
    slide_dir.mkdir(parents=True, exist_ok=True)
    print(f"  splitting into {N_SLIDES} per-slide HTML files…")
    html_paths = split_into_per_slide_html(src_html, slide_html_dir, SHOT_CSS)
    print(f"  capturing {N_SLIDES} slide screenshots…")
    pngs = []
    for i, hp in enumerate(html_paths):
        out_png = slide_dir / f"slide-{i+1:02d}.png"
        chrome_screenshot(hp, out_png)
        # Some PNGs may render slightly off-size; normalize to 1920x1080.
        img = Image.open(out_png).convert("RGB")
        if img.size != (SLIDE_W, SLIDE_H):
            canvas = Image.new("RGB", (SLIDE_W, SLIDE_H), (255, 255, 255))
            canvas.paste(img.crop((0, 0, min(img.width, SLIDE_W),
                                    min(img.height, SLIDE_H))), (0, 0))
            canvas.save(out_png, "PNG", optimize=True)
        pngs.append(out_png)
    print(f"  building {out_pptx.name}…")
    build_pptx(pngs, out_pptx)

    # ── pdf ───────────────────────────────────────────────────────────────
    if variant == "print":
        # Use the print variant's own @page rules.
        pdf_src = src_html
    else:
        pdf_html = TMP / f"{variant}-pdf.html"
        inject_css(src_html, PDF_CSS_SCREEN, pdf_html)
        pdf_src = pdf_html
    print(f"  building {out_pdf.name}…")
    chrome_pdf(pdf_src, out_pdf)


def main() -> None:
    if not os.path.exists(CHROME):
        sys.exit(f"Chrome not found at {CHROME}")
    for variant in ("dark", "light", "print"):
        process(variant)
    print("\ndone. outputs in", HERE)


if __name__ == "__main__":
    main()
