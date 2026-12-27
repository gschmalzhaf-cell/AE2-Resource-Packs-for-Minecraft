#!/usr/bin/env python3
"""
Sylvan AE2 (Uralter Mooswald — Waldmagie) 64x64 Item Texture Generator.

Generates all remaining Applied Energistics 2 `assets/ae2/textures/item/` PNGs
and `.mcmeta` animation files from the official AE2 reference textures in
`/tmp/ae2_ref_items/src/main/resources/assets/ae2/textures/item`, preserving
exact filenames, item silhouettes, alpha transparency, tintable layers, and
animation frame counts while retheming every item into the 64x64 Sylvan AE2
forest-magic aesthetic using Nano Banana source textures in `sources/`.
"""

from __future__ import annotations

import colorsys
import hashlib
import json
import math
import shutil
from pathlib import Path
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "sources"
OUT_DIR = ROOT / "assets" / "ae2" / "textures" / "item"
REF_DIR = Path("/tmp/ae2_ref_items/src/main/resources/assets/ae2/textures/item")

RES = 64

# Already-existing core crystal/dust/pearl items created by scripts/build_pack.py
SKIP_EXISTING_FILES = {
    "certus_quartz_crystal.png",
    "certus_quartz_crystal_charged.png",
    "certus_quartz_dust.png",
    "fluix_crystal.png",
    "fluix_dust.png",
    "fluix_pearl.png",
    "certus_quartz_crystal_charged.png.mcmeta",
    "fluix_crystal.png.mcmeta",
    "fluix_dust.png.mcmeta",
    "fluix_pearl.png.mcmeta",
}

# Pure tintable / LED / grayscale layers that Minecraft colors via item tint handlers
TINTABLE_WHITE_LAYERS = {
    "color_applicator_tip_bright.png",
    "color_applicator_tip_dark.png",
    "color_applicator_tip_medium.png",
    "memory_card_hash.png",
    "memory_card_led.png",
    "portable_cell_led.png",
    "storage_cell_led.png",
    "unused/white.png",
}

# Sylvan AE2 Palette Constants (Uralter Mooswald)
MOSS_DARK = (58, 95, 42)       # #3A5F2A
MOSS_MID = (91, 138, 60)       # #5B8A3C
MOSS_BRIGHT = (123, 176, 78)   # #7BB04E

CERTUS_BRIGHT = (126, 245, 212)  # #7EF5D4
CERTUS_MID = (66, 201, 168)      # #42C9A8
FLUIX_AMETHYST = (155, 89, 232)  # #9B59E8
FLUIX_AMBER = (232, 168, 73)     # #E8A849

OAK_OUTLINE = (35, 26, 18)       # Deep weathered oak border
BASALT_OUTLINE = (21, 27, 25)    # Deep mossy basalt border

# Tier gem RGBs for storage cells, components, and portable cell sides
TIER_GEM_COLORS: dict[str, tuple[int, int, int]] = {
    "1k": (82, 232, 134),       # Forest Emerald
    "4k": (110, 245, 214),      # Certus Aqua
    "16k": (245, 192, 76),      # Warm Amber Gold
    "64k": (176, 102, 246),     # Fluix Amethyst
    "256k": (240, 88, 120),     # Heartwood Crimson
    "2": (148, 248, 224),       # Spatial Pale Certus
    "16": (58, 196, 228),       # Spatial Deep Aqua
    "128": (168, 98, 246),      # Spatial Astral Amethyst
}


def clamp8(val: float) -> int:
    return max(0, min(255, int(round(val))))


def blend_rgb(
    a: tuple[int, int, int],
    b: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        clamp8(a[0] * (1.0 - t) + b[0] * t),
        clamp8(a[1] * (1.0 - t) + b[1] * t),
        clamp8(a[2] * (1.0 - t) + b[2] * t),
    )


