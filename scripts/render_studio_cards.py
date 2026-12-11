#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render_studio_cards.py — '실제 UI 목업 + 미니 마스코트' 카드 4장을 Chrome 없이 PNG 로

assets/studio_mascot.html 과 같은 팔레트·레이아웃 규칙(파스텔 스튜디오 · 상단 2줄 헤드라인 ·
실제 화면 목업 · 마스코트 · 하단 안전영역)을 Pillow 로 그린다. 헤드리스 크롬이 없는 환경
(컨테이너·CI·망분리 PC)에서도 같은 톤의 카드를 뽑고, 카드뉴스 납품 규격(1080×1080)을 지킨다.

    python scripts/render_studio_cards.py --images ./shots --outdir out/studio
    python scripts/render_studio_cards.py --images ./shots --outdir out/studio --accent "#3D63F5"

--images 폴더에서 hero.png·catalog.png 를 찾는다(없으면 목업 안을 회색 플레이스홀더로).
"""
from __future__ import annotations

import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = {
    "bold": ["{root}/.fonts/NotoSansKR-700.ttf", "~/.fonts/NotoSansKR-700.ttf",
             "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.otf",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"],
    "med": ["{root}/.fonts/NotoSansKR-500.ttf", "~/.fonts/NotoSansKR-500.ttf",
            "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
    "reg": ["{root}/.fonts/NotoSansKR-400.ttf", "~/.fonts/NotoSansKR-400.ttf",
            "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
}
SIZE = 1080
SS = 2  # 슈퍼샘플


def hex2rgb(s: str, a: int | None = None):
    s = s.lstrip("#")
    rgb = tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    return rgb + (a,) if a is not None else rgb


def font(kind: str, size: int, root: str = ".") -> ImageFont.FreeTypeFont:
    for cand in FONT_CANDIDATES[kind]:
        p = os.path.expanduser(cand.format(root=root))
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("[studio-cards] 한글 글꼴을 찾지 못했습니다 — ~/.fonts 에 NotoSansKR-*.ttf")


class Cards:
    def __init__(self, theme: dict, root: str = "."):
        self.t = theme
        self.root = root
        self._bg: dict = {}

    # ── 배경 ────────────────────────────────────────────────
    def bg(self) -> Image.Image:
        if "bg" in self._bg:
            return self._bg["bg"].copy()
        W = SIZE * SS
        top, mid, bot = hex2rgb(self.t["bg_top"]), hex2rgb(self.t["bg_mid"]), hex2rgb(self.t["bg_bottom"])
        im = Image.new("RGB", (1, W))
        px = im.load()
        for y in range(W):
            p = y / (W - 1)
            c0, c1, q = (top, mid, p / .52) if p < .52 else (mid, bot, (p - .52) / .48)
            px[0, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * q) for i in range(3))
        im = im.resize((W, W))
        glow = Image.new("L", (W, W), 0)
        ImageDraw.Draw(glow).ellipse((-W * .35, -W * .30, W * .95, W * .55), fill=90)
        glow = glow.filter(ImageFilter.GaussianBlur(int(W * .12)))
        im.paste(Image.new("RGB", (W, W), (255, 255, 255)), (0, 0), glow)
        warm = Image.new("L", (W, W), 0)
        ImageDraw.Draw(warm).ellipse((W * .35, W * .55, W * 1.25, W * 1.2), fill=72)
        warm = warm.filter(ImageFilter.GaussianBlur(int(W * .14)))
        im.paste(Image.new("RGB", (W, W), (255, 214, 228)), (0, 0), warm)
        self._bg["bg"] = im
        return im.copy()

    # ── 구성 요소 ───────────────────────────────────────────
    def handle_chip(self, d, text: str, y: int):
        u = SS
        f = font("med", 26 * u, self.root)
        tw = f.getlength(text)
        box = ((SIZE * SS - tw) / 2 - 34 * u, y - 22 * u, (SIZE * SS + tw) / 2 + 34 * u, y + 24 * u)
        d.rounded_rectangle(box, radius=(box[3] - box[1]) / 2, fill=(255, 255, 255, 165),
                            outline=(255, 255, 255, 220), width=2 * u)
        d.ellipse((box[0] + 14 * u, y - 6 * u, box[0] + 26 * u, y + 6 * u), fill=hex2rgb(self.t["accent"]))
        d.text(((SIZE * SS - tw) / 2, y - 15 * u), text, font=f, fill=hex2rgb("#4A4C5A"))

    def headline(self, d, lines, accents, top, size, maxw, center=True):
        u = SS
        y = top
        for line in lines:
            segs, i = [], 0
            while i < len(line):
                hit = next((a for a in accents if line.startswith(a, i)), None)
                if hit:
                    segs.append((hit, True)); i += len(hit)
                else:
                    segs.append((line[i], False)); i += 1
            merged = []
            for text, acc in segs:
                if merged and merged[-1][1] == acc:
                    merged[-1] = (merged[-1][0] + text, acc)
                else:
                    merged.append((text, acc))
            fs = size
            while fs > 24 and sum(font("bold", fs, self.root).getlength(t) for t, _ in merged) > maxw:
                fs -= 2
            f = font("bold", fs, self.root)
            total = sum(f.getlength(t) for t, _ in merged)
            x = ((SIZE * SS) - total) / 2 if center else 84 * u
            asc, desc = f.getmetrics()
            for text, acc in merged:
                d.text((x, y), text, font=f, fill=hex2rgb(self.t["accent"] if acc else "#14151C"))
                x += f.getlength(text)
            y += int((asc + desc) * 1.02)
        return y

    def mascot(self, c: Image.Image, cx: float, cy: float, w: float, shadow: bool = True):
        u = SS
        bw = int(w)
        bh = int(w * 1.14)
        if shadow:
            sw, sh2 = int(bw * 1.1), int(bh * 0.16)
            pad = int(sh2 * 1.2)
            sh = Image.new("L", (sw + pad * 2, sh2 + pad * 2), 0)
            ImageDraw.Draw(sh).ellipse((pad, pad, pad + sw - 1, pad + sh2 - 1), fill=70)
            sh = sh.filter(ImageFilter.GaussianBlur(max(3, int(sh2 * 0.5))))
            c.paste(Image.new("RGB", sh.size, (110, 88, 96)),
                    (int(cx - sh.width / 2), int(cy + bh * 0.44) - pad), sh)

        body = Image.new("RGB", (bw, bh))
        grad = Image.new("RGB", (1, bh))
        light, dark = hex2rgb(self.t["mascot"]), hex2rgb(self.t["mascot_dark"])
        gp = grad.load()
        for y in range(bh):
            q = min(1.0, (y / (bh - 1)) * 1.3) ** .9
            gp[0, y] = tuple(int(light[i] * (1 - q) + dark[i] * q) for i in range(3))
        body = grad.resize((bw, bh))
        mask = Image.new("L", (bw, bh), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse((0, 0, bw - 1, bh * .62), fill=255)
        md.rounded_rectangle((bw * .04, bh * .24, bw * .96, bh * .99), radius=int(bw * .46), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(max(1, int(bw * .012))))
        c.paste(body, (int(cxlex := cx - bw / 2), int(cy - bh / 2)), mask)
        d = ImageDraw.Draw(c)
        ex, ey = bw * .042, bw * .052
        for fx in (.31, .69):
            eyc = cy - bh / 2 + .44 * bh
            d.ellipse((cx - bw / 2 + fx * bw - ex, eyc - ey, cx - bw / 2 + fx * bw + ex, eyc + ey),
                      fill=(40, 36, 44))
        d.arc((cx - bw * .075, cy - bh / 2 + .49 * bh, cx + bw * .075, cy - bh / 2 + .60 * bh),
              start=15, end=165, fill=(40, 36, 44), width=max(2, int(bw * .022)))
        for fx in (.205, .795):
            by = cy - bh / 2 + .555 * bh
            d.ellipse((cx - bw / 2 + fx * bw - bw * .06, by - bw * .03,
                       cx - bw / 2 + fx * bw + bw * .06, by + bw * .03), fill=(244, 168, 168))
        f = font("bold", int(bw * .17), self.root)
        tw = f.getlength("ㅋ")
        d.text((cx - tw / 2, cy + bh * .17), "ㅋ", font=f, fill=(198, 164, 136))

    def laptop(self, c: Image.Image, img_path: str | None, center_x: float, top: float, width: float):
        u = SS
        sh = width * .60
        left = center_x - width / 2
        body = (left - 14 * u, top - 16 * u, left + width + 14 * u, top + sh + 16 * u)
        glow = Image.new("L", (SIZE * SS, SIZE * SS), 0)
        ImageDraw.Draw(glow).ellipse((body[0] - 40 * u, body[3] - 30 * u, body[2] + 40 * u, body[3] + 110 * u), fill=90)
        glow = glow.filter(ImageFilter.GaussianBlur(int(30 * u)))
        c.paste(Image.new("RGB", c.size, (74, 60, 80)), (0, 0), glow)
        d = ImageDraw.Draw(c)
        d.rounded_rectangle(body, radius=18 * u, fill=(232, 233, 240), outline=(198, 200, 210), width=2 * u)
        bezel = (body[0] + 8 * u, body[1] + 8 * u, body[2] - 8 * u, body[3] - 8 * u)
        d.rounded_rectangle(bezel, radius=12 * u, fill=(18, 18, 24))
        inner = (int(bezel[0] + 6 * u), int(bezel[1] + 6 * u), int(bezel[2] - 6 * u), int(bezel[3] - 6 * u))
        w, h = inner[2] - inner[0], inner[3] - inner[1]
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(8 * u), fill=255)
        if img_path and os.path.exists(img_path):
            im = Image.open(img_path).convert("RGB")
            s = max(w / im.width, h / im.height)
            im = im.resize((max(w, int(im.width * s)), max(h, int(im.height * s))), Image.LANCZOS)
            im = im.crop(((im.width - w) // 2, 0, (im.width - w) // 2 + w, h))
        else:
            im = Image.new("RGB", (w, h), (246, 247, 252))
            dd = ImageDraw.Draw(im)
            dd.rectangle((0, 0, w, int(h * .09)), fill=(232, 235, 244))
            for i in range(3):
                dd.rounded_rectangle((int(w * .06), int(h * (.18 + i * .2)), int(w * .94), int(h * (.30 + i * .2))),
                                     radius=int(h * .02), fill=(238, 240, 248))
        c.paste(im, (inner[0], inner[1]), mask)
        # 키보드 면
        bw = width + 120 * u
        by = top + sh + 10 * u
        d.polygon([(center_x - bw / 2, by + 26 * u), (center_x + bw / 2, by + 26 * u),
                   (center_x + width / 2 + 10 * u, by), (center_x - width / 2 - 10 * u, by)], fill=(206, 208, 216))
        d.rounded_rectangle((center_x - 90 * u, by + 3 * u, center_x + 90 * u, by + 11 * u), radius=4 * u,
                            fill=(176, 178, 188))
        return inner

    def pill(self, d, text: str, cx: float, y: float):
        u = SS
        f = font("med", 25 * u, self.root)
        tw = f.getlength(text)
        bw = tw + 74 * u
        d.rounded_rectangle((cx - bw / 2, y - 26 * u, cx + bw / 2, y + 26 * u), radius=26 * u,
                            fill=(255, 255, 255, 210), outline=(255, 255, 255, 245), width=2 * u)
        d.ellipse((cx - bw / 2 + 24 * u, y - 6 * u, cx - bw / 2 + 36 * u, y + 6 * u), fill=hex2rgb(self.t["accent"]))
        d.text((cx - tw / 2 + 10 * u, y - 16 * u), text, font=f, fill=hex2rgb("#14151C"))

    def footer(self, d, left: str, right: str):
        u = SS
        f = font("med", 24 * u, self.root)
        d.text((84 * u, SIZE * SS - 62 * u), left, font=f, fill=(126, 128, 144))
        d.text((SIZE * SS - 84 * u - f.getlength(right), SIZE * SS - 62 * u), right, font=f, fill=(126, 128, 144))

    # ── 카드 4장 ────────────────────────────────────────────
    def card_cover(self, hero: str | None, brand: dict, copy: dict) -> Image.Image:
        u = SS
        c = self.bg().convert("RGBA")
        d = ImageDraw.Draw(c)
        self.handle_chip(d, brand["handle"], 76 * u)
        self.headline(d, copy["cover_head"], copy["cover_accent"], 146 * u, 68 * u, SIZE * SS * .78)
        top, width = 352 * u, 760 * u
        # 마스코트를 먼저 그려 기기 옆에서 내미는 모양으로(몸통 일부는 기기가 가린다)
        self.mascot(c, SIZE * SS / 2 + width / 2 + 34 * u, top + 168 * u, 170 * u, shadow=False)
        box = self.laptop(c, hero, SIZE * SS / 2, top, width)
        self.pill(d, copy["pills"][0], SIZE * SS * .41, box[3] + 150 * u)
        self.pill(d, copy["pills"][1], SIZE * SS * .625, box[3] + 150 * u)
        self.footer(d, brand["footer_left"], brand["footer_right"])
        return c.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)

    def card_proof(self, catalog: str | None, brand: dict, copy: dict) -> Image.Image:
        u = SS
        c = self.bg().convert("RGBA")
        d = ImageDraw.Draw(c)
        self.handle_chip(d, brand["handle"], 78 * u)
        self.headline(d, copy["proof_head"], copy["proof_accent"], 150 * u, 62 * u, SIZE * SS * .84, center=False)
        f = font("reg", 27 * u, self.root)
        y = 322 * u
        for line in copy["proof_lead"]:
            d.text((84 * u, y), line, font=f, fill=hex2rgb("#4A4C5A"))
            y += 46 * u
        self.laptop(c, catalog, SIZE * SS / 2, 470 * u, 780 * u)
        self.footer(d, brand["footer_left"], brand["footer_right"])
        return c.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)

    def card_stats(self, brand: dict, copy: dict) -> Image.Image:
        u = SS
        c = self.bg().convert("RGBA")
        d = ImageDraw.Draw(c)
        self.handle_chip(d, brand["handle"], 78 * u)
        self.headline(d, copy["stats_head"], [], 160 * u, 60 * u, SIZE * SS * .8)
        items = copy["stats"]
        gap, ch = 26 * u, 300 * u
        cw = (SIZE * SS * .84 - gap * (len(items) - 1)) / len(items)
        x0 = (SIZE * SS - (cw * len(items) + gap * (len(items) - 1))) / 2
        y0 = 420 * u
        for i, (num, label) in enumerate(items):
            bx = x0 + i * (cw + gap)
            sh = Image.new("L", (SIZE * SS, SIZE * SS), 0)
            ImageDraw.Draw(sh).ellipse((bx + 10 * u, y0 + ch - 40 * u, bx + cw + 10 * u, y0 + ch + 40 * u), fill=70)
            sh = sh.filter(ImageFilter.GaussianBlur(16 * u))
            c.paste(Image.new("RGB", c.size, (96, 80, 100)), (0, 0), sh)
            d.rounded_rectangle((bx, y0, bx + cw, y0 + ch), radius=30 * u, fill=(255, 255, 255, 235),
                                outline=(255, 255, 255, 255), width=2 * u)
            f = font("bold", 92 * u, self.root)
            d.text((bx + (cw - f.getlength(num)) / 2, y0 + 60 * u), num, font=f, fill=hex2rgb(self.t["accent"]))
            f2 = font("med", 27 * u, self.root)
            d.text((bx + (cw - f2.getlength(label)) / 2, y0 + ch - 90 * u), label, font=f2,
                   fill=hex2rgb("#4A4C5A"))
        mx, my = SIZE * SS * .30, y0 + ch + 132 * u
        tipx, tipy = bx_tip = SIZE * SS * .235, y0 + ch - 26 * u
        d.line((mx + 66 * u, my - 74 * u, tipx, tipy), fill=(214, 196, 176), width=13 * u)
        d.ellipse((tipx - 13 * u, tipy - 13 * u, tipx + 13 * u, tipy + 13 * u), fill=hex2rgb(self.t["accent"]))
        self.mascot(c, mx, my, 186 * u)
        self.footer(d, brand["footer_left"], brand["footer_right"])
        return c.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)

    def card_cta(self, brand: dict, copy: dict) -> Image.Image:
        u = SS
        c = self.bg().convert("RGBA")
        d = ImageDraw.Draw(c)
        self.handle_chip(d, brand["handle"], 78 * u)
        self.headline(d, copy["cta_head"], copy["cta_accent"], 230 * u, 74 * u, SIZE * SS * .86)
        f = font("bold", 44 * u, self.root)
        tw = f.getlength(copy["cta"])
        bw, bh = tw + 130 * u, 108 * u
        by = 620 * u
        d.rounded_rectangle((SIZE * SS / 2 - bw / 2, by, SIZE * SS / 2 + bw / 2, by + bh), radius=bh / 2,
                            fill=hex2rgb(self.t["accent"]))
        d.text((SIZE * SS / 2 - tw / 2, by + 30 * u), copy["cta"], font=f, fill=(255, 255, 255))
        f2 = font("med", 31 * u, self.root)
        d.text((SIZE * SS / 2 - f2.getlength(copy["url"]) / 2, by + bh + 30 * u), copy["url"],
               font=f2, fill=hex2rgb("#4A4C5A"))
        f3 = font("reg", 23 * u, self.root)
        d.text((SIZE * SS / 2 - f3.getlength(copy["seo"]) / 2, by + bh + 84 * u), copy["seo"],
               font=f3, fill=(126, 128, 144))
        self.mascot(c, SIZE * SS * .16, by + bh / 2 - 10 * u, 180 * u)
        self.footer(d, brand["footer_left"], brand["footer_right"])
        return c.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)


DEFAULT_COPY = {
    "cover_head": ["실제 화면 위에서", "AI가 일합니다"],
    "cover_accent": ["AI"],
    "pills": ["0바이트 무전송", "KO / EN"],
    "proof_head": ["지금 열려 있는 주소,", "218곳"],
    "proof_accent": ["218"],
    "proof_lead": ["카드를 누르면 작품이 그 자리에서 열립니다.", "서버도 API 키도 쓰지 않습니다."],
    "stats_head": ["숫자로만 말합니다"],
    "stats": [["218", "라이브 주소"], ["417", "회귀 시험"], ["0 B", "외부 전송"]],
    "cta_head": ["218개 전시장,", "지금 열려 있습니다"],
    "cta_accent": ["218"],
    "cta": "전시장 열기",
    "url": "example.com",
    "seo": "기록관리 × AI · 0바이트 무전송 · KO/EN",
}


def main() -> int:
    ap = argparse.ArgumentParser(description="스튜디오 마스코트 카드 4장(1080×1080) — Chrome 불필요")
    ap.add_argument("--images", default=".", help="hero.png · catalog.png 가 있는 폴더")
    ap.add_argument("--outdir", default="out/studio")
    ap.add_argument("--root", default=".", help="글꼴 루트")
    ap.add_argument("--accent", default=None)
    ap.add_argument("--handle", default="@yourhandle")
    ap.add_argument("--footer-left", default="example.com")
    ap.add_argument("--footer-right", default="2026.12")
    ap.add_argument("--url", default="example.com")
    ap.add_argument("--seo", default="기록관리 × AI · 0바이트 무전송 · KO/EN")
    args = ap.parse_args()

    theme = {"bg_top": "#E3EDFB", "bg_mid": "#F6F1F7", "bg_bottom": "#FCE3EC",
             "accent": args.accent or "#3D63F5", "mascot": "#F6E4D3", "mascot_dark": "#D9BCA4"}
    brand = {"handle": args.handle, "footer_left": args.footer_left, "footer_right": args.footer_right}
    hero = os.path.join(args.images, "hero.png")
    catalog = os.path.join(args.images, "catalog.png")
    os.makedirs(args.outdir, exist_ok=True)

    DEFAULT_COPY["url"] = args.url
    DEFAULT_COPY["seo"] = args.seo
    c = Cards(theme, args.root)
    cards = [("card_01_cover.png", c.card_cover(hero, brand, DEFAULT_COPY)),
             ("card_02_proof.png", c.card_proof(catalog, brand, DEFAULT_COPY)),
             ("card_03_stats.png", c.card_stats(brand, DEFAULT_COPY)),
             ("card_04_cta.png", c.card_cta(brand, DEFAULT_COPY))]
    for name, im in cards:
        path = os.path.join(args.outdir, name)
        im.save(path)
        print(f"{path}  {im.size[0]}×{im.size[1]}")
    print(f"[studio-cards] {len(cards)}장 — 하단 안전영역·출처 표기를 눈으로 검수하세요")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
