# RCT2 2026 Expansion - custom content

Custom objects and game logic for OpenRCT2, kept in this fork so they can grow over time.

| Folder | What it holds |
|---|---|
| `dist/` | Ready to install `.parkobj` files. Copy into OpenRCT2's custom content `object` folder. |
| `plugin/` | `rct2-2026-expansion.js` game logic (copy into the `plugin` folder) plus a test harness. |
| `objects/custom/ride/` | Source for each object: `object.json` and the PNG sprites. |
| `tools/` | `make_sprites.py`, `make_2026.py`, `make_thrills.py`, `make_landmarks.py` (with the `raytrace.py` ray caster) draw the sprites; `make_coasters.py` writes the coaster objects. |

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
| Golden Pyramid Experience (`rhys.ride.golden_pyramid`) | 3x3 landmark | Glass pyramid, sphinx, light beam: exc 7.40, int 2.80 |
| Paris Tower Walk (`rhys.ride.paris_tower`) | 3x3 landmark | Curved iron-lattice tower replica: exc 8.00, int 3.00 |
| Roadside Inn (`rhys.ride.roadside_inn`) | 3x3 hotel | Budget rooms; a guest arrives every 30 s with less cash |
| Grand Skyline Hotel (`rhys.ride.grand_hotel`) | 3x3 hotel | Tower hotel; arrivals every 25 s |
| Palm Bay Resort (`rhys.ride.palm_bay_resort`) | 3x3 hotel | Pool and tiki bar; the happiest rest; arrivals every 25 s |
| Castle Keep Hotel (`rhys.ride.castle_keep`) | 3x3 hotel | Themed castle; arrivals every 25 s |
| Orbit Sky Hotel (`rhys.ride.orbit_sky`) | 3x3 hotel | Luxury saucer tower; arrivals every 20 s with the most cash |
| Hollywood Star Hotel (`rhys.ride.star_hotel`) | 3x3 hotel | Art-deco tower with red carpet and searchlights; arrivals every 22 s, 150% cash |
| Westminster Clock Tower (`rhys.ride.clock_tower`) | 3x3 landmark | Gothic clock tower beside a parliament hall |
| Roman Colosseum Arena (`rhys.ride.colosseum`) | 3x3 landmark | Ruined ring of arches around a sand arena |
| Lady Liberty Statue (`rhys.ride.liberty_statue`) | 3x3 landmark | Patina statue on a fort pedestal, harbour island |
| Harbour Opera House (`rhys.ride.opera_house`) | 3x3 landmark | White sails on a harbour podium |
| Apex Hypercoaster (`rhys.ride.apex_hyper`) | coaster | Hypercoaster track, lighter 10-car trains, taller hills, neon colours |
| Volt LIM Launch Coaster (`rhys.ride.volt_launch`) | coaster | LIM launched track, intense, neon colours |

Build all three thrill buildings and each one gets +0.40 excitement per other one (the thrill hub, max +0.80). Both landmarks together give +0.50 each (world tour). Any hotel adds +0.20
to every thrill and landmark, and an open hotel welcomes a new guest on the footpath beside its exit (experimental,
switch off with `hotelSpawn: false` in the plugin). The two coasters draw on the thrill hub too.

![preview](preview.png)

![thrills](preview_thrills.png)

![landmarks and hotels](preview_landmarks.png)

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
    python3 -I custom-content/tools/make_landmarks.py custom-content/objects # pyramid, tower, five hotels
    python3 -I custom-content/tools/make_coasters.py custom-content/objects  # the two coaster objects (use your RCT2 sprites)
    python3 -I custom-content/tools/make_2026.py custom-content/objects      # the seven 2026 objects

Not yet tested in the game itself: feedback on how things look and behave is welcome.


## In-game control panel

Map menu > **2026 Expansion** shows how many thrill kinds, landmarks and hotels count towards bonuses, how many guests hotels have created, and has a checkbox to switch hotel arrivals on and off for the session (edit `hotelSpawn` in the plugin to change the default). The world tour bonus is now +0.40 per other landmark, capped at +1.20 (six landmarks).
