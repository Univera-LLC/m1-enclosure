"""Check the delivered outside lips, draw STL sections and pack the local trial."""
import argparse
from math import sqrt
from pathlib import Path
import sys

import manifold3d as md

from build_d215 import HERE, REV, ROOT, fit, frozen, old, q

BASE, LID, PANEL = fit.f.BASE, fit.f.LID, fit.f.PANEL


def check_paths(out, name):
    # The pinned Ender profile centers each part at (115.5,115.5). The
    # registered XY envelope center is (-6,3.455). 04 prints upside down.
    file = out/'work-slices'/Path(name).with_suffix('.gcode')
    assert q.sha(file) == q.read(out/'print/slice-checks.json')['parts'][name]['toolpath_sha256']
    text = file.read_text(encoding='utf8')
    assert 'M83 ;' in text and 'G90 ;' in text and '\nM82 ' not in text
    start, end, sign = (3.0,3.4,1) if name == BASE else (4.8,5.6,-1)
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
                if rear > 57.4:
                    assert width > 0
                    hits.append((rear,width))
            x,y = nx,ny
        if z >= start:
            assert hits, (name,z,hits)
            inner=min(a-w/2 for a,w in hits)
            outer=max(a+w/2 for a,w in hits)
            assert 57.44 <= inner <= 57.66 and outer>=57.95, (name,z,hits)
            checks[z]=[round(inner,3),round(outer,3)]
    assert len(checks)==(3 if name==BASE else 5)
    return checks


def printed(out,name):
    row = q.read(out/'print/stl-checks.json')['parts'][name]
    return fit.f.printed(out/'print'/name, row)


def check_lips(out):
    panel=printed(out,PANEL)
    result={}
    for name,left,right,low,high in [(BASE,-84.1,72.1,8.70,9.50),(LID,-83.74,71.74,33.30,34.30)]:
        host=printed(out,name)
        original=fit.f.old_print(name,'2.12')
        # Keep the full bearing face except for the one concentric arc.
        core=q.box([left,57.54,low],[right,58.00,high])
        if name==LID:
            core-=q.box([38.21,57.4,33.2],[44.39,58.5,34.5])
        assert (core-host).volume()<.001
        assert (host-original-q.box([left-.11,57.539,low-.001],[right+.11,58.411,high+.001])).volume()<.01
        q.clear(host,q.box([left+.01,57.37,low+.001],[right-.01,57.539,high-.001]),'outside clearance')
        z=9.1 if name==BASE else 33.7
        face=panel ^ q.box([left+.1,57.2,z-.3],[right-.1,57.37,z+.3])
        for shift in [-.50,.17]:
            q.clear(face.translate([0,shift,0]),host,'isolated face free')
        assert q.overlap(face.translate([0,.20,0]),host)>1.8
        result[name]=dict(exposed_span_x_mm=[left,right],length_mm=round(right-left,2),
            bearing_y_mm=57.54,panel_face_y_mm=57.36,face_gap_mm=.18,
            overlap_height_mm=.8,stop_test_mm=.20,sliced_outside_wall=check_paths(out,name))
    tab=q.box([-71,58.10,9.4],[-58,78,12.96])
    tab_gap=tab.min_gap(printed(out,BASE),2.)
    q.near(tab_gap,.10,.002)
    result['ethernet_example_tab_gap_mm']=round(tab_gap,3)
    lid=printed(out,LID)
    # Trace the circular wall at three depths directly on the delivered STL.
    radial=[]
    for y in (57.55,57.88,58.40):
        for i in range(-30,31):
            dx=i/10
            z=fit.vertical(lid,41.3+dx,y,32,39)[0]
            radial.append((dx**2+(z-29.6)**2)**.5)
        for dx in (-3.1,3.1):
            q.near(fit.vertical(lid,41.3+dx,y,32,39)[0],33.30,.001)
    assert min(radial)>4.799 and max(radial)<4.802, (min(radial),max(radial))
    boot=fit.f.G.extrusion(fit.f.G.section(9.1,9.1,'round').translate([41.3,29.6]),57.59,82.59)
    gap=boot.min_gap(lid,2.)
    q.near(gap,.25,.025)
    result['audio_relief']=dict(axis_xz_mm=[41.3,29.6],radius_mm=4.80,
        nominal_chord_mm=round(2*sqrt(4.8**2-3.7**2),3),rise_mm=1.1,
        sampled_radius_range_mm=[round(min(radial),4),round(max(radial),4)],
        collar_diameter_mm=9.1,mesh_gap_mm=round(gap,4))
    return result


