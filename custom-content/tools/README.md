# Custom objects generator

`make_sprites.py` draws the sprites for the objects in `objects/custom/ride/`:

- `rhys.ride.munchkin_kiosk` - 1x1 stall selling fruit juice and cookies
- `rhys.ride.play_centre` - 3x3 indoor play centre (Crooked House ride type, custom building art)

Regenerate the PNGs (needs Pillow), run from the repo root:

    python3 -I tools/custom/make_sprites.py objects

Pixels are snapped to the RCT2 palette (`rct2_palette.json`), skipping transparent, remap and
water entries, because `tools/scripts/build.mjs` only keeps exact palette matches.

The script also rewrites the `images` array (sizes and offsets) in each `object.json`.

`make_landmarks2.py` draws the Clock Tower, Colosseum (hollow ring via a back-facing cylinder wall), Lady Liberty, Opera House and Star Hotel. `make_landmarks.py` draws the Golden Pyramid, the curved Paris Tower and five hotels (same ray caster);
`make_coasters.py` writes the two coaster objects, which re-use the vanilla RCT2 train sprites.

`make_thrills.py` draws the three thrill buildings (Hologram Dome 4D, Neon Cirque Arena, Scream Factory)
with `raytrace.py`, a small numpy ray caster that renders all four rotations from one 3D description:

    python3 -I tools/make_thrills.py objects

`make_2026.py` draws the seven 2026 objects (bubble tea, coffee van, plant grill, selfie booth,
app point, cash point, VR & esports arcade) and writes their `object.json` files:

    python3 -I tools/make_2026.py objects

The game logic lives in `plugin/` (see its README).
