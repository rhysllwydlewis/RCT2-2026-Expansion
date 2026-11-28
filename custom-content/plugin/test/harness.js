// Runs rct2-2026-expansion.js against a mocked OpenRCT2 API and checks its behaviour.
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const src = fs.readFileSync(__dirname + '/../rct2-2026-expansion.js', 'utf8');

function world(withUi) {
  const hooks = {}; let meta = null;
  const guests = {};
  const mk = (id, o) => Object.assign({ id, x: 0, y: 0, happinessTarget: 100, energyTarget: 100, nauseaTarget: 60,
    hunger: 200, thirst: 200, toilet: 10, cash: 500, items: [] }, o || {});
  const car = { id: 900, guests: [] };
  const play = { object: { identifier: 'rhys.ride.play_centre' }, vehicles: [900], stations: [] };
  const kiosk = { object: { identifier: 'rhys.ride.munchkin_kiosk' }, vehicles: [], stations: [{ start: { x: 320, y: 320 } }] };
  const other = { object: { identifier: 'rct2.ride.dodg1' }, vehicles: [], stations: [] };
  const rides = [play, other];
  const park = { cash: 5000, guests: 100, suggestedGuestMaximum: 500, guestInitialCash: 600, guestInitialHappiness: 180 };
  const created = [];
  const tiles = {};                                   // 'tx,ty' -> footpath elements
  const stall = (id, x, y) => ({ object: { identifier: id }, vehicles: [], stations: [{ start: { x, y } }] });
  const arcade = { object: { identifier: 'rhys.ride.esports_arcade' }, vehicles: [901], stations: [] };
  const arcadeCar = { id: 901, guests: [] };
  const ctx = {
    registerPlugin: (m) => { meta = m; },
    park,
    context: { subscribe: (h, cb) => { hooks[h] = cb; return { dispose() {} }; } },
    map: {
      get rides() { return rides; },
      getRide: (id) => rides[id],
      getTile: (x, y) => { const els = tiles[x + ',' + y] || []; return { numElements: els.length, getElement: (i) => els[i], elements: els }; },
      getEntity: (id) => (id === 900 ? car : id === 901 ? arcadeCar : guests[id]),
      createEntity: (type, init) => { const g = mk(5000 + created.length, init); g.type = type; guests[g.id] = g; created.push(g); return g; },
      getAllEntities: (t) => (t === 'guest' ? Object.values(guests) : []),
    },
    console,
  };
  const uiLog = { menu: null, win: null };
  if (withUi) ctx.ui = { registerMenuItem: (n, cb) => { uiLog.menu = { n, cb }; }, openWindow: (d) => { uiLog.win = d; } };
  vm.createContext(ctx); vm.runInContext(src, ctx);
  meta.main();
  const tick = (n = 40) => { for (let i = 0; i < n; i++) hooks['interval.tick'](); };
  return { meta, hooks, guests, mk, car, play, kiosk, rides, tick, park, stall, arcade, arcadeCar, created, tiles, uiLog };
}

let passed = 0;
const t = (name, fn) => { fn(); passed++; console.log('ok -', name); };

t('plugin metadata is valid', () => {
  const w = world();
  assert.strictEqual(w.meta.type, 'remote');
  assert.ok(w.meta.licence && w.meta.targetApiVersion >= w.meta.minApiVersion);
});

t('play centre ratings: base values, nausea 0, others untouched', () => {
  const w = world();
  let e = { rideId: 0, excitement: 1, intensity: 1, nausea: 1 };
  w.hooks['ride.ratings.calculate'](e);
  assert.deepStrictEqual([e.excitement, e.intensity, e.nausea], [500, 250, 0]);
  e = { rideId: 1, excitement: 111, intensity: 222, nausea: 333 };
  w.hooks['ride.ratings.calculate'](e);
  assert.deepStrictEqual([e.excitement, e.intensity, e.nausea], [111, 222, 333]);
});

