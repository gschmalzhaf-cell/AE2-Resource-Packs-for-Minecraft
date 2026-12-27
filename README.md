# Sylvan AE2 — Waldmagie (64x64 Resource Pack)

Ein **Waldmagie-Resource-Pack (64x64)** für **Applied Energistics 2 (AE2)** auf **Minecraft 26.x** (`main`-Branch).

![Core Texture Showcase](preview_showcase.png)

![Expanded AE2 26.x Texture & GUI Showcase](preview_expanded.png)

## Stil & Thema: Uralter Mooswald

Statt kühler Sci-Fi-Technik verwandelt **Sylvan AE2** sämtliche Maschinen, Blöcke, Kristalle, Werkzeuge, Kabel, Teile und Benutzeroberflächen von Applied Energistics 2 in uralte druidische Holz-, Pergament- und Moosstein-Artefakte:

- **Gehäuse & Maschinen:** Verwitterte dunkle Eichenbalken, sattes Waldmoos und eingeschnitzte Runen.
- **ME Controller & Säulen:** Uralte Runensteine mit animierten, sanft pulsierenden Smaragd-, Türkis-, Amethyst- und Bernstein-Runen (12-Frame-Animation).
- **Sky Stone & Ruinenziegel:** Dunkler Waldbasalt mit Moosfugen und Flechten.
- **Certus Quartz & Fluix:** Leuchtende Wald-Aquamarin-Kristalle und pulsierende Amethyst-Gold-Manakristalle (inkl. animierter `.mcmeta`-Texturen).
- **ME-Kabel (alle 5 Stufen × 17 Farben):** Verwobene Moosranken und dunkle Holzrinde mit leuchtenden, farbcodierten Kristalladern.
- **Terminals & Teile:** Geschnitzter Moos-Eichenrahmen mit dunklem Wahrsage-Obsidianglas, Import-/Export-Bussen, P2P-Tunneln und farblich einfärbbaren Runen-Overlays (`tintindex`-kompatibel).
- **GUIs & Sprites (Light & Dark Mode):** Warmes, gealtertes Waldpergament und geschnitzte dunkle Eiche mit Moos-Akzenten sowie Smaragd-/Bernstein-/Amethyst-Statusindikatoren — pixelgenau an die originalen AE2-Koordinaten angepasst.

## Vollständige Abdeckung — 100 % AE2 26.x (922 / 922 Dateien)

Alle **922 Textur- und Metadatendateien** des offiziellen `AppliedEnergistics/Applied-Energistics-2` `main`-Branch sind vollständig enthalten (**862 PNG-Texturen + 60 `.mcmeta`-Dateien**, 0 fehlend):

| Bereich | PNGs | `.mcmeta` | Gesamt | Inhalt |
| :--- | ---: | ---: | ---: | :--- |
| `block/` | 207 | 24 | 231 | Controller, Drive, Crafting-Einheiten, Molecular Assembler, Quantum Ring, Spatial IO, Sky Stone, Certus/Fluix-Blöcke, Energiezellen u. v. m. |
| `item/` | 130 | 10 | 140 | Alle Speicherzellen (1k–256k, Item/Fluid/Spatial), Prozessoren, Werkzeuge, Karten, Kristalle, Stäube, Muster & Upgrades |
| `part/` | 222 | 2 | 224 | Alle 85 ME-Kabel (5 Stufen × 17 Farben), Terminals, Import-/Export-/Storage-Busse, P2P-Tunnel, Level Emitter, Quartz Fiber & Monitore |
| `gui/` & `guis/` | 296 | 23 | 319 | Komplette AE2-26.x-GUI-Sprites (Light & Dark Mode), Buttons, Tabs, Fortschrittsbalken, Icons & JEI-Sheet (exakte Original-Dimensionen) |
| `entity/` | 2 | 0 | 2 | Entity-Texturen (z. B. Chest/Spatial) |
| `particle/` | 2 | 1 | 3 | Partikel-Effekte inkl. Animation |
| `patchouli/` | 2 | 0 | 2 | Guidebook-/Patchouli-Grafiken |
| `white.png` | 1 | 0 | 1 | 1×1-Referenztextur (`#FFFFFF`) |
| **Gesamt** | **862** | **60** | **922** | **+ `pack.mcmeta` (MC 26.1 – 26.4+, `min_format: 84`, `max_format: 120`) & `pack.png` (256×256)** |

## Installation in Minecraft

1. Lade [`dist/Sylvan-AE2-Waldmagie-64x-MC26.zip`](dist/Sylvan-AE2-Waldmagie-64x-MC26.zip) herunter (oder nutze dieses Repository direkt als Ordner).
2. Kopiere die ZIP-Datei in deinen Ordner `.minecraft/resourcepacks/`.
3. Aktiviere **Sylvan AE2 - Waldmagie (64x64)** im Minecraft-Menü unter *Optionen → Ressourcenpakete*.

## Selbst bauen / erweitern

Die Nano-Banana-Quelltexturen liegen in `sources/`. Um das komplette 100%-Pack inklusive ZIP in der richtigen Reihenfolge neu zu generieren, führe zuerst das Kern-Skript und anschließend die vier Bereichs-Generatoren aus, gefolgt vom ZIP-Packaging:

```bash
# 1. Kern-Texturen (Nano Banana Basis-Maschinen, Kabel, Terminals, Kristalle, pack.mcmeta, pack.png)
python3 scripts/build_pack.py

# 2. Vollständige AE2-26.x-Abdeckung generieren (überschreibt keine Kern-Texturen aus Schritt 1)
python3 scripts/gen_blocks.py
python3 scripts/gen_items.py
python3 scripts/gen_parts.py
python3 scripts/gen_guis.py

# 3. Release-ZIP mit allen 922 Textur-/mcmeta-Dateien + pack.mcmeta + pack.png neu packen
python3 -c "import sys; sys.path.insert(0, 'scripts'); import build_pack; print(build_pack.build_zip())"
```
