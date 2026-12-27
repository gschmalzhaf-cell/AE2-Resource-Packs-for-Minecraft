#!/usr/bin/env python3
"""
Sylvan AE2 (Uralter Mooswald) — GUI Texture Generator for Applied Energistics 2 (MC 26.x).

Transforms all 296 official AE2 GUI textures (`gui/**` and `guis/**`) and copies all 23
`.mcmeta` sprite definitions verbatim into the warm carved dark oak, aged forest parchment,
mossy basalt, and glowing forest-emerald / amber / amethyst aesthetic.

Preserves:
  - EXACT pixel dimensions for every single PNG
  - EXACT slot, button, progress-bar, and tab pixel coordinates
  - EXACT alpha transparency channel of every PNG
  - Verbatim `.mcmeta` nine-slice / scaling metadata
"""

from __future__ import annotations

import colorsys
import json
import shutil
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
REF_ROOT = Path("/tmp/ae2_ref_guis/src/main/resources/assets/ae2/textures")
OUT_ROOT = ROOT / "assets" / "ae2" / "textures"

RGB = tuple[int, int, int]


def hex_rgb(code: str) -> RGB:
    code = code.lstrip("#")
    return (int(code[0:2], 16), int(code[2:4], 16), int(code[4:6], 16))


# ---------------------------------------------------------------------------
# 1. Exact Structural Palette Maps (AE2 Cool Slate -> Sylvan Uralter Mooswald)
# ---------------------------------------------------------------------------

# AE2 Light Mode structural slate -> Warm Aged Forest Parchment & Carved Dark Oak
# Main window background (#CBCCD4 -> #CFC5AC) keeps ~6.3:1 contrast against AE2's #404040 text.
LIGHT_STRUCTURAL: dict[RGB, RGB] = {
    hex_rgb("#413F54"): hex_rgb("#2A1F16"),  # Outer dark border -> deep dark oak bark
    hex_rgb("#4D4D67"): hex_rgb("#3B2D20"),  # Deep border / disabled outline -> aged oak
    hex_rgb("#696D88"): hex_rgb("#5C4A38"),  # Dark bevel / slot top shadow -> carved timber
    hex_rgb("#878FA5"): hex_rgb("#7D6E55"),  # Window bottom bevel / medium shadow -> weathered oak
    hex_rgb("#9A9FB4"): hex_rgb("#988B72"),  # Button fill / text field / recessed slot rim
    hex_rgb("#ADB0C4"): hex_rgb("#ADA086"),  # Recessed slot interior / button highlight
    hex_rgb("#CBCCD4"): hex_rgb("#CFC5AC"),  # Main window fill -> warm aged forest parchment
    hex_rgb("#DEDFE3"): hex_rgb("#DDD4BE"),  # Pale inner fill -> pale birch parchment
    hex_rgb("#F2F2F2"): hex_rgb("#EAE2CE"),  # Bright bevel highlight -> sunlit birch-parchment
}

# AE2 Dark Mode structural slate -> Deep Mossy Dark Oak Timber (high contrast for light text)
DARK_STRUCTURAL: dict[RGB, RGB] = {
    hex_rgb("#0A090E"): hex_rgb("#120D08"),  # Outer dark border -> charred dark oak
    hex_rgb("#0D0D13"): hex_rgb("#18120C"),  # Deep shadow -> deep timber shadow
    hex_rgb("#14151D"): hex_rgb("#211A12"),  # Button bottom / text field shadow -> carved dark oak
    hex_rgb("#1D2029"): hex_rgb("#2A2218"),  # Window bottom bevel -> aged dark oak
    hex_rgb("#242631"): hex_rgb("#332A1F"),  # Button fill / text field -> dark carved timber
    hex_rgb("#2D2F3C"): hex_rgb("#3F3427"),  # Slot interior / button highlight -> recessed wood
    hex_rgb("#42434B"): hex_rgb("#483E31"),  # Main darkmode window fill -> warm mossy timber
    hex_rgb("#595A62"): hex_rgb("#5D5141"),  # Subtle darkmode highlight -> warm bark
    hex_rgb("#8E8E8E"): hex_rgb("#857862"),  # Bright darkmode bevel -> weathered parchment rim
}

