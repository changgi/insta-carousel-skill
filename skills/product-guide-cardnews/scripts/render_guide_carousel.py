#!/usr/bin/env python3
"""Guide-type card news renderer — product / feature / policy guides.

Deck JSON -> single HTML -> per-slide PNG (1080x1350, 4:5).

Design reference: Meta "New! On Facebook" guide decks
(white cover with outline type, brand-colour body slides, iPhone mockups,
rounded glow highlight callouts, circular badge footer with series + arrow).

Usage
-----
    python scripts/render_guide_carousel.py deck.json --outdir out
    python scripts/render_guide_carousel.py deck.json --outdir out --only 1,3
    python scripts/render_guide_carousel.py deck.json --outdir out --no-render
    python scripts/render_guide_carousel.py deck.json --outdir out --caption captions.md

The renderer writes:
    out/deck.html          self-contained HTML (fonts + images inlined)
    out/slides/01.png ...  one PNG per slide, exactly 1080x1350
    out/render.json        slide manifest (type, file, hash, size)

Callout geometry is resolved after layout by the page itself: a callout points
at a real element (`anchor`) or at a normalised rect of a screenshot
(`anchor` = "x,y,w,h" in 0..1), so the drawn box always hugs the UI element it
explains. `check_guide_carousel.py` re-measures that match independently.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import mimetypes
import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CANVAS_W, CANVAS_H = 1080, 1350

# The Playwright driver inherits the environment when it starts, before any
# launch() call, so the browser's shared libraries must be on the path here.
_LIB = Path("/workspace/.libs/chromerun")
if _LIB.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(_LIB) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )

DEFAULT_THEME = {
    "brand": "#0A63F5",
    "brand_deep": "#0648B4",
    "cover_bg": "#FFFFFF",
    "body_bg": "#0A63F5",
    "on_brand": "#FFFFFF",
    "callout": "#A9CEFF",
    "ink": "#0B1220",
    "font_ko": "Noto Sans KR",
    "font_latin": "Noto Sans KR",
    "margin_x": 72,
    "margin_top": 64,
    "margin_bottom": 48,
}


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def esc(text) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def rich(text: str) -> str:
    """Inline markup: **bold**, `code`, and newlines -> <br>."""
    out = esc(text)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"`(.+?)`", r"<code>\1</code>", out)
    out = out.replace("\n", "<br>")
    return out


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def theme_of(deck: dict) -> dict:
    theme = dict(DEFAULT_THEME)
    theme.update(deck.get("theme") or {})
    return theme


# --------------------------------------------------------------------------
# phone screens
# --------------------------------------------------------------------------
def _status_bar() -> str:
    return (
        '<div class="statusbar"><span class="sb-time">9:41</span>'
        '<span class="sb-right"><i class="sb-net"></i><i class="sb-wifi"></i><i class="sb-bat"></i></span></div>'
    )


def _block_html(block: dict, theme: dict) -> str:
    kind = block.get("type")
    anchor = block.get("anchor")
    a = f' data-anchor="{esc(anchor)}"' if anchor else ""

    if kind == "doc":  # document header card
        meta = f'<div class="doc-meta">{esc(block.get("meta", ""))}</div>' if block.get("meta") else ""
        lines = "".join(f'<div class="doc-line">{rich(line)}</div>' for line in block.get("lines", []))
        return (
            f'<div class="blk doc-card"{a}>{meta}'
            f'<div class="doc-title">{rich(block.get("title", ""))}</div>{lines}</div>'
        )

    if kind == "candidates":  # lacuna candidate rows
        rows = []
        for item in block.get("items", []):
            cls = "cand primary" if item.get("primary") else "cand"
            note = f'<div class="cand-note">{esc(item.get("note", ""))}</div>' % () if item.get("note") else ""
            rows.append(
                f'<div class="{cls}"><div class="cand-word">{esc(item.get("word", ""))}</div>'
                f'<div class="cand-score">{esc(item.get("score", ""))}</div>{note}</div>'
            )
        head = f'<div class="blk-head">{esc(block.get("head", ""))}</div>' if block.get("head") else ""
        return f'<div class="blk cand-wrap"{a}>{head}{"".join(rows)}</div>'

    if kind == "chips":
        head = f'<div class="blk-head">{esc(block.get("head", ""))}</div>' if block.get("head") else ""
        chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in block.get("items", []))
        return f'<div class="blk"{a}>{head}<div class="chips">{chips}</div></div>'

    if kind == "note":
        tone = block.get("tone", "info")
        return f'<div class="blk note {esc(tone)}"{a}>{rich(block.get("text", ""))}</div>'

    if kind == "button":
        return f'<div class="blk btn-row"{a}><span class="btn">{esc(block.get("label", ""))}</span></div>'

    if kind == "list":
        rows = []
        for item in block.get("items", []):
            chev = '<span class="chev">›</span>' if item.get("chev") else ""
            toggle = '<span class="toggle on"><i></i></span>' if item.get("toggle") else ""
            badge = f'<span class="row-badge">{esc(item["badge"])}</span>' if item.get("badge") else ""
            sub = f'<div class="row-sub">{rich(item.get("sub", ""))}</div>' if item.get("sub") else ""
            icon = f'<span class="row-icon">{esc(item.get("icon", ""))}</span>'
            rows.append(
                f'<div class="row" data-anchor="{esc(item.get("anchor", ""))}">{icon}'
                f'<div class="row-main"><div class="row-title">{rich(item.get("title", ""))}{badge}</div>{sub}</div>'
                f"{toggle}{chev}</div>"
            )
        head = f'<div class="blk-head">{esc(block.get("head", ""))}</div>' if block.get("head") else ""
        return f'<div class="blk list"{a}>{head}{"".join(rows)}</div>'

    if kind == "text":
        return f'<div class="blk plain"{a}>{rich(block.get("text", ""))}</div>'

    if kind == "hero":  # big image area with a caption chip
        src = block.get("src")
        img = f'<img class="hero-img" src="{src}" alt="">' if src else '<div class="hero-img hero-empty"></div>'
        cap = f'<div class="hero-cap">{esc(block.get("caption", ""))}</div>' if block.get("caption") else ""
        return f'<div class="blk hero"{a}>{img}{cap}</div>'

    if kind == "spacer":
        h = block.get("height", 24)
        return f'<div class="blk spacer" style="height:{h}px"{a}></div>'

    raise ValueError(f"unknown screen block type: {kind}")


def screen_html(screen: dict, theme: dict, device_id: str, base_dir: Path, callouts=None, label_above=False) -> str:
    """A device frame with either a declarative UI screen or a real screenshot."""
    kind = screen.get("kind", "ui")
    label = screen.get("label")
    label_html = ""
    if label:
        label_html = f'<div class="device-label">{esc(label)}</div>' 

    if kind == "image":
        src = screen["src"]
        p = Path(src)
        if not p.is_absolute():
            p = (base_dir / p).resolve()
        fit = screen.get("fit", "cover")
        inner = f'<img class="shot" style="object-fit:{esc(fit)}" src="{data_uri(p)}" alt="">'
    else:
        nav = ""
        if screen.get("nav"):
            n = screen["nav"]
            back = '<span class="nav-back">‹</span>' if n.get("back", True) else ""
            nav = f'<div class="nav">{back}<div class="nav-title">{esc(n.get("title", ""))}</div><span class="nav-more">⋯</span></div>'
        status = _status_bar() if screen.get("statusbar", True) else ""
        blocks = "".join(_block_html(b, theme) for b in screen.get("blocks", []))
        footnote = (
            f'<div class="screen-foot">{esc(screen["footnote"])}</div>' if screen.get("footnote") else ""
        )
        tabbar = ""
        if screen.get("tabbar"):
            items = "".join(
                f'<span class="tab {"on" if i == 0 else ""}"><i></i>{esc(t)}</span>'
                for i, t in enumerate(screen["tabbar"])
            )
            tabbar = f'<div class="tabbar">{items}</div>'
        inner = f'{status}{nav}<div class="screen-body">{blocks}{footnote}</div>{tabbar}<div class="homebar"></div>'

    marks = callouts_html(callouts, device_id) if callouts else ""
    label_a, label_b = (label_html, "") if label_above else ("", label_html)
    return (
        f'<div class="device" data-device="{esc(device_id)}">{label_a}'
        f'<div class="frame"><div class="screen">{inner}</div></div>{label_b}{marks}'
        f'</div>'
    )


def callout_html(c: dict) -> str:
    """A rounded glow box. Resolved after layout against its anchor."""
    anchor = c.get("anchor")
    target = c.get("target")
    pad = c.get("pad", 10)
    radius = c.get("radius", 26)
    attrs = [f'data-pad="{pad}"', f'data-radius="{radius}"']
    if anchor:
        # "x,y,w,h" (0..1) is a measured rect inside a screenshot; a bare word
        # names a UI element of this deck and is wired as data-target.
        if len([v for v in str(anchor).split(",") if v.strip()]) == 4:
            attrs.append(f'data-anchor="{esc(anchor)}"')
        else:
            attrs.append(f'data-target="{esc(anchor)}"')
    if target:
        attrs.append(f'data-target="{esc(target)}"')
    return f'<div class="callout" {" ".join(attrs)}></div>'


def callouts_html(callouts, device_id=None) -> str:
    if not callouts:
        return ""
    out = []
    for c in callouts:
        if device_id and c.get("device") not in (None, device_id):
            continue
        out.append(callout_html(c))
    return "".join(out)


# --------------------------------------------------------------------------
# slides
# --------------------------------------------------------------------------
def cover_html(slide: dict, theme: dict, idx: int) -> str:
    brand = theme["brand"]
    icon = slide.get("icon", theme.get("icon", ""))
    outline = slide.get("outline") or ""
    outline_lines = "".join(f"<span>{esc(x)}</span>" for x in outline.split("|")) if outline else ""
    title = slide.get("title", "")
    arrow = '<div class="cover-arrow" aria-hidden="true"></div>' if slide.get("arrow", True) else ""
    eyebrow = f'<div class="cover-eyebrow" data-role="eyebrow">{esc(slide["eyebrow"])}</div>' if slide.get("eyebrow") else ""
    foot = ""
    if slide.get("foot"):
        foot = f'<div class="cover-foot" data-role="foot">{rich(slide["foot"])}</div>'
    mark = (
        f'<div class="brandmark" data-role="brandmark" style="background:{brand}">{esc(icon)}</div>'
        if icon
        else ""
    )
    return f"""