t('each kiosk adds +0.30 excitement, capped at 3 kiosks', () => {
  const w = world();
  const results = [];
  for (let k = 0; k <= 5; k++) {
    w.rides.length = 2; for (let i = 0; i < k; i++) w.rides.push(Object.assign({}, w.kiosk));
    const e = { rideId: 0, excitement: 0, intensity: 0, nausea: 0 };
    w.hooks['ride.ratings.calculate'](e); results.push(e.excitement);
  }
  assert.deepStrictEqual(results, [500, 530, 560, 590, 590, 590]);
});

t('guests inside the play centre: happier, more energy, less nausea, hungrier, thirstier', () => {
  const w = world();
  w.guests[1] = w.mk(1); w.guests[2] = w.mk(2, { hunger: 46, thirst: 46 }); w.guests[3] = w.mk(3);
  w.car.guests = [1, 2, null];
  w.tick();
  const g = w.guests[1];
  assert.strictEqual(g.happinessTarget, 104); assert.strictEqual(g.energyTarget, 103);
  assert.strictEqual(g.nauseaTarget, 52); assert.strictEqual(g.hunger, 198); assert.strictEqual(g.thirst, 197);
  // appetite floor
  assert.strictEqual(w.guests[2].hunger, 45); assert.strictEqual(w.guests[2].thirst, 45);
  w.tick(); w.tick(); // floor holds
  assert.strictEqual(w.guests[2].hunger, 45);
  // outsiders untouched
  assert.strictEqual(w.guests[3].happinessTarget, 100);
});

t('values never leave 0..255', () => {
  const w = world();
  w.guests[1] = w.mk(1, { happinessTarget: 254, energyTarget: 255, nauseaTarget: 2 });
  w.car.guests = [1];
  w.tick();
  assert.strictEqual(w.guests[1].happinessTarget, 255); assert.strictEqual(w.guests[1].energyTarget, 255);
  assert.strictEqual(w.guests[1].nauseaTarget, 0);
});

t('kiosk purchase near the kiosk gives the treat bonus (once)', () => {
  const w = world(); w.rides.push(w.kiosk);
  w.guests[5] = w.mk(5, { x: 340, y: 330 });
  w.tick();                                    // first sighting, no items
  w.guests[5].items = [{ type: 'fruit_juice' }];
  w.tick();
  let g = w.guests[5];
  assert.strictEqual(g.happinessTarget, 130); assert.strictEqual(g.energyTarget, 125);
  assert.strictEqual(g.nauseaTarget, 35); assert.strictEqual(g.toilet, 25);
  w.tick();                                    // still holding it: no second bonus
  assert.strictEqual(w.guests[5].happinessTarget, 130);
});

t('cookie makes guests thirsty; juice + cookie is a munchkin meal', () => {
  const w = world(); w.rides.push(w.kiosk);
  w.guests[6] = w.mk(6, { x: 330, y: 330 }); w.guests[7] = w.mk(7, { x: 330, y: 330 });
  w.tick();
  w.guests[6].items = [{ type: 'cookie' }];
  w.guests[7].items = [{ type: 'cookie' }, { type: 'fruit_juice' }];
  w.tick();
  assert.strictEqual(w.guests[6].thirst, 188); assert.strictEqual(w.guests[6].happinessTarget, 130);
  assert.strictEqual(w.guests[7].happinessTarget, 150);
});

t('purchase far from any kiosk gets no bonus; guests who arrive already holding snacks get none', () => {
  const w = world(); w.rides.push(w.kiosk);
  w.guests[8] = w.mk(8, { x: 5000, y: 5000 });
  w.guests[9] = w.mk(9, { x: 330, y: 330, items: [{ type: 'cookie' }] });
  w.tick();
  w.guests[8].items = [{ type: 'cookie' }];
  w.tick();
  assert.strictEqual(w.guests[8].happinessTarget, 100);
  assert.strictEqual(w.guests[9].happinessTarget, 100);
});

t('other items do not trigger the bonus; no kiosk in the park means no bonus', () => {
  const w = world();                           // no kiosk
  w.guests[10] = w.mk(10, { x: 330, y: 330 });
  w.tick(); w.guests[10].items = [{ type: 'cookie' }]; w.tick();
  assert.strictEqual(w.guests[10].happinessTarget, 100);
  w.rides.push(w.kiosk);
  w.guests[11] = w.mk(11, { x: 330, y: 330 }); w.tick(); w.guests[11].items = [{ type: 'burger' }]; w.tick();
  assert.strictEqual(w.guests[11].happinessTarget, 100);
});