# AE2 Sky Stone Window & Slot -> Deep Ancient Mossy Basalt
SKY_STONE_MAP: dict[RGB, RGB] = {
    hex_rgb("#161717"): hex_rgb("#141813"),  # Deep mossy basalt outline
    hex_rgb("#1F2221"): hex_rgb("#1E241C"),  # Dark basalt shadow
    hex_rgb("#2D2F2D"): hex_rgb("#293026"),  # Ancient mossy basalt fill
    hex_rgb("#393E39"): hex_rgb("#3C4B35"),  # Moss-kissed basalt highlight
    hex_rgb("#454D45"): hex_rgb("#4A5E40"),  # Bright mossy basalt rim
}

# AE2 Highlight / Hover / Active Cyan -> Glowing Forest Emerald Magic
CYAN_TO_EMERALD: dict[RGB, RGB] = {
    hex_rgb("#DAFFFF"): hex_rgb("#B8FFD0"),  # Luminous emerald specular
    hex_rgb("#9CD3FF"): hex_rgb("#4CE088"),  # Vibrant forest emerald magic
    hex_rgb("#708CBA"): hex_rgb("#2D7D4E"),  # Deep emerald moss shadow
    hex_rgb("#517497"): hex_rgb("#215C3A"),  # Dark forest emerald accent
}

# Focus variant -> Warm Enchanted Amber-Gold glow (distinct from emerald hover/checked)
CYAN_TO_AMBER: dict[RGB, RGB] = {
    hex_rgb("#DAFFFF"): hex_rgb("#FFE7A3"),  # Bright sunlit amber specular
    hex_rgb("#9CD3FF"): hex_rgb("#F0B244"),  # Warm enchanted amber-gold
    hex_rgb("#708CBA"): hex_rgb("#9E6B24"),  # Deep carved amber shadow
    hex_rgb("#517497"): hex_rgb("#6E4816"),  # Dark bronze-amber accent
}

# AE2 Progress Bar (Fluix purple-pink) -> Sylvan Emerald-to-Amethyst Mana Energy
PROGRESS_BAR_MAP: dict[RGB, RGB] = {
    hex_rgb("#373B72"): hex_rgb("#1E4D36"),  # Deep forest emerald base
    hex_rgb("#6054A6"): hex_rgb("#2E8555"),  # Vibrant forest mana green
    hex_rgb("#915DCD"): hex_rgb("#48C87A"),  # Glowing emerald mana
    hex_rgb("#B06FDD"): hex_rgb("#8E5AD4"),  # Enchanted amethyst shimmer
    hex_rgb("#FF80D7"): hex_rgb("#CA8EFF"),  # Luminous amethyst highlight
}

# Classic Minecraft GUI grays (used in guis/jei.png & gui/sprites/guide/)
CLASSIC_MC_GRAY_MAP: dict[RGB, RGB] = {
    hex_rgb("#373737"): hex_rgb("#3B2D20"),  # Dark slot shadow -> dark oak
    hex_rgb("#545454"): hex_rgb("#524333"),  # Guide dark arrow -> carved timber
    hex_rgb("#8B8B8B"): hex_rgb("#8E816A"),  # Classic slot interior -> warm carved wood
    hex_rgb("#C6C6C6"): hex_rgb("#CFC5AC"),  # Classic panel fill -> warm forest parchment
    hex_rgb("#F2F2F2"): hex_rgb("#EAE2CE"),  # Bright bevel highlight
    hex_rgb("#FFFFFF"): hex_rgb("#F2EAD8"),  # Specular parchment highlight
    hex_rgb("#007AF5"): hex_rgb("#3CE088"),  # Guide entropy cool blue -> forest emerald-mint
}

# Forest moss accent colors for non-stretched nine-slice corners
MOSS_DARK = hex_rgb("#2E4A22")
MOSS_MID = hex_rgb("#4B7234")
MOSS_BRIGHT = hex_rgb("#628E44")
MOSS_GLOW = hex_rgb("#48C87A")

# Combined exact map for structural sprites
FULL_STRUCTURAL_MAP: dict[RGB, RGB] = {
    **LIGHT_STRUCTURAL,
    **DARK_STRUCTURAL,
    **SKY_STONE_MAP,
    **PROGRESS_BAR_MAP,
    **CLASSIC_MC_GRAY_MAP,
}


