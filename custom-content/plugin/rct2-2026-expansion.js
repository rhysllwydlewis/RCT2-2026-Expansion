/// <reference path="./openrct2.d.ts" />
// @ts-check

/**
 * RCT2 2026 Expansion: gameplay logic for Rhys's custom objects (OpenRCT2 plugin).
 *
 * Objects (all live in objects/custom/ride/):
 *   rhys.ride.play_centre      Indoor Play Centre (3x3)
 *   rhys.ride.munchkin_kiosk   Munchkin Munch Kiosk   (fruit juice + cookies)
 *   rhys.ride.esports_arcade   VR & Esports Arcade (3x3)
 *   rhys.ride.bubble_tea       Bubble Tea Stall       (iced tea + soy milk tea)
 *   rhys.ride.flat_white_van   Flat White Coffee Van  (coffee + doughnuts)
 *   rhys.ride.plant_grill      Plant-Based Grill      (burgers + subs)
 *   rhys.ride.selfie_booth     Selfie Booth & Style Stall (sunglasses + hats)
 *   rhys.ride.app_point        Park App Point         (info kiosk, phone charging)
 *   rhys.ride.cash_point       Tap & Go Cash Point    (contactless cash machine)
 *   rhys.ride.hologram_dome    Hologram Dome 4D       (3x3 thrill)
 *   rhys.ride.neon_cirque      Neon Cirque Arena      (3x3 thrill)
 *   rhys.ride.scream_factory   Scream Factory         (3x3 thrill)
 *
 * Thrills
 *   - Fixed ratings per building (see THRILLS): Scream Factory is the most intense,
 *     Hologram Dome 4D is the most exciting and a bit nauseating, Neon Cirque Arena is the
 *     gentle spectacle.
 *   - Guests inside get a per-second effect (4D motion seats shake the stomach, scares wake
 *     guests up, the circus makes them very happy).
 *   - Thrill hub: each different pack thrill building in the park adds +0.40 excitement to
 *     every pack thrill building (max +0.80), so a full set of three is worth building.
 *
 * What it does
 * ------------
 * Ratings
 *   - Play Centre: gentle but exciting, +0.30 excitement per Munchkin Munch Kiosk (max 3).
 *   - VR & Esports Arcade: exciting, mildly intense, a touch of VR nausea.
 *   - Selfie Booth buzz: every ride within selfieRadius of a Selfie Booth gets +0.20
 *     excitement per booth (max 2): rides look better on socials.
 * Guests inside a Play Centre / Arcade
 *   - Play Centre: happier, more energy, less nausea, work up an appetite.
 *   - Arcade: happier and hungrier / thirstier; a packed floor (8+ guests) is a
 *     tournament crowd (counted per arcade) and gets an extra happiness hit.
 * Stall bonuses (guest buys the item within kioskRadius of the matching stall)
 *   - Munchkin Munch Kiosk: treat bonus; juice settles the stomach, cookies make guests
 *     thirsty, juice then cookie (or the reverse) within comboWindow is a "munchkin meal".
 *   - Bubble Tea: happy and buzzing on sugar, but it goes straight through them.
 *   - Flat White Van (a drink stall, so thirsty guests find it): caffeine energy; coffee
 *     and a doughnut bought one after the other (within comboWindow) is a happy combo.
 *   - Plant-Based Grill: happy, settles the stomach, fills them up.
 *   - Selfie Booth: sunglasses and hats make guests very happy.
 *   - Park App Point: buying a map gives a small happiness boost.
 * Auras (every update, no purchase needed)
 *   - Park App Point: guests within appRadius recharge a little (energy and happiness).
 *   - Tap & Go Cash Point: guests within cashRadius who are running low on cash get
 *     topped up (once per cashCooldown updates), and the park earns a small fee.
 *
 * All numbers live in CONFIG so they are easy to tune.
 */

