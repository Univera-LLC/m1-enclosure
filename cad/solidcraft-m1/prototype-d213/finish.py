"""Check the delivered rear channels, draw STL sections and pack the local trial."""
import argparse
from pathlib import Path
import sys

import manifold3d as md

from build_d213 import HERE, REV, ROOT, fit, frozen, old, q

BASE, LID, PANEL = fit.f.BASE, fit.f.LID, fit.f.PANEL


def printed(out, name):
    row = q.read(out/'print/stl-checks.json')['parts'][name]
    return fit.f.printed(out/'print'/name, row)


def check_paths(out, name):
    # The pinned Ender profile centers each part at (115.5,115.5). The
    # registered XY envelope center is (-6,3.455). 04 prints upside down.
    file = out/'work-slices'/Path(name).with_suffix('.gcode')
    assert q.sha(file) == q.read(out/'print/slice-checks.json')['parts'][name]['toolpath_sha256']
    text = file.read_text(encoding='utf8')
    assert 'M83 ;' in text and 'G90 ;' in text and '\nM82 ' not in text
    start, end, sign = (2.8,4.8,1) if name == BASE else (4.8,6.4,-1)
    x = y = width = 0
    checks = {}
    for layer in text.split(';Z:')[1:]:
        z = float(layer.split()[0])
        if z > end:
            break
        hits = []
        for line in layer.splitlines():
            if line.startswith(';WIDTH:'):
                width = float(line[7:])
            if not line.startswith(('G0 ','G1 ')):
                continue
            v = {s[0]:float(s[1:]) for s in line.partition(';')[0].split()[1:] if s[0] in 'XYE'}
            nx,ny = v.get('X',x),v.get('Y',y)
            if z >= start and min(x,nx) <= 121.5 < max(x,nx) and v.get('E',0)>0:
                hit = y+(ny-y)*(121.5-x)/(nx-x)
                rear = 3.455+sign*(hit-115.5)
                if rear > 53:
                    assert width > 0
                    hits.append((rear,width))
            x,y = nx,ny
        if z >= start:
            inner = [a+w/2 for a,w in hits if a<56]
            outer = [a-w/2 for a,w in hits if a>=56]
            assert min(len(inner),len(outer)) >= 2, (name,z,hits)
            gap = min(outer)-max(inner)
            assert gap >= (2.75 if name==BASE else 2.95), (name,z,hits)
            checks[z] = round(gap,3)
    assert len(checks) == (11 if name==BASE else 9)
    return checks


def check_channels(out):
    panel = printed(out,PANEL)
    result = {}
    for name,z,thickness in [(BASE,9.6,2.4),(LID,33.3,2.6)]:
        host = printed(out,name)
        for x in (-48,-25,0,15,30,64):
            def walls(m):
                return [h.position[1] for h in m.ray_cast([x,53,z],[x,59,z])]
            a,b,c,d = walls(host)
            u,v = walls(panel)
            q.near([b-a,u-b,v-u,c-v,d-c],[1.2,.18,thickness,.18,.87],.002)
        # Isolate the midspan so end stops cannot produce a false positive.
        strip = panel ^ q.box([-20,54,z-.26],[20,58,z+.26])
        for direction in (-1,1):
            q.clear(strip.translate([0,.17*direction,0]),host,'free at 0.17')
            assert q.overlap(strip.translate([0,.20*direction,0]),host) > .35
            q.clear(strip.translate([0,.20*direction,0]),fit.f.old_print(name,'2.12'),'open D2.12 shelf')
        result[name] = dict(section_z_mm=z, straight_width_mm=round(c-b,3),
            panel_thickness_mm=thickness, clearance_each_side_mm=.18,
            probe_x_mm=[-48,-25,0,15,30,64], isolated_strip_free_at_mm=.17,
            isolated_strip_interference_at_mm=.20, center_sliced_width_by_bed_z_mm=check_paths(out,name))
    return result


