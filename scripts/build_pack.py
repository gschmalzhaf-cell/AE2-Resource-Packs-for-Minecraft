#!/usr/bin/env python3
"""
Sylvan AE2 (Waldmagie) — 64x64 Minecraft Resource Pack Builder for Applied Energistics 2 (MC 26.x).

Processes Nano Banana source textures in `sources/` into crisp 64x64 Minecraft textures,
animated `.mcmeta` strips, connected-texture variants, crystal items, terminal overlays,
and all 17 AE2 cable colors.
"""

from __future__ import annotations

import colorsys
import json
import math
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "sources"
TEX_DIR = ROOT / "assets" / "ae2" / "textures"
DIST_DIR = ROOT / "dist"

RES = 64

# All 17 AE2 cable color keys -> RGB hex for the glowing crystal mana core
CABLE_COLORS: dict[str, tuple[int, int, int]] = {
    "transparent": (155, 95, 232),   # Natural Fluix amethyst-violet
    "white": (235, 245, 240),
    "orange": (238, 145, 52),
    "magenta": (212, 86, 212),
    "light_blue": (102, 204, 245),
    "yellow": (245, 216, 76),
    "lime": (122, 230, 72),
    "pink": (242, 142, 188),
    "gray": (118, 126, 124),
    "light_gray": (178, 186, 182),
    "cyan": (66, 206, 198),
    "purple": (146, 74, 224),
    "blue": (72, 122, 232),
    "brown": (156, 104, 62),
    "green": (72, 196, 96),
    "red": (224, 68, 72),
    "black": (54, 58, 62),
}


def load_source(name: str, size: int = RES) -> Image.Image:
    """Load a Nano Banana source texture and downscale crisply to `size x size` RGBA."""
    path = SRC_DIR / name
    img = Image.open(path).convert("RGBA")
    # BOX resampling averages each 16x16 pixel block cleanly into 1 crisp pixel
    resized = img.resize((size, size), Image.Resampling.BOX)
    # Subtle contrast boost to preserve crisp Minecraft pixel readability
    rgb = resized.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.12)
    out = rgb.convert("RGBA")
    out.putalpha(resized.getchannel("A"))
    return out


def save_png(img: Image.Image, rel_path: str) -> None:
    out_path = TEX_DIR / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def save_mcmeta(rel_path: str, data: dict) -> None:
    out_path = TEX_DIR / f"{rel_path}.mcmeta"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def adjust_brightness(img: Image.Image, factor: float) -> Image.Image:
    rgb = ImageEnhance.Brightness(img.convert("RGB")).enhance(factor)
    out = rgb.convert("RGBA")
    out.putalpha(img.getchannel("A"))
    return out


def is_glowing_rune_pixel(r: int, g: int, b: int) -> bool:
    """Detect glowing emerald/amethyst rune pixels in controller Nano Banana textures."""
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    # High saturation + bright emerald (0.33..0.52) or amethyst/magenta (0.68..0.90)
    if v > 0.45 and s > 0.38:
        if 0.30 <= h <= 0.54 or 0.66 <= h <= 0.92:
            return True
    # Very bright glowing cores
    if v > 0.78 and s > 0.20:
        return True
    return False


