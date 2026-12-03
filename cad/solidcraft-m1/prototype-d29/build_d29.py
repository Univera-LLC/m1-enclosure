"""Build the D2.9 compact shell trial in a NEW directory under build/. Millimetres, no applied feet.

Uses the existing D2.8 feature construction and the actual published M2.5 bore geometry.
Produces CAD, printable parts and slicer evidence without rendering a scene.
"""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import re
import shutil
import sys
from unittest.mock import patch

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
D28 = HERE.parent/'prototype-d28'
M25 = D28/'m25-trial'
sys.path[:0] = [str(ROOT/'tools'), str(D28)]
import cad_build
import compact as d
import verify_d28 as q

W, D, H = 3., 2., .60  # outer width, depth and roof reductions from D2.8
LEFT_CAM = -54.
LEFT_SCREW = (-85.45,27.)
LANES = {-75.8:-75.8, -81.3:-80.3, -86.8:-84.6}
FILES = {k:v for k,v in d.FILES.items() if k not in ('feet','pcb_screws')}
NAMES = sum(FILES.values(),[])
AXES = [(-52.,-34.35),(47.95,-34.35)]


def shift_x(p, dx):
    for key in ('corner','base'):
        if key in p: p[key][0] += dx
    for e in p.get('edges',[]): e[0] += dx


def groups(relieved=True):
    def vents(src):
        return {nx:[(a,22.8 if x==-86.8 and b==30. else b) for a,b in src[x]] for x,nx in LANES.items()}
    with ExitStack() as ctx:
        def use(o,k,v): ctx.enter_context(patch.object(o,k,v))
        for k,v in dict(FRONT=d.FRONT+D, INNER_FRONT=d.INNER_FRONT+D, ROOF_TOP=d.ROOF_TOP-H,
                        ROOF_UNDER=d.ROOF_UNDER-H, ROOF_DROP=d.ROOF_DROP+H,
                        FRONT_ADVANCE=d.FRONT_ADVANCE+D, LID_AXES=[*d.LID_AXES[:2],LEFT_SCREW,d.LID_AXES[3]]).items():
            use(d,k,v)
        use(d.d26,'X0',d.d26.X0+W)
        use(d.d26,'WEDGES',[(LEFT_CAM,*d.d26.WEDGES[0][1:]),d.d26.WEDGES[1]])
        use(d.base,'POWER_LANES',list(LANES.values()))
        for k in ['FLOOR_POWER_SPANS','LID_POWER_SPANS']: use(d.base,k,vents(getattr(d.base,k)))
        features=d.groups()
    filtered=[]
    for op in features[0][1]:
        p=op['params']
        own=[p.get('body',''),p.get('body_name',''),*p.get('targets',[])]
        if any(x.startswith(('D2_BOARD_FIXING_','D2_ADHESIVE_FOOT_')) for x in own): continue
        title=p.get('name','')
        if p.get('body_name') in (d.base.BASE,d.base.LID,'D28_CAVITY') and 'corner' in p:
            p['corner'][0]+=W; p['length']-=W
        if p.get('body') in (d.base.BASE,d.base.LID,'D28_CAVITY') and title=='Rounded edges':
            for edge in p['edges']:
                if edge[0]<-90: edge[0]+=W
        if title=='Wide integral boss foot': p['diameter']=7.
        if title.startswith('Blind top pilot;'): p['diameter']=3.20; p['name']='Blind trial for M2.5 inserts; verify on coupon'
        if title.startswith('Front lid socket'):
            p['width']-=D  # move only the wall end; keep original screw axes and inside bearing face
        if title.startswith('Rear lid socket on outside'):
            # The corner contacts the loaded carrier if the original post simply follows the wall.
            # Re-anchor it along the same side, between the power carrier's transverse lugs.
            p['corner'][:2]=[LEFT_SCREW[0]-2.90, LEFT_SCREW[1]-2.50]
        if title.startswith('Side register:') and p['corner'][0]<0: p['corner'][0]+=W
        filtered.append(op)
    if relieved:
        # PD population rises to Z30.70. Narrow only the low flank, then restore the full
        # section at Z32.30, below the lid screw tip Z33.395. The ramp prints at 45 degrees.
        filtered += d.d26.prev.prism(d.base.BASE,[[-83.55,8.40],[-82.70,8.40],[-82.70,32.30],
                    [-82.85,32.30],[-83.55,31.60]],24.48,29.52,'cut','Shallow PD clearance below lid-screw engagement')
    features[0]=('Narrow tub, lowered roof, unchanged M2.5 seating; no feet',filtered)
    for op in features[2][1]:
        p=op['params']; title=p.get('name','')
        if title.startswith('2.60 mm field;'): p['height']-=H
        related=[p.get('body',''),p.get('body_name',''),*p.get('targets',[])]
        if 'D22_LEFT_WALL_END' in related: shift_x(p,W)
        if title.startswith('Continuous hard lower ledge'): p['corner'][0]+=W; p['length']-=W
        if title.startswith('Matching rear corner continuation') and p['corner'][0]<0: shift_x(p,W)
        if title.startswith('Retain existing 4.5') and p['base'][0]<0: shift_x(p,W)
    return features


