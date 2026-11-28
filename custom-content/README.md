# RCT2 2026 Expansion - custom content

Custom objects and game logic for OpenRCT2, kept in this fork so they can grow over time.

| Folder | What it holds |
|---|---|
| `dist/` | Ready to install `.parkobj` files. Copy into OpenRCT2's custom content `object` folder. |
| `plugin/` | `rct2-2026-expansion.js` game logic (copy into the `plugin` folder) plus a test harness. |
| `objects/custom/ride/` | Source for each object: `object.json` and the PNG sprites. |
| `tools/` | `make_sprites.py`, `make_2026.py` and `make_thrills.py` (with the `raytrace.py` ray caster) draw the sprites. |

## Objects

| Object | Type | What it does |
|---|---|---|
| Indoor Play Centre (`rhys.ride.play_centre`) | 3x3 building | Gentle, exciting family ride; guests inside get happy and hungry |
| Munchkin Munch Kiosk (`rhys.ride.munchkin_kiosk`) | food stall | Fruit juice + cookies, "munchkin meal" bonus for both bought in a row |
| VR & Esports Arcade (`rhys.ride.esports_arcade`) | 3x3 building | Exciting, slightly nauseating VR; packed floors cheer louder |
| Bubble Tea Stall (`rhys.ride.bubble_tea`) | drink stall | Iced tea + soy milk tea; happy, buzzing, needs the loo |
| Flat White Coffee Van (`rhys.ride.flat_white_van`) | drink stall | Coffee + doughnuts; caffeine energy, combo bonus for both bought in a row |
| Plant-Based Grill (`rhys.ride.plant_grill`) | food stall | Burgers + subs; happier, calmer stomach, fuller |
| Selfie Booth & Style Stall (`rhys.ride.selfie_booth`) | shop | Sunglasses + hats; rides within 10 tiles get +0.20 excitement per booth (max 2) |
| Park App Point (`rhys.ride.app_point`) | info kiosk | Guests nearby recharge energy and happiness |
| Tap & Go Cash Point (`rhys.ride.cash_point`) | cash machine | Tops up guests running low on cash; the park earns a small fee |
| Hologram Dome 4D (`rhys.ride.hologram_dome`) | 3x3 thrill | 4D motion-seat cinema: exc 7.80, int 5.20, nausea 1.80 |
| Neon Cirque Arena (`rhys.ride.neon_cirque`) | 3x3 thrill | Big-top spectacle: exc 6.90, int 3.30; happiest crowd |
| Scream Factory (`rhys.ride.scream_factory`) | 3x3 thrill | Haunted brick factory: exc 8.20, int 6.80, nausea 1.60 |

Build all three thrill buildings and each one gets +0.40 excitement per other one (the thrill hub, max +0.80).

![preview](preview.png)

![thrills](preview_thrills.png)

## Install

1. Title screen > red toolbox button > "Open custom content folder".
2. Put the `.parkobj` files from `dist/` in `object/` and `rct2-2026-expansion.js` in `plugin/`.
   If you installed the earlier `rhys-play-centre.js`, delete it: the new plugin replaces it.
3. In the Scenario Editor object selection window, tick the new rides and stalls, add them to the invention list, then play.

## Rebuild the objects

The `.parkobj` files are built with the OpenRCT2 objects repo build script (`gxc` image compiler needed).
Redraw the sprites with:

    python3 -I custom-content/tools/make_sprites.py custom-content/objects   # play centre + munchkin kiosk
    python3 -I custom-content/tools/make_thrills.py custom-content/objects   # dome, cirque, scream factory (needs numpy)
    python3 -I custom-content/tools/make_2026.py custom-content/objects      # the seven 2026 objects

Not yet tested in the game itself: feedback on how things look and behave is welcome.