def build_controller_set(base_img: Image.Image, prefix: str) -> None:
    """Build unpowered, powered, conflict, and 12-frame animated lights strip for controller."""
    w, h = base_img.size
    unpowered = base_img.copy()
    conflict = base_img.copy()

    px_base = base_img.load()
    px_unp = unpowered.load()
    px_conf = conflict.load()

    rune_mask: list[tuple[int, int, float, float]] = []  # (x, y, hue, val)

    for y in range(h):
        for x in range(w):
            r, g, b, a = px_base[x, y]
            if is_glowing_rune_pixel(r, g, b):
                hue, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                rune_mask.append((x, y, hue, val))
                # Unpowered: carved dark mossy slate groove
                dark = int(28 + val * 26)
                px_unp[x, y] = (dark, dark + 6, dark + 2, 255)
                # Conflict: warm crimson-amber warning runes
                cr, cg, cb = colorsys.hsv_to_rgb(0.02 + (hue * 0.08), min(1.0, sat * 1.15), min(1.0, val * 1.05))
                px_conf[x, y] = (int(cr * 255), int(cg * 255), int(cb * 255), 255)

    save_png(unpowered, f"block/{prefix}.png")
    save_png(base_img, f"block/{prefix}_powered.png")
    save_png(conflict, f"block/{prefix}_conflict.png")

    # 12-frame animated lights overlay (transparent everywhere except glowing runes)
    frames = 12
    strip = Image.new("RGBA", (w, h * frames), (0, 0, 0, 0))
    # Smooth forest-magic palette cycle: emerald -> aqua -> amethyst -> amber -> emerald
    cycle_hues = [
        0.40, 0.44, 0.49, 0.56,
        0.74, 0.78, 0.82, 0.76,
        0.11, 0.14, 0.30, 0.36,
    ]
    px_strip = strip.load()
    for f_idx in range(frames):
        target_hue = cycle_hues[f_idx]
        pulse = 0.88 + 0.12 * math.sin((f_idx / frames) * 2.0 * math.pi)
        for x, y, orig_hue, val in rune_mask:
            # Preserve subtle dual-tone offset between emerald & amethyst channels
            offset = 0.12 if orig_hue > 0.6 else 0.0
            nh = (target_hue + offset) % 1.0
            nr, ng, nb = colorsys.hsv_to_rgb(nh, 0.82, min(1.0, val * pulse * 1.08))
            alpha = int(min(255, max(110, val * 255)))
            px_strip[x, f_idx * h + y] = (int(nr * 255), int(ng * 255), int(nb * 255), alpha)

    save_png(strip, f"block/{prefix}_lights.png")
    save_mcmeta(
        f"block/{prefix}_lights.png",
        {"animation": {"interpolate": True, "frametime": 25}},
    )


def build_connected_block_variants(
    base_img: Image.Image,
    name_prefix: str,
    animated: bool = False,
) -> None:
    """Create AE2 connected-texture variants (base, center, empty, h, v)."""
    w, h = base_img.size

    def make_variant(border_top: bool, border_bottom: bool, border_left: bool, border_right: bool) -> Image.Image:
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        dark_edge = (20, 26, 22, 90)
        light_edge = (230, 255, 240, 55)
        b = 2
        if border_top:
            draw.rectangle([0, 0, w - 1, b - 1], fill=light_edge)
        if border_bottom:
            draw.rectangle([0, h - b, w - 1, h - 1], fill=dark_edge)
        if border_left:
            draw.rectangle([0, 0, b - 1, h - 1], fill=light_edge)
        if border_right:
            draw.rectangle([w - b, 0, w - 1, h - 1], fill=dark_edge)
        return Image.alpha_composite(base_img, overlay)

    variants = {
        f"block/{name_prefix}.png": make_variant(True, True, True, True),
        f"block/{name_prefix}_center.png": make_variant(False, False, False, False),
        f"block/{name_prefix}_empty.png": base_img.copy(),
        f"block/{name_prefix}_h.png": make_variant(True, True, False, False),
        f"block/{name_prefix}_v.png": make_variant(False, False, True, True),
    }

    mcmeta = {
        "animation": {
            "interpolate": True,
            "frames": [{"index": 0, "time": 32}, {"index": 1, "time": 4}],
        }
    }

    for rel_path, img in variants.items():
        if animated:
            frame0 = img
            frame1 = ImageEnhance.Brightness(img.convert("RGB")).enhance(1.16)
            frame1 = ImageEnhance.Color(frame1).enhance(1.18).convert("RGBA")
            strip = Image.new("RGBA", (w, h * 2))
            strip.paste(frame0, (0, 0))
            strip.paste(frame1, (0, h))
            save_png(strip, rel_path)
            save_mcmeta(rel_path, mcmeta)
        else:
            save_png(img, rel_path)


def build_quartz_bricks(quartz_img: Image.Image) -> Image.Image:
    """Carve crisp mossy crystal bricks from the Nano Banana Certus Quartz texture."""
    out = quartz_img.copy()
    draw = ImageDraw.Draw(out, "RGBA")
    mortar = (38, 62, 46, 175)
    highlight = (235, 255, 248, 85)
    for row in range(4):
        y0 = row * 16
        draw.line([(0, y0), (RES - 1, y0)], fill=mortar, width=2)
        draw.line([(0, y0 + 2), (RES - 1, y0 + 2)], fill=highlight, width=1)
        offset = 0 if row % 2 == 0 else 16
        for x in range(offset, RES, 32):
            draw.line([(x, y0), (x, y0 + 15)], fill=mortar, width=2)
            if x + 2 < RES:
                draw.line([(x + 2, y0 + 2), (x + 2, y0 + 14)], fill=highlight, width=1)
    return out


