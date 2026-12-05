#!/usr/bin/env python3
"""캐러셀 스펙(JSON) → 카드 HTML → PNG 렌더 파이프라인.

손으로 HTML을 쓰지 않고 **JSON 한 파일**로 1080×1080 카드뉴스를 만든다.
디자인 시스템(assets/card_styles.html의 <style>)을 그대로 불러와
검증된 컴포넌트(.col 안전영역·.pano·.reel·.tl·.tier …)로 카드를 조립하고,
마지막에 make_carousel.py로 PNG를 뽑는다.

사용:
    python scripts/build_carousel.py examples/sample_carousel.json --outdir docs/preview
    python scripts/build_carousel.py examples/sample_carousel.json --check     # 스펙만 검사
    python scripts/build_carousel.py spec.json --outdir out --no-render        # HTML만

스펙 형식은 schema/carousel.schema.json 참고. 요약:

    {
      "brand": "기록발굴 프로젝트",
      "theme": {"bg": "#0a0c10", "cream": "#faf3e3", "accent": "#e8b45a", "second": "#e03540"},
      "slides": [
        {"layout": "cover", "kicker": "…", "title": ["줄1", "줄2"], "lead": "… **강조** …",
         "image": "images/cover.jpg", "credit": "출처: …", "stamp": "실제 프레임"},
        {"layout": "panorama", "title": "…", "images": ["a.jpg","b.jpg","c.jpg"], "lead": "…"},
        …
      ]
    }

텍스트에서 `**굵게**`는 골드 강조, `\\n`은 줄바꿈으로 변환된다.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
STYLES_PATH = ROOT / "assets" / "card_styles.html"
RENDERER = ROOT / "scripts" / "make_carousel.py"

LAYOUTS = {
    "cover": "풀블리드 커버 — 실물 이미지(선택) + 훅 2줄 + 도장",
    "photo": "증거 단독 — 큰 사진 1장 + 캡션 + 리드",
    "duo": "증거 듀오 — 사진 2장 나란히 + 캡션",
    "panorama": "파노라마 필름스트립 — 연속 3컷",
    "bignum": "빅넘버 — 190px 숫자 하나 + 산술 근거",
    "timeline": "타임라인 — 연도 마커 3~5개",
    "list": "기록 목록(.reel) — 식별번호 + 제목 + 상태 배지",
    "tiers": "3단계 분류 — 🟢🟡🔴 3열",
    "quote": "인용/조문 — 원문 인용 박스 + 출처",
    "fan": "부채꼴 스택 — 종이 카드 3~4장 겹침",
    "cta": "CTA — 어둡게 깐 이미지 + 행동 1개",
}

MAX_SLIDES = 10
MIN_SLIDES = 6


# ─────────────────────────── 텍스트 유틸 ───────────────────────────
def rich(text) -> str:
    """`**강조**` → <b>, 개행 → <br>. 나머지는 이스케이프."""
    if text is None:
        return ""
    s = html.escape(str(text), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s.replace("\n", "<br>")


def style_block() -> str:
    """card_styles.html의 <style>을 그대로 가져온다 (디자인 시스템 단일 출처)."""
    if not STYLES_PATH.exists():
        sys.exit(f"[오류] 디자인 시스템을 찾지 못했습니다: {STYLES_PATH}")
    m = re.search(r"<style>.*?</style>", STYLES_PATH.read_text(encoding="utf-8"), re.S)
    if not m:
        sys.exit("[오류] assets/card_styles.html 안에 <style> 블록이 없습니다")
    src = m.group(0)
    # 템플릿 미리보기용 body 여백만 제거 (렌더 결과에는 영향 없음)
    return src


def img_token(path: str, maxdim: int = 900, quality: int = 76) -> str:
    """스펙 상대경로를 절대경로로 바꿔 토큰을 만든다.

    make_carousel.py는 토큰 경로를 '템플릿 파일' 기준으로 풀기 때문에,
    HTML을 다른 폴더(outdir)에 쓰면 상대경로가 깨진다. 절대경로로 넘겨 해결한다.
    """
    p = Path(path)
    if not p.is_absolute() and BASE_DIR is not None:
        p = BASE_DIR / p
    return f"{{{{img:{p.as_posix()}|maxdim={maxdim}|q={quality}}}}}"


BASE_DIR: Path | None = None


def page_chrome(slide_no: int, total: int, brand: str, corners=True) -> str:
    c = ""
    if corners:
        c = ('<div class="corner c-tl"></div><div class="corner c-tr"></div>'
             '<div class="corner c-bl"></div><div class="corner c-br"></div>')
    return (f'{c}<div class="brand">{rich(brand)}</div>'
            f'<div class="pageno">{slide_no} / {total}</div>')


def credit_line(credit) -> str:
    if not credit:
        return ""
    return f'<p class="credit" style="margin-top:18px;">{rich(credit)}</p>'


# ─────────────────────────── 레이아웃 ───────────────────────────
def slide_cover(s, ctx):
    title = s.get("title") or []
    if isinstance(title, str):
        title = [title]
    accent = s.get("accent")
    lines = ""
    for i, t in enumerate(title):
        cls = ' class="gold"' if (accent == "last" and i == len(title) - 1) else ""
        lines += f"<h1{cls}>{rich(t)}</h1>"
    if accent and accent != "last" and len(title) == 1:
        pass
    bg = ""
    if s.get("image"):
        pos = s.get("image_position", "center 30%")
        bg = (f'<img src="{img_token(s["image"], 1000, 74)}" alt="" style="position:absolute; inset:0; '
              f'width:100%; height:100%; object-fit:cover; object-position:{pos}; '
              f'filter:contrast(1.18) brightness(.92) sepia(.18);">'
              '<div style="position:absolute; inset:0; background:linear-gradient(180deg,'
              ' rgba(0,0,0,.34), rgba(0,0,0,.95) 64%);"></div>')
    stamp = (f'<div class="stamp" style="top:150px; right:84px;">{rich(s["stamp"])}</div>'
             if s.get("stamp") else "")
    sub = (f'<p class="lead" style="font-size:27px; margin-top:14px;">{rich(s["sub"])}</p>'
           if s.get("sub") else "")
    card_cls = "card onimg" if s.get("image") else "card"
    return f"""