t('guests who leave the park are forgotten', () => {
  const w = world(); w.rides.push(w.kiosk);
  w.guests[12] = w.mk(12, { x: 330, y: 330 }); w.tick();
  delete w.guests[12]; w.tick();
  w.guests[12] = w.mk(12, { x: 330, y: 330, items: [{ type: 'cookie' }] }); w.tick();
  assert.strictEqual(w.guests[12].happinessTarget, 100);   // re-entry counts as a first sighting
});

// ------------------------------------------------------------------
// 2026 expansion additions
// ------------------------------------------------------------------
const buy = (w, id, types, pos) => {
  w.guests[id] = w.mk(id, pos || { x: 330, y: 330 });
  w.tick();
  w.guests[id].items = types.map((type) => ({ type }));
  w.tick();
  return w.guests[id];
};

t('bubble tea: happy, buzzing and needs the loo', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.bubble_tea', 320, 320));
  const g = buy(w, 20, ['iced_tea']);
  assert.deepStrictEqual([g.happinessTarget, g.energyTarget, g.toilet], [128, 112, 22]);
});

t('coffee van: caffeine energy, doughnut combo adds happiness', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.flat_white_van', 320, 320));
  const a = buy(w, 21, ['coffee']);
  assert.deepStrictEqual([a.energyTarget, a.happinessTarget], [145, 110]);
  const b = buy(w, 22, ['coffee', 'doughnut']);
  assert.deepStrictEqual([b.energyTarget, b.happinessTarget], [145, 130]);
  const c = buy(w, 23, ['doughnut']);                       // doughnut alone: no bonus
  assert.deepStrictEqual([c.energyTarget, c.happinessTarget], [100, 100]);
});

t('plant grill: happier, calmer stomach, fuller', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.plant_grill', 320, 320));
  const g = buy(w, 24, ['burger']);
  assert.deepStrictEqual([g.happinessTarget, g.nauseaTarget, g.hunger], [122, 48, 215]);
  const h = buy(w, 25, ['sub_sandwich']);
  assert.strictEqual(h.happinessTarget, 122);
});

t('selfie booth: shades and hats cheer guests up; each bonus needs the matching stall', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.selfie_booth', 320, 320));
  assert.strictEqual(buy(w, 26, ['sunglasses']).happinessTarget, 135);
  assert.strictEqual(buy(w, 27, ['hat']).happinessTarget, 135);
  assert.strictEqual(buy(w, 28, ['coffee']).happinessTarget, 100);    // no coffee van around
});

t('bonus only from the matching stall: tea near a grill gets nothing', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.plant_grill', 320, 320));
  assert.strictEqual(buy(w, 29, ['iced_tea']).happinessTarget, 100);
});

t('selfie booth buzz: +0.20 excitement per nearby booth for any ride, max 2, distance limited', () => {
  const w = world();
  const ride = { object: { identifier: 'rct2.ride.dodg1' }, vehicles: [], stations: [{ start: { x: 640, y: 640 } }] };
  w.rides.push(ride);                                   // index 2
  const run = () => { const e = { rideId: 2, excitement: 400, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e); return e.excitement; };
  assert.strictEqual(run(), 400);
  w.rides.push(w.stall('rhys.ride.selfie_booth', 700, 700)); assert.strictEqual(run(), 420);
  w.rides.push(w.stall('rhys.ride.selfie_booth', 600, 600)); assert.strictEqual(run(), 440);
  w.rides.push(w.stall('rhys.ride.selfie_booth', 650, 650)); assert.strictEqual(run(), 440);   // capped
  w.rides.length = 3; w.rides.push(w.stall('rhys.ride.selfie_booth', 5000, 5000)); assert.strictEqual(run(), 400);  // too far
  const zero = () => { const e = { rideId: 2, excitement: 0, intensity: 0, nausea: 0 }; w.hooks['ride.ratings.calculate'](e); return e.excitement; };
  w.rides.length = 3; w.rides.push(w.stall('rhys.ride.selfie_booth', 700, 700)); assert.strictEqual(zero(), 0);   // unrated rides stay unrated
});