def hash_noise(x: int, y: int, seed: int) -> float:
    """Deterministic [0, 1) hash noise for organic moss & micro-grain."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def smooth_noise(x: int, y: int, seed: int, scale: float = 4.0) -> float:
    """Smooth bilinear value noise for organic moss patches and wood variation."""
    fx = x / scale
    fy = y / scale
    ix = int(math.floor(fx))
    iy = int(math.floor(fy))
    tx = fx - ix
    ty = fy - iy
    v00 = hash_noise(ix, iy, seed)
    v10 = hash_noise(ix + 1, iy, seed)
    v01 = hash_noise(ix, iy + 1, seed)
    v11 = hash_noise(ix + 1, iy + 1, seed)
    top = v00 * (1.0 - tx) + v10 * tx
    bot = v01 * (1.0 - tx) + v11 * tx
    return top * (1.0 - ty) + bot * ty


def load_source_texture(name: str) -> Image.Image:
    """Load a Nano Banana source texture and downscale crisply to 64x64 RGBA."""
    img = Image.open(SRC_DIR / name).convert("RGBA")
    resized = img.resize((RES, RES), Image.Resampling.BOX)
    rgb = resized.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.15)
    out = rgb.convert("RGBA")
    out.putalpha(resized.getchannel("A"))
    return out


class SourceAtlas:
    """Holds pixel accessors for all Nano Banana 64x64 source textures."""

    def __init__(self) -> None:
        self.imgs = {
            "wood": load_source_texture("wood_casing_side.jpg"),
            "wood_top": load_source_texture("wood_casing_top.jpg"),
            "basalt": load_source_texture("sky_stone_block.jpg"),
            "quartz": load_source_texture("quartz_block.jpg"),
            "fluix": load_source_texture("fluix_block.jpg"),
            "energy": load_source_texture("energy_acceptor.jpg"),
        }
        self.px = {k: v.load() for k, v in self.imgs.items()}

    def sample(self, kind: str, x: int, y: int, ox: int = 0, oy: int = 0) -> tuple[int, int, int]:
        r, g, b, _ = self.px[kind][(x + ox) % RES, (y + oy) % RES]
        return (r, g, b)


def modulate_with_lum(
    tex_rgb: tuple[int, int, int],
    ref_v: float,
    floor: float = 0.32,
    ceil: float = 1.38,
    lift: float = 0.0,
) -> tuple[int, int, int]:
    """Modulate a source texture pixel by the reference pixel's luminance."""
    # Normalize source pixel brightness slightly so dark wood doesn't crush shadows
    src_l = (0.299 * tex_rgb[0] + 0.587 * tex_rgb[1] + 0.114 * tex_rgb[2]) / 255.0
    norm = 0.52 / max(0.18, src_l)
    norm = max(0.68, min(1.45, norm))
    factor = (floor + ref_v * (ceil - floor)) * (0.45 + 0.55 * norm)
    return (
        clamp8(tex_rgb[0] * factor + lift),
        clamp8(tex_rgb[1] * factor + lift),
        clamp8(tex_rgb[2] * factor + lift),
    )


def map_crystal(
    atlas: SourceAtlas,
    crystal_tex: str,
    target_rgb: tuple[int, int, int],
    x: int,
    y: int,
    ref_v: float,
    ox: int,
    oy: int,
    sparkle_seed: int,
    glow: float = 1.0,
) -> tuple[int, int, int]:
    """Map a glowing crystal/gem pixel using Nano Banana crystal facets + target hue."""
    tr, tg, tb = atlas.sample(crystal_tex, x, y, ox, oy)
    tex_l = (0.299 * tr + 0.587 * tg + 0.114 * tb) / 255.0
    # Crisp facet variation from Nano Banana crystal texture
    facet = 0.68 + 0.62 * tex_l
    v_curve = (0.35 + 0.85 * (ref_v ** 0.85)) * glow
    r = target_rgb[0] * facet * v_curve
    g = target_rgb[1] * facet * v_curve
    b = target_rgb[2] * facet * v_curve
    # Subtle blend with actual Nano Banana crystal tint for cohesion
    r = r * 0.78 + tr * 0.22 * v_curve
    g = g * 0.78 + tg * 0.22 * v_curve
    b = b * 0.78 + tb * 0.22 * v_curve
    # Crisp specular sparkle on bright highlights
    if ref_v > 0.80 and hash_noise(x, y, sparkle_seed) > 0.78:
        return blend_rgb((clamp8(r), clamp8(g), clamp8(b)), (248, 255, 250), 0.55)
    return (clamp8(r), clamp8(g), clamp8(b))


