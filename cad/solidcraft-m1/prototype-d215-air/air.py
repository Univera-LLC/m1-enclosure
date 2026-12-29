"""D2.15 Air 01. Mesh study, registered mm, +Y rear and +Z up. No rendering."""
import argparse
from itertools import combinations, pairwise
from math import sin, cos
from pathlib import Path
import shutil
import sys

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'prototype-d215'))
from build_d215 import ROOT, fit, old, q
BASE,LID = fit.f.BASE,fit.f.LID

D = HERE.parent/'prototype-d215/candidate'
REV = 'D2.15 Air 01'
SAMPLE = 'Air-front-sample.stl'
CS = md.CrossSection
SOURCE = q.read(D/'stl-checks.json')['parts']
CAD = q.read(D/'cad-validation.json')


def rounded(vertices, inset, radius):
    # The three shifted lines meet on an incenter-scaled triangle. Sweep
    # a disk around that triangle for tangent arcs, including at acute tips.
    p = np.array(vertices)
    sides = np.linalg.norm(np.roll(p,1,axis=0)-np.roll(p,-1,axis=0),axis=1)
    center = sides @ p / sides.sum()
    r = abs(np.linalg.det(p[1:]-p[0])) / sides.sum()
    if r < inset + 1.28:
        return None
    radius = min(radius, .62*(r-inset))
    inner = center + (p-center)*(1-(inset+radius)/r)
    loop = CS([inner],md.FillRule.EvenOdd).offset(radius,circular_segments=40)
    return loop.to_polygons()[0]


def field(front):
    # ASSUMED. Staggered nodes are sheared together so adjacent holes
    # share a rib, with larger apertures in the M1 region.
    def point(i,j):
        u = i + .5*(j%2)
        if front:
            x = -56.8 + 12.5*u
            z = [8.65,16.9,25.7,34.15][j]
            x += 1.65*sin(.91*u+.93*j) + 1.3*sin(j*1.5)
            # Level edges let the slicer bridge inverted openings in one layer.
            return x,z
        x = -73 + u*14.0
        y = -41.8 + j*11.4
        return (x + 2.9*sin(.83*u+.72*j) + 2.6*sin(.95*j),
                y + 2.9*sin(.78*u-.54*j)+1.6*sin(1.05*j+.48*u))

    polygons=[]
    for j in range(3 if front else 8):
        for i in range(-1,10 if front else 11):
            for row,adj in ((j,j+1),(j+1,j)):
                pts = [point(i,row),point(i+1,row),point(i+row%2,adj)]
                x,y = np.mean(pts,axis=0)
                if front:
                    fade = max(0,(abs(x+12)-28)/21)
                    pad = .93 + .80*fade**1.5
                    radius = 1.06
                else:
                    t = ((x+16-.27*y)/75)**2 + ((y-4)/52)**2
                    pad = .96 + 1.60*max(0,t-.35)**1.3
                    radius = 1.35 + .24*cos(.08*x-.07*y)
                hole = rounded(pts,pad,radius)
                if hole is None:
                    continue
                lo,hi = hole.min(0),hole.max(0)
                if front:
                    if lo[0]<-56.8 or hi[0]>42.5 or lo[1]<9 or hi[1]>34.4:
                        continue
                elif lo[0]<-71.8 or hi[0]>66 or lo[1]<-43.3 or hi[1]>49.5:
                    continue
                polygons.append(hole)
    return polygons


def cut(body, front):
    holes = CS(field(front))
    if front:
        # Restore only the five old through slots within the 2.4 mm wall.
        blank = body + q.box([-50,-51.5,8.8],[16,-49.1,14])
        cutter = holes.extrude(3).rotate([90,0,0]).translate([0,-48.8,0])
    else:
        blank = body + q.box([-49,-26,36.5],[16,35,38.9])
        cutter = holes.extrude(3).translate([0,0,36.2])
    q.near(q.overlap(blank,cutter),holes.area()*2.4,.01)
    return blank-cutter,holes


