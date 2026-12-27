# Sylvan AE2 — Waldmagie (64x64 Resource Pack)

Ein **Waldmagie-Resource-Pack (64x64)** für **Applied Energistics 2 (AE2)** auf **Minecraft 26.x** (`main`-Branch).

![Texture Showcase](preview_showcase.png)

## Stil & Thema: Uralter Mooswald

Statt kühler Sci-Fi-Technik verwandelt **Sylvan AE2** die Maschinen, Kristalle und Leitungen von Applied Energistics 2 in uralte druidische Holz- und Moosstein-Artefakte:

- **Gehäuse & Maschinen:** Verwitterte dunkle Eichenbalken, sattes Waldmoos und eingeschnitzte Runen.
- **ME Controller & Säulen:** Uralte Runensteine mit animierten, sanft pulsierenden Smaragd-, Türkis-, Amethyst- und Bernstein-Runen (12-Frame-Animation).
- **Sky Stone & Ruinenziegel:** Dunkler Waldbasalt mit Moosfugen und Flechten.
- **Certus Quartz & Fluix:** Leuchtende Wald-Aquamarin-Kristalle und pulsierende Amethyst-Gold-Manakristalle (inkl. animierter `.mcmeta`-Texturen).
- **ME-Kabel (alle 5 Stufen × 17 Farben):** Verwobene Moosranken und dunkle Holzrinde mit leuchtenden, farbcodierten Kristalladern.
- **Terminals:** Geschnitzter Moos-Eichenrahmen mit dunklem Wahrsage-Obsidianglas und farblich einfärbbaren Runen-Overlays (`tintindex`-kompatibel).

## Enthaltene Texturen (Kern-Set — 148 Texturen + 11 Animationen)

- `pack.mcmeta` (Minecraft 26.1 – 26.4+, `min_format: 84`, `max_format: 120`) & `pack.png` (256x256)
- **Generische Maschinengehäuse:** `block/generics/{side,top,bottom,front,back}.png`
- **ME Controller:** Basis, Powered, Conflict, 12-Frame `lights` + `.mcmeta`, Säulen-Varianten & Innenflächen
- **ME Drive:** `drive_front`, Innenraum & `drive_cells`
- **Kernmaschinen:** `energy_acceptor`, `inscriber`, `inscriber_inside`, `charger`
- **Sky Stone:** `sky_stone_block`, `sky_stone_brick`, `sky_stone_small_brick`
- **Certus Quartz & Fluix Blöcke:** Connected-Texture-Varianten, `quartz_bricks`, `small/medium/large_quartz_bud`, `quartz_cluster`, animierter `fluix_block`
- **Kristall-Items:** `certus_quartz_crystal`, animierter `certus_quartz_crystal_charged`, `certus_quartz_dust`, animierte `fluix_crystal`, `fluix_dust`, `fluix_pearl`
- **Terminals:** `monitor_{front,sides,sides_status,back}` + `terminal`, `crafting_terminal`, `pattern_encoding_terminal` (`bright`/`medium`/`dark`)
- **ME-Kabel:** Alle 17 Farben für `glass`, `covered`, `smart`, `dense_covered` und `dense_smart`

## Installation in Minecraft

1. Lade [`dist/Sylvan-AE2-Waldmagie-64x-MC26.zip`](dist/Sylvan-AE2-Waldmagie-64x-MC26.zip) herunter (oder nutze dieses Repository direkt als Ordner).
2. Kopiere die ZIP-Datei in deinen Ordner `.minecraft/resourcepacks/`.
3. Aktiviere **Sylvan AE2 - Waldmagie (64x64)** im Minecraft-Menü unter *Optionen → Ressourcenpakete*.

## Selbst bauen / erweitern

Die Quelldateien aus Nano Banana liegen in `sources/`. Mit dem Build-Skript lässt sich das komplette Pack inklusive ZIP jederzeit neu generieren:

```bash
python3 scripts/build_pack.py
```