def map_sylvan_rune_color(h: float, s: float, v: float) -> tuple[int, int, int]:
    """Shift an arbitrary AE2 accent hue into the harmonious Sylvan AE2 forest-magic palette."""
    # Map hue bands to vibrant Waldmagie jewel tones while preserving recognizability
    if h < 0.06 or h >= 0.93:
        # Red / crimson -> Heartwood crimson-amber
        nh = 0.98 if h >= 0.93 else 0.015
        ns = min(1.0, max(0.68, s * 1.08))
    elif h < 0.17:
        # Orange / gold / yellow -> Warm Sylvan amber-gold
        nh = 0.10 + (h - 0.06) * 0.35
        ns = min(1.0, max(0.66, s * 1.05))
    elif h < 0.42:
        # Green -> Lush emerald-moss glow
        nh = 0.35 + (h - 0.17) * 0.32
        ns = min(1.0, max(0.65, s * 1.08))
    elif h < 0.64:
        # Cyan / blue -> Certus emerald-aqua
        nh = 0.44 + (h - 0.42) * 0.28
        ns = min(1.0, max(0.62, s * 1.05))
    else:
        # Purple / magenta -> Fluix amethyst
        nh = 0.74 + (h - 0.64) * 0.25
        ns = min(1.0, max(0.64, s * 1.08))
    nv = min(1.0, max(0.28, v * 1.06))
    rr, gg, bb = colorsys.hsv_to_rgb(nh % 1.0, ns, nv)
    return (clamp8(rr * 255), clamp8(gg * 255), clamp8(bb * 255))


def get_tier_from_name(stem: str) -> str | None:
    for suffix in ("_256k", "_64k", "_16k", "_4k", "_1k", "_128", "_16", "_2"):
        if stem.endswith(suffix):
            return suffix[1:]
    return None