<section class="slide cover" data-slide="{idx}" data-type="cover" data-bg="{theme['cover_bg']}" style="background:{theme['cover_bg']}">
  <div class="cover-pad">
    <div class="cover-top">{mark}</div>
    {eyebrow}
    <div class="cover-outline" data-role="outline">{outline_lines}</div>
    {foot}
    <div class="cover-bottom">
      <h1 class="cover-title" data-role="title">{rich(title)}</h1>
    </div>
    {arrow}
  </div>
</section>"""


def split_html(slide: dict, theme: dict, idx: int) -> str:
    paras = "".join(f'<p class="body-p" data-fit>{rich(p)}</p>' for p in slide.get("body", []))
    screen = slide.get("screen") or {}
    dev = screen_html(screen, theme, "a", Path.cwd(), slide.get("callouts"))
    return f"""
<section class="slide body" data-slide="{idx}" data-type="split" data-bg="{theme['body_bg']}" style="background:{theme['body_bg']}">
  <div class="pad split">
    <div class="col-text">
      {paras}
    </div>
    <div class="col-visual">
      {dev}
    </div>
  </div>
  {footer_html(slide, theme)}
</section>"""


def dual_html(slide: dict, theme: dict, idx: int) -> str:
    top = "".join(f'<p class="body-p top-p" data-fit>{rich(p)}</p>' for p in slide.get("top", []))
    screens = slide.get("screens", [])
    devs = []
    for i, sc in enumerate(screens):
        did = chr(ord("a") + i)
        devs.append(f'<div class="dual-slot">{screen_html(sc, theme, did, Path.cwd(), slide.get("callouts"), label_above=True)}</div>')
    return f"""
