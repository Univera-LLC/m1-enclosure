"""Build D2.11: align the visible PD inlet to the main Ethernet opening. Millimetres; no rendering."""
import argparse
from pathlib import Path
import re
import shutil
import sys

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'prototype-d210'))
import build_d210 as prev

q, ROOT, FILES, NAMES = prev.q, prev.ROOT, prev.FILES, prev.NAMES
d1 = prev.prior.d.d1
PD_DROP = 1.06  # D2.10: PD aperture Z22.10; RJ main rectangle midpoint Z21.04 (without latch).
MANIFEST = ROOT/'release/d2.10-manifest.json'


def prior(route):
    record = q.read(MANIFEST)['files'][route]
    path = ROOT/record['source']
    assert path.stat().st_size==record['bytes'] and q.sha(path)==record['sha256'],route
    return path


def download(name):
    return prior('downloads/d2.10/'+name)


def down(p):
    for key in ('corner','base'):
        if key in p: p[key][2]-=PD_DROP
    for xyz in p.get('edges',[]): xyz[2]-=PD_DROP


def groups():
    ops = prev.groups()
    # Two complete modules and the mating hardware translate as rigid bodies. The
    # detachable carrier remains grounded on the original 2.75 mm spine and pads.
    electronics = set(FILES['boards']+FILES['population']+FILES['socket'])
    bottom_webs = ('PD edge seat','Mini560 edge seat','Mini560 end foot',
                   'Full-height buttress','Metal-only thrust face','Lower shell shelf','Outside lateral shell shoe')
    grooves = ('PD open 2.2','Mini560 open 2.2','Mini560 end fence')
    def keeper(p):
        top = p['corner'][2]+p['height']
        down(p)
        if top>=37.5: p['height']+=PD_DROP  # extend to the SAME roof; no change to its skin
    for op in ops[1][1]:
        p=op['params']; title=p['name']
        names = set(p.get('targets',[]))|{p.get('body_name')}
        if electronics & names: down(p)
        elif title.startswith(bottom_webs): p['height']-=PD_DROP
        elif title.startswith(grooves): down(p)
        elif FILES['lid'][0] in names: keeper(p)
    # The through-cut, the 0.40 mm front mask and its metal pocket move together.
    # Shift the three dependent entry/FR4 channels and the shortened carrier shelf
    # pocket. Their remote ends extend beyond the panel; the sill and cams stay put.
    shifted_tool = False
    for op in ops[2][1]:
        p=op['params']; kind=op['command']; title=p.get('name','')
        if title.startswith(('PD metal-tip capsule','Commercial CMTPD blind metal-body seat')): down(p)
        if kind=='solid.box':
            shifted_tool = title.startswith(('Only FR4/solder relief','PD saddle footprint',
                                              'Upper metal-ear service track','PD inboard root & nose'))
        if shifted_tool and kind in ('solid.box','solid.fillet'): down(p)
        if kind=='solid.combine': shifted_tool=False
    # Socket shell, insulator, retention ears, metal stops and load columns.
    for op in ops[4][1]:
        p=op['params']; kind=op['command']; title=p.get('name','')
        if kind=='sketch.line':  # adjacent lines share endpoint lists; replace, do not mutate twice
            p['points']=[[y,z-PD_DROP] for y,z in p['points']]
        elif 'corner' in p or 'base' in p:
            if FILES['lid'][0] in p.get('targets',[]): keeper(p)
            elif title.startswith(('Load column beside lower','Wider foot behind ring')): p['height']-=PD_DROP
            else: down(p)
    for idx,label in [(1,'Grounded two-peg carrier; lowered CMTPD and Mini-560 seats and keepers'),
                      (2,'D2.10 Mac field with lowered PD inlet and entry tracks'),
                      (4,'Lowered metal inlet, axial stops and roof-rooted retention')]:
        ops[idx]=label,ops[idx][1]
    return ops


def export_native(out,board,design,slug,board_label):
    dest=out/'geometry'; dest.mkdir()
    exports={slug+'-printable.step':prev.prior.d.PLASTICS,slug+'-assembly.step':NAMES}
    sc=slug+'-workbench.sc'
    with d1.c.SolidCraftMCP(timeout=360) as cad:
        for label,features in design:
            print(label,len(features),flush=True); d1.v.batch(cad,features)
        bodies=d1.v.measures(cad)
        assert set(bodies)==set(NAMES) and all(v['closed'] for v in bodies.values())
        for label,names in FILES.items():
            d1.v.batch(cad,[d1.cmd('file.export',path=str(dest/(label+'.glb')),bodies=names,quality='standard')])
        for p,names in exports.items(): cad.call('export',{'path':str(out/p),'bodies':names})
        d1.v.batch(cad,[d1.cmd('file.insert_mesh',path=str(board),origin=False,name=board_label)])
        cad.call('save',{'path':str(out/sc)})
    reference=tm.load_scene(board,process=False); counts={}
    assert len(reference.graph.nodes_geometry)==59
    for p,names in {**exports,sc:NAMES}.items():
        with d1.c.SolidCraftMCP(design=out/p,timeout=360) as cad:
            got=d1.v.measures(cad); allowed=set(names)
            if p==sc:
                allowed.update(reference.graph.nodes_geometry)
                for n in reference.graph.nodes_geometry:
                    verts=q.triangles(reference,n).reshape(-1,3)
                    q.near([got[n]['bbox'][k] for k in ('min','max')],[verts.min(axis=0),verts.max(axis=0)],.003)
                timeline=cad.json('inspect_design',{'measure':False,'sketches':False})['timeline']
                assert not any(op.get('error') or op.get('warning') for op in timeline)
            assert set(got)==allowed
            for n in names:
                assert got[n]['closed'] and np.isclose(got[n]['volume_mm3'],bodies[n]['volume_mm3'],atol=.0003,rtol=.00006),n
                for side in ('min','max'): q.near(got[n]['bbox'][side],bodies[n]['bbox'][side],.003)
            counts[p]=len(got)
    ext=np.array([[b['bbox'][side] for side in ('min','max')] for b in bodies.values()])
    lo,hi=ext[:,0].min(axis=0),ext[:,1].max(axis=0)
    return dest,bodies,counts,len(timeline),lo,hi