def classify_item(rel_str: str) -> dict:
    """Return a rich styling recipe for an AE2 item relative path."""
    stem = Path(rel_str).stem

    if rel_str in TINTABLE_WHITE_LAYERS:
        return {"mode": "tintable_white"}

    if stem in ("paint_ball", "paint_ball_shimmer"):
        return {"mode": "paint_ball", "shimmer": stem == "paint_ball_shimmer"}

    if stem == "empty_slot_block":
        return {"mode": "empty_slot"}

    # Storage cells, housings, components, portable cells, view cell
    tier = get_tier_from_name(stem)
    if "storage_cell" in stem or "cell_housing" in stem or "cell_component" in stem or "portable_cell" in stem or stem == "view_cell":
        if stem == "portable_cell_screen":
            return {
                "mode": "themed",
                "body": "basalt",
                "accent_tex": "quartz",
                "accent_rgb": CERTUS_BRIGHT,
                "moss": 0.15,
                "outline": BASALT_OUTLINE,
                "force_accent_v": 0.35,
            }
        if stem == "creative_storage_cell":
            return {
                "mode": "themed",
                "body": "wood",
                "accent_tex": "fluix",
                "accent_rgb": "prism",
                "moss": 0.42,
                "outline": OAK_OUTLINE,
                "glow": 1.18,
            }
        is_fluid = "fluid" in stem
        is_spatial = "spatial" in stem
        body = "basalt" if (is_fluid or is_spatial) else "wood"
        outline = BASALT_OUTLINE if body == "basalt" else OAK_OUTLINE
        accent_rgb = TIER_GEM_COLORS.get(tier, CERTUS_BRIGHT if not is_fluid else (72, 218, 224))
        if stem == "view_cell":
            accent_rgb = CERTUS_BRIGHT
        accent_tex = "fluix" if tier in ("64k", "256k", "128") else "quartz"
        return {
            "mode": "themed",
            "body": body,
            "accent_tex": accent_tex,
            "accent_rgb": accent_rgb,
            "moss": 0.38 if body == "wood" else 0.32,
            "outline": outline,
            "glow": 1.12,
            "min_accent_v": 0.72 if is_fluid else 0.56,
        }

    # Tools & Weapons (Certus / Fluix / Nether Quartz)
    if stem.startswith(("certus_quartz_", "fluix_", "nether_quartz_")) and not stem.endswith("_dust") and not stem.endswith("_template"):
        if stem.startswith("certus_quartz_"):
            blade_tex = "quartz"
            blade_rgb = CERTUS_BRIGHT
        elif stem.startswith("fluix_"):
            blade_tex = "fluix"
            blade_rgb = FLUIX_AMETHYST
        else:
            blade_tex = "quartz"
            blade_rgb = (238, 224, 194)  # Warm pale forest quartz
        return {
            "mode": "tool",
            "blade_tex": blade_tex,
            "blade_rgb": blade_rgb,
            "moss": 0.35,
        }

    if stem == "charged_staff":
        return {
            "mode": "tool",
            "blade_tex": "quartz",
            "blade_rgb": CERTUS_BRIGHT,
            "moss": 0.42,
            "glow": 1.22,
            "staff_shaft": True,
        }

    if stem in ("entropy_manipulator", "network_tool", "meteorite_compass", "tool_base"):
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": "fluix" if stem == "entropy_manipulator" else "quartz",
            "accent_rgb": FLUIX_AMETHYST if stem == "entropy_manipulator" else CERTUS_BRIGHT,
            "moss": 0.36,
            "outline": OAK_OUTLINE,
            "preserve_hue": stem in ("network_tool", "meteorite_compass"),
            "glow": 1.12,
        }

    # Presses & Silicon
    if stem.endswith("_press") or stem in ("silicon", "printed_silicon"):
        return {
            "mode": "themed",
            "body": "basalt",
            "accent_tex": "quartz",
            "accent_rgb": (106, 178, 134),
            "moss": 0.32,
            "outline": BASALT_OUTLINE,
            "preserve_hue": False,
        }

    # Printed processors
    if stem.startswith("printed_"):
        if "calculation" in stem:
            rgb, tex = CERTUS_BRIGHT, "quartz"
        elif "engineering" in stem:
            rgb, tex = (92, 236, 212), "quartz"
        else:
            rgb, tex = FLUIX_AMBER, "fluix"
        return {
            "mode": "crystal_body",
            "accent_tex": tex,
            "accent_rgb": rgb,
            "moss": 0.14,
            "outline": OAK_OUTLINE,
        }

    # Processors
    if stem.endswith("_processor"):
        if "calculation" in stem:
            rgb, tex = CERTUS_BRIGHT, "quartz"
        elif "engineering" in stem:
            rgb, tex = (84, 238, 206), "quartz"
        else:
            rgb, tex = FLUIX_AMBER, "fluix"
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": tex,
            "accent_rgb": rgb,
            "moss": 0.28,
            "outline": OAK_OUTLINE,
            "preserve_hue": True,
            "glow": 1.15,
        }

    # Upgrade cards & Memory card
    if stem.startswith("card_") or stem in ("basic_card", "advanced_card", "memory_card_base", "debug_card"):
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": "fluix" if stem in ("advanced_card", "debug_card") else "quartz",
            "accent_rgb": FLUIX_AMETHYST if stem in ("advanced_card", "debug_card") else CERTUS_BRIGHT,
            "moss": 0.32,
            "outline": OAK_OUTLINE,
            "preserve_hue": True,
            "glow": 1.12,
        }

    # Patterns & Smithing template & Guide
    if stem.endswith("_pattern") or stem == "fluix_upgrade_smithing_template":
        return {
            "mode": "themed",
            "body": "wood" if "pattern" in stem else "basalt",
            "accent_tex": "fluix" if "fluix" in stem else "quartz",
            "accent_rgb": FLUIX_AMETHYST if "fluix" in stem else CERTUS_BRIGHT,
            "moss": 0.30,
            "outline": OAK_OUTLINE,
            "preserve_hue": True,
            "glow": 1.15,
        }

    if stem == "guide":
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": "quartz",
            "accent_rgb": CERTUS_BRIGHT,
            "moss": 0.40,
            "outline": OAK_OUTLINE,
            "preserve_hue": True,
            "glow": 1.12,
        }

    # Cores (animated)
    if stem == "annihilation_core":
        return {
            "mode": "themed",
            "body": "basalt",
            "accent_tex": "fluix",
            "accent_rgb": (244, 152, 74),  # Warm amber-crimson destruction core
            "moss": 0.22,
            "outline": BASALT_OUTLINE,
            "glow": 1.24,
        }
    if stem == "formation_core":
        return {
            "mode": "themed",
            "body": "basalt",
            "accent_tex": "quartz",
            "accent_rgb": CERTUS_BRIGHT,   # Radiant Certus creation core
            "moss": 0.22,
            "outline": BASALT_OUTLINE,
            "glow": 1.24,
        }

    # Singularities & Matter Ball
    if stem == "singularity":
        return {
            "mode": "vortex",
            "accent_tex": "fluix",
            "primary_rgb": FLUIX_AMETHYST,
            "secondary_rgb": CERTUS_MID,
        }
    if stem == "quantum_entangled_singularity":
        return {
            "mode": "vortex",
            "accent_tex": "fluix",
            "primary_rgb": (192, 118, 255),
            "secondary_rgb": FLUIX_AMBER,
        }
    if stem == "matter_ball":
        return {
            "mode": "crystal_body",
            "accent_tex": "fluix",
            "accent_rgb": (136, 218, 224),
            "moss": 0.26,
            "outline": BASALT_OUTLINE,
        }

    # Dusts
    if stem.endswith("_dust"):
        if stem == "ender_dust":
            rgb, tex = (52, 212, 168), "quartz"
        elif stem == "sky_dust":
            rgb, tex = (86, 108, 102), "basalt"
        else:  # nether_quartz_dust
            rgb, tex = (234, 222, 198), "quartz"
        return {
            "mode": "crystal_body",
            "accent_tex": tex,
            "accent_rgb": rgb,
            "moss": 0.10 if stem == "sky_dust" else 0.0,
            "outline": BASALT_OUTLINE if stem == "sky_dust" else (64, 54, 42),
        }

    # Wireless & Spatial Pylon
    if stem.startswith("wireless_") or stem == "spatial_pylon":
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": "fluix" if stem == "wireless_receiver" else "quartz",
            "accent_rgb": FLUIX_AMETHYST if stem == "wireless_receiver" else CERTUS_BRIGHT,
            "moss": 0.34,
            "outline": OAK_OUTLINE,
            "preserve_hue": True,
            "glow": 1.16,
        }

    # Unused items
    if rel_str == "unused/wooden_gear.png":
        return {
            "mode": "themed",
            "body": "wood",
            "accent_tex": "wood_top",
            "accent_rgb": MOSS_BRIGHT,
            "moss": 0.45,
            "outline": OAK_OUTLINE,
        }
    if rel_str == "unused/quartz_glass.png":
        return {
            "mode": "crystal_body",
            "accent_tex": "quartz",
            "accent_rgb": CERTUS_BRIGHT,
            "moss": 0.22,
            "outline": BASALT_OUTLINE,
        }

    # Debug items & fallback
    return {
        "mode": "themed",
        "body": "basalt",
        "accent_tex": "fluix",
        "accent_rgb": FLUIX_AMETHYST,
        "moss": 0.28,
        "outline": BASALT_OUTLINE,
        "preserve_hue": True,
        "glow": 1.14,
    }


