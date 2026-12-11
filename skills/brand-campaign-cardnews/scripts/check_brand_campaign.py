#!/usr/bin/env python3
"""
check_brand_campaign.py — 브랜드キャンペーン 카드뉴스 품질 게이트 (자동 audit).

render_brand_campaign.py 가 남긴 layout.json(좌표·색·기록 계약서)와 실제 PNG 를
대조해 11개 관문을 판정한다.

  G1  포맷·장수·해상도·파일           G7  글꼴 글리프 완비(두부 0)
  G2  안전영역·텍스트 잘림/덮임        G8  팔레트·브랜드 컬러 일관성
  G3  텍스트 대비(WCAG)               G9  지오메트리(사진 밴드·거터·세포 크기)
  G4  누끼 알파·경계                  G10 캡션 5요소
  G5  바닥/드롭 그림자                G11 컨택트시트
  G6  겹침(텍스트↔텍스트, 텍스트↔오브젝트)

사용:
    python3 scripts/check_brand_campaign.py --dir ../../deliverables/<name>
    python3 scripts/check_brand_campaign.py --dir out --min-contrast 4.5
    python3 scripts/check_brand_campaign.py --dir out --allow-soft   # 대비 경고를 통과로

종료 코드: 모두 통과면 0, 하나라도 FAIL 이면 1 (하네스가 이 코드로 멈춘다).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc_core as core  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WHITE_MIN = 248.0
WHITE_STD_MAX = 7.0
GATE_NAMES = {
    "G1": "G1 포맷·장수·해상도",
    "G2": "G2 안전영역·텍스트 잘림",
    "G3": "G3 텍스트 대비(WCAG)",
    "G4": "G4 누끼 알파·경계",
    "G5": "G5 그림자",
    "G6": "G6 겹침",
    "G7": "G7 글꼴 글리프",
    "G8": "G8 팔레트·브랜드 컬러",
    "G9": "G9 지오메트리",
    "G10": "G10 캡션",
    "G11": "G11 컨택트시트",
}


# ------------------------------------------------------------------ helpers
def luma(arr: np.ndarray) -> np.ndarray:
    a = arr[..., :3].astype(np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def box_ring(arr: np.ndarray, box, width: int = 3) -> np.ndarray:
    """박스 테두리 고리 픽셀 — 글자 바로 바깥의 '배경'을 재는 데 쓴다."""
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(arr.shape[1], x1), min(arr.shape[0], y1)
    if x1 <= x0 or y1 <= y0:
        return arr[0:1, 0:1]
    ring = np.concatenate([
        arr[y0:min(y1, y0 + width), x0:x1].reshape(-1, arr.shape[2]),
        arr[max(y0, y1 - width):y1, x0:x1].reshape(-1, arr.shape[2]),
        arr[y0:y1, x0:min(x1, x0 + width)].reshape(-1, arr.shape[2]),
        arr[y0:y1, max(x0, x1 - width):x1].reshape(-1, arr.shape[2]),
    ])
    return ring if len(ring) else arr[0:1, 0:1]


def modal_color(ring: np.ndarray) -> np.ndarray:
    """고리 픽셀의 대표(중앙값) 색 — 배경 추정."""
    return np.median(ring[:, :3], axis=0)


def coverage(arr: np.ndarray, box, bg: np.ndarray, tol: int = 40) -> float:
    """박스 안에서 배경색과 다른 픽셀 비율(잉크가 실제로 찍혔는지)."""
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(arr.shape[1], x1), min(arr.shape[0], y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    patch = arr[y0:y1, x0:x1, :3].astype(np.int16)
    diff = np.abs(patch - bg.reshape(1, 1, 3)).max(axis=2)
    return float((diff > tol).mean())


def white_region(arr: np.ndarray, y0: int, y1: int) -> tuple[float, float]:
    """밴드의 (배경 흰색 비율, 흰 픽셀의 표준편차) — 글자가 있어도 배경을 잰다."""
    band = arr[max(0, y0):max(1, y1), :, :3]
    if band.size == 0:
        return 0.0, 999.0
    l = luma(band)
    share = float((l >= WHITE_MIN).mean())
    whites = l[l >= WHITE_MIN]
    std = float(whites.std()) if whites.size else 999.0
    return share, std


def intersect(a, b) -> int:
    x = min(a[2], b[2]) - max(a[0], b[0])
    y = min(a[3], b[3]) - max(a[1], b[1])
    return max(0, x) * max(0, y)


# ------------------------------------------------------------------- gates
def gate_format(layout: dict, pngs: dict) -> tuple[bool, str, dict]:
    W, H = layout["size"]
    bad = []
    for card in layout["cards"]:
        f = card.get("file")
        img = pngs.get(f)
        if img is None:
            bad.append(f"{f} 없음")
            continue
        if list(img.size) != [W, H]:
            bad.append(f"{f} {img.size} ≠ {W}×{H}")
        if card.get("type") not in ("cover_cutout", "showcase_pill", "split_photo", "grid_collage"):
            bad.append(f"{f} 알 수 없는 타입 {card.get('type')}")
    return (not bad), "; ".join(bad) or f"{len(layout['cards'])}장 · {W}×{H}", {"count": len(layout["cards"])}


def gate_safe_area(layout: dict, pngs: dict, arrs: dict) -> tuple[bool, str, dict]:
    W, H = layout["size"]
    m = layout.get("margin", 70)
    issues = []
    measured = {"min_margin": 9999, "min_ink_ratio": 9.0}
    for card in layout["cards"]:
        f = card["file"]
        arr = arrs.get(f)
        if arr is None:
            continue
        inner = arr[:, :, :3].astype(np.int16)
        for t in card.get("texts", []):
            b = t["box"]
            if b[0] < m - 3 or b[2] > W - m + 3:
                issues.append(f"{f} '{t['text'][:12]}' 좌우 여백 위반 ({b[0]},{b[2]})")
            if b[1] < 2 or b[3] > H - 2:
                issues.append(f"{f} '{t['text'][:12]}' 캔버스 밖 ({b[1]},{b[3]})")
            measured["min_margin"] = min(measured["min_margin"], b[0], W - b[2])
            # 실제 잉크가 찍혔는가(덮임·잘림) — 기대 잉크량의 65% 이상
            bg = modal_color(box_ring(arr, b))
            cov = coverage(arr, b, bg)
            area = max(1, (b[2] - b[0]) * (b[3] - b[1]))
            expected = float(t.get("ink_px", 0)) / area
            ratio = cov / expected if expected > 0.001 else 1.0
            measured["min_ink_ratio"] = min(measured["min_ink_ratio"], round(ratio, 3))
            if ratio < 0.65:
                issues.append(f"{f} '{t['text'][:12]}' 잉크 부족 {ratio:.2f}(가려졌거나 잘림)")
    return (not issues), "; ".join(issues[:6]) or f"최소 여백 {measured['min_margin']}px · 잉크 {measured['min_ink_ratio']}", measured


def gate_contrast(layout: dict, arrs: dict, min_ratio: float) -> tuple[bool, str, dict]:
    issues, worst = [], {"min": 99.0, "at": ""}
    for card in layout["cards"]:
        arr = arrs.get(card["file"])
        if arr is None:
            continue
        for t in card.get("texts", []):
            bg = modal_color(box_ring(arr, t["box"]))
            ratio = core.contrast_ratio(core.hex2rgb(t["color"]), bg)
            # 표시용 큰 글자는 WCAG 대형(3.0) 기준, 그 외 4.5
            need = 3.0 if t.get("size", 0) >= 90 else min_ratio
            if ratio < worst["min"]:
                worst = {"min": round(ratio, 2), "at": f"{card['file']} '{t['text'][:14]}'" ,
                         "size": t.get("size")}
            if ratio < need:
                issues.append(f"{card['file']} '{t['text'][:14]}' {ratio:.2f}:1 < {need} ({core.rgb2hex(bg)})")
    return (not issues), "; ".join(issues[:5]) or f"최소 {worst['min']}:1 ({worst['at']})", worst


def gate_cutout(layout: dict) -> tuple[bool, str, dict]:
    issues, checked = [], 0
    for card in layout["cards"]:
        for s in card.get("subjects", []):
            if not s.get("alpha") or s.get("kind") == "icon":
                continue
            if s.get("kind") == "cutout" and not s.get("src"):
                issues.append(f"{card['file']} 누끼 출처 없음")
            a = s["alpha"]
            checked += 1
            if s.get("kind") == "cutout":
                # 실제 사진 누끼는 바운딩 박스 안에 투명 여백(빈 모서리)이 있어야 한다
                if not (0.10 <= a["opaque"] <= 0.95):
                    issues.append(f"{card['file']} 누끼 불투명 비율 {a['opaque']} (0.10~0.95)")
                if a["clear"] < 0.002:
                    issues.append(f"{card['file']} 누끼에 투명 여백 없음(사각 사진?)")
            w, h = a.get("size", [1, 1])
            perimeter = 2 * (w + h)
            # 실제 누끼(사진)는 넓은 페더, 절차 생성 오브젝트는 계단 없는 안티에일리어싱이면 통과
            need = 0.20 if s.get("kind") == "cutout" else 0.02
            if a.get("soft_px", 0) < need * perimeter:
                issues.append(f"{card['file']} {s.get('kind')} 경계 페더 부족"
                              f"({a.get('soft_px', 0)} < {int(need * perimeter)})")
    return (not issues), "; ".join(issues[:5]) or f"오브젝트 {checked}개 알파·페더 정상", {"checked": checked}


def gate_shadow(layout: dict, arrs: dict) -> tuple[bool, str, dict]:
    issues, checked, worst = [], 0, 0.0
    for card in layout["cards"]:
        arr = arrs.get(card["file"])
        if arr is None:
            continue
        subjects = [s for s in card.get("subjects", []) if s.get("kind") != "icon"]
        if not subjects:
            continue
        shadows = [s for s in card.get("shadows", []) if s.get("kind") in ("floor", "drop", "cluster_floor")]
        if not shadows:
            issues.append(f"{card['file']} 그림자 레이어 없음")
            continue
        arr_l = luma(arr).astype(np.float32)
        for sh in shadows:
            x0, y0, x1, y1 = [int(v) for v in sh["box"]]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(arr.shape[1], x1), min(arr.shape[0], y1)
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue
            patch = arr_l[y0:y1, x0:x1]
            drop = float(np.percentile(patch, 2) / 255.0)
            worst = max(worst, 1 - drop)
            checked += 1
            if drop > 0.985:
                issues.append(f"{card['file']} 그림자가 배경과 구분 안 됨")
    return (not issues), "; ".join(issues[:4]) or f"그림자 {checked}개 확인(최대 농도 {worst:.2f})", {"checked": checked}


def gate_overlap(layout: dict) -> tuple[bool, str, dict]:
    issues, pairs = [], 0
    for card in layout["cards"]:
        texts = [t for t in card.get("texts", []) if t.get("box")]
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = texts[i]["box"], texts[j]["box"]
                ov = intersect(a, b)
                if ov > 6:
                    areas = max(1, (a[2] - a[0]) * (a[3] - a[1]))
                    frac = ov / areas
                    if frac > 0.02:
                        issues.append(f"{card['file']} 글자 겹침 '{texts[i]['text'][:8]}'×'{texts[j]['text'][:8]}' {frac:.0%}")
        for t in texts:
            for s in card.get("subjects", []):
                if s.get("kind") == "icon":
                    continue
                ov = intersect(t["box"], s["box"])
                area = max(1, (t["box"][2] - t["box"][0]) * (t["box"][3] - t["box"][1]))
                if ov / area > 0.01:
                    issues.append(f"{card['file']} 글자↔오브젝트 침범 '{t['text'][:10]}' {ov / area:.0%}")
                pairs += 1
    return (not issues), "; ".join(issues[:5]) or f"비교 {pairs}쌍 겹침 없음", {"pairs": pairs}


def gate_glyph(layout: dict) -> tuple[bool, str, dict]:
    issues, chars = [], 0
    for card in layout["cards"]:
        for t in card.get("texts", []):
            chars += len(t["text"])
            miss = core.missing_glyphs(t["text"])
            if miss:
                issues.append(f"{card['file']} '{''.join(miss)}' 글리프 없음")
            if t.get("ink_px", 1) <= 0:
                issues.append(f"{card['file']} '{t['text'][:10]}' 렌더 잉크 0")
    return (not issues), "; ".join(issues[:5]) or f"{chars}자 글리프 확인", {"chars": chars}


def gate_palette(layout: dict, arrs: dict) -> tuple[bool, str, dict]:
    pal = layout.get("palette", {})
    brand = core.hex2rgb(pal.get("brand", "#1F4ED8"))
    issues, mins = [], 1.0
    allowed = {pal.get("ink", "#0B0B0C"), pal.get("sub", "#55565C"), "#FFFFFF", "#ffffff"}
    for card in layout["cards"]:
        hl = card.get("geometry", {}).get("highlight", {}).get("color")
        if hl:
            allowed.add(hl)
        allowed.add(pal.get("brand"))
        arr = arrs.get(card["file"])
        if arr is None:
            continue
        diff = np.abs(arr[:, :, :3].astype(np.int16) - np.array(brand, dtype=np.int16)).max(axis=2)
        share = float((diff <= 26).mean())
        mins = min(mins, share)
        if share < 0.0003:
            issues.append(f"{card['file']} 브랜드 컬러 부족 {share:.3%}")
        for t in card.get("texts", []):
            if t["color"].upper() not in {c.upper() for c in allowed if c}:
                issues.append(f"{card['file']} 허용 밖 글자색 {t['color']}")
    return (not issues), "; ".join(issues[:5]) or f"브랜드 컬러 최소 점유 {mins:.2%}", {"brand_share_min": round(mins, 4)}


def gate_geometry(layout: dict, arrs: dict) -> tuple[bool, str, dict]:
    issues, measured = [], {}
    for card in layout["cards"]:
        arr = arrs.get(card["file"])
        if arr is None:
            continue
        g = card.get("geometry", {})
        H, W = arr.shape[:2]
        if "photo_band" in g:
            y = int(g["photo_band"]["y"])
            edge = luma(arr[y:min(H, y + 6), :, :3]).mean()
            share, std = white_region(arr, y + 2, H - 2)
            if edge < WHITE_MIN - 4:
                issues.append(f"{card['file']} 사진 경계에서 흰 여백이 시작되지 않음({edge:.0f})")
            if share < 0.5:
                issues.append(f"{card['file']} 캡션 밴드 흰 비율 {share:.0%} < 50%")
            ratio = g["photo_band"]["ratio"]
            if not (0.55 <= ratio <= 0.75):
                issues.append(f"{card['file']} 사진 밴드 비율 {ratio} (0.55~0.75)")
            measured[f"{card['file']}"] = {"band": y, "ratio": ratio, "white_share": round(share, 3)}
        if "grid" in g:
            gr = g["grid"]
            gh, gut, cw, ch = gr["height"], gr["gutter"], gr["cell"][0], gr["cell"][1]
            share, std = white_region(arr, gh + 2, H - 2)
            if share < 0.5 or std > WHITE_STD_MAX:
                issues.append(f"{card['file']} 캡션 밴드 흰 비율 {share:.0%}(표준편차 {std:.1f})")
            # 세로 거터(열 사이)
            gx = cw
            col = luma(arr[2:gh - 2, gx + 1:gx + max(2, gut - 1)])
            if col.size and col.mean() < WHITE_MIN - 4:
                issues.append(f"{card['file']} 세로 거터가 흰색이 아님({col.mean():.0f})")
            # 가로 거터(행 사이)
            gy = ch
            row = luma(arr[gy + 1:gy + max(2, gut - 1), 2:W - 2])
            if row.size and row.mean() < WHITE_MIN - 4:
                issues.append(f"{card['file']} 가로 거터가 흰색이 아님({row.mean():.0f})")
            # 세포가 비어 있지 않은가(단색 판떼기 방지)
            for i in range(gr["cols"] * gr["rows"]):
                cx = (i % gr["cols"]) * (cw + gut)
                cy = (i // gr["cols"]) * (ch + gut)
                cell = luma(arr[cy + 4:cy + ch - 4, cx + 4:cx + cw - 4])
                if cell.size and float(cell.std()) < 3.0:
                    issues.append(f"{card['file']} {i + 1}번 칸이 단색(사진 누락?)")
            measured[card["file"]] = {"grid_h": gh, "gutter": gut, "cell": [cw, ch],
                                      "white_share": round(share, 3)}
    return (not issues), "; ".join(issues[:6]) or f"밴드·거터·세포 {len(measured)}장 정상", measured


def gate_caption(folder: Path, layout: dict) -> tuple[bool, str, dict]:
    cap = folder / "caption.txt"
    if not cap.exists():
        return True, "캡션 없음(스펙에 caption 미지정)", {"skipped": True}
    text = cap.read_text(encoding="utf-8")
    issues = []
    tags = [t for t in text.split() if t.startswith("#")]
    if len(tags) < 5:
        issues.append(f"해시태그 {len(tags)}개 < 5")
    if len(text) > 2200:
        issues.append(f"{len(text)}자 > 2200")
    for need in ("▪️기간", "▪️링크", "▪️자료", "▪️글"):
        if need not in text:
            issues.append(f"{need} 없음")
    if "미지정" in text:
        issues.append("'미지정' 남음")
    return (not issues), "; ".join(issues[:5]) or f"{len(text)}자 · 해시태그 {len(tags)}", {"chars": len(text), "tags": len(tags)}


def gate_sheet(folder: Path) -> tuple[bool, str, dict]:
    sheet = folder / "contact_sheet.jpg"
    if not sheet.exists():
        return False, "contact_sheet.jpg 없음", {}
    with Image.open(sheet) as im:
        return True, f"JPEG {im.width}×{im.height}", {"size": [im.width, im.height]}


# --------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--min-contrast", type=float, default=4.5)
    ap.add_argument("--allow-soft", action="store_true", help="대비 실패를 통과로 처리")
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    folder = Path(args.dir).resolve()
    layout_path = folder / "layout.json"
    if not layout_path.exists():
        sys.exit(f"[오류] layout.json 이 없습니다: {layout_path} (렌더를 먼저 실행하세요)")
    layout = json.loads(layout_path.read_text(encoding="utf-8"))

    pngs, arrs = {}, {}
    for card in layout["cards"]:
        p = folder / card["file"]
        if p.exists():
            img = Image.open(p).convert("RGB")
            pngs[card["file"]] = img
            arrs[card["file"]] = np.asarray(img)

    results = {}
    def add(code, out, soft=False):
        ok, detail, data = out
        results[GATE_NAMES[code]] = {"pass": bool(ok) or soft, "detail": detail, "data": data,
                                     "warn": bool(soft and not ok)}

    add("G1", gate_format(layout, pngs))
    add("G2", gate_safe_area(layout, pngs, arrs))
    add("G3", gate_contrast(layout, arrs, args.min_contrast), soft=args.allow_soft)
    add("G4", gate_cutout(layout))
    add("G5", gate_shadow(layout, arrs))
    add("G6", gate_overlap(layout))
    add("G7", gate_glyph(layout))
    add("G8", gate_palette(layout, arrs))
    add("G9", gate_geometry(layout, arrs))
    add("G10", gate_caption(folder, layout))
    add("G11", gate_sheet(folder))

    passed = sum(1 for v in results.values() if v["pass"])
    total = len(results)
    overall = "PASS" if passed == total else "FAIL"
    report = {"folder": str(folder), "overall": overall, "passed": passed, "total": total,
              "gates": results, "size": layout.get("size"), "cards": len(layout["cards"])}
    out_path = Path(args.report) if args.report else folder / "gate_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"# 품질 게이트 리포트 — {folder.name}", "",
             f"**종합: {overall}** · {passed}/{total} 통과 · {layout.get('size')} · {report['cards']}장", "",
             "| 게이트 | 결과 | 근거 |", "|---|---|---|"]
    for name, v in results.items():
        mark = "PASS" if v["pass"] and not v.get("warn") else ("WARN" if v["pass"] else "FAIL")
        lines.append(f"| {name} | {mark} | {v['detail']} |")
    (folder / "GATE_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines[4:]))
    print(f"\n[{overall}] {passed}/{total} · {out_path}")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
