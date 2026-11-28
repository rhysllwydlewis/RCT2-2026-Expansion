# RCT2 2026 Expansion - custom content

Custom objects and game logic for OpenRCT2, kept in this fork so they can grow over time.

| Folder | What it holds |
|---|---|
| `dist/` | Ready to install `.parkobj` files. Copy into OpenRCT2's custom content `object` folder. |
| `plugin/` | `rhys-play-centre.js` game logic (copy into the `plugin` folder) plus a test harness. |
| `objects/custom/ride/` | Source for each object: `object.json` and the PNG sprites. |
| `tools/` | `make_sprites.py`, which draws the sprites, and the RCT2 palette it snaps to. |

## Current objects

- **Indoor Play Centre** (`rhys.ride.play_centre`): 3x3 building, Crooked House ride type, custom art.
- **Munchkin Munch Kiosk** (`rhys.ride.munchkin_kiosk`): 1x1 stall selling fruit juice and cookies.

![preview](preview.png)

## Install

1. Title screen > red toolbox button > "Open custom content folder".
2. Put the `.parkobj` files from `dist/` in `object/` and `rhys-play-centre.js` in `plugin/`.
3. In the object selection window, tick the new rides, then build.

## Rebuild the objects

The `.parkobj` files are built with the OpenRCT2 objects repo build script (`gxc` image compiler needed).
Edit sprites with `python3 -I custom-content/tools/make_sprites.py custom-content/objects`.