def render_frame(
    ref_frame: Image.Image,
    recipe: dict,
    atlas: SourceAtlas,
    item_seed: int,
    frame_idx: int = 0,
) -> Image.Image:
    """Upscale and retheme a single square reference frame to 64x64 RGBA."""
    up = ref_frame.convert("RGBA").resize((RES, RES), Image.Resampling.NEAREST)
    src_px = up.load()
    out = Image.new("RGBA", (RES, RES), (0, 0, 0, 0))
    out_px = out.load()

    mode = recipe["mode"]
    ox = (item_seed * 7) % RES
    oy = (item_seed * 13) % RES

    # Precompute opaque mask & edge detection
    opaque = [[src_px[x, y][3] > 0 for x in range(RES)] for y in range(RES)]

    def is_edge(x: int, y: int) -> bool:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if nx < 0 or ny < 0 or nx >= RES or ny >= RES or not opaque[ny][nx]:
                return True
        return False

    def is_top_exposed(x: int, y: int) -> bool:
        for dy in (1, 2, 3):
            ny = y - dy
            if ny < 0 or not opaque[ny][x]:
                return True
        return False

    if mode == "tintable_white":
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                lum = int(round(0.299 * r + 0.587 * g + 0.114 * b))
                # Subtle crisp inner bevel highlight while remaining pure neutral grayscale
                edge = is_edge(x, y)
                if edge and lum > 40:
                    lum = max(180, int(lum * 0.90))
                elif not edge and ((x + y) % 4 == 0):
                    lum = min(255, int(lum * 1.04))
                out_px[x, y] = (lum, lum, lum, a)
        return out

    if mode == "paint_ball":
        shimmer = recipe.get("shimmer", False)
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                # Neutral dewdrop/crystal orb shading so MC item color tint multiplies cleanly
                dx = (x - 27.0) / 22.0
                dy = (y - 25.0) / 22.0
                dist = math.sqrt(dx * dx + dy * dy)
                spec = max(0.0, 1.0 - dist * 1.35) * 0.28
                grain = (hash_noise(x, y, item_seed + frame_idx * 31) - 0.5) * 0.08
                val = lum * 0.88 + 0.12 + spec + grain
                if shimmer and hash_noise(x // 2, y // 2, item_seed + frame_idx * 97) > 0.84:
                    val = min(1.0, val + 0.24)
                if is_edge(x, y):
                    val *= 0.76
                c = clamp8(val * 255.0)
                out_px[x, y] = (c, c, c, a)
        return out

    if mode == "empty_slot":
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                br, bg, bb = atlas.sample("basalt", x, y, ox, oy)
                rgb = modulate_with_lum((br, bg, bb), lum, floor=0.28, ceil=0.95)
                out_px[x, y] = (rgb[0], rgb[1], rgb[2], a)
        return out

    if mode == "vortex":
        primary = recipe["primary_rgb"]
        secondary = recipe["secondary_rgb"]
        tex_name = recipe["accent_tex"]
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                dx = x - 31.5
                dy = y - 31.5
                ang = math.atan2(dy, dx) + frame_idx * 0.45
                rad = math.sqrt(dx * dx + dy * dy) / 30.0
                swirl = 0.5 + 0.5 * math.sin(ang * 3.0 + rad * 6.0)
                if v < 0.26:
                    # Deep arcane forest-void center
                    br, bg, bb = atlas.sample("basalt", x, y, ox + frame_idx * 2, oy)
                    rgb = (clamp8(br * 0.45 + 10), clamp8(bg * 0.42 + 8), clamp8(bb * 0.55 + 18))
                else:
                    target = blend_rgb(primary, secondary, swirl * 0.65 + (0.25 if s < 0.2 else 0.0))
                    rgb = map_crystal(
                        atlas, tex_name, target, x, y, v,
                        ox + frame_idx * 3, oy + frame_idx * 2,
                        item_seed + frame_idx * 17, glow=1.22,
                    )
                if is_edge(x, y):
                    rgb = blend_rgb(rgb, BASALT_OUTLINE, 0.42)
                out_px[x, y] = (rgb[0], rgb[1], rgb[2], a)
        return out

    if mode == "crystal_body":
        tex_name = recipe["accent_tex"]
        accent_rgb = recipe["accent_rgb"]
        moss_amt = recipe.get("moss", 0.15)
        outline_rgb = recipe.get("outline", OAK_OUTLINE)
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                _, _, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                rgb = map_crystal(atlas, tex_name, accent_rgb, x, y, v, ox, oy, item_seed, glow=1.08)
                # Optional mossy cradle along bottom/top edges
                if moss_amt > 0 and is_top_exposed(x, y):
                    mn = smooth_noise(x, y, item_seed + 55, scale=4.5)
                    if mn > (1.0 - moss_amt * 1.15):
                        moss_col = blend_rgb(MOSS_DARK, MOSS_BRIGHT, min(1.0, (mn - 0.45) * 2.2))
                        rgb = blend_rgb(rgb, moss_col, 0.72)
                if is_edge(x, y):
                    rgb = blend_rgb(rgb, outline_rgb, 0.48)
                out_px[x, y] = (rgb[0], rgb[1], rgb[2], a)
        return out

    if mode == "tool":
        blade_tex = recipe["blade_tex"]
        blade_rgb = recipe["blade_rgb"]
        moss_amt = recipe.get("moss", 0.35)
        glow = recipe.get("glow", 1.12)
        staff_shaft = recipe.get("staff_shaft", False)
        for y in range(RES):
            for x in range(RES):
                r, g, b, a = src_px[x, y]
                if a == 0:
                    continue
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                # Detect wooden handle vs crystal head/blade
                is_handle = (0.04 <= h <= 0.15 and s > 0.24 and v < 0.75) or (
                    # Lower-left diagonal handle heuristic for darker shaft pixels
                    (x < 34 and y > 28) and s < 0.22 and v < 0.48
                ) or (staff_shaft and (x < 36 and y > 28))
                if is_handle:
                    wr, wg, wb = atlas.sample("wood", x, y, ox, oy)
                    rgb = modulate_with_lum((wr, wg, wb), v, floor=0.36, ceil=1.28)
                    # Wrap lush forest moss vines around handle
                    mn = smooth_noise(x, y, item_seed + 19, scale=3.8)
                    if mn > (1.0 - moss_amt * 0.95):
                        moss_c = blend_rgb(MOSS_DARK, MOSS_BRIGHT, (mn - 0.5) * 2.0)
                        rgb = blend_rgb(rgb, moss_c, 0.68)
                    outline_c = OAK_OUTLINE
                else:
                    # Crystal blade / sparkling staff head
                    rgb = map_crystal(
                        atlas, blade_tex, blade_rgb, x, y, v,
                        ox + frame_idx * 2, oy + frame_idx * 3,
                        item_seed + frame_idx * 13, glow=glow,
                    )
                    # Add subtle golden-amber accent on fluix blades
                    if blade_tex == "fluix" and smooth_noise(x, y, item_seed + 91, scale=5.0) > 0.68 and v > 0.55:
                        rgb = blend_rgb(rgb, FLUIX_AMBER, 0.42)
                    outline_c = BASALT_OUTLINE
                if is_edge(x, y):
                    rgb = blend_rgb(rgb, outline_c, 0.45)
                out_px[x, y] = (rgb[0], rgb[1], rgb[2], a)
        return out

    # Default: "themed" (Storage cells, processors, presses, cards, wireless, patterns, guide, debug)
    body_tex = recipe.get("body", "wood")
    accent_tex = recipe.get("accent_tex", "quartz")
    accent_rgb = recipe.get("accent_rgb", CERTUS_BRIGHT)
    moss_amt = recipe.get("moss", 0.30)
    outline_rgb = recipe.get("outline", OAK_OUTLINE)
    preserve_hue = recipe.get("preserve_hue", False)
    glow = recipe.get("glow", 1.10)
    force_accent_v = recipe.get("force_accent_v", None)
    min_accent_v = recipe.get("min_accent_v", 0.24)

    for y in range(RES):
        for x in range(RES):
            r, g, b, a = src_px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)

            is_accent = (s >= 0.24 and v >= min_accent_v) or (force_accent_v is not None and v >= force_accent_v)
            # Treat very bright pure highlights on glowing items as crystal core
            if not is_accent and v > 0.86 and not is_edge(x, y):
                is_accent = True

            if is_accent:
                if accent_rgb == "prism":
                    # Creative cell: harmonious Sylvan prism cycling emerald -> aqua -> gold -> amethyst
                    phase = ((x + y) / 64.0) % 1.0
                    if phase < 0.33:
                        target = blend_rgb(CERTUS_BRIGHT, FLUIX_AMBER, phase * 3.0)
                    elif phase < 0.66:
                        target = blend_rgb(FLUIX_AMBER, FLUIX_AMETHYST, (phase - 0.33) * 3.0)
                    else:
                        target = blend_rgb(FLUIX_AMETHYST, CERTUS_BRIGHT, (phase - 0.66) * 3.0)
                elif preserve_hue and s >= 0.24:
                    target = map_sylvan_rune_color(h, s, v)
                else:
                    target = accent_rgb
                rgb = map_crystal(
                    atlas, accent_tex, target, x, y, v,
                    ox + frame_idx * 4, oy + frame_idx * 2,
                    item_seed + frame_idx * 23, glow=glow,
                )
            else:
                # Structural body: Nano Banana dark weathered oak or mossy basalt
                br, bg, bb = atlas.sample(body_tex, x, y, ox, oy)
                rgb = modulate_with_lum((br, bg, bb), v, floor=0.30, ceil=1.34)
                # Organic forest moss clinging to upper/outer crevices of body
                if moss_amt > 0.0:
                    mn = smooth_noise(x, y, item_seed + 41, scale=4.5)
                    top_boost = 0.22 if is_top_exposed(x, y) else 0.0
                    if mn + top_boost > (1.0 - moss_amt * 0.85):
                        moss_col = blend_rgb(MOSS_DARK, MOSS_BRIGHT, min(1.0, max(0.0, (mn - 0.35) * 1.6)))
                        rgb = blend_rgb(rgb, moss_col, 0.55 if top_boost > 0 else 0.35)

            # Crisp 1px Sylvan pixel-art border along silhouette
            if is_edge(x, y):
                rgb = blend_rgb(rgb, outline_rgb, 0.50 if not is_accent else 0.32)

            out_px[x, y] = (rgb[0], rgb[1], rgb[2], a)

    return out