t('arcade ratings are fixed; arcade guests get happier and hungrier, crowd bonus at 8', () => {
  const w = world(); w.rides.push(w.arcade);            // index 2
  const e = { rideId: 2, excitement: 1, intensity: 1, nausea: 1 };
  w.hooks['ride.ratings.calculate'](e);
  assert.deepStrictEqual([e.excitement, e.intensity, e.nausea], [640, 290, 70]);
  for (let i = 40; i < 44; i++) w.guests[i] = w.mk(i);
  w.arcadeCar.guests = [40, 41, 42];
  w.tick();
  let g = w.guests[40];
  assert.deepStrictEqual([g.happinessTarget, g.energyTarget, g.hunger, g.thirst], [105, 100, 198, 198]);
  for (let i = 50; i < 58; i++) w.guests[i] = w.mk(i);
  w.arcadeCar.guests = [50, 51, 52, 53, 54, 55, 56, 57];
  w.tick();
  assert.strictEqual(w.guests[50].happinessTarget, 109);
  assert.strictEqual(w.guests[43].happinessTarget, 100);            // outsiders untouched
});

t('app point recharges nearby guests only', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.app_point', 320, 320));
  w.guests[60] = w.mk(60, { x: 340, y: 330 }); w.guests[61] = w.mk(61, { x: 3000, y: 3000 });
  w.tick();
  assert.deepStrictEqual([w.guests[60].energyTarget, w.guests[60].happinessTarget], [102, 101]);
  assert.deepStrictEqual([w.guests[61].energyTarget, w.guests[61].happinessTarget], [100, 100]);
});

t('app point map purchase gives a happiness boost', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.app_point', 320, 320));
  w.guests[62] = w.mk(62, { x: 3000, y: 3000 });
  const g = buy(w, 63, ['map']);
  assert.strictEqual(g.happinessTarget, 100 + 2 + 15);               // aura (1 per update, 2 updates) + map bonus (15)
});

t('cash point tops up low guests once per cooldown and pays the park a fee', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.cash_point', 320, 320));
  w.guests[70] = w.mk(70, { x: 330, y: 330, cash: 20 });             // low and close
  w.guests[71] = w.mk(71, { x: 330, y: 330, cash: 900 });            // plenty already
  w.guests[72] = w.mk(72, { x: 3000, y: 3000, cash: 0 });            // too far
  w.tick();
  assert.deepStrictEqual([w.guests[70].cash, w.guests[71].cash, w.guests[72].cash], [220, 900, 0]);
  assert.strictEqual(w.park.cash, 5010);
  w.guests[70].cash = 10; w.tick(40);                                 // a second later: still cooling down
  assert.strictEqual(w.guests[70].cash, 10); assert.strictEqual(w.park.cash, 5010);
  w.tick(40 * 60);                                                    // after the cooldown
  assert.strictEqual(w.guests[70].cash, 210); assert.strictEqual(w.park.cash, 5020);
});

t('no custom objects in the park: nothing changes and nothing throws', () => {
  const w = world();
  w.guests[80] = w.mk(80, { x: 330, y: 330, cash: 5 });
  w.tick(); w.guests[80].items = [{ type: 'coffee' }, { type: 'hat' }]; w.tick(40 * 3);
  const g = w.guests[80];
  assert.deepStrictEqual([g.happinessTarget, g.energyTarget, g.cash, w.park.cash], [100, 100, 5, 5000]);
});

// ------------------------------------------------------------------
// review fixes: combos need two purchases, crowds are per arcade
// ------------------------------------------------------------------
t('coffee + doughnut combo works as two purchases in a row, once, within the window', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.flat_white_van', 320, 320));
  const g = buy(w, 90, ['coffee']);
  assert.deepStrictEqual([g.energyTarget, g.happinessTarget], [145, 110]);
  w.tick(40 * 30);                                            // finished the coffee 30s later
  g.items = [{ type: 'doughnut' }];                           // coffee gone, doughnut bought
  w.tick();
  assert.strictEqual(g.happinessTarget, 130);                 // combo bonus (+20)
  g.items = []; w.tick(); g.items = [{ type: 'doughnut' }]; w.tick();
  assert.strictEqual(g.happinessTarget, 130);                 // no second combo from a lone doughnut
});

