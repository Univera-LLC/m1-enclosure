"""D2.12 cold-fit candidate. Dimensions in registered mm, +Y rear, +Z up. No renderer."""
import argparse
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'prototype-d211'))
import build_d211 as parent

q, prev, ROOT, FILES = parent.q, parent.prev, parent.ROOT, parent.FILES
DROP, FLOOR, SEAT, PILOT_BOTTOM = 1.0, 8.4, 11.5, 7.8
AXES = prev.prior.AXES
REV = 'D2.12'


def frozen(name, kind='downloads'):
    record = q.read(ROOT/'release/d2.11-manifest.json')['files'][f'{kind}/d2.11/{name}']
    path = ROOT/record['source']
    assert q.sha(path) == record['sha256'] and path.stat().st_size == record['bytes'], name
    return path


def lower(p):
    for key in ('base','corner'):
        if key in p:
            p[key][2] -= DROP
    for e in p.get('edges',[]):
        e[2] -= DROP


def design():
    # Re-evaluate the native Mac openings, panel guides, rim, and four supports.
    # The eight rigid lid/module interfaces are specified from D2.11 below.
    before = parent.groups()
    with patch.multiple(prev, DROP=prev.DROP+DROP, RAMP_DROP=prev.RAMP_DROP+DROP, SEAT=SEAT):
        groups = parent.groups()
    for op in groups[0][1]:
        p = op['params']; n = p.get('name','')
        if n.startswith('Mac A/B bearing'):
            p['name'] = 'D2.12 A/B bearing Z11.50, 3.10 above the inner floor'
        elif n.startswith('Trial 3.20 mm pilot'):
            p.update(name='Short M2.5 trial, 3.70 deep with 1.80 closed floor',height=SEAT-PILOT_BOTTOM+.2)
            p['base'][2] = PILOT_BOTTOM
        elif n == 'M3 plastic-forming pilot in fixed wall':
            lower(p); p['height'] += DROP  # same blind depth and lid-screw end clearance as D2.11
        elif n == 'Antenna 14 folded tab block':
            p['distance']-=DROP
        elif n == 'Antenna 14 folded tab loose slot section':
            p['offset']-=DROP
    # Move the power openings and pockets as a set; preserve the lower cam/ledge.
    tool = False
    for op in groups[2][1]:
        p = op['params']; n = p.get('name',''); cmd = op['command']
        if n.startswith('2.60 mm field;'):
            p['corner'][2] -= DROP; p['height'] += DROP  # retain the full-depth rib below RJ
        if n.startswith(('PD metal-tip capsule','Commercial CMTPD blind metal-body seat')):
            lower(p)
        if cmd=='solid.box':
            tool = n.startswith(('Only FR4/solder relief','PD saddle footprint','Upper metal-ear service track','PD inboard root & nose'))
        if tool and cmd in ('solid.box','solid.fillet'):
            lower(p)
        if cmd=='solid.combine':
            tool=False
    # Start from the finished D2.11 carrier/keepers so translating the complete
    # lid moves its stops by exactly the same amount as the boards and socket.
    power = before[1][1]
    electronics = set(FILES['boards']+FILES['population']+FILES['socket'])
    shorten = ('PD edge seat','Mini560 edge seat','Mini560 end foot','Full-height buttress',
               'Metal-only thrust face','Lower shell shelf','Outside lateral shell shoe')
    for op in power:
        p=op['params']; n=p['name']; names=set(p.get('targets',[]))|{p.get('body_name')}
        if electronics & names or FILES['lid'][0] in names or n.startswith(('PD open 2.2','Mini560 open 2.2','Mini560 end fence')):
            lower(p)
        elif n.startswith(shorten):
            p['height'] -= DROP
        elif n.startswith('Integral round floor locator') and p['base'][1]<0:
            # Mini-560 crosses the forward peg. Remove only the top 0.40 mm
            # of its tall sector; keep its diameter and both floor locations.
            p['height']-=.40
    # Give the Mini-560 a central clearance channel, leaving its actual edge seats
    # and the full floor-contact pads around the existing two peg holes.
    i=next(i for i,op in enumerate(power) if op['params']['name'].startswith('PD edge seat'))
    power.insert(i, parent.d1.cmd('solid.box',corner=[-78.65,-22.22,10.55],length=2.30,width=29.55,height=.85,
                     name='Mini-560 underside relief between its edge seats',operation='cut',targets=FILES['saddle']))
    stops=before[4][1]
    for op in stops:
        p=op['params']
        if op['command']=='sketch.line':
            p['points']=[[y,z-DROP] for y,z in p['points']]
        elif p.get('name','').startswith(('Load column beside lower','Wider foot behind ring')):
            p['height']-=DROP
        else:
            lower(p)
    return [('D2.12 base, lower four seats and full-depth lid pilots',groups[0][1]),
            ('Grounded PD/Mini carrier, translated parts and keepers',power),
            ('Eight lowered openings; floor-rooted guides and matching lid stops',groups[2][1]),
            ('Two floor locators; shorter forward peg below Mini-560',groups[3][1]),('Lowered socket and metal stops',stops)]