def process_item_png(rel_path: Path, atlas: SourceAtlas) -> tuple[int, int]:
    """Process one reference item PNG (static or vertical animation strip) -> 64x(64*N)."""
    ref_file = REF_DIR / rel_path
    out_file = OUT_DIR / rel_path
    rel_str = rel_path.as_posix()

    ref_img = Image.open(ref_file).convert("RGBA")
    rw, rh = ref_img.size
    if rh % rw != 0:
        raise ValueError(f"Unexpected non-square/non-strip aspect ratio for {rel_str}: {rw}x{rh}")

    num_frames = rh // rw
    recipe = classify_item(rel_str)
    item_seed = int(hashlib.sha256(rel_str.encode("utf-8")).hexdigest()[:8], 16)

    out_strip = Image.new("RGBA", (RES, RES * num_frames), (0, 0, 0, 0))
    for f_idx in range(num_frames):
        frame = ref_img.crop((0, f_idx * rw, rw, (f_idx + 1) * rw))
        rendered = render_frame(frame, recipe, atlas, item_seed, frame_idx=f_idx)
        out_strip.paste(rendered, (0, f_idx * RES))

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_strip.save(out_file, format="PNG", optimize=True)
    return out_strip.size


def main() -> None:
    if not REF_DIR.exists():
        raise SystemExit(f"Reference directory not found: {REF_DIR}")

    atlas = SourceAtlas()
    png_count = 0
    mcmeta_count = 0

    for ref_png in sorted(REF_DIR.rglob("*.png")):
        rel = ref_png.relative_to(REF_DIR)
        rel_str = rel.as_posix()
        if rel_str in SKIP_EXISTING_FILES:
            continue
        process_item_png(rel, atlas)
        png_count += 1

    for ref_mc in sorted(REF_DIR.rglob("*.mcmeta")):
        rel = ref_mc.relative_to(REF_DIR)
        rel_str = rel.as_posix()
        if rel_str in SKIP_EXISTING_FILES:
            continue
        # Validate JSON and copy cleanly
        data = json.loads(ref_mc.read_text(encoding="utf-8"))
        out_mc = OUT_DIR / rel
        out_mc.parent.mkdir(parents=True, exist_ok=True)
        out_mc.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        mcmeta_count += 1

    print(f"Generated {png_count} PNGs and {mcmeta_count} .mcmeta files in {OUT_DIR}")


if __name__ == "__main__":
    main()