t('combo expires: doughnut long after the coffee is not a combo', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.flat_white_van', 320, 320));
  const g = buy(w, 91, ['coffee']);
  g.items = []; w.tick(40 * 120);                             // two minutes later
  g.items = [{ type: 'doughnut' }]; w.tick();
  assert.strictEqual(g.happinessTarget, 110);
});

t('munchkin meal works as juice then cookie', () => {
  const w = world(); w.rides.push(w.kiosk);
  const g = buy(w, 92, ['fruit_juice']);
  assert.strictEqual(g.happinessTarget, 130);
  g.items = []; w.tick(40 * 20); g.items = [{ type: 'cookie' }]; w.tick();
  assert.strictEqual(g.happinessTarget, 130 + 30 + 20);       // treat + meal bonus
});

t('combo progress from another stall type does not leak (doughnut at a coffee van needs coffee)', () => {
  const w = world(); w.rides.push(w.stall('rhys.ride.flat_white_van', 320, 320)); w.rides.push(w.kiosk);
  const g = buy(w, 93, ['cookie']);                            // kiosk treat only
  g.items = []; w.tick(); g.items = [{ type: 'doughnut' }]; w.tick();
  assert.strictEqual(g.happinessTarget, 130);                  // doughnut alone: no combo, no coffee bonus
});

t('arcade crowd bonus is counted per building', () => {
  const w = world();
  const car2 = { id: 902, guests: [], items: [] };
  const arcade2 = { object: { identifier: 'rhys.ride.esports_arcade' }, vehicles: [902], stations: [] };
  w.rides.push(w.arcade, arcade2);
  const orig = w.arcadeCar;
  // patch getEntity indirectly by registering the second car via the shared guests table
  w.guests[902] = car2;
  for (let i = 100; i < 108; i++) w.guests[i] = w.mk(i);
  orig.guests = [100, 101, 102, 103]; car2.guests = [104, 105, 106, 107];       // 4 + 4, neither is 8
  w.tick();
  assert.strictEqual(w.guests[100].happinessTarget, 105); assert.strictEqual(w.guests[104].happinessTarget, 105);
  for (let i = 108; i < 112; i++) w.guests[i] = w.mk(i);
  car2.guests = [104, 105, 106, 107, 108, 109, 110, 111];                       // 8 in one building
  orig.guests = [100, 101, 102, 103];
  w.tick();
  assert.strictEqual(w.guests[104].happinessTarget, 105 + 9); assert.strictEqual(w.guests[100].happinessTarget, 110);
});

t('thrill buildings: fixed ratings, thrill hub bonus per distinct building (max +0.80)', () => {
  const w = world();
  const th = (id, vehicles) => ({ object: { identifier: id }, vehicles: vehicles || [], stations: [] });
  w.rides.push(th('rhys.ride.hologram_dome'));                       // index 2
  const rate = (i) => { const e = { rideId: i, excitement: 1, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e); return [e.excitement, e.intensity, e.nausea]; };
  assert.deepStrictEqual(rate(2), [780, 520, 180]);
  w.rides.push(th('rhys.ride.scream_factory'));                      // index 3
  assert.deepStrictEqual(rate(2), [820, 520, 180]);
  assert.deepStrictEqual(rate(3), [860, 680, 160]);
  w.rides.push(th('rhys.ride.neon_cirque'));                         // index 4
  assert.deepStrictEqual(rate(4), [770, 330, 30]);
  assert.deepStrictEqual(rate(2), [860, 520, 180]);                  // two others = +0.80, capped
  w.rides.push(th('rhys.ride.neon_cirque'));                         // duplicates do not stack
  assert.deepStrictEqual(rate(2), [860, 520, 180]);
});