var CONFIG = {
    playId: 'rhys.ride.play_centre',
    kioskId: 'rhys.ride.munchkin_kiosk',
    arcadeId: 'rhys.ride.esports_arcade',
    teaId: 'rhys.ride.bubble_tea',
    coffeeId: 'rhys.ride.flat_white_van',
    grillId: 'rhys.ride.plant_grill',
    selfieId: 'rhys.ride.selfie_booth',
    appId: 'rhys.ride.app_point',
    cashId: 'rhys.ride.cash_point',
    domeId: 'rhys.ride.hologram_dome',
    cirqueId: 'rhys.ride.neon_cirque',
    screamId: 'rhys.ride.scream_factory',

    hubExcitement: 40,          // +0.40 per other distinct pack thrill building
    maxHub: 2,

    // ratings are 2 decimal fixed point: 500 = 5.00
    baseExcitement: 500,
    baseIntensity: 250,
    baseNausea: 0,
    excitementPerKiosk: 30,
    maxKiosks: 3,

    arcadeExcitement: 640,
    arcadeIntensity: 290,
    arcadeNausea: 70,

    selfieRadius: 320,          // 10 tiles
    selfieBuzz: 20,             // +0.20 excitement per booth
    maxBooths: 2,

    // effects applied once per second to every guest currently inside the play centre
    playHappiness: 4,
    playEnergy: 3,
    playNauseaRelief: 8,
    playHunger: 2,
    playThirst: 3,
    appetiteFloor: 45,          // never drain hunger / thirst below this

    // arcade: sitting down and gaming, so happier but not more energetic
    arcadeHappiness: 5,
    arcadeHunger: 2,
    arcadeThirst: 2,
    crowdSize: 8,
    crowdHappiness: 4,

    // treat bonus when a guest buys from a stall
    kioskRadius: 160,           // world units, 5 tiles
    treatHappiness: 30,
    treatEnergy: 25,
    juiceNauseaRelief: 25,
    cookieThirst: 12,
    juiceToilet: 15,
    mealHappiness: 20,

    teaHappiness: 28,
    teaEnergy: 12,
    teaToilet: 12,

    coffeeEnergy: 45,
    coffeeHappiness: 10,
    comboHappiness: 20,

    grillHappiness: 22,
    grillNauseaRelief: 12,
    grillFullness: 15,

    selfieHappiness: 35,
    mapHappiness: 15,

    appRadius: 160,
    appEnergy: 2,
    appHappiness: 1,

    cashRadius: 96,             // 3 tiles
    cashLow: 150,               // below 15.00 counts as running low
    cashTopUp: 200,             // 20.00
    cashFee: 10,                // 1.00 into the park's pocket
    cashCooldown: 60,           // updates (about a minute) before the same guest can top up again

    // Guests can't hold two food/drink items, so a combo is two purchases at the same stall
    // within this many updates (about seconds).
    comboWindow: 90,

    ticksPerUpdate: 40          // 1 second at normal speed
};

// Bit per tracked item so a purchase can be detected as "newly held".
var ITEM_BITS = {
    fruit_juice: 1,
    cookie: 2,
    iced_tea: 4,
    soybean_milk: 8,
    coffee: 16,
    doughnut: 32,
    burger: 64,
    sub_sandwich: 128,
    sunglasses: 256,
    hat: 512,
    map: 1024
};

var JUICE = ITEM_BITS.fruit_juice;
var COOKIE = ITEM_BITS.cookie;
var TEA = ITEM_BITS.iced_tea | ITEM_BITS.soybean_milk;
var COFFEE = ITEM_BITS.coffee;
var DOUGHNUT = ITEM_BITS.doughnut;
var GRILL = ITEM_BITS.burger | ITEM_BITS.sub_sandwich;
var STYLE = ITEM_BITS.sunglasses | ITEM_BITS.hat;
var MAP = ITEM_BITS.map;