<div class="{card_cls}">
  {bg}<div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    {stamp}
    <div style="margin-top:auto;">
      {lines}
      <div class="divider"></div>
      <p class="lead">{rich(s.get('lead'))}</p>
      {sub}
      {credit_line(s.get('credit'))}
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_photo(s, ctx):
    cap = (f'<div class="cap" style="font-size:20px; color:#3a3f49; padding:10px 4px 12px; '
           f'font-weight:700; text-align:center;">{rich(s["caption"])}</div>') if s.get("caption") else ""
    returnf = f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 0;">{rich(s.get('title'))}</h2>
    <div class="shot" style="margin-top:22px;">
      <img src="{img_token(s['image'], 900, 76)}" style="height:{s.get('image_height', 430)}px; object-fit:cover; {s.get('object_fit_extra','')}">
      {cap}
    </div>
    <p class="lead" style="margin-top:20px; font-size:27px;">{rich(s.get('lead'))}</p>
    {credit_line(s.get('credit'))}
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""
    return returnf


def slide_duo(s, ctx):
    caps = s.get("captions") or []
    cells = ""
    for i, img in enumerate(s.get("images", [])[:2]):
        cap = (f'<div class="cap" style="font-size:19px; color:#3a3f49; padding:8px 4px 10px; '
               f'font-weight:700; text-align:center;">{rich(caps[i])}</div>') if i < len(caps) else ""
        off = 'margin-top:26px;' if i == 1 else ""
        cells += (f'<div class="shot" style="flex:1; {off}">'
                  f'<img src="{img_token(img, 520, 74)}" style="height:{s.get("image_height", 400)}px; object-fit:cover;">'
                  f'{cap}</div>')
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:18px 0 6px;">{rich(s.get('title'))}</h2>
    <div style="display:flex; gap:22px; margin-top:14px;">{cells}</div>
    <p class="lead" style="margin-top:22px; font-size:27px;">{rich(s.get('lead'))}</p>
    {credit_line(s.get('credit'))}
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_panorama(s, ctx):
    imgs = "".join(f'<img src="{img_token(p, 620, 74)}" style="height:{s.get("image_height", 360)}px;">'
                   for p in s.get("images", [])[:4])
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:22px 0 8px;">{rich(s.get('title'))}</h2>
    <div style="margin-top:auto; margin-bottom:auto;">
      <div class="pano"><div class="row" style="height:{s.get('image_height', 360)}px;">{imgs}</div></div>
      <div style="padding-top:30px;">
        <p class="lead" style="font-size:29px;">{rich(s.get('lead'))}</p>
        {credit_line(s.get('credit'))}
      </div>
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_bignum(s, ctx):
    unit = (f'<span style="font-size:52px; color:var(--crimson); font-weight:900; '
            f'margin-left:14px;">{rich(s["unit"])}</span>') if s.get("unit") else ""
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:24px 0 0;">{rich(s.get('title'))}</h2>
    <div style="margin-top:auto;">
      <div style="display:flex; align-items:baseline;">
        <span class="bignum">{rich(s.get('number'))}</span>{unit}
      </div>
      <div class="divider" style="margin-top:26px;"></div>
      <p class="lead" style="font-size:30px;">{rich(s.get('lead'))}</p>
      {credit_line(s.get('credit'))}
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_timeline(s, ctx):
    events = ""
    for ev in s.get("events", [])[:5]:
        events += (f'<div class="ev"><div class="yr">{rich(ev.get("year"))}</div>'
                   f'<div class="tx">{rich(ev.get("text"))}</div></div>')
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 0;">{rich(s.get('title'))}</h2>
    <div class="tl" style="margin-top:26px; flex:1; display:flex; flex-direction:column;
                justify-content:space-between; padding-bottom:6px;">{events}</div>
    <p class="lead" style="margin-top:10px; font-size:26px;">{rich(s.get('lead'))}</p>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_list(s, ctx):
    rows = ""
    for it in s.get("items", [])[:4]:
        badge = ""
        if it.get("badge"):
            b = {"open": "b-open", "half": "b-half", "lock": "b-lock"}.get(it["badge"], "b-open")
            badge = f'<span class="badge {b}">{rich(it.get("badge_text", it["badge"]))}</span>'
        rows += (f'<div class="reel"><div class="no">{rich(it.get("no"))}{badge}</div>'
                 f'<div class="t">{rich(it.get("title"))}</div>'
                 f'<div class="d">{rich(it.get("sub"))}</div></div>')
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 4px;">{rich(s.get('title'))}</h2>
    <div style="margin-top:auto; margin-bottom:auto; padding-top:0;">{rows}</div>
    <p class="lead" style="margin-top:14px; font-size:26px;">{rich(s.get('lead'))}</p>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_tiers(s, ctx):
    colors = ["var(--green)", "var(--amber)", "var(--crimson)"]
    cells = ""
    for i, t in enumerate(s.get("tiers", [])[:3]):
        cells += (f'<div class="tier" style="border-top-color:{colors[i % 3]};">'
                  f'<div class="icon">{rich(t.get("icon", ""))}</div>'
                  f'<div class="t">{rich(t.get("title"))}</div>'
                  f'<div class="d">{rich(t.get("desc"))}</div></div>')
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 4px;">{rich(s.get('title'))}</h2>
    <div style="margin-top:auto; margin-bottom:auto;">
      <div style="display:flex; gap:18px;">{cells}</div>
      <p class="lead" style="margin-top:26px; font-size:27px;">{rich(s.get('lead'))}</p>
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_quote(s, ctx):
    src = (f'<small>{rich(s["source"])}</small>') if s.get("source") else ""
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 4px;">{rich(s.get('title'))}</h2>
    <div style="margin-top:auto;">
      <div class="docquote" style="font-size:32px;">{rich(s.get('quote'))}{src}</div>
      <p class="lead" style="margin-top:28px;">{rich(s.get('lead'))}</p>
      {credit_line(s.get('credit'))}
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_fan(s, ctx):
    cards = s.get("cards", [])[:4]
    steps = {1: [(0, 0, -4)], 2: [(150, 0, -5), (0, 120, 4)],
             3: [(215, 0, -6), (110, 110, 4), (0, 220, -3)],
             4: [(230, 0, -6), (155, 110, 4), (78, 220, -3), (0, 320, 5)]}
    lay = steps.get(len(cards), [])
    out = ""
    for i, c in enumerate(cards):
        top, left, rot = lay[i]
        z = len(cards) - i
        badge = (f' <span class="badge b-lock">{rich(c["badge"])}</span>') if c.get("badge") else ""
        out += (f'<div class="fcard" style="top:{top}px; left:{left}px; transform:rotate({rot}deg); z-index:{z};">'
                f'<div class="no">{rich(c.get("no"))}{badge}</div>'
                f'<div class="t">{rich(c.get("title"))}</div>'
                f'<div class="d">{rich(c.get("desc"))}</div></div>')
    return f"""
<div class="card">
  <div class="grain"></div><div class="frame"></div>
  <div class="col" style="padding-bottom:140px;">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <h2 style="margin:20px 0 6px;">{rich(s.get('title'))}</h2>
    <div class="fanwrap" style="height:520px; margin-top:34px;">{out}</div>
    <p class="lead" style="margin-top:10px; font-size:26px;">{rich(s.get('lead'))}</p>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


def slide_cta(s, ctx):
    bg = ""
    if s.get("image"):
        bg = (f'<img src="{img_token(s["image"], 1000, 70)}" alt="" style="position:absolute; inset:0; '
              f'width:100%; height:100%; object-fit:cover; object-position:{s.get("image_position","center 40%")}; '
              'filter:contrast(1.1) brightness(.42) sepia(.15);">')
    title = s.get("title") or []
    if isinstance(title, str):
        title = [title]
    lines = "".join(f'<h1 class="gold">{rich(t)}</h1>' if i == len(title) - 1 else f"<h1>{rich(t)}</h1>"
                    for i, t in enumerate(title))
    action = (f'<div style="margin-top:26px; display:inline-block; background:var(--crimson); '
              f'color:#fff; font-weight:900; font-size:30px; padding:18px 34px; letter-spacing:.02em;">'
              f'{rich(s["action"])}</div>') if s.get("action") else ""
    card_cls = "card onimg" if s.get("image") else "card"
    return f"""