def drawing(out):
    # Compare actual X=0 sections with the panel in amber.
    def cut(m,z):
        yz = m.transform([[0,1,0,0],[0,0,1,0],[1,0,0,0]]).slice(0)
        return yz ^ md.CrossSection.square([8,3.9]).translate([51.8,z])

    def path(section,left,top,z,color):
        contours = []
        for poly in section.to_polygons():
            coords = [f'{left+(y-51.8)*40:.2f},{top+(z+3.9-h)*40:.2f}' for y,h in poly]
            contours.append('M'+' L'.join(coords)+' Z')
        return f'<path fill="{color}" fill-rule="evenodd" d="{" ".join(contours)}"/>'

    def label(x,y,s,size=18):
        return f'<text x="{x}" y="{y}" font-size="{size}">{s}</text>'

    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" font-family="Segoe UI, sans-serif" fill="#173449">'
    svg += '<rect width="1000" height="800" fill="#f5f8fa"/>'
    svg += label(36,45,'D2.15  /  Зовнішні бортики та кругла виїмка',30)
    svg += label(36,77,'Вигляд іззаду. Бірюзовим показано нові бортики, жовтим — панель 02.',18)
    body = printed(out,PANEL)
    face = body.rotate([90,0,0]).slice(57.325)
    def front(shape,color):
        paths=[]
        for poly in shape.to_polygons():
            coords = [f'{500-(x+6)*5.6:.2f},{304+y*5.6:.2f}' for x,y in poly]
            paths.append('M'+' L'.join(coords)+' Z')
        return f'<path fill="{color}" fill-rule="evenodd" d="{" ".join(paths)}"/>'
    svg += front(face,'#e5a348')
    for name in (BASE,LID):
        oldpart=fit.f.old_print(name,'2.12').rotate([90,0,0]).slice(57.8)
        newpart=printed(out,name).rotate([90,0,0]).slice(57.8)
        svg += front(oldpart ^ newpart,'#425f76')+front(newpart-oldpart,'#008378')
    svg += label(36,303,'Перекриття панелі зверху й знизу по 0,8 мм. Зазор до її зовнішньої площини 0,18 мм.')
    svg += label(36,343,'Переріз по центру. Зовнішня сторона праворуч →',23)
    svg += label(245,383,'D2.13  /  два бортики',20)+label(620,383,'D2.15  /  лише зовнішній',20)
    for name,z,top,title in [(LID,32.25,397,'04   Верх'),(BASE,6.78,567,'03   Низ')]:
        svg += label(36,top+83,title,21)
        original=cut(fit.f.old_print(name,'2.12'),z)
        for left,host in [(245,fit.f.old_print(name,'2.13')),(620,printed(out,name))]:
            svg += f'<rect x="{left}" y="{top}" width="320" height="156" fill="white"/>'
            svg += path(original,left,top,z,'#425f76')+path(cut(body,z),left,top,z,'#e5a348')
            svg += path(cut(host,z)-original,left,top,z,'#008378')
    svg += label(36,755,'Дуга R4,8 мм над аудіопортом. Для корпуса штекера Ø9,1 мм радіальний зазор становить 0,25 мм.',17)
    svg += label(36,781,'Посадку, доступ до засувки Ethernet і прогин після друку ще не перевірено.',17)
    return {'rear-lips.svg':svg+'</svg>\n'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('candidate',type=Path)
    out = ap.parse_args().candidate.resolve()
    if out==ROOT/'build' or not out.is_relative_to(ROOT/'build') or (out/'kit').exists():
        ap.error('Supply a new D2.15 build under build/.')
    report = q.read(out/'fit-validation.json')
    assert report['revision']==REV and report['status']=='passed'
    for name in (PANEL,fit.f.SADDLE):
        assert q.sha(frozen(name)) == q.sha(out/'print'/name)
    report['rear_lips'] = check_lips(out)
    q.write(out/'fit-validation.json',report)
    sys.path.insert(0,str(HERE.parent/'prototype-d210'))
    sample = q.module('sample215',HERE.parent/'prototype-d210/sample.py')
    sample.make(out,revision=REV,seat=old.SEAT,pocket_probe=fit.pockets)
    pack = q.module('pack215',HERE.parent/'prototype-d210/pack_fit.py')
    pack.pack(out,out/'kit',revision=REV,kit_name='d215-rear-lips.zip',support=HERE,
              drawing_fn=drawing,pocket_depth=3.70,floor_under_pilot=1.80,kit_date=(2026,12,29))


if __name__ == '__main__':
    main()
