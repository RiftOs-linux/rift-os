# Rift OS - Icon & UI Spec (visual only)

Scope: visual redesign only. No kernel, bootloader, installer logic, Wine, Proton or system behaviour is touched. App names and functionality stay the same.

## Style
- Windows 11 polish, dark neumorphism, rounded shapes, soft shadows
- **Neutral grays only, no colored gradients.**

## Palette
| Role | Hex |
|---|---|
| Primary light | #f5f5f5 |
| Main dark | #1d1d1d |
| Secondary | #252525 |
| Surface | #2a2a2a |
| Accent (subtle) | #3a3a3a |
| Muted text | #8E8E8E |

## Icon construction
- Canvas 512x512, transparent. Tile 400x400 at 56px padding (room for shadows), radius 96.
- Tile gradient #303030 to #1f1f1f (vertical-diagonal, neutral).
- Glyph gradient #FFFFFF to #c8c8c8, secondary #d9d9d9 to #9c9c9c, glyph area roughly 140-372px.
- Neumorphic shadows: dark x12 y14 blur 22 black 62%; light x-8 y-8 blur 18 #f5f5f5 8%.
- Exports: PNG 512 and 256, SVG (scalable).

## Typography
Segoe UI Variable (preferred), Inter (alternative).

## Files
icons/svg, icons/png/512, icons/png/256, previews/icon_grid_preview.png, icon_inventory.csv, palette.json
