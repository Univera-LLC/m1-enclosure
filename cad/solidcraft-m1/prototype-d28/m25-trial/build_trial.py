"""Build the native D2.8 M2.5 board-mount trial, STLs and coupons from the frozen D2.8 release. See README.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CAD = ROOT / 'cad/solidcraft-m1'
D28 = CAD / 'prototype-d28'
sys.path[:0] = [str(ROOT/'tools'), str(D28)]
import cad_build
import compact as g
import verify_d28 as qa

AXES = [(-52., -34.35), (47.95, -34.35)]
PILOTS = (3.1, 3.2, 3.3)  # ASSUMED trial bores, not a BN1052 table.
FLOOR, TOP, BOTTOM, OD = 8.40, 14., 8.87, 7.
BASE = g.base.BASE
M = md.Manifold
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_bytes())


def native(out, pilot):
    d1, source = g.d1, D28/'d28-printable.step'
    seed = out/'work'/'baseline-base.step'
    step, sc = out/'base-M25-trial.step', out/'base-M25-trial.sc'
    with d1.c.SolidCraftMCP(design=source, timeout=360) as cad:
        cad.call('export', {'path':str(seed), 'bodies':[BASE]})
    with d1.c.SolidCraftMCP(design=seed, timeout=360) as cad:
        orig = d1.v.measures(cad)
        assert list(orig)==[BASE]
        for i,(x,y) in enumerate(AXES, 1):
            tool='TRIM_BOSS_'+str(i)
            ops = [
                g.cyl(tool,'new',[x,y,FLOOR],9.00,2.10,'Outer boundary of old flared foot'),
                g.cyl(tool,'cut',[x,y,FLOOR-.05],OD,2.20,'Keep full diameter of existing upper bearing'),
                g.base.combine(BASE,tool,'cut'),
                g.cyl(BASE,'cut',[x,y,BOTTOM],pilot,TOP-BOTTOM+.10,'Trial blind heat-insert bore '+str(i)),
            ]
            d1.v.batch(cad,ops)
        body=d1.v.measures(cad)[BASE]
        assert body['closed'] and 0 < orig[BASE]['volume_mm3']-body['volume_mm3'] < 120
        cad.call('export',{'path':str(step),'bodies':[BASE]})
        cad.call('save',{'path':str(sc)})
        d1.v.batch(cad,[g.cmd('file.export',path=str(out/'work'/'base.glb'),bodies=[BASE],quality='standard')])
    for file in [step, sc]:
        with d1.c.SolidCraftMCP(design=file,timeout=360) as cad:
            bodies=d1.v.measures(cad)
            assert set(bodies)=={BASE} and bodies[BASE]['closed']
            assert abs(body['volume_mm3']-bodies[BASE]['volume_mm3']) < .025
            assert np.allclose(list(bodies[BASE]['bbox'].values()),list(body['bbox'].values()),atol=.002,rtol=0)
            if file==sc:
                timeline=cad.json('inspect_design',{'measure':False,'sketches':False})['timeline']
                assert not any(s.get('error') or s.get('warning') for s in timeline)
    return qa.shape(qa.triangles(tm.load_scene(out/'work/base.glb',process=False),BASE)), {
        'closed_STEP_and_SC_read_back':True,'baseline_volume_mm3':orig[BASE]['volume_mm3'],
        'trial_volume_mm3':body['volume_mm3'],'volume_removed_mm3':orig[BASE]['volume_mm3']-body['volume_mm3']}


def cyl(x,y,lo,hi,diam):
    return M.cylinder(hi-lo,diam/2,circular_segments=96).translate([x,y,lo])


def coupon():
    plate=M.cube([42,29,2.4])
    for i,d in enumerate(PILOTS):
        x=8+13*i
        for y in (8,21):
            plate+=cyl(x,y,2.39,8,OD)
            plate-=cyl(x,y,8-(TOP-BOTTOM),8.1,d)
        for k in range(i+1):
            plate-=cyl(x+2.3*(k-i/2),0,-.1,2.5,1.70)
    return plate


def export_stl(out,name,obj):
    lo,hi=qa.bounds(obj); mesh=obj.translate(-lo).to_mesh64()
    file=out/name
    tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(file)
    raw=tm.load_mesh(file,process=True)
    assert raw.is_volume and raw.body_count==1
    assert np.allclose(raw.bounds,[np.zeros(3),hi-lo],atol=.002,rtol=0)
    assert abs(raw.volume-obj.volume())<.04
    return qa.shape(raw.triangles).translate(lo), file


def pocket(body,x,y,top,pilot):
    # Measure material edges on the exported triangles, independently of the feature ledger.
    def hits(a,b):return np.asarray([h.position for h in body.ray_cast(a,b)])
    depth=top-hits([x,y,top+.15],[x,y,top-8.2])[0,2]
    assert abs(depth-(TOP-BOTTOM))<.01
    for z in (top-.25, top-2.75, top-4.75):
        for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
            zhits=hits([x,y,z],[x+dx*5,y+dy*5,z])
            radii=np.linalg.norm(zhits[:,:2]-[x,y],axis=1)
            assert len(radii)==2 and abs(radii[0]-pilot/2)<.004 and abs(radii[1]-OD/2)<.04,(x,y,z,radii)
    for dx,dy in ((2.8,0),(-2.8,0),(0,2.8),(0,-2.8)):
        assert abs(hits([x+dx,y+dy,top+.3],[x+dx,y+dy,top-.3])[0,2]-top)<.005
    underside=hits([x,y,top+.2],[x,y,top-9])[-1,2]
    assert abs(top-depth-underside-2.87)<.02


def run(out,pilot):
    from verify_release import verify
    manifest,files=verify(ROOT,'release/d2.8-manifest.json')
    assert manifest['revision']=='D2.8'
    cli,slicer,versions=cad_build.toolchain()
    os.environ['SOLIDCRAFT_CLI']=str(cli)
    out.mkdir(parents=True,exist_ok=False); (out/'work').mkdir()
    brep_mesh,native_report=native(out,pilot)
    regs=read(D28/'cad-validation.json')['bodies'][BASE]['bbox']
    original_file=files['downloads/d2.8/print/03-monolithic-base.stl']
    original=qa.shape(tm.load_mesh(original_file).triangles).translate(regs['min'])
    # Keep the verified print tessellation in unmodified areas. Use a fine local cutter for
    # the pilot: the SolidCraft standard display tessellation on a 3.2 mm bore loses ~0.06 mm.
    base=original
    for x,y in AXES:
        trim=cyl(x,y,FLOOR,FLOOR+2.1,9.)-cyl(x,y,FLOOR-.05,FLOOR+2.15,OD)
        base=base-trim-cyl(x,y,BOTTOM,TOP+.10,pilot)
    base,base_file=export_stl(out,'03-base-M25-trial.stl',base)
    assert np.allclose(qa.bounds(base),[regs['min'],regs['max']],atol=.008,rtol=0)
    # Use the ORIGINAL sliced base as independent spatial comparator; check existing vents and all
    # four lid sockets and anti-tip rests as part of the entire volume outside the two design zones.
    zones=M.batch_boolean([cyl(x,y,FLOOR-.02,TOP+.02,9.2) for x,y in AXES],md.OpType.Add)
    before=original-zones; after=base-zones
    rest_delta=(before-after).volume()+(after-before).volume()
    added=max(0.,(base-original).volume())
    assert rest_delta<.015 and added<.015,(rest_delta,added)
    # Cross-check the independent native model outside both edits; inside, compare the
    # removed volumes with analytic B-rep volume loss and directly measure the printed holes.
    native_rest=brep_mesh-zones
    native_rest_delta=(before-native_rest).volume()+(native_rest-before).volume()
    print_loss=original.volume()-base.volume()
    assert native_rest_delta<.20 and abs(print_loss-native_report['volume_removed_mm3'])<2.,(native_rest_delta,print_loss,native_report)
    for x,y in AXES:pocket(base,x,y,TOP,pilot)
    rec=read(D28/'print/stl-checks.json')['parts']['06-board-datum-strip.stl']
    strip,strip_file=export_stl(out,'06-board-M25-trial.stl',base^qa.box(*rec['crop_desk_mm']))
    for x,y in AXES:pocket(strip,x,y,TOP,pilot)
    sample,sample_file=export_stl(out,'00-M25-insert-gauge.stl',coupon())
    for i,d in enumerate(PILOTS):
        for y in [8,21]:pocket(sample,8+13*i,y,8,d)
    ss=qa.module('slice_trial',CAD/'prototype-d2/check_slices.py')
    ss.TMP=out/'work'/'slices'
    config,profile_hash=ss.config(slicer)
    assert profile_hash==read(D28/'print/slice-checks.json')['vendor_ini_sha256']
    slices={}
    for file in [sample_file,strip_file,base_file]:
        row=ss.slice_one(slicer,config,file)
        assert row['input_sha256']==sha(file) and not row['warnings']
        slices[file.name]=row
        print(file.name, row['layers'],'layers',flush=True)
    for name in ('CREDITS.txt','LICENSE','THIRD_PARTY.md'):
        shutil.copyfile(HERE/name,out/name)
    report={'study':'D2.8 / M2.5 two-board-mount trial 01','physical_status':'NOT TESTED','units':'mm',
        'assembly_datum':'D2.8 registered desk frame; +Y rear I/O; current table Z=3',
        'source_STEP_sha256':sha(D28/'d28-printable.step'),'source_STL_sha256':sha(original_file),
        'axes':AXES,'bearing_z':TOP,'internal_floor_z':FLOOR,'outer_diameter_mm':OD,'pocket_bottom_z':BOTTOM,
        'blind_depth_mm':round(TOP-BOTTOM,2),'floor_under_pocket_mm':2.87,'pilot_diameter_trial_mm':pilot,
        'coupon_pilots_assumed_mm':PILOTS,'nominal_insert_setback_assumed_mm':.25,'native':native_report,
        'new_plastic_vs_old_mm3':added,'outside_axis_zones_symmetric_difference_mm3':rest_delta,
        'native_display_outside_zones_symmetric_difference_mm3':native_rest_delta,'printed_mesh_volume_removed_mm3':print_loss,
        'slices':slices,'presets':ss.PRESETS,'tools':versions,'slice_profile_sha256':profile_hash,
        'sha256':{p.name:sha(p) for p in [base_file,strip_file,sample_file,out/'base-M25-trial.step',out/'base-M25-trial.sc']},
        'scope':'Plastic only. No holes added at heatsink clamp or lid; no fit or strength claim for screws, inserts or board.'}
    (out/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if pilot == 3.2:
        from pack_trial import PACK_NAME, DOCUMENTS, write_pack
        for name in DOCUMENTS:
            if name != 'checks.json':
                shutil.copyfile(HERE/name,out/name)
        write_pack(out,out/PACK_NAME)
    else:
        print('Nondefault pilot: CAD and STL candidate only. The issued guide and drawings describe 3.2 mm.',flush=True)
    print(native_report,'outside delta',rest_delta,'added',added,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--pilot',type=float,choices=PILOTS,default=3.2)
    args=ap.parse_args(); dest=args.output.resolve()
    if not __debug__ or dest.exists() or dest==ROOT/'build' or not dest.is_relative_to(ROOT/'build'):
        ap.error('Use a new directory under build/ and do not disable assertions.')
    run(dest,args.pilot)