def remap_icon_color(r: int, g: int, b: int, is_darkmode: bool, is_focus: bool) -> RGB:
    """
    Harmonize non-structural icon pixels into the Sylvan AE2 palette while preserving
    immediate recognizability of status colors (red errors, green active, yellow warnings).
    """
    rgb = (r, g, b)

    # 1. Exact AE2 structural & highlight matches first
    if is_focus and rgb in CYAN_TO_AMBER:
        return CYAN_TO_AMBER[rgb]
    if rgb in CYAN_TO_EMERALD:
        return CYAN_TO_EMERALD[rgb]
    if rgb in LIGHT_STRUCTURAL:
        return LIGHT_STRUCTURAL[rgb]
    if rgb in DARK_STRUCTURAL:
        return DARK_STRUCTURAL[rgb]
    if rgb in SKY_STONE_MAP:
        return SKY_STONE_MAP[rgb]
    if rgb in PROGRESS_BAR_MAP:
        return PROGRESS_BAR_MAP[rgb]

    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    deg = h * 360.0

    # 2. Neutral / low-saturation grays -> gently warm toward forest parchment / oak bark
    if s < 0.14:
        # Keep near-pure white crisp warm-ivory for tintable/bright glyphs
        if v > 0.92:
            nr = min(255, int(r * 1.00))
            ng = min(255, int(g * 0.99))
            nb = min(255, int(b * 0.94))
            return (nr, ng, nb)
        # Warm shadow / mid-gray shift (slight sepia-oak warmth)
        nr = min(255, int(r * 1.04 + 4))
        ng = min(255, int(g * 0.99 + 1))
        nb = max(0, int(b * 0.87 - 2))
        return (nr, ng, nb)

    # 3. Cool tech-blues & cyans (175°..248°) -> Glowing Forest Emerald (145°..156°)
    if 175.0 <= deg <= 248.0:
        # Map 175..248 smoothly into emerald 142..158, keeping luminosity crisp
        t = (deg - 175.0) / (248.0 - 175.0)
        new_h = (142.0 + t * 16.0) / 360.0
        new_s = min(1.0, max(s, 0.45) * 0.95)
        new_v = min(1.0, v * 1.04)
        fr, fg, fb = colorsys.hsv_to_rgb(new_h, new_s, new_v)
        return (int(round(fr * 255)), int(round(fg * 255)), int(round(fb * 255)))

    # 4. Cool indigo / fluix violet (248°..295°) -> Rich Enchanted Amethyst (#A966E8 family)
    if 248.0 < deg <= 295.0:
        new_h = (272.0 + (deg - 270.0) * 0.35) / 360.0
        new_s = min(1.0, s * 1.05)
        new_v = min(1.0, v * 1.03)
        fr, fg, fb = colorsys.hsv_to_rgb(new_h % 1.0, new_s, new_v)
        return (int(round(fr * 255)), int(round(fg * 255)), int(round(fb * 255)))

    # 5. Red, Orange, Yellow, Green, Magenta status colors -> preserve recognizability!
    # Apply only a tiny organic warmth harmonization for greens so they match forest moss.
    if 85.0 <= deg <= 165.0:
        new_h = (deg * 0.85 + 135.0 * 0.15) / 360.0
        fr, fg, fb = colorsys.hsv_to_rgb(new_h, s, v)
        return (int(round(fr * 255)), int(round(fg * 255)), int(round(fb * 255)))

    return rgb


