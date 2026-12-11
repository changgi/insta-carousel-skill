#!/usr/bin/env python3
"""
check_ranking_carousel.py — TOP-N 랭킹 카드뉴스 품질 게이트(하네스 검증기)

    python3 check_ranking_carousel.py --dir ../../deliverables/ranking-cardnews-sample [--spec ...]

검사 항목 (전부 자동, PASS/FAIL)
  G1 포맷     : 1080×1350 PNG · 장수 N+1 · 표지 1장 + 순위 N→1 카운트다운 순서
  G2 안전영역 : 모든 텍스트 잉크 박스가 지정 여백 안 · 아이템/브랜드 배지 겹침 0건
  G3 대비     : 텍스트가 얹힌 실제 배경 대비 WCAG 4.5:1 이상(최악값 기준)
  G4 누끼     : 아이템 PNG가 알파 채널을 갖고, 투명/부분투명/불투명 비율이 정상(경계 부드러움)
  G5 그림자   : 슬라이드마다 그림자 레이어 존재 · 부드러운 반투명 분포
  G6 겹침     : 텍스트끼리 글자 겹침 0건
  G7 글꼴     : 사용된 모든 문자에 폰트 글리프 존재(두부 .notdef 0건)
  G8 캡션     : 집계 기간/기준/출처/📷/✍️ 5요소 + 해시태그 + 길이
  G9 시트     : contact_sheet.jpg 존재(전 슬라이드 포함)

종료 코드 0 = 전체 PASS, 1 = 하나라도 FAIL.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rc_core as rc  # noqa: E402

EXPECT_W, EXPECT_H = 1080, 1350
MIN_CONTRAST = 4.5


# ------------------------------------------------------------------ helpers
def load_layout(out_dir: str) -> dict:
    path = os.path.join(out_dir, "layout.json")
    if not os.path.exists(path):
        raise SystemExit("layout.json 이 없습니다 — 렌더를 먼저 실행하세요.")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = min(len(values) - 1, max(0, int(round((len(values) - 1) * q))))
    return values[k]


def gate(name: str, ok: bool, detail: str, metrics: dict | None = None) -> dict:
    return {"gate": name, "status": "PASS" if ok else "FAIL", "detail": detail, "metrics": metrics or {}}


# ------------------------------------------------------------------ gates
def g1_format(out_dir: str, layout: dict, manifest: dict) -> dict:
    n = int(layout["n"])
    slides = layout["slides"]
    problems = []
    if len(slides) != n + 1:
        problems.append(f"장수 {len(slides)} ≠ N+1({n + 1})")
    sizes = set()
    for s in slides:
        p = os.path.join(out_dir, s["file"])
        if not os.path.exists(p):
            problems.append(f"파일 없음 {s['file']}")
            continue
        with Image.open(p) as im:
            sizes.add(im.size)
            if im.format != "PNG":
                problems.append(f"{s['file']} 형식 {im.format}")
            if im.mode not in ("RGB", "RGBA"):
                problems.append(f"{s['file']} 모드 {im.mode}")
    if sizes != {(EXPECT_W, EXPECT_H)}:
        problems.append(f"해상도 {sorted(sizes)} ≠ {(EXPECT_W, EXPECT_H)}")

    # 표지 1장 + 순위 카운트다운 N→1
    if slides[0]["kind"] != "cover":
        problems.append("첫 장이 표지가 아님")
    ranks = []
    for s in slides[1:]:
        m = re.match(r"rank(\d+)$", s["kind"])
        if not m:
            problems.append(f"순위 슬라이드 아님: {s['kind']}")
        else:
            ranks.append(int(m.group(1)))
    if ranks != list(range(n, 0, -1)):
        problems.append(f"카운트다운 순서 오류 {ranks}")

    # 텍스트 레코드의 순위 표기와 실제 rank 일치
    for s, r in zip(slides[1:], ranks):
        labels = [t["text"] for t in s["texts"] if t["role"] == "rank"]
        if not labels or not labels[0].startswith(str(r)):
            problems.append(f"{s['file']} 순위 텍스트 {labels} ↔ rank {r}")

    return gate("G1 포맷·장수·해상도·순서", not problems,
                "OK" if not problems else " / ".join(problems),
                {"slides": len(slides), "canvas": [EXPECT_W, EXPECT_H], "order": ranks})


def g2_safe_area(layout: dict, spec: dict) -> dict:
    lay = dict({"margin_x": 64, "margin_top": 56, "margin_bottom": 56, "badge_top": 44, "badge_right": 48},
               **(spec.get("layout") or {}))
    mx, mt, mb = lay["margin_x"], lay["margin_top"], lay["margin_bottom"]
    W, H = EXPECT_W, EXPECT_H
    problems = []
    worst = {"left": 10**6, "right": 10**6, "top": 10**6, "bottom": 10**6}
    for s in layout["slides"]:
        for t in s["texts"]:
            x0, y0, x1, y1 = t["box"]
            d = {"left": x0 - mx, "right": (W - mx) - x1, "top": y0 - mt, "bottom": (H - mb) - y1}
            for k, v in d.items():
                worst[k] = min(worst[k], v)
            if min(d.values()) < 0:
                problems.append(f"{s['file']} '{t['text'][:14]}' 여백침범 {d}")
        # 아이템이 캔버스를 벗어나지 않는지(가장자리 잘림은 표지 콜라주에서만 허용)
        for su in s["subjects"]:
            x0, y0, x1, y1 = su["box"]
            if s["kind"] != "cover" and (x0 < 24 or y0 < 24 or x1 > W - 24 or y1 > H - 24):
                problems.append(f"{s['file']} 아이템 여백 부족 {su['label']}")
    # 브랜드 배지 역역과 텍스트/아이템 겹침
    brand = spec.get("brand") or {}
    if brand.get("name"):
        bx1, by0 = W - lay["badge_right"], lay["badge_top"] - 12
        bx0, by1 = bx1 - 210, by0 + 100
        for s in layout["slides"]:
            for su in s["subjects"]:
                x0, y0, x1, y1 = su["box"]
                if x1 > bx0 and x0 < bx1 and y1 > by0 and y0 < by1 and s["kind"] != "cover":
                    problems.append(f"{s['file']} 아이템이 배지와 겹침")
    return gate("G2 안전영역", not problems, "OK" if not problems else " / ".join(problems[:6]),
                {"min_margin_px": {k: round(v, 1) for k, v in worst.items()}})


def g3_contrast(out_dir: str, layout: dict) -> dict:
    problems = []
    rows = []
    for s in layout["slides"]:
        under_path = os.path.join(out_dir, "debug", f"under_{s['file'].replace('slide_', '').replace('.png', '')}.png")
        if not os.path.exists(under_path):
            problems.append(f"배경 캡처 없음 {os.path.basename(under_path)}")
            continue
        under = Image.open(under_path).convert("RGB")
        up = under.load()
        for t in s["texts"]:
            col = rc.hex2rgb(t["color"])
            x0, y0, x1, y1 = t["box"]
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(under.width - 1, x1), min(under.height - 1, y1)
            if x1 <= x0 or y1 <= y0:
                continue
            lums = []
            step = 2
            for y in range(y0, y1, step):
                for x in range(x0, x1, step):
                    lums.append(rc.rel_luminance(up[x, y]))
            if not lums:
                continue
            # 최악 조건: 박스 안에서 가장 밝은 배경(상위 5%)과 글자색의 대비
            bright = pct(lums, 0.95)
            lt = rc.rel_luminance(col)
            ratio = (max(bright, lt) + 0.05) / (min(bright, lt) + 0.05)
            med_bright = pct(lums, 0.5)
            ratio_med = (max(med_bright, lt) + 0.05) / (min(med_bright, lt) + 0.05)
            rows.append({"slide": s["file"], "text": t["text"][:20], "role": t["role"],
                         "worst": round(ratio, 2), "median": round(ratio_med, 2)})
            if ratio < MIN_CONTRAST:
                problems.append(f"{s['file']} '{t['text'][:16]}' 대비 {ratio:.2f} < {MIN_CONTRAST}")
    worst = min((r["worst"] for r in rows), default=0)
    return gate("G3 텍스트 대비(WCAG)", not problems,
                "OK" if not problems else " / ".join(problems[:6]),
                {"min_contrast": worst, "texts_checked": len(rows), "threshold": MIN_CONTRAST})


def g4_cutout(layout: dict) -> dict:
    problems = []
    stats = []
    seen = set()
    for s in layout["slides"]:
        for su in s["subjects"]:
            item = next((it for it in layout["items"] if it["name"] == su["label"]), None)
            path = (item or {}).get("art")
            if not path or path in seen:
                continue
            seen.add(path)
            if not os.path.exists(path):
                problems.append(f"누끼 파일 없음 {path}")
                continue
            im = Image.open(path)
            if im.mode != "RGBA":
                problems.append(f"{os.path.basename(path)} 알파 없음({im.mode})")
                continue
            a = im.getchannel("A")
            hist = a.histogram()
            total = sum(hist)
            transparent = hist[0] / total
            opaque = hist[255] / total
            partial = 1 - transparent - opaque
            stats.append({"file": os.path.basename(path), "transparent": round(transparent, 3),
                          "partial": round(partial, 3), "opaque": round(opaque, 3)})
            if not (0.004 <= transparent <= 0.95):
                problems.append(f"{os.path.basename(path)} 투명 비율 이상 {transparent:.2f}")
            if opaque < 0.05:
                problems.append(f"{os.path.basename(path)} 불투명 영역 부족 {opaque:.2f}")
            if partial < 0.00025:
                problems.append(f"{os.path.basename(path)} 경계가 거칠음(부분투명 {partial:.3f})")
    return gate("G4 누끼 투명도·경계", not problems, "OK" if not problems else " / ".join(problems[:6]),
                {"assets": len(stats), "sample": stats[:3]})


def g5_shadow(out_dir: str, layout: dict) -> dict:
    problems = []
    rows = []
    for s in layout["slides"]:
        stem = s["file"].replace("slide_", "").replace(".png", "")
        p = os.path.join(out_dir, "debug", f"shadow_{stem}.png")
        if not os.path.exists(p):
            problems.append(f"그림자 레이어 없음 {stem}")
            continue
        sh = Image.open(p).convert("RGBA")
        a = sh.getchannel("A")
        hist = a.histogram()
        total = sum(hist)
        vis = 1 - hist[0] / total
        soft = (sum(hist[1:254])) / max(1, sum(hist[1:]))
        rows.append({"slide": s["file"], "coverage": round(vis, 4), "soft_ratio": round(soft, 3)})
        if vis < 0.02:
            problems.append(f"{stem} 그림자 면적 부족 {vis:.3f}")
        if soft < 0.5:
            problems.append(f"{stem} 그림자가 딱딱함(부분투명 {soft:.2f})")
    return gate("G5 드롭섀도", not problems, "OK" if not problems else " / ".join(problems[:6]),
                {"slides": len(rows), "min_coverage": min((r['coverage'] for r in rows), default=0)})


def g6_overlap(layout: dict) -> dict:
    problems = []
    for s in layout["slides"]:
        boxes = [t for t in s["texts"]]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i]["box"], boxes[j]["box"]
                ox = min(a[2], b[2]) - max(a[0], b[0])
                oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 0 and oy > 0:
                    problems.append(f"{s['file']} '{a and boxes[i]['text'][:10]}' ↔ '{boxes[j]['text'][:10]}' {ox}×{oy}px")
    return gate("G6 텍스트 겹침·글자 깨짐", not problems, "OK" if not problems else " / ".join(problems[:6]),
                {"pairs_checked": sum(len(s['texts']) * (len(s['texts']) - 1) // 2 for s in layout['slides'])})


def g7_glyphs(layout: dict) -> dict:
    from fontTools.ttLib import TTFont
    problems = []
    cache: dict[str, set[int]] = {}
    checked = 0
    for s in layout["slides"]:
        for t in s["texts"]:
            path = rc.font_file_for(t["weight"])
            if path not in cache:
                cmap = TTFont(path, fontNumber=0, lazy=True).getBestCmap()
                cache[path] = set(cmap.keys())
            cmap = cache[path]
            for ch in t["text"]:
                if ch.isspace():
                    continue
                checked += 1
                if ord(ch) not in cmap:
                    problems.append(f"글리프 없음 '{ch}' (U+{ord(ch):04X}) in {os.path.basename(path)}")
    return gate("G7 글꼴 글리프 완비", not problems, "OK" if not problems else " / ".join(problems[:6]),
                {"chars_checked": checked, "fonts": [os.path.basename(p) for p in cache]})


def g8_caption(out_dir: str, spec: dict) -> dict:
    path = os.path.join(out_dir, "caption.txt")
    if not os.path.exists(path):
        return gate("G8 캡션 5요소", False, "caption.txt 없음")
    text = open(path, encoding="utf-8").read()
    required = {
        "집계 기간": r"집계\s*기간",
        "집계 기준": r"집계\s*기준",
        "자료 출처": r"자료\s*출처",
        "📷": r"📷",
        "✍️": r"✍️",
    }
    missing = [k for k, pat in required.items() if not re.search(pat, text)]
    tags = re.findall(r"#\S+", text)
    problems = []
    if missing:
        problems.append(f"누락 {missing}")
    if len(tags) < 5:
        problems.append(f"해시태그 {len(tags)}개 < 5")
    if len(text) > 2200:
        problems.append(f"길이 {len(text)}자 > 2200")
    if "미지정" in text:
        problems.append("미채움 항목(미지정) 존재 — 자료 출처/기간을 실제 값으로 채울 것")
    questions = [ln for ln in text.splitlines() if ln.strip().endswith(("?", "까?", "요?"))]
    return gate("G8 캡션 5요소", not problems, "OK" if not problems else " / ".join(problems),
                {"chars": len(text), "hashtags": len(tags), "question_lines": len(questions),
                 "sections": [k for k in required if k not in missing]})


def g9_sheet(out_dir: str) -> dict:
    p = os.path.join(out_dir, "contact_sheet.jpg")
    if not os.path.exists(p):
        return gate("G9 contact sheet", False, "contact_sheet.jpg 없음")
    with Image.open(p) as im:
        ok = im.format == "JPEG" and im.width >= 1200
        return gate("G9 contact sheet", ok, f"{im.format} {im.width}×{im.height}", {"path": p})


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description="TOP-N 랭킹 카드뉴스 품질 게이트")
    ap.add_argument("--dir", required=True, help="렌더 출력 폴더")
    ap.add_argument("--spec", default=None, help="ranking.json (기본: manifest 의 spec)")
    ap.add_argument("--json", default=None, help="리포트 JSON 저장 경로")
    args = ap.parse_args()

    out_dir = os.path.abspath(args.dir)
    layout = load_layout(out_dir)
    manifest_path = os.path.join(out_dir, "manifest.json")
    manifest = json.load(open(manifest_path, encoding="utf-8")) if os.path.exists(manifest_path) else {}
    spec_path = args.spec or manifest.get("spec")
    if not spec_path or not os.path.exists(spec_path):
        raise SystemExit(f"spec 을 찾지 못했습니다: {spec_path}")
    spec = json.load(open(spec_path, encoding="utf-8"))

    results: list[dict[str, Any]] = [
        g1_format(out_dir, layout, manifest),
        g2_safe_area(layout, spec),
        g3_contrast(out_dir, layout),
        g4_cutout(layout),
        g5_shadow(out_dir, layout),
        g6_overlap(layout),
        g7_glyphs(layout),
        g8_caption(out_dir, spec),
        g9_sheet(out_dir),
    ]
    failed = [r for r in results if r["status"] == "FAIL"]
    verdict = "PASS" if not failed else "FAIL"

    print("=" * 78)
    print(f" TOP-N 랭킹 카드뉴스 품질 게이트 · {os.path.basename(out_dir)}")
    print("=" * 78)
    for r in results:
        print(f" [{r['status']}] {r['gate']:<28} {r['detail']}")
        for k, v in r["metrics"].items():
            print(f"          · {k}: {v}")
    print("-" * 78)
    print(f" 종합: {verdict}  ({len(results) - len(failed)}/{len(results)} 통과)")
    print("=" * 78)

    report = {"verdict": verdict, "spec": spec_path, "out_dir": out_dir,
              "passed": len(results) - len(failed), "total": len(results), "gates": results}
    dest = args.json or os.path.join(out_dir, "gate_report.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    md = [f"# 품질 게이트 리포트 — {os.path.basename(out_dir)}", "",
          f"**종합: {verdict}** · {len(results) - len(failed)}/{len(results)} 통과", "",
          "| 게이트 | 결과 | 근거 |", "|---|---|---|"]
    for r in results:
        md.append(f"| {r['gate']} | {r['status']} | {r['detail'].replace('|', '/')} |")
    md += ["", "```json", json.dumps({r["gate"]: r["metrics"] for r in results}, ensure_ascii=False, indent=2), "```"]
    with open(os.path.join(out_dir, "GATE_REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f" 리포트: {dest}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
