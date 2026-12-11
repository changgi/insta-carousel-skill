#!/usr/bin/env python3
"""Capture a phone-sized screenshot plus anchor boxes for guide card news.

The guide format explains a real product screen, so the deck needs two things
from the live site: a crisp phone screenshot and the normalised rectangle of
each UI element the callout should hug. This script produces both in one pass,
so callout coordinates are measured, never hand-typed.

Usage
-----
    python scripts/capture_ui.py \
        --url "https://example.com/app" \
        --out screens/studio.png \
        --wait-for ".lacuna-card" \
        --scroll-to "#lacuna" --offset 120 \
        --anchor ".lacuna-card=card" --anchor ".lacuna-note=note"

    # an element crop instead of a viewport window
    python scripts/capture_ui.py --url ... --out x.png --crop-selector "#notifications"

Writes `<out>.json` next to the PNG:
    {"url":…, "viewport":[390,844], "anchors":{"card":[x,y,w,h], …}}  # 0..1 of the image
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_LIB = Path("/workspace/.libs/chromerun")

# The Playwright driver inherits the environment when it starts, before any
# launch() call, so the browser's shared libraries must be on the path here.
if DEFAULT_LIB.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(DEFAULT_LIB) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )


def launch(p, headless=True):
    return p.chromium.launch(args=["--no-sandbox", "--hide-scrollbars", "--font-render-hinting=none"], headless=headless)


def main() -> int:
    ap = argparse.ArgumentParser(description="Capture phone screenshot + anchor boxes.")
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--width", type=int, default=390)
    ap.add_argument("--height", type=int, default=844)
    ap.add_argument("--dpr", type=int, default=2)
    ap.add_argument("--wait-for", default=None, help="CSS selector that must appear")
    ap.add_argument("--wait-ms", type=int, default=0, help="extra settle time")
    ap.add_argument("--scroll-to", default=None, help="CSS selector to scroll into view")
    ap.add_argument("--offset", type=int, default=120, help="pixels of context above scroll-to")
    ap.add_argument("--click", action="append", default=[], help="CSS selector to click (repeatable)")
    ap.add_argument("--crop-selector", default=None, help="screenshot this element instead of the viewport")
    ap.add_argument("--anchor", action="append", default=[], help="CSS selector=name (repeatable)")
    ap.add_argument("--settle", type=int, default=900)
    ap.add_argument("--hide", action="append", default=[], help="selector to hide before capture (cookie bars etc.)")
    ap.add_argument("--dark-status", action="store_true")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    anchors = {}
    for spec in args.anchor:
        if "=" not in spec:
            raise SystemExit(f"--anchor needs selector=name, got {spec!r}")
        sel, name = spec.rsplit("=", 1)
        anchors[name] = sel

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = launch(p)
        ctx = browser.new_context(viewport={"width": args.width, "height": args.height},
                                  device_scale_factor=args.dpr, is_mobile=True, has_touch=True,
                                  locale="ko-KR")
        page = ctx.new_page()
        page.goto(args.url, wait_until="domcontentloaded", timeout=45000)
        if args.wait_for:
            page.wait_for_selector(args.wait_for, timeout=30000)
        for sel in args.click:
            page.click(sel, timeout=10000)
        if args.scroll_to:
            page.evaluate(
                """([sel, off]) => { const el = document.querySelector(sel);
                     if (el) { const y = el.getBoundingClientRect().top + window.scrollY - off;
                               window.scrollTo(0, Math.max(0, y)); } }""",
                [args.scroll_to, args.offset],
            )
        # a second pass: late-loading content above the target shifts the page
        if args.scroll_to:
            page.wait_for_timeout(600)
            page.evaluate(
                """([sel, off]) => { const el = document.querySelector(sel);
                     if (el) { const y = el.getBoundingClientRect().top + window.scrollY - off;
                               window.scrollTo(0, Math.max(0, y)); } }""",
                [args.scroll_to, args.offset],
            )
            page.wait_for_timeout(250)
        for sel in args.hide:
            page.evaluate("(s) => document.querySelectorAll(s).forEach(e => e.style.visibility='hidden')", sel)
        page.wait_for_timeout(args.settle)

        boxes = {}
        for name, sel in anchors.items():
            rect = page.evaluate(
                """(sel) => { const el = document.querySelector(sel); if (!el) return null;
                     const r = el.getBoundingClientRect();
                     return [r.left, r.top, r.width, r.height]; }""",
                sel,
            )
            if rect is None:
                raise SystemExit(f"anchor selector not found: {sel}")
            boxes[name] = rect

        if args.crop_selector:
            el = page.query_selector(args.crop_selector)
            if el is None:
                raise SystemExit(f"crop selector not found: {args.crop_selector}")
            box = el.bounding_box()
            el.screenshot(path=str(args.out))
            origin = (box["x"], box["y"])
            size = (box["width"], box["height"])
        else:
            page.screenshot(path=str(args.out), full_page=False)
            origin = (0.0, 0.0)
            size = (float(args.width), float(args.height))

        norm = {}
        for name, (l, t, w, h) in boxes.items():
            x = (l - origin[0]) / size[0]
            y = (t - origin[1]) / size[1]
            norm[name] = [round(x, 4), round(y, 4), round(w / size[0], 4), round(h / size[1], 4)]

        meta = {"url": args.url, "viewport": [args.width, args.height],
                "image_px": [round(size[0] * args.dpr), round(size[1] * args.dpr)],
                "crop": bool(args.crop_selector), "anchors": norm}
        Path(str(args.out.with_suffix(".json"))).write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"shot {args.out} ({meta['image_px'][0]}x{meta['image_px'][1]})")
        for k, v in norm.items():
            print(f"  anchor {k:<12} x={v[0]:.3f} y={v[1]:.3f} w={v[2]:.3f} h={v[3]:.3f}")
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