def build_crystal_shard(
    source_tex: Image.Image,
    outline_color: tuple[int, int, int],
    highlight_color: tuple[int, int, int],
    moss_base: bool = True,
) -> Image.Image:
    """Sculpt a 64x64 RGBA pixel-art crystal item textured directly from a Nano Banana crystal block."""
    mask = Image.new("L", (RES, RES), 0)
    mdraw = ImageDraw.Draw(mask)
    # Main central crystal spire + two side crystal shards (Minecraft crystal silhouette)
    main_poly = [(32, 6), (44, 18), (42, 48), (32, 56), (22, 48), (20, 18)]
    left_poly = [(14, 24), (22, 28), (24, 50), (16, 48), (11, 34)]
    right_poly = [(50, 22), (53, 36), (48, 50), (40, 50), (42, 28)]
    mdraw.polygon(left_poly, fill=255)
    mdraw.polygon(right_poly, fill=255)
    mdraw.polygon(main_poly, fill=255)

    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    out.paste(source_tex, (0, 0), mask)

    draw = ImageDraw.Draw(out, "RGBA")
    # Facet highlights & crisp pixel outline
    draw.polygon(left_poly, outline=(*outline_color, 255))
    draw.polygon(right_poly, outline=(*outline_color, 255))
    draw.polygon(main_poly, outline=(*outline_color, 255))
    # Inner specular ridge
    draw.line([(32, 8), (32, 52)], fill=(*highlight_color, 180), width=2)
    draw.line([(24, 20), (32, 10)], fill=(*highlight_color, 210), width=2)
    draw.line([(16, 26), (20, 44)], fill=(*highlight_color, 150), width=1)

    if moss_base:
        # Tiny touch of forest moss hugging the crystal root
        moss_pts = [(24, 50), (28, 53), (35, 53), (40, 50), (32, 56)]
        draw.polygon(moss_pts, fill=(58, 96, 42, 235), outline=(34, 58, 26, 255))
        draw.point([(27, 52), (31, 54), (36, 52)], fill=(116, 168, 72, 255))
    return out


def build_crystal_bud(source_tex: Image.Image, scale: float) -> Image.Image:
    """Build 64x64 RGBA crystal bud/cluster block texture anchored at the bottom."""
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    mask = Image.new("L", (RES, RES), 0)
    mdraw = ImageDraw.Draw(mask)

    base_y = 63
    h_main = int(48 * scale)
    h_side = int(32 * scale)
    w_main = int(12 * scale)

    main_spire = [
        (32, base_y - h_main),
        (32 + w_main, base_y - int(h_main * 0.65)),
        (32 + int(w_main * 0.8), base_y),
        (32 - int(w_main * 0.8), base_y),
        (32 - w_main, base_y - int(h_main * 0.65)),
    ]
    left_spire = [
        (32 - int(18 * scale), base_y - h_side),
        (32 - int(8 * scale), base_y - int(h_side * 0.55)),
        (32 - int(6 * scale), base_y),
        (32 - int(18 * scale), base_y),
        (32 - int(22 * scale), base_y - int(h_side * 0.55)),
    ]
    right_spire = [
        (32 + int(18 * scale), base_y - int(h_side * 0.92)),
        (32 + int(22 * scale), base_y - int(h_side * 0.5)),
        (32 + int(17 * scale), base_y),
        (32 + int(6 * scale), base_y),
        (32 + int(8 * scale), base_y - int(h_side * 0.55)),
    ]

    for poly in (left_spire, right_spire, main_spire):
        mdraw.polygon(poly, fill=255)

    out.paste(source_tex, (0, 0), mask)
    draw = ImageDraw.Draw(out, "RGBA")
    outline = (26, 72, 62, 255)
    hi = (220, 255, 245, 190)
    for poly in (left_spire, right_spire, main_spire):
        draw.polygon(poly, outline=outline)
    draw.line([(32, base_y - h_main + 2), (32, base_y - 3)], fill=hi, width=2)
    # Moss cushion at bottom of cluster
    draw.ellipse(
        [32 - int(20 * scale), base_y - 7, 32 + int(20 * scale), base_y + 3],
        fill=(56, 94, 42, 240),
        outline=(32, 54, 24, 255),
    )
    return out