def native(out,board,versions):
    previous=q.read(download('cad-validation.json'))
    dest,bodies,counts,features,lo,hi=export_native(out,board,groups(),'d211','Mac in unchanged D2.10 registration')
    q.near(lo,[-89.5,-51.5,6]); q.near(hi,[77.5,58.41,39.9])
    for key in ('boards','population','socket','socket_insert','lid_screws','base'):
        dz=0 if key in ('lid_screws','base') else -PD_DROP
        for n in FILES[key]:
            for side in ('min','max'):
                q.near(np.subtract(bodies[n]['bbox'][side],previous['bodies'][n]['bbox'][side]),[0,0,dz],.003)
            q.near(bodies[n]['volume_mm3'],previous['bodies'][n]['volume_mm3'],.0003)
    meshes={f.name:q.sha(f) for f in sorted(dest.glob('*.glb'))}
    assert meshes['base.glb']==previous['geometry_sha256']['base.glb']
    assert q.sha(board)==previous['owner_board_sha256']
    def solid(k):
        return q.shape(q.triangles(tm.load_scene(dest/(k+'.glb'),process=False),FILES[k][0]))
    # The long ear taper and contact faces must clear the seated shell, and
    # arrest it only after upward free motion (CAD check before the STL stage).
    shell,lid=solid('socket'),solid('lid')
    q.clear(shell,lid,'seated USB shell at the lowered lid taper')
    assert q.overlap(shell.translate([0,0,.47]),lid)>.01
    report={'revision':'D2.11','designation':'PD inlet aligned with Ethernet main opening; cold-fit trial',
        'basis':'Registered mm (+Y rear, +Z up). Same Mac and Z6 outer floor as D2.10. Bare dimensions exclude adhesive feet.',
        'physical_status':'NOT TESTED','assembled_size_xyz_mm':(hi-lo).round(3).tolist(),'features':features,
        'groups':FILES,'print_bodies':prev.prior.d.PLASTICS,'bodies':bodies,'readback':counts,
        'owner_board_sha256':q.sha(board),'board_registration_delta_xyz_mm':[0,0,0],'reference_nodes_checked_in_workbench':59,
        'baseline_cad_report_sha256':q.sha(download('cad-validation.json')),'upstream_d29_board_sha256':previous['upstream_d29_board_sha256'],
        'toolchain':versions,'files_sha256':{n:q.sha(out/n) for n in counts},'geometry_sha256':meshes,
        'power_post_relief':previous['power_post_relief'],'power_registration_delta_xyz_mm':[0,0,-PD_DROP],
        'power_fit_design_mm':{'pd_physical_axis_z':21.14,'pd_visible_opening_center_z':21.04,
            'rj_main_opening_center_z_excluding_latch':21.04,'carrier_base_z':8.40,'carrier_spine_top_z':11.15}}
    q.write(out/'cad-validation.json',report)
    print('Native and both STEPs reopened; unchanged base, Mac and outer size; lowered electronics verified.',flush=True)


