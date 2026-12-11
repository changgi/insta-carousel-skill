#!/usr/bin/env python3
"""
render_ranking_carousel.py — TOP-N 랭킹 카운트다운 카드뉴스 렌더러 (4:5 · 1080×1350)

    python3 render_ranking_carousel.py --spec ranking.json --out ./out

산출물
-------
slide_01_cover.png / slide_02_rank07.png … slide_08_rank01.png
contact_sheet.jpg        전 슬라이드 한눈에 보기
caption.txt              인스타 캡션(5요소 + 해시태그)
layout.json              텍스트 잉크 박스·색·폰트(검증 하네스가 읽는 계약서)
assets/art_*.png         아이템 누끼(투명 PNG)
debug/under_*.png        글자 아래 실제 배경(대비 측정용)
debug/shadow_*.png       그림자 레이어(그림자 검증용)
manifest.json            렌더 메타(장수·해상도·테마·입력 해시)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rc_core as rc  # noqa: E402

# ------------------------------------------------------------------ 기본 레이아웃
LAYOUT = {
    "margin_x": 64,
    "margin_top": 56,
    "margin_bottom": 56,
    "badge_top": 44,
    "badge_right": 48,
    "cover_tag_size": 34,
    "cover_title_size": 100,
    "cover_title_max_width": 952,
    "cover_tag_y": 1002,
    "cover_title_y": 1046,
    "cover_title_leading": 1.14,
    "cover_bar_height_ratio": 0.88,
    "cover_bar_top_ratio": 0.22,
    "rank_size": 132,
    "rank_x": 64,
    "rank_y": 150,
    "rank_bar_height_ratio": 0.30,
    "rank_bar_top_ratio": 0.20,
    "art_max_w": 660,
    "art_max_h": 620,
    "art_cy": 700,
    "value_size": 94,
    "value_y": 1188,
    "sub_size": 38,
    "sub_y": 1264,
    "value_max_width": 940,
}


def slugify(name: str, fallback: str) -> str:
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-")
    return s or fallback


def parse_color(value, default):
    return rc.hex2rgb(value if value else default)


def safe_alpha(hex_color: str, alpha: int) -> tuple[int, int, int, int]:
    r, g, b = rc.hex2rgb(hex_color)
    return (r, g, b, alpha)


class SlideWriter:
    """한 장을 만들면서 텍스트 레이어·그림자 레이어·계약서를 기록한다."""

    def __init__(self, index: int, kind: str, spec: dict, background: Image.Image, out_dir: str):
        self.index = index
        self.kind = kind
        self.spec = spec
        self.layout = dict(LAYOUT, **(spec.get("layout") or {}))
        self.out_dir = out_dir
        self.base = background.convert("RGBA")
        self.art = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        self.shadow = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        self.text = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        self.texts: list[dict] = []
        self.subjects: list[dict] = []

    # ------------------------------------------------------------ 그리기 유틸
    def add_text(self, text: str, weight: str, size: int, color: str, xy: tuple[float, float],
                 anchor: str = "la", shadow: tuple[int, int, int] = (0, 8, 16), shadow_alpha: int = 150,
                 role: str = "text") -> tuple[int, int, int, int]:
        font = rc.load_font(weight, size)
        bbox = rc.ink_bbox(text, font, xy[0], xy[1], anchor=anchor)
        layer = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text(xy, text, font=font, fill=safe_alpha(color, 255), anchor=anchor)
        # 그림자
        if shadow:
            sh = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
            shifted = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
            shifted.alpha_composite(layer, (shadow[0], shadow[1]))
            a = shifted.getchannel("A").point(lambda v: int(v * shadow_alpha / 255))
            black = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
            black.putalpha(a)
            sh = Image.alpha_composite(sh, black).filter(ImageFilter.GaussianBlur(shadow[2]))
            self.shadow = Image.alpha_composite(self.shadow, sh)
        self.text = Image.alpha_composite(self.text, layer)
        self.texts.append({
            "slide": self.index, "role": role, "text": text, "box": list(bbox),
            "size": size, "weight": weight, "color": "#" + "".join(f"{c:02X}" for c in rc.hex2rgb(color)),
            "anchor": anchor, "xy": list(xy),
        })
        return bbox

    def fit_text(self, text: str, weight: str, size: int, max_w: float, min_size: int = 28) -> int:
        return rc.fit_font_size(text, weight, size, max_w, min_size)

    def add_art(self, art: Image.Image, cx: float, cy: float, shadow_cfg: dict | None = None,
                rotate: float = 0.0, label: str = "") -> tuple[int, int, int, int]:
        cfg = dict({"blur": 26, "offset": (0, 22), "opacity": 0.55}, **(shadow_cfg or {}))
        o = art if not rotate else art.rotate(rotate, resample=Image.BICUBIC, expand=True)
        x = round(cx - o.width / 2)
        y = round(cy - o.height / 2)
        self.add_aura(cx, cy + o.height * 0.03, o.width * 1.5, o.height * 1.45, int(cfg.get("aura", 0)))
        if cfg["blur"] > 0:
            mask = o.getchannel("A").point(lambda v: int(v * float(cfg["opacity"])))
            body = Image.new("RGBA", o.size, (0, 0, 0, 0))
            body.putalpha(mask)
            canvas_sh = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
            canvas_sh.alpha_composite(body, (x + cfg["offset"][0], y + cfg["offset"][1]))
            canvas_sh = canvas_sh.filter(ImageFilter.GaussianBlur(float(cfg["blur"])))
            self.shadow = Image.alpha_composite(self.shadow, canvas_sh)
        box = rc.paste_center(self.art, o, cx, cy)
        refl = float(cfg.get("reflect", 0.0))
        if refl > 0:
            r_im = o.transpose(Image.FLIP_TOP_BOTTOM)
            h = r_im.height
            fade = Image.linear_gradient("L").resize((r_im.width, h)).point(lambda v: int(v * refl * 255 / 255))
            fade = Image.eval(fade, lambda v: int(v))
            r_im = r_im.copy()
            r_im.putalpha(ImageChops.multiply(r_im.getchannel("A"), fade))
            r_im = r_im.filter(ImageFilter.GaussianBlur(max(1, int(o.width * 0.004))))
            self.art.alpha_composite(r_im, (x, y + o.height - 2))
        self.subjects.append({"slide": self.index, "label": label, "box": list(box),
                              "art_size": [o.width, o.height]})
        return box

    def add_aura(self, cx: float, cy: float, w: float, h: float, alpha: int = 26) -> None:
        """아이템 뒤 옅은 후광 — 배경과 아이템 색이 비슷해도 윤곽이 분리된다."""
        if alpha <= 0:
            return
        layer = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=(255, 255, 255, alpha))
        layer = layer.filter(ImageFilter.GaussianBlur(min(w, h) * 0.16))
        self.base = Image.alpha_composite(self.base, layer)

    def add_bar(self, box: tuple[float, float, float, float], color: str) -> None:
        layer = Image.new("RGBA", rc.CANVAS_SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rectangle([round(v) for v in box], fill=safe_alpha(color, 255))
        self.base = Image.alpha_composite(self.base, layer)

    # ------------------------------------------------------------ 저장
    def save(self) -> dict:
        # 배경 → 그림자 → 아트 → 텍스트 (그림자가 아트를 덮지 않도록 순서 고정)
        stage = Image.alpha_composite(self.base, self.shadow)
        stage = Image.alpha_composite(stage, self.art)
        under = stage.copy()
        final = Image.alpha_composite(stage, self.text)
        debug_dir = os.path.join(self.out_dir, "debug")
        os.makedirs(debug_dir, exist_ok=True)
        stem = f"{self.index:02d}_{self.kind}"
        under.convert("RGB").save(os.path.join(debug_dir, f"under_{stem}.png"))
        self.shadow.save(os.path.join(debug_dir, f"shadow_{stem}.png"))
        out_path = os.path.join(self.out_dir, f"slide_{stem}.png")
        final.convert("RGB").save(out_path, optimize=True)
        return {
            "index": self.index, "kind": self.kind, "file": os.path.basename(out_path),
            "texts": self.texts, "subjects": self.subjects,
            "bar": getattr(self, "layout_extra", {}),
        }


# ------------------------------------------------------------------ 사진 대신 쓰는 아이콘
def build_item_art(item: dict, assets_dir: str) -> tuple[Image.Image, str]:
    art_spec = item.get("art") or {}
    kind = str(art_spec.get("kind", "icon"))
    label = item.get("name", "item")
    key = f"{slugify(label, 'item')}-{kind}"
    path = os.path.join(assets_dir, f"art_{key}.png")
    if os.path.exists(path) and not os.environ.get("RANKING_FORCE_ART"):
        return Image.open(path).convert("RGBA"), path
    art = rc.trim_alpha(rc.render_art(art_spec, 1024), pad=2)
    art.save(path)
    return art, path


# ------------------------------------------------------------------ 표지
COLLAGE = {
    3: [(0.30, 0.40), (0.70, 0.36), (0.50, 0.66)],
    4: [(0.27, 0.30), (0.72, 0.28), (0.32, 0.63), (0.70, 0.64)],
    5: [(0.27, 0.18), (0.72, 0.16), (0.50, 0.37), (0.29, 0.55), (0.72, 0.54)],
    6: [(0.27, 0.17), (0.72, 0.16), (0.17, 0.37), (0.50, 0.35), (0.84, 0.39), (0.50, 0.55)],
    7: [(0.29, 0.155), (0.685, 0.15), (0.15, 0.335), (0.50, 0.325), (0.85, 0.35), (0.30, 0.525), (0.69, 0.53)],
    8: [(0.28, 0.16), (0.70, 0.14), (0.14, 0.37), (0.44, 0.34), (0.76, 0.36), (0.24, 0.60), (0.55, 0.58), (0.85, 0.62)],
    9: [(0.26, 0.14), (0.66, 0.12), (0.44, 0.28), (0.12, 0.38), (0.72, 0.36), (0.30, 0.55), (0.58, 0.55), (0.86, 0.58), (0.44, 0.74)],
}


def render_cover(spec: dict, items: list["dict"], background, out_dir, assets_dir) -> dict:
    w = SlideWriter(1, "cover", spec, background, out_dir)
    lay = w.layout
    theme = spec.get("theme") or {}
    accent = spec.get("accent") or theme.get("accent", "#E5251A")
    cover = spec.get("cover") or {}
    bar_color, bar_ratio = rc.ensure_contrast(cover.get("bar_color", accent), "#FFFFFF")
    w.layout_extra = {"bar_color": bar_color, "bar_contrast": round(bar_ratio, 2)}

    # 1) 콜라주 — 뒤쪽(아래)부터 그려 겹침이 자연스럽게
    n = len(items)
    positions = cover.get("collage_positions") or COLLAGE.get(n) or [
        (0.25 + (i % 3) * 0.25, 0.16 + (i // 3) * 0.24) for i in range(n)
    ]
    ordered = sorted(zip(positions, items), key=lambda p: p[0][1])
    base_size = float(cover.get("collage_item_size", 0.285))
    for i, ((fx, fy), item) in enumerate(ordered):
        art, path = build_item_art(item, assets_dir)
        scale = base_size * rc.CANVAS_W * (1.0 + (0.05 if i % 2 else -0.02))
        art = rc.scale_to_box(art, int(scale), int(scale))
        ang = cover.get("collage_rotation", 4.0) * (1 if i % 2 == 0 else -1)
        w.add_art(art, fx * rc.CANVAS_W, fy * rc.CANVAS_H, {"blur": 34, "offset": (0, 28), "opacity": 0.75, "aura": 10},
                  rotate=ang, label=item.get("name", ""))
        item.setdefault("_art_path", path)

    # 2) 카테고리 태그
    tag = cover.get("tag") or spec.get("brand", {}).get("name", "PICK")
    tag_y = lay["cover_tag_y"]
    w.add_text(tag, "bold", lay["cover_tag_size"], cover.get("tag_color", "#FFFFFF"),
               (lay["margin_x"], tag_y), role="tag", shadow=(0, 6, 14), shadow_alpha=170)

    # 3) 제목 2줄 + 포인트 하이라이트 바
    lines = cover.get("title_lines") or [spec.get("title", "TOP N")]
    size = lay["cover_title_size"]
    size = min(w.fit_text(t, "black", size, lay["cover_title_max_width"]) for t in lines)
    font = rc.load_font("black", size)
    y = lay["cover_title_y"]
    lead = int(size * lay["cover_title_leading"])
    hi = cover.get("highlight_line", len(lines) - 1)
    for i, line in enumerate(lines):
        line_w = font.getlength(line)
        if i == hi:
            bb = rc.ink_bbox(line, font, lay["margin_x"], y)
            h = (bb[3] - bb[1]) * lay["cover_bar_height_ratio"]
            top = bb[1] + (bb[3] - bb[1]) * lay["cover_bar_top_ratio"]
            w.add_bar((lay["margin_x"] - 12, top, lay["margin_x"] + line_w + 20, top + h), bar_color)
        w.add_text(line, "black", size, "#FFFFFF", (lay["margin_x"], y), role="title",
                   shadow=(0, 10, 18), shadow_alpha=170)
        y += lead
    info = w.save()
    info["caption_lines"] = lines
    return info


# ------------------------------------------------------------------ 순위 슬라이드
def render_rank(spec: dict, item: dict, index: int, total: int, background, out_dir, assets_dir) -> dict:
    w = SlideWriter(index, f"rank{item['rank']:02d}", spec, background, out_dir)
    lay = w.layout
    theme = spec.get("theme") or {}
    accent = spec.get("accent") or theme.get("accent", "#E5251A")
    bar_color, bar_ratio = rc.ensure_contrast(accent, "#FFFFFF")
    w.layout_extra = {"bar_color": bar_color, "bar_contrast": round(bar_ratio, 2)}
    suffix = spec.get("rank_suffix", "위")

    # 1) 아이템 누끼(중앙) — 먼저 그려 순위 텍스트와 겹치지 않게 위치 확인
    art, path = build_item_art(item, assets_dir)
    art = rc.scale_to_box(art, int(lay["art_max_w"]), int(lay["art_max_h"]))
    w.add_art(art, rc.CANVAS_W / 2, lay["art_cy"], {"blur": 46, "offset": (0, 40), "opacity": 0.80, "aura": 14, "reflect": 0.0},
              rotate=float((item.get("art") or {}).get("rotate", -3.5)), label=item.get("name", ""))
    item["_art_path"] = path

    # 2) 순위 텍스트 + 상단 포인트 바
    rank_text = f"{item['rank']}{suffix}"
    rsize = lay["rank_size"]
    rfont = rc.load_font("black", rsize)
    rb = rc.ink_bbox(rank_text, rfont, lay["rank_x"], lay["rank_y"])
    bar_top = rb[1] + (rb[3] - rb[1]) * lay["rank_bar_top_ratio"]
    bar_h = (rb[3] - rb[1]) * lay["rank_bar_height_ratio"]
    w.add_bar((-60, bar_top, rb[2] + 46, bar_top + bar_h), bar_color)
    w.add_text(rank_text, "black", rsize, "#FFFFFF", (lay["rank_x"], lay["rank_y"]), role="rank",
               shadow=(0, 10, 18), shadow_alpha=170)

    # 3) 하단 요약(아이템명 + 핵심 수치) + 보조 1줄
    value = item.get("value_text") or f"{item.get('name', '')} {item.get('value', '')}".strip()
    vsize = w.fit_text(value, "black", lay["value_size"], lay["value_max_width"])
    w.add_text(value, "black", vsize, "#FFFFFF", (rc.CANVAS_W / 2, lay["value_y"]), anchor="mm",
               role="value", shadow=(0, 10, 20), shadow_alpha=175)
    sub = item.get("sub")
    if sub:
        ssize = w.fit_text(sub, "bold", lay["sub_size"], lay["value_max_width"])
        w.add_text(sub, "bold", ssize, item.get("sub_color", "#F2F3F7"), (rc.CANVAS_W / 2, lay["sub_y"]),
                   anchor="mm", role="sub", shadow=(0, 6, 14), shadow_alpha=150)
    return w.save()


# ------------------------------------------------------------------ 브랜드 배지
def draw_badge(img: Image.Image, spec: dict) -> Image.Image:
    """우상단 브랜드 배지 — 얇은 포인트 라인 + 워드마크(사용자 브랜드로 교체 가능)."""
    brand = spec.get("brand") or {}
    if not brand.get("name"):
        return img
    lay = dict(LAYOUT, **(spec.get("layout") or {}))
    accent = spec.get("accent") or (spec.get("theme") or {}).get("accent", "#E5251A")
    name = brand.get("name", "")
    sub = brand.get("sub", "")
    f_name = rc.load_font(brand.get("weight", "bold"), int(brand.get("name_size", 30)))
    f_sub = rc.load_font("bold", int(brand.get("sub_size", 15)))
    right = rc.CANVAS_W - lay["badge_right"]
    top = lay["badge_top"]
    w_name = f_name.getlength(name)
    w_sub = f_sub.getlength(sub) if sub else 0
    block_w = max(w_name, w_sub)

    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # 가독성용 소프트 스크림
    scrim = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(scrim).rounded_rectangle(
        [right - block_w - 24, top - 12, right + 10, top + 84], radius=16, fill=(8, 9, 14, 96))
    layer = Image.alpha_composite(layer, scrim.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(layer)
    d.rectangle([right - block_w, top, right, top + 3], fill=safe_alpha(accent, 255))
    bb = f_name.getbbox(name, anchor="la")
    d.text((right - w_name, top + 12), name, font=f_name, fill=(255, 255, 255, 242), anchor="la")
    if sub:
        d.text((right - w_sub, top + 20 + (bb[3] - bb[1])), sub, font=f_sub,
               fill=safe_alpha(accent, 255), anchor="la")
    out = img.convert("RGBA")
    out.alpha_composite(layer)
    return out


# ------------------------------------------------------------------ 캡션
def build_caption(spec: dict) -> str:
    cap = spec.get("caption") or {}
    items = sorted(spec.get("items", []), key=lambda it: it["rank"])
    first = items[0] if items else {}
    second = items[1] if len(items) > 1 else {}
    topic = spec.get("topic", spec.get("title", "TOP N"))
    n = len(items)

    hook = cap.get("hook") or f"{topic} {n}위까지, 다 써본 사람은 몇 개나 될까?"
    summary = cap.get("summary") or (
        f"1위는 {first.get('name','')} — {first.get('value','')}. "
        + (f"2위 {second.get('name','')}({second.get('value','')})와의 격차가 그대로 드러납니다." if second else "")
    ).strip()
    surprise = cap.get("surprise") or ""
    question = cap.get("question") or "여러분이 가장 자주 여는 앱은 몇 위인가요? 댓글로 알려주세요."
    period = cap.get("period") or "미지정"
    basis = cap.get("basis") or "미지정"
    source = cap.get("source") or "미지정"
    photo = cap.get("photo") or "이미지: 자체 제작 그래픽(브랜드 로고 미사용)"
    author = cap.get("author") or "정리 · AI 브리프"
    tags = cap.get("hashtags") or []

    lines = [hook, "", summary]
    if surprise:
        lines += ["", surprise]
    lines += ["", question, "",
              f"▪️집계 기간 | {period}",
              f"▪️집계 기준 | {basis}",
              f"▪️자료 출처 | {source}",
              f"📷 {photo}",
              f"✍️ {author}", ""]
    if tags:
        lines.append(" ".join(t if t.startswith("#") else f"#{t}" for t in tags))
    return "\n".join(lines).strip() + "\n"


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description="TOP-N 랭킹 카운트다운 카드뉴스 렌더러")
    ap.add_argument("--spec", required=True, help="ranking.json 경로")
    ap.add_argument("--out", required=True, help="출력 폴더")
    ap.add_argument("--no-contact-sheet", action="store_true")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    items = sorted(spec["items"], key=lambda it: it["rank"], reverse=True)
    n = len(items)
    if n < 2:
        raise SystemExit("items 가 2개 이상이어야 합니다.")
    if [it["rank"] for it in items] != list(range(n, 0, -1)):
        raise SystemExit(f"rank 는 1..{n} 이 빠짐없이 있어야 합니다.")

    os.makedirs(args.out, exist_ok=True)
    assets_dir = os.path.join(args.out, "assets")
    os.makedirs(assets_dir, exist_ok=True)

    rc.CANVAS_SIZE = (int(spec.get("width", rc.CANVAS_W)), int(spec.get("height", rc.CANVAS_H)))
    rc.CANVAS_W, rc.CANVAS_H = rc.CANVAS_SIZE

    theme = spec.get("theme") or {}
    background = rc.load_background(theme, rc.CANVAS_SIZE, seed=int(theme.get("seed", 7)))
    bg_with_badge = draw_badge(background, spec)

    slides: list[dict] = []
    # 표지는 rank 순서를 1위부터(콜라주 배치용)
    cover = render_cover(spec, sorted(items, key=lambda it: it["rank"]), bg_with_badge, args.out, assets_dir)
    slides.append(cover)
    for i, item in enumerate(items):
        slides.append(render_rank(spec, item, 2 + i, n, bg_with_badge, args.out, assets_dir))

    caption = build_caption(spec)
    with open(os.path.join(args.out, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(caption)

    layout = {"canvas": list(rc.CANVAS_SIZE), "n": n, "slides": slides,
              "items": [{"rank": it["rank"], "name": it.get("name"), "value": it.get("value"),
                         "art": it.get("_art_path"), "slide_file": s["file"]} for it, s in zip(items, slides[1:])]}
    with open(os.path.join(args.out, "layout.json"), "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=2)

    with open(args.spec, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:12]
    manifest = {"spec": os.path.abspath(args.spec), "spec_sha256_12": digest, "n": n,
                "slides": [s["file"] for s in slides], "canvas": list(rc.CANVAS_SIZE)}
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"[render] {n + 1}장 렌더 완료 → {args.out}")
    for s in slides:
        print(f"  - {s['file']}")
    print(f"[render] caption.txt / layout.json / manifest.json / assets({n+1}) 저장")

    if not args.no_contact_sheet:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import make_contact_sheet
        make_contact_sheet.build(args.out, os.path.join(args.out, "contact_sheet.jpg"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
