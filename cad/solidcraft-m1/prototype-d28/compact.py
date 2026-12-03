"""D2.8 compact enclosure. Native feature dimensions, mm in the D2.7 Mac registration frame.

The table is Z=3.00; the board and port references stay in their original coordinates.
No reference mesh or PCB, fastener, or plastic part is scaled.
"""
from pathlib import Path
import sys
from unittest.mock import patch

CAD = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(CAD/'prototype-d26'), str(CAD/'prototype-d27')]
import geometry as d27
import mount_d22

d26 = d27.d26
base, d1, power = d27.base, d27.d1, d27.power
block, cyl, cmd = d26.block, d26.cyl, d1.cmd
FILES = {k: v for k, v in d26.FILES.items() if k not in ('blank', 'blank_screws')}
NAMES = sum(FILES.values(), [])
PLASTICS = [n for n in d26.PLASTICS if n != base.BLANK]
FRONT, INNER_FRONT, ROOF_UNDER, ROOF_TOP = -53.50, -51.10, 39.60, 42.
TABLE, FLOOR, FLOOR_TOP = 3., 6., 8.40
ROOF_DROP = 4.
FRONT_ADVANCE = 8.
LID_AXES = [(-62., -47.), (70., -47.), *base.LID_AXES[2:]]


def shell():
    a = base.rounded_blank(base.BASE, -92.5, FRONT, FLOOR, 77.5, 60.5, ROOF_UNDER, 4.5,
                           'Compact D2.8 bathtub; continuous button-free front')
    a += base.rounded_blank('D28_CAVITY', -90.1, INNER_FRONT, FLOOR_TOP, 75.1, 64.1, 40.2, 2.1,
                            '2.40 mm inner skin with rounded front corners')
    a += [base.combine(base.BASE, 'D28_CAVITY', 'cut'),
          block(base.BASE, 'cut', -94., 54.5, FLOOR_TOP, 79., 62., 40.2, 'Open rear for panel and vertical guides')]
    a += base.rounded_blank(base.LID, -92.5, FRONT, ROOF_UNDER, 77.5, 60.5, ROOF_TOP, 4.5,
                            'Compact removable lid; broad planar outside print face')
    a += [cmd('solid.chamfer', body=base.LID, edges=[[0., FRONT, ROOF_TOP]], distance=.45,
              name='Soft outside lid rim')]
    # Move both ends of the ten intake slots: the shorter footprint retains their open area.
    lower = [(x, base.d.b.IN_SPAN[0]+FRONT_ADVANCE, base.d.b.IN_SPAN[1]+FRONT_ADVANCE, base.d.b.IN_W)
             for x in base.MAIN_LANES]
    lower += [(x, lo, hi, base.d.b.PD_W) for x in base.POWER_LANES for lo, hi in base.FLOOR_POWER_SPANS[x]]
    upper = [(x, lo, hi, base.d.b.VENT_W) for x in base.MAIN_LANES for lo, hi in base.d.b.ROOF_SPANS]
    upper += [(x, lo, hi, base.d.b.PD_W) for x in base.POWER_LANES for lo, hi in base.LID_POWER_SPANS[x]]
    a += base.rounded_slots(base.BASE, lower, FLOOR-.12, FLOOR_TOP+.12, 'Repositioned floor intake banks')
    a += base.rounded_slots(base.LID, upper, ROOF_UNDER-.12, ROOF_TOP+.12, 'Exhaust banks at lower roof plane')
    for i in range(0, 10, 2):
        x0, x1 = sorted((base.MAIN_LANES[i], base.MAIN_LANES[i+1]))
        a += d1.b.rounded_xz('D28_INTAKE_TOOL', x0-2.38, x1+2.38, FRONT-.2, INNER_FRONT+.3,
                             9.10, 13.45, 1.55, 'new', 'Low intake through the relocated front wall')
        a.append(base.combine(base.BASE, 'D28_INTAKE_TOOL', 'cut'))
    for (x,y), n in zip(base.FOOT_AXES, base.FEET):
        a += [cyl(n,'new',[x,y,TABLE],12.,FLOOR-TABLE,'D2.8 3 mm adhesive elastomer foot'),
              d1.c.fil(n,[[x+6.,y,TABLE]],.5)]
    return a


def chassis():
    # Keep D2.7 flat Mac rings, rear anti-tip supports and antenna tab rests.
    seats = [op for op in base.board_seats() if op['params'].get('name') !=
             'Short registering shoulder inside SOURCE 4.4 mm bore']
    # Reuse the screw head and seat profiles at new locations. The +X front
    # screw is also displaced outboard so its pillar clears the round RF reference.
    with patch.object(base, 'LID_AXES', LID_AXES):
        fix = base.lid_attachment()
    for op in fix:
        p = op['params']
        if 'corner' in p:
            if p['corner'][2] < 10:  # floor-rooted fixed-wall socket
                p['height'] -= ROOF_DROP
                if p['name'].startswith('Front lid socket'):
                    p['corner'][1] += FRONT_ADVANCE
            else:  # lid registration tabs retain their depth of engagement
                p['corner'][2] -= ROOF_DROP
                if p['name'].startswith('Front register:'):
                    p['corner'][1] += FRONT_ADVANCE
        elif 'base' in p:
            p['base'][2] -= ROOF_DROP
        else:
            for edge in p['edges']:
                edge[2] -= ROOF_DROP
    return shell() + seats + fix + base.antenna_saddles()


def rear():
    # The connector field, panel thickness and eight mouth axes do not move.
    # Only the top perimeter, panel stop and two guide stations move down.
    with patch.object(d26, 'ZTOP', d26.ZTOP-ROOF_DROP):
        panel = d26.panel()
    for op in panel:
        p = op['params']
        if p.get('name','').startswith('2.60 mm field;'):
            p['height'] = 36.85 - p['corner'][2]
        if p.get('name','').startswith('Open upper guide seat;'):
            p['corner'][2] -= ROOF_DROP
    with patch.object(mount_d22, 'TOP', ROOF_UNDER):
        mount = d26.mount()
    upper_section = False
    for op in mount:
        kind, p = op['command'], op['params']
        if p.get('name') == '0.20 mm above seated panel':
            p['corner'][2] -= ROOF_DROP
        if kind == 'sketch.create':
            upper_section = p['name'].startswith('Chamfered inward top pad')
        elif kind == 'sketch.finish':
            upper_section = False
        elif upper_section and kind == 'sketch.line':
            p['points'] = [[y, z-ROOF_DROP] for y, z in p['points']]
    return panel + mount


def shorten_roots(ops):
    # Only shorten tall roots to meet the new roof. Operative shell, laminate
    # and fork stops retain their D2.7 tips, preserving their assembly gaps.
    for op in ops:
        p = op['params']
        if op['command'] == 'solid.box' and p.get('operation') == 'join' and base.LID in p.get('targets',[]):
            if p['corner'][2] + p['height'] > 43.59:
                assert p['corner'][2] < ROOF_UNDER
                p['height'] -= ROOF_DROP
    return ops


def groups():
    original = d27.groups()
    return [('Compact tub, 3 mm feet, revised vents and flat Mac datums', chassis()),
            ('Unchanged two-peg carrier and gauges, shortened lid keeper roots', shorten_roots(original[1][1])),
            ('Lower flat rear panel with unchanged mouth field and revised upper guides', rear()),
            original[3],
            ('USB-C metal stops with retained contact stations', shorten_roots(original[4][1]))]
