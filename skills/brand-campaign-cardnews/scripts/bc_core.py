"""
bc_core.py — 브랜드 캠페인 카드뉴스 공용 코어.

무엇을 담고 있나
----------------
* 색·대비 계산 (브랜드 컬러 1종 + 순백 + 딥블랙 + 보조 회색)
* 폰트 해석과 **키네틱 표시 타이포** (음수 자간, 좁힘(condense), 잉크 기준 줄 간격)
* 스튜디오 누끼 처리 (알파 PNG / 단색 배경 키아웃 + 페더) 와 **바닥 그림자**
* 스튜디오 오브젝트 절차 생성 (폰 목업·두루마리·문서·카드·책·앱 타일)
* 사진 커버 크롭(초점 지정), 필 배지, 브랜드 로우

이 모듈은 render_brand_campaign.py 와 check_brand_campaign.py 가 함께 쓴다.
외부 사진 없이도 저작권 안전한 누끼·오브젝트를 만들 수 있게 하는 것이 목적이다.
"""
from __future__ import annotations

import math
import os
from functools import lru_cache
from typing import Sequence

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
FONT_DIR = os.path.join(SKILL_ROOT, "assets", "fonts")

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


# ------------------------------------------------------------------ colors
def hex2rgb(value: str) -> tuple[int, int, int]:
    v = str(value).strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6:
        raise ValueError(f"색상 값이 올바르지 않습니다: {value!r}")
    return tuple(int(v[i: i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb2hex(rgb: Sequence[int]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb[:3])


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


def contrast_ratio(rgb1: Sequence[int], rgb2: Sequence[int]) -> float:
    l1, l2 = rel_luminance(rgb1), rel_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def text_color_on(fill: str, light: str = "#FFFFFF", dark: str = "#0B0B0C") -> str:
    """주어진 면(배지·아이콘 타일) 위에서 더 잘 읽히는 글자색."""
    f = hex2rgb(fill)
    return light if contrast_ratio(f, hex2rgb(light)) >= contrast_ratio(f, hex2rgb(dark)) else dark


def ensure_contrast(fill: str, fg: str = "#FFFFFF", min_ratio: float = 4.5) -> tuple[str, float]:
    """면 색이 글자색과 충분히 대비되도록 **명도만** 낮춘다(색상 유지).

    브랜드 컬러가 밝은 노랑·주황이어도 흰 글자가 읽히게 하는 장치.
    반환: (조정된 hex, 최종 대비).
    """
    base = hex2rgb(fill)
    ink = hex2rgb(fg)
    ratio = contrast_ratio(base, ink)
    if ratio >= min_ratio:
        return rgb2hex(base), ratio
    cur = base
    for _ in range(30):
        cur = mix(cur, (0, 0, 0), 0.07)
        ratio = contrast_ratio(cur, ink)
        if ratio >= min_ratio:
            break
    return rgb2hex(cur), ratio


def darken_for_text(color: str, on: str = "#FFFFFF", min_ratio: float = 4.5) -> tuple[str, float]:
    """흰 배경 위 강조 단어용 — 대비 미달이면 같은 색상으로 어둡게."""
    return ensure_contrast(color, on, min_ratio)


# ------------------------------------------------------------------- fonts
@lru_cache(maxsize=64)
def _find_font_file(weight: str) -> str:
    for name in FONT_FILES.get(weight, FONT_FILES["bold"]):
        for d in FALLBACK_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    for d in FALLBACK_DIRS:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith((".ttf", ".otf")) and ("noto" in f.lower() or "nanum" in f.lower()):
                return os.path.join(d, f)
    raise FileNotFoundError("한글 폰트를 찾지 못했습니다. assets/fonts/ 에 Pretendard 또는 NotoSansKR 을 두세요.")


@lru_cache(maxsize=256)
def load_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_find_font_file(weight), max(6, int(size)))


def font_file_for(weight: str) -> str:
    return _find_font_file(weight)


def missing_glyphs(text: str, weight: str = "black") -> list[str]:
    """폰트에 없는 문자(두부 □) 목록 — 게이트 G7이 쓴다."""
    path = _find_font_file(weight)
    try:
        from fontTools.ttLib import TTFont  # type: ignore
    except Exception:
        return []
    cmap = TTFont(path, fontNumber=0).getBestCmap()
    return sorted({ch for ch in text if ch.strip() and ord(ch) not in cmap})


def line_width(text: str, font: ImageFont.FreeTypeFont, tracking_em: float = 0.0) -> float:
    """자간(tracking) 포함 자연 폭."""
    if not text:
        return 0.0
    return sum(font.getlength(ch) for ch in text) + tracking_em * font.size * max(0, len(text) - 1)


# -------------------------------------------------------- kinetic typography
def render_line_layer(
    segments: Sequence[tuple[str, str]],
    font: ImageFont.FreeTypeFont,
    tracking_em: float,
    pad: int = 6,
) -> tuple[Image.Image, list[list]]:
    """한 줄을 세그먼트(문자열, 색)별로 그려 잉크 크기에 딱 맞는 레이어로 만든다.

    반환: (레이어, [(세그먼트 문자열, 레이어 안 잉크 박스, 색, 불투명 픽셀 수), ...])
    """
    size = font.size
    width = 0.0
    for text, _ in segments:
        width += line_width(text, font, tracking_em)
        if text:
            width -= tracking_em * size
    width = max(1, int(math.ceil(width)))

    asc, desc = font.getmetrics()
    h = asc + desc
    # 마지막 글자의 잉크가 어드밴스보다 넓을 수 있다 — 오른쪽에 여유를 두고 나중에 잉크로 자른다
    layer = Image.new("RGBA", (width + pad * 2 + int(size * 0.6), h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    boxes: list[list] = []
    x = float(pad)
    for text, color in segments:
        start = x
        for ch in text:
            d.text((x, pad + asc), ch, font=font, fill=color, anchor="ls")
            x += font.getlength(ch) + tracking_em * size
        if text:
            x -= tracking_em * size
            bb = font.getbbox(text, anchor="ls")
            boxes.append([text, (start, pad + asc + bb[1], x, pad + asc + bb[3]), color, 0])

    ink = layer.getbbox()
    if not ink:
        return layer, []
    layer = layer.crop(ink)
    sx, sy = -ink[0], -ink[1]
    out_boxes = []
    for text, b, color, _ in boxes:
        cx0 = max(0, int(round(b[0] + sx)))
        cx1 = min(layer.width, max(cx0 + 1, int(round(b[2] + sx))))
        seg = layer.crop((cx0, 0, cx1, layer.height))
        ab = seg.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        if not ab:
            continue
        count = sum(1 for v in seg.getchannel("A").getdata() if v > 40)
        out_boxes.append([text, (cx0 + ab[0], ab[1], cx0 + ab[2], ab[3]), color, count])
    return layer, out_boxes


def draw_kinetic_block(
    canvas: Image.Image,
    lines: Sequence[Sequence[tuple[str, str]]],
    *,
    x: float,
    top: float | None = None,
    bottom: float | None = None,
    max_width: float,
    size: int,
    min_size: int,
    weight: str = "black",
    tracking_em: float = -0.035,
    leading: float = 0.90,
    squeeze_max: float = 0.28,
    condense: float = 1.0,
    fill: str = "#0B0B0C",
) -> list[dict]:
    """굵은 표시 타이포 블록 — 좁힘(condense)·크기 축소로 폭을 맞추고 잉크 기준으로 쌓는다.

    canvas: RGBA 대상 레이어
    lines:  줄 배열. 각 줄은 [(문자열, 색), ...] 세그먼트 — 강조 단어를 색으로 섞는다
    condense: 가로 좁힘 상수(0.8이면 20% 좁게) — 레퍼런스의 조밀한 포스터 인상
    leading:  em 대비 줄 간격. 단, 앞 줄 잉크 높이보다 좁아지지 않게 자동 보정한다
    top / bottom: 블록의 위/아래 기준점(잉크 박스 기준, 둘 중 하나)
    """
    if top is None and bottom is None:
        raise ValueError("top 또는 bottom 중 하나는 있어야 합니다")

    def plan(sz: int):
        f = load_font(weight, sz)
        rows = []
        for segs in lines:
            w = 0.0
            for text, _ in segs:
                w += line_width(text, f, tracking_em)
                if text:
                    w -= tracking_em * sz
            if w <= 0:
                rows.append(1.0)
                continue
            sq = min(condense, max_width / w)
            if sq < 1.0 - squeeze_max:
                return None
            rows.append(sq)
        return rows

    sz = int(size)
    rows = None
    while sz >= min_size:
        rows = plan(sz)
        if rows:
            break
        sz -= 2
    if not rows:
        sz = min_size
        rows = plan(sz) or [min(condense, 1.0) for _ in lines]

    font = load_font(weight, sz)
    layers = []
    for segs, sq in zip(lines, rows):
        lay, boxes = render_line_layer(segs or [("", fill)], font, tracking_em)
        if sq < 0.999:
            new_w = max(1, int(round(lay.width * sq)))
            lay = lay.resize((new_w, lay.height), Image.LANCZOS)
            boxes = [[t, (round(b[0] * sq), b[1], round(b[2] * sq), b[3]), c, n] for t, b, c, n in boxes]
        layers.append((lay, boxes))

    max_ink = max(lay.height for lay, _ in layers)
    pitch = max(sz * leading, max_ink * 1.06)  # 잉크가 겹치지 않는 하한
    block_h = pitch * (len(layers) - 1) + max_ink
    cursor = float(bottom - block_h) if bottom is not None else float(top)

    records: list[dict] = []
    for li, (((lay, boxes), _)) in enumerate(zip(layers, lines)):
        px, py = int(round(x)), int(round(cursor))
        canvas.alpha_composite(lay, (px, py))
        for text, b, color, n in boxes:
            records.append({
                "text": text,
                "line": li + 1,
                "box": [px + int(b[0]), py + int(b[1]), px + int(b[2]), py + int(b[3])],
                "size": sz,
                "squeeze": round(rows[li], 3),
                "color": color,
                "ink_px": int(n),
            })
        cursor += pitch
    return records


def measure_block(lines, *, max_width: float, size: int, min_size: int, weight: str = "black",
                  tracking_em: float = -0.035, leading: float = 0.90, squeeze_max: float = 0.28,
                  condense: float = 1.0, fill: str = "#0B0B0C") -> int:
    """블록 높이만 미리 재기 — 흰 밴드 안 세로 균형을 잡을 때 쓴다."""
    scratch = Image.new("RGBA", (int(max_width) + 8, 4000), (0, 0, 0, 0))
    recs = draw_kinetic_block(scratch, [[(t, fill) if isinstance(t, str) else t for t in seg]
                                        for seg in lines],
                              x=0, top=0, max_width=max_width, size=size, min_size=min_size,
                              weight=weight, tracking_em=tracking_em, leading=leading,
                              squeeze_max=squeeze_max, condense=condense, fill=fill)
    if not recs:
        return 0
    return max(r["box"][3] for r in recs) - min(r["box"][1] for r in recs)


# ------------------------------------------------------------------ shadows
def drop_shadow(
    rgba: Image.Image,
    blur: float,
    offset: tuple[int, int],
    opacity: float = 0.18,
    color: tuple[int, int, int] = (16, 16, 20),
    grow: int = 0,
) -> Image.Image:
    """오브젝트 알파로 만드는 부드러운 드롭 섀도 레이어(RGBA, 같은 크기)."""
    alpha = rgba.getchannel("A")
    if grow:
        alpha = alpha.filter(ImageFilter.GaussianBlur(grow))
    body = Image.new("RGBA", rgba.size, (*color, 255))
    body.putalpha(alpha.point(lambda v: int(v * opacity)))
    sh = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    sh.alpha_composite(body, offset)
    return sh.filter(ImageFilter.GaussianBlur(blur))


def floor_shadow(
    canvas: Image.Image,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    opacity: float = 0.16,
    blur: float | None = None,
    color: tuple[int, int, int] = (18, 18, 22),
) -> tuple[int, int, int, int]:
    """바닥에 닿는 타원 그림자 — 캔버스에 직접 합성하고 실제 그림자 박스를 돌려준다."""
    pad = int(max(rx, ry) * 0.9) + 8
    w, h = int(rx * 2 + pad * 2), int(ry * 2 + pad * 2)
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).ellipse([pad, pad, pad + rx * 2, pad + ry * 2], fill=int(min(255, 255 * opacity * 2.6)))
    layer = layer.filter(ImageFilter.GaussianBlur(blur if blur is not None else max(6, ry * 0.7)))
    ink = layer.getbbox()
    x0, y0 = int(cx - rx - pad), int(cy - ry - pad)
    sh = Image.new("RGBA", (w, h), (*color, 255))
    sh.putalpha(layer)
    canvas.alpha_composite(sh, (x0, y0))
    if not ink:
        return (int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry))
    return (x0 + ink[0], y0 + ink[1], x0 + ink[2], y0 + ink[3])


# ------------------------------------------------------------------ cutouts
def load_cutout(
    src: str,
    *,
    mode: str = "auto",
    tolerance: int = 18,
    feather: int = 3,
    base: str = "#FFFFFF",
) -> Image.Image:
    """누끼 원본을 RGBA 로 연다.

    mode:
      * alpha     — 알파 PNG 를 그대로 쓴다(스튜디오 누끼 기본)
      * white_key — 흰(또는 단색) 배경 사진에서 배경을 키아웃한다
      * auto      — 알파가 의미 있으면 alpha, 아니면 white_key
    """
    img = Image.open(src)
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    use = mode
    if mode == "auto":
        use = "white_key"
        if has_alpha:
            lo, hi = img.convert("RGBA").getchannel("A").getextrema()
            use = "alpha" if lo < 250 and hi > 250 else "white_key"
    img = img.convert("RGBA")
    if use == "alpha":
        return img

    rgb = img.convert("RGB")
    bg = hex2rgb(base)
    alpha = Image.new("L", rgb.size, 255)
    px = rgb.load()
    ap = alpha.load()
    for y in range(rgb.height):
        for x in range(rgb.width):
            r, g, b = px[x, y]
            dist = max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2]))
            if dist <= tolerance:
                ap[x, y] = 0
            elif dist <= tolerance * 2:
                ap[x, y] = int(255 * (dist - tolerance) / max(1, tolerance))
    if feather > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(feather))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def trim_alpha(img: Image.Image, pad: int = 0) -> Image.Image:
    bbox = img.getchannel("A").getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def alpha_stats(img: Image.Image) -> dict:
    """누끼 품질 지표 — 게이트 G4가 쓴다."""
    hist = img.getchannel("A").histogram()
    total = max(1, img.width * img.height)
    soft_px = sum(hist[6:250])
    return {
        "opaque": round(sum(hist[250:]) / total, 4),
        "clear": round(sum(hist[:6]) / total, 4),
        "soft": round(soft_px / total, 5),
        "soft_px": int(soft_px),
        "size": [img.width, img.height],
    }