def native(out,board,relieved):
    group_ops=groups(relieved); d1=d.d1
    dest=out/'geometry'; dest.mkdir()
    products={'d29-printable.step':d.PLASTICS,'d29-assembly.step':NAMES}
    with d1.c.SolidCraftMCP(timeout=360) as cad:
        for label,ops in group_ops:
            print(label,len(ops),flush=True); d1.v.batch(cad,ops)
        bodies=d1.v.measures(cad)
        assert set(bodies)==set(NAMES) and all(b['closed'] for b in bodies.values())
        for key,names in FILES.items():
            d1.v.batch(cad,[d1.cmd('file.export',path=str(dest/(key+'.glb')),bodies=names,quality='standard')])
        for name,names in products.items(): cad.call('export',{'path':str(out/name),'bodies':names})
        d1.v.batch(cad,[d1.cmd('file.insert_mesh',path=str(board),origin=False,name='Unmodified D2.8 registered board')])
        cad.call('save',{'path':str(out/'d29-workbench.sc')})
    readback={}
    for name,names in {**products,'d29-workbench.sc':NAMES}.items():
        with d1.c.SolidCraftMCP(design=out/name,timeout=360) as cad:
            got=d1.v.measures(cad)
            allowed=set(names)
            if name.endswith('.sc'):
                allowed.update(tm.load_scene(board,process=False).graph.nodes_geometry)
                timeline=cad.json('inspect_design',{'measure':False,'sketches':False})['timeline']
                assert not any(op.get('error') or op.get('warning') for op in timeline)
            assert set(got)==allowed
            for n in names:
                assert got[n]['closed'] and np.isclose(got[n]['volume_mm3'],bodies[n]['volume_mm3'],atol=.0003,rtol=.00006),n
                for k in ('min','max'): q.near(got[n]['bbox'][k],bodies[n]['bbox'][k],.003)
            readback[name]=len(got)
    ext=np.array([[v['bbox'][k] for k in ('min','max')] for v in bodies.values()])
    lo,hi=ext[:,0].min(axis=0),ext[:,1].max(axis=0)
    q.near(lo,[-89.5,-51.5,6]);q.near(hi,[77.5,58.41,41.4])
    report={'revision':'D2.9','designation':'compact M2.5 cold-fit trial','physical_status':'NOT TESTED',
            'basis':'D2.8 Mac registration in mm. +Y rear I/O. Bare shell underside Z=6; no feet or desk plane.',
            'assembled_size_xyz_mm':(hi-lo).round(3).tolist(),'features':len(timeline),'groups':FILES,
            'print_bodies':d.PLASTICS,'bodies':bodies,'readback':readback,'owner_board_sha256':q.sha(board),
            'baseline_cad_report_sha256':q.sha(D28/'cad-validation.json'),'mount_trial_checks_sha256':q.sha(M25/'checks.json'),
            'files_sha256':{n:q.sha(out/n) for n in readback},'geometry_sha256':{f.name:q.sha(f) for f in dest.glob('*.glb')}}
    if relieved:
        report['power_post_relief']={'depth_mm':.70,'constant_through_z_mm':31.60,'full_section_from_z_mm':32.30,
                                     'lid_screw_tip_z_mm':min(bodies[n]['bbox']['min'][2] for n in FILES['lid_screws'])}
    q.write(out/'cad-validation.json',report)
    print('STEP and SC reopened; verified envelope',report['assembled_size_xyz_mm'],flush=True)