<div class="{card_cls}">
  {bg}<div class="grain"></div><div class="frame"></div>
  <div class="col">
    <div><span class="kicker">{rich(s.get('kicker'))}</span></div>
    <div style="margin-top:auto;">
      {lines}
      <div class="divider"></div>
      <p class="lead">{rich(s.get('lead'))}</p>
      {action}
      {credit_line(s.get('credit'))}
    </div>
  </div>
  {page_chrome(ctx['no'], ctx['total'], ctx['brand'])}
</div>"""


BUILDERS = {
    "cover": slide_cover, "photo": slide_photo, "duo": slide_duo, "panorama": slide_panorama,
    "bignum": slide_bignum, "timeline": slide_timeline, "list": slide_list, "tiers": slide_tiers,
    "quote": slide_quote, "fan": slide_fan, "cta": slide_cta,
}

IMAGE_LAYOUTS = {"photo", "duo", "panorama"}


# ─────────────────────────── 스펙 검사 ───────────────────────────
def check_spec(spec: dict, base_dir: Path) -> tuple[list[str], list[str]]:
    """(치명 오류, 경고) 목록으로 반환. 렌더 전에 넘침·누락을 잡는다."""
    errors, warns = [], []
    slides = spec.get("slides")
    if not isinstance(slides, list) or not slides:
        return ["slides 배열이 비어 있습니다"], warns
    n = len(slides)
    if n < MIN_SLIDES:
        warns.append(f"카드 {n}장 — 인스타 캐러셀은 6~10장이 표준입니다(내용이 적으면 6장 허용)")
    if n > MAX_SLIDES:
        errors.append(f"카드 {n}장 — 인스타 캐러셀 최대 10장입니다. 서사를 병합하세요")

    for i, s in enumerate(slides, 1):
        lay = s.get("layout")
        tag = f"{i}번 카드({lay})"
        if lay not in LAYOUTS:
            errors.append(f"{tag}: 알 수 없는 layout — 사용 가능: {', '.join(LAYOUTS)}")
            continue

        # 제목 줄 수
        t = s.get("title")
        if isinstance(t, list) and len(t) > 2:
            warns.append(f"{tag}: 제목이 {len(t)}줄 — 2줄을 넘으면 세로 예산을 밀어냅니다")

        # 리드 길이 (한글 기준 대략 45자/줄, 3줄 = 135자)
        lead = re.sub(r"\*\*", "", str(s.get("lead") or ""))
        if len(lead) > 140:
            warns.append(f"{tag}: 리드 {len(lead)}자 — 140자(약 3줄)를 넘으면 하단 표기와 충돌 위험")

        # 이미지 존재·출처
        imgs = []
        if s.get("image"):
            imgs.append(s["image"])
        imgs += list(s.get("images") or [])
        for p in imgs:
            if not (base_dir / p).exists() and not Path(p).is_absolute():
                errors.append(f"{tag}: 이미지 파일 없음 — {p}")
        if imgs and not s.get("credit") and lay != "cta":
            warns.append(f"{tag}: 이미지에 credit(출처)이 없습니다 — 게시물 신뢰·권리 고지에 필수")

        # 레이아웃별 필수 필드
        need = {
            "cover": ["kicker", "lead"], "photo": ["image", "title"], "duo": ["images"],
            "panorama": ["images"], "bignum": ["number"], "timeline": ["events"],
            "list": ["items"], "tiers": ["tiers"], "quote": ["quote"], "fan": ["cards"],
            "cta": ["title"], "photo": ["image"],
        }.get(lay, [])
        for k in need:
            if not s.get(k):
                errors.append(f"{tag}: 필수 필드 '{k}' 누락")
        if lay in ("duo", "panorama") and len(list(s.get("images") or [])) < 2:
            warns.append(f"{tag}: 이미지가 1장 — 최소 2장을 권장")
        if lay == "timeline" and len(list(s.get("events") or [])) > 5:
            warns.append(f"{tag}: 타임라인 이벤트 5개 초과 — 4개 안팎이 읽기 좋습니다")
        if lay == "list" and len(list(s.get("items") or [])) > 4:
            warns.append(f"{tag}: 목록 4행 초과 — 한 카드에 4행이 한계입니다")
        if lay == "tiers" and len(list(s.get("tiers") or [])) != 3:
            warns.append(f"{tag}: tiers는 3열이 기본입니다")
        if lay == "fan" and len(list(s.get("cards") or [])) > 4:
            warns.append(f"{tag}: 부채꼴 스택은 4장까지")

    # 아키타입 다양성 — 스킬의 규칙(3종 이상 섞기)
    kinds = {s.get("layout") for s in slides}
    if len(kinds) < 3:
        warns.append(f"레이아웃 아키타입 {len(kinds)}종 — 한 캐러셀에 3종 이상 섞어야 스와이프가 산다")
    return errors, warns


def print_report(errors, warns):
    for w in warns:
        print(f"  ⚠  {w}")
    for e in errors:
        print(f"  ✖  {e}")
    if not errors and not warns:
        print("  ✔  스펙 검사 통과 — 넘침 위험 없음")


# ─────────────────────────── 빌드 ───────────────────────────
def build(spec: dict, spec_path: Path) -> str:
    global BASE_DIR
    BASE_DIR = spec_path.parent.resolve()
    total = len(spec["slides"])
    brand = spec.get("brand", "")
    theme = spec.get("theme") or {}
    theme_css = ""
    mapping = {"bg": "--bg", "panel": "--panel", "cream": "--cream",
               "accent": "--gold", "second": "--crimson", "sub": "--sub",
               "body": "--body", "line": "--line", "quotebg": "--quote-bg", "frame": "--frame"}
    decls = " ".join(f"{mapping[k]}:{v};" for k, v in theme.items() if k in mapping)
    if decls:
        theme_css = f"<style>:root{{{decls}}}</style>"

    cards = []
    for i, s in enumerate(spec["slides"], 1):
        ctx = {"no": i, "total": total, "brand": brand}
        cards.append(BUILDERS[s["layout"]](s, ctx))

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{html.escape(spec.get("title", "carousel"))} — insta-carousel</title>
{style_block()}
{theme_css}
<style>body{{background:#000;padding:40px 20px;}}.card{{margin:0 auto 56px;}}</style>
</head>
<body>
{''.join(cards)}
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="캐러셀 스펙(JSON) → PNG")
    ap.add_argument("spec", help="carousel.json 경로")
    ap.add_argument("--outdir", default="carousel_out")
    ap.add_argument("--check", action="store_true", help="스펙 검사만 하고 끝낸다")
    ap.add_argument("--no-render", action="store_true", help="HTML 생성까지만")
    ap.add_argument("--browser", default=None, help="Chrome/Edge 실행 경로")
    ap.add_argument("--no-sandbox", action="store_true", help="컨테이너·CI에서 Chrome 샌드박스 끄기")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    print(f"[스펙] {spec_path.name} — 카드 {len(spec.get('slides', []))}장")
    errors, warns = check_spec(spec, spec_path.parent)
    print_report(errors, warns)
    if errors:
        sys.exit("\n[중단] 치명 오류를 먼저 고치세요.")
    if args.check:
        return

    out = Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / "carousel.html"
    html_path.write_text(build(spec, spec_path), encoding="utf-8")
    print(f"[1/2] 카드 HTML → {html_path}")

    if args.no_render:
        return

    cmd = [sys.executable, str(RENDERER), str(html_path), "--outdir", str(out),
           "--expect", str(len(spec["slides"]))]
    size = spec.get("size")
    if size:
        cmd += ["--size", size]
    if args.browser:
        cmd += ["--browser", args.browser]
    if args.no_sandbox:
        cmd += ["--no-sandbox"]
    print(f"[2/2] PNG 렌더: {' '.join(Path(c).name if c.endswith('.py') else c for c in cmd[1:])}\n")
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
