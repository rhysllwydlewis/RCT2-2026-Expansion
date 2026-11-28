# Play Centre logic plugin

`rhys-play-centre.js` adds the gameplay for the two custom objects in `objects/custom/ride/`.

Install: copy the file into OpenRCT2's `plugin` folder (title screen > red toolbox button >
"Open custom content folder", then `plugin`). It needs the two `.parkobj` objects loaded in the park.

- **Indoor Play Centre ratings:** excitement 5.00, intensity 2.50, nausea 0, so every guest will ride it.
  Each Munchkin Munch Kiosk in the park adds +0.30 excitement (up to 3 kiosks).
- **Inside the play centre:** guests get happier and more energetic, lose nausea, and get hungrier and thirstier,
  which sends them to the kiosk.
- **Munchkin Munch Kiosk:** guests who buy fruit juice or cookies near a kiosk get a treat bonus
  (juice settles the stomach, cookies make them thirsty, both together count as a "munchkin meal").

All numbers are in `CONFIG` at the top of the file.

Tests: `node custom-plugin/test/harness.js` runs the plugin against a mocked OpenRCT2 API.
Type-check: `tsc --noEmit --allowJs --checkJs --target es2017 --lib es2017 --skipLibCheck rhys-play-centre.js`
with `openrct2.d.ts` from `distribution/scripting/` in the OpenRCT2 repo next to it.
