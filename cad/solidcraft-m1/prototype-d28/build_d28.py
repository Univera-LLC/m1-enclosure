"""Build native D2.8 and printable meshes from the pinned D2.7 release, into a new build directory.

uv run --locked python cad/solidcraft-m1/prototype-d28/build_d28.py --output build/d28-first
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE = HERE.parent/'prototype-d27'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def board_reference(out):
    """Drop the two obsolete illustrative loom meshes; preserve every board node and its transform."""
    original = BASELINE/'board-study/mac-board-reference.glb'
    old = trimesh.load_scene(original, process=False)
    expected = set(old.graph.nodes_geometry)
    obsolete = {n for n in expected if '__loom__' in n}
    assert len(obsolete) == 2
    old.delete_geometry([old.graph[n][1] for n in obsolete])
    path = out/'board-study/mac-board-reference.glb'
    path.parent.mkdir()
    old.export(path)
    scene = trimesh.load_scene(path, process=False)
    assert set(scene.graph.nodes_geometry) == expected-obsolete
    for n in expected-obsolete:
        pose, k = old.graph[n]
        got, key = scene.graph[n]
        a, b = old.geometry[k], scene.geometry[key]
        assert np.array_equal(pose, got) and np.array_equal(a.vertices, b.vertices) and np.array_equal(a.faces, b.faces), n
    return path, sorted(obsolete)


def native(out, g, board, omitted):
    d1 = g.d1
    dest = out/'geometry'
    dest.mkdir()
    exports = {'d28-printable.step': g.PLASTICS, 'd28-assembly.step': g.NAMES}
    ops = g.groups()
    with d1.c.SolidCraftMCP(timeout=360) as cad:
        for label, group in ops:
            print(label, len(group), flush=True)
            d1.v.batch(cad, group)
        bodies = d1.v.measures(cad)
        assert set(bodies) == set(g.NAMES) and all(o['closed'] for o in bodies.values())
        for label, names in g.FILES.items():
            d1.v.batch(cad, [d1.cmd('file.export', path=str(dest/(label+'.glb')), bodies=names, quality='standard')])
        for n, names in exports.items():
            cad.call('export', {'path': str(out/n), 'bodies': names})
        d1.v.batch(cad, [d1.cmd('file.insert_mesh', path=str(board), origin=False,
                               name='Registered Mac with original loom omitted for planned rewire')])
        cad.call('save', {'path': str(out/'d28-workbench.sc')})
    counts = {}
    for name, names in {**exports, 'd28-workbench.sc': g.NAMES}.items():
        with d1.c.SolidCraftMCP(design=out/name, timeout=360) as cad:
            got = d1.v.measures(cad)
            if name.endswith('.sc'):
                timeline = cad.json('inspect_design', {'measure':False,'sketches':False})['timeline']
                assert not any(op.get('error') or op.get('warning') for op in timeline)
                assert set(got) == set(names)|set(trimesh.load_scene(board).graph.nodes_geometry)
            else:
                assert set(got) == set(names)
            for n in names:
                a, b = got[n], bodies[n]
                assert a['closed'] and np.isclose(a['volume_mm3'], b['volume_mm3'], rtol=.00006, atol=.0003), n
                assert all(np.allclose(a['bbox'][k], b['bbox'][k], rtol=0, atol=.003) for k in ('min','max')), n
            counts[name] = len(got)
    limits = np.array([[o['bbox']['min'], o['bbox']['max']] for o in bodies.values()])
    lo, hi = limits[:,0].min(axis=0), limits[:,1].max(axis=0)
    assert np.allclose(lo, [-92.5,-53.5,3.]) and np.allclose(hi, [77.5,58.41,42.]), (lo,hi)
    write(out/'cad-validation.json', {'revision':'D2.8','basis':'D2.7 board registration mm; +Y rear, +Z up, D2.8 desk Z=3',
          'physical_status':'NOT TESTED','assembled_size_xyz_mm':(hi-lo).round(3).tolist(),
          'features':len(timeline),'baseline_cad_report_sha256':digest(BASELINE/'cad-validation.json'),
          'owner_board_sha256':digest(board),'baseline_board_sha256':digest(BASELINE/'board-study/mac-board-reference.glb'),
          'omitted_reference_nodes':omitted,'groups':g.FILES,'print_bodies':g.PLASTICS,'readback':counts,
          'bodies':bodies,'files_sha256':{n:digest(out/n) for n in counts},
          'geometry_sha256':{f.name:digest(f) for f in sorted(dest.glob('*.glb'))}})
    print('Native readbacks:', counts, flush=True)


def stls(out,g):
    import check_d1 as qa
    p = qa.k.load_parts(out,g.FILES)
    folder = out/'print'
    folder.mkdir()
    rows = {}
    for name, old in read(BASELINE/'print/stl-checks.json')['parts'].items():
        if name.startswith('05-'):
            continue
        body, crop = old['body'],old['crop_desk_mm']
        b = p[body]
        if crop:
            if name.startswith('06-'):
                # The main intake bank also moved +8 in Y. Keep a continuous
                # bridge beyond its rounded ends to connect both seating samples.
                crop[1][1] = -21.40
            if name.startswith('08-'):
                crop = [[x,y,z-g.ROOF_DROP] for x,y,z in crop]
            b = b ^ qa.rect(*crop)
        solid = b.rotate(old['rotation_xyz_deg'])
        box = np.array(solid.bounding_box()).reshape(2,3)
        path = folder/name
        if name.startswith('01-'):
            assert np.isclose(b.volume(),old['volume_mm3'],atol=.005,rtol=0)
            shutil.copyfile(BASELINE/'print'/name, path)
        else:
            sm = solid.translate((-box[0]).tolist()).to_mesh64()
            trimesh.Trimesh(sm.vert_properties[:,:3], sm.tri_verts,process=False).export(path)
        mesh = trimesh.load_mesh(path,process=True)
        assert mesh.is_volume and mesh.body_count==1 and np.isclose(mesh.volume,b.volume(),rtol=.0001,atol=.0002), name
        assert np.allclose(mesh.bounds,[[0.,0.,0.],box[1]-box[0]],rtol=0,atol=.0002), name
        rows[name] = {'body':body,'rotation_xyz_deg':old['rotation_xyz_deg'],'crop_desk_mm':crop,
                      'closed_shells':1,'volume_mm3':round(float(mesh.volume),3),
                      'size_xyz_mm':(box[1]-box[0]).round(3).tolist(),'sha256':digest(path),
                      'identical_d27_stl':digest(path)==old['sha256']}
    write(folder/'stl-checks.json',{'revision':'D2.8','physical_status':'NOT TESTED',
          'basis':'crop_desk_mm uses D2.7 registered coordinates; D2.8 table Z=3',
          'cad_report_sha256':digest(out/'cad-validation.json'),'parts':rows})
    print('Validated seven print meshes.',flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    out=args.output.resolve()
    if not __debug__ or out.exists() or not out.is_relative_to(ROOT/'build') or out == ROOT/'build':
        ap.error('Supply a NEW directory below build/, and run Python without -O.')
    manifest=read(ROOT/'release/d2.7-manifest.json')['files']
    for route, row in manifest.items():
        if route.startswith('downloads/d2.7/') or route=='reference/d2.7/mac-board-reference.glb':
            p=ROOT/row['source']
            assert digest(p)==row['sha256'], route
    sys.path.insert(0,str(ROOT/'tools'))
    import cad_build
    cli,_,_=cad_build.toolchain()
    os.environ['SOLIDCRAFT_CLI']=str(cli)
    import compact
    out.mkdir(parents=True)
    board,omitted=board_reference(out)
    native(out,compact,board,omitted)
    stls(out,compact)


if __name__ == '__main__':
    main()
