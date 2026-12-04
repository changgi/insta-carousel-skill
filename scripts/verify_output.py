#!/usr/bin/env python3
"""납품 폴더 검증 — 1080×1080 규격·장수·빈 카드·중복까지 한 번에 확인.

렌더 후 육안 검수(Read) 전에 기계적으로 걸러낼 수 있는 결함을 잡는다.

사용:
    python scripts/verify_output.py docs/preview/png --expect 8
    python scripts/verify_output.py out/png --size 1080x1350 --json report.json

검사 항목:
  1. PNG 개수 == --expect (없으면 6~10장 권장 범위로 경고)
  2. 모든 PNG가 정확히 WxH (기본 1080x1080)
  3. 파일 크기가 비정상적으로 작지 않은지(빈 카드·로딩 실패 의심)
  4. 단색에 가까운 카드(이미지 로딩 실패·빈 카드) 탐지
  5. 서로 완전히 같은 카드(복붙 실수) 탐지
  6. caption.txt / sources.txt 동반 여부
종료코드 0 = 통과(경고 포함), 1 = 실패.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    from PIL import Image
except ImportError:
    sys.exit("[오류] Pillow가 필요합니다: pip install pillow")


def human(n: int) -> str:
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1048576:.1f} MB"


def main():
    ap = argparse.ArgumentParser(description="캐러셀 PNG 납품 검증")
    ap.add_argument("folder", help="PNG 폴더 (예: out/png)")
    ap.add_argument("--expect", type=int, default=None, help="기대 장수")
    ap.add_argument("--size", default="1080x1080")
    ap.add_argument("--json", default=None, help="검증 결과를 JSON으로 저장")
    args = ap.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        sys.exit(f"[오류] 폴더가 없습니다: {folder}")
    w, h = (int(x) for x in args.size.lower().split("x"))
    pngs = sorted(folder.glob("*.png"))

    errors, warns, rows = [], [], []
    if not pngs:
        errors.append(f"{folder} 안에 PNG가 없습니다")
    if args.expect is not None and len(pngs) != args.expect:
        errors.append(f"장수 불일치 — 기대 {args.expect}장, 실제 {len(pngs)}장")
    elif args.expect is None and not (6 <= len(pngs) <= 10):
        warns.append(f"카드 {len(pngs)}장 — 인스타 캐러셀은 6~10장이 표준입니다")

    seen = {}
    for p in pngs:
        size = p.stat().st_size
        im = Image.open(p)
        iw, ih = im.size
        status = "OK"
        detail = f"{iw}x{ih} · {human(size)}"
        if (iw, ih) != (w, h):
            status = "크기불일치"
            errors.append(f"{p.name}: {iw}x{ih} — {w}x{h}여야 합니다")
        elif size < 20_000:
            status = "용량의심"
            warns.append(f"{p.name}: {human(size)} — 빈 카드·이미지 로딩 실패 의심")
        # 단색 카드 탐지 (축소 후 색 분산)
        small = im.convert("RGB").resize((32, 32))
        px = list(small.getdata())
        uniq = len(set(px))
        if uniq < 12:
            status = "단색"
            warns.append(f"{p.name}: 색상 {uniq}종 — 단색 카드(내용 없음) 의심")
        # 중복 탐지
        digest = hashlib.md5(p.read_bytes()).hexdigest()
        if digest in seen:
            warns.append(f"{p.name}: {seen[digest]}와 완전히 동일한 이미지")
        else:
            seen[digest] = p.name
        rows.append({"file": p.name, "status": status, "detail": detail})

    # 동반 파일
    for name in ("caption.txt", "sources.txt"):
        if not (folder.parent / name).exists() and not (folder / name).exists():
            warns.append(f"{name} 없음 — 납품물에는 캡션과 출처 대장이 함께 가야 합니다")

    print(f"검증: {folder}  ({len(pngs)}장, 기준 {w}x{h})")
    for r in rows:
        print(f"  {r['file']:<16} {r['status']:<8} {r['detail']}")
    for wmsg in warns:
        print(f"  ⚠  {wmsg}")
    for e in errors:
        print(f"  ✖  {e}")
    print("  ✔  규격 검증 통과" if not errors and not warns else
          ("  ✖  실패 — 위 오류를 고치세요" if errors else "  ✔  통과 (경고 확인)"))

    if args.json:
        Path(args.json).write_text(
            json.dumps({"folder": str(folder), "expected": args.expect, "size": args.size,
                        "rows": rows, "warnings": warns, "errors": errors},
                       ensure_ascii=False, indent=2), encoding="utf-8")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