/** @param {number} v */
function clamp(v) {
    return Math.max(0, Math.min(255, v));
}

/**
 * Fixed ratings (2 decimal fixed point) and per-second effects on the guests inside.
 * @type {{id: string, excitement: number, intensity: number, nausea: number,
 *   happiness: number, energy: number, nauseaDelta: number}[]}
 */
var THRILLS = [
    // 4D motion seats: very exciting, queasy
    { id: CONFIG.domeId, excitement: 780, intensity: 520, nausea: 180, happiness: 5, energy: 1, nauseaDelta: 5 },
    // gentle spectacle: happiest crowd, no nausea
    { id: CONFIG.cirqueId, excitement: 690, intensity: 330, nausea: 30, happiness: 7, energy: 2, nauseaDelta: 0 },
    // scares: most intense, wakes guests up
    { id: CONFIG.screamId, excitement: 820, intensity: 680, nausea: 160, happiness: 3, energy: 4, nauseaDelta: 4 }
];

/**
 * @param {Ride} ride
 * @param {string} id
 */
function isObject(ride, id) {
    return !!ride && !!ride.object && ride.object.identifier === id;
}

/** @param {(r: Ride) => boolean} predicate */
function findRides(predicate) {
    var result = [];
    var rides = map.rides;
    for (var i = 0; i < rides.length; i++) {
        if (predicate(rides[i])) {
            result.push(rides[i]);
        }
    }
    return result;
}

/** @param {string} id */
function ridesOf(id) {
    return findRides(function (r) { return isObject(r, id); });
}

/**
 * Centres of the first station tile of every ride with this object.
 * @param {string} id
 */
function positionsOf(id) {
    var rides = ridesOf(id);
    var spots = [];
    for (var i = 0; i < rides.length; i++) {
        var st = rides[i].stations;
        if (st && st.length > 0 && st[0].start) {
            spots.push({ x: st[0].start.x + 16, y: st[0].start.y + 16 });
        }
    }
    return spots;
}

/**
 * @param {{x: number, y: number}[]} spots
 * @param {{x: number, y: number}} thing
 * @param {number} radius
 */
function within(spots, thing, radius) {
    for (var i = 0; i < spots.length; i++) {
        var dx = thing.x - spots[i].x;
        var dy = thing.y - spots[i].y;
        if (dx * dx + dy * dy <= radius * radius) {
            return true;
        }
    }
    return false;
}

/**
 * @param {{x: number, y: number}[]} spots
 * @param {{x: number, y: number}} thing
 * @param {number} radius
 */
function countWithin(spots, thing, radius) {
    var n = 0;
    for (var i = 0; i < spots.length; i++) {
        var dx = thing.x - spots[i].x;
        var dy = thing.y - spots[i].y;
        if (dx * dx + dy * dy <= radius * radius) {
            n++;
        }
    }
    return n;
}

// ----------------------------------------------------------------------
// ratings
// ----------------------------------------------------------------------
function onRatings(/** @type {RideRatingsCalculateArgs} */ e) {
    var ride = map.getRide(e.rideId);
    if (!ride) {
        return;
    }
    if (isObject(ride, CONFIG.playId)) {
        var kiosks = Math.min(ridesOf(CONFIG.kioskId).length, CONFIG.maxKiosks);
        e.excitement = CONFIG.baseExcitement + kiosks * CONFIG.excitementPerKiosk;
        e.intensity = CONFIG.baseIntensity;
        e.nausea = CONFIG.baseNausea;
    } else if (isObject(ride, CONFIG.arcadeId)) {
        e.excitement = CONFIG.arcadeExcitement;
        e.intensity = CONFIG.arcadeIntensity;
        e.nausea = CONFIG.arcadeNausea;
    } else {
        for (var ti = 0; ti < THRILLS.length; ti++) {
            if (isObject(ride, THRILLS[ti].id)) {
                // the thrill hub: other distinct pack thrill buildings in the park
                var others = 0;
                for (var tj = 0; tj < THRILLS.length; tj++) {
                    if (tj !== ti && ridesOf(THRILLS[tj].id).length > 0) {
                        others++;
                    }
                }
                e.excitement = THRILLS[ti].excitement + Math.min(others, CONFIG.maxHub) * CONFIG.hubExcitement;
                e.intensity = THRILLS[ti].intensity;
                e.nausea = THRILLS[ti].nausea;
                break;
            }
        }
    }

    // Selfie Booth buzz for any ride that has a station to measure from
    var st = ride.stations;
    if (e.excitement > 0 && st && st.length > 0 && st[0].start) {
        var booths = positionsOf(CONFIG.selfieId);
        if (booths.length > 0) {
            var here = { x: st[0].start.x + 16, y: st[0].start.y + 16 };
            var n = Math.min(countWithin(booths, here, CONFIG.selfieRadius), CONFIG.maxBooths);
            e.excitement += n * CONFIG.selfieBuzz;
        }
    }
}

