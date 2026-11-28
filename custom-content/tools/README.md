# Custom objects generator

`make_sprites.py` draws the sprites for the objects in `objects/custom/ride/`:

- `rhys.ride.munchkin_kiosk` - 1x1 stall selling fruit juice and cookies
- `rhys.ride.play_centre` - 3x3 indoor play centre (Crooked House ride type, custom building art)

Regenerate the PNGs (needs Pillow), run from the repo root:

    python3 -I tools/custom/make_sprites.py objects

Pixels are snapped to the RCT2 palette (`rct2_palette.json`), skipping transparent, remap and
water entries, because `tools/scripts/build.mjs` only keeps exact palette matches.

The script also rewrites the `images` array (sizes and offsets) in each `object.json`.

The game logic lives in `custom-plugin/` (see its README).
