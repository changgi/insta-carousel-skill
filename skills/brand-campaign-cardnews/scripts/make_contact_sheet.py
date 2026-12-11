#!/usr/bin/env python3
"""
make_contact_sheet.py — 렌더된 카드를 한 장의 contact sheet(JPG)로 묶는다.

    python3 make_contact_sheet.py --dir ./out [--out ./out/contact_sheet.jpg] [--cols 3]

검수용이다. 카드 배경이 흰색이므로 시트 바탕도 흰색으로 두고, 카드 사이에 얇은
회색 선을 넣어 경계가 사라지지 않게 한다.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc_core as core  # noqa: E402


def build(out_dir: str, dest: str | None = None, cols: int = 3, thumb_w: int = 420) -> str:
    files = sorted(glob.glob(os.path.join(out_dir, "slide_*.png")))
    if not files:
        raise SystemExit(f"슬라이드 PNG 가 없습니다: {out_dir}")
    with Image.open(files[0]) as probe:
        aspect = probe.height / probe.width
    thumb_h = round(thumb_w * aspect)
    gap, pad, label_h = 16, 30, 30
    rows = (len(files) + cols - 1) // cols
    W = pad * 2 + cols * thumb_w + (cols - 1) * gap
    H = pad * 2 + 40 + rows * (thumb_h + label_h) + (rows - 1) * gap
    sheet = Image.new("RGB", (W, H), (248, 248, 249))
    d = ImageDraw.Draw(sheet)
    try:
        f_head = core.load_font("black", 28)
        f_lab = core.load_font("bold", 19)
    except Exception:
        f_head = f_lab = ImageFont.load_default()

    title = os.path.basename(os.path.normpath(out_dir))
    d.text((pad, pad - 4), f"{title} · {len(files)}장 · contact sheet", font=f_head, fill=(11, 11, 12))
    top = pad + 40
    for i, path in enumerate(files):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + gap)
        y = top + r * (thumb_h + label_h + gap)
        with Image.open(path) as im:
            sheet.paste(im.convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS), (x, y))
        d.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(214, 216, 222), width=2)
        name = os.path.basename(path).replace(".png", "")
        d.text((x + 2, y + thumb_h + 5), name, font=f_lab, fill=(72, 75, 84))
    dest = dest or os.path.join(out_dir, "contact_sheet.jpg")
    sheet.save(dest, quality=92, optimize=True)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description="contact sheet 생성")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cols", type=int, default=3)
    args = ap.parse_args()
    print("[contact-sheet]", build(args.dir, args.out, args.cols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