// ----------------------------------------------------------------------
// guests inside the play centre / arcade
// ----------------------------------------------------------------------
/**
 * Guest ids inside each building with this object, one array per building.
 * @param {string} id
 * @returns {number[][]}
 */
function guestGroupsInside(id) {
    var groups = [];
    var buildings = ridesOf(id);
    for (var i = 0; i < buildings.length; i++) {
        var ids = [];
        var vehicles = buildings[i].vehicles;
        for (var v = 0; v < vehicles.length; v++) {
            var car = /** @type {Car} */ (map.getEntity(vehicles[v]));
            if (!car) {
                continue;
            }
            var riders = car.guests || car.peeps || [];
            for (var g = 0; g < riders.length; g++) {
                if (riders[g] !== null && riders[g] !== undefined) {
                    ids.push(riders[g]);
                }
            }
        }
        groups.push(ids);
    }
    return groups;
}

function updatePlayers() {
    var groups = guestGroupsInside(CONFIG.playId);
    for (var gi = 0; gi < groups.length; gi++) {
        var ids = groups[gi];
        for (var i = 0; i < ids.length; i++) {
            var guest = /** @type {Guest} */ (map.getEntity(ids[i]));
            if (!guest) {
                continue;
            }
            guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.playHappiness);
            guest.energyTarget = clamp(guest.energyTarget + CONFIG.playEnergy);
            guest.nauseaTarget = clamp(guest.nauseaTarget - CONFIG.playNauseaRelief);
            guest.hunger = Math.max(CONFIG.appetiteFloor, guest.hunger - CONFIG.playHunger);
            guest.thirst = Math.max(CONFIG.appetiteFloor, guest.thirst - CONFIG.playThirst);
        }
    }
}

function updateGamers() {
    var groups = guestGroupsInside(CONFIG.arcadeId);
    for (var gi = 0; gi < groups.length; gi++) {
        var ids = groups[gi];
        // the tournament crowd is counted per arcade, not across the whole park
        var crowd = ids.length >= CONFIG.crowdSize ? CONFIG.crowdHappiness : 0;
        for (var i = 0; i < ids.length; i++) {
            var guest = /** @type {Guest} */ (map.getEntity(ids[i]));
            if (!guest) {
                continue;
            }
            guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.arcadeHappiness + crowd);
            guest.hunger = Math.max(CONFIG.appetiteFloor, guest.hunger - CONFIG.arcadeHunger);
            guest.thirst = Math.max(CONFIG.appetiteFloor, guest.thirst - CONFIG.arcadeThirst);
        }
    }
}