def drawing(out):
    # Actual common X=0 print sections. Highlight the added material only.
    def cut(m,z):
        yz = m.transform([[0,1,0,0],[0,0,1,0],[1,0,0,0]]).slice(0)
        return yz ^ md.CrossSection.square([8,6]).translate([51.8,z])

    def path(section,left,top,z,color):
        contours = []
        for poly in section.to_polygons():
            coords = [f'{left+(y-51.8)*40:.2f},{top+(z+6-h)*40:.2f}' for y,h in poly]
            contours.append('M'+' L'.join(coords)+' Z')
        return f'<path fill="{color}" fill-rule="evenodd" d="{" ".join(contours)}"/>'

    def label(x,y,s,size=18):
        return f'<text x="{x}" y="{y}" font-size="{size}">{s}</text>'

    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 780" font-family="Segoe UI, sans-serif" fill="#173449">'
    svg += '<rect width="1000" height="780" fill="#f5f8fa"/>'
    svg += label(35,48,'Посадка задньої панелі 02',30)
    svg += label(35,80,'Переріз STL при X = 0 мм    ·    Ліворуч усередину корпуса, праворуч назовні')
    svg += label(245,126,'D2.12  /  полиця',22)+label(620,126,'D2.13  /  паз із фасками',22)
    for name,z,top,title,width,depth in [(LID,31,150,'04   Верх',2.96,1.60),(BASE,6,425,'03   Низ',2.76,2.10)]:
        before = cut(fit.f.old_print(name,'2.12'),z)
        after = cut(printed(out,name),z)
        panel = cut(printed(out,PANEL),z)
        svg += label(35,top+92,title,21)
        svg += label(35,top+129,f'Паз {width:.2f} мм'.replace('.',','))
        svg += label(35,top+159,f'Захід {depth:.2f} мм'.replace('.',','))
        for left in (245,620):
            svg += f'<rect x="{left}" y="{top}" width="320" height="240" fill="white"/>'
            svg += path(before,left,top,z,'#425f76')+path(panel,left,top,z,'#e5a348')
            if left==620:
                svg += path(after-before,left,top,z,'#008378')
    for left,color,title in [(36,'#425f76','Корпус D2.12'),(245,'#e5a348','Незмінена панель 02'),(544,'#008378','Додані бортики 03 і 04')]:
        svg += f'<rect x="{left}" y="697" width="18" height="18" fill="{color}"/>'
        svg += label(left+27,713,title)
    svg += label(35,754,'Номінальний зазор на прямих ділянках по 0,18 мм. Посадку після друку ще не перевірено.',17)
    return {'rear-channels.svg':svg+'</svg>\n'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('candidate',type=Path)
    out = ap.parse_args().candidate.resolve()
    if out==ROOT/'build' or not out.is_relative_to(ROOT/'build') or (out/'kit').exists():
        ap.error('Supply a new D2.13 build under build/.')
    report = q.read(out/'fit-validation.json')
    assert report['revision']==REV and report['status']=='passed'
    for name in (PANEL,fit.f.SADDLE):
        assert q.sha(frozen(name)) == q.sha(out/'print'/name)
    report['rear_channels'] = check_channels(out)
    q.write(out/'fit-validation.json',report)
    sys.path.insert(0,str(HERE.parent/'prototype-d210'))
    sample = q.module('sample213',HERE.parent/'prototype-d210/sample.py')
    sample.make(out,revision=REV,seat=old.SEAT,pocket_probe=fit.pockets)
    pack = q.module('pack213',HERE.parent/'prototype-d210/pack_fit.py')
    pack.pack(out,out/'kit',revision=REV,kit_name='d213-rear-channels.zip',support=HERE,
              drawing_fn=drawing,pocket_depth=3.70,floor_under_pilot=1.80,kit_date=(2026,12,29))


if __name__ == '__main__':
    main()
