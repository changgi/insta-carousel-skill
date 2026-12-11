#!/usr/bin/env python3
"""
render_brand_campaign.py — 브랜드 캠페인 카드뉴스 렌더러.

JSON(또는 YAML) 스펙 하나로 4종 카드를 만든다.

  cover_cutout   스튜디오 누끼 + 키네틱 타이포 표지
  showcase_pill  브랜드 필 배지 + 오브젝트 클러스터 + 하단 헤드라인
  split_photo    상단 풀블리드 현장컷 + 하단 화이트 캡션
  grid_collage   2×3 포토 그리드(흰 거터) + 하단 화이트 캡션

사용:
    python3 scripts/render_brand_campaign.py --spec examples/archive-tools-6/campaign.json --out out
    python3 scripts/render_brand_campaign.py --spec c.json --out out --only 3
    python3 scripts/render_brand_campaign.py --spec c.json --out out --size 1080x1080

산출물: slide_01_*.png …, caption.txt, layout.json (검증기 입력 계약서)

그리기 순서(중요)
-----------------
사진·오브젝트는 캔버스에, **글자는 투명 텍스트 레이어에 따로 그려 마지막에 합성**한다.
그래서 (1) 글자가 오브젝트에 덮이지 않고 (2) 오브젝트 자리를 글자 잉크 박스로 먼저
계산할 수 있다 — 겹침 0 규칙을 좌표 계산으로 보장한다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc_core as core  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TYPE_ORDER = ("cover_cutout", "showcase_pill", "split_photo", "grid_collage")
ASSET_KEYS = ("screen", "cutout", "src")


# ------------------------------------------------------------------ helpers
def load_spec(path: str | Path) -> dict:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in (".yaml", ".yml"):
        import yaml  # type: ignore
        return yaml.safe_load(text)
    return json.loads(text)


def resolve(path: str | None, base: Path) -> str | None:
    if not path:
        return None
    q = Path(path)
    return str(q if q.is_absolute() else (base / q)).replace("\\", "/")


def pct(value: float, total: float) -> int:
    return int(round(float(str(value).rstrip("%")) / 100.0 * total))


class Card:
    """카드 한 장을 그리는 동안의 좌표·기록 상태."""

    def __init__(self, spec: dict, index: int, size, base: Path, deck: dict | None = None):
        self.spec = spec
        self.deck = deck or {}
        self.index = index
        self.W, self.H = size
        self.base = base
        self.img = core.canvas_new(self.W, self.H, spec.get("bg", "#FFFFFF"))
        self.text_layer = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.texts: list[dict] = []
        self.subjects: list[dict] = []
        self.shadows: list[dict] = []
        self.photos: list[dict] = []
        self.decor: list[dict] = []
        self.geometry: dict = {}
        self.brand = {**(self.deck.get("brand") or {}), **(spec.get("brand") or {})}
        self.palette = {**(self.deck.get("palette") or {}), **(spec.get("palette") or {})}
        self.accent = self.palette.get("brand", self.brand.get("color", "#1F4ED8"))
        self.ink = self.palette.get("ink", "#0B0B0C")
        self.sub = self.palette.get("sub", "#55565C")
        self.margin = int(round(0.080 * self.W))
        self.condense = float(spec.get("condense", self.deck.get("condense", 0.76)))
        self.leading = float(spec.get("leading", self.deck.get("leading", 0.98)))
        self.tracking = float(spec.get("tracking", self.deck.get("tracking", -0.02)))

    # --- 공통 인자 ------------------------------------------------------
    def obj_spec(self, spec: dict) -> dict:
        """오브젝트 스펙의 자산 경로를 스펙 파일 기준으로 절대화한다."""
        out = dict(spec or {})
        for key in ASSET_KEYS:
            if out.get(key):
                out[key] = resolve(str(out[key]), self.base)
        if isinstance(out.get("cluster"), list):
            out["cluster"] = [self.obj_spec(o) for o in out["cluster"]]
        return out

    # --- 기록 ---------------------------------------------------------
    def add_texts(self, recs, role: str) -> None:
        for r in recs:
            if r.get("text"):
                self.texts.append({"role": role, **r})

    def highlight_segments(self, line: str, hl: dict | None, line_no: int):
        if not hl or int(hl.get("line", 1)) != line_no or not hl.get("word"):
            return [(line, self.ink)]
        word = str(hl["word"])
        if word not in line:
            return [(line, self.ink)]
        color, ratio = core.darken_for_text(str(hl.get("color") or self.accent), "#FFFFFF", 4.5)
        self.geometry.setdefault("highlight", {"color": color, "contrast_on_white": round(ratio, 2)})
        before, _, after = line.partition(word)
        segs = []
        if before:
            segs.append((before, self.ink))
        segs.append((word, color))
        if after:
            segs.append((after, self.ink))
        return segs

    def headline_segments(self, lines, hl):
        return [self.highlight_segments(str(t), hl, i + 1) for i, t in enumerate(lines or [])]

    # --- 글자 ---------------------------------------------------------
    def draw_headline(self, lines, hl, *, bottom=None, top=None, x=None, size=None,
                      max_width=None, role="headline", max_width_ratio=1.0):
        x = self.margin if x is None else x
        max_width = max_width if max_width is not None else int((self.W - 2 * self.margin) * max_width_ratio)
        size = size or int(round(0.117 * self.H))
        recs = core.draw_kinetic_block(
            self.text_layer, self.headline_segments(lines, hl),
            x=x, top=top, bottom=bottom, max_width=max_width,
            size=size, min_size=int(size * 0.55), weight="black",
            tracking_em=self.tracking, leading=self.leading, squeeze_max=0.42,
            condense=self.condense, fill=self.ink,
        )
        self.add_texts(recs, role)
        return recs

    def headline_height(self, lines, hl, *, size, max_width=None, max_width_ratio=1.0) -> int:
        max_width = max_width if max_width is not None else int((self.W - 2 * self.margin) * max_width_ratio)
        segs = self.headline_segments(lines, hl)
        scratch = Image.new("RGBA", (int(max_width) + 8, int(self.H * 1.2)), (0, 0, 0, 0))
        recs = core.draw_kinetic_block(scratch, segs, x=0, top=0, max_width=max_width,
                                      size=size, min_size=int(size * 0.55), weight="black",
                                      tracking_em=self.tracking, leading=self.leading,
                                      squeeze_max=0.42, condense=self.condense, fill=self.ink)
        if not recs:
            return 0
        return max(r["box"][3] for r in recs) - min(r["box"][1] for r in recs)

    def draw_kicker(self, text: str, x: float, y: float, color: str | None = None) -> None:
        f = core.load_font("bold", int(0.022 * self.H))
        lay, _ = core.render_line_layer([(str(text), color or self.sub)], f, 0.10)
        self.text_layer.alpha_composite(lay, (int(x), int(y)))
        self.texts.append({"role": "kicker", "text": str(text),
                           "box": [int(x), int(y), int(x) + lay.width, int(y) + lay.height],
                           "size": f.size, "color": color or self.sub})

    def draw_badge(self, text: str, *, x=None, y=None, height=None, color=None) -> dict:
        height = height or int(round(0.050 * self.H))
        rec = core.draw_pill(self.text_layer, str(text),
                             x if x is not None else self.margin,
                             y if y is not None else int(round(0.062 * self.H)),
                             height=height, color=color or self.accent,
                             size=int(height * 0.50), tracking_em=0.03)
        self.add_texts([rec], "badge")
        self.geometry["badge"] = {"box": rec["box"], "fill": rec["fill"], "text_color": rec["color"]}
        return rec

    def draw_brand_row(self, *, height=None, bottom=None) -> None:
        height = height or int(round(0.055 * self.H))
        recs = core.draw_brand_row(
            self.text_layer, {**self.brand, "color": self.brand.get("color", self.accent)},
            x=self.margin,
            bottom=bottom if bottom is not None else self.H - int(round(0.045 * self.H)),
            height=height, ink=self.ink, sub=self.sub,
        )
        for r in recs:
            if r.get("role") == "icon":
                self.subjects.append({"name": "brand_icon", "kind": "icon", "box": r["box"]})
            elif r.get("text"):
                self.texts.append(r)
        self.geometry["brand_row"] = {"height": height}

    # --- 오브젝트 ------------------------------------------------------
    def place_object(self, spec: dict, box, *, anchor="center-bottom", shadow=None, name="subject",
                     scale: float = 1.0) -> dict:
        bx0, by0, bx1, by1 = box
        bw_box, bh_box = int((bx1 - bx0) * scale), int((by1 - by0) * scale)
        obj, info = core.build_object(self.obj_spec(spec), accent=self.accent,
                                      box_w=max(1, bw_box), box_h=max(1, bh_box))
        bw, bh = obj.width, obj.height
        if anchor == "center-bottom":
            x, y = bx0 + (bx1 - bx0 - bw) // 2, by1 - bh
        elif anchor == "right-bottom":
            x, y = bx1 - bw, by1 - bh
        elif anchor == "center":
            x, y = bx0 + (bx1 - bx0 - bw) // 2, by0 + (by1 - by0 - bh) // 2
        else:
            x, y = bx0, by0

        cfg = {"dx": 0, "dy": int(0.008 * self.H), "blur": int(0.020 * self.H),
               "opacity": 0.14, "grow": 0, "floor": 1.0}
        cfg.update(spec.get("shadow") or {})
        cfg.update(shadow or {})

        if float(cfg.get("floor", 1.0)) > 0:
            rx = bw * float(cfg.get("floor_rx", 0.46))
            ry = max(5, bh * float(cfg.get("floor_ry", 0.020)))
            sb = core.floor_shadow(
                self.img,
                cx=x + bw * float(cfg.get("floor_cx", 0.5)) + float(cfg.get("floor_dx", 0)),
                cy=y + bh - ry * 0.35, rx=rx, ry=ry,
                opacity=float(cfg.get("floor_opacity", 0.16)), blur=max(5, ry * 0.8),
            )
            self.shadows.append({"kind": "floor", "box": list(sb), "object": name})
        if float(cfg.get("opacity", 0)) > 0:
            sh = core.drop_shadow(obj, blur=float(cfg["blur"]), offset=(int(cfg["dx"]), int(cfg["dy"])),
                                  opacity=float(cfg["opacity"]), grow=int(cfg.get("grow", 0)))
            self.img.alpha_composite(sh, (x, y))
            self.shadows.append({"kind": "drop", "box": [x, y, x + sh.width, y + sh.height], "object": name})
        self.img.alpha_composite(obj, (x, y))
        rec = {"name": name, "kind": info.get("kind"), "box": [x, y, x + bw, y + bh],
               "alpha": core.alpha_stats(obj), **info}
        self.subjects.append(rec)
        return rec

    # --- 타입 A: 스튜디오 누끼 + 키네틱 타이포 ---------------------------
    def cover_cutout(self) -> None:
        has_brand = bool(self.spec.get("brand_row", True))
        bottom = int(round((1 - float(self.spec.get("copy_bottom", 0.198 if has_brand else 0.098))) * self.H))
        size = int(round(float(self.spec.get("display_size", 0.120)) * self.H))
        width_ratio = float(self.spec.get("headline_width", 0.60))
        recs = self.draw_headline(self.spec.get("headline", []), self.spec.get("highlight"),
                                  bottom=bottom, size=size, role="headline",
                                  max_width_ratio=width_ratio)
        if not recs:
            raise ValueError("cover_cutout: headline 이 비어 있습니다")
        head_top = min(r["box"][1] for r in recs)
        head_right = max(r["box"][2] for r in recs)

        obj = self.spec.get("object") or {"kind": "phone"}
        z = obj.get("zone") or {}
        gap = int(0.020 * self.W)
        zx0 = max(pct(z.get("x", 38), self.W), head_right + gap)
        zx1 = pct(z.get("x1", 98), self.W)
        zy0 = pct(z.get("y", 3), self.H)
        zy1 = bottom + pct(z.get("y1", 1), self.H)
        if zx1 - zx0 < int(0.20 * self.W):
            zx1 = self.W + int(0.03 * self.W)
        self.geometry["subject_zone"] = [zx0, zy0, zx1, zy1]
        rec = self.place_object(obj, (zx0, zy0, zx1, zy1), anchor="center-bottom",
                                scale=float(obj.get("scale", 0.90)),
                                shadow={"opacity": 0.12, "dy": int(0.012 * self.H), "blur": int(0.026 * self.H)})
        if rec["box"][1] <= 0:
            self.geometry["subject_cropped_top"] = True

        if self.spec.get("speed_lines"):
            first = recs[0]["box"]
            sw = core.draw_speed_lines(self.text_layer, self.margin - int(0.012 * self.W),
                                       first[1] + int(0.026 * self.H),
                                       color=self.ink, scale=self.W / 1080.0)
            self.decor.extend(sw)
            dots_x = head_right + int(0.048 * self.W)
            if dots_x + int(0.05 * self.W) < rec["box"][0]:
                self.decor.extend(core.motion_dots(self.text_layer, dots_x,
                                                   first[1] + int(0.055 * self.H), color=self.ink,
                                                   scale=self.W / 1080.0, n=2))
        if has_brand:
            self.draw_brand_row()

    # --- 타입 B: 필 배지 + 오브젝트 클러스터 ----------------------------
    def showcase_pill(self) -> None:
        if self.spec.get("badge"):
            self.draw_badge(self.spec["badge"])
        bottom = self.H - int(round(float(self.spec.get("headline_bottom", 0.080)) * self.H))
        size = int(round(float(self.spec.get("headline_size", 0.078)) * self.H))
        lines = self.spec.get("headline", [])
        recs = self.draw_headline(lines, self.spec.get("highlight"), bottom=bottom, size=size, role="headline")
        if not recs:
            raise ValueError("showcase_pill: headline 이 비어 있습니다")
        head_top = min(r["box"][1] for r in recs)

        cluster = self.spec.get("cluster") or [{"kind": "phone", "height": 0.42}]
        baseline = int(round(float(self.spec.get("baseline", 0.722)) * self.H))
        scale = float(self.spec.get("cluster_scale", 1.0))
        gap_ratio = float(self.spec.get("cluster_gap", -0.05))
        badge_bottom = self.geometry.get("badge", {}).get("box", [0, 0, 0, int(0.12 * self.H)])[3]
        max_h = min(baseline - badge_bottom - int(0.05 * self.H), int(0.58 * self.H))
        avail_w = self.W - 2 * self.margin

        items = []
        for o in cluster:
            target_h = min(float(o.get("height", 0.40)) * self.H * scale, max_h)
            probe, _ = core.build_object(self.obj_spec({k: v for k, v in o.items() if k != "rotate"}),
                                         accent=self.accent, box_w=int(target_h * 2.4), box_h=int(target_h))
            items.append((o, probe.width, probe.height))

        widths = [w for _, w, _ in items]
        heights = [h for _, _, h in items]
        total = sum(widths) + gap_ratio * max(heights) * max(0, len(items) - 1)
        k = min(1.0, avail_w / total) if total > 0 else 1.0
        heights = [h * k for h in heights]
        widths = [w * k for w in widths]
        total = sum(widths) + gap_ratio * max(heights) * max(0, len(items) - 1)

        core.floor_shadow(self.img, cx=self.W / 2, cy=baseline - int(0.002 * self.H),
                          rx=total * 0.58, ry=max(8, int(0.016 * self.H)),
                          opacity=0.13, blur=int(0.013 * self.H))
        self.shadows.append({"kind": "cluster_floor",
                             "box": [int(self.W / 2 - total * 0.6), int(baseline - 0.028 * self.H),
                                     int(self.W / 2 + total * 0.6), int(baseline + 0.016 * self.H)]})

        x = self.W / 2 - total / 2
        for (o, _, _), hh, ww in zip(items, heights, widths):
            obj, info = core.build_object(self.obj_spec(o), accent=self.accent,
                                          box_w=int(max(ww, 1)), box_h=int(max(hh, 1)))
            ox = int(x)
            oy = int(baseline - obj.height - float(o.get("lift", 0)) * self.H)
            sh = core.drop_shadow(obj, blur=max(6, 0.010 * self.H), offset=(0, int(0.005 * self.H)), opacity=0.09)
            self.img.alpha_composite(sh, (ox, oy))
            self.img.alpha_composite(obj, (ox, oy))
            self.subjects.append({"name": f"cluster_{len(self.subjects)}", "kind": info.get("kind"),
                                  "box": [ox, oy, ox + obj.width, oy + obj.height],
                                  "alpha": core.alpha_stats(obj), **info})
            x += obj.width + gap_ratio * max(heights)
        self.geometry["cluster"] = {"baseline": baseline, "total_w": int(total), "items": len(cluster)}

    # --- 타입 C: 상단 풀블리드 사진 + 하단 화이트 캡션 ------------------
    def split_photo(self) -> None:
        ratio = float(self.spec.get("photo_ratio", 0.70))
        ph = int(round(ratio * self.H))
        photo = self.spec.get("photo") or {}
        src = resolve(photo.get("src"), self.base)
        if not src:
            raise ValueError("split_photo: photo.src 가 필요합니다")
        focus = tuple(photo.get("focus", [0.5, 0.5]))
        zoom = float(photo.get("zoom", 1.0))
        self.img.alpha_composite(core.load_photo(src, self.W, ph, focus, zoom).convert("RGBA"), (0, 0))
        self.photos.append({"src": os.path.basename(src), "box": [0, 0, self.W, ph],
                            "focus": list(focus), "zoom": zoom})
        core.white_band(self.img, ph, self.H, self.spec.get("bg", "#FFFFFF"))
        self.geometry["photo_band"] = {"ratio": ratio, "y": ph, "focus": list(focus), "zoom": zoom}

        if self.spec.get("kicker"):
            self.draw_kicker(self.spec["kicker"], self.margin, ph + int(0.036 * self.H))
        self.copy_in_band(ph, self.spec, default_size=0.080)
        if self.spec.get("brand_row"):
            self.draw_brand_row(height=int(0.038 * self.H))
        if self.spec.get("brand_corner"):
            self.draw_brand_corner()

    # --- 타입 D: 2×3 포토 그리드 콜라주 --------------------------------
    def grid_collage(self) -> None:
        ratio = float(self.spec.get("grid_ratio", 0.70))
        gh = int(round(ratio * self.H))
        gutter = int(round(float(self.spec.get("gutter", 0.0085)) * self.W))
        photos = self.spec.get("photos") or []
        cols = int(self.spec.get("cols", 2))
        rows = int(self.spec.get("rows", 3))
        need = cols * rows
        if len(photos) < need:
            raise ValueError(f"grid_collage: 사진 {need}장이 필요합니다(현재 {len(photos)}장)")
        cw = (self.W - gutter * (cols - 1)) // cols
        ch = (gh - gutter * (rows - 1)) // rows
        band = core.canvas_new(self.W, gh, self.spec.get("bg", "#FFFFFF"))
        for i in range(need):
            p = photos[i]
            src = resolve(p.get("src") if isinstance(p, dict) else p, self.base)
            focus = tuple(p.get("focus", [0.5, 0.5])) if isinstance(p, dict) else (0.5, 0.5)
            zoom = float(p.get("zoom", 1.0)) if isinstance(p, dict) else 1.0
            cx, cy = (i % cols) * (cw + gutter), (i // cols) * (ch + gutter)
            band.alpha_composite(core.load_photo(src, cw, ch, focus, zoom).convert("RGBA"), (cx, cy))
            self.photos.append({"src": os.path.basename(src), "box": [cx, cy, cx + cw, cy + ch],
                                "focus": list(focus), "zoom": zoom})
        self.img.alpha_composite(band, (0, 0))
        core.white_band(self.img, gh, self.H, self.spec.get("bg", "#FFFFFF"))
        self.geometry["grid"] = {"ratio": ratio, "gutter": gutter, "cols": cols, "rows": rows,
                                 "cell": [cw, ch], "height": gh}

        if self.spec.get("kicker"):
            self.draw_kicker(self.spec["kicker"], self.margin, gh + int(0.036 * self.H))
        self.copy_in_band(gh, self.spec, default_size=0.080)
        if self.spec.get("brand_row"):
            self.draw_brand_row(height=int(0.038 * self.H))
        if self.spec.get("brand_corner"):
            self.draw_brand_corner()

    # --- 흰 밴드 안 세로 균형 ------------------------------------------
    def copy_in_band(self, band_top: int, spec: dict, *, default_size: float) -> None:
        """사진 밴드 아래 흰 여백에서 카피 블록을 세로 가운데에 가깝게 놓는다.

        위·아래 여백 중 작은 쪽이 최소값(band_gap)을 지키도록 bottom 을 정한다.
        """
        size = int(round(float(spec.get("headline_size", default_size)) * self.H))
        lines = spec.get("headline", [])
        hl = spec.get("highlight")
        block_h = self.headline_height(lines, hl, size=size)
        band_h = self.H - band_top
        min_gap = int(float(spec.get("band_gap", 0.078)) * self.H)
        # 위 여백 = min_gap, 아래 여백 = 남는 공간(균형)
        top = band_top + min_gap
        if top + block_h + min_gap > self.H:
            top = max(band_top + int(0.03 * self.H), self.H - min_gap - block_h)
        self.geometry.setdefault("copy", {})["band"] = {"top": top, "height": block_h,
                                                        "band_h": band_h}
        self.draw_headline(lines, hl, top=top, size=size, role="headline")

    # --- 꼬리표 --------------------------------------------------------
    def draw_brand_corner(self, *, height=None) -> None:
        """사진 카드 우하단의 작은 브랜드 마크 — 캠페인 일관성(브랜드 컬러 점유)을 지킨다."""
        height = height or int(round(0.034 * self.H))
        icon_h = int(height * 1.15)
        icon, _ = core.build_object({"kind": "tile", "accent": self.brand.get("color", self.accent),
                                     "glyph": self.brand.get("glyph", "doc")},
                                    accent=self.accent, box_w=icon_h, box_h=icon_h)
        name = str(self.brand.get("name", ""))
        f = core.load_font("extrabold", int(height * 0.62))
        lay, _ = core.render_line_layer([(name, self.sub)], f, -0.01)
        total_w = icon.width + int(height * 0.30) + lay.width
        x1 = self.W - self.margin
        y1 = self.H - int(round(0.030 * self.H))
        ix, iy = x1 - total_w, y1 - icon_h
        self.text_layer.alpha_composite(icon, (int(ix), int(iy)))
        self.text_layer.alpha_composite(lay, (int(ix + icon.width + height * 0.30),
                                             int(iy + (icon_h - lay.height) / 2)))
        self.texts.append({"role": "brand_corner", "text": name,
                           "box": [int(ix + icon.width + height * 0.30), int(iy), int(ix + total_w), int(iy + lay.height)],
                           "size": f.size, "color": self.sub})
        self.subjects.append({"name": "brand_icon", "kind": "icon", "box": [int(ix), int(iy), int(ix + icon.width), int(iy + icon_h)]})

    # --- 마무리 --------------------------------------------------------
    def finalize(self) -> Image.Image:
        self.img.alpha_composite(self.text_layer)
        return self.img


# ------------------------------------------------------------------- render
def render_card(spec: dict, index: int, size, base: Path, deck: dict | None = None):
    card_type = str(spec.get("type"))
    if card_type not in TYPE_ORDER:
        raise ValueError(f"알 수 없는 카드 타입: {card_type} (허용: {', '.join(TYPE_ORDER)})")
    c = Card(spec, index, size, base, deck)
    getattr(c, card_type)()
    img = c.finalize()
    record = {
        "index": index,
        "type": card_type,
        "canvas": [c.W, c.H],
        "texts": c.texts,
        "subjects": c.subjects,
        "shadows": c.shadows,
        "photos": c.photos,
        "decor": c.decor,
        "geometry": c.geometry,
        "margin": c.margin,
        "meta": {k: spec[k] for k in ("name", "note") if k in spec},
    }
    return img, record


def build_caption(spec: dict) -> str:
    cap = spec.get("caption") or {}
    if not cap:
        return ""
    lines: list[str] = []
    if cap.get("hook"):
        lines.append(str(cap["hook"]))
    if cap.get("body"):
        lines.append("")
        lines.extend(str(b) for b in (cap["body"] if isinstance(cap["body"], list) else [cap["body"]]))
    if cap.get("cta"):
        lines.extend(["", str(cap["cta"])])
    facts = [("캠페인", cap.get("campaign")), ("기간", cap.get("period")), ("링크", cap.get("link")),
             ("자료", cap.get("source")), ("사진", cap.get("photo")), ("글", cap.get("author"))]
    if any(v for _, v in facts):
        lines.append("")
        for label, value in facts:
            if value:
                lines.append(f"▪️{label} · {value}")
    if cap.get("hashtags"):
        lines.extend(["", " ".join("#" + str(t).lstrip("#") for t in cap["hashtags"])])
    return "\n".join(lines).strip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default="campaign_out")
    ap.add_argument("--size", default=None, help="WxH — 스펙의 size 를 덮어쓴다")
    ap.add_argument("--only", default=None, help="일부 카드만 (예: 1,3)")
    ap.add_argument("--expect", type=int, default=None, help="기대 장수")
    ap.add_argument("--scale", type=float, default=1.0, help="출력 배율(미리보기용)")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    base = spec_path.parent
    spec = load_spec(spec_path)
    cards = spec.get("cards") or []
    if not cards:
        sys.exit("[오류] cards 가 비어 있습니다")
    if args.expect is not None and len(cards) != args.expect:
        sys.exit(f"[오류] 카드 수 불일치 — 기대 {args.expect}장, 실제 {len(cards)}장")

    w, h = (int(x) for x in (args.size or spec.get("size", "1080x1350")).lower().split("x"))
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    only = {int(v) for v in args.only.split(",")} if args.only else None

    palette = spec.get("palette", {})
    layout = {
        "spec": str(spec_path),
        "campaign": spec.get("campaign", {}),
        "size": [w, h],
        "palette": {"brand": palette.get("brand", spec.get("brand", {}).get("color", "#1F4ED8")),
                    "bg": palette.get("bg", "#FFFFFF"),
                    "ink": palette.get("ink", "#0B0B0C"),
                    "sub": palette.get("sub", "#55565C")},
        "margin": int(round(0.0648 * w)),
        "cards": [],
    }

    for i, card_spec in enumerate(cards, 1):
        img, rec = render_card(card_spec, i, (w, h), base, deck=spec)
        name = f"slide_{i:02d}_{rec['type']}.png"
        rec["file"] = name
        if not only or i in only:
            if args.scale != 1.0:
                img = img.resize((int(w * args.scale), int(h * args.scale)), Image.LANCZOS)
            img.convert("RGB").save(out / name, "PNG", optimize=True)
            print(f"  {name}  {img.width}x{img.height}")
        layout["cards"].append(rec)

    (out / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1), encoding="utf-8")
    caption = build_caption(spec)
    if caption:
        (out / "caption.txt").write_text(caption, encoding="utf-8")
    print(f"[완료] {len(cards)}장 → {out}")


if __name__ == "__main__":
    main()
