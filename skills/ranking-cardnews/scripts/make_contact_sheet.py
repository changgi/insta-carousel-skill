#!/usr/bin/env python3
"""
make_contact_sheet.py — 렌더된 슬라이드를 한 장의 contact sheet(JPG)로 묶는다.

    python3 make_contact_sheet.py --dir ./out [--out ./out/contact_sheet.jpg] [--cols 4]
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rc_core as rc  # noqa: E402


def collect_slides(out_dir: str) -> list[str]:
    files = sorted(glob.glob(os.path.join(out_dir, "slide_*.png")))
    if not files:
        raise SystemExit(f"슬라이드 PNG 가 없습니다: {out_dir}")
    return files


def build(out_dir: str, dest: str | None = None, cols: int = 4, thumb_w: int = 420) -> str:
    files = collect_slides(out_dir)
    probe = Image.open(files[0])
    aspect = probe.height / probe.width
    thumb_h = round(thumb_w * aspect)
    gap, pad, label_h = 18, 34, 34
    rows = (len(files) + cols - 1) // cols
    W = pad * 2 + cols * thumb_w + (cols - 1) * gap
    H = pad * 2 + rows * (thumb_h + label_h) + (rows - 1) * gap + 46
    sheet = Image.new("RGB", (W, H), (14, 15, 19))
    d = ImageDraw.Draw(sheet)
    try:
        f_head = rc.load_font("black", 30)
        f_lab = rc.load_font("bold", 20)
    except Exception:
        f_head = f_lab = ImageFont.load_default()

    title = os.path.basename(os.path.normpath(out_dir))
    d.text((pad, pad - 6), f"{title} · {len(files)}장 · contact sheet", font=f_head, fill=(245, 246, 250))
    top = pad + 46
    for i, path in enumerate(files):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + gap)
        y = top + r * (thumb_h + label_h + gap)
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(48, 52, 62), width=2)
        name = os.path.basename(path).replace(".png", "")
        d.text((x + 2, y + thumb_h + 6), name, font=f_lab, fill=(198, 203, 214))
    dest = dest or os.path.join(out_dir, "contact_sheet.jpg")
    sheet.save(dest, quality=92, optimize=True)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description="contact sheet 생성")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cols", type=int, default=4)
    args = ap.parse_args()
    print("[contact-sheet]", build(args.dir, args.out, args.cols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
