#!/usr/bin/env python3
"""
Sylvan AE2 (Uralter Mooswald) — 64x64 Complete Block Texture Generator.

Generates all remaining AE2 `assets/ae2/textures/block/` PNGs (163) and `.mcmeta` (17)
files that are not already present from `scripts/build_pack.py`.

Uses the Nano Banana source textures in `sources/` blended with the official AE2
reference silhouettes, alpha masks, UV layouts, connected-texture bitmasks, and
animation strips from `/tmp/ae2_ref_blocks/src/main/resources/assets/ae2/textures/block`.
"""

from __future__ import annotations

import colorsys
import hashlib
import json
import math
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "sources"
OUT_DIR = ROOT / "assets" / "ae2" / "textures" / "block"
REF_DIR = Path("/tmp/ae2_ref_blocks/src/main/resources/assets/ae2/textures/block")

RES = 64

# Sylvan AE2 — Uralter Mooswald core palette
OAK_DARK = (43, 33, 24)       # #2B2118
OAK_MID = (62, 47, 35)        # #3E2F23
OAK_LIGHT = (84, 64, 48)      # #544030
MOSS_DARK = (58, 95, 42)      # #3A5F2A
MOSS_MID = (91, 138, 60)      # #5B8A3C
MOSS_BRIGHT = (123, 176, 78)  # #7BB04E
BASALT_DARK = (29, 35, 33)    # #1D2321
BASALT_MID = (44, 53, 50)     # #2C3532
CERTUS_BRIGHT = (126, 245, 212)  # #7EF5D4
CERTUS_MID = (66, 201, 168)      # #42C9A8
FLUIX_AMETHYST = (155, 89, 232)  # #9B59E8
AMBER_GOLD = (232, 168, 73)      # #E8A849


def clamp(v: float, lo: int = 0, hi: int = 255) -> int:
    return max(lo, min(hi, int(round(v))))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        clamp(lerp(c1[0], c2[0], t)),
        clamp(lerp(c1[1], c2[1], t)),
        clamp(lerp(c1[2], c2[2], t)),
    )


