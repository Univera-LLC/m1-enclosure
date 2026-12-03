"""Build the D2.8 M2.5 atlas assembly from the public trial print and the frozen atlas."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import struct

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'atlas-evidence'
CAD = HERE.parents[2]
D28 = CAD / 'prototype-d28'
ROOT = HERE.parents[4]
TRIAL = D28 / 'm25-trial'
STL = '03-base-M25-trial.stl'
CHASSIS = 'd2__chassis__shell__D2_MONO_BASE'
SCREWS = {f'd2__pcbscrews__screw__D2_BOARD_FIXING_{i}' for i in (1, 2)}
spec = importlib.util.spec_from_file_location('d28_atlas', PREVIOUS/'build.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
atlas = previous.atlas
read, sha = previous.read, previous.sha


def chunks(raw):
    magic, version, size, n, kind = struct.unpack_from('<4sIII4s', raw)
    assert (magic, version, size, kind) == (b'glTF', 2, len(raw), b'JSON')
    doc = json.loads(raw[20:20+n])
    length, kind = struct.unpack_from('<I4s', raw, 20+n)
    data = raw[28+n:]
    assert kind == b'BIN\0' and len(data) == length
    return doc, data


def pack(original, print_mesh, offset):
    # Retain every original attribute, normal, index and transform of the other 95
    # meshes, including uncommon normal directions in the component references.
    # Copy only referenced accessors; omitted screw bodies do not travel in the BIN chunk.
    old, payload = chunks(original)
    assert set(old) == {'scene','scenes','asset','accessors','meshes','nodes','buffers','bufferViews'}
    assert old['scenes'] == [{'nodes':list(range(98))}] and 'extensionsUsed' not in old
    nodes, meshes, acc, views, data, cache = [], [], [], [], bytearray(), {}

    def append(meta, view, raw):
        assert len(raw) % 4 == 0
        views.append({**view,'buffer':0,'byteOffset':len(data),'byteLength':len(raw)})
        data.extend(raw)
        acc.append({**meta,'bufferView':len(views)-1})
        return len(acc)-1

    def copy(i):
        if i not in cache:
            a = old['accessors'][i]
            v = old['bufferViews'][a['bufferView']]
            assert v['buffer'] == 0 and 'sparse' not in a
            start = v.get('byteOffset',0)
            cache[i] = append(a,v,payload[start:start+v['byteLength']])
        return cache[i]

    def add(array, ctype, shape):
        typ = '<u4' if ctype == 5125 else '<f4'
        array = np.ascontiguousarray(array, dtype=typ)
        return append({'componentType':ctype,'type':shape,'count':len(array),
                       'min':np.atleast_1d(array.min(axis=0)).tolist(),
                       'max':np.atleast_1d(array.max(axis=0)).tolist()}, {}, array.tobytes())

    seen = set()
    for node in old['nodes']:
        name = node['name']
        assert set(node) == {'name','mesh'} and name not in seen
        seen.add(name)
        if name in SCREWS:
            continue
        m = old['meshes'][node['mesh']]
        assert m['name'] == name
        p, = m['primitives']
        assert set(p) == {'attributes','indices','mode'} and p['mode'] == 4
        if name == CHASSIS:
            # STL bed coordinates -> registered assembly mm -> glTF metres / +Y up.
            # Preserve face order and face normals; compact repeated facet vertices only.
            tri = print_mesh.triangles.reshape(-1,3)
            normal = np.repeat(print_mesh.face_normals,3,axis=0)
            _, pick, ix = np.unique(np.column_stack([tri,normal.round(7)]),axis=0,
                                    return_index=True,return_inverse=True)
            xyz = (tri[pick]+offset)[:,[0,2,1]] * [.001,.001,-.001]
            dirs = normal[pick][:,[0,2,1]] * [1,1,-1]
            primal = {'attributes':{'POSITION':add(xyz,5126,'VEC3'),'NORMAL':add(dirs,5126,'VEC3')},
                      'indices':add(ix,5125,'SCALAR'),'mode':4}
        else:
            primal = {**p,'attributes':{k:copy(i) for k,i in p['attributes'].items()},'indices':copy(p['indices'])}
        nodes.append({'name':name,'mesh':len(meshes)})
        meshes.append({**m,'primitives':[primal]})
    assert len(seen) == 98 and len(nodes) == 96 and SCREWS|{CHASSIS} <= seen
    doc = {'asset':old['asset'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],
           'nodes':nodes,'meshes':meshes,'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(data)}]}
    desc = json.dumps(doc,separators=(',',':')).encode()
    desc += b' ' * (-len(desc)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(desc)+len(data),len(desc),b'JSON') + desc + struct.pack('<I4s',len(data),b'BIN\0') + data


def mount_readback(base, report):
    """Measure the displayed triangles, including the true pocket, from the assembly GLB."""
    solid = atlas.solid(base)
    def ray(a,b): return np.array([h.position for h in solid.ray_cast(a,b)])
    rows = []
    for x,y in report['axes']:
        axial = ray([x,y,14.2],[x,y,5.5])[:,2]
        assert np.allclose(axial,[8.87,6.],rtol=0,atol=.005),axial
        sample = []
        for z in [9.25,11.25,13.75]:
            r = [np.linalg.norm(ray([x,y,z],[x+dx*5,y+dy*5,z])[:,:2]-[x,y],axis=1)
                 for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]]
            assert all(len(w)==2 for w in r)
            widths = np.array([r[0]+r[1],r[2]+r[3]])
            assert np.allclose(widths[:,0],3.2,atol=.01,rtol=0) and np.allclose(widths[:,1],7,atol=.08,rtol=0)
            sample.append({'z_mm':z,'bore_xy_mm':widths[:,0].round(4).tolist(),'boss_xy_mm':widths[:,1].round(4).tolist()})
        lands = [ray([x+dx,y+dy,14.2],[x+dx,y+dy,13.5])[0,2] for dx,dy in [(2.8,0),(-2.8,0),(0,2.8),(0,-2.8)]]
        assert np.allclose(lands,14.,atol=.005,rtol=0)
        rows.append({'axis_xy_mm':[x,y],'floor_under_pocket_mm':round(float(axial[0]-axial[1]),4),
                     'pocket_depth_mm':round(float(min(lands)-axial[0]),4),'sections':sample})
    return solid,rows


def build(dest):
    baseline = read(ROOT/'release/d2.8-atlas-manifest.json')
    page = (ROOT/baseline['files']['index.html']['source']).read_bytes()
    assert sha(page)==baseline['files']['index.html']['sha256']
    original = gzip.decompress(base64.b64decode(re.search(rb'<script id="model-bytes"[^>]*>([^<]+)</script>',page)[1],validate=True))
    archive_geometry = PREVIOUS/'geometry.json'
    assert sha(archive_geometry.read_bytes())==baseline['companion_files']['reference/d2.8/atlas/geometry.json']['sha256']
    report = read(archive_geometry)
    assert report['assembly_sha256']==sha(original)
    assert report['reference_sha256']==sha((PREVIOUS/'references.glb').read_bytes())
    trial = read(TRIAL/'checks.json')
    base_path = TRIAL/STL
    base_sha = sha(base_path.read_bytes())
    assert base_sha==trial['sha256'][STL]==trial['slices'][STL]['input_sha256']
    assert trial['source_STL_sha256']==baseline['files']['downloads/d2.8/print/03-monolithic-base.stl']['sha256']
    cad=read(D28/'cad-validation.json')
    datum = np.array(cad['bodies']['D2_MONO_BASE']['bbox']['min'])
    stl = tm.load_mesh(base_path,process=False)
    raw = pack(original,stl,datum)
    new,old = (dict(atlas.read_glb(io.BytesIO(p))) for p in (raw,original))
    assert set(old)-set(new)==SCREWS and set(new)-set(old)==set()
    for name in new.keys()-{CHASSIS}:
        a,b=old[name],new[name]
        assert np.array_equal(a.faces,b.faces) and np.array_equal(a.vertices,b.vertices) and np.array_equal(a.vertex_normals,b.vertex_normals),name
    max_delta=float(np.max(np.abs(new[CHASSIS].triangles-(stl.triangles+datum))))
    assert len(new)==96 and max_delta<.00002 and np.allclose(new[CHASSIS].bounds,old[CHASSIS].bounds,atol=.00002,rtol=0)
    base,rows=mount_readback(new[CHASSIS],trial)
    # Compare the power cutaway on the unchanged side of the new mesh with the old
    # supplement. The actual printed tessellation differs very slightly from native CAD.
    supplements=dict(atlas.read_glb(PREVIOUS/'references.glb'))
    for name,section in report['power_view_sections'].items():
        solid=base if section['source_mesh']==CHASSIS else atlas.solid(new[section['source_mesh']])
        crop=solid^previous.box(*section['box_xyz_mm'])
        shown=atlas.solid(supplements[name])
        delta=(crop-shown).volume()+(shown-crop).volume()
        assert abs(delta)<.02,(name,delta)
        section['trial_crop_symmetric_difference_mm3']=round(float(delta),6)
    ports,contract=read(CAD/'prototype-d27/ports-fit.json'),read(CAD/'prototype-d27/board-study/port-contract.json')
    face=report['port_fit']['face_y_mm']
    port_fit=atlas.face_rows(ports,contract,report['rear_panel'],face,new,cad)
    assert report['port_fit']==port_fit,'unchanged port mesh probes must still agree'
    panel=atlas.solid(next(m for n,m in new.items() if n.startswith('d2__panel__')))
    sweep=previous.panel_sweep(panel,base,report['service']['panel_remove_xyz_mm'])
    report['rear_panel']['mount']['panel_sweep']=sweep
    report.update(edition='M2.5',assembly_sha256=sha(raw),baseline_assembly_sha256=sha(original),base_sha256=base_sha)
    report['mount_trial']={'axes':trial['axes'],'dimensions':{k:trial[k] for k in ('bearing_z','internal_floor_z','outer_diameter_mm','pocket_bottom_z','blind_depth_mm','floor_under_pocket_mm','pilot_diameter_trial_mm')},
                           'source_stl':STL,'checks_sha256':sha((TRIAL/'checks.json').read_bytes()),
                           'mesh_count':len(new),'unchanged_mesh_count':len(new)-1,'omitted_board_screws':sorted(SCREWS),
                           'display_vs_print_max_coordinate_delta_mm':round(max_delta,8),'display_probes':rows,
                           'scope':'Printed trial base only; no screw, washer or brass insert is modelled at A/B. Physical fit has not been tested.'}
    report['sources']['note']='D2.8 with M2.5 cold-fit base from the verified print. Unchanged board, lid, rear panel, port bodies and optional references use the released D2.8 atlas; the two former M3 board-screw illustrations are omitted. CAD and render checks are not physical measurements.'
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'assembly.glb').write_bytes(raw)
    (dest/'geometry.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print('D2.8 M2.5: 96 meshes, 95 exactly retained, two old mounting screws removed; SHA-256',sha(raw))


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions enabled.')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output',type=Path,required=True,help='New directory for assembly.glb and geometry.json')
    build(cli.parse_args().output)