<section class="slide body" data-slide="{idx}" data-type="dual" data-bg="{theme['body_bg']}" style="background:{theme['body_bg']}">
  <div class="pad dual">
    <div class="dual-top">{top}</div>
    <div class="dual-phones">{''.join(devs)}</div>
  </div>
  {footer_html(slide, theme)}
</section>"""


def checklist_html(slide: dict, theme: dict, idx: int) -> str:
    intro = "".join(f'<p class="body-p intro-p" data-fit>{rich(p)}</p>' for p in slide.get("intro", []))
    items = []
    for it in slide.get("items", []):
        items.append(
            '<div class="ck-item" data-fit>'
            '<span class="ck-mark" aria-hidden="true"></span>'
            f'<div class="ck-main"><div class="ck-title">{rich(it.get("title", ""))}</div>'
            f'<div class="ck-body">{rich(it.get("body", ""))}</div></div></div>'
        )
    screen = slide.get("screen") or {}
    dev = screen_html(screen, theme, "a", Path.cwd(), slide.get("callouts"))
    return f"""
<section class="slide body" data-slide="{idx}" data-type="checklist" data-bg="{theme['body_bg']}" style="background:{theme['body_bg']}">
  <div class="pad checklist">
    <div class="col-text">
      {intro}
      <div class="ck-list">{''.join(items)}</div>
    </div>
    <div class="col-visual">
      {dev}
    </div>
  </div>
  {footer_html(slide, theme)}
</section>"""


def text_html(slide: dict, theme: dict, idx: int) -> str:
    head = f'<h2 class="text-head" data-role="headline" data-fit>{rich(slide["headline"])}</h2>' if slide.get("headline") else ""
    paras = "".join(f'<p class="body-p text-p" data-fit>{rich(p)}</p>' for p in slide.get("body", []))
    extra = ""
    if slide.get("cta"):
        cta = slide["cta"]
        extra = (
            f'<div class="cta" data-role="cta"><div class="cta-k">{esc(cta.get("kicker", ""))}</div>'
            f'<div class="cta-v">{rich(cta.get("value", ""))}</div></div>'
        )
    return f"""