def apply_moss_accents(img: Image.Image, rel_posix: str) -> None:
    """
    Add subtle, pixel-accurate forest moss accents strictly inside non-stretched corner
    regions of nine-slice structural sprites (never changing alpha or dimensions).
    """
    px = img.load()
    w, h = img.size

    def set_if_opaque(x: int, y: int, color: RGB) -> None:
        if 0 <= x < w and 0 <= y < h:
            r, g, b, a = px[x, y]
            if a > 0:
                px[x, y] = (color[0], color[1], color[2], a)

    # Main AE2 windows (16x16, 9-slice border: left=2, top=2, right=2, bottom=4)
    if rel_posix == "gui/sprites/window.png":
        # Subtle mossy accents on the 4 corner bevels (never touching the stretched center)
        set_if_opaque(0, 0, MOSS_DARK)
        set_if_opaque(1, 0, MOSS_MID)
        set_if_opaque(0, 1, MOSS_MID)
        set_if_opaque(1, 1, MOSS_BRIGHT)

        set_if_opaque(w - 1, 0, MOSS_DARK)
        set_if_opaque(w - 2, 0, MOSS_MID)
        set_if_opaque(w - 1, 1, MOSS_MID)

        set_if_opaque(0, h - 1, MOSS_DARK)
        set_if_opaque(0, h - 2, MOSS_MID)
        set_if_opaque(1, h - 2, MOSS_MID)

        set_if_opaque(w - 1, h - 1, MOSS_DARK)
        set_if_opaque(w - 2, h - 2, MOSS_MID)

    elif rel_posix == "gui/sprites/window_darkmode.png":
        set_if_opaque(0, 0, MOSS_DARK)
        set_if_opaque(1, 0, MOSS_DARK)
        set_if_opaque(0, 1, MOSS_MID)
        set_if_opaque(1, 1, MOSS_MID)

        set_if_opaque(w - 1, 0, MOSS_DARK)
        set_if_opaque(w - 1, 1, MOSS_MID)

        set_if_opaque(0, h - 2, MOSS_DARK)
        set_if_opaque(1, h - 2, MOSS_MID)
        set_if_opaque(w - 2, h - 2, MOSS_DARK)

    # Sky stone window (16x16, 9-slice border: 4,4,4,4) -> mossy basalt with tiny emerald fleck
    elif rel_posix == "gui/sprites/sky_stone_window.png":
        set_if_opaque(2, 1, MOSS_MID)
        set_if_opaque(1, 2, MOSS_MID)
        set_if_opaque(2, 2, MOSS_BRIGHT)
        set_if_opaque(3, 2, MOSS_GLOW)

        set_if_opaque(w - 3, 2, MOSS_MID)
        set_if_opaque(2, h - 3, MOSS_MID)
        set_if_opaque(w - 3, h - 3, MOSS_DARK)

    # Standard buttons (200x20, 9-slice border: left=3, top=3, right=3, bottom=5)
    elif rel_posix in ("gui/sprites/button.png", "gui/sprites/button_darkmode.png"):
        c_edge = MOSS_MID if "darkmode" not in rel_posix else MOSS_DARK
        c_hi = MOSS_BRIGHT if "darkmode" not in rel_posix else MOSS_MID
        set_if_opaque(1, 1, c_hi)
        set_if_opaque(2, 1, c_edge)
        set_if_opaque(1, 2, c_edge)
        set_if_opaque(w - 2, 1, c_edge)
        set_if_opaque(1, h - 3, c_edge)
        set_if_opaque(w - 2, h - 3, c_edge)

    # Toolbar & tab buttons (fixed-size small buttons) -> single subtle corner moss pixel
    elif rel_posix in (
        "gui/sprites/icon/toolbar_button_background.png",
        "gui/sprites/icon/toolbar_button_background_darkmode.png",
        "gui/sprites/icon/tab_button_background.png",
        "gui/sprites/icon/tab_button_background_darkmode.png",
    ):
        c_moss = MOSS_MID if "darkmode" not in rel_posix else MOSS_DARK
        set_if_opaque(1, 1, c_moss)
        set_if_opaque(w - 2, h - 3, c_moss)

    # Focused text fields -> crisp glowing forest emerald border so focus is unmistakable
    elif rel_posix in (
        "gui/sprites/text_field_focused.png",
        "gui/sprites/text_field_focused_darkmode.png",
    ):
        focus_edge = hex_rgb("#48D984") if "darkmode" not in rel_posix else hex_rgb("#3CC476")
        for x in range(w):
            set_if_opaque(x, 0, focus_edge)
            set_if_opaque(x, h - 1, focus_edge)
        for y in range(h):
            set_if_opaque(0, y, focus_edge)
            set_if_opaque(w - 1, y, focus_edge)


def transform_png(src_path: Path, dst_path: Path, rel_posix: str) -> None:
    """Transform a single AE2 GUI PNG into Sylvan AE2 style while preserving dimensions & alpha."""
    orig = Image.open(src_path)
    orig_mode = orig.mode
    img = orig.convert("RGBA")
    w, h = img.size

    is_darkmode = "darkmode" in rel_posix
    is_focus = "focus" in rel_posix and "text_field" not in rel_posix
    is_icon = rel_posix.startswith("gui/sprites/icon/")
    is_structural_icon = is_icon and (
        "toolbar_button_background" in rel_posix
        or "tab_button_background" in rel_posix
        or "horizontal_tab" in rel_posix
        or "slot_background" in rel_posix
        or "/background_" in rel_posix
    )

    px = img.load()

    if is_icon and not is_structural_icon:
        # Action / mode / status icon: preserve status hues, warm neutrals, shift tech blues
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                nr, ng, nb = remap_icon_color(r, g, b, is_darkmode=is_darkmode, is_focus=is_focus)
                px[x, y] = (nr, ng, nb, a)
    else:
        # Structural UI sprite, background panel, checkbox, guide, or guis/jei.png
        accent_map = CYAN_TO_AMBER if is_focus else CYAN_TO_EMERALD
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                rgb = (r, g, b)
                if rgb in accent_map:
                    nr, ng, nb = accent_map[rgb]
                elif rgb in FULL_STRUCTURAL_MAP:
                    nr, ng, nb = FULL_STRUCTURAL_MAP[rgb]
                else:
                    # Fallback for any unmapped pixel (e.g. fire flames, redstone accents, JEI icons)
                    nr, ng, nb = remap_icon_color(r, g, b, is_darkmode=is_darkmode, is_focus=is_focus)
                px[x, y] = (nr, ng, nb, a)

    # Apply subtle mossy corner accents to nine-slice structural sprites
    apply_moss_accents(img, rel_posix)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    # Preserve RGB mode if original was opaque RGB (e.g. big_scroller.png)
    if orig_mode == "RGB":
        img.convert("RGB").save(dst_path, format="PNG", optimize=True)
    else:
        img.save(dst_path, format="PNG", optimize=True)


