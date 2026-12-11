#!/usr/bin/env python3
"""
selftest_gates.py — 게이트가 "정말" 잡는지 스스로 시험한다.

렌더 폴더를 임시로 복사한 뒤, 일부러 결함을 하나씩 만들고 해당 게이트가 FAIL 하는지 본다.
검사기가 아무것도 안 보고 PASS 만 찍는 상태(거짓 통과)를 막는 장치다.

    python3 scripts/selftest_gates.py --dir ../../deliverables/archive-tools-6-campaign
    python3 scripts/selftest_gates.py --dir out --keep   # 실패 폴더를 남긴다

케이스
  overlap  글자 박스를 오브젝트 위로 옮김      → G6 FAIL
  contrast 글자색을 옅은 회색으로              → G3 FAIL
  safe     글자 박스를 캔버스 밖으로           → G2 FAIL
  geometry 사진 밴드 시작점을 위로 올림        → G9 FAIL
  count    슬라이드 PNG 하나 삭제              → G1 FAIL
  palette  브랜드 컬러 점유를 0으로(픽셀 덮기)  → G8 FAIL

종료 코드: 모든 케이스가 기대대로 FAIL 하면 0, 아니면 1.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "check_brand_campaign.py")


def load(folder: Path) -> dict:
    return json.loads((folder / "layout.json").read_text(encoding="utf-8"))


def save(folder: Path, layout: dict) -> None:
    (folder / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding="utf-8")


def run_checker(folder: Path) -> dict:
    subprocess.run([sys.executable, CHECKER, "--dir", str(folder)],
                   capture_output=True, text=True)
    return json.loads((folder / "gate_report.json").read_text(encoding="utf-8"))["gates"]


def first_card(layout: dict, pred=None) -> dict:
    for c in layout["cards"]:
        if pred is None or pred(c):
            return c
    raise RuntimeError("조건에 맞는 카드가 없습니다")


# ------------------------------------------------------------------ cases
def case_overlap(folder: Path) -> None:
    lay = load(folder)
    card = first_card(lay, lambda c: c.get("subjects"))
    subject = next(s for s in card["subjects"] if s.get("kind") != "icon")
    t = next(t for t in card["texts"] if t.get("role") == "headline")
    w, h = t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]
    cx = (subject["box"][0] + subject["box"][2]) // 2
    cy = (subject["box"][1] + subject["box"][3]) // 2
    t["box"] = [cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2]
    save(folder, lay)


def case_contrast(folder: Path) -> None:
    lay = load(folder)
    for card in lay["cards"]:
        for t in card.get("texts", []):
            if t.get("role") == "headline":
                t["color"] = "#DEDEDE"
    save(folder, lay)


def case_safe(folder: Path) -> None:
    lay = load(folder)
    card = first_card(lay)
    t = next(t for t in card["texts"] if t.get("role") == "headline")
    w = t["box"][2] - t["box"][0]
    t["box"] = [10, t["box"][1], 10 + w, t["box"][3]]
    save(folder, lay)


def case_geometry(folder: Path) -> None:
    lay = load(folder)
    card = first_card(lay, lambda c: "photo_band" in c.get("geometry", {}))
    card["geometry"]["photo_band"]["y"] = 60
    save(folder, lay)


def case_count(folder: Path) -> None:
    pngs = sorted(folder.glob("slide_*.png"))
    if pngs:
        pngs[-1].unlink()


def case_palette(folder: Path) -> None:
    lay = load(folder)
    brand = lay["palette"]["brand"]
    rgb = tuple(int(brand.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    target = first_card(lay)["file"]
    img = Image.open(folder / target).convert("RGB")
    arr = np.asarray(img).astype(np.int16)
    mask = np.abs(arr - np.array(rgb, dtype=np.int16)).max(axis=2) <= 26
    arr[mask] = [255, 255, 255]
    Image.fromarray(arr.astype(np.uint8)).save(folder / target)


CASES = [
    ("overlap", case_overlap, "G6 겹침"),
    ("contrast", case_contrast, "G3 텍스트 대비(WCAG)"),
    ("safe", case_safe, "G2 안전영역·텍스트 잘림"),
    ("geometry", case_geometry, "G9 지오메트리"),
    ("count", case_count, "G1 포맷·장수·해상도"),
    ("palette", case_palette, "G8 팔레트·브랜드 컬러"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description="게이트 자체 시험")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--keep", action="store_true", help="실패 폴더를 남긴다")
    args = ap.parse_args()

    src = Path(args.dir).resolve()
    if not (src / "layout.json").exists():
        sys.exit(f"[오류] layout.json 이 없습니다: {src}")
    base = load(src)
    rows, bad = [], 0
    work = Path(tempfile.mkdtemp(prefix="bc-selftest-"))
    try:
        for name, fn, gate in CASES:
            folder = work / name
            shutil.copytree(src, folder)
            fn(folder)
            gates = run_checker(folder)
            got = gates.get(gate, {})
            ok = not got.get("pass", True)
            rows.append((name, gate, "FAIL(정상)" if ok else "PASS(문제)", got.get("detail", "")[:60]))
            bad += 0 if ok else 1
            if ok and not args.keep:
                shutil.rmtree(folder, ignore_errors=True)
    finally:
        if not args.keep:
            for p in work.iterdir():
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
            shutil.rmtree(work, ignore_errors=True)

    print(f"{'케이스':<10} {'게이트':<22} {'결과':<12} 근거")
    for r in rows:
        print(f"{r[0]:<10} {r[1]:<22} {r[2]:<12} {r[3]}")
    print(f"\n[{'PASS' if bad == 0 else 'FAIL'}] {len(rows) - bad}/{len(rows)} 케이스가 기대대로 FAIL")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