def prints(out,relieved):
    dest=out/'print';dest.mkdir()
    raw=q.read(D28/'print/stl-checks.json')['parts'];rows={}
    precise=q.shape(tm.load_mesh(M25/'03-base-M25-trial.stl').triangles).translate([-92.5,-53.5,6])
    zones=md.Manifold.batch_boolean([md.Manifold.cylinder(6.,4.55,4.55,96).translate([x,y,8.32]) for x,y in AXES],md.OpType.Add)
    for key in ('saddle','panel','base','lid'):
        n=FILES[key][0]; name=next(k for k,r in raw.items() if r['body']==n and not r['crop_desk_mm'])
        rec=raw[name];b=q.shape(q.triangles(tm.load_scene(out/'geometry'/(key+'.glb'),process=False),n))
        if key=='base':
            # Submillimetre test bores in the PRINT use the released, fine local M2.5 triangulation.
            before=b
            b=(b-zones)+(precise^zones)
            delta=(before-b).volume()+(b-before).volume()
            assert delta<10.,delta
        rot=rec['rotation_xyz_deg'];obj=b.rotate(rot);lo,hi=q.bounds(obj)
        mesh=obj.translate(-lo).to_mesh64();path=dest/name
        if key=='saddle':
            assert abs(b.volume()-rec['volume_mm3'])<.03
            shutil.copyfile(D28/'print'/name,path)
        else: tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(path)
        part=tm.load_mesh(path,process=True)
        assert part.is_volume and part.body_count==1 and abs(part.volume-b.volume())<.05,(name,part.body_count,part.volume,b.volume())
        q.near(part.bounds,[[0.,0.,0.],hi-lo],.002)
        if key=='base':
            printed=q.shape(part.triangles).translate(lo)
            if relieved:
                for z,x in [(10.,-83.55),(30.70,-83.55),(31.60,-83.55),(31.95,-83.20),(32.50,-82.85),(34.,-82.85)]:
                    hit=printed.ray_cast([-81.4,27,z],[-84.2,27,z])[0].position[0]
                    q.near(hit,x)
            for x,y in AXES:
                q.near(printed.ray_cast([x,y,14.15],[x,y,5.8])[0].position[2],8.87)
                for z in (9.25,11.25,13.75):
                    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
                        hits=printed.ray_cast([x,y,z],[x+5*dx,y+5*dy,z])
                        q.near([np.linalg.norm(np.array(h.position)[:2]-[x,y]) for h in hits],[1.6,3.5],.04)
        rows[name]={'body':n,'crop_desk_mm':None,'rotation_xyz_deg':rot,'closed_shells':1,'size_xyz_mm':(hi-lo).round(3).tolist(),
                    'volume_mm3':round(part.volume,3),'sha256':q.sha(path),'registered_to_bed_translation_mm':(-lo).round(5).tolist()}
    q.write(dest/'stl-checks.json',{'revision':'D2.9','physical_status':'NOT TESTED','cad_report_sha256':q.sha(out/'cad-validation.json'),
                                   'native_display_vs_fine_board_bores_symmetric_difference_mm3':round(delta,5),'parts':rows})
    return rows