def native(out, board, versions):
    dest,bodies,counts,features,lo,hi=parent.export_native(out,board,design(),'d212','Mac lowered 1 mm from D2.11')
    old=q.read(frozen('cad-validation.json'))
    q.near(lo,[-89.5,-51.5,6]); q.near(hi,[77.5,58.41,38.9])
    for g in ('boards','population','socket','socket_insert','lid_screws','lid'):
        for n in FILES[g]:
            for end in ('min','max'):
                q.near(np.subtract(bodies[n]['bbox'][end],old['bodies'][n]['bbox'][end]),[0,0,-DROP],.004)
            q.near(bodies[n]['volume_mm3'],old['bodies'][n]['volume_mm3'],.002)
    q.write(out/'cad-validation.json',dict(revision=REV,units='mm',physical_status='NOT TESTED',
        basis='Registered D2.11 +Y rear, +Z up, exterior bottom Z6. Dimensions exclude feet.',
        assembled_size_xyz_mm=(hi-lo).round(3).tolist(), groups=FILES, bodies=bodies, features=features, readback=counts,
        board_registration_delta_xyz_mm=[0,0,-DROP],power_registration_delta_xyz_mm=[0,0,-DROP],
        reference_nodes_checked_in_workbench=59,owner_board_sha256=q.sha(board),
        baseline_cad_report_sha256=q.sha(frozen('cad-validation.json')), toolchain=versions,
        geometry_sha256={f.name:q.sha(f) for f in sorted(dest.glob('*.glb'))},
        files_sha256={n:q.sha(out/n) for n in counts}))
    print('16 native bodies, 59 reference meshes and both STEP conversions checked.',flush=True)


def prints(out):
    dest=out/'print'; dest.mkdir()
    old=q.read(frozen('stl-checks.json'))['parts']; rows={}
    for name,rec in old.items():
        n=rec['body']; group=next(k for k,v in FILES.items() if n in v)
        model=q.shape(q.triangles(tm.load_scene(out/'geometry'/(group+'.glb'),process=False),n))
        rot=rec['rotation_xyz_deg']; src=tm.load_mesh(frozen(name),process=True)
        registered=q.shape(src.triangles).translate(-np.array(rec['registered_to_bed_translation_mm'])).rotate([-rot[0],0,0])
        path=dest/name
        if group=='base':
            # Keep the released fine circles in print. The bore now extends 0.60 mm
            # inside the local floor; forcing the old straight section below Z8.40
            # would erroneously remove plastic around the outside of each boss.
            for x,y in AXES:
                zone=q.box([x-3.65,y-3.65,FLOOR],[x+3.65,y+3.65,SEAT+.1])
                loops=(registered^zone).slice(9.5).to_polygons()
                assert len(loops)==2
                q.near(sorted(np.ptp(p[:,0]) for p in loops),[3.2,7.0],.01)
                ring=md.CrossSection(loops,md.FillRule.EvenOdd).simplify(.000012)
                inner=min(loops,key=lambda p:np.ptp(p[:,0]))
                pilot=md.CrossSection([inner],md.FillRule.EvenOdd).simplify(.000012)
                # Refill only the native coarse bore below the floor, then drill the fine bore.
                refill=md.Manifold.cylinder(FLOOR-PILOT_BOTTOM,1.74,circular_segments=64).translate([x,y,PILOT_BOTTOM])
                model=(model-zone)+ring.extrude(SEAT-FLOOR).translate([0,0,FLOOR])+refill
                model-=pilot.extrude(SEAT-PILOT_BOTTOM+.02).translate([0,0,PILOT_BOTTOM])
        bed=model.rotate(rot); lo,hi=q.bounds(bed)
        if group=='lid':
            same=registered.translate([0,0,-DROP])
            assert max(0.,(model-same).volume())+max(0.,(same-model).volume())<.035
            shutil.copyfile(frozen(name),path)
        else:
            m=bed.translate(-lo).to_mesh64()
            tm.Trimesh(m.vert_properties[:,:3],m.tri_verts,process=False).export(path)
        printed=tm.load_mesh(path,process=True)
        assert printed.body_count==1 and printed.is_volume,name
        q.near(printed.bounds,[np.zeros(3),hi-lo],.004)
        q.near(printed.volume,model.volume(),.06)
        rows[name]=dict(body=n,rotation_xyz_deg=rot,registered_to_bed_translation_mm=(-lo).round(5).tolist(),
                        size_xyz_mm=(hi-lo).round(3).tolist(),closed_shells=1,volume_mm3=round(printed.volume,3),sha256=q.sha(path))
    q.write(dest/'stl-checks.json',dict(revision=REV,physical_status='NOT TESTED',parts=rows,cad_report_sha256=q.sha(out/'cad-validation.json')))
    return rows


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--output',type=Path,required=True)
    out=ap.parse_args().output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Choose a new directory below build/ with assertions enabled.')
    cli,slicer,versions=prev.prior.cad_build.toolchain(); parent.d1.c.EXECUTABLE=str(cli)
    out.mkdir(parents=True)
    board=prev.board_reference(out, frozen('mac-board-reference.glb','reference'), DROP)
    native(out, board, versions)
    rows=prints(out)
    axes=q.read(frozen('panel-paths.json'))['registered_centers_xz_mm']
    parent.slice_parts(out,rows,slicer,revision=REV,source=frozen,shifts={k:-DROP for k in axes})


if __name__=='__main__':
    main()