def contours(body,front):
    # Through-wall sections in XZ for the nose, XY for the lid.
    section = body.rotate([-90,0,0]).slice(50.3) if front else body.slice(37.7)
    return [p[::-1] for p in section.to_polygons() if
            np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))<0
            and (front or (p[:,0].min()>-72 and p[:,1].min()>-44 and p[:,1].max()<50))]


def web(polys):
    # Exact shortest solid distance between neighbouring opening contours.
    solids = [CS([p]).extrude(1) for p in polys]
    bounds = np.array([q.bounds(m) for m in solids])
    gap = 100.
    for i,j in combinations(range(len(polys)),2):
        if np.max(np.maximum(bounds[i,0]-bounds[j,1],bounds[j,0]-bounds[i,1]))<gap:
            gap = min(gap,solids[i].min_gap(solids[j],gap))
    return round(gap,4)


def stats(polys,front):
    a=CS(polys)
    row=dict(holes=len(polys),open_mm2=round(a.area(),2),min_web_mm=web(polys))
    if not front:
        # SOURCE registered 23-fin reference envelope, excluding power slots.
        rect = CS.square([70.,51.5]).translate([-51.8,-20.15])
        row['over_sink_mm2']=round((a^rect).area(),2)
    return row


def export(model,row,path):
    mesh=model.rotate(row['rotation_xyz_deg']).translate(row['registered_to_bed_translation_mm']).to_mesh64()
    tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(path)
    row['sha256']=q.sha(path)
    actual=fit.f.printed(path,row)
    row['volume_mm3']=round(actual.volume(),3)
    return actual


def assembly(geometry,parts):
    items={SOURCE[n]['body']:m for n,m in parts.items()}
    for group,names in CAD['groups'].items():
        if group in ('base','lid','saddle','panel'):
            continue
        file=geometry/(group+'.glb')
        assert q.sha(file)==CAD['geometry_sha256'][file.name]
        items.update(fit.q.objects(file,names))
    file=D/'mac-board-reference.glb'
    assert q.sha(file)==CAD['owner_board_sha256']
    sc=tm.load_scene(file,process=False)
    nodes=[n for n in sc.graph.nodes_geometry if '__SOURCE_20_' in n or n.endswith('owner-23-crest-field') or '__D26_' in n]
    items['Mac']=q.shape(np.concatenate([q.triangles(sc,n) for n in nodes]))
    assert len(items)==17
    pairs=0
    for (a,m),(b,n) in combinations(items.items(),2):
        if a in ('D2_MONO_BASE','D2_TOP_COVER') or b in ('D2_MONO_BASE','D2_TOP_COVER'):
            q.clear(m,n,(a,b))
            pairs+=1
    assert pairs==31
    return items


def paths(items,parts):
    # Reuse the original inner channels. Jog within the front plenum and
    # the 2.1 mm gap above the fins. Every swept square is checked again.
    openings={}
    for n in (BASE,LID):
        free=CS(contours(parts[n],n==BASE)).offset(-1.06,circular_segments=32)
        pts=[]
        for poly in free.to_polygons():
            pts.extend([poly.mean(0),*poly])
        openings[n]=np.array(pts)
    result={}
    source=q.read(D/'fit-validation.json')['air_corridors']
    for name,path in source.items():
        if name!='power':
            x,y,z=path[-1]
            u,v=min(openings[LID],key=lambda p:np.linalg.norm(p-[x,y]))
            path=path[:-1]+[[x,y,35.45],[u,y,35.45],[u,v,35.45],[u,v,z]]
            if name.endswith('nose'):
                a,b=min(openings[BASE],key=lambda p:np.linalg.norm(p-[x,11.25]))
                path=[[a,-54,b],[a,-48.1,b],[x,-48.1,b],[x,-48.1,11.25]]+path[1:]
        for a,b in pairwise(path):
            probe=q.box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for k,m in items.items():
                q.clear(probe,m,(name,k,a,b))
        result[name]=path
    assert len(result)==21
    return result