# ------------------------------------------------------------------ photos
def cover_crop(img: Image.Image, w: int, h: int, focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    """비율 유지 크롭 — 초점(focus, 0~1)을 기준으로 잘라낸다."""
    k = max(w / img.width, h / img.height)
    nw, nh = max(1, int(round(img.width * k))), max(1, int(round(img.height * k)))
    im = img.resize((nw, nh), Image.LANCZOS)
    fx = min(max(float(focus[0]), 0.0), 1.0)
    fy = min(max(float(focus[1]), 0.0), 1.0)
    left = int(round((nw - w) * fx))
    top = int(round((nh - h) * fy))
    return im.crop((left, top, left + w, top + h))


def load_photo(src: str, w: int, h: int, focus: tuple[float, float] = (0.5, 0.5),
               zoom: float = 1.0) -> Image.Image:
    """사진을 비율 유지로 크롭한다. zoom>1 이면 먼저 가운데를 좁혀 확대한다(클로즈업)."""
    img = Image.open(src).convert("RGB")
    z = max(1.0, float(zoom))
    if z > 1.0:
        cw, ch = max(8, int(img.width / z)), max(8, int(img.height / z))
        fx = min(max(float(focus[0]), 0.0), 1.0)
        fy = min(max(float(focus[1]), 0.0), 1.0)
        left = int((img.width - cw) * fx)
        topi = int((img.height - ch) * fy)
        img = img.crop((left, topi, left + cw, topi + ch))
        focus = (0.5, 0.5)
    return cover_crop(img, w, h, focus)


# --------------------------------------------------------------- objects
def _grad(size: tuple[int, int], c1: str, c2: str) -> Image.Image:
    w, h = size
    a, b = hex2rgb(c1), hex2rgb(c2)
    lo = Image.new("RGB", (64, 64))
    px = lo.load()
    for y in range(64):
        for x in range(64):
            px[x, y] = mix(a, b, (x / 63) * 0.5 + (y / 63) * 0.5)
    return lo.resize((w, h), Image.BICUBIC)


def obj_phone(w: int, screen_src: str | None = None, accent: str = "#23232A") -> Image.Image:
    """폰 목업 누끼 — 베젤 + 스크린(사진이 있으면 크롭) + 유리 반사 + 노치."""
    ss = 2
    W = w * ss
    H = int(W * 2.03)
    body_r = int(W * 0.115)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=body_r, fill=hex2rgb(accent) + (255,))
    inner = int(W * 0.022)
    d.rounded_rectangle([inner, inner, W - inner - 1, H - inner - 1], radius=body_r - inner,
                        fill=(15, 15, 18, 255))
    sx0, sy0 = int(W * 0.058), int(W * 0.058)
    sw, sh = W - 2 * sx0, H - 2 * sy0
    if screen_src and os.path.exists(screen_src):
        shot = load_photo(screen_src, sw, sh, (0.5, 0.40)).convert("RGBA")
    else:
        shot = _grad((sw, sh), "#1B2A4A", "#0B1220").convert("RGBA")
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=int(sw * 0.078), fill=255)
    shot.putalpha(mask)
    layer.alpha_composite(shot, (sx0, sy0))

    glare = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glare).polygon([(0, int(H * 0.02)), (int(W * 0.88), 0), (0, int(H * 0.44))],
                                  fill=(255, 255, 255, 20))
    glare.putalpha(ImageChops.multiply(glare.getchannel("A"), layer.getchannel("A")))
    layer = Image.alpha_composite(layer, glare)

    nw, nh = int(W * 0.30), int(W * 0.052)
    ImageDraw.Draw(layer).rounded_rectangle(
        [(W - nw) // 2, int(W * 0.030), (W + nw) // 2, int(W * 0.030) + nh],
        radius=nh // 2, fill=(10, 10, 12, 255))
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


def obj_scroll(w: int, paper: str = "#F7F0DE", wood: str = "#6B4A32") -> Image.Image:
    """고문서 두루마리 누끼 — 종이 + 양끝 목제 롤러 + 주름·글줄 음영."""
    ss = 2
    W = w * ss
    H = int(W * 0.40)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    roll = int(W * 0.035)
    top, bot = int(H * 0.17), int(H * 0.83)
    prgb = hex2rgb(paper)
    d.rectangle([roll, top, W - roll, bot], fill=prgb + (255,))
    for i in range(1, 8):
        x = roll + (W - 2 * roll) * i / 8
        d.line([(x, top), (x, bot)], fill=mix(prgb, (0, 0, 0), 0.06) + (255,), width=max(1, ss))
    ink = mix(prgb, (34, 28, 20), 0.62)
    for i in range(5):
        x = roll + (W - 2 * roll) * (0.13 + i * 0.18)
        d.line([(x, top + H * 0.14), (x, bot - H * 0.14)], fill=ink + (110,), width=max(1, ss))
    for x0 in (0, W - roll):
        d.rounded_rectangle([x0, int(H * 0.05), x0 + roll, int(H * 0.95)], radius=roll // 2,
                            fill=hex2rgb(wood) + (255,))
        d.rounded_rectangle([x0 + roll * 0.22, int(H * 0.05), x0 + roll * 0.42, int(H * 0.95)],
                            radius=roll // 4, fill=mix(hex2rgb(wood), (255, 255, 255), 0.30) + (255,))
        d.ellipse([x0 - roll * 0.10, int(H * 0.03), x0 + roll * 0.90, int(H * 0.03) + roll],
                  fill=mix(hex2rgb(wood), (255, 255, 255), 0.35) + (255,))
    # 종이 상·하단 음영(말림)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(int(H * 0.10)):
        a = int(28 * (1 - i / (H * 0.10)))
        sd.line([(roll, top + i), (W - roll, top + i)], fill=(60, 44, 26, a))
        sd.line([(roll, bot - i), (W - roll, bot - i)], fill=(60, 44, 26, a))
    layer = Image.alpha_composite(layer, shade)
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


def obj_document(w: int, accent: str = "#1F4ED8", label: str | None = None) -> Image.Image:
    """문서·보고서 누끼 — 흰 종이 + 브랜드 머리띠 + 본문 줄."""
    ss = 2
    W = w * ss
    H = int(W * 1.30)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(W * 0.05), fill=(255, 255, 255, 255),
                        outline=(228, 231, 237, 255), width=max(1, ss))
    d.rounded_rectangle([0, 0, W - 1, int(H * 0.16)], radius=int(W * 0.05), fill=hex2rgb(accent) + (255,))
    d.rectangle([0, int(H * 0.10), W - 1, int(H * 0.16)], fill=hex2rgb(accent) + (255,))
    if label:
        f = load_font("black", int(H * 0.072))
        d.text((W * 0.09, H * 0.083), label, font=f, fill=(255, 255, 255, 255), anchor="lm")
    for i in range(8):
        y = int(H * (0.235 + i * 0.075))
        wd = int(W * (0.62 if i % 3 == 2 else 0.80))
        d.rounded_rectangle([int(W * 0.09), y, int(W * 0.09) + wd, y + max(4, int(H * 0.016))],
                            radius=4 * ss, fill=(212, 216, 224, 255))
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


def obj_card(w: int, accent: str = "#1F4ED8", label: str | None = None) -> Image.Image:
    """요약 카드 누끼 — 둥근 모서리 + 브랜드 라인 + 큰 숫자 자리."""
    ss = 2
    W = w * ss
    H = int(W * 0.62)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(W * 0.06), fill=(255, 255, 255, 255),
                        outline=(226, 229, 235, 255), width=max(2, ss * 2))
    d.rounded_rectangle([0, 0, int(W * 0.035), H - 1], radius=int(W * 0.03), fill=hex2rgb(accent) + (255,))
    if label:
        f = load_font("black", int(H * 0.28))
        d.text((W * 0.13, H * 0.46), label, font=f, fill=hex2rgb(accent) + (255,), anchor="lm")
    for i in range(2):
        y = int(H * (0.64 + i * 0.14))
        d.rounded_rectangle([int(W * 0.13), y, int(W * (0.62 if i else 0.80)), y + max(4, int(H * 0.05))],
                            radius=4 * ss, fill=(206, 211, 220, 255))
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


def obj_book(w: int, accent: str = "#1F4ED8", label: str | None = None) -> Image.Image:
    """책 누끼 — 표지 + 책등 + 페이지 단면."""
    ss = 2
    W = w * ss
    H = int(W * 1.42)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    spine = int(W * 0.09)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(W * 0.02), fill=hex2rgb(accent) + (255,))
    d.rectangle([spine, 0, W - 1, H - 1], fill=mix(hex2rgb(accent), (255, 255, 255), 0.06) + (255,))
    d.rectangle([0, 0, spine, H - 1], fill=mix(hex2rgb(accent), (0, 0, 0), 0.30) + (255,))
    d.rectangle([int(W * 0.985), int(H * 0.02), W - 1, int(H * 0.98)], fill=(246, 244, 238, 255))
    if label:
        f = load_font("black", int(W * 0.115))
        d.multiline_text((spine + W * 0.09, H * 0.28), label, font=f, fill=(255, 255, 255, 255),
                         spacing=W * 0.03)
    d.rounded_rectangle([spine + W * 0.09, int(H * 0.75), int(W * 0.72), int(H * 0.762)],
                        radius=3 * ss, fill=(255, 255, 255, 120))
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