t('thrill buildings: guests inside get per-building effects', () => {
  const w = world();
  const mkCar = (id) => ({ id, guests: [], items: [] });
  const dome = { object: { identifier: 'rhys.ride.hologram_dome' }, vehicles: [910], stations: [] };
  const scream = { object: { identifier: 'rhys.ride.scream_factory' }, vehicles: [911], stations: [] };
  const cirque = { object: { identifier: 'rhys.ride.neon_cirque' }, vehicles: [912], stations: [] };
  const cars = { 910: mkCar(910), 911: mkCar(911), 912: mkCar(912) };
  for (const k in cars) w.guests[k] = cars[k];
  w.rides.push(dome, scream, cirque);
  for (let i = 200; i < 204; i++) w.guests[i] = w.mk(i);
  cars[910].guests = [200]; cars[911].guests = [201]; cars[912].guests = [202, null];
  w.tick();
  const f = (g) => [g.happinessTarget, g.energyTarget, g.nauseaTarget];
  assert.deepStrictEqual(f(w.guests[200]), [105, 101, 65]);
  assert.deepStrictEqual(f(w.guests[201]), [103, 104, 64]);
  assert.deepStrictEqual(f(w.guests[202]), [107, 102, 60]);
  assert.deepStrictEqual(f(w.guests[203]), [100, 100, 60]);          // outsider untouched
});

t('landmarks: fixed ratings, world tour bonus, hotel resort buzz', () => {
  const w = world();
  const b = (id) => ({ object: { identifier: id }, vehicles: [], stations: [] });
  w.rides.push(b('rhys.ride.golden_pyramid'));                       // 2
  const rate = (i) => { const e = { rideId: i, excitement: 1, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e); return [e.excitement, e.intensity, e.nausea]; };
  assert.deepStrictEqual(rate(2), [740, 280, 20]);
  w.rides.push(b('rhys.ride.paris_tower'));                          // 3
  assert.deepStrictEqual(rate(2), [780, 280, 20]);
  assert.deepStrictEqual(rate(3), [840, 300, 40]);
  w.rides.push(b('rhys.ride.hologram_dome'));                        // 4: thrill hub is separate
  assert.deepStrictEqual(rate(4), [780, 520, 180]);
  w.rides.push(b('rhys.ride.grand_hotel'));                          // 5
  assert.deepStrictEqual(rate(5), [650, 50, 0]);                     // hotel is not boosted by itself
  assert.deepStrictEqual(rate(2), [800, 280, 20]);                   // +0.40 world tour, +0.20 resort
  assert.deepStrictEqual(rate(4), [800, 520, 180]);
});

t('hotel guests rest; landmark guests are happy', () => {
  const w = world();
  const cars = { 920: { id: 920, guests: [], items: [] }, 921: { id: 921, guests: [], items: [] } };
  for (const k in cars) w.guests[k] = cars[k];
  w.rides.push({ object: { identifier: 'rhys.ride.grand_hotel' }, vehicles: [920], stations: [], status: 'closed' });
  w.rides.push({ object: { identifier: 'rhys.ride.paris_tower' }, vehicles: [921], stations: [] });
  w.guests[300] = w.mk(300, { energyTarget: 50, nauseaTarget: 80 }); w.guests[301] = w.mk(301);
  cars[920].guests = [300]; cars[921].guests = [301];
  w.tick();
  const f = (g) => [g.happinessTarget, g.energyTarget, g.nauseaTarget];
  assert.deepStrictEqual(f(w.guests[300]), [104, 60, 70]);
  assert.deepStrictEqual(f(w.guests[301]), [105, 99, 60]);
});