def build(out,geometry):
    dest=out/'print'
    dest.mkdir(parents=True)
    rows=q.read(D/'stl-checks.json')['parts']
    report=dict(revision=REV,units='mm',source='D2.15 print STL, +Y rear +Z up, Z6 underside',
                physical_status='NOT TESTED',scope='Mesh experiment. No thermal, powered or mechanical acceptance.')
    parts={}
    for name,row in rows.items():
        original=fit.f.printed(D/name,row)
        if name not in (BASE,LID):
            shutil.copyfile(D/name,dest/name)
            parts[name]=original
            continue
        front=name==BASE
        model,holes=cut(original,front)
        actual=export(model,row,dest/name)
        parts[name]=actual
        before,after=contours(original,front),contours(actual,front)
        assert len(after)==len(holes.to_polygons())
        q.near(CS(after).area(),holes.area(),.02)
        zone=(q.box([-57,-51.501,8.79],[43,-49.099,34.5]) if front else
              q.box([-72,-44,36.499],[67,50,38.901]))
        for diff in [actual-original,original-actual]:
            assert (diff-zone).volume()<.01
        key='front' if front else 'lid_main'
        report[key]={'D2.15':stats(before,front),'Air':stats(after,front)}
        print(key,report[key],flush=True)
        assert report[key]['Air']['min_web_mm']>=1.85
    # Take the entire perforated face, plus a short return for bed adhesion.
    sample=parts[BASE]^q.box([-58,-52,5.9],[43.5,-41.5,36.6])
    record=dict(rotation_xyz_deg=[0,0,0],registered_to_bed_translation_mm=[58,51.5,-6],
                size_xyz_mm=[101.5,10,30.5],closed_shells=1)
    coupon=export(sample,record,dest/SAMPLE)
    assert (CS(contours(coupon,True)) - CS(contours(parts[BASE],True))).area()<.002
    assert (CS(contours(parts[BASE],True)) - CS(contours(coupon,True))).area()<.002
    report['sample']={SAMPLE:record}
    q.write(dest/'stl-checks.json',dict(revision=REV,parts=rows,physical_status='NOT TESTED'))
    items=assembly(geometry,parts)
    report['changed_part_pairs_checked']=31
    report['air_corridors_1p4_mm']=paths(items,parts)
    print('Passed 31 seated pairs and 21 geometric paths.',flush=True)
    q.write(dest/'air-checks.json',report)
    return {**rows,SAMPLE:record}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('--geometry',type=Path,required=True,help='D2.15 build geometry directory with verified GLB files')
    args=ap.parse_args()
    out=args.output.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'build') or not __debug__:
        ap.error('Use a fresh directory under build/ with assertions enabled.')
    rows=build(out,args.geometry)
    _,slicer,versions=old.prev.prior.cad_build.toolchain()
    check=q.module('air_slicer',HERE.parent/'prototype-d2/check_slices.py')
    check.TMP=out/'work-slices'
    cfg,profile=check.config(slicer)
    assert profile==q.read(D/'slice-checks.json')['vendor_ini_sha256']
    sliced={}
    for name in (BASE,LID,SAMPLE):
        rec=check.slice_one(slicer,cfg,out/'print'/name)
        assert rows[name]['sha256']==rec['input_sha256']
        print(name,rec['layers'],rec['warnings'],flush=True)
        assert not rec['warnings'],rec
        sliced[name]=rec
    q.write(out/'print/slice-checks.json',dict(revision=REV,parts=sliced,physical_status='NOT TESTED',
             presets=check.PRESETS,slicer=versions['slicer'],vendor_ini_sha256=profile))
    lip_check=q.module('air_lips',HERE.parent/'prototype-d215/finish.py')
    q.write(out/'print/rear-paths.json',{name:lip_check.check_paths(out,name) for name in (BASE,LID)})
    for name in ('THIRD_PARTY.md','LICENSE','CREDITS.txt','FIT-FIRST.md'):
        shutil.copyfile(D/name,out/'print'/name)
    with (out/'print/CREDITS.txt').open('a',encoding='utf8') as f:
        f.write('\nD2.15 Air 01 local experiment. Modified front and lid perforations,\nfront wall sample and comparison viewer. No physical acceptance.\n')
    shutil.copyfile(HERE.parent/'viewer/node_modules/three/LICENSE',out/'print/THREE-LICENSE.txt')
