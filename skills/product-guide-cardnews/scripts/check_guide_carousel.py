#!/usr/bin/env python3
"""Quality gate for guide-type card news.

Measures the rendered deck, not the author's intentions:

  R1 canvas       every slide is exactly 1080x1350, 4:5
  R2 contrast     WCAG 2.1 for every visible text run (4.5:1 body, 3:1 large)
  R3 safe area    no text/UI block inside the margin band (72 / 64 / 48 px)
  R4 overflow     no clipped text, no screen whose content overflows its frame
  R5 fonts        webfont family and weights actually load (no silent fallback)
  R6 callout      every glow box hugs its anchor (>=99% coverage), stays in frame
  R7 footer       badge + series + arrow identical on every body slide,
                  present/absent exactly as the deck says
  R8 palette      cover white, body slides on the deck's brand colour

Usage
-----
    python scripts/check_guide_carousel.py deck.json --outdir out
    python scripts/check_guide_carousel.py deck.json --outdir out --contact-sheet
    python scripts/check_guide_carousel.py deck.json --outdir out --self-test

Exit code 0 = PASS, 1 = FAIL. Writes gate_report.md / gate_report.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CANVAS_W, CANVAS_H = 1080, 1350
_LIB = Path("/workspace/.libs/chromerun")
if _LIB.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(_LIB) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )

CODES = {
    "R1": "캔버스 해상도",
    "R2": "WCAG 명도 대비",
    "R3": "안전영역 침범",
    "R4": "텍스트 오버플로·클리핑",
    "R5": "폰트 로드·글리프",
    "R6": "목업·콜아웃 좌표 정합",
    "R7": "푸터 일관성",
    "R8": "브랜드 팔레트",
}

AUDIT_JS = r"""
() => {
  const slideEls = [...document.querySelectorAll('.slide')];

  function layers(el) {
    // background layers from the element up, composited bottom-up
    const out = [];
    let node = el;
    while (node && node !== document.documentElement) {
      const c = getComputedStyle(node).backgroundColor || '';
      const m = c.match(/rgba?\(([^)]+)\)/);
      if (m) {
        const p = m[1].split(',').map(Number);
        const a = p.length > 3 ? p[3] : 1;
        if (a > 0.001) out.push({ r: p[0], g: p[1], b: p[2], a });
      }
      node = node.parentElement;
    }
    out.push({ r: 255, g: 255, b: 255, a: 1 });
    return out;
  }
  function composite(el) {
    const ls = layers(el);
    let base = { r: 255, g: 255, b: 255 };
    for (let i = ls.length - 1; i >= 0; i--) {
      const l = ls[i];
      base = {
        r: l.r * l.a + base.r * (1 - l.a),
        g: l.g * l.a + base.g * (1 - l.a),
        b: l.b * l.a + base.b * (1 - l.a),
      };
    }
    return base;
  }

  const slides = [];
  slideEls.forEach((s, idx) => {
    const sr = s.getBoundingClientRect();
    const rel = (r) => ({ x: +(r.left - sr.left).toFixed(2), y: +(r.top - sr.top).toFixed(2),
                          w: +r.width.toFixed(2), h: +r.height.toFixed(2) });

    // ---- text runs
    const texts = [];
    s.querySelectorAll('*').forEach((el) => {
      const own = [...el.childNodes]
        .filter((n) => n.nodeType === 3 && n.textContent.trim().length > 0)
        .map((n) => n.textContent.trim()).join(' ');
      if (!own) return;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      const cs = getComputedStyle(el);
      if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.05) return;
      texts.push({
        text: own.slice(0, 48), color: cs.color, size: parseFloat(cs.fontSize),
        weight: parseInt(cs.fontWeight, 10) || 400, bg: composite(el), rect: rel(r),
      });
    });

    // ---- overflow on fitted blocks and on phone screens
    const fits = [];
    const clipper = (el) => {
      let n = el;
      while (n && n !== s) {
        const cs = getComputedStyle(n);
        if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') return n;
        n = n.parentElement;
      }
      return null;
    };
    s.querySelectorAll('[data-fit]').forEach((el) => {
      // text in an auto-sized box cannot clip; only a clipping ancestor can cut it
      const o = { tag: el.className || el.tagName, text: (el.textContent || '').trim().slice(0, 40),
                  dh: el.scrollHeight - el.clientHeight, dw: el.scrollWidth - el.clientWidth,
                  clipped: !!clipper(el) };
      if (o.clipped && (o.dh > 1 || o.dw > 1)) fits.push(o);
    });
    const screens = [];
    s.querySelectorAll('.screen-body').forEach((el) => {
      screens.push({ dh: el.scrollHeight - el.clientHeight, dw: el.scrollWidth - el.clientWidth,
                     text: (el.textContent || '').trim().slice(0, 40) });
    });

    // ---- safe area roles
    const roles = [];
    s.querySelectorAll('[data-role], .body-p, .ck-item, .cta, .device').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      roles.push({ role: el.dataset.role || el.className.split(' ')[0], rect: rel(r) });
    });

    // ---- callouts and their anchors
    const callouts = [];
    s.querySelectorAll('.callout').forEach((c) => {
      const cr = c.getBoundingClientRect();
      const dev = c.closest('.device');
      const dr = dev ? dev.getBoundingClientRect() : null;
      let target = null, how = null;
      if (c.dataset.anchor) {
        const scr = dev ? dev.querySelector('.screen') : null;
        if (scr) {
          const srr = scr.getBoundingClientRect();
          const v = c.dataset.anchor.split(',').map(Number);
          const tw = v[2] * srr.width, th = v[3] * srr.height;
          target = { left: srr.left + v[0] * srr.width, top: srr.top + v[1] * srr.height,
                     width: tw, height: th };
          how = 'rect';
        }
      } else if (c.dataset.target && dev) {
        const el = dev.querySelector('[data-anchor="' + c.dataset.target + '"]');
        if (el) { target = el.getBoundingClientRect(); how = 'element'; }
      }
      let cover = null, target_box = null;
      if (target) {
        target_box = rel(target);
        const ix = Math.max(0, Math.min(cr.right, target.left + target.width) - Math.max(cr.left, target.left));
        const iy = Math.max(0, Math.min(cr.bottom, target.top + target.height) - Math.max(cr.top, target.top));
        const area = Math.max(1, target.width * target.height);
        cover = +((ix * iy) / area).toFixed(4);
      }
      callouts.push({
        how, target: c.dataset.target || c.dataset.anchor || null,
        rect: rel(cr), device: dr ? rel(dr) : null, target_box, cover,
        pad: parseFloat(c.dataset.pad || '10'),
      });
    });

    // ---- footer
    const footer = s.querySelector('.footer');
    let f = null;
    if (footer) {
      const g = (sel) => {
        const el = s.querySelector(sel);
        if (!el) return null;
        const cs = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return { rect: rel(r), visible: cs.visibility !== 'hidden' && r.width > 0 };
      };
      f = { rect: rel(footer.getBoundingClientRect()), badge: g('.fbadge'),
            series: g('.fseries'), arrow: g('.farrow'),
            seriesText: (s.querySelector('.fseries') || {}).textContent || '' };
    }

    // ---- cover specifics
    const cover = { outline: null, title: null, mark: null };
    const o = s.querySelector('.cover-outline');
    if (o) {
      const cs = getComputedStyle(o);
      cover.outline = { fill: cs.color, stroke: cs.webkitTextStrokeWidth, rect: rel(o.getBoundingClientRect()) };
    }
    const t = s.querySelector('.cover-title');
    if (t) { const cs = getComputedStyle(t); cover.title = { color: cs.color, rect: rel(t.getBoundingClientRect()) }; }
    const m = s.querySelector('.brandmark');
    if (m) cover.mark = rel(m.getBoundingClientRect());

    slides.push({
      index: idx + 1, type: s.dataset.type, bg: getComputedStyle(s).backgroundColor,
      rect: rel(sr), texts, fits, screens, roles, callouts, footer: f, cover,
    });
  });

  const fonts = {};
  const fam = getComputedStyle(document.body).fontFamily.replace(/['"]/g, '');
  [400, 500, 700, 800].forEach((w) => {
    fonts[w] = document.fonts.check(`${w} 40px ${fam.split(',')[0]}`);
  });
  const probe = document.createElement('span');
  probe.style.cssText = `position:absolute;font:800 40px ${fam.split(',')[0]};white-space:nowrap`;
  probe.textContent = '한글 □ 古 Aa';
  document.body.appendChild(probe);
  const w1 = probe.getBoundingClientRect().width;
  probe.style.fontFamily = 'GuideMissingFontXyz';
  const w2 = probe.getBoundingClientRect().width;
  probe.remove();

  return { slides, fonts, fontFamily: fam, probe: { real: +w1.toFixed(2), fallback: +w2.toFixed(2) },
           bodyScroll: { w: document.documentElement.scrollWidth, vw: window.innerWidth } };
}
"""


def parse_color(css: str):
    css = (css or "").strip()
    if css.startswith("#"):
        h = css[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    if css.startswith("rgb"):
        nums = css[css.find("(") + 1:css.find(")")].split(",")
        return tuple(float(n) for n in nums[:3])
    return None


def lum(rgb) -> float:
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    if isinstance(rgb, dict):          # composite() returns {r,g,b}
        r, g, b = rgb["r"], rgb["g"], rgb["b"]
    else:
        r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(fg, bg) -> float:
    l1, l2 = lum(fg), lum(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def audit(html_path: Path, deck: dict) -> dict:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        page = b.new_page(viewport={"width": CANVAS_W, "height": CANVAS_H})
        page.goto(html_path.resolve().as_uri())
        page.wait_for_timeout(350)
        page.evaluate("window.__guideLayout && window.__guideLayout()")
        page.wait_for_timeout(120)
        data = page.evaluate(AUDIT_JS)
        b.close()
    return data


def evaluate(deck: dict, data: dict) -> dict:
    theme = deck.get("theme") or {}
    brand = (theme.get("brand") or "#0A63F5").upper()
    cover_bg = (theme.get("cover_bg") or "#FFFFFF").upper()
    mx = int(theme.get("margin_x", 72))
    mt = int(theme.get("margin_top", 64))
    mb = int(theme.get("margin_bottom", 48))

    results = {k: {"ok": True, "items": [], "detail": {}} for k in CODES}

    def fail(code, msg):
        results[code]["ok"] = False
        results[code]["items"].append(msg)

    slides = data["slides"]

    # ---------------- R1 canvas
    png_dir = deck.get("_outdir") / "slides" if deck.get("_outdir") else Path("/nonexistent")
    pngs = sorted(png_dir.glob("*.png")) if png_dir.is_dir() else []
    results["R1"]["detail"]["expected"] = len(slides)
    if len(pngs) != len(slides):
        fail("R1", f"PNG {len(pngs)}장 / 슬라이드 {len(slides)}장 — 개수 불일치")
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image:
        for png in pngs:
            with Image.open(png) as im:
                if im.size != (CANVAS_W, CANVAS_H):
                    fail("R1", f"{png.name} {im.size[0]}×{im.size[1]} (1080×1350 아님)")
        results["R1"]["detail"]["checked_pngs"] = [p.name for p in pngs]
    for s in slides:
        if abs(s["rect"]["w"] - CANVAS_W) > 0.6 or abs(s["rect"]["h"] - CANVAS_H) > 0.6:
            fail("R1", f"slide {s['index']:02d} DOM {s['rect']['w']}×{s['rect']['h']}")

    # ---------------- R2 contrast
    min_ratio = 99.0
    worst = None
    n_text = 0
    for s in slides:
        for t in s["texts"]:
            fg, bg = parse_color(t["color"]), t["bg"]
            if fg is None:
                fg = (255, 255, 255) if str(t["color"]).startswith("rgba") else (0, 0, 0)
            ratio = contrast(fg, bg)
            n_text += 1
            large = t["size"] >= 24 or (t["size"] >= 18.66 and t["weight"] >= 700)
            need = 3.0 if large else 4.5
            if ratio < min_ratio:
                min_ratio, worst = ratio, (s["index"], t["text"], round(ratio, 2), need)
            if ratio + 1e-6 < need:
                fail("R2", f"slide {s['index']:02d} {ratio:.2f}:1 < {need:.1f} — “{t['text'][:28]}”")
    results["R2"]["detail"] = {"runs": n_text, "min_ratio": round(min_ratio, 2), "worst": worst,
                              "thresholds": {"body": 4.5, "large": 3.0}}

    # ---------------- R3 safe area
    for s in slides:
        for r in s["roles"]:
            b = r["rect"]
            if b["x"] < mx - 0.75 or b["x"] + b["w"] > CANVAS_W - mx + 0.75:
                fail("R3", f"slide {s['index']:02d} {r['role']} 가로 {b['x']:.0f}~{b['x']+b['w']:.0f}")
            if b["y"] < mt - 0.75 or b["y"] + b["h"] > CANVAS_H - mb + 0.75:
                fail("R3", f"slide {s['index']:02d} {r['role']} 세로 {b['y']:.0f}~{b['y']+b['h']:.0f}")
    results["R3"]["detail"] = {"margin_x": mx, "margin_top": mt, "margin_bottom": mb}

    # ---------------- R4 overflow
    for s in slides:
        for f in s["fits"]:
            fail("R4", f"slide {s['index']:02d} 텍스트 넘침 {f['dh']}px — “{f['text'][:26]}”")
        for sc in s["screens"]:
            if sc["dh"] > 1 or sc["dw"] > 1:
                fail("R4", f"slide {s['index']:02d} 목업 화면 넘침 {sc['dh']}px — “{sc['text'][:26]}”")
        for t in s["texts"]:
            b = t["rect"]
            if b["x"] < -1 or b["y"] < -1 or b["x"] + b["w"] > CANVAS_W + 1 or b["y"] + b["h"] > CANVAS_H + 1:
                fail("R4", f"slide {s['index']:02d} 캔버스 밖 — “{t['text'][:26]}”")
    if data.get("bodyScroll", {}).get("w", 0) > data["bodyScroll"].get("vw", 0) + 1:
        fail("R4", "문서 가로 스크롤 발생")

    # ---------------- R5 fonts
    for w, ok in (data.get("fonts") or {}).items():
        if not ok:
            fail("R5", f"weight {w} 로드 실패")
    probe = data.get("probe") or {}
    if probe.get("real") and probe.get("fallback") and abs(probe["real"] - probe["fallback"]) < 0.5:
        fail("R5", "한글 프로브가 대체 폰트와 같은 폭 — 글리프 미적용 의심")
    results["R5"]["detail"] = {"family": data.get("fontFamily"), "weights": data.get("fonts"), "probe": probe}

    # ---------------- R6 callouts
    n_call = 0
    for s in slides:
        for c in s["callouts"]:
            n_call += 1
            if c["target_box"] is None:
                fail("R6", f"slide {s['index']:02d} 콜아웃 대상 없음 ({c['target']})")
                continue
            if c["cover"] is None or c["cover"] < 0.99:
                fail("R6", f"slide {s['index']:02d} 콜아웃 대상 커버 {c['cover']} < 0.99 ({c['target']})")
            cb, db = c["rect"], c["device"]
            if db and (cb["x"] < db["x"] - 3 or cb["y"] < db["y"] - 3
                       or cb["x"] + cb["w"] > db["x"] + db["w"] + 3
                       or cb["y"] + cb["h"] > db["y"] + db["h"] + 3):
                fail("R6", f"slide {s['index']:02d} 콜아웃이 기기 프레임 밖으로 나감")
    results["R6"]["detail"] = {"callouts": n_call}

    # ---------------- R7 footer
    body = [s for s in slides if s["type"] != "cover"]
    ref_footer = None
    for s in body:
        spec = deck["slides"][s["index"] - 1]
        want_footer = spec.get("footer", True) is not False
        want_arrow = spec.get("arrow", True) is not False
        f = s["footer"]
        if want_footer and not f:
            fail("R7", f"slide {s['index']:02d} 푸터 누락")
            continue
        if not want_footer:
            if f:
                fail("R7", f"slide {s['index']:02d} 푸터가 있어서는 안 됨")
            continue
        if f["badge"] is None or f["series"] is None:
            fail("R7", f"slide {s['index']:02d} 배지/시리즈 누락")
        if f["arrow"] is None or f["arrow"]["visible"] != want_arrow:
            fail("R7", f"slide {s['index']:02d} 화살표 표시가 규격과 다름")
        if ref_footer is None:
            ref_footer = f
        else:
            for key in ("badge", "series", "arrow"):
                if f[key] and ref_footer[key]:
                    a, b = f[key]["rect"], ref_footer[key]["rect"]
                    if abs(a["x"] - b["x"]) > 1 or abs(a["y"] - b["y"]) > 1 or abs(a["w"] - b["w"]) > 1:
                        fail("R7", f"slide {s['index']:02d} {key} 위치·크기 편차 (x {a['x']:.0f} vs {b['x']:.0f})")
        if ref_footer and f["series"]["rect"] and f["seriesText"].strip() != ref_footer["seriesText"].strip():
            fail("R7", f"slide {s['index']:02d} 시리즈 문구 불일치")
    results["R7"]["detail"] = {"series": (ref_footer or {}).get("seriesText", "").strip(), "body_slides": len(body)}

    # ---------------- R8 palette
    for s in slides:
        got = parse_color(s["bg"])
        want = parse_color(cover_bg if s["type"] == "cover" else brand)
        if got is None or want is None:
            continue
        if max(abs(got[i] - want[i]) for i in range(3)) > 2:
            fail("R8", f"slide {s['index']:02d} 배경 {s['bg']} ≠ {cover_bg if s['type']=='cover' else brand}")
    cov = next((s for s in slides if s["type"] == "cover"), None)
    if cov:
        if not cov["cover"]["outline"]:
            fail("R8", "표지 아웃라인 타이포 없음")
        else:
            st = cov["cover"]["outline"]["stroke"]
            if not st or float(st.replace("px", "") or 0) < 2:
                fail("R8", f"표지 아웃라인 스트로크 {st}")
            if parse_color(cov["cover"]["outline"]["fill"]) not in (None,) and str(cov["cover"]["outline"]["fill"]) not in ("rgba(0, 0, 0, 0)",):
                fail("R8", "표지 아웃라인이 속이 비어 있지 않음")
        if not cov["cover"]["mark"]:
            fail("R8", "표지 브랜드 아이콘 없음")
        elif cov["cover"]["mark"]["x"] + cov["cover"]["mark"]["w"] > CANVAS_W - mx + 1:
            fail("R8", "브랜드 아이콘이 우측 안전영역 침범")

    return results


def contact_sheet(pngs, deck: dict, out: Path, cols=4, tile_w=520, gap=26) -> Path:
    from PIL import Image, ImageDraw, ImageFont

    tile_h = round(tile_w * CANVAS_H / CANVAS_W)
    rows = (len(pngs) + cols - 1) // cols
    cap_h = 46
    sheet_w = cols * tile_w + (cols + 1) * gap
    sheet_h = rows * (tile_h + cap_h) + (rows + 1) * gap
    sheet = Image.new("RGB", (sheet_w, sheet_h), "#111827")
    draw = ImageDraw.Draw(sheet)
    font_path = "/workspace/.fonts/NotoSansKR-500.ttf"
    try:
        font = ImageFont.truetype(font_path, 24)
    except OSError:
        font = ImageFont.load_default()

    for i, png in enumerate(pngs):
        r, c = divmod(i, cols)
        x = gap + c * (tile_w + gap)
        y = gap + r * (tile_h + cap_h + gap)
        with Image.open(png) as im:
            im = im.convert("RGB").resize((tile_w, tile_h), Image.LANCZOS)
            sheet.paste(im, (x, y))
        kind = deck["slides"][i].get("type", "") if i < len(deck["slides"]) else ""
        draw.text((x + 2, y + tile_h + 10), f"{i+1:02d}  ·  {kind}", fill="#E5E7EB", font=font)

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "JPEG", quality=90, optimize=True)
    return out


def report_md(deck: dict, results: dict, data: dict) -> str:
    total = len(results)
    passed = sum(1 for r in results.values() if r["ok"])
    lines = [f"# 가이드 카드뉴스 품질 게이트 — {'PASS' if passed == total else 'FAIL'}", ""]
    meta = deck.get("meta") or {}
    lines.append(f"- 덱: {meta.get('title','')}")
    lines.append(f"- 슬라이드: {len(data['slides'])}장 · 1080×1350")
    lines.append(f"- 통과: **{passed}/{total}**")
    lines.append("")
    lines.append("| 코드 | 항목 | 결과 | 근거 |")
    lines.append("|---|---|---|---|")
    detail = results
    for code, name in CODES.items():
        r = detail[code]
        if code == "R2":
            d = r["detail"]
            ev = f"텍스트 {d.get('runs')}개 · 최저 {d.get('min_ratio')}:1"
        elif code == "R6":
            ev = f"콜아웃 {r['detail'].get('callouts')}개 정합"
        elif code == "R3":
            d = r["detail"]
            ev = f"여백 {d.get('margin_x')}/{d.get('margin_top')}/{d.get('margin_bottom')}px"
        elif code == "R5":
            ev = f"{r['detail'].get('family')} · " + ", ".join(f"{k}:{'OK' if v else 'X'}" for k, v in (r['detail'].get('weights') or {}).items())
        elif code == "R7":
            ev = f"본문 {r['detail'].get('body_slides')}장 · “{r['detail'].get('series','')}”"
        elif code == "R1":
            ev = f"PNG {len(r['detail'].get('checked_pngs', []))}장 확인"
        elif code == "R8":
            ev = "표지 화이트 · 본문 브랜드 컬러"
        elif code == "R4":
            ev = "넘침 0 · 캔버스 밖 0"
        else:
            ev = ""
        lines.append(f"| {code} | {name} | {'PASS' if r['ok'] else 'FAIL'} | {ev} |")
    for code, name in CODES.items():
        r = results[code]
        if r["items"]:
            lines.append("")
            lines.append(f"### {code} {name} — {len(r['items'])}건")
            for it in r["items"][:12]:
                lines.append(f"- {it}")
            if len(r["items"]) > 12:
                lines.append(f"- … 외 {len(r['items']) - 12}건")
    return "\n".join(lines) + "\n"


def run(deck_path: Path, outdir: Path, make_sheet=False, quiet=False) -> int:
    deck = json.loads(deck_path.read_text(encoding="utf-8"))
    deck["_outdir"] = outdir
    html = outdir / "deck.html"
    if not html.is_file():
        print(f"deck.html 없음: {html} (render_guide_carousel.py 를 먼저 실행)", file=sys.stderr)
        return 2
    data = audit(html, deck)
    results = evaluate(deck, data)

    pngs = sorted((outdir / "slides").glob("*.png"))
    sheet = None
    if make_sheet and pngs:
        sheet = contact_sheet(pngs, deck, outdir / "contact_sheet.jpg")

    passed = sum(1 for r in results.values() if r["ok"])
    total = len(results)
    payload = {
        "deck": str(deck_path), "slides": len(data["slides"]),
        "verdict": "PASS" if passed == total else "FAIL",
        "passed": passed, "total": total,
        "checks": {k: {"name": CODES[k], "ok": results[k]["ok"],
                       "issues": results[k]["items"], "detail": results[k]["detail"]} for k in CODES},
        "contact_sheet": str(sheet) if sheet else None,
    }
    (outdir / "gate_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (outdir / "gate_report.md").write_text(report_md(deck, results, data), encoding="utf-8")

    if not quiet:
        for k in CODES:
            mark = "PASS" if results[k]["ok"] else "FAIL"
            extra = f"  ({len(results[k]['items'])}건)" if results[k]["items"] else ""
            print(f"[{mark}] {k} {CODES[k]}{extra}")
            for it in results[k]["items"][:4]:
                print(f"        · {it}")
        print(f"\n{passed}/{total} 통과 — {payload['verdict']}")
        if sheet:
            print(f"contact sheet: {sheet}")
    return 0 if passed == total else 1


def self_test() -> int:
    """Prove the gate fails on broken decks / broken measurements alike."""
    import copy
    import tempfile

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from render_guide_carousel import build_document

    base = json.loads((Path(__file__).resolve().parents[1] / "examples" / "archive-tools-guide.deck.json").read_text(encoding="utf-8"))
    ok = True

    def check(name, deck, data, expect, exact=False):
        nonlocal ok
        results = evaluate(deck, data)
        got = {k for k, v in results.items() if not v["ok"]}
        hit = (got == expect) if exact else (expect <= got)
        ok = ok and hit
        print(f"[{'PASS' if hit else 'FAIL'}] self-test {name:<22} 기대 {sorted(expect)} · 검출 {sorted(got)}")
        return results

    def audited(deck, td):
        (td / "deck.html").write_text(build_document(deck), encoding="utf-8")
        deck["_outdir"] = td
        return copy.deepcopy(audit(td / "deck.html", deck))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        good = audited(copy.deepcopy(base), tmp)

        # 1) a clean deck passes everything the gate can see without PNGs
        check("clean-deck(HTML만)", copy.deepcopy(base), good, {"R1"}, exact=True)

        # 2) low contrast + a footer whose series text drifted
        d = copy.deepcopy(base)
        d["theme"]["on_brand"] = "#6E7FBF"
        d["slides"][3]["footer_series"] = "New! On something-else"
        with tempfile.TemporaryDirectory() as t2:
            check("contrast+footer-drift", d, audited(d, Path(t2)), {"R2", "R7"})

        # 3) callout pointing at nothing + a mock screen stuffed past its frame
        d = copy.deepcopy(base)
        d["slides"][1]["callouts"] = [{"anchor": "does-not-exist", "pad": 8}]
        d["slides"][3]["screen"]["blocks"].append(
            {"type": "list", "items": [{"icon": "X", "title": f"행 {i}", "sub": "넘침 테스트"} for i in range(18)]}
        )
        with tempfile.TemporaryDirectory() as t3:
            check("callout+overflow", d, audited(d, Path(t3)), {"R4", "R6"})

        # 4) safe area: doctor one measured rect (layout bug simulation)
        bad = copy.deepcopy(good)
        bad["slides"][1]["roles"][0]["rect"]["x"] = 4
        check("safe-area", copy.deepcopy(base), bad, {"R3"})

        # 5) palette: body slide painted off-brand
        bad = copy.deepcopy(good)
        bad["slides"][2]["bg"] = "rgb(20, 20, 20)"
        check("palette", copy.deepcopy(base), bad, {"R8"})

        # 6) canvas: a PNG that is not 1080x1350
        try:
            from PIL import Image
            d = copy.deepcopy(base)
            (tmp / "slides").mkdir(exist_ok=True)
            Image.new("RGB", (1080, 1349), "white").save(tmp / "slides" / "01.png")
            check("canvas-size", d, copy.deepcopy(good), {"R1"})
        except ImportError:
            print("[SKIP] self-test canvas-size (PIL 없음)")

    print("\nself-test " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Guide card-news quality gate")
    ap.add_argument("deck", type=Path, nargs="?")
    ap.add_argument("--outdir", type=Path)
    ap.add_argument("--contact-sheet", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.deck or not args.outdir:
        ap.error("deck 과 --outdir 이 필요합니다")
    return run(args.deck, args.outdir, args.contact_sheet)


if __name__ == "__main__":
    raise SystemExit(main())