def slice_parts(out,rows,slicer):
    s=q.module('d29_slicing',HERE.parent/'prototype-d2/check_slices.py')
    s.TMP=out/'work-slices';s.TMP.mkdir()
    cfg,profile=s.config(slicer)
    assert profile==q.read(D28/'print/slice-checks.json')['vendor_ini_sha256']
    fine=cfg.with_name('d29-panel.ini'); content=cfg.read_text(encoding='utf-8')
    for k in ('layer_height','first_layer_height'):
        content,count=re.subn(r'(?m)^'+k+r'\s*=.*$',k+' = 0.10',content);assert count==1
    fine.write_text(content,encoding='utf8')
    results={}
    for name in rows:
        rec=s.slice_one(slicer,fine if name.startswith('02-') else cfg,out/'print'/name)
        assert not rec['warnings'] and rec['input_sha256']==rows[name]['sha256'],(name,rec)
        if name.startswith('02-'): assert rec['layers']==26 and rec['bridge_regions']==0
        results[name]=rec;print('sliced',name,rec['layers'],flush=True)
    q.write(out/'print/slice-checks.json',{'revision':'D2.9','physical_status':'NOT TESTED','vendor_ini_sha256':profile,
            'cad_report_sha256':q.sha(out/'cad-validation.json'),'parts':results,'presets':s.PRESETS,'panel_layer_height_mm':.1})
    panel_paths(out)


def panel_paths(out):
    """A narrowed panel must keep eight separate, open connector mouths in its deposited paths."""
    paths=q.module('d29_panel_paths',HERE.parent/'prototype-d22/panel_toolpaths.py')
    gcode=out/'work-slices/02-flat-rear-panel.gcode'
    layers=paths.deposited(gcode.read_text(encoding='utf8'));q.near(list(layers),np.arange(.1,2.61,.1),.00001)
    bb=q.read(out/'cad-validation.json')['bodies'][FILES['panel'][0]]['bbox']
    middle=(np.array(bb['min'])+bb['max'])[[0,2]]/2
    ref=q.read(HERE.parent/'prototype-d27/ports-fit.json')['ports']
    centers=[np.array(v['axis_xz_mm']) for v in ref.values()]
    assert len(centers)==8
    rings=[r[0] for r in layers[.1]['rings']]
    perimeter=max(rings,key=lambda r:np.ptp(r[:,0]))
    origin=(perimeter.min(axis=0)+perimeter.max(axis=0))/2-middle
    for z,layer in layers.items():
        if z<=.401:
            rings=[r[0] for r in layer['rings']]
            ext=max(range(len(rings)),key=lambda i:np.ptp(rings[i][:,0]))
            hits=[[i for i,r in enumerate(rings) if i!=ext and paths.inside(*(origin+c),r)] for c in centers]
            assert all(len(h)==1 for h in hits) and len({h[0] for h in hits})==8
        seg=np.asarray(layer['segments'])
        assert all(paths.rect_clearance(seg,origin+c,[.6,.6])>0 for c in centers),z
    q.write(out/'print/panel-paths.json',{'revision':'D2.9','input_stl_sha256':q.sha(out/'print/02-flat-rear-panel.stl'),
            'gcode_sha256':q.sha(gcode),'distinct_connector_openings_first_four_layers':8,
            'layers_with_all_eight_centres_open':len(layers),'physical_status':'NOT TESTED'})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--flat-post',action='store_true',help='Reproduce trial 01 with its original unrelieved power-side post')
    args=ap.parse_args();out=args.output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Choose a NEW directory below build/; do not disable assertions.')
    from verify_release import verify
    verify(ROOT,'release/d2.8-m25-atlas-manifest.json')
    cli,slicer,versions=cad_build.toolchain();os.environ['SOLIDCRAFT_CLI']=str(cli)
    out.mkdir(parents=True);board=out/'board-study/mac-board-reference.glb';board.parent.mkdir()
    shutil.copyfile(D28/'board-study'/board.name,board)
    relieved=not args.flat_post
    native(out,board,relieved);rows=prints(out,relieved);slice_parts(out,rows,slicer)


if __name__=='__main__':main()