t('hotel welcomes guests onto a flat footpath by its doors, only when open and under the cap', () => {
  const w = world();
  const hotel = { object: { identifier: 'rhys.ride.grand_hotel' }, vehicles: [], status: 'open',
    stations: [{ start: { x: 320, y: 320 }, entrance: { x: 352, y: 320, z: 16, direction: 0 }, exit: { x: 352, y: 352, z: 16, direction: 0 } }] };
  w.rides.push(hotel);
  const step = () => w.tick(40 * 25);                                // one arrival slot for a 25 s hotel
  step(); assert.strictEqual(w.created.length, 0);                   // no footpath by the doors: nothing spawns
  w.tiles['10,11'] = [{ type: 'footpath', isQueue: false, slopeDirection: 1, baseZ: 16 }];       // sloped: skipped
  w.tiles['11,10'] = [{ type: 'footpath', isQueue: false, slopeDirection: null, baseZ: 64 }];    // wrong height: skipped
  w.tiles['12,11'] = [{ type: 'footpath', isQueue: true, slopeDirection: null, baseZ: 16 }];
  step(); assert.strictEqual(w.created.length, 1);                   // the queue path is the fallback
  assert.deepStrictEqual([w.created[0].x, w.created[0].y, w.created[0].z], [12 * 32 + 16, 11 * 32 + 16, 16]);
  w.tiles['11,12'] = [{ type: 'footpath', isQueue: false, slopeDirection: null, baseZ: 16 }];    // an ordinary path wins
  step(); assert.strictEqual(w.created.length, 2);
  const g = w.created[1];
  assert.strictEqual(g.type, 'guest');
  assert.deepStrictEqual([g.x, g.y, g.z], [11 * 32 + 16, 12 * 32 + 16, 16]);
  assert.ok(g.cash === 780 && g.maxIntensity >= 8 && g.energy === 128 && g.happiness === 200 && g.minIntensity === 0);
  hotel.status = 'closed'; step(); assert.strictEqual(w.created.length, 2);
  hotel.status = 'open'; w.park.suggestedGuestMaximum = 10; for (let i = 0; i < 10; i++) w.guests[900 + i] = w.mk(900 + i); step(); assert.strictEqual(w.created.length, 2);   // at the cap (real guest count)
  w.park.suggestedGuestMaximum = 500; step(); assert.strictEqual(w.created.length, 3);
  w.rides.push(Object.assign({}, hotel)); step(); assert.strictEqual(w.created.length, 5);        // two hotels
});

t('signature coasters keep their track ratings and gain +0.40 per distinct thrill building', () => {
  const w = world();
  const b = (id) => ({ object: { identifier: id }, vehicles: [], stations: [] });
  w.rides.push(b('rhys.ride.apex_hyper'), b('rhys.ride.volt_launch'));            // 2, 3
  const rate = (i, ex = 700) => { const e = { rideId: i, excitement: ex, intensity: 500, nausea: 100 }; w.hooks['ride.ratings.calculate'](e); return [e.excitement, e.intensity, e.nausea]; };
  assert.deepStrictEqual(rate(2), [700, 500, 100]);
  w.rides.push(b('rhys.ride.hologram_dome')); assert.deepStrictEqual(rate(3), [740, 500, 100]);
  w.rides.push(b('rhys.ride.neon_cirque'), b('rhys.ride.scream_factory')); assert.deepStrictEqual(rate(2), [780, 500, 100]);   // capped
  assert.deepStrictEqual(rate(2, 0), [0, 500, 100]);                                                                        // unrated stays unrated
  w.rides.push(b('rhys.ride.golden_pyramid')); assert.deepStrictEqual(rate(3), [780, 500, 100]);                            // landmarks do not count
});

t('hotel types differ: arrival rate and cash, every type rests guests and buzzes landmarks', () => {
  const w = world();
  const mkHotel = (id) => ({ object: { identifier: id }, vehicles: [], status: 'open',
    stations: [{ start: { x: 320, y: 320 }, entrance: { x: 352, y: 320, z: 16, direction: 0 }, exit: { x: 352, y: 352, z: 16, direction: 0 } }] });
  w.tiles['11,12'] = [{ type: 'footpath', isQueue: false, slopeDirection: null, baseZ: 16 }];
  w.rides.push(mkHotel('rhys.ride.roadside_inn'));                       // every 30 s, cash 0.7x
  w.tick(40 * 30); assert.strictEqual(w.created.length, 1); assert.strictEqual(w.created[0].cash, 420);
  w.rides.length = 2; w.created.length = 0;
  w.rides.push(mkHotel('rhys.ride.orbit_sky'));                          // every 20 s, cash 1.7x
  w.tick(40 * 20); assert.strictEqual(w.created.length, 1); assert.strictEqual(w.created[0].cash, 1020);
  const rate = (i) => { const e = { rideId: i, excitement: 1, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e); return [e.excitement, e.intensity, e.nausea]; };
  assert.deepStrictEqual(rate(2), [800, 90, 0]);                         // hotels are not boosted by hotels
  w.rides.push({ object: { identifier: 'rhys.ride.paris_tower' }, vehicles: [], stations: [] });
  assert.deepStrictEqual(rate(3), [820, 300, 40]);                       // any hotel type gives the resort buzz
  for (const [id, r] of [['rhys.ride.palm_bay_resort', [700, 60, 0]], ['rhys.ride.castle_keep', [750, 120, 0]]]) {
    w.rides.push(mkHotel(id)); assert.deepStrictEqual(rate(w.rides.length - 1), r);
  }
});

