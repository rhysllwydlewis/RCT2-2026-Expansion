# 2026 Expansion logic plugin

`rct2-2026-expansion.js` adds the gameplay for the custom objects in `objects/custom/ride/`.
It replaces the earlier `rhys-play-centre.js`; delete that file if you have it, or bonuses apply twice.

Install: copy the file into OpenRCT2's `plugin` folder (title screen > red toolbox button >
"Open custom content folder", then `plugin`). It needs the `.parkobj` objects loaded in the park.

Ratings
- **Indoor Play Centre:** excitement 5.00, intensity 2.50, nausea 0; +0.30 excitement per Munchkin Munch Kiosk (max 3).
- **VR & Esports Arcade:** excitement 6.40, intensity 2.90, nausea 0.70.
- **Hologram Dome 4D:** excitement 7.80, intensity 5.20, nausea 1.80.
- **Neon Cirque Arena:** excitement 6.90, intensity 3.30, nausea 0.30.
- **Scream Factory:** excitement 8.20, intensity 6.80, nausea 1.60.
- **Thrill hub:** each different pack thrill building in the park adds +0.40 excitement to every pack thrill building (max +0.80).
- **Landmarks:** Golden Pyramid exc 7.40 / int 2.80 / nausea 0.20; Paris Tower exc 8.00 / int 3.00 / nausea 0.40; Clock Tower 7.20 / 1.50 / 0.20; Colosseum 7.60 / 2.60 / 0.20; Lady Liberty 7.80 / 2.40 / 0.30; Opera House 7.00 / 1.00 / 0. Each other distinct landmark in the park adds +0.40 excitement, up to +1.20 (world tour).
- **Hotels:** Roadside Inn exc 4.50, Grand Skyline 6.50, Palm Bay Resort 7.00, Castle Keep 7.50, Star Hotel 7.20, Orbit Sky 8.00 (all low intensity). Any hotel adds +0.20 excitement to every thrill and landmark building.
- **Coasters:** Apex Hypercoaster and Volt LIM Launch Coaster keep their track ratings and add +0.40 per distinct thrill building (max +0.80).
- **Selfie Booth buzz:** every ride within 10 tiles gets +0.20 excitement per booth (max 2).

Guests inside a building
- **Play Centre:** happier, more energy, less nausea, hungrier and thirstier.
- **Arcade:** happier, hungrier and thirstier; 8+ guests inside one arcade is a tournament crowd with an extra happiness boost.

- **Thrill buildings:** per second, the dome adds happiness and queasiness, the circus adds lots of happiness and a little energy, the factory adds energy and queasiness.

Hotels (guests queue to check in)
- Guests inside rest: energy back up, happier, less queasy (the resort is happiest, Orbit Sky gives the most energy).
- An open hotel welcomes a new guest on the footpath beside its exit while the park is 10 under its guest cap: Roadside Inn every 30 s (70% starting cash), Grand Skyline and Palm Bay and Castle Keep every 25 s, Star Hotel every 22 s (150% cash), Orbit Sky every 20 s (170% cash). Experimental: the guests are created through the plugin API. Guests made this way are not added to the park's guest counter until you reload the save, so the counter can under-read; the hotel's own cap uses the real number of guests. Set `hotelSpawn: false` in `CONFIG` to turn it off.

Stall bonuses (guest buys the item within 5 tiles of the matching stall)
- **Munchkin Munch Kiosk:** juice settles the stomach, cookies make guests thirsty, juice then cookie (or the reverse) within 90 seconds is a "munchkin meal".
- **Bubble Tea:** happy and buzzing, but needs the toilet sooner.
- **Flat White Van:** a drink stall; coffee gives energy, and a coffee and doughnut bought one after the other (within 90 seconds) is a happy combo.
- **Plant-Based Grill:** happier, calmer stomach, fuller.
- **Selfie Booth:** sunglasses and hats make guests very happy.
- **Park App Point:** buying a map gives a small happiness boost.

Auras
- **Park App Point:** guests within 5 tiles recharge energy and happiness every second.
- **Tap & Go Cash Point:** guests within 3 tiles with under 15.00 get topped up by 20.00 (once a minute each); the park earns 1.00 per top-up.

All numbers are in `CONFIG` at the top of the file.

Tests: `node custom-content/plugin/test/harness.js` runs the plugin against a mocked OpenRCT2 API.
Type-check: `tsc --noEmit --allowJs --checkJs --target es2017 --lib es2017 --skipLibCheck rct2-2026-expansion.js`
with `openrct2.d.ts` from `distribution/scripting/` in the OpenRCT2 repo next to it.

## Control panel

Map menu > 2026 Expansion opens a status window (thrill kinds, landmarks, hotels, guests created) with a hotel-arrivals checkbox. It only exists when the game provides the `ui` API, so headless servers are unaffected.