function updateThrills() {
    for (var ti = 0; ti < THRILLS.length; ti++) {
        var spec = THRILLS[ti];
        var groups = guestGroupsInside(spec.id);
        for (var gi = 0; gi < groups.length; gi++) {
            var ids = groups[gi];
            for (var i = 0; i < ids.length; i++) {
                var guest = /** @type {Guest} */ (map.getEntity(ids[i]));
                if (!guest) {
                    continue;
                }
                guest.happinessTarget = clamp(guest.happinessTarget + spec.happiness);
                guest.energyTarget = clamp(guest.energyTarget + spec.energy);
                guest.nauseaTarget = clamp(guest.nauseaTarget + spec.nauseaDelta);
            }
        }
    }
}

// ----------------------------------------------------------------------
// stall bonuses
// ----------------------------------------------------------------------
/** @param {Guest} guest @param {number} bought @param {boolean} combo */
function applyTreat(guest, bought, combo) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.treatHappiness);
    guest.energyTarget = clamp(guest.energyTarget + CONFIG.treatEnergy);
    if (bought & JUICE) {
        guest.nauseaTarget = clamp(guest.nauseaTarget - CONFIG.juiceNauseaRelief);
        guest.toilet = clamp(guest.toilet + CONFIG.juiceToilet);
    }
    if (bought & COOKIE) {
        guest.thirst = Math.max(CONFIG.appetiteFloor, guest.thirst - CONFIG.cookieThirst);
    }
    if (combo) {
        guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.mealHappiness);
    }
}

/** @param {Guest} guest */
function applyTea(guest) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.teaHappiness);
    guest.energyTarget = clamp(guest.energyTarget + CONFIG.teaEnergy);
    guest.toilet = clamp(guest.toilet + CONFIG.teaToilet);
}

/** @param {Guest} guest @param {number} bought @param {boolean} combo */
function applyCoffee(guest, bought, combo) {
    if (bought & COFFEE) {
        guest.energyTarget = clamp(guest.energyTarget + CONFIG.coffeeEnergy);
        guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.coffeeHappiness);
    }
    if (combo) {
        guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.comboHappiness);
    }
}

/** @param {Guest} guest */
function applyGrill(guest) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.grillHappiness);
    guest.nauseaTarget = clamp(guest.nauseaTarget - CONFIG.grillNauseaRelief);
    guest.hunger = clamp(guest.hunger + CONFIG.grillFullness);
}

/** @param {Guest} guest */
function applyStyle(guest) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.selfieHappiness);
}

/** @param {Guest} guest */
function applyMap(guest) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.mapHappiness);
}

/** One entry per stall: which items count, where, and what they do. */
var STALLS = [
    { id: CONFIG.kioskId, mask: JUICE | COOKIE, combo: JUICE | COOKIE, apply: applyTreat },
    { id: CONFIG.teaId, mask: TEA, combo: 0, apply: applyTea },
    { id: CONFIG.coffeeId, mask: COFFEE | DOUGHNUT, combo: COFFEE | DOUGHNUT, apply: applyCoffee },
    { id: CONFIG.grillId, mask: GRILL, combo: 0, apply: applyGrill },
    { id: CONFIG.selfieId, mask: STYLE, combo: 0, apply: applyStyle },
    { id: CONFIG.appId, mask: MAP, combo: 0, apply: applyMap }
];

/** Which tracked items a guest is holding, as a bitmask. */
function itemMask(/** @type {Guest} */ guest) {
    var mask = 0;
    var items = guest.items;
    for (var i = 0; i < items.length; i++) {
        var bit = ITEM_BITS[items[i].type];
        if (bit) {
            mask |= bit;
        }
    }
    return mask;
}

/** Seconds of play since the plugin loaded (one per update). */
var seconds = 0;

/** @type {{[id: number]: number}} */
var lastItems = {};

/**
 * Per stall, the combo items a guest bought recently: stallIndex -> guestId -> {mask, at}.
 * @type {{[stall: number]: {[id: number]: {mask: number, at: number}}}}
 */
var recentBuys = {};