def build_dust_item(source_tex: Image.Image, outline_color: tuple[int, int, int]) -> Image.Image:
    """Create a 64x64 RGBA shimmering magical dust pile textured from Nano Banana crystal."""
    mask = Image.new("L", (RES, RES), 0)
    mdraw = ImageDraw.Draw(mask)
    mound = [
        (32, 16), (44, 26), (52, 40), (48, 50),
        (32, 54), (16, 50), (12, 40), (20, 26),
    ]
    mdraw.polygon(mound, fill=255)
    # Add scattered dust grains around the mound
    grains = [(10, 32), (54, 34), (24, 14), (42, 16), (16, 54), (48, 54), (32, 11)]
    for gx, gy in grains:
        mdraw.rectangle([gx, gy, gx + 2, gy + 2], fill=255)

    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    out.paste(source_tex, (0, 0), mask)
    draw = ImageDraw.Draw(out, "RGBA")
    draw.polygon(mound, outline=(*outline_color, 230))
    return out


def build_fluix_pearl(fluix_img: Image.Image) -> Image.Image:
    """Create a 64x64 RGBA glowing forest-mana pearl encircled by tiny moss vines."""
    mask = Image.new("L", (RES, RES), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.ellipse([10, 10, 54, 54], fill=255)

    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    out.paste(fluix_img, (0, 0), mask)
    draw = ImageDraw.Draw(out, "RGBA")
    draw.ellipse([10, 10, 54, 54], outline=(48, 22, 76, 255), width=2)
    # Specular forest-mana highlight
    draw.ellipse([18, 17, 29, 27], fill=(245, 225, 255, 190))
    draw.ellipse([21, 19, 25, 23], fill=(255, 255, 255, 230))
    # Delicate mossy vine cradle around bottom arc
    draw.arc([8, 8, 56, 56], start=25, end=155, fill=(68, 118, 48, 240), width=3)
    draw.arc([10, 10, 54, 54], start=35, end=145, fill=(108, 164, 68, 210), width=1)
    return out


def build_monitor_and_terminals(wood_side: Image.Image) -> None:
    """Build wooden mossy terminal bezels and crisp grayscale rune overlays (tintindex compatible)."""
    # Monitor front: carved mossy oak frame from Nano Banana `wood_casing_side` + deep obsidian scrying screen
    mon_front = wood_side.copy()
    draw = ImageDraw.Draw(mon_front, "RGBA")
    # Dark scrying glass interior (matches AE2 terminal inset [2..14] -> [8..56] at 64x64)
    draw.rectangle([8, 8, 55, 55], fill=(16, 22, 20, 255), outline=(34, 48, 38, 255), width=2)
    draw.rectangle([10, 10, 53, 53], fill=(12, 17, 16, 255))
    save_png(mon_front, "part/monitor_front.png")

    # Monitor sides & back
    save_png(wood_side, "part/monitor_sides.png")
    save_png(adjust_brightness(wood_side, 0.85), "part/monitor_back.png")

    # Monitor side status: wooden side with subtle glowing emerald status band
    mon_status = wood_side.copy()
    sdraw = ImageDraw.Draw(mon_status, "RGBA")
    sdraw.rectangle([12, 26, 51, 37], fill=(22, 34, 28, 255), outline=(42, 66, 46, 255))
    sdraw.rectangle([16, 29, 47, 34], fill=(92, 238, 152, 255))
    save_png(mon_status, "part/monitor_sides_status.png")

    # Terminal screen overlays MUST be white/grayscale cutouts with transparent background
    # because AE2 applies cable color via `tintindex` 1 (dark), 2 (medium), 3 (bright).
    def make_terminal_layers(kind: str) -> None:
        dark = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
        med = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
        bright = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))

        dd = ImageDraw.Draw(dark, "RGBA")
        dm = ImageDraw.Draw(med, "RGBA")
        db = ImageDraw.Draw(bright, "RGBA")

        # Subtle rune-frame border inside screen [12..51]
        dd.rectangle([12, 12, 51, 51], fill=(140, 140, 140, 180))
        dd.rectangle([15, 15, 48, 48], fill=(0, 0, 0, 0))

        # Druidic corner rune ticks (medium layer)
        for cx, cy in [(14, 14), (47, 14), (14, 47), (47, 47)]:
            dm.rectangle([cx, cy, cx + 2, cy + 2], fill=(205, 205, 205, 240))

        if kind == "terminal":
            # Storage rune grid (3 rows of glowing inventory rune bars)
            for ry in (19, 29, 39):
                dm.rectangle([17, ry, 46, ry + 5], fill=(180, 180, 180, 210))
                for rx in (19, 27, 35, 43):
                    db.rectangle([rx, ry + 1, rx + 3, ry + 3], fill=(255, 255, 255, 255))
        elif kind == "crafting_terminal":
            # Top 2 rows storage + bottom 3x3 glowing crafting rune altar
            dm.rectangle([17, 17, 46, 23], fill=(180, 180, 180, 210))
            db.rectangle([19, 19, 44, 21], fill=(255, 255, 255, 245))
            # 3x3 crafting grid on left + arrow + output rune on right
            for gy in range(3):
                for gx in range(3):
                    x0 = 17 + gx * 6
                    y0 = 28 + gy * 6
                    dm.rectangle([x0, y0, x0 + 4, y0 + 4], fill=(195, 195, 195, 230))
                    db.rectangle([x0 + 1, y0 + 1, x0 + 3, y0 + 3], fill=(255, 255, 255, 255))
            # Arrow + result crystal
            db.line([(36, 36), (40, 36)], fill=(255, 255, 255, 255), width=2)
            dm.rectangle([42, 33, 47, 39], fill=(210, 210, 210, 240))
            db.rectangle([43, 34, 46, 38], fill=(255, 255, 255, 255))
        elif kind == "pattern_encoding_terminal":
            # Enchanted rune-scroll encoding glyph
            dm.rectangle([18, 18, 45, 45], outline=(200, 200, 200, 235), width=2)
            # Diamond arcane pattern glyph in center
            db.polygon([(32, 21), (42, 32), (32, 43), (22, 32)], outline=(255, 255, 255, 255))
            db.rectangle([30, 30, 34, 34], fill=(255, 255, 255, 255))
            for px in (22, 41):
                db.rectangle([px, 22, px + 2, 24], fill=(245, 245, 245, 240))
                db.rectangle([px, 40, px + 2, 42], fill=(245, 245, 245, 240))

        save_png(dark, f"part/{kind}_dark.png")
        save_png(med, f"part/{kind}_medium.png")
        save_png(bright, f"part/{kind}_bright.png")

    for k in ("terminal", "crafting_terminal", "pattern_encoding_terminal"):
        make_terminal_layers(k)