def hash_noise(x: int, y: int, seed: int) -> float:
    """Deterministic [0, 1) hash noise for organic moss/wood grain accents."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFF) / 65536.0


def seed_for(name: str) -> int:
    return int(hashlib.md5(name.encode("utf-8")).hexdigest()[:8], 16)


def load_source(name: str, size: int = RES) -> Image.Image:
    """Load a Nano Banana source texture and downscale crisply to `size x size` RGBA."""
    path = SRC_DIR / name
    img = Image.open(path).convert("RGBA")
    resized = img.resize((size, size), Image.Resampling.BOX)
    rgb = resized.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.12)
    out = rgb.convert("RGBA")
    out.putalpha(resized.getchannel("A"))
    return out


def adjust_brightness(img: Image.Image, factor: float) -> Image.Image:
    rgb = ImageEnhance.Brightness(img.convert("RGB")).enhance(factor)
    out = rgb.convert("RGBA")
    out.putalpha(img.getchannel("A"))
    return out


def load_all_materials() -> dict[str, Image.Image]:
    """Load and prepare all Nano Banana base materials at 64x64."""
    mats = {
        "wood_side": load_source("wood_casing_side.jpg"),
        "wood_top": load_source("wood_casing_top.jpg"),
        "ctrl_base": load_source("controller_base.jpg"),
        "ctrl_col": load_source("controller_column.jpg"),
        "drive_front": load_source("drive_front.jpg"),
        "energy_acc": load_source("energy_acceptor.jpg"),
        "inscriber": load_source("inscriber.jpg"),
        "charger": load_source("charger.jpg"),
        "sky_stone": load_source("sky_stone_block.jpg"),
        "sky_brick": load_source("sky_stone_brick.jpg"),
        "quartz": load_source("quartz_block.jpg"),
        "fluix": load_source("fluix_block.jpg"),
    }
    # Precompute smooth polished variants
    mats["smooth_quartz"] = mats["quartz"].filter(ImageFilter.SMOOTH_MORE)
    mats["smooth_sky"] = mats["sky_stone"].filter(ImageFilter.SMOOTH_MORE)
    mats["dark_basalt"] = adjust_brightness(mats["sky_stone"], 0.62)
    mats["dark_wood"] = adjust_brightness(mats["wood_side"], 0.72)
    return mats


def remap_glow_color(
    r: int,
    g: int,
    b: int,
    quartz_px: tuple[int, int, int, int],
    fluix_px: tuple[int, int, int, int],
    accent_bias: str = "auto",
) -> tuple[int, int, int]:
    """Map an AE2 saturated/glowing pixel into the Sylvan forest-magic crystal spectrum."""
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    # Boost vibrancy slightly for magical readability
    val = min(1.0, v * 1.12)

    if accent_bias == "certus":
        base = lerp_rgb(CERTUS_MID, CERTUS_BRIGHT, min(1.0, val * 1.1))
        return lerp_rgb(base, quartz_px[:3], 0.35)
    if accent_bias == "fluix":
        base = lerp_rgb((104, 48, 178), FLUIX_AMETHYST, min(1.0, val * 1.15))
        return lerp_rgb(base, fluix_px[:3], 0.42)
    if accent_bias == "amber":
        base = lerp_rgb((176, 98, 28), AMBER_GOLD, min(1.0, val * 1.15))
        return (
            clamp(base[0] * (0.65 + 0.45 * val)),
            clamp(base[1] * (0.65 + 0.45 * val)),
            clamp(base[2] * (0.65 + 0.45 * val)),
        )
    if accent_bias == "moss":
        return lerp_rgb(MOSS_DARK, MOSS_BRIGHT, min(1.0, val * 1.15))

    # Automatic hue mapping preserving AE2 functional color semantics in Sylvan tones
    if 0.44 <= h <= 0.68:
        # AE2 cyan/blue -> Certus emerald-aqua
        base = lerp_rgb(CERTUS_MID, CERTUS_BRIGHT, min(1.0, val * 1.1))
        out = lerp_rgb(base, quartz_px[:3], 0.32)
    elif 0.68 < h <= 0.91:
        # AE2 purple/magenta -> Fluix amethyst
        base = lerp_rgb((112, 54, 188), FLUIX_AMETHYST, min(1.0, val * 1.15))
        out = lerp_rgb(base, fluix_px[:3], 0.38)
    elif 0.17 <= h < 0.44:
        # AE2 green -> Sylvan luminous moss-emerald
        out = lerp_rgb(MOSS_MID, (132, 238, 118), min(1.0, val * 1.1))
    elif 0.06 <= h < 0.17:
        # AE2 orange/yellow -> Warm forest amber-gold
        out = lerp_rgb((186, 112, 34), AMBER_GOLD, min(1.0, val * 1.15))
    else:
        # AE2 red -> Warm crimson-amber
        out = lerp_rgb((168, 42, 36), (235, 92, 68), min(1.0, val * 1.12))

    # Scale softly by original value so dark glows stay recessed and bright cores pop
    scale = 0.38 + 0.72 * val
    return (clamp(out[0] * scale), clamp(out[1] * scale), clamp(out[2] * scale))


def retexture_frame(
    ref_frame: Image.Image,
    primary_mat: Image.Image,
    recess_mat: Image.Image,
    mats: dict[str, Image.Image],
    seed_name: str,
    *,
    moss_strength: float = 0.16,
    bevel_strength: float = 0.22,
    sat_threshold: float = 0.24,
    accent_bias: str = "auto",
    luminance_mix: float = 0.78,
    brightness_mult: float = 1.0,
) -> Image.Image:
    """
    Transform a single reference block frame (16x16, 32x32, or 64x64) into a 64x64
    Sylvan AE2 texture by transferring Nano Banana materials onto the AE2 structural
    silhouette, bevels, recesses, and glowing accents.
    """
    ref_rgba = ref_frame.convert("RGBA")
    rw, rh = ref_rgba.size
    if rw != RES or rh != RES:
        alpha_up = ref_rgba.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
        ref_near = ref_rgba.resize((RES, RES), Image.Resampling.NEAREST)
        ref_smooth = ref_rgba.resize((RES, RES), Image.Resampling.BICUBIC)
    else:
        alpha_up = ref_rgba.getchannel("A")
        ref_near = ref_rgba
        ref_smooth = ref_rgba

    px_near = ref_near.load()
    px_smooth = ref_smooth.load()
    px_alpha = alpha_up.load()
    px_prim = primary_mat.load()
    px_rec = recess_mat.load()
    px_q = mats["quartz"].load()
    px_f = mats["fluix"].load()

    # Precompute luminance grid for crisp bevel / carved-edge relief
    lum_grid = [[0.0] * RES for _ in range(RES)]
    for y in range(RES):
        for x in range(RES):
            r0, g0, b0, _ = px_near[x, y]
            r1, g1, b1, _ = px_smooth[x, y]
            rn = r0 * 0.45 + r1 * 0.55
            gn = g0 * 0.45 + g1 * 0.55
            bn = b0 * 0.45 + b1 * 0.55
            lum_grid[y][x] = (0.299 * rn + 0.587 * gn + 0.114 * bn) / 255.0

    seed = seed_for(seed_name)
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    px_out = out.load()

    for y in range(RES):
        for x in range(RES):
            a = px_alpha[x, y]
            if a == 0:
                continue

            r0, g0, b0, _ = px_near[x, y]
            h, s, v = colorsys.rgb_to_hsv(r0 / 255.0, g0 / 255.0, b0 / 255.0)
            lum = lum_grid[y][x]

            # Directional bevel from neighbor luminance differences (top-left lit)
            l_left = lum_grid[y][max(0, x - 1)]
            l_up = lum_grid[max(0, y - 1)][x]
            l_right = lum_grid[y][min(RES - 1, x + 1)]
            l_down = lum_grid[min(RES - 1, y + 1)][x]
            bevel = ((lum - l_left) + (lum - l_up) - (lum - l_right) - (lum - l_down)) * bevel_strength

            # Detect saturated / glowing AE2 accent pixels
            if s >= sat_threshold and v >= 0.24:
                cr, cg, cb = remap_glow_color(r0, g0, b0, px_q[x, y], px_f[x, y], accent_bias=accent_bias)
                # Preserve slight structural bevel on crystal/rune inlays
                b_boost = 1.0 + bevel * 0.5
                px_out[x, y] = (
                    clamp(cr * b_boost * brightness_mult),
                    clamp(cg * b_boost * brightness_mult),
                    clamp(cb * b_boost * brightness_mult),
                    a,
                )
                continue

            # Structural pixel: blend primary material (wood/quartz/stone) and recessed basalt
            pr, pg, pb, _ = px_prim[x, y]
            rr, rg, rb, _ = px_rec[x, y]

            # Darker structural recesses lean toward mossy dark basalt / deep carved wood
            if lum < 0.34:
                rec_t = min(1.0, (0.34 - lum) / 0.24)
                mr = lerp(pr, rr, rec_t * 0.82)
                mg = lerp(pg, rg, rec_t * 0.82)
                mb = lerp(pb, rb, rec_t * 0.82)
            else:
                mr, mg, mb = float(pr), float(pg), float(pb)

            # Modulate material by AE2 structural shading so every panel, slot, and groove stays readable
            shade = lerp(1.0, 0.36 + 0.96 * lum, luminance_mix) + bevel
            shade *= brightness_mult

            tr = mr * shade
            tg = mg * shade
            tb = mb * shade

            # Organic forest moss creeping along upper seams & weathered crevices
            if moss_strength > 0.0:
                edge_mag = abs(lum - l_up) + abs(lum - l_left)
                n1 = hash_noise(x // 2, y // 2, seed)
                n2 = hash_noise(x, y, seed ^ 0x5A5A)
                top_bias = max(0.0, 1.0 - (y / 22.0)) * 0.35
                seam_bias = min(0.6, edge_mag * 1.8)
                moss_prob = moss_strength * (0.45 + top_bias + seam_bias)
                if n1 < moss_prob and lum > 0.12:
                    moss_col = lerp_rgb(MOSS_DARK, MOSS_BRIGHT, n2)
                    mt = min(0.72, 0.30 + n2 * 0.42)
                    tr = lerp(tr, moss_col[0] * (0.65 + 0.45 * lum), mt)
                    tg = lerp(tg, moss_col[1] * (0.65 + 0.45 * lum), mt)
                    tb = lerp(tb, moss_col[2] * (0.65 + 0.45 * lum), mt)

            px_out[x, y] = (clamp(tr), clamp(tg), clamp(tb), a)

    return out


def retexture_strip(
    ref_img: Image.Image,
    primary_mat: Image.Image,
    recess_mat: Image.Image,
    mats: dict[str, Image.Image],
    seed_name: str,
    **kwargs,
) -> Image.Image:
    """Retexture a single-frame or multi-frame vertical strip, preserving exact frame count."""
    w, h = ref_img.size
    n_frames = max(1, h // w)
    out = Image.new("RGBA", (RES, RES * n_frames), (0, 0, 0, 0))
    for i in range(n_frames):
        frame = ref_img.crop((0, i * w, w, (i + 1) * w))
        rendered = retexture_frame(frame, primary_mat, recess_mat, mats, seed_name, **kwargs)
        out.paste(rendered, (0, i * RES))
    return out


def build_grayscale_tint_overlay(ref_img: Image.Image, seed_name: str, soft_glow: bool = False) -> Image.Image:
    """
    Upscale tintindex-compatible grayscale overlays (ME Chest lights, Crafting Monitor lights,
    Paint splatters) to 64x64 while keeping strict grayscale RGB and exact alpha cutouts.
    """
    ref_rgba = ref_img.convert("RGBA")
    rw, rh = ref_rgba.size
    n_frames = max(1, rh // rw)
    out = Image.new("RGBA", (RES, RES * n_frames), (0, 0, 0, 0))
    seed = seed_for(seed_name)

    for f in range(n_frames):
        frame = ref_rgba.crop((0, f * rw, rw, (f + 1) * rw))
        alpha_up = frame.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
        gray_up = frame.convert("L").resize((RES, RES), Image.Resampling.BICUBIC if soft_glow else Image.Resampling.NEAREST)
        px_a = alpha_up.load()
        px_g = gray_up.load()
        f_out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
        px_o = f_out.load()
        for y in range(RES):
            for x in range(RES):
                a = px_a[x, y]
                if a == 0:
                    continue
                g = px_g[x, y]
                # Subtle organic grain so 64x64 tint overlays don't look flat
                jitter = int((hash_noise(x, y, seed + f) - 0.5) * 16)
                gv = clamp(g + jitter, 24, 255)
                px_o[x, y] = (gv, gv, gv, a)
        out.paste(f_out, (0, f * RES))
    return out


def build_emissive_light_strip(
    ref_img: Image.Image,
    mats: dict[str, Image.Image],
    seed_name: str,
    accent_bias: str = "auto",
    cycle_magic: bool = False,
) -> Image.Image:
    """
    Build crisp 64x(64*N) emissive light overlays (crafting lights, molecular assembler lights,
    quantum ring lights, mysterious cube runes) preserving exact alpha masks and frame counts.
    """
    ref_rgba = ref_img.convert("RGBA")
    rw, rh = ref_rgba.size
    n_frames = max(1, rh // rw)
    out = Image.new("RGBA", (RES, RES * n_frames), (0, 0, 0, 0))
    px_q = mats["quartz"].load()
    px_f = mats["fluix"].load()

    # Smooth forest-magic hue cycle for multi-frame arcane animations
    magic_palette = [CERTUS_BRIGHT, CERTUS_MID, FLUIX_AMETHYST, AMBER_GOLD]

    for f in range(n_frames):
        frame = ref_rgba.crop((0, f * rw, rw, (f + 1) * rw))
        alpha_up = frame.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
        rgb_up = frame.resize((RES, RES), Image.Resampling.NEAREST)
        px_a = alpha_up.load()
        px_r = rgb_up.load()
        f_out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
        px_o = f_out.load()

        # Optional per-frame hue shift across the forest-magic palette
        if cycle_magic and n_frames > 1:
            t = (f / n_frames) * len(magic_palette)
            idx0 = int(t) % len(magic_palette)
            idx1 = (idx0 + 1) % len(magic_palette)
            cycle_col = lerp_rgb(magic_palette[idx0], magic_palette[idx1], t - int(t))
        else:
            cycle_col = None

        for y in range(RES):
            for x in range(RES):
                a = px_a[x, y]
                if a == 0:
                    continue
                r, g, b, _ = px_r[x, y]
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if cycle_col is not None:
                    # Blend cycle color with brightness of reference pixel
                    cr = clamp(cycle_col[0] * (0.45 + 0.65 * v))
                    cg = clamp(cycle_col[1] * (0.45 + 0.65 * v))
                    cb = clamp(cycle_col[2] * (0.45 + 0.65 * v))
                elif s < 0.15:
                    # Neutral white/gray light -> Certus-aqua crystal shimmer
                    base = CERTUS_BRIGHT if accent_bias in ("auto", "certus") else (
                        FLUIX_AMETHYST if accent_bias == "fluix" else AMBER_GOLD
                    )
                    cr = clamp(base[0] * (0.45 + 0.65 * v))
                    cg = clamp(base[1] * (0.45 + 0.65 * v))
                    cb = clamp(base[2] * (0.45 + 0.65 * v))
                else:
                    cr, cg, cb = remap_glow_color(r, g, b, px_q[x, y], px_f[x, y], accent_bias=accent_bias)
                px_o[x, y] = (cr, cg, cb, a)

        out.paste(f_out, (0, f * RES))
    return out


def build_cell_state_led(ref_img: Image.Image) -> Image.Image:
    """Build crisp 64x64 glowing crystal status LED for ME Chest cell states."""
    ref_rgba = ref_img.convert("RGBA")
    alpha_up = ref_rgba.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
    rgb_up = ref_rgba.resize((RES, RES), Image.Resampling.NEAREST)
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    px_a = alpha_up.load()
    px_r = rgb_up.load()
    px_o = out.load()

    # Find bounding box of active LED pixel(s)
    xs, ys = [], []
    col = (126, 245, 212)
    for y in range(RES):
        for x in range(RES):
            if px_a[x, y] > 0:
                xs.append(x)
                ys.append(y)
                col = px_r[x, y][:3]
    if not xs:
        return out

    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    for y in range(min(ys), max(ys) + 1):
        for x in range(min(xs), max(xs) + 1):
            dist = math.hypot(x - cx, y - cy)
            # Bright specular center, rich rim
            if dist < 1.1:
                c = lerp_rgb(col, (255, 255, 255), 0.45)
            else:
                c = (clamp(col[0] * 0.78), clamp(col[1] * 0.78), clamp(col[2] * 0.78))
            px_o[x, y] = (*c, 255)
    return out


def build_connected_block(
    base_img: Image.Image,
    border_top: bool,
    border_bottom: bool,
    border_left: bool,
    border_right: bool,
    carve_inner: bool = False,
) -> Image.Image:
    """Create a crisp 64x64 connected-texture block face matching build_pack.py conventions."""
    w, h = base_img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    dark_edge = (20, 26, 22, 105)
    light_edge = (230, 255, 240, 62)
    b = 2
    if border_top:
        draw.rectangle([0, 0, w - 1, b - 1], fill=light_edge)
    if border_bottom:
        draw.rectangle([0, h - b, w - 1, h - 1], fill=dark_edge)
    if border_left:
        draw.rectangle([0, 0, b - 1, h - 1], fill=light_edge)
    if border_right:
        draw.rectangle([w - b, 0, w - 1, h - 1], fill=dark_edge)
    if carve_inner:
        # Subtle carved architectural seam line for cut quartz
        draw.rectangle([4, 4, w - 5, h - 5], outline=(36, 68, 56, 70), width=1)
    return Image.alpha_composite(base_img, overlay)


def build_budding_quartz(ref_img: Image.Image, mats: dict[str, Image.Image], stage: str) -> Image.Image:
    """
    Build Budding Certus Quartz (flawless, flawed, chipped, damaged) from Nano Banana
    `quartz_block.jpg` with dark mossy basalt cracks and glowing crystal fissures
    matching the exact AE2 budding stage crack layout.
    """
    ref_near = ref_img.convert("RGBA").resize((RES, RES), Image.Resampling.NEAREST)
    ref_smooth = ref_img.convert("RGBA").resize((RES, RES), Image.Resampling.BICUBIC)
    out = mats["quartz"].copy()
    px_out = out.load()
    px_ref_n = ref_near.load()
    px_ref_s = ref_smooth.load()
    px_stone = mats["sky_stone"].load()

    stage_crack_depth = {
        "flawless": 0.45,
        "flawed": 0.65,
        "chipped": 0.80,
        "damaged": 0.95,
    }[stage]
    seed = seed_for(f"budding_{stage}")

    for y in range(RES):
        for x in range(RES):
            r, g, b, _ = px_ref_n[x, y]
            rs, gs, bs, _ = px_ref_s[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            lums = (0.299 * rs + 0.587 * gs + 0.114 * bs) / 255.0
            qr, qg, qb, _ = px_out[x, y]
            sr, sg, sb, _ = px_stone[x, y]

            # AE2 budding quartz has bright X/cross crystal veins (high lum) and dark cracks (low lum)
            if lum < 0.46:
                # Dark fracture -> mossy dark basalt fissure
                t = min(1.0, (0.46 - lum) / 0.28) * stage_crack_depth
                n = hash_noise(x, y, seed)
                if n < 0.30 and t > 0.35:
                    col = lerp_rgb(MOSS_DARK, MOSS_MID, n * 3.0)
                else:
                    col = (clamp(sr * 0.72), clamp(sg * 0.75), clamp(sb * 0.72))
                px_out[x, y] = (*lerp_rgb((qr, qg, qb), col, min(0.92, t)), 255)
            elif lum > 0.82:
                # Bright crystal bud vein -> glowing Certus emerald-aqua
                glow_t = min(1.0, (lum - 0.82) / 0.18) * 0.65
                px_out[x, y] = (*lerp_rgb((qr, qg, qb), CERTUS_BRIGHT, glow_t), 255)
            else:
                # Subtle structural shading
                shade = 0.85 + 0.25 * lums
                px_out[x, y] = (clamp(qr * shade), clamp(qg * shade), clamp(qb * shade), 255)

    return out


def build_quartz_glass_pane(ref_img: Image.Image, seed_name: str) -> Image.Image:
    """Build ultra-clean 64x64 transparent Quartz Glass sheen variants (a/b/c/d)."""
    ref_rgba = ref_img.convert("RGBA")
    alpha_up = ref_rgba.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    px_a = alpha_up.load()
    px_o = out.load()
    seed = seed_for(seed_name)

    for y in range(RES):
        for x in range(RES):
            a = px_a[x, y]
            if a == 0:
                continue
            n = hash_noise(x, y, seed)
            col = lerp_rgb(CERTUS_BRIGHT, (235, 255, 250), 0.45 + 0.35 * n)
            px_o[x, y] = (*col, min(255, max(120, a)))
    return out


def build_quartz_glass_frame(ref_img: Image.Image, mats: dict[str, Image.Image], seed_name: str) -> Image.Image:
    """Build connected-texture Quartz Glass wooden/mossy frames preserving exact bitmask transparency."""
    ref_rgba = ref_img.convert("RGBA")
    alpha_up = ref_rgba.getchannel("A").resize((RES, RES), Image.Resampling.NEAREST)
    ref_near = ref_rgba.resize((RES, RES), Image.Resampling.NEAREST)
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    px_a = alpha_up.load()
    px_r = ref_near.load()
    px_wood = mats["wood_side"].load()
    px_o = out.load()
    seed = seed_for(seed_name)

    for y in range(RES):
        for x in range(RES):
            a = px_a[x, y]
            if a == 0:
                continue
            r, g, b, _ = px_r[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            wr, wg, wb, _ = px_wood[x, y]

            # Inner glass sheen pixels in quartz_glass_item have lower alpha or bright glint
            if a < 200:
                col = lerp_rgb(CERTUS_MID, CERTUS_BRIGHT, lum)
                px_o[x, y] = (*col, a)
                continue

            # Wooden mossy frame edge with subtle Certus-aqua crystal trim on inner highlight
            if lum > 0.78:
                col = lerp_rgb((wr, wg, wb), CERTUS_MID, 0.35)
            else:
                shade = 0.65 + 0.65 * lum
                col = (clamp(wr * shade), clamp(wg * shade), clamp(wb * shade))
                if hash_noise(x // 2, y // 2, seed) < 0.22:
                    col = lerp_rgb(col, MOSS_MID, 0.48)
            px_o[x, y] = (*col, a)
    return out


def build_energy_cell(
    ref_img: Image.Image,
    mats: dict[str, Image.Image],
    tier: str,
    level: int,
    seed_name: str,
) -> Image.Image:
    """
    Build Energy Cell (0..4), Dense Energy Cell (0..4), or Creative Energy Cell.
    Carved weathered oak & mossy basalt frame surrounding a crystal mana core that
    progressively fills and glows from level 0 to 4.
    """
    ref_rgba = ref_img.convert("RGBA")
    if tier == "creative":
        # Creative energy cell: radiant Fluix + Certus + Amber forest heart
        return retexture_frame(
            ref_rgba,
            mats["fluix"],
            mats["dark_basalt"],
            mats,
            seed_name,
            moss_strength=0.12,
            sat_threshold=0.18,
            accent_bias="fluix",
            brightness_mult=1.10,
        )

    is_dense = tier == "dense"
    frame_mat = mats["sky_stone"] if is_dense else mats["wood_side"]
    core_mat = mats["fluix"] if is_dense else mats["quartz"]
    accent = "fluix" if is_dense else "certus"

    # Base structural pass
    out = retexture_frame(
        ref_rgba,
        frame_mat,
        mats["dark_basalt"],
        mats,
        seed_name,
        moss_strength=0.18,
        sat_threshold=0.20,
        accent_bias=accent,
    )

    # Enhance the central crystal core brightness/saturation according to charge level (0..4)
    if level > 0:
        px_o = out.load()
        px_c = core_mat.load()
        ref_up = ref_rgba.resize((RES, RES), Image.Resampling.NEAREST).load()
        glow_factor = level / 4.0
        glow_col = FLUIX_AMETHYST if is_dense else CERTUS_BRIGHT
        for y in range(8, RES - 8):
            for x in range(8, RES - 8):
                r, g, b, _ = ref_up[x, y]
                _, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if s > 0.18 or v > 0.55:
                    cr, cg, cb, _ = px_c[x, y]
                    lit = lerp_rgb((cr, cg, cb), glow_col, 0.25 + 0.45 * glow_factor)
                    boost = 0.72 + 0.48 * glow_factor
                    pr, pg, pb, pa = px_o[x, y]
                    blended = lerp_rgb((pr, pg, pb), (clamp(lit[0] * boost), clamp(lit[1] * boost), clamp(lit[2] * boost)), 0.55 * glow_factor)
                    px_o[x, y] = (*blended, pa)

    return out


def build_sky_chest_uv(ref_img: Image.Image, mats: dict[str, Image.Image], is_brick: bool, seed_name: str) -> Image.Image:
    """
    Build 64x64 UV-mapped Sky Stone Chest / Sky Stone Block Chest preserving exact
    Minecraft 64x64 chest UV layout and alpha transparency.
    """
    base_mat = mats["sky_brick"] if is_brick else mats["sky_stone"]
    out = retexture_frame(
        ref_img,
        base_mat,
        mats["dark_basalt"],
        mats,
        seed_name,
        moss_strength=0.22,
        bevel_strength=0.28,
        sat_threshold=0.22,
        accent_bias="amber",
        luminance_mix=0.72,
    )
    # Highlight the chest clasp (top-left UV lock region [0..6, 0..6] in Minecraft chest UV) in amber-gold
    px_o = out.load()
    px_ref = ref_img.convert("RGBA").load()
    for y in range(0, 6):
        for x in range(0, 6):
            if px_ref[x, y][3] > 0:
                lum = (0.299 * px_ref[x, y][0] + 0.587 * px_ref[x, y][1] + 0.114 * px_ref[x, y][2]) / 255.0
                col = lerp_rgb(OAK_DARK, AMBER_GOLD, min(1.0, 0.35 + lum * 0.75))
                px_o[x, y] = (*col, px_ref[x, y][3])
    return out


def generate_single_png(rel_path: str, ref_path: Path, out_path: Path, mats: dict[str, Image.Image]) -> None:
    """Route each missing block PNG to its tailored Sylvan AE2 generator."""
    ref_img = Image.open(ref_path).convert("RGBA")
    p = rel_path.replace("\\", "/")

    # 1. Pure transparent texture
    if p == "transparent.png":
        img = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))

    # 2. Strict grayscale tintindex overlays (ME Chest & Crafting Monitor lights, Paint splatters)
    elif p in (
        "chest/lights_on_bright.png",
        "chest/lights_on_medium.png",
        "chest/lights_on_dark.png",
        "crafting/monitor_light_bright.png",
        "crafting/monitor_light_medium.png",
        "crafting/monitor_light_dark.png",
    ):
        img = build_grayscale_tint_overlay(ref_img, p, soft_glow=False)

    elif p in ("paint1.png", "paint2.png", "paint3.png"):
        img = build_grayscale_tint_overlay(ref_img, p, soft_glow=True)

    # 3. ME Chest 1px cell state LEDs
    elif p.startswith("chest/cell_state_"):
        img = build_cell_state_led(ref_img)

    # 4. Emissive / animated light overlays
    elif p.startswith("crafting/") and p.endswith("_light.png"):
        bias = "fluix" if ("64k" in p or "accelerator" in p) else (
            "moss" if "256k" in p else ("amber" if "16k" in p else "certus")
        )
        img = build_emissive_light_strip(ref_img, mats, p, accent_bias=bias, cycle_magic=False)

    elif p == "molecular_assembler_lights.png":
        img = build_emissive_light_strip(ref_img, mats, p, accent_bias="certus", cycle_magic=True)

    elif p in ("quantum_ring_light.png", "quantum_ring_light_corner.png"):
        img = build_emissive_light_strip(ref_img, mats, p, accent_bias="fluix", cycle_magic=True)

    elif p in ("mysterious_cube_bottom.png", "mysterious_cube_side.png", "mysterious_cube_top.png"):
        img = build_emissive_light_strip(ref_img, mats, p, accent_bias="certus", cycle_magic=True)

    elif p == "mysterious_cube_core.png":
        img = retexture_strip(
            ref_img, mats["fluix"], mats["quartz"], mats, p,
            moss_strength=0.04, sat_threshold=0.15, accent_bias="fluix", brightness_mult=1.12,
        )

    # 5. Quartz Glass & Connected Frames
    elif p in ("glass/quartz_glass_a.png", "glass/quartz_glass_b.png", "glass/quartz_glass_c.png", "glass/quartz_glass_d.png"):
        img = build_quartz_glass_pane(ref_img, p)

    elif p.startswith("glass/quartz_glass_"):
        img = build_quartz_glass_frame(ref_img, mats, p)

    # 6. Budding Certus Quartz stages
    elif p == "flawless_budding_quartz.png":
        img = build_budding_quartz(ref_img, mats, "flawless")
    elif p == "flawed_budding_quartz.png":
        img = build_budding_quartz(ref_img, mats, "flawed")
    elif p == "chipped_budding_quartz.png":
        img = build_budding_quartz(ref_img, mats, "chipped")
    elif p == "damaged_budding_quartz.png":
        img = build_budding_quartz(ref_img, mats, "damaged")

    # 7. Connected Cut Quartz & Smooth Quartz & Smooth Sky Stone
    elif p == "smooth_quartz_block.png":
        img = build_connected_block(mats["smooth_quartz"], True, True, True, True, carve_inner=False)
    elif p == "cut_quartz_block.png":
        img = build_connected_block(mats["quartz"], True, True, True, True, carve_inner=True)
    elif p == "cut_quartz_block_center.png":
        img = build_connected_block(mats["quartz"], False, False, False, False, carve_inner=False)
    elif p == "cut_quartz_block_h.png":
        img = build_connected_block(mats["quartz"], True, True, False, False, carve_inner=False)
    elif p == "cut_quartz_block_v.png":
        img = build_connected_block(mats["quartz"], False, False, True, True, carve_inner=False)

    elif p == "smooth_sky_stone_block.png":
        img = build_connected_block(mats["smooth_sky"], True, True, True, True)
    elif p == "smooth_sky_stone_block_center.png":
        img = build_connected_block(mats["smooth_sky"], False, False, False, False)
    elif p == "smooth_sky_stone_block_empty.png":
        img = mats["smooth_sky"].copy()
    elif p == "smooth_sky_stone_block_h.png":
        img = build_connected_block(mats["smooth_sky"], True, True, False, False)
    elif p == "smooth_sky_stone_block_v.png":
        img = build_connected_block(mats["smooth_sky"], False, False, True, True)

    # 8. Chiseled Quartz, Pillars & Capstones
    elif p.startswith(("chiseled_quartz_", "quartz_pillar_", "quartz_capstone_")):
        img = retexture_frame(
            ref_img, mats["quartz"], mats["dark_basalt"], mats, p,
            moss_strength=0.14, bevel_strength=0.30, luminance_mix=0.68, brightness_mult=1.04,
        )

    elif p == "quartz_fixture.png":
        img = retexture_frame(
            ref_img, mats["quartz"], mats["dark_wood"], mats, p,
            moss_strength=0.10, sat_threshold=0.15, accent_bias="certus", brightness_mult=1.12,
        )
    elif p == "quartz_fixture_metal.png":
        img = retexture_frame(
            ref_img, mats["wood_side"], mats["dark_basalt"], mats, p,
            moss_strength=0.18,
        )

    # 9. Sky Stone Chests & Tank
    elif p == "skychest.png":
        img = build_sky_chest_uv(ref_img, mats, is_brick=False, seed_name=p)
    elif p == "skyblockchest.png":
        img = build_sky_chest_uv(ref_img, mats, is_brick=True, seed_name=p)
    elif p == "sky_stone_tank.png":
        img = retexture_frame(
            ref_img, mats["sky_stone"], mats["dark_basalt"], mats, p,
            moss_strength=0.22, accent_bias="certus",
        )

    # 10. Energy Cells
    elif p.startswith("energy_cell_"):
        lvl = int(p.rsplit("_", 1)[1].split(".")[0])
        img = build_energy_cell(ref_img, mats, "regular", lvl, p)
    elif p.startswith("dense_energy_cell_"):
        lvl = int(p.rsplit("_", 1)[1].split(".")[0])
        img = build_energy_cell(ref_img, mats, "dense", lvl, p)
    elif p == "creative_energy_cell.png":
        img = build_energy_cell(ref_img, mats, "creative", 4, p)

    # 11. Spatial Pylons (base = mossy stone/oak frame, dim = unpowered crystal, red = glowing Fluix/amber core)
    elif p.startswith("spatial_pylon/base"):
        img = retexture_frame(
            ref_img, mats["sky_stone"], mats["dark_wood"], mats, p,
            moss_strength=0.22,
        )
    elif p.startswith("spatial_pylon/dim"):
        img = retexture_frame(
            ref_img, mats["dark_basalt"], mats["dark_basalt"], mats, p,
            moss_strength=0.05, sat_threshold=0.18, accent_bias="fluix", brightness_mult=0.72,
        )
    elif p.startswith("spatial_pylon/red"):
        img = retexture_frame(
            ref_img, mats["fluix"], mats["dark_basalt"], mats, p,
            moss_strength=0.04, sat_threshold=0.15, accent_bias="auto", brightness_mult=1.08,
        )

    # 12. Crafting CPU family
    elif p.startswith("crafting/"):
        prim = mats["wood_top"] if "ring_" in p else mats["wood_side"]
        bias = "fluix" if ("64k" in p or "accelerator" in p) else (
            "moss" if "256k" in p else ("amber" if "16k" in p else "auto")
        )
        img = retexture_frame(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.16, bevel_strength=0.26, accent_bias=bias,
        )

    # 13. ME Chest layers
    elif p.startswith("chest/"):
        prim = mats["wood_top"] if "top" in p else mats["wood_side"]
        img = retexture_frame(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.16, bevel_strength=0.24,
        )

    # 14. Vibration Chamber (warm amber-gold hearth magic)
    elif p.startswith("vibration_chamber_"):
        prim = mats["wood_top"] if "top" in p else mats["sky_stone"]
        img = retexture_strip(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.18, sat_threshold=0.20, accent_bias="amber",
            brightness_mult=1.06 if "_on" in p else 0.96,
        )

    # 15. Crystal Growth Accelerator (emerald-aqua pulsing crystal coils)
    elif p.startswith("growth_accelerator_"):
        prim = mats["sky_stone"] if "side" in p else mats["wood_top"]
        img = retexture_strip(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.18, sat_threshold=0.20, accent_bias="certus",
            brightness_mult=1.06 if "_on" in p else 0.95,
        )

    # 16. Spatial Anchor & Spatial IO Port (Fluix-amethyst spatial runes)
    elif p.startswith(("spatial_anchor_", "spatial_io_port_")):
        prim = mats["wood_top"] if "top" in p else mats["sky_stone"]
        img = retexture_strip(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.18, sat_threshold=0.20, accent_bias="fluix",
            brightness_mult=1.06 if ("_on" in p or ("_off" not in p and "io_port" in p)) else 0.92,
        )

    # 17. Quantum Ring & Quantum Link
    elif p in ("quantum_ring.png", "quantum_link.png"):
        img = retexture_frame(
            ref_img, mats["sky_stone"], mats["dark_basalt"], mats, p,
            moss_strength=0.20, sat_threshold=0.18, accent_bias="fluix",
        )

    # 18. Molecular Assembler, Condenser, Interface, Pattern Provider, IO Port, Cell Workbench
    elif p == "molecular_assembler.png":
        img = retexture_frame(
            ref_img, mats["wood_side"], mats["dark_basalt"], mats, p,
            moss_strength=0.16, sat_threshold=0.18, accent_bias="certus",
        )
    elif p == "condenser.png":
        img = retexture_frame(
            ref_img, mats["sky_stone"], mats["dark_basalt"], mats, p,
            moss_strength=0.18, sat_threshold=0.18, accent_bias="fluix",
        )
    elif p.startswith(("interface", "pattern_provider", "io_port_", "cell_workbench_")):
        prim = mats["wood_top"] if "top" in p else mats["wood_side"]
        img = retexture_frame(
            ref_img, prim, mats["dark_basalt"], mats, p,
            moss_strength=0.16, bevel_strength=0.25, accent_bias="auto",
            brightness_mult=0.90 if "_off" in p else 1.02,
        )

    # 19. Crank, CRG (Crystal Resonance Generator), Tiny TNT, Wireless Access Point, Debug blocks
    elif p == "crg.png":
        img = retexture_strip(
            ref_img, mats["wood_side"], mats["dark_basalt"], mats, p,
            moss_strength=0.18, sat_threshold=0.20, accent_bias="certus",
        )
    elif p == "wireless_access_point.png":
        img = retexture_frame(
            ref_img, mats["wood_side"], mats["dark_basalt"], mats, p,
            moss_strength=0.15, sat_threshold=0.18, accent_bias="fluix",
        )
    elif p == "crank.png":
        img = retexture_frame(
            ref_img, mats["wood_side"], mats["dark_wood"], mats, p,
            moss_strength=0.14,
        )
    elif p == "tiny_tnt.png":
        img = retexture_frame(
            ref_img, mats["wood_side"], mats["dark_wood"], mats, p,
            moss_strength=0.10, sat_threshold=0.22, accent_bias="auto",
        )
    elif p.startswith("debug/"):
        img = retexture_frame(
            ref_img, mats["sky_stone"], mats["dark_basalt"], mats, p,
            moss_strength=0.12, sat_threshold=0.20, accent_bias="auto",
        )
    else:
        # Fallback: rich wooden mossy casing preserving AE2 structure & multi-frame strips
        img = retexture_strip(
            ref_img, mats["wood_side"], mats["dark_basalt"], mats, p,
            moss_strength=0.16,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def main() -> None:
    if not REF_DIR.is_dir():
        raise FileNotFoundError(
            f"AE2 reference directory not found at {REF_DIR}. "
            "Clone AppliedEnergistics/Applied-Energistics-2 sparse block textures first."
        )

    print("Loading Nano Banana source materials...")
    mats = load_all_materials()

    generated_pngs = 0
    generated_mcmetas = 0
    skipped = 0

    for ref_path in sorted(REF_DIR.rglob("*")):
        if not ref_path.is_file():
            continue
        rel = ref_path.relative_to(REF_DIR)
        out_path = OUT_DIR / rel

        # Skip already-built Nano Banana core blocks
        if out_path.exists():
            skipped += 1
            continue

        if ref_path.suffix == ".png":
            generate_single_png(str(rel), ref_path, out_path, mats)
            generated_pngs += 1
        elif ref_path.suffix == ".mcmeta":
            out_path.parent.mkdir(parents=True, exist_ok=True)
            # Validate JSON and write cleanly
            data = json.loads(ref_path.read_text(encoding="utf-8"))
            out_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            generated_mcmetas += 1

    print(
        f"Done! Generated {generated_pngs} PNGs and {generated_mcmetas} .mcmeta files "
        f"(skipped {skipped} existing core files)."
    )


if __name__ == "__main__":
    main()
