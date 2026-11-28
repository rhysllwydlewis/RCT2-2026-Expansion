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
 *   rhys.ride.golden_pyramid   Golden Pyramid Experience (3x3 landmark)
 *   rhys.ride.paris_tower      Paris Tower Walk       (3x3 landmark)
 *   rhys.ride.grand_hotel      Grand Skyline Hotel    (3x3, guests queue to check in)
 *   rhys.ride.roadside_inn     Roadside Inn           (3x3 budget hotel)
 *   rhys.ride.palm_bay_resort  Palm Bay Resort        (3x3 resort hotel)
 *   rhys.ride.castle_keep      Castle Keep Hotel      (3x3 themed hotel)
 *   rhys.ride.orbit_sky        Orbit Sky Hotel        (3x3 luxury hotel)
 *   rhys.ride.clock_tower      Westminster Clock Tower (3x3 landmark)
 *   rhys.ride.colosseum        Roman Colosseum Arena  (3x3 landmark)
 *   rhys.ride.liberty_statue   Lady Liberty Statue   (3x3 landmark)
 *   rhys.ride.opera_house      Harbour Opera House    (3x3 landmark)
 *   rhys.ride.star_hotel       Hollywood Star Hotel   (3x3 hotel)
 *   rhys.ride.apex_hyper       Apex Hypercoaster      (coaster trains)
 *   rhys.ride.volt_launch      Volt LIM Launch Coaster (coaster trains)
 *
 * Coasters
 *   - Apex Hypercoaster and Volt LIM Launch Coaster keep the normal track-based ratings, plus
 *     +0.40 excitement per different thrill building in the park (max +0.80).
 *
 * Landmarks and hotels
 *   - Landmarks have fixed ratings; each different landmark in the park adds +0.50
 *     excitement to every landmark (the world tour, max +1.00). Guests inside get happy.
 *   - Hotel: guests queue to check in, then rest: energy back up, happier, less queasy.
 *     Every hotel also lifts the excitement of every thrill and landmark building by +0.20 (a resort
 *     park draws bigger crowds), and, if CONFIG.hotelSpawn is on, an open hotel welcomes a
 *     new guest onto its exit path every spawnEvery seconds (Roadside Inn 30, Grand and
 *     Palm Bay 25, Castle Keep 25, Orbit Sky 20) while the park is under its guest cap;
 *     richer hotels send richer guests (experimental: the guests are created by the plugin API, not the park gate).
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
    pyramidId: 'rhys.ride.golden_pyramid',
    towerId: 'rhys.ride.paris_tower',
    hotelId: 'rhys.ride.grand_hotel',
    innId: 'rhys.ride.roadside_inn',
    resortId: 'rhys.ride.palm_bay_resort',
    castleId: 'rhys.ride.castle_keep',
    orbitId: 'rhys.ride.orbit_sky',
    clockId: 'rhys.ride.clock_tower',
    colosseumId: 'rhys.ride.colosseum',
    libertyId: 'rhys.ride.liberty_statue',
    operaId: 'rhys.ride.opera_house',
    starId: 'rhys.ride.star_hotel',
    apexId: 'rhys.ride.apex_hyper',
    voltId: 'rhys.ride.volt_launch',

    landmarkHub: 40,            // +0.40 per other distinct landmark (world tour)
    maxLandmarkHub: 3,
    hotelBuzz: 20,              // +0.20 for every pack building (not the hotel) when a hotel exists

    // Experimental: hotels create arriving guests on the footpath by their exit.
    hotelSpawn: true,
    // (each hotel type has its own arrival rate and cash in THRILLS)
    hotelSpawnMargin: 10,       // stay this far under the park's suggested guest maximum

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
 * hub: buildings of the same hub boost each other (thrill / landmark); '' for none.
 * Hotels also have spawnEvery (seconds between arrivals, 0 = none) and cashMult (arrival cash
 * as a multiple of the park's average starting cash).
 * @type {{id: string, hub: string, excitement: number, intensity: number, nausea: number,
 *   happiness: number, energy: number, nauseaDelta: number, spawnEvery: number, cashMult: number}[]}
 */
var THRILLS = [
    // 4D motion seats: very exciting, queasy
    { id: CONFIG.domeId, hub: 'thrill', excitement: 780, intensity: 520, nausea: 180, happiness: 5, energy: 1, nauseaDelta: 5, spawnEvery: 0, cashMult: 1 },
    // gentle spectacle: happiest crowd, no nausea
    { id: CONFIG.cirqueId, hub: 'thrill', excitement: 690, intensity: 330, nausea: 30, happiness: 7, energy: 2, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    // scares: most intense, wakes guests up
    { id: CONFIG.screamId, hub: 'thrill', excitement: 820, intensity: 680, nausea: 160, happiness: 3, energy: 4, nauseaDelta: 4, spawnEvery: 0, cashMult: 1 },
    // landmarks: calm, big on excitement, everyone wants a photo
    { id: CONFIG.pyramidId, hub: 'landmark', excitement: 740, intensity: 280, nausea: 20, happiness: 6, energy: 0, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    { id: CONFIG.towerId, hub: 'landmark', excitement: 800, intensity: 300, nausea: 40, happiness: 5, energy: -1, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    { id: CONFIG.clockId, hub: 'landmark', excitement: 720, intensity: 150, nausea: 20, happiness: 5, energy: -1, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    { id: CONFIG.colosseumId, hub: 'landmark', excitement: 760, intensity: 260, nausea: 20, happiness: 6, energy: 0, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    { id: CONFIG.libertyId, hub: 'landmark', excitement: 780, intensity: 240, nausea: 30, happiness: 6, energy: -1, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    { id: CONFIG.operaId, hub: 'landmark', excitement: 700, intensity: 100, nausea: 0, happiness: 8, energy: 1, nauseaDelta: 0, spawnEvery: 0, cashMult: 1 },
    // hotels: guests queue to check in and rest; each type welcomes its own kind of guest
    { id: CONFIG.innId, hub: '', excitement: 450, intensity: 40, nausea: 0, happiness: 2, energy: 6, nauseaDelta: -6, spawnEvery: 30, cashMult: 0.7 },
    { id: CONFIG.hotelId, hub: '', excitement: 650, intensity: 50, nausea: 0, happiness: 4, energy: 10, nauseaDelta: -10, spawnEvery: 25, cashMult: 1.3 },
    { id: CONFIG.resortId, hub: '', excitement: 700, intensity: 60, nausea: 0, happiness: 8, energy: 8, nauseaDelta: -12, spawnEvery: 25, cashMult: 1.2 },
    { id: CONFIG.castleId, hub: '', excitement: 750, intensity: 120, nausea: 0, happiness: 6, energy: 7, nauseaDelta: -8, spawnEvery: 25, cashMult: 1.1 },
    { id: CONFIG.orbitId, hub: '', excitement: 800, intensity: 90, nausea: 0, happiness: 7, energy: 12, nauseaDelta: -12, spawnEvery: 20, cashMult: 1.7 },
    { id: CONFIG.starId, hub: '', excitement: 720, intensity: 70, nausea: 0, happiness: 7, energy: 9, nauseaDelta: -10, spawnEvery: 22, cashMult: 1.5 }
];

/** Number of hotel buildings of any type in the park. */
function hotelCount() {
    var n = 0;
    for (var i = 0; i < THRILLS.length; i++) {
        if (THRILLS[i].spawnEvery > 0) {
            n += ridesOf(THRILLS[i].id).length;
        }
    }
    return n;
}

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
                // hub bonus: other distinct pack buildings of the same hub in the park
                var spec = THRILLS[ti];
                var others = 0;
                for (var tj = 0; tj < THRILLS.length; tj++) {
                    if (tj !== ti && spec.hub !== '' && THRILLS[tj].hub === spec.hub && ridesOf(THRILLS[tj].id).length > 0) {
                        others++;
                    }
                }
                var hubUnit = spec.hub === 'landmark' ? CONFIG.landmarkHub : CONFIG.hubExcitement;
                var hubMax = spec.hub === 'landmark' ? CONFIG.maxLandmarkHub : CONFIG.maxHub;
                var resort = spec.spawnEvery === 0 && hotelCount() > 0 ? CONFIG.hotelBuzz : 0;
                e.excitement = spec.excitement + Math.min(others, hubMax) * hubUnit + resort;
                e.intensity = THRILLS[ti].intensity;
                e.nausea = THRILLS[ti].nausea;
                break;
            }
        }
    }

    // Headliner coasters keep their track-based ratings but draw on the thrill hub:
    // +0.40 excitement per distinct pack thrill building in the park (max +0.80).
    if (e.excitement > 0 && (isObject(ride, CONFIG.apexId) || isObject(ride, CONFIG.voltId))) {
        var kinds = 0;
        for (var tk = 0; tk < THRILLS.length; tk++) {
            if (THRILLS[tk].hub === 'thrill' && ridesOf(THRILLS[tk].id).length > 0) {
                kinds++;
            }
        }
        e.excitement += Math.min(kinds, CONFIG.maxHub) * CONFIG.hubExcitement;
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

/**
 * A flat footpath tile next to the ride's exit (preferred, like a guest leaving the ride) or
 * entrance, where a new guest can land. Returns null when there is none, so nothing spawns
 * rather than dropping a guest into thin air.
 * @param {RideStation} station
 * @returns {{x: number, y: number, z: number} | null}
 */
function spawnSpot(station) {
    var doors = [station.exit, station.entrance];
    var around = [[-1, 0], [1, 0], [0, -1], [0, 1]];
    for (var d = 0; d < doors.length; d++) {
        var door = doors[d];
        if (!door) {
            continue;
        }
        var tx = Math.floor(door.x / 32);
        var ty = Math.floor(door.y / 32);
        for (var pass = 0; pass < 2; pass++) {
            for (var a = 0; a < around.length; a++) {
                var tile = map.getTile(tx + around[a][0], ty + around[a][1]);
                for (var i = 0; i < tile.numElements; i++) {
                    var el = tile.getElement(i);
                    if (el.type !== 'footpath' || el.slopeDirection !== null || Math.abs(el.baseZ - door.z) > 8) {
                        continue;
                    }
                    // first pass: ordinary paths only; second pass: queue paths too
                    if (pass === 0 && el.isQueue) {
                        continue;
                    }
                    return { x: (tx + around[a][0]) * 32 + 16, y: (ty + around[a][1]) * 32 + 16, z: el.baseZ };
                }
            }
        }
    }
    return null;
}

/**
 * Experimental: an open hotel creates a guest on the footpath beside its exit every spawnEvery seconds
 * while the park is below its guest cap. The guest is created through the plugin API, so every
 * field a normal arrival would have is filled in here.
 */
function updateHotels() {
    if (!CONFIG.hotelSpawn) {
        return;
    }
    // Count real guest entities: guests created by the plugin are not added to park.guests
    // (the park recounts when a save is loaded), so that number can under-read.
    var guestsNow = -1;
    for (var ti = 0; ti < THRILLS.length; ti++) {
        var spec = THRILLS[ti];
        if (spec.spawnEvery <= 0 || seconds % spec.spawnEvery !== 0) {
            continue;
        }
        var hotels = ridesOf(spec.id);
        for (var i = 0; i < hotels.length; i++) {
            var hotel = hotels[i];
            if (hotel.status !== 'open') {
                continue;
            }
            if (guestsNow < 0) {
                guestsNow = map.getAllEntities('guest').length;
            }
            if (guestsNow >= park.suggestedGuestMaximum - CONFIG.hotelSpawnMargin) {
                continue;
            }
            var st = hotel.stations;
            var spot = st && st.length > 0 ? spawnSpot(st[0]) : null;
            if (!spot) {
                continue;                               // no footpath by the doors yet
            }
            var made = map.createEntity('guest', { x: spot.x, y: spot.y, z: spot.z });
            if (!made) {
                continue;                               // no free entity slots
            }
            guestsNow++;
            hotelGuestsCreated++;
            var guest = /** @type {Guest} */ (made);
            guest.cash = Math.max(200, Math.round(park.guestInitialCash * spec.cashMult));
            guest.happiness = Math.min(255, park.guestInitialHappiness + 20);
            guest.happinessTarget = guest.happiness;
            guest.energy = 128;                   // the engine caps energy at 128
            guest.energyTarget = 170;
            guest.hunger = 190;
            guest.thirst = 190;
            guest.nausea = 0;
            guest.nauseaTarget = 0;
            guest.toilet = 0;
            guest.mass = 70 + ((seconds * 7) % 40);
            guest.minIntensity = 0;
            guest.maxIntensity = 8 + (seconds % 6);
            guest.nauseaTolerance = 1 + (seconds % 3);
            guest.tshirtColour = (seconds * 5) % 32;
            guest.trousersColour = (seconds * 11) % 32;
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

// ----------------------------------------------------------------------
// control panel (Map menu > "2026 Expansion")
// ----------------------------------------------------------------------
/**
 * What the pack is doing in this park right now, as plain text lines.
 * Pure read of the map; safe to call any time.
 * @returns {string[]}
 */
function statusReport() {
    var thrills = 0, landmarks = 0, hotels = 0;
    for (var i = 0; i < THRILLS.length; i++) {
        var n = ridesOf(THRILLS[i].id).length;
        if (n === 0) {
            continue;
        }
        if (THRILLS[i].spawnEvery > 0) {
            hotels += n;
        } else if (THRILLS[i].hub === 'landmark') {
            landmarks++;
        } else if (THRILLS[i].hub === 'thrill') {
            thrills++;
        }
    }
    var lines = [];
    lines.push('Thrill buildings: ' + thrills + ' kinds (+' + (Math.min(Math.max(thrills - 1, 0), CONFIG.maxHub) * CONFIG.hubExcitement / 100).toFixed(2) + ' each)');
    lines.push('Landmarks: ' + landmarks + ' kinds (+' + (Math.min(Math.max(landmarks - 1, 0), CONFIG.maxLandmarkHub) * CONFIG.landmarkHub / 100).toFixed(2) + ' each)');
    lines.push('Hotels: ' + hotels + (hotels > 0 ? ' (+' + (CONFIG.hotelBuzz / 100).toFixed(2) + ' buzz on thrills and landmarks)' : ''));
    lines.push('Hotel arrivals: ' + (CONFIG.hotelSpawn ? 'on' : 'off'));
    lines.push('Guests created by hotels: ' + hotelGuestsCreated);
    return lines;
}

/** Guests that hotels have created since the plugin started. */
var hotelGuestsCreated = 0;

function openPanel() {
    if (typeof ui === 'undefined') {
        return;
    }
    var lines = statusReport();
    /** @type {WidgetDesc[]} */
    var widgets = [];
    for (var i = 0; i < lines.length; i++) {
        widgets.push({ type: 'label', x: 10, y: 20 + i * 14, width: 300, height: 12, text: lines[i] });
    }
    widgets.push({
        type: 'checkbox', x: 10, y: 20 + lines.length * 14 + 6, width: 300, height: 12,
        text: 'Hotels create arriving guests', isChecked: CONFIG.hotelSpawn,
        onChange: function (checked) { CONFIG.hotelSpawn = checked; }
    });
    ui.openWindow({
        classification: 'rct2-2026-expansion',
        title: '2026 Expansion',
        x: 100, y: 100, width: 320, height: 20 + lines.length * 14 + 30,
        widgets: widgets
    });
}

function main() {
    // The hook only matters for the host / single player, so it is cheap to always subscribe.
    context.subscribe('ride.ratings.calculate', onRatings);

    if (typeof ui !== 'undefined') {
        try {
            ui.registerMenuItem('2026 Expansion', openPanel);
        } catch (err) {
            console.log('[2026 Expansion] menu: ' + err);
        }
    }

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
            updateHotels();
            updatePurchases();
            updateAuras();
        } catch (err) {
            console.log('[2026 Expansion] ' + err);
        }
    });
}

registerPlugin({
    name: 'RCT2 2026 Expansion Logic',
    version: '5.1',
    authors: ['Rhys Lewis'],
    type: 'remote',
    licence: 'MIT',
    minApiVersion: 70,
    targetApiVersion: 100,
    main: main
});
