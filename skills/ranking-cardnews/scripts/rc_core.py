"""
rc_core.py — TOP-N 랭킹 카드뉴스 공용 코어.

구성 요소
----------
* 폰트 해석 (Pretendard Black/ExtraBold/Bold + Noto Sans KR 폴백)
* 절차적 배경 생성 (다크 보케 + 하단 비네팅)
* 아이템 아트 생성 (투명 PNG 누끼: 앱 아이콘 / 박스 / 카드 / 배지)
* 텍스트 레이어·그림자 레이어 유틸

이 모듈은 render_ranking_carousel.py 와 check_ranking_carousel.py 가 함께 쓴다.
외부 이미지(사진) 없이도 저작권 안전한 그래픽을 만들 수 있게 하는 것이 목적이다.
"""
from __future__ import annotations

import hashlib
import math
import os
import random
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable, Sequence

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
FONT_DIR = os.path.join(SKILL_ROOT, "assets", "fonts")

CANVAS_W, CANVAS_H = 1080, 1350
CANVAS_SIZE = (CANVAS_W, CANVAS_H)

FONT_FILES = {
    "black": ["Pretendard-Black.otf", "NotoSansKR-700.ttf"],
    "extrabold": ["Pretendard-ExtraBold.otf", "Pretendard-Black.otf", "NotoSansKR-700.ttf"],
    "bold": ["Pretendard-Bold.otf", "NotoSansKR-700.ttf"],
    "regular": ["Pretendard-Bold.otf", "NotoSansKR-500.ttf", "NotoSansKR-400.ttf"],
}

FALLBACK_DIRS = [
    FONT_DIR,
    os.path.expanduser("~/.fonts"),
    "/workspace/.fonts",
    "/usr/share/fonts/truetype/noto",
    "/usr/share/fonts/opentype/noto",
]


