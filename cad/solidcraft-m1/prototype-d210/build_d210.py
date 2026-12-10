"""Build the D2.10 lower-profile enclosure in a new build/ directory. No rendering."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
from unittest.mock import patch

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'prototype-d29'))
import build_d29 as prior

q, d26, ROOT = prior.q, prior.d.d26, prior.ROOT
DROP, RAMP_DROP = 1.50, .65
FLOOR_TOP, SEAT = 8.40, 12.50
MANIFEST = ROOT/'release/d2.9-manifest.json'
FILES, NAMES = prior.FILES, prior.NAMES


def baseline(route):
    record = q.read(MANIFEST)['files'][route]
    path = ROOT/record['source']
    assert q.sha(path) == record['sha256'] and path.stat().st_size == record['bytes'], route
    return path


def board_reference(out, src=None, drop=DROP):
    """Register every reference triangle lower, retaining the source topology."""
    if src is None:
        src = baseline('reference/d2.9/mac-board-reference.glb')
    target = out/'board-study/mac-board-reference.glb'
    target.parent.mkdir()
    data = src.read_bytes()
    magic, version, size, json_size, tag = struct.unpack_from('<4sIII4s', data)
    assert (magic, version, size, tag) == (b'glTF', 2, len(data), b'JSON')
    doc = json.loads(data[20:20+json_size])
    bin_size, bin_tag = struct.unpack_from('<I4s', data, 20+json_size)
    payload = bytearray(data[28+json_size:])
    assert bin_tag == b'BIN\0' and bin_size == len(payload)
    ids = {p['attributes']['POSITION'] for m in doc['meshes'] for p in m['primitives']}
    assert len(ids) == 59 and all(not set(n).intersection({'children','matrix','rotation','scale','translation'}) for n in doc['nodes'])
    for idx in ids:
        a = doc['accessors'][idx]
        v = doc['bufferViews'][a['bufferView']]
        assert (a['componentType'],a['type'],v['buffer'],v.get('byteStride',12)) == (5126,'VEC3',0,12)
        offset = v.get('byteOffset',0)+a.get('byteOffset',0)
        coords = np.ndarray((a['count'],3), dtype='<f4', buffer=payload, offset=offset)
        coords[:,1] -= drop/1000  # glTF metres, +Y up
        a['min'],a['max'] = coords.min(axis=0).tolist(), coords.max(axis=0).tolist()
    jb = json.dumps(doc, ensure_ascii=False, separators=(',',':')).encode('utf8')
    jb += b' ' * (-len(jb)%4)
    target.write_bytes(struct.pack('<4sIII4s',magic,2,28+len(jb)+bin_size,len(jb),tag)+jb+
                       struct.pack('<I4s',bin_size,bin_tag)+payload)
    a,b = (tm.load_scene(p,process=False) for p in [src,target])
    names = set(a.graph.nodes_geometry)
    assert len(names) == 59 and names == set(b.graph.nodes_geometry)
    for n in names:
        q.near(q.triangles(b,n)-q.triangles(a,n),[0,0,-drop],.000005)
    return target


def groups():
    original = d26.facade_contract
    def port_contract():
        record = original()
        for n,row in record['ports'].items():
            if n == 'PD': continue
            for k in ('axis_xz_mm','outer_frame_center_xz_mm','front_center_xz_mm'):
                row[k][1] -= DROP
            if n == 'RJ':
                for k in ('main_z','latch_z'):
                    row['front_profile'][k] = [v-DROP for v in row['front_profile'][k]]
        return record
    def lower_span(s):
        return (*s[:2],s[2]-DROP,s[3]-DROP,*s[4:])
    with ExitStack() as ctx:
        def use(o,k,v): ctx.enter_context(patch.object(o,k,v))
        use(prior,'H',prior.H+DROP)
        use(d26,'facade_contract',port_contract)
        for key in ('DEEP_POCKETS','GROUP_POCKETS'):
            use(d26,key,{n:lower_span(s) for n,s in getattr(d26,key).items()})
        use(d26,'AUDIO_ENTRY_TRACK',lower_span(d26.AUDIO_ENTRY_TRACK))
        ops = prior.groups()
    ramp = False
    for op in ops[0][1]:
        p = op['params']; name = p.get('name','')
        if name.startswith('Direct dielectric annular land'):
            p['height'] -= DROP
            p['name'] = 'Mac A/B bearing face at registered Z12.50'
        elif name.startswith('Blind trial for M2.5'):
            p.update(height=SEAT-FLOOR_TOP+.20,name='Trial 3.20 mm pilot for short M2.5 insert; preserves complete floor')
            p['base'][2] = FLOOR_TOP
        elif name.startswith(('Unthreaded rear anti-tip support','Relieve all central rear-ear hardware')):
            p['height'] -= DROP
        elif name == 'M3 plastic-forming pilot in fixed wall':
            p['base'][2] += DROP  # keep original bottom; shorten just the open end
            p['height'] -= DROP
        elif name == 'Antenna 13 free rear tab block':
            p['distance'] -= DROP
        elif name == 'Antenna 13 free rear tab loose slot section':
            p['offset'] -= DROP
        if op['command'] == 'sketch.create':
            ramp = name == 'Shallow PD clearance below lid-screw engagement profile'
        elif op['command'] == 'sketch.finish':
            ramp = False
        elif ramp and op['command'] == 'sketch.line':
            for pt in p['points']:
                if pt[1] in (-31.60,-32.30): pt[1] += RAMP_DROP  # XZ sketch = (x,-z)
    ops[0] = ('Lower tub, four shorter supports, revised antenna tab and fixed-floor PD relief',ops[0][1])
    ops[2] = ('Reprofiled rear panel, seven Mac openings lowered, independent PD unchanged',ops[2][1])
    return ops


def native(out,board,versions):
    d1 = prior.d.d1
    dest = out/'geometry'; dest.mkdir()
    exports = {'d210-printable.step':prior.d.PLASTICS,'d210-assembly.step':NAMES}
    sc = 'd210-workbench.sc'
    with d1.c.SolidCraftMCP(timeout=360) as cad:
        for label,ops in groups():
            print(label,len(ops),flush=True); d1.v.batch(cad,ops)
        bodies = d1.v.measures(cad)
        assert set(bodies) == set(NAMES) and all(v['closed'] for v in bodies.values())
        for label,names in FILES.items():
            d1.v.batch(cad,[d1.cmd('file.export',path=str(dest/(label+'.glb')),bodies=names,quality='standard')])
        for p,names in exports.items():
            cad.call('export',{'path':str(out/p),'bodies':names})
        d1.v.batch(cad,[d1.cmd('file.insert_mesh',path=str(board),origin=False,name='Mac assembly in D2.10 lowered registration')])
        cad.call('save',{'path':str(out/sc)})
    readback = {}
    reference = tm.load_scene(board,process=False)
    for p,names in {**exports,sc:NAMES}.items():
        with d1.c.SolidCraftMCP(design=out/p,timeout=360) as cad:
            got = d1.v.measures(cad)
            allowed = set(names)
            if p == sc:
                allowed.update(reference.graph.nodes_geometry)
                for n in reference.graph.nodes_geometry:
                    tris = q.triangles(reference,n).reshape(-1,3)
                    q.near([got[n]['bbox'][k] for k in ('min','max')],[tris.min(axis=0),tris.max(axis=0)],.003)
                timeline = cad.json('inspect_design',{'measure':False,'sketches':False})['timeline']
                assert not any(op.get('error') or op.get('warning') for op in timeline)
            assert set(got) == allowed
            for n in names:
                assert got[n]['closed'] and np.isclose(got[n]['volume_mm3'],bodies[n]['volume_mm3'],atol=.0003,rtol=.00006),n
                for k in ('min','max'): q.near(got[n]['bbox'][k],bodies[n]['bbox'][k],.003)
            readback[p] = len(got)
    ext = np.array([[v['bbox'][k] for k in ('min','max')] for v in bodies.values()])
    lo,hi = ext[:,0].min(axis=0),ext[:,1].max(axis=0)
    q.near(lo,[-89.5,-51.5,6]); q.near(hi,[77.5,58.41,39.9])
    tip = min(bodies[n]['bbox']['min'][2] for n in FILES['lid_screws'])
    q.near(tip,31.895)
    report = {'revision':'D2.10','designation':'lower-profile short M2.5 cold-fit trial','physical_status':'NOT TESTED',
        'basis':'mm; +Y rear, +Z up. D2.9 floor unchanged (outside Z6, inside Z8.4); Mac lowered 1.50 mm. Feet excluded.',
        'assembled_size_xyz_mm':(hi-lo).round(3).tolist(),'features':len(timeline),'groups':FILES,
        'print_bodies':prior.d.PLASTICS,'bodies':bodies,'readback':readback,'owner_board_sha256':q.sha(board),
        'upstream_d29_board_sha256':q.sha(baseline('reference/d2.9/mac-board-reference.glb')),
        'board_registration_delta_xyz_mm':[0,0,-DROP],'reference_nodes_checked_in_workbench':len(reference.graph.nodes_geometry),
        'baseline_cad_report_sha256':q.sha(baseline('downloads/d2.9/cad-validation.json')),
        'toolchain':versions,'files_sha256':{n:q.sha(out/n) for n in readback},
        'geometry_sha256':{f.name:q.sha(f) for f in sorted(dest.glob('*.glb'))},
        'power_post_relief':{'depth_mm':.70,'constant_through_z_mm':30.95,'full_section_from_z_mm':31.65,'lid_screw_tip_z_mm':tip}}
    q.write(out/'cad-validation.json',report)
    print('STEP and SC reopened; verified envelope',report['assembled_size_xyz_mm'],flush=True)


def prints(out):
    dest = out/'print'; dest.mkdir()
    old_rows = q.read(baseline('downloads/d2.9/stl-checks.json'))['parts']
    old_base_name = '03-monolithic-base.stl'
    fine = q.shape(tm.load_mesh(baseline('downloads/d2.9/'+old_base_name)).triangles)
    fine = fine.translate(-np.array(old_rows[old_base_name]['registered_to_bed_translation_mm']))
    rows = {}
    for name,rec in old_rows.items():
        n = rec['body']; group = next(k for k,v in FILES.items() if n in v)
        model = q.shape(q.triangles(tm.load_scene(out/'geometry'/(group+'.glb'),process=False),n))
        if group == 'base':
            # Above the floor each A/B land is a straight annulus. Reuse the
            # actual released Ø7/3.2 section, extruded to the new seat. Cutting
            # only above Z8.40 retains the native floor, root and vent boundaries.
            before = model
            for x,y in prior.AXES:
                window = q.box([x-4,y-4,8.35],[x+4,y+4,14.5])
                loops = (fine^window).slice(9.55).to_polygons()
                assert len(loops)==2
                q.near(sorted(np.ptp(loop,axis=0)[0] for loop in loops),[3.20,7.00],.005)
                section = md.CrossSection(loops,md.FillRule.EvenOdd).simplify(.000012)
                zone = q.box([x-3.65,y-3.65,FLOOR_TOP],[x+3.65,y+3.65,SEAT+.1])
                model = (model-zone)+section.extrude(SEAT-FLOOR_TOP).translate([0,0,FLOOR_TOP])
            delta = (before-model).volume()+(model-before).volume()
            assert 0 < delta < 10.,delta
        rot = rec['rotation_xyz_deg']
        bed = model.rotate(rot); lo,hi = q.bounds(bed)
        path = dest/name
        if group == 'saddle':
            fixed = baseline('downloads/d2.9/'+name)
            old = q.shape(tm.load_mesh(fixed).triangles).translate(lo)
            assert (old-bed).volume()+(bed-old).volume()<.02
            shutil.copyfile(fixed,path)
        else:
            mesh = bed.translate(-lo).to_mesh64()
            tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(path)
        part = tm.load_mesh(path,process=True)
        assert part.is_volume and part.body_count==1 and abs(part.volume-model.volume())<.05, (name,part.volume,model.volume())
        q.near(part.bounds,[np.zeros(3),hi-lo],.002)
        if group == 'base':
            printed = q.shape(part.triangles).translate(lo)
            for x,y in prior.AXES:
                q.near([h.position[2] for h in printed.ray_cast([x,y,SEAT+.1],[x,y,5.8])],[FLOOR_TOP,6.])
                for z in (8.55,9.25,11.25,12.35):
                    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
                        hits = printed.ray_cast([x,y,z],[x+5*dx,y+5*dy,z])
                        q.near(np.linalg.norm(np.array(hits[0].position)[:2]-[x,y]),1.60,.033)
                        if z>10.2: q.near(np.linalg.norm(np.array(hits[1].position)[:2]-[x,y]),3.50,.033)
                        q.near(printed.ray_cast([x+dx*2.55,y+dy*2.55,13.],[x+dx*2.55,y+dy*2.55,11.])[0].position[2],SEAT)
            for x,y in [(-55.,28.85),(22.,28.85)]:
                q.near(printed.ray_cast([x+2.83,y,15.],[x+2.83,y,12.])[0].position[2],14.60)
            for z,x in [(10.,-83.55),(30.70,-83.55),(30.95,-83.55),(31.30,-83.20),(31.75,-82.85),(34.,-82.85)]:
                q.near(printed.ray_cast([-81.4,27,z],[-84.2,27,z])[0].position[0],x)
        rows[name] = {'body':n,'crop_desk_mm':None,'rotation_xyz_deg':rot,'closed_shells':1,
            'size_xyz_mm':(hi-lo).round(3).tolist(),'volume_mm3':round(part.volume,3),'sha256':q.sha(path),
            'registered_to_bed_translation_mm':(-lo).round(5).tolist()}
    q.write(dest/'stl-checks.json',{'revision':'D2.10','physical_status':'NOT TESTED','cad_report_sha256':q.sha(out/'cad-validation.json'),
        'native_display_vs_fine_board_bores_symmetric_difference_mm3':round(delta,5),'parts':rows})
    print('Four closed printable solids verified',flush=True)
    return rows


def slice_parts(out,rows,slicer):
    s = q.module('d210_slice',HERE.parent/'prototype-d2/check_slices.py')
    s.TMP = out/'work-slices'; s.TMP.mkdir()
    cfg,profile = s.config(slicer)
    assert profile == q.read(baseline('downloads/d2.9/slice-checks.json'))['vendor_ini_sha256']
    fine = cfg.with_name('d210-panel.ini'); content = cfg.read_text(encoding='utf8')
    for k in ('layer_height','first_layer_height'):
        content,count = re.subn(r'(?m)^'+k+r'\s*=.*$',k+' = 0.10',content); assert count==1
    fine.write_text(content,encoding='utf8')
    results = {}
    for name in rows:
        rec = s.slice_one(slicer,fine if name.startswith('02-') else cfg,out/'print'/name)
        assert not rec['warnings'] and rec['input_sha256'] == rows[name]['sha256'],(name,rec)
        if name.startswith('02-'): assert rec['layers']==26 and rec['bridge_regions']==0
        results[name] = rec; print('sliced',name,rec['layers'],flush=True)
    q.write(out/'print/slice-checks.json',{'revision':'D2.10','physical_status':'NOT TESTED','vendor_ini_sha256':profile,
        'cad_report_sha256':q.sha(out/'cad-validation.json'),'parts':results,'presets':s.PRESETS,'panel_layer_height_mm':.1})
    panel_paths(out)


def panel_paths(out):
    paths = q.module('d210_panel_paths',HERE.parent/'prototype-d22/panel_toolpaths.py')
    gcode = out/'work-slices/02-flat-rear-panel.gcode'
    layers = paths.deposited(gcode.read_text(encoding='utf8')); q.near(list(layers),np.arange(.1,2.61,.1),.00001)
    bb = q.read(out/'cad-validation.json')['bodies'][FILES['panel'][0]]['bbox']
    middle = (np.array(bb['min'])+bb['max'])[[0,2]]/2
    ref = q.read(HERE.parent/'prototype-d27/ports-fit.json')['ports']
    centers = {n:np.subtract(v['axis_xz_mm'],[0,0 if n=='PD' else DROP]) for n,v in ref.items()}
    assert len(centers)==8
    boundary = max((r[0] for r in layers[.1]['rings']),key=lambda r:np.ptp(r[:,0]))
    origin = (boundary.min(axis=0)+boundary.max(axis=0))/2-middle
    for z,layer in layers.items():
        if z<=.401:
            rings = [r[0] for r in layer['rings']]
            ext = max(range(len(rings)),key=lambda i:np.ptp(rings[i][:,0]))
            hits = [[i for i,r in enumerate(rings) if i!=ext and paths.inside(*(origin+c),r)] for c in centers.values()]
            assert all(len(h)==1 for h in hits) and len({h[0] for h in hits})==8,(z,hits)
        seg = np.asarray(layer['segments'])
        assert all(paths.rect_clearance(seg,origin+c,[.6,.6])>0 for c in centers.values()),z
    q.write(out/'print/panel-paths.json',{'revision':'D2.10','input_stl_sha256':q.sha(out/'print/02-flat-rear-panel.stl'),
        'gcode_sha256':q.sha(gcode),'distinct_connector_openings_first_four_layers':8,'registered_centers_xz_mm':{n:c.tolist() for n,c in centers.items()},
        'layers_with_all_eight_centres_open':len(layers),'physical_status':'NOT TESTED'})


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output',required=True,type=Path)
    out = ap.parse_args().output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Choose a NEW directory below build/; do not disable assertions.')
    cli,slicer,versions = prior.cad_build.toolchain(); os.environ['SOLIDCRAFT_CLI'] = str(cli)
    out.mkdir(parents=True); board = board_reference(out)
    native(out,board,versions); rows = prints(out); slice_parts(out,rows,slicer)


if __name__ == '__main__': main()