def obj_tile(w: int, accent: str, glyph: str = "doc") -> Image.Image:
    """앱 아이콘 타일 누끼 — 브랜드 컬러 그라데이션 + 상징 글리프(로고 복제 아님)."""
    ss = 2
    W = w * ss
    H = W
    layer = _grad((W, H), accent, rgb2hex(mix(hex2rgb(accent), (0, 0, 0), 0.35))).convert("RGBA")
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=int(W * 0.235), fill=255)
    layer.putalpha(mask)
    d = ImageDraw.Draw(layer)
    lw = max(2, int(W * 0.055))
    c = (255, 255, 255, 255)
    if glyph == "pin":
        d.ellipse([W * 0.29, H * 0.18, W * 0.71, H * 0.60], outline=c, width=lw)
        d.ellipse([W * 0.42, H * 0.31, W * 0.58, H * 0.47], fill=c)
        d.polygon([(W * 0.37, H * 0.55), (W * 0.50, H * 0.84), (W * 0.63, H * 0.55)], fill=c)
    elif glyph == "doc":
        d.rounded_rectangle([W * 0.30, H * 0.20, W * 0.70, H * 0.80], radius=int(W * 0.05),
                            outline=c, width=lw)
        for i in range(3):
            y = H * (0.36 + i * 0.11)
            d.line([(W * 0.38, y), (W * 0.62, y)], fill=c, width=max(2, lw // 2))
    elif glyph == "spark":
        d.polygon([(W * 0.5, H * 0.16), (W * 0.60, H * 0.42), (W * 0.84, H * 0.5), (W * 0.60, H * 0.58),
                   (W * 0.5, H * 0.84), (W * 0.40, H * 0.58), (W * 0.16, H * 0.5), (W * 0.40, H * 0.42)], fill=c)
    elif glyph == "grid":
        q = W * 0.20
        for dx in (0, 1):
            for dy in (0, 1):
                x0 = W * 0.30 + dx * (q + W * 0.10)
                y0 = H * 0.30 + dy * (q + H * 0.10)
                d.rounded_rectangle([x0, y0, x0 + q, y0 + q], radius=int(q * 0.25), fill=c)
    else:
        d.ellipse([W * 0.32, H * 0.32, W * 0.68, H * 0.68], fill=c)
    return trim_alpha(layer.resize((w, H // ss), Image.LANCZOS), 1)


OBJECT_BUILDERS = {
    "phone": obj_phone,
    "scroll": obj_scroll,
    "document": obj_document,
    "card": obj_card,
    "book": obj_book,
    "tile": obj_tile,
}


def build_object(spec: dict, *, accent: str, box_w: int, box_h: int) -> tuple[Image.Image, dict]:
    """오브젝트 스펙 → (RGBA, 기록). cutout/src 가 있으면 누끼 원본을 쓴다."""
    kind = str(spec.get("kind", "phone"))
    src = spec.get("cutout") or spec.get("src")
    if src:
        img = trim_alpha(load_cutout(
            src, mode=str(spec.get("cutout_mode", "auto")),
            tolerance=int(spec.get("tolerance", 18)), feather=int(spec.get("feather", 3)),
            base=str(spec.get("cutout_base", "#FFFFFF")),
        ), 2)
        k = min(box_w / img.width, box_h / img.height)
        img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
        info = {"kind": "cutout", "src": os.path.basename(src)}
    else:
        builder = OBJECT_BUILDERS.get(kind)
        if not builder:
            raise ValueError(f"알 수 없는 object.kind: {kind}")
        kwargs: dict = {}
        if kind == "phone":
            kwargs = {"screen_src": spec.get("screen"), "accent": spec.get("accent", "#23232A")}
        elif kind in ("document", "card"):
            kwargs = {"accent": spec.get("accent", accent), "label": spec.get("label")}
        elif kind == "book":
            kwargs = {"accent": spec.get("accent", accent), "label": spec.get("label")}
        elif kind == "tile":
            kwargs = {"accent": spec.get("accent", accent), "glyph": spec.get("glyph", "doc")}
        img = builder(int(max(8, box_w)), **kwargs)
        fit = min(1.0, box_w / img.width, box_h / img.height)
        if fit < 1.0:
            img = img.resize((max(1, round(img.width * fit)), max(1, round(img.height * fit))), Image.LANCZOS)
        info = {"kind": kind}
    if spec.get("rotate"):
        img = img.rotate(float(spec["rotate"]), expand=True, resample=Image.BICUBIC)
        info["rotate"] = float(spec["rotate"])
    # 회전으로 커진 바운딩 박스도 목표 박스 안에 다시 맞춘다
    k = min(1.0, box_w / img.width, box_h / img.height)
    if k < 1.0:
        img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    return img, info


# ------------------------------------------------------------- chrome bits
def draw_pill(
    canvas: Image.Image,
    text: str,
    x: float,
    y: float,
    *,
    height: int,
    color: str,
    text_color: str | None = None,
    size: int | None = None,
    pad_x_em: float = 0.62,
    tracking_em: float = 0.04,
    uppercase: bool = True,
    weight: str = "extrabold",
) -> dict:
    """브랜드 컬러 필 배지 — EVENT / 초정밀 같은 표식."""
    label = text.upper() if uppercase and text.isascii() else text
    fill, _ = ensure_contrast(color, text_color or "#FFFFFF", 4.5)
    tc = text_color or text_color_on(fill)
    size = size or int(height * 0.50)
    f = load_font(weight, size)
    tw = line_width(label, f, tracking_em)
    w = tw + pad_x_em * height * 2
    layer = Image.new("RGBA", (int(math.ceil(w)) + 2, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, layer.width - 1, height - 1], radius=height / 2, fill=hex2rgb(fill) + (255,))

    bb = f.getbbox(label, anchor="ls")
    baseline = height / 2 - (bb[1] + bb[3]) / 2
    cx = (layer.width - tw) / 2
    for ch in label:
        d.text((cx, baseline), ch, font=f, fill=hex2rgb(tc) + (255,), anchor="ls")
        cx += f.getlength(ch) + tracking_em * size
    canvas.alpha_composite(layer, (int(x), int(y)))
    return {"text": label, "box": [int(x), int(y), int(x) + layer.width, int(y) + height],
            "color": tc, "fill": fill, "size": size}


def text_at(canvas: Image.Image, text: str, x: float, top: float, *, weight: str, size: int,
            color: str, tracking_em: float = 0.0) -> dict:
    """한 줄 글자를 (x, 잉크 위) 기준으로 놓고 기록을 돌려준다."""
    f = load_font(weight, size)
    lay, _ = render_line_layer([(text, color)], f, tracking_em)
    canvas.alpha_composite(lay, (int(x), int(top)))
    return {"text": text, "box": [int(x), int(top), int(x) + lay.width, int(top) + lay.height],
            "size": size, "color": color,
            "ink_px": sum(1 for v in lay.getchannel("A").getdata() if v > 40)}


def draw_brand_row(
    canvas: Image.Image,
    brand: dict,
    *,
    x: float,
    bottom: float,
    height: int,
    ink: str = "#0B0B0C",
    sub: str = "#55565C",
) -> list[dict]:
    """좌하단 아이콘 + 워드마크 + 필 배지 + 서브 카피 (표지 타입의 표식)."""
    accent = brand.get("color", "#1F4ED8")
    icon_h = int(round(height * 0.94))
    records: list[dict] = []
    icon, _ = build_object({"kind": "tile", "accent": accent, "glyph": brand.get("glyph", "doc")},
                           accent=accent, box_w=icon_h, box_h=icon_h)
    canvas.alpha_composite(icon, (int(x), int(bottom - icon_h)))
    records.append({"role": "icon", "text": "", "box": [int(x), int(bottom - icon_h),
                                                        int(x + icon.width), int(bottom)]})

    name = str(brand.get("name", ""))
    has_tag = bool(brand.get("tag"))
    size_name = int(height * (0.36 if has_tag else 0.44))
    tx = x + icon.width + int(height * 0.30)
    name_top = bottom - icon_h * (0.60 if has_tag else 0.52) - size_name * 0.30
    if name:
        records.append({"role": "wordmark", **text_at(canvas, name, tx, name_top, weight="extrabold",
                                                      size=size_name, color=ink, tracking_em=-0.02)})
        name_right = records[-1]["box"][2]
    else:
        name_right = int(tx)

    if has_tag:
        pill_h = int(height * 0.46)
        pill_top = name_top + (size_name * 0.98 - pill_h) / 2
        pill = draw_pill(canvas, str(brand["tag"]), name_right + int(height * 0.18),
                         pill_top, height=pill_h, color=accent, size=int(height * 0.225))
        records.append({"role": "pill", **pill})
    if brand.get("sub"):
        size_sub = int(height * 0.26)
        records.append({"role": "sub", **text_at(canvas, str(brand["sub"]), tx,
                                                bottom - size_sub * 0.96, weight="bold",
                                                size=size_sub, color=sub)})
    return records


def draw_speed_lines(canvas: Image.Image, x: float, y: float, *, color: str,
                     scale: float = 1.0, lengths: Sequence[float] = (0.16, 0.10, 0.06)) -> list[dict]:
    """제목 왼쪽 속도선 — 짧은 수평 획(위→아래로 짧아진다)."""
    d = ImageDraw.Draw(canvas)
    recs = []
    gap = 18 * scale
    for i, ln in enumerate(lengths):
        y0 = y + i * gap
        w = 120 * scale * ln
        d.line([(x, y0), (x + w, y0)], fill=hex2rgb(color) + (255,), width=max(2, int(6 * scale)))
        recs.append({"role": "speed_line", "box": [int(x), int(y0 - 3 * scale), int(x + w), int(y0 + 4 * scale)]})
    return recs


def motion_dots(canvas: Image.Image, x: float, y: float, *, color: str, scale: float = 1.0, n: int = 3) -> list[dict]:
    d = ImageDraw.Draw(canvas)
    recs = []
    for i in range(n):
        r = max(1.5, (5 - i * 1.2) * scale)
        cx = x + i * 20 * scale
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=hex2rgb(color) + (255,))
        recs.append({"role": "motion_dot", "box": [int(cx - r), int(y - r), int(cx + r), int(y + r)]})
    return recs


def white_band(canvas: Image.Image, y0: int, y1: int, color: str = "#FFFFFF") -> None:
    ImageDraw.Draw(canvas).rectangle([0, y0, canvas.width, y1], fill=hex2rgb(color) + (255,))


def canvas_new(w: int, h: int, bg: str = "#FFFFFF") -> Image.Image:
    return Image.new("RGBA", (w, h), hex2rgb(bg) + (255,))