def build_cables(wood_side: Image.Image) -> None:
    """
    Build all 5 AE2 cable tiers (glass, covered, smart, dense_covered, dense_smart)
    across all 17 colors using our Nano Banana dark oak & moss palette + braided vine mana cores.
    """
    # Extract bark strip from Nano Banana `wood_casing_side` for authentic wood texture
    bark_tile = wood_side.crop((12, 12, 52, 52)).resize((RES, RES), Image.Resampling.NEAREST)

    for cable_type in ("glass", "covered", "smart", "dense_covered", "dense_smart"):
        is_glass = cable_type == "glass"
        is_smart = "smart" in cable_type
        is_dense = "dense" in cable_type

        for color_name, (cr, cg, cb) in CABLE_COLORS.items():
            img = bark_tile.copy()
            px = img.load()

            # Darken bark slightly so the glowing mana vines pop
            bark_mult = 0.72 if is_dense else 0.84
            for y in range(RES):
                for x in range(RES):
                    r, g, b, _ = px[x, y]
                    # Weave subtle diagonal mossy vine & glowing mana veins across the 64x64 tile
                    diag1 = (x + y) % 16
                    diag2 = (x - y) % 16

                    if is_glass:
                        # Glass cable: translucent crystal mana conduit wrapped in thin mossy roots
                        if diag1 in (0, 1, 2):
                            # Mossy creeping vine band
                            px[x, y] = (54, 96, 40, 255)
                        elif diag1 == 3:
                            px[x, y] = (38, 64, 30, 255)
                        else:
                            # Glowing crystal core
                            shimmer = 0.82 + 0.18 * math.sin((x * 0.35) + (y * 0.25))
                            px[x, y] = (
                                min(255, int(cr * shimmer)),
                                min(255, int(cg * shimmer)),
                                min(255, int(cb * shimmer)),
                                255,
                            )
                    else:
                        # Covered / Smart / Dense: rich dark oak bark wrapped in colored mana vines & moss
                        if (is_smart and diag1 in (6, 7, 8)) or (not is_smart and diag1 in (7, 8)):
                            # Colored glowing crystal-mana vein
                            boost = 1.08 if diag1 == 7 else 0.85
                            px[x, y] = (
                                min(255, int(cr * boost)),
                                min(255, int(cg * boost)),
                                min(255, int(cb * boost)),
                                255,
                            )
                        elif is_dense and diag2 in (7, 8):
                            # Dense cables get braided dual-helix colored mana vines
                            px[x, y] = (
                                min(255, int(cr * 0.92)),
                                min(255, int(cg * 0.92)),
                                min(255, int(cb * 0.92)),
                                255,
                            )
                        elif diag2 in (0, 1) and ((x // 4 + y // 4) % 2 == 0):
                            # Forest moss tufts
                            px[x, y] = (64, 108, 46, 255)
                        else:
                            # Bark tinted subtly toward the cable color for easy visual distinction
                            tr = int(r * bark_mult * 0.78 + cr * 0.22)
                            tg = int(g * bark_mult * 0.78 + cg * 0.22)
                            tb = int(b * bark_mult * 0.78 + cb * 0.22)
                            px[x, y] = (min(255, tr), min(255, tg), min(255, tb), 255)

            save_png(img, f"part/cable/{cable_type}/{color_name}.png")


def build_pack_metadata() -> None:
    """Write Minecraft 26.x pack.mcmeta and 256x256 pack.png."""
    pack_icon = load_source("pack_icon.jpg", size=256)
    pack_icon.save(ROOT / "pack.png", format="PNG", optimize=True)

    # Minecraft 26.1 – 26.4+ uses min_format & max_format (84..120 covers 26.1 through 26.4.x+).
    # Note: supported_formats must NOT be present when min_format >= 65.
    pack_mcmeta = {
        "pack": {
            "description": "§2Sylvan AE2 §7- §aWaldmagie §8(64x64)\n§7Uralter Mooswald für Applied Energistics 2",
            "min_format": 84,
            "max_format": 120,
            "pack_format": 104,
        }
    }
    (ROOT / "pack.mcmeta").write_text(
        json.dumps(pack_mcmeta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def build_showcase_sheet() -> None:
    """Create a labeled contact sheet of the 64x64 textures (upscaled 2x nearest-neighbor) for inspection."""
    items = [
        ("ME Controller", "block/controller_powered.png", False),
        ("Controller Pillar", "block/controller_column_powered.png", False),
        ("ME Drive", "block/drive/drive_front.png", False),
        ("Wood Casing Side", "block/generics/side.png", False),
        ("Wood Casing Top", "block/generics/top.png", False),
        ("Energy Acceptor", "block/energy_acceptor.png", False),
        ("Inscriber", "block/inscriber.png", False),
        ("Charger", "block/charger.png", False),
        ("Sky Stone", "block/sky_stone_block.png", False),
        ("Sky Stone Brick", "block/sky_stone_brick.png", False),
        ("Certus Block", "block/quartz_block.png", False),
        ("Fluix Block", "block/fluix_block.png", True),
        ("Certus Crystal", "item/certus_quartz_crystal.png", False),
        ("Fluix Crystal", "item/fluix_crystal.png", True),
        ("Terminal Frame", "part/monitor_front.png", False),
        ("Fluix Vine Cable", "part/cable/covered/transparent.png", False),
    ]
    cols = 4
    rows = 4
    tile = 128
    pad = 24
    label_h = 26
    sheet_w = cols * (tile + pad) + pad
    sheet_h = rows * (tile + pad + label_h) + pad + 40

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (20, 26, 22, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 14), "Sylvan AE2 (Waldmagie) - 64x64 Core Textures Showcase", fill=(180, 240, 185, 255))

    for idx, (label, rel_path, is_strip) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (tile + pad)
        y = 44 + pad + r * (tile + pad + label_h)

        # Checkerboard backing for transparent items
        draw.rectangle([x - 2, y - 2, x + tile + 1, y + tile + 1], fill=(38, 48, 42, 255), outline=(74, 102, 72, 255))
        im = Image.open(TEX_DIR / rel_path).convert("RGBA")
        if is_strip:
            im = im.crop((0, 0, RES, RES))
        up = im.resize((tile, tile), Image.Resampling.NEAREST)
        sheet.paste(up, (x, y), up)
        draw.text((x, y + tile + 6), label, fill=(220, 232, 218, 255))

    sheet.save(ROOT / "preview_showcase.png", format="PNG", optimize=True)


def build_zip() -> Path:
    """Package pack.mcmeta, pack.png, and assets/ into a ready-to-install Minecraft .zip."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = DIST_DIR / "Sylvan-AE2-Waldmagie-64x-MC26.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(ROOT / "pack.mcmeta", "pack.mcmeta")
        zf.write(ROOT / "pack.png", "pack.png")
        for file_path in sorted((ROOT / "assets").rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(ROOT))
    return zip_path


def main() -> None:
    print("Loading Nano Banana source textures...")
    wood_side = load_source("wood_casing_side.jpg")
    wood_top = load_source("wood_casing_top.jpg")
    ctrl_base = load_source("controller_base.jpg")
    ctrl_col = load_source("controller_column.jpg")
    drive_front = load_source("drive_front.jpg")
    energy_acc = load_source("energy_acceptor.jpg")
    inscriber = load_source("inscriber.jpg")
    charger = load_source("charger.jpg")
    sky_stone = load_source("sky_stone_block.jpg")
    sky_brick = load_source("sky_stone_brick.jpg")
    quartz_blk = load_source("quartz_block.jpg")
    fluix_blk = load_source("fluix_block.jpg")

    # 1. Generic machine casings (shared by ME Drive & other machines)
    save_png(wood_side, "block/generics/side.png")
    save_png(wood_top, "block/generics/top.png")
    save_png(adjust_brightness(wood_top, 0.80), "block/generics/bottom.png")
    save_png(wood_side, "block/generics/front.png")
    save_png(adjust_brightness(wood_side, 0.86), "block/generics/back.png")

    # 2. ME Controller (base + column + animated lights + inside)
    build_controller_set(ctrl_base, "controller")
    build_controller_set(ctrl_col, "controller_column")
    save_png(adjust_brightness(ctrl_base, 0.65), "block/controller_inside_a.png")
    save_png(ctrl_base, "block/controller_inside_a_powered.png")
    save_png(adjust_brightness(ctrl_col, 0.65), "block/controller_inside_b.png")
    save_png(ctrl_col, "block/controller_inside_b_powered.png")

    # 3. ME Drive
    save_png(drive_front, "block/drive/drive_front.png")
    save_png(adjust_brightness(wood_side, 0.58), "block/drive/drive_inside.png")
    save_png(adjust_brightness(wood_top, 0.58), "block/drive/drive_inside_top.png")
    save_png(adjust_brightness(wood_top, 0.50), "block/drive/drive_inside_bottom.png")
    # Drive cells texture (wooden cell fronts with glowing emerald-aqua crystal indicators)
    cells_img = adjust_brightness(wood_side, 0.82)
    cdraw = ImageDraw.Draw(cells_img, "RGBA")
    cdraw.rectangle([8, 22, 55, 41], fill=(42, 32, 24, 255), outline=(66, 98, 48, 255), width=2)
    cdraw.rectangle([16, 27, 47, 36], fill=(96, 232, 186, 255))
    save_png(cells_img, "block/drive/drive_cells.png")

    # 4. Core Machines: Energy Acceptor, Inscriber, Charger
    save_png(energy_acc, "block/energy_acceptor.png")
    save_png(inscriber, "block/inscriber.png")
    save_png(adjust_brightness(inscriber, 0.62), "block/inscriber_inside.png")
    save_png(charger, "block/charger.png")

    # 5. Sky Stone
    save_png(sky_stone, "block/sky_stone_block.png")
    save_png(sky_brick, "block/sky_stone_brick.png")
    # Small Sky Stone Bricks (2x2 tiled crisp miniature)
    small_tile = sky_brick.resize((RES // 2, RES // 2), Image.Resampling.BOX)
    small_brick = Image.new("RGBA", (RES, RES))
    for ty in (0, RES // 2):
        for tx in (0, RES // 2):
            small_brick.paste(small_tile, (tx, ty))
    save_png(small_brick, "block/sky_stone_small_brick.png")

    # 6. Certus Quartz & Fluix Blocks + Buds/Clusters
    build_connected_block_variants(quartz_blk, "quartz_block", animated=False)
    save_png(build_quartz_bricks(quartz_blk), "block/quartz_bricks.png")
    build_connected_block_variants(fluix_blk, "fluix_block", animated=True)
    save_png(build_crystal_bud(quartz_blk, 0.42), "block/small_quartz_bud.png")
    save_png(build_crystal_bud(quartz_blk, 0.64), "block/medium_quartz_bud.png")
    save_png(build_crystal_bud(quartz_blk, 0.84), "block/large_quartz_bud.png")
    save_png(build_crystal_bud(quartz_blk, 1.00), "block/quartz_cluster.png")

    # 7. Crystal Items (Certus Quartz & Fluix)
    certus_item = build_crystal_shard(quartz_blk, (24, 72, 62), (225, 255, 248), moss_base=True)
    save_png(certus_item, "item/certus_quartz_crystal.png")

    # Charged Certus Quartz: 4-frame shimmering animation
    charged_strip = Image.new("RGBA", (RES, RES * 4), (0, 0, 0, 0))
    sparkle_coords = [
        [(20, 14), (46, 28), (30, 44)],
        [(44, 16), (18, 34), (36, 22)],
        [(28, 12), (48, 40), (22, 46)],
        [(34, 24), (16, 20), (42, 48)],
    ]
    for f_idx in range(4):
        frame = ImageEnhance.Brightness(certus_item.convert("RGB")).enhance(1.08 + 0.08 * (f_idx % 2)).convert("RGBA")
        frame.putalpha(certus_item.getchannel("A"))
        fdraw = ImageDraw.Draw(frame, "RGBA")
        for sx, sy in sparkle_coords[f_idx]:
            fdraw.line([(sx - 3, sy), (sx + 3, sy)], fill=(210, 255, 245, 255), width=1)
            fdraw.line([(sx, sy - 3), (sx, sy + 3)], fill=(210, 255, 245, 255), width=1)
            fdraw.point((sx, sy), fill=(255, 255, 255, 255))
        charged_strip.paste(frame, (0, f_idx * RES))
    save_png(charged_strip, "item/certus_quartz_crystal_charged.png")
    save_mcmeta(
        "item/certus_quartz_crystal_charged.png",
        {"animation": {"interpolate": True, "frametime": 6}},
    )

    save_png(build_dust_item(quartz_blk, (32, 78, 66)), "item/certus_quartz_dust.png")

    # Fluix Crystal, Dust & Pearl (2-frame animated glow matching AE2)
    fluix_mcmeta = {
        "animation": {
            "interpolate": True,
            "frames": [{"index": 0, "time": 32}, {"index": 1, "time": 4}],
        }
    }
    for rel_item, base_it in [
        ("item/fluix_crystal.png", build_crystal_shard(fluix_blk, (54, 24, 82), (255, 226, 155), moss_base=True)),
        ("item/fluix_dust.png", build_dust_item(fluix_blk, (58, 28, 86))),
        ("item/fluix_pearl.png", build_fluix_pearl(fluix_blk)),
    ]:
        f1 = ImageEnhance.Brightness(base_it.convert("RGB")).enhance(1.18).convert("RGBA")
        f1.putalpha(base_it.getchannel("A"))
        strip = Image.new("RGBA", (RES, RES * 2), (0, 0, 0, 0))
        strip.paste(base_it, (0, 0))
        strip.paste(f1, (0, RES))
        save_png(strip, rel_item)
        save_mcmeta(rel_item, fluix_mcmeta)

    # 8. Terminals & Monitor frames
    build_monitor_and_terminals(wood_side)

    # 9. All 85 ME Cable textures (5 tiers x 17 colors)
    build_cables(wood_side)

    # 10. Pack metadata, icon, showcase & release ZIP
    build_pack_metadata()
    build_showcase_sheet()
    zip_path = build_zip()

    png_count = len(list(TEX_DIR.rglob("*.png")))
    mcmeta_count = len(list(TEX_DIR.rglob("*.mcmeta")))
    print(f"Done! Built {png_count} PNG textures and {mcmeta_count} .mcmeta animation files.")
    print(f"Release archive created at: {zip_path}")


if __name__ == "__main__":
    main()