def prints(out):
    dest=out/'print'; dest.mkdir()
    previous=q.read(download('stl-checks.json')); rows={}
    for name,rec in previous['parts'].items():
        n=rec['body']; group=next(k for k,v in FILES.items() if n in v)
        model=q.shape(q.triangles(tm.load_scene(out/'geometry'/(group+'.glb'),process=False),n))
        rot=rec['rotation_xyz_deg']; bed=model.rotate(rot); lo,hi=q.bounds(bed)
        path=dest/name
        if group=='base':
            # Same native solid (mesh hash checked), same two high-resolution insert
            # profiles; preserve the previous validated printing of this unchanged part.
            shutil.copyfile(download(name),path); assert q.sha(path)==rec['sha256']
        else:
            mesh=bed.translate(-lo).to_mesh64()
            tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(path)
        part=tm.load_mesh(path,process=True)
        assert part.is_volume and part.body_count==1,name
        q.near(part.bounds,[np.zeros(3),hi-lo],.002)
        placed=q.shape(part.triangles).translate(lo)
        diff=(bed-placed).volume()+(placed-bed).volume()
        if group=='base':
            fine_delta=round(diff,5)
            q.near(diff,previous['native_display_vs_fine_board_bores_symmetric_difference_mm3'],.06)
        else:
            assert diff<.08,(name,diff)
        rows[name]={'body':n,'crop_desk_mm':None,'rotation_xyz_deg':rot,'closed_shells':1,
            'size_xyz_mm':(hi-lo).round(3).tolist(),'volume_mm3':round(part.volume,3),'sha256':q.sha(path),
            'registered_to_bed_translation_mm':(-lo).round(5).tolist()}
    q.write(dest/'stl-checks.json',{'revision':'D2.11','physical_status':'NOT TESTED','cad_report_sha256':q.sha(out/'cad-validation.json'),
        'native_display_vs_fine_board_bores_symmetric_difference_mm3':fine_delta,'parts':rows})
    print('Four printable solids closed; base byte-identical to D2.10.',flush=True)
    return rows


def slice_parts(out,rows,slicer,*,revision='D2.11',source=download,shifts=None):
    s=q.module('d211_slicing',HERE.parent/'prototype-d2/check_slices.py')
    s.TMP=out/'work-slices'; s.TMP.mkdir()
    cfg,profile=s.config(slicer)
    assert profile==q.read(source('slice-checks.json'))['vendor_ini_sha256']
    fine=cfg.with_name(revision.lower().replace('.','')+'-panel.ini'); content=cfg.read_text(encoding='utf8')
    for k in ('layer_height','first_layer_height'):
        content,count=re.subn(r'(?m)^'+k+r'\s*=.*$',k+' = 0.10',content); assert count==1
    fine.write_text(content,encoding='utf8')
    results={}
    for name,row in rows.items():
        rec=s.slice_one(slicer,fine if name.startswith('02-') else cfg,out/'print'/name)
        assert not rec['warnings'] and rec['input_sha256']==row['sha256'],(name,rec)
        if name.startswith('02-'): assert rec['layers']==26 and rec['bridge_regions']==0
        results[name]=rec; print('sliced',name,rec['layers'],flush=True)
    q.write(out/'print/slice-checks.json',{'revision':revision,'physical_status':'NOT TESTED','vendor_ini_sha256':profile,
        'cad_report_sha256':q.sha(out/'cad-validation.json'),'parts':results,'presets':s.PRESETS,'panel_layer_height_mm':.1})
    paths=q.module('d211_panel_paths',HERE.parent/'prototype-d22/panel_toolpaths.py')
    gcode=out/'work-slices/02-flat-rear-panel.gcode'
    layers=paths.deposited(gcode.read_text(encoding='utf8')); q.near(list(layers),np.arange(.1,2.61,.1),.00001)
    axes=q.read(source('panel-paths.json'))['registered_centers_xz_mm']
    for key,delta in ({'PD':-PD_DROP} if shifts is None else shifts).items():
        axes[key][1]=round(axes[key][1]+delta,3)
    bb=q.read(out/'cad-validation.json')['bodies'][FILES['panel'][0]]['bbox']
    middle=(np.array(bb['min'])+bb['max'])[[0,2]]/2
    boundary=max((r[0] for r in layers[.1]['rings']),key=lambda r:np.ptp(r[:,0]))
    origin=(boundary.min(axis=0)+boundary.max(axis=0))/2-middle
    for z,layer in layers.items():
        if z<=.401:
            rings=[r[0] for r in layer['rings']]
            exterior=max(range(len(rings)),key=lambda i:np.ptp(rings[i][:,0]))
            hits=[[i for i,r in enumerate(rings) if i!=exterior and paths.inside(*(origin+c),r)] for c in axes.values()]
            assert all(len(h)==1 for h in hits) and len({h[0] for h in hits})==8,(z,hits)
        seg=np.asarray(layer['segments'])
        assert all(paths.rect_clearance(seg,origin+c,[.6,.6])>0 for c in axes.values()),z
    q.write(out/'print/panel-paths.json',{'revision':revision,'input_stl_sha256':q.sha(out/'print/02-flat-rear-panel.stl'),
        'gcode_sha256':q.sha(gcode),'distinct_connector_openings_first_four_layers':8,'registered_centers_xz_mm':axes,
        'layers_with_all_eight_centres_open':len(layers),'physical_status':'NOT TESTED'})


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--output',required=True,type=Path)
    out=ap.parse_args().output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Choose a NEW directory below build/; do not disable assertions.')
    cli,slicer,versions=prev.prior.cad_build.toolchain()
    d1.c.EXECUTABLE=str(cli)
    out.mkdir(parents=True); board=out/'board-study/mac-board-reference.glb'; board.parent.mkdir()
    shutil.copyfile(prior('reference/d2.10/mac-board-reference.glb'),board)
    native(out,board,versions); rows=prints(out); slice_parts(out,rows,slicer)


if __name__=='__main__': main()
