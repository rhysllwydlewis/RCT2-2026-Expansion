/// <reference path="./openrct2.d.ts" />
// @ts-check

/**
 * Rhys's Play Centre + Munchkin Munch Kiosk logic for OpenRCT2.
 *
 * Needs the two custom objects installed:
 *   rhys.ride.play_centre     - Indoor Play Centre (3x3)
 *   rhys.ride.munchkin_kiosk  - Munchkin Munch Kiosk (fruit juice + cookies)
 *
 * What it does
 * ------------
 * 1. Indoor Play Centre ratings: gentle enough that anyone rides it (low intensity, no
 *    nausea) but properly exciting, so thrill seekers and timid guests both queue up.
 *    Each Munchkin Munch Kiosk in the park makes it a better family day out (+0.30
 *    excitement per kiosk, up to 3 kiosks).
 * 2. While guests are inside the play centre they have fun (happiness and energy go up,
 *    nausea goes down) and work up an appetite (hunger and thirst drop), which sends them
 *    to the kiosk.
 * 3. Guests who buy fruit juice or cookies near a Munchkin Munch Kiosk get a treat bonus:
 *    happier, more energy, juice settles the stomach, cookies make them thirsty, and
 *    buying both counts as a "munchkin meal" with a bigger bonus.
 *
 * All numbers live in CONFIG so they are easy to tune.
 */

var CONFIG = {
    playId: 'rhys.ride.play_centre',
    kioskId: 'rhys.ride.munchkin_kiosk',

    // ratings are 2 decimal fixed point: 500 = 5.00
    baseExcitement: 500,
    baseIntensity: 250,
    baseNausea: 0,
    excitementPerKiosk: 30,
    maxKiosks: 3,

    // effects applied once per second to every guest currently inside the play centre
    playHappiness: 4,
    playEnergy: 3,
    playNauseaRelief: 8,
    playHunger: 2,
    playThirst: 3,
    appetiteFloor: 45,          // never drain hunger / thirst below this

    // treat bonus when a guest buys from a kiosk
    kioskRadius: 160,           // world units, 5 tiles
    treatHappiness: 30,
    treatEnergy: 25,
    juiceNauseaRelief: 25,
    cookieThirst: 12,
    juiceToilet: 15,
    mealHappiness: 20,

    ticksPerUpdate: 40          // 1 second at normal speed
};

var JUICE = 1;
var COOKIE = 2;

/** @param {number} v */
function clamp(v) {
    return Math.max(0, Math.min(255, v));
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

function countKiosks() {
    return findRides(function (r) { return isObject(r, CONFIG.kioskId); }).length;
}

/** Ratings for the play centre. */
function onRatings(/** @type {RideRatingsCalculateArgs} */ e) {
    var ride = map.getRide(e.rideId);
    if (!isObject(ride, CONFIG.playId)) {
        return;
    }
    var kiosks = Math.min(countKiosks(), CONFIG.maxKiosks);
    e.excitement = CONFIG.baseExcitement + kiosks * CONFIG.excitementPerKiosk;
    e.intensity = CONFIG.baseIntensity;
    e.nausea = CONFIG.baseNausea;
}

/** Guests currently inside any play centre. */
function guestsInPlayCentres() {
    var ids = [];
    var centres = findRides(function (r) { return isObject(r, CONFIG.playId); });
    for (var i = 0; i < centres.length; i++) {
        var vehicles = centres[i].vehicles;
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
    }
    return ids;
}

function updatePlayers() {
    var ids = guestsInPlayCentres();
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

/** Which kiosk snacks a guest is holding, as a bitmask. */
function snackMask(/** @type {Guest} */ guest) {
    var mask = 0;
    var items = guest.items;
    for (var i = 0; i < items.length; i++) {
        if (items[i].type === 'fruit_juice') {
            mask |= JUICE;
        } else if (items[i].type === 'cookie') {
            mask |= COOKIE;
        }
    }
    return mask;
}

/** @type {{[id: number]: number}} */
var lastSnacks = {};

function kioskPositions() {
    var kiosks = findRides(function (r) { return isObject(r, CONFIG.kioskId); });
    var spots = [];
    for (var i = 0; i < kiosks.length; i++) {
        var st = kiosks[i].stations;
        if (st && st.length > 0 && st[0].start) {
            spots.push({ x: st[0].start.x + 16, y: st[0].start.y + 16 });
        }
    }
    return spots;
}

/**
 * @param {{x: number, y: number}[]} spots
 * @param {Guest} guest
 */
function nearKiosk(spots, guest) {
    for (var i = 0; i < spots.length; i++) {
        var dx = guest.x - spots[i].x;
        var dy = guest.y - spots[i].y;
        if (dx * dx + dy * dy <= CONFIG.kioskRadius * CONFIG.kioskRadius) {
            return true;
        }
    }
    return false;
}

/** @param {Guest} guest @param {number} bought */
function applyTreat(guest, bought) {
    guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.treatHappiness);
    guest.energyTarget = clamp(guest.energyTarget + CONFIG.treatEnergy);
    if (bought & JUICE) {
        guest.nauseaTarget = clamp(guest.nauseaTarget - CONFIG.juiceNauseaRelief);
        guest.toilet = clamp(guest.toilet + CONFIG.juiceToilet);
    }
    if (bought & COOKIE) {
        guest.thirst = Math.max(CONFIG.appetiteFloor, guest.thirst - CONFIG.cookieThirst);
    }
    if ((bought & (JUICE | COOKIE)) === (JUICE | COOKIE)) {
        guest.happinessTarget = clamp(guest.happinessTarget + CONFIG.mealHappiness);
    }
}

function updateSnacks() {
    var spots = kioskPositions();
    var guests = map.getAllEntities('guest');
    var seen = {};
    for (var i = 0; i < guests.length; i++) {
        var guest = guests[i];
        var mask = snackMask(guest);
        var previous = lastSnacks[guest.id];
        seen[guest.id] = true;
        if (previous !== undefined) {
            var bought = mask & ~previous;
            if (bought && spots.length > 0 && nearKiosk(spots, guest)) {
                applyTreat(guest, bought);
            }
        }
        lastSnacks[guest.id] = mask;
    }
    // forget guests who have left
    for (var key in lastSnacks) {
        if (!seen[key]) {
            delete lastSnacks[key];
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
        try {
            updatePlayers();
            updateSnacks();
        } catch (err) {
            console.log('[Play Centre] ' + err);
        }
    });
}

registerPlugin({
    name: 'Rhys Play Centre Logic',
    version: '1.0',
    authors: ['Rhys Lewis'],
    type: 'remote',
    licence: 'MIT',
    minApiVersion: 70,
    targetApiVersion: 100,
    main: main
});