t('six landmarks: world tour bonus caps at +1.20; new buildings rate as specified', () => {
  const w = world();
  const b = (id) => ({ object: { identifier: id }, vehicles: [], stations: [] });
  const ids = ['golden_pyramid', 'paris_tower', 'clock_tower', 'colosseum', 'liberty_statue', 'opera_house'];
  ids.forEach((n) => w.rides.push(b('rhys.ride.' + n)));             // 2..7
  const rate = (i) => { const e = { rideId: i, excitement: 1, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e); return [e.excitement, e.intensity, e.nausea]; };
  assert.deepStrictEqual(rate(4), [720 + 120, 150, 20]);             // clock tower
  assert.deepStrictEqual(rate(5), [760 + 120, 260, 20]);             // colosseum
  assert.deepStrictEqual(rate(6), [780 + 120, 240, 30]);             // liberty
  assert.deepStrictEqual(rate(7), [700 + 120, 100, 0]);              // opera
});

t('star hotel: arrives every 22 s with 1.5x cash and rests guests', () => {
  const w = world();
  w.rides.push({ object: { identifier: 'rhys.ride.star_hotel' }, vehicles: [], status: 'open',
    stations: [{ start: { x: 320, y: 320 }, entrance: { x: 352, y: 320, z: 16, direction: 0 }, exit: { x: 352, y: 352, z: 16, direction: 0 } }] });
  w.tiles['11,12'] = [{ type: 'footpath', isQueue: false, slopeDirection: null, baseZ: 16 }];
  w.tick(40 * 22); assert.strictEqual(w.created.length, 1); assert.strictEqual(w.created[0].cash, 900);
  const e = { rideId: 2, excitement: 1, intensity: 1, nausea: 1 }; w.hooks['ride.ratings.calculate'](e);
  assert.deepStrictEqual([e.excitement, e.intensity, e.nausea], [720, 70, 0]);
});

t('control panel: menu item, live status lines, hotel arrivals checkbox', () => {
  const w = world(true);
  assert.strictEqual(w.uiLog.menu.n, '2026 Expansion');
  const b = (id) => ({ object: { identifier: id }, vehicles: [], status: 'open', stations: [] });
  w.rides.push(b('rhys.ride.golden_pyramid'), b('rhys.ride.paris_tower'), b('rhys.ride.hologram_dome'), b('rhys.ride.grand_hotel'));
  w.uiLog.menu.cb();
  const win = w.uiLog.win;
  assert.strictEqual(win.title, '2026 Expansion');
  const text = win.widgets.filter((x) => x.type === 'label').map((x) => x.text).join('\n');
  assert.ok(/Landmarks: 2 kinds \(\+0\.40 each\)/.test(text), text);
  assert.ok(/Thrill buildings: 1 kinds/.test(text), text);
  assert.ok(/Hotels: 1/.test(text), text);
  assert.ok(/Hotel arrivals: on/.test(text), text);
  const box = win.widgets.find((x) => x.type === 'checkbox');
  assert.strictEqual(box.isChecked, true);
  box.onChange(false);
  w.uiLog.menu.cb();
  assert.ok(/Hotel arrivals: off/.test(w.uiLog.win.widgets.map((x) => x.text).join('\n')));
});

t('plugin loads without the ui global (headless)', () => {
  const w = world(false);
  assert.strictEqual(w.uiLog.menu, null);
});

console.log(`\n${passed} tests passed`);