def generate_all() -> tuple[int, int]:
    if not REF_ROOT.exists():
        print(f"ERROR: Reference directory not found: {REF_ROOT}", file=sys.stderr)
        sys.exit(1)

    png_count = 0
    mcmeta_count = 0

    for sub in ("gui", "guis"):
        src_base = REF_ROOT / sub
        if not src_base.exists():
            continue
        for src_path in sorted(src_base.rglob("*")):
            if not src_path.is_file():
                continue
            rel = src_path.relative_to(REF_ROOT)
            rel_posix = rel.as_posix()
            dst_path = OUT_ROOT / rel

            if src_path.suffix == ".png":
                transform_png(src_path, dst_path, rel_posix)
                png_count += 1
            elif src_path.suffix == ".mcmeta":
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_path, dst_path)
                mcmeta_count += 1

    return png_count, mcmeta_count


def verify_all() -> tuple[int, int, list[str]]:
    """Verify 100% file parity, exact dimensions, exact alpha masks, and valid .mcmeta JSON."""
    errors: list[str] = []
    png_ok = 0
    mcmeta_ok = 0

    for sub in ("gui", "guis"):
        src_base = REF_ROOT / sub
        for src_path in sorted(src_base.rglob("*")):
            if not src_path.is_file():
                continue
            rel = src_path.relative_to(REF_ROOT)
            dst_path = OUT_ROOT / rel

            if not dst_path.exists():
                errors.append(f"MISSING: {rel}")
                continue

            if src_path.suffix == ".png":
                try:
                    with Image.open(src_path) as s_im, Image.open(dst_path) as d_im:
                        if s_im.size != d_im.size:
                            errors.append(f"SIZE MISMATCH {rel}: {d_im.size} != {s_im.size}")
                            continue
                        # Verify exact alpha transparency preservation
                        s_alpha = s_im.convert("RGBA").getchannel("A").tobytes()
                        d_alpha = d_im.convert("RGBA").getchannel("A").tobytes()
                        if s_alpha != d_alpha:
                            errors.append(f"ALPHA MISMATCH {rel}")
                            continue
                    png_ok += 1
                except Exception as exc:
                    errors.append(f"PNG ERROR {rel}: {exc}")
            elif src_path.suffix == ".mcmeta":
                try:
                    src_bytes = src_path.read_bytes()
                    dst_bytes = dst_path.read_bytes()
                    if src_bytes != dst_bytes:
                        errors.append(f"MCMETA MISMATCH {rel}")
                        continue
                    json.loads(dst_bytes.decode("utf-8"))
                    mcmeta_ok += 1
                except Exception as exc:
                    errors.append(f"MCMETA ERROR {rel}: {exc}")

    return png_ok, mcmeta_ok, errors


def main() -> None:
    print("Generating Sylvan AE2 (Uralter Mooswald) GUI textures...")
    png_count, mcmeta_count = generate_all()
    print(f"Generated {png_count} PNGs and {mcmeta_count} .mcmeta files.")

    png_ok, mcmeta_ok, errors = verify_all()
    if errors:
        print(f"VERIFICATION FAILED ({len(errors)} errors):", file=sys.stderr)
        for err in errors[:20]:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    print(f"VERIFICATION PASSED: {png_ok} PNGs (exact size & alpha), {mcmeta_ok} .mcmeta files (valid JSON, exact match).")


if __name__ == "__main__":
    main()