<section class="slide body" data-slide="{idx}" data-type="text" data-bg="{theme['body_bg']}" style="background:{theme['body_bg']}">
  <div class="pad textonly">
    {head}
    {paras}
    {extra}
  </div>
  {footer_html(slide, theme)}
</section>"""


def footer_html(slide: dict, theme: dict) -> str:
    if slide.get("footer") is False:
        return ""
    icon = slide.get("footer_icon", theme.get("icon", ""))
    series = slide.get("footer_series", theme.get("series", ""))
    arrow = slide.get("arrow", True)
    arrow_html = '<div class="farrow" aria-hidden="true"></div>' if arrow else '<div class="farrow none"></div>'
    return (
        '<div class="footer" data-role="footer">'
        f'<div class="fbadge" data-role="footer-badge" style="background:{theme["on_brand"]};color:{theme["brand"]}">{esc(icon)}</div>'
        f'<div class="fseries" data-role="footer-series">{esc(series)}</div>{arrow_html}</div>'
    )



REQUIRED = {
    "cover": ("outline", "title"),
    "split": ("body", "screen"),
    "dual": ("top", "screens"),
    "checklist": ("items", "screen"),
    "text": ("body",),
}


def validate_deck(deck: dict, base_dir: Path) -> list:
    """Structure check mirroring schema/deck.schema.json (no external deps)."""
    errs = []
    slides = deck.get("slides")
    if not isinstance(slides, list) or not 3 <= len(slides) <= 10:
        errs.append("slides 는 3~10장 배열이어야 합니다")
        return errs

    theme = deck.get("theme") or {}
    for key in ("brand", "body_bg", "on_brand"):
        v = theme.get(key, DEFAULT_THEME.get(key, ""))
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v)):
            errs.append(f"theme.{key} 는 #RRGGBB 형식이어야 합니다 ({v!r})")

    for i, s in enumerate(slides, start=1):
        kind = s.get("type")
        if kind not in REQUIRED:
            errs.append(f"slide {i}: 알 수 없는 type {kind!r}")
            continue
        for key in REQUIRED[kind]:
            if not s.get(key):
                errs.append(f"slide {i} ({kind}): '{key}' 필수")
        if kind == "dual" and len(s.get("screens") or []) != 2:
            errs.append(f"slide {i} (dual): screens 는 정확히 2개")
        if kind == "checklist" and not 2 <= len(s.get("items") or []) <= 3:
            errs.append(f"slide {i} (checklist): items 는 2~3개")
        if len(s.get("callouts") or []) > 2:
            errs.append(f"slide {i}: callouts 는 최대 2개")
        for sc in [s.get("screen")] + list(s.get("screens") or []):
            if not sc:
                continue
            if sc.get("kind") == "image":
                src = Path(sc.get("src", ""))
                if not src.is_absolute():
                    src = base_dir / src
                if not src.is_file():
                    errs.append(f"slide {i}: 이미지 화면 파일 없음 — {sc.get('src')}")
            for b in sc.get("blocks") or []:
                if b.get("type") not in ("doc", "candidates", "chips", "note", "list", "button",
                                         "text", "hero", "spacer"):
                    errs.append(f"slide {i}: 알 수 없는 화면 블록 {b.get('type')!r}")
        # callout targets must exist somewhere in the deck's screens
        names = set()
        for sc in [s.get("screen")] + list(s.get("screens") or []):
            for b in (sc or {}).get("blocks") or []:
                if b.get("anchor"):
                    names.add(b["anchor"])
                for it in b.get("items") or []:
                    if isinstance(it, dict) and it.get("anchor"):
                        names.add(it["anchor"])
        for c in s.get("callouts") or []:
            a = str(c.get("anchor", ""))
            if a and len([v for v in a.split(",") if v.strip()]) == 4:
                try:
                    [float(v) for v in a.split(",")]
                except ValueError:
                    errs.append(f"slide {i}: 콜아웃 정규화 좌표 형식 오류 — {a!r}")
            elif a and a not in names:
                errs.append(f"slide {i}: 콜아웃 대상 '{a}' 를 화면에서 찾을 수 없음")
    return errs


# --------------------------------------------------------------------------
# document
# --------------------------------------------------------------------------
CSS = r"""
@font-face{{font-family:'GuideKR';src:local('Noto Sans KR');font-weight:100 900;}}
*{{box-sizing:border-box;margin:0;padding:0;}}
html,body{{background:#e9edf4;}}
body{{font-family:'{font}',sans-serif;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;}}
.slide{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:var(--bg);color:var(--on-brand);word-break:keep-all;overflow-wrap:break-word;}}
.slide + .slide{{margin-top:40px;}}
.slide .pad{{position:absolute;inset:0;padding:{mt}px {mx}px {mb}px;}}
.postertip{{display:none;}}

/* ---------- cover ---------- */
.cover{{color:{brand};background:#fff;}}
.cover-pad{{position:absolute;inset:0;padding:{mt}px {mx}px 96px;display:flex;flex-direction:column;}}
.cover-top{{display:flex;justify-content:flex-end;}}
.brandmark{{width:96px;height:96px;border-radius:50%;display:flex;align-items:center;justify-content:center;
  color:#fff;font-size:46px;font-weight:700;letter-spacing:-1px;}}
.cover-eyebrow{{margin-top:34px;font-size:30px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:{brand};opacity:.9;}}
.cover-outline{{margin-top:22px;font-size:104px;font-weight:800;line-height:.98;letter-spacing:-3px;color:transparent;
  -webkit-text-stroke:3px {brand};}}
.cover-outline span{{display:block;}}
.cover-bottom{{margin-top:auto;}}
.cover-title{{font-size:101px;font-weight:800;line-height:1.02;letter-spacing:-3.4px;color:{brand};max-width:880px;}}
.cover-foot{{margin-top:30px;font-size:27px;font-weight:600;line-height:1.45;color:{brand};opacity:.72;max-width:700px;}}
.cover-arrow{{position:absolute;right:{mx}px;bottom:96px;width:96px;height:96px;}}
.cover-arrow::before{{content:"";position:absolute;left:8px;top:44px;width:80px;height:8px;border-radius:4px;background:{brand};}}
.cover-arrow::after{{content:"";position:absolute;right:8px;top:20px;width:52px;height:52px;border-top:8px solid {brand};
  border-right:8px solid {brand};transform:rotate(45deg);border-radius:3px;}}

/* ---------- body text ---------- */
.body{{--on-brand:{on_brand};}}
.body-p{{font-size:37px;font-weight:500;line-height:1.52;letter-spacing:-.4px;color:{on_brand};}}
.body-p + .body-p{{margin-top:26px;}}
.body-p strong{{font-weight:800;}}
.body-p code{{font-family:'GuideKR',monospace;font-size:.92em;font-weight:700;background:rgba(255,255,255,.16);
  border-radius:8px;padding:1px 8px;}}
.split{{display:flex;gap:44px;}}
.col-text{{width:460px;padding-top:26px;display:flex;flex-direction:column;}}
.col-visual{{position:relative;width:486px;margin-left:auto;margin-top:44px;}}

/* ---------- device ---------- */
.device{{position:relative;width:486px;}}
.frame{{position:relative;border-radius:54px;background:#fff;padding:9px;
  box-shadow:0 0 0 3px rgba(255,255,255,.55), 0 24px 60px rgba(4,28,74,.35);}}
.screen{{position:relative;border-radius:46px;overflow:hidden;background:#fff;color:#0b1220;
  width:468px;height:1014px;display:flex;flex-direction:column;}}
.device-label{{margin-top:18px;text-align:center;font-size:26px;font-weight:700;color:{on_brand};opacity:.82;}}
.statusbar{{display:flex;justify-content:space-between;align-items:center;padding:16px 26px 4px;font-size:21px;font-weight:700;color:#0b1220;}}
.sb-right{{display:flex;gap:6px;align-items:center;}}
.sb-net,.sb-wifi,.sb-bat{{display:block;height:14px;border-radius:3px;background:#0b1220;}}
.sb-net{{width:20px;}}
.sb-wifi{{width:18px;opacity:.85;}}
.sb-bat{{width:26px;}}
.nav{{position:relative;display:flex;align-items:center;justify-content:center;padding:10px 22px 14px;border-bottom:1px solid #eef1f5;}}
.nav-back{{position:absolute;left:20px;font-size:34px;line-height:1;color:#2C3850;top:6px;}}
.nav-title{{font-size:25px;font-weight:800;letter-spacing:-.3px;color:#0b1220;}}
.nav-more{{position:absolute;right:20px;font-size:26px;color:#5F6B7F;top:8px;}}
.screen-body{{flex:1;padding:16px 20px 20px;display:flex;flex-direction:column;gap:14px;overflow:hidden;}}
.blk{{position:relative;}}
.blk-head{{font-size:19px;font-weight:800;color:#59647A;letter-spacing:-.2px;margin-bottom:10px;}}
.doc-card{{border:1.5px solid #e6eaf1;border-radius:20px;padding:18px 18px 16px;background:#fff;}}
.doc-meta{{font-size:17px;font-weight:700;color:#5A657A;letter-spacing:.2px;}}
.doc-title{{margin-top:6px;font-size:26px;font-weight:800;letter-spacing:-.4px;color:#0b1220;}}
.doc-line{{margin-top:10px;font-size:20px;line-height:1.5;color:#2C3850;}}
.doc-line code{{background:#eef3ff;color:#0a63f5;font-weight:700;border-radius:6px;padding:1px 6px;}}
.cand-wrap{{border:1.5px solid #e6eaf1;border-radius:20px;padding:16px;background:#fbfcfe;}}
.cand{{display:flex;align-items:baseline;gap:10px;padding:10px 12px;border-radius:12px;}}
.cand + .cand{{margin-top:6px;}}
.cand.primary{{background:#eaf1ff;}}
.cand-word{{font-size:30px;font-weight:800;color:#0b1220;letter-spacing:2px;}}
.cand-score{{font-size:20px;font-weight:800;color:#0a63f5;}}
.cand-note{{font-size:17px;color:#59647A;font-weight:600;}}
.chips{{display:flex;flex-wrap:wrap;gap:8px;}}
.chip{{font-size:17px;font-weight:700;color:#2C3850;background:#f0f3f8;border-radius:999px;padding:6px 12px;}}
.note{{border-radius:16px;padding:14px 16px;font-size:18px;line-height:1.45;font-weight:600;}}
.note.warn{{background:#fff4e5;color:#6B3F00;border:1.5px solid #ffd8a8;}}
.note.info{{background:#eef3ff;color:#0F326F;border:1.5px solid #cfe0ff;}}
.btn-row{{}}
.btn{{display:block;text-align:center;background:#0a63f5;color:#fff;font-size:21px;font-weight:800;border-radius:14px;padding:15px 10px;}}
.list{{border:1.5px solid #e6eaf1;border-radius:20px;overflow:hidden;background:#fff;}}
.row{{display:flex;align-items:center;gap:12px;padding:14px 16px;border-top:1px solid #eef1f5;}}
.list .row:first-of-type{{border-top:0;}}
.row-icon{{width:38px;height:38px;border-radius:11px;background:#eef3ff;color:#0a63f5;font-size:18px;font-weight:800;
  display:flex;align-items:center;justify-content:center;flex:0 0 auto;}}
.row-main{{flex:1;min-width:0;}}
.row-title{{font-size:21px;font-weight:800;color:#0b1220;display:flex;align-items:center;gap:8px;}}
.row-sub{{margin-top:3px;font-size:17px;font-weight:600;color:#59647A;}}
.row-badge{{font-size:14px;font-weight:800;color:#0a63f5;background:#eaf1ff;border-radius:6px;padding:2px 7px;}}
.chev{{color:#7C8798;font-size:26px;font-weight:700;}}
.toggle{{width:52px;height:30px;border-radius:999px;background:#dfe4ec;position:relative;flex:0 0 auto;}}
.toggle.on{{background:#0a63f5;}}
.toggle i{{position:absolute;top:3px;left:3px;width:24px;height:24px;border-radius:50%;background:#fff;}}
.toggle.on i{{left:25px;}}
.plain{{font-size:21px;line-height:1.5;color:#2C3850;font-weight:600;}}
.hero-img{{width:100%;height:300px;object-fit:cover;border-radius:18px;display:block;}}
.hero-empty{{background:#eef1f5;}}
.hero-cap{{margin-top:8px;font-size:17px;font-weight:600;color:#59647A;}}
.screen-foot{{margin-top:auto;padding-top:14px;font-size:15px;font-weight:600;color:#5F6B7F;letter-spacing:.1px;}}
.tabbar{{display:flex;justify-content:space-around;padding:12px 10px 12px;border-top:1px solid #eef1f5;}}
.homebar{{flex:0 0 auto;width:150px;height:6px;border-radius:4px;background:#0b1220;opacity:.9;margin:6px auto 12px;}}
.tab{{font-size:15px;font-weight:700;color:#5F6B7F;display:flex;flex-direction:column;align-items:center;gap:5px;}}
.tab i{{display:block;width:22px;height:22px;border-radius:6px;background:#cfd6e2;}}
.tab.on{{color:#0a63f5;}}
.tab.on i{{background:#0a63f5;}}
.shot{{width:100%;height:100%;display:block;background:#0b1220;}}

/* ---------- callout ---------- */
.callout{{position:absolute;border:5px solid {callout};border-radius:26px;pointer-events:none;
  box-shadow:0 0 0 2px rgba(255,255,255,.28),
             0 0 38px 12px color-mix(in srgb, {callout} 68%, transparent),
             inset 0 0 26px color-mix(in srgb, {callout} 26%, transparent);}}

/* ---------- dual ---------- */
.dual{{display:flex;flex-direction:column;}}
.dual-top{{}}
.top-p{{font-size:35px;line-height:1.48;}}
.dual-phones{{margin-top:34px;display:flex;gap:34px;justify-content:center;align-items:flex-start;}}
.dual-slot{{position:relative;width:432px;}}
.dual-slot .device,.dual-slot .frame{{width:432px;}}
.dual-slot .screen{{width:414px;height:897px;}}
.dual-slot .device-label{{font-size:24px;margin:0 0 16px;opacity:.75;}}
.dual-slot .body-p{{font-size:34px;}}

/* ---------- checklist ---------- */
.checklist{{display:flex;gap:44px;}}
.intro-p{{font-size:34px;line-height:1.45;}}
.ck-list{{margin-top:30px;}}
.ck-item{{display:flex;gap:14px;}}
.ck-item + .ck-item{{margin-top:26px;}}
.ck-mark{{flex:0 0 auto;width:30px;height:30px;margin-top:6px;position:relative;}}
.ck-mark::before{{content:"";position:absolute;left:2px;top:14px;width:20px;height:6px;border-radius:3px;background:{on_brand};transform:rotate(45deg);}}
.ck-mark::after{{content:"";position:absolute;left:12px;top:4px;width:12px;height:26px;border-radius:3px;background:{on_brand};transform:rotate(40deg);}}
.ck-title{{font-size:31px;font-weight:800;line-height:1.3;letter-spacing:-.4px;}}
.ck-body{{margin-top:8px;font-size:26px;font-weight:500;line-height:1.45;color:rgba(255,255,255,.9);}}

/* ---------- text only ---------- */
.slide .textonly{{display:flex;flex-direction:column;justify-content:center;padding-right:150px;padding-bottom:120px;}}
.text-p{{font-size:38px;line-height:1.62;letter-spacing:-.4px;max-width:890px;}}
.text-p + .text-p{{margin-top:30px;}}
.text-head{{font-size:66px;font-weight:800;line-height:1.18;letter-spacing:-2.4px;margin-bottom:46px;max-width:840px;}}
.cta{{margin-top:56px;border-top:2px solid rgba(255,255,255,.35);padding-top:26px;}}
.cta-k{{font-size:24px;font-weight:700;letter-spacing:1px;opacity:.8;text-transform:uppercase;}}
.cta-v{{margin-top:10px;font-size:33px;font-weight:800;letter-spacing:-.4px;line-height:1.35;overflow-wrap:anywhere;}}

/* ---------- footer ---------- */
.footer{{position:absolute;left:{mx}px;right:{mx}px;bottom:56px;height:96px;display:flex;align-items:center;gap:22px;}}
.fbadge{{width:78px;height:78px;border-radius:50%;display:flex;align-items:center;justify-content:center;
  font-size:36px;font-weight:700;flex:0 0 auto;}}
.fseries{{font-size:32px;font-weight:600;letter-spacing:-.2px;color:{on_brand};}}
.farrow{{margin-left:auto;position:relative;width:74px;height:74px;}}
.farrow::before{{content:"";position:absolute;left:2px;top:34px;width:62px;height:7px;border-radius:4px;background:{on_brand};}}
.farrow::after{{content:"";position:absolute;right:2px;top:14px;width:40px;height:40px;border-top:7px solid {on_brand};
  border-right:7px solid {on_brand};transform:rotate(45deg);border-radius:3px;}}
.farrow.none{{visibility:hidden;}}
"""

JS = r"""
function layoutCallouts(){
  document.querySelectorAll('.slide').forEach(function(slide){
    slide.querySelectorAll('.callout').forEach(function(c){
      var dev = c.closest('.device');
      if(!dev) return;
      var dr = dev.getBoundingClientRect();
      var pad = parseFloat(c.dataset.pad || '10');
      var target = null;
      if(c.dataset.anchor){
        var scr = dev.querySelector('.screen');
        var sr = scr.getBoundingClientRect();
        var v = c.dataset.anchor.split(',').map(Number);
        target = {left: sr.left + v[0]*sr.width, top: sr.top + v[1]*sr.height,
                  width: v[2]*sr.width, height: v[3]*sr.height};
      } else if(c.dataset.target){
        var el = dev.querySelector('[data-anchor="'+c.dataset.target+'"]');
        if(!el) return;
        target = el.getBoundingClientRect();
      }
      if(!target) return;
      c.style.borderRadius = (c.dataset.radius || 26) + 'px';
      var left = target.left - dr.left - pad;
      var top = target.top - dr.top - pad;
      var w = target.width + pad*2;
      var h = target.height + pad*2;
      c.style.left = left + 'px';
      c.style.top = top + 'px';
      c.style.width = w + 'px';
      c.style.height = h + 'px';
    });
  });
}
window.__guideLayout = layoutCallouts;
document.addEventListener('DOMContentLoaded', function(){ layoutCallouts(); });
"""


def build_document(deck: dict) -> str:
    theme = theme_of(deck)
    font = theme.get("font_ko", "Noto Sans KR")
    brand = theme["brand"]
    css = CSS.format(
        W=CANVAS_W, H=CANVAS_H, font=font, brand=brand,
        on_brand=theme["on_brand"], callout=theme["callout"],
        mx=theme["margin_x"], mt=theme["margin_top"], mb=theme["margin_bottom"],
    )
    slides = []
    for i, slide in enumerate(deck["slides"], start=1):
        kind = slide.get("type")
        if kind == "cover":
            slides.append(cover_html(slide, theme, i))
        elif kind == "split":
            slides.append(split_html(slide, theme, i))
        elif kind == "dual":
            slides.append(dual_html(slide, theme, i))
        elif kind == "checklist":
            slides.append(checklist_html(slide, theme, i))
        elif kind == "text":
            slides.append(text_html(slide, theme, i))
        else:
            raise ValueError(f"slide {i}: unknown type {kind!r}")
    meta = deck.get("meta") or {}
    title = meta.get("title", "guide card news")
    return f"""<!DOCTYPE html>
<html lang="{esc(meta.get('lang','ko'))}">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<style>{css}</style>
</head>
<body>
{''.join(slides)}
<script>{JS}</script>
</body>
</html>"""


def render(html_path: Path, outdir: Path, only=None, scale=1) -> list:
    from playwright.sync_api import sync_playwright

    outdir.mkdir(parents=True, exist_ok=True)
    manifest = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        page = browser.new_page(viewport={"width": CANVAS_W, "height": CANVAS_H},
                                device_scale_factor=scale)
        page.goto(html_path.resolve().as_uri())
        page.wait_for_timeout(400)
        page.evaluate("window.__guideLayout && window.__guideLayout()")
        page.wait_for_timeout(150)
        items = page.query_selector_all(".slide")
        for i, el in enumerate(items, start=1):
            if only and i not in only:
                continue
            kind = el.get_attribute("data-type")
            path = outdir / f"{i:02d}.png"
            el.scroll_into_view_if_needed()
            el.screenshot(path=str(path))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
            box = el.bounding_box()
            manifest.append({"index": i, "type": kind,
                             "file": str(path.relative_to(outdir.parent)),
                             "w": round(box["width"]), "h": round(box["height"]),
                             "sha256_16": digest})
        browser.close()
    return manifest


def caption_text(deck: dict) -> str:
    cap = deck.get("caption") or {}
    lines = []
    if cap.get("hook"):
        lines.append(cap["hook"])
        lines.append("")
    for para in cap.get("paragraphs", []):
        lines.append(para)
        lines.append("")
    if cap.get("bullets"):
        for b in cap["bullets"]:
            lines.append(f"· {b}")
        lines.append("")
    if cap.get("question"):
        lines.append(cap["question"])
        lines.append("")
    meta = deck.get("meta") or {}
    for key, label in (("source", "자료"), ("link", "링크"), ("credit", "제작")):
        if meta.get(key):
            lines.append(f"▪️ {label}: {meta[key]}")
    if cap.get("hashtags"):
        lines.append("")
        lines.append(" ".join(cap["hashtags"]))
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a guide-type card-news deck (1080x1350).")
    ap.add_argument("deck", type=Path)
    ap.add_argument("--outdir", type=Path, required=True)
    ap.add_argument("--only", default=None, help="comma separated 1-based slide numbers")
    ap.add_argument("--no-render", action="store_true", help="write HTML only")
    ap.add_argument("--caption", type=Path, default=None, help="write caption text here")
    ap.add_argument("--scale", type=int, default=1)
    args = ap.parse_args()

    deck = json.loads(args.deck.read_text(encoding="utf-8"))
    base = args.deck.resolve().parent
    errs = validate_deck(deck, base)
    if errs:
        for e in errs:
            print(f"deck: {e}", file=sys.stderr)
        return 2
    # screens with relative image paths resolve against the deck file
    for slide in deck.get("slides", []):
        for sc in [slide.get("screen")] + list(slide.get("screens", []) or []):
            if sc and sc.get("kind") == "image" and not Path(sc["src"]).is_absolute():
                sc["src"] = str((base / sc["src"]).resolve())

    args.outdir.mkdir(parents=True, exist_ok=True)
    doc = build_document(deck)
    html_path = args.outdir / "deck.html"
    html_path.write_text(doc, encoding="utf-8")
    print(f"html  {html_path}")

    only = {int(x) for x in args.only.split(",")} if args.only else None
    if not args.no_render:
        manifest = render(html_path, args.outdir / "slides", only=only, scale=args.scale)
        (args.outdir / "render.json").write_text(json.dumps({"deck": str(args.deck), "slides": manifest}, ensure_ascii=False, indent=2), encoding="utf-8")
        for m in manifest:
            print(f"slide {m['index']:02d} {m['type']:<9} {m['w']}x{m['h']}  {m['file']}")

    if args.caption:
        args.caption.parent.mkdir(parents=True, exist_ok=True)
        args.caption.write_text(caption_text(deck), encoding="utf-8")
        print(f"caption {args.caption}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
