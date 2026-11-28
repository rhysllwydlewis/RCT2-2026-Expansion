// Runs rhys-play-centre.js against a mocked OpenRCT2 API and checks its behaviour.
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const src = fs.readFileSync(__dirname + '/../rhys-play-centre.js', 'utf8');

function world() {
  const hooks = {}; let meta = null;
  const guests = {};
  const mk = (id, o) => Object.assign({ id, x: 0, y: 0, happinessTarget: 100, energyTarget: 100, nauseaTarget: 60,
    hunger: 200, thirst: 200, toilet: 10, items: [] }, o || {});
  const car = { id: 900, guests: [] };
  const play = { object: { identifier: 'rhys.ride.play_centre' }, vehicles: [900], stations: [] };
  const kiosk = { object: { identifier: 'rhys.ride.munchkin_kiosk' }, vehicles: [], stations: [{ start: { x: 320, y: 320 } }] };
  const other = { object: { identifier: 'rct2.ride.dodg1' }, vehicles: [], stations: [] };
  const rides = [play, other];
  const ctx = {
    registerPlugin: (m) => { meta = m; },
    context: { subscribe: (h, cb) => { hooks[h] = cb; return { dispose() {} }; } },
    map: {
      get rides() { return rides; },
      getRide: (id) => rides[id],
      getEntity: (id) => (id === 900 ? car : guests[id]),
      getAllEntities: (t) => (t === 'guest' ? Object.values(guests) : []),
    },
    console,
  };
  vm.createContext(ctx); vm.runInContext(src, ctx);
  meta.main();
  const tick = (n = 40) => { for (let i = 0; i < n; i++) hooks['interval.tick'](); };
  return { meta, hooks, guests, mk, car, play, kiosk, rides, tick };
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

console.log(`\n${passed} tests passed`);