function updatePurchases() {
    var spots = [];
    for (var s = 0; s < STALLS.length; s++) {
        spots.push(positionsOf(STALLS[s].id));
    }
    var guests = map.getAllEntities('guest');
    var seen = {};
    for (var i = 0; i < guests.length; i++) {
        var guest = guests[i];
        var mask = itemMask(guest);
        var previous = lastItems[guest.id];
        seen[guest.id] = true;
        if (previous !== undefined) {
            var bought = mask & ~previous;
            if (bought) {
                for (var k = 0; k < STALLS.length; k++) {
                    var mine = bought & STALLS[k].mask;
                    if (mine && spots[k].length > 0 && within(spots[k], guest, CONFIG.kioskRadius)) {
                        var combo = false;
                        var want = STALLS[k].combo;
                        if (want) {
                            var book = recentBuys[k] || (recentBuys[k] = {});
                            var rec = book[guest.id];
                            var held = rec && seconds - rec.at <= CONFIG.comboWindow ? rec.mask : 0;
                            var together = (held | mine) & want;
                            if (together === want) {
                                combo = true;
                                delete book[guest.id];
                            } else {
                                book[guest.id] = { mask: together, at: seconds };
                            }
                        }
                        STALLS[k].apply(guest, mine, combo);
                    }
                }
            }
        }
        lastItems[guest.id] = mask;
    }
    // forget guests who have left, and combo progress that has expired
    for (var key in lastItems) {
        if (!seen[key]) {
            delete lastItems[key];
        }
    }
    for (var stall in recentBuys) {
        var book2 = recentBuys[stall];
        for (var gid in book2) {
            if (!seen[gid] || seconds - book2[gid].at > CONFIG.comboWindow) {
                delete book2[gid];
            }
        }
    }
}

// ----------------------------------------------------------------------
// auras: app point charging and cash point top-ups
// ----------------------------------------------------------------------
/** @type {{[id: number]: number}} */
var lastTopUp = {};

function updateAuras() {
    var apps = positionsOf(CONFIG.appId);
    var cash = positionsOf(CONFIG.cashId);
    if (apps.length === 0 && cash.length === 0) {
        return;
    }
    var guests = map.getAllEntities('guest');
    for (var i = 0; i < guests.length; i++) {
        var guest = guests[i];
        if (apps.length > 0 && within(apps, guest, CONFIG.appRadius)) {
            guest.energyTarget = clamp(guest.energyTarget + CONFIG.appEnergy);
            guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.appHappiness);
        }
        if (cash.length > 0 && guest.cash < CONFIG.cashLow && within(cash, guest, CONFIG.cashRadius)) {
            var last = lastTopUp[guest.id];
            if (last === undefined || seconds - last >= CONFIG.cashCooldown) {
                guest.cash = guest.cash + CONFIG.cashTopUp;
                park.cash = park.cash + CONFIG.cashFee;
                lastTopUp[guest.id] = seconds;
            }
        }
    }
    // forget top-up records that are long expired
    for (var key in lastTopUp) {
        if (seconds - lastTopUp[key] >= CONFIG.cashCooldown * 4) {
            delete lastTopUp[key];
        }
    }
}

function main() {
    // The hook only matters for the host / single player, so it is cheap to always subscribe.
    context.subscribe('ride.ratings.calculate', onRatings);

    var counter = 0;
    context.subscribe('interval.tick', function () {
        counter++;
        if (counter < CONFIG.ticksPerUpdate) {
            return;
        }
        counter = 0;
        seconds++;
        try {
            updatePlayers();
            updateGamers();
            updateThrills();
            updatePurchases();
            updateAuras();
        } catch (err) {
            console.log('[2026 Expansion] ' + err);
        }
    });
}

registerPlugin({
    name: 'RCT2 2026 Expansion Logic',
    version: '3.0',
    authors: ['Rhys Lewis'],
    type: 'remote',
    licence: 'MIT',
    minApiVersion: 70,
    targetApiVersion: 100,
    main: main
});