# ---------------------------------------------------------------- color utils
def hex2rgb(value: str) -> tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6:
        raise ValueError(f"색상 값이 올바르지 않습니다: {value!r}")
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def mix(a: Sequence[int], b: Sequence[int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


def rel_luminance(rgb: Sequence[int]) -> float:
    """WCAG 2.x 상대 휘도."""
    def ch(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (ch(float(x)) for x in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ensure_contrast(bg: str, fg: str = "#FFFFFF", min_ratio: float = 4.5) -> tuple[str, float]:
    """바 색이 글자색과 충분히 대비되도록 색을 '어둡게' 조정한다(색상 유지, 명도만 하향).

    반환: (조정된 hex, 최종 대비). 브랜드 포인트 컬러가 밝은 노랑·주황이어도 흰 글자가 읽히게 한다.
    """
    base = hex2rgb(bg)
    ink = hex2rgb(fg)
    ratio = contrast_ratio(base, ink)
    if ratio >= min_ratio:
        return "#" + "".join(f"{c:02X}" for c in base), ratio
    cur = base
    for _ in range(24):
        cur = mix(cur, (0, 0, 0), 0.08)
        ratio = contrast_ratio(cur, ink)
        if ratio >= min_ratio:
            break
    return "#" + "".join(f"{c:02X}" for c in cur), ratio


def contrast_ratio(rgb1: Sequence[int], rgb2: Sequence[int]) -> float:
    l1, l2 = rel_luminance(rgb1), rel_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# -------------------------------------------------------------------- fonts
@lru_cache(maxsize=64)
def _find_font_file(weight: str) -> str:
    for name in FONT_FILES.get(weight, FONT_FILES["bold"]):
        for d in FALLBACK_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    # 최후 폴백: 시스템에서 Noto Sans CJK 계열 탐색
    for d in FALLBACK_DIRS:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith((".ttf", ".otf")) and ("noto" in f.lower() or "nanum" in f.lower()):
                return os.path.join(d, f)
    raise FileNotFoundError("한글 폰트를 찾지 못했습니다. assets/fonts/ 에 Pretendard 또는 NotoSansKR 을 두세요.")


@lru_cache(maxsize=256)
def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_find_font_file(weight), size)


def font_file_for(weight: str) -> str:
    return _find_font_file(weight)


def text_size(text: str, font: ImageFont.FreeTypeFont) -> tuple[float, float]:
    bbox = font.getbbox(text)
    return font.getlength(text), bbox[3] - bbox[1]


def fit_font_size(text: str, weight: str, size: int, max_width: float, min_size: int = 24) -> int:
    """주어진 폭에 맞도록 폰트 크기를 줄인다(레이아웃 붕괴 = 글자 넘침 방지)."""
    s = size
    while s > min_size:
        f = load_font(weight, s)
        if f.getlength(text) <= max_width:
            return s
        s -= 2
    return min_size


def ink_bbox(text: str, font: ImageFont.FreeTypeFont, x: float, y: float, anchor: str = "la") -> tuple[int, int, int, int]:
    """draw.text(anchor=anchor) 로 (x,y)에 그렸을 때의 잉크(글자) 영역."""
    bb = font.getbbox(text, anchor=anchor)
    return (round(x + bb[0]), round(y + bb[1]), round(x + bb[2]), round(y + bb[3]))


# --------------------------------------------------------------- background
def _bokeh_background(theme: dict, size: tuple[int, int], seed: int = 7) -> Image.Image:
    """테마 색으로 만드는 어두운 보케 배경(사진 소스 불필요)."""
    w, h = size
    rnd = random.Random(seed)
    base = hex2rgb(theme.get("bg_base", "#0B0D14"))
    deep = hex2rgb(theme.get("bg_deep", "#05060A"))
    palette = [hex2rgb(c) for c in theme.get("bokeh", ["#1B2340", "#2C3A66", "#111827"])]

    # 1) 대각 그라데이션 바탕
    small = Image.new("RGB", (64, 80))
    px = small.load()
    for yy in range(80):
        for xx in range(64):
            t = (xx / 63) * 0.55 + (yy / 79) * 0.45
            px[xx, yy] = mix(base, deep, t * 0.9)
    img = small.resize((w, h), Image.BICUBIC)

    # 2) 보케 덩어리 — 큰 도형을 많이 흩뿌리고 강하게 블러
    lights = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(lights, "RGBA")
    for i in range(int(theme.get("bokeh_count", 78))):
        c = rnd.choice(palette)
        r = rnd.randint(int(h * 0.035), int(h * 0.14))
        cx = rnd.randint(-int(w * 0.1), int(w * 1.1))
        cy = rnd.randint(-int(h * 0.05), int(h * 0.95))
        a = rnd.randint(60, 150)
        col = (*mix(c, (255, 255, 255), rnd.uniform(0.0, 0.22)), a)
        if rnd.random() < 0.55:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        else:
            d.rounded_rectangle([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], radius=rnd.randint(20, 80), fill=col)
    lights = lights.filter(ImageFilter.GaussianBlur(int(h * 0.013)))
    img = ImageChops.add(img, lights)

    # 2.5) 중앙 후광 — 아이템 뒤가 살짝 밝아야 드롭 섀도가 읽힌다
    if float(theme.get("center_glow", 0.0)) > 0:
        glow = Image.new("L", (w, h), 0)
        gd = ImageDraw.Draw(glow)
        cy = float(theme.get("center_glow_y", 0.46)) * h
        rw, rh = w * 0.72, h * 0.40
        gd.ellipse([w * 0.5 - rw / 2, cy - rh / 2, w * 0.5 + rw / 2, cy + rh / 2], fill=int(255 * float(theme["center_glow"])))
        glow = glow.filter(ImageFilter.GaussianBlur(int(h * 0.09)))
        tint = Image.new("RGB", (w, h), mix(hex2rgb(theme.get("glow_color", theme.get("bokeh", ["#3A4CA8"])[0])), (255, 255, 255), 0.28))
        img = Image.composite(tint, img, glow)

    # 3) 위쪽 약한 광원
    glow = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([w * 0.05, -h * 0.35, w * 0.95, h * 0.55], fill=38)
    glow = glow.filter(ImageFilter.GaussianBlur(int(h * 0.12)))
    img = Image.composite(Image.new("RGB", (w, h), mix(base, (255, 255, 255), 0.30)), img, glow.point(lambda v: int(v * 0.55)))

    # 4) 하단 비네팅(가독성) + 상단 약한 어둡기
    grad = Image.new("L", (1, h))
    for y in range(h):
        t = y / (h - 1)
        if t < 0.45:
            v = int(255 * min(0.55, (t / 0.45) * 0.16))
        else:
            v = int(255 * min(0.92, 0.16 + ((t - 0.45) / 0.55) ** 1.35 * 0.86))
        grad.putpixel((0, y), v)
    grad = grad.resize((w, h))
    img = Image.composite(Image.new("RGB", (w, h), hex2rgb(theme.get("vignette", "#05060A"))), img, grad)

    top = Image.new("L", (1, h))
    for y in range(h):
        t = y / (h - 1)
        top.putpixel((0, y), int(max(0.0, 0.30 - t * 0.9) * 255))
    img = Image.composite(Image.new("RGB", (w, h), (0, 0, 0)), img, top.resize((w, h)))

    # 5) 필름 그레인 — 넓은 면의 밴딩을 없애고 사진 질감을 준다
    grain = float(theme.get("grain", 5.0))
    if grain > 0:
        import numpy as np
        arr = np.asarray(img).astype(np.int16)
        rng = np.random.default_rng(seed)
        noise = rng.normal(0, grain, arr.shape[:2])[:, :, None]
        img = Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")
    return img


def load_background(theme: dict, size: tuple[int, int] = (CANVAS_W, CANVAS_H), seed: int = 7) -> Image.Image:
    """theme.background_image 가 있으면 그 사진을 블러·암전해 쓰고, 없으면 절차 생성."""
    src = theme.get("background_image")
    if src and os.path.exists(src):
        img = Image.open(src).convert("RGB")
        # 4:5 로 크롭
        tw, th = size
        scale = max(tw / img.width, th / img.height)
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
        left = (img.width - tw) // 2
        top = (img.height - th) // 2
        img = img.crop((left, top, left + tw, top + th))
        img = img.filter(ImageFilter.GaussianBlur(int(theme.get("background_blur", 18))))
        dark = Image.new("RGB", size, hex2rgb(theme.get("vignette", "#05060A")))
        img = Image.blend(img, dark, float(theme.get("background_darken", 0.45)))
        grad = Image.new("L", (1, size[1]))
        for y in range(size[1]):
            t = y / (size[1] - 1)
            v = int(255 * (0.05 + max(0.0, (t - 0.42) / 0.58) ** 1.3 * 0.88))
            grad.putpixel((0, y), v)
        img = Image.composite(dark, img, grad.resize(size))
        return img
    return _bokeh_background(theme, size, seed)


# --------------------------------------------------------------- item art
def _rounded_mask(size: int, radius_ratio: float) -> Image.Image:
    """안티에일리어싱된 둥근 사각 마스크(4배 슈퍼샘플 → 축소)."""
    ss = 4
    m = Image.new("L", (size * ss, size * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size * ss - 1, size * ss - 1],
                                        radius=int(size * ss * radius_ratio), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def _gradient_tile(size: int, c1: str, c2: str, radius_ratio: float = 0.235) -> Image.Image:
    """둥근 사각형 앱 타일(그라데이션 + 광택 + 베벨 + 내부 그림자)."""
    s = size
    a, b = hex2rgb(c1), hex2rgb(c2)
    lo = Image.new("RGB", (96, 96))
    px = lo.load()
    for y in range(96):
        for x in range(96):
            t = (x / 95) * 0.45 + (y / 95) * 0.55
            px[x, y] = mix(a, b, t)
    grad = lo.resize((s, s), Image.BICUBIC)

    mask = _rounded_mask(s, radius_ratio)
    tile = grad.convert("RGBA")
    tile.putalpha(mask)

    # 상단 광택
    gloss = Image.new("L", (s, s), 0)
    gd = ImageDraw.Draw(gloss)
    for i in range(int(s * 0.42)):
        gd.rounded_rectangle([int(s * 0.06), int(s * 0.05) + i, int(s * 0.94), int(s * 0.05) + i + 1],
                             radius=int(s * 0.12), fill=int(26 * (1 - i / (s * 0.42))))
    gl = Image.new("RGBA", (s, s), (255, 255, 255, 0))
    gl.putalpha(ImageChops.multiply(gloss, mask))
    tile = Image.alpha_composite(tile, gl)

    # 내부 하단 앰비언트(아래로 갈수록 살짝 어둡게)
    shade = Image.new("L", (1, s))
    for y in range(s):
        t = y / (s - 1)
        shade.putpixel((0, y), int(max(0.0, (t - 0.45)) ** 1.5 * 70))
    sh = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sh.putalpha(ImageChops.multiply(shade.resize((s, s)), mask))
    tile = Image.alpha_composite(tile, sh)

    # 내부 테두리 — 좌상 밝게 / 우하 어둡게(베벨)
    border = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    r = int(s * radius_ratio)
    bd.rounded_rectangle([2, 2, s - 3, s - 3], radius=r, outline=(255, 255, 255, 58), width=max(2, s // 200))
    bd.rounded_rectangle([int(s * 0.035), int(s * 0.035), s - int(s * 0.035), s - int(s * 0.035)],
                         radius=r, outline=(0, 0, 0, 42), width=max(2, s // 200))
    border.putalpha(ImageChops.multiply(border.getchannel("A"), mask))
    return Image.alpha_composite(tile, border)


def _draw_glyph(art: dict, s: int) -> Image.Image:
    """앱 타일 위에 얹는 상징 글리프(브랜드 로고 복제 아님 — 자체 도형/모노그램)."""
    ss = 4  # 슈퍼샘플
    layer = Image.new("RGBA", (s * ss, s * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    box = s * ss * float(art.get("glyph_scale", 0.58))
    ox = s * ss / 2 - box / 2
    oy = s * ss / 2 - box / 2
    white = (255, 255, 255, 255)
    kind = str(art.get("glyph", "bubble"))

    def P(u: float, v: float) -> tuple[float, float]:
        return (ox + u * box, oy + v * box)

    lw = int(box * 0.115)
    if kind == "bubble":
        d.rounded_rectangle([*P(0.06, 0.14), *P(0.94, 0.74)], radius=int(box * 0.22), fill=white)
        d.polygon([P(0.26, 0.70), P(0.24, 0.96), P(0.50, 0.72)], fill=white)
    elif kind == "star4":
        d.polygon([P(0.5, 0.0), P(0.62, 0.38), P(1.0, 0.5), P(0.62, 0.62), P(0.5, 1.0), P(0.38, 0.62), P(0.0, 0.5), P(0.38, 0.38)], fill=white)
    elif kind == "burst":
        for i in range(12):
            ang = math.radians(i * 30)
            r0, r1 = 0.14, 0.47
            d.line(
                [P(0.5 + math.cos(ang) * r0, 0.5 + math.sin(ang) * r0), P(0.5 + math.cos(ang) * r1, 0.5 + math.sin(ang) * r1)],
                fill=white, width=lw,
            )
    elif kind == "plus4":
        q = box * 0.34
        gap = box * 0.10
        for dx in (0, 1):
            for dy in (0, 1):
                x0 = ox + box / 2 - q - gap / 2 + dx * (q + gap)
                y0 = oy + box / 2 - q - gap / 2 + dy * (q + gap)
                d.rounded_rectangle([x0, y0, x0 + q, y0 + q], radius=int(q * 0.3), fill=white)
    elif kind == "grid4":
        q = box * 0.36
        gap = box * 0.09
        for dx in (0, 1):
            for dy in (0, 1):
                x0 = ox + box / 2 - q - gap / 2 + dx * (q + gap)
                y0 = oy + box / 2 - q * 1.0 - gap / 2 + dy * (q + gap)
                d.rounded_rectangle([x0, y0, x0 + q, y0 + q], radius=int(q * 0.22), outline=white, width=int(box * 0.075))
    elif kind == "slash":
        d.line([P(0.16, 0.16), P(0.84, 0.84)], fill=white, width=lw)
        d.line([P(0.84, 0.16), P(0.16, 0.84)], fill=white, width=lw)
    elif kind == "dot":
        d.ellipse([*P(0.10, 0.10), *P(0.90, 0.90)], outline=white, width=lw)
        d.ellipse([*P(0.36, 0.36), *P(0.64, 0.64)], fill=white)
    elif kind == "letter":
        text = str(art.get("label", "AI"))
        size = int(box * 0.82) if len(text) <= 2 else int(box * 0.62)
        f = load_font(str(art.get("weight", "black")), size)
        bb = f.getbbox(text, anchor="mm")
        d.text((s * ss / 2 - (bb[0] + bb[2]) / 2, s * ss / 2 - (bb[1] + bb[3]) / 2), text, font=f, fill=white, anchor="mm")
    else:
        raise ValueError(f"알 수 없는 glyph: {kind}")

    return layer.resize((s, s), Image.LANCZOS)


def render_icon_art(art: dict, size: int = 1024) -> Image.Image:
    c1 = art.get("color1", "#3A4A8A")
    c2 = art.get("color2", "#1B2340")
    depth = int(size * float(art.get("depth", 0.022)))
    tile = _gradient_tile(size, c1, c2, float(art.get("radius", 0.235)))

    if depth > 0:
        # 아래·오른쪽으로 두께를 주어 떠 있는 3D 타일처럼 보이게
        mask = tile.getchannel("A")
        side_mask = Image.new("L", (size, size), 0)
        for i in range(depth, 0, -1):
            side_mask.paste(mask, (i, i))
        side_col = mix(hex2rgb(c2), (0, 0, 0), 0.55)
        side = Image.new("RGBA", (size, size), (*side_col, 255))
        side.putalpha(side_mask)
        out = Image.alpha_composite(side, tile)
    else:
        out = tile

    # 대각 광택 밴드
    gloss = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    gd.polygon([(0, int(size * 0.10)), (size, int(size * -0.22)), (size, int(size * 0.06)), (0, int(size * 0.38))],
               fill=(255, 255, 255, 26))
    gloss.putalpha(ImageChops.multiply(gloss.getchannel("A"), out.getchannel("A")))
    out = Image.alpha_composite(out, gloss)

    glyph = _draw_glyph(art, size)
    # 글리프에 옅은 그림자
    gsh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    m = glyph.getchannel("A").point(lambda v: int(v * 0.35))
    body = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    body.putalpha(m)
    gsh.alpha_composite(body, (0, int(size * 0.012)))
    gsh = gsh.filter(ImageFilter.GaussianBlur(size * 0.012))
    out = Image.alpha_composite(out, gsh)
    out = Image.alpha_composite(out, glyph)
    return out


def render_card_art(art: dict, size: int = 1024) -> Image.Image:
    """문서/명함형 평면 오브젝트 — 둥근 종이에 제목 띠와 본문 줄(2배 슈퍼샘플)."""
    s = size
    ss = 2
    big = s * ss
    w = int(big * 0.86)
    h = int(big * 1.02)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(w * 0.05), fill=(255, 255, 255, 255))
    accent = hex2rgb(art.get("color1", "#E5251A"))
    d.rounded_rectangle([0, 0, w - 1, int(h * 0.17)], radius=int(w * 0.05), fill=(*accent, 255))
    d.rectangle([0, int(h * 0.11), w - 1, int(h * 0.17)], fill=(*accent, 255))
    for i in range(int(art.get("lines", 7))):
        y = int(h * (0.27 + i * 0.082))
        wd = int(w * (0.66 if i % 3 == 2 else 0.80))
        d.rounded_rectangle([int(w * 0.1), y, int(w * 0.1) + wd, y + max(6, int(h * 0.020))],
                            radius=6 * ss, fill=(208, 212, 222, 255))
    label = art.get("label")
    if label:
        f = load_font("black", int(w * 0.115))
        d.text((w * 0.1, h * 0.085), label, font=f, fill=(255, 255, 255, 255), anchor="lm")
    card = card.resize((int(w / ss), int(h / ss)), Image.LANCZOS)
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    layer.alpha_composite(card, (int((s - card.width) / 2), int((s - card.height) / 2)))
    return layer


def render_art(art: dict, size: int = 1024) -> Image.Image:
    kind = str(art.get("kind", "icon"))
    if kind == "icon":
        return render_icon_art(art, size)
    if kind == "card":
        return render_card_art(art, size)
    raise ValueError(f"알 수 없는 art.kind: {kind}")


def trim_alpha(img: Image.Image, pad: int = 0) -> Image.Image:
    bbox = img.getchannel("A").getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(img.width, x1 + pad), min(img.height, y1 + pad)
    return img.crop((x0, y0, x1, y1))


# --------------------------------------------------------------- shadows
def drop_shadow(rgba: Image.Image, blur: int, offset: tuple[int, int], opacity: float = 0.55, color: tuple[int, int, int] = (0, 0, 0), grow: int = 0) -> Image.Image:
    """RGBA 오브젝트의 부드러운 드롭 섀도 레이어를 만든다."""
    alpha = rgba.getchannel("A")
    if grow:
        alpha = alpha.filter(ImageFilter.MaxFilter(2 * grow + 1)) if grow < 8 else alpha
        alpha = alpha.filter(ImageFilter.GaussianBlur(grow))
    sh = Image.new("RGBA", rgba.size, (*color, 0))
    body = Image.new("RGBA", rgba.size, (*color, int(255 * opacity)))
    body.putalpha(ImageChops.multiply(alpha, Image.new("L", rgba.size, int(255 * opacity))))
    sh = Image.alpha_composite(sh, body).filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (offset[0], offset[1]))
    return out


def scale_to_box(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    k = min(max_w / img.width, max_h / img.height)
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)


def paste_center(canvas: Image.Image, obj: Image.Image, cx: float, cy: float) -> tuple[int, int, int, int]:
    x = round(cx - obj.width / 2)
    y = round(cy - obj.height / 2)
    canvas.alpha_composite(obj, (x, y))
    return (x, y, x + obj.width, y + obj.height)
