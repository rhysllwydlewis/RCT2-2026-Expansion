#!/usr/bin/env python3
"""
Writes the two signature coaster train objects.

The track pieces and train sprites of a roller coaster are hard-coded / stored in the vanilla
RCT2 objects, so these re-use the vanilla sprites ($RCT2:OBJDATA references, which need your
RCT2 install, as OpenRCT2 itself does) and change what can be changed in JSON: name, colour
schemes, train length, weight, height limit and rating multipliers.

  rhys.ride.apex_hyper   Apex Hypercoaster   (hypercoaster track, light 8-car trains, taller hills)
  rhys.ride.volt_launch  Volt LIM Launch Coaster (LIM launched track, neon trains, intense)

Usage: make_coasters.py <objects_dir>
"""
import copy
import json
import os
import sys

SRC = os.environ.get('RCT2_OBJECTS', '/home/claude/work/objects/objects/rct2/ride')

SPECS = [
    dict(
        id='rhys.ride.apex_hyper', base='rct2.ride.arrt2',
        name='Apex Hypercoaster', desc='Lighter, longer trains and taller hills: more airtime, more speed',
        capacity='6 passengers per car',
        colours=[[["black", "bright_red", "yellow"]], [["dark_blue", "light_blue", "white"]], [["white", "bright_green", "black"]]],
        props=dict(maxHeight=60, ratingMultiplier={"excitement": 22, "intensity": 6}),
        mass=0.82, cars_max=10,
    ),
    dict(
        id='rhys.ride.volt_launch', base='rct2.ride.premt1',
        name='Volt LIM Launch Coaster', desc='Electric-neon trains fired off the line by magnets: short, savage and loud',
        capacity='4 passengers per car',
        colours=[[["bright_purple", "light_blue", "yellow"]], [["black", "bright_green", "white"]], [["bright_pink", "black", "yellow"]]],
        props=dict(ratingMultiplier={"excitement": 20, "intensity": 8}),
        mass=0.9, cars_max=7,
    ),
]


def main():
    root = sys.argv[1]
    for sp in SPECS:
        with open(os.path.join(SRC, sp['base'] + '.json')) as fh:
            d = json.load(fh)
        p = d['properties']
        p['carColours'] = sp['colours']
        p.update(copy.deepcopy(sp['props']))
        p['maxCarsPerTrain'] = sp['cars_max']
        p['buildMenuPriority'] = 0
        for car in p['cars']:
            car['mass'] = int(car['mass'] * sp['mass'])
        obj = {
            "id": sp['id'], "authors": ["Rhys Lewis"], "version": "1.0", "sourceGame": "custom",
            "objectType": "ride", "properties": p, "images": d['images'],
            "strings": {
                "name": {"en-GB": sp['name'], "en-US": sp['name']},
                "description": {"en-GB": sp['desc'], "en-US": sp['desc']},
                "capacity": {"en-GB": sp['capacity'], "en-US": sp['capacity']},
            },
        }
        folder = os.path.join(root, 'custom', 'ride', sp['id'])
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'object.json'), 'w') as fh:
            json.dump(obj, fh, indent=4, ensure_ascii=False)
            fh.write('\n')
        print('wrote', sp['id'])


if __name__ == '__main__':
    main()
