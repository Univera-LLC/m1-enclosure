"""D2.13 rear edge channels. Registered millimetres, +Y rear, +Z up. No rendering."""
import argparse
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import trimesh as tm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'prototype-d212'))
import build_d212 as old
import verify_fit as fit

q, ROOT, FILES = old.q, old.ROOT, old.FILES
REV = 'D2.13'
GAP = .18  # ASSUMED on each face. Keep the D2.12 exterior datum and sill.
OUTER = 57.36 + GAP
LOWER = 54.96 - GAP
UPPER = 54.76 - GAP


def frozen(name, kind='downloads'):
    return fit.f.frozen(name, '2.12', kind)


def rails():
    # Sections (Y,Z) run along X. Lead-ins taper towards the free edge,
    # so both the upright tray and inverted lid print from a solid root.
    yield 'base', 'Lower inside guide', [(-73.4, 68)], [
        [53.58,8.25], [LOWER,8.25], [LOWER,10.4], [LOWER-.4,10.8], [53.58,10.8]]
    # Leave the Ethernet release tab and finger path open.
    yield 'base', 'Lower outside guide', [(-57.5, 71.4)], [
        [OUTER,8.5], [58.41,8.5], [58.41,10.8], [OUTER+.2,10.8], [OUTER,10.6]]
    # Preserve both upper indexing pads, audio collar and antenna 13.
    yield 'lid', 'Upper inside guide', [(-74,-56), (-52,34.5), (61.2,67.4)], [
        [53.38,32.5], [UPPER-.4,32.5], [UPPER,32.9], [UPPER,34.3],
        [55.1,34.3], [55.1,36.65], [53.38,36.65]]
    yield 'lid', 'Upper outside guide', [(-74,34.5), (48,71.4)], [
        [OUTER+.2,32.5], [58.41,32.5], [58.41,34.5], [OUTER,34.5], [OUTER,32.7]]


def native(out, board, versions, *, profiles=rails, label_text='D2.13 rear panel channels', code='d213', cuts=()):
    design = old.design()
    ops = []
    for group, label, spans, profile in profiles():
        for a,b in spans:
            ops.extend(old.prev.prior.d.d26.yz(FILES[group][0], profile, a, b, 'join', label))
    design.append((label_text, ops+list(cuts)))
    dest,bodies,counts,features,lo,hi = old.parent.export_native(
        out,board,design,code,'Mac in unchanged D2.12 registration')
    prev = q.read(frozen('cad-validation.json'))
    assert q.sha(board) == prev['owner_board_sha256']
    q.near(hi-lo, prev['assembled_size_xyz_mm'])
    for name, body in bodies.items():
        source = prev['bodies'][name]
        for side in ('min','max'):
            q.near(body['bbox'][side], source['bbox'][side], .001)
        if name not in FILES['base'] + FILES['lid']:
            q.near(body['volume_mm3'], source['volume_mm3'], .001)
    q.write(out/'cad-validation.json', dict(revision=REV, units='mm', physical_status='NOT TESTED',
        basis='SOURCE D2.12, registered +Y rear, +Z up. Exterior bottom Z6, no feet.',
        assembled_size_xyz_mm=(hi-lo).round(3).tolist(), groups=FILES, bodies=bodies,
        features=features, readback=counts, reference_nodes_checked_in_workbench=59,
        owner_board_sha256=q.sha(board), baseline_cad_report_sha256=q.sha(frozen('cad-validation.json')),
        toolchain=versions, geometry_sha256={p.name:q.sha(p) for p in dest.glob('*.glb')},
        files_sha256={n:q.sha(out/n) for n in counts}))
    return {n:b['volume_mm3']-prev['bodies'][n]['volume_mm3'] for n,b in bodies.items()}


def prints(out, added, *, refine_lid=None):
    # Export the native bodies, retaining the D2.12 fine M2.5 bore tessellation.
    dest = out/'print'
    dest.mkdir()
    rows = q.read(frozen('stl-checks.json'))['parts']
    for name, row in rows.items():
        path = dest/name
        source = frozen(name)
        if name not in (fit.f.BASE, fit.f.LID):
            shutil.copyfile(source,path)
            continue
        original = fit.f.printed(source,row)
        group = 'base' if name == fit.f.BASE else 'lid'
        scene = tm.load_scene(out/'geometry'/(group+'.glb'),process=False)
        model = q.shape(q.triangles(scene,row['body']))
        if group == 'base':
            for x,y in old.AXES:
                zone = q.box([x-3.7,y-3.7,5.9],[x+3.7,y+3.7,11.6])
                q.near(fit.f.shape_error(model ^ zone, original ^ zone), 0, 2.)
                model = (model-zone) + (original ^ zone)
        if group=='lid' and refine_lid:
            model = refine_lid(original,model)
        mesh = model.rotate(row['rotation_xyz_deg']).translate(row['registered_to_bed_translation_mm']).to_mesh64()
        tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(path)
        row['sha256'] = q.sha(path)
        actual = fit.f.printed(path,row)
        q.near(q.bounds(actual),q.bounds(original),.001)
        q.near(actual.volume()-original.volume(),added[row['body']],.02)
        removed = original-actual
        if group=='lid' and refine_lid:
            removed -= original-model
        assert removed.volume() < .01
        row['volume_mm3'] = round(actual.volume(),3)
    q.write(dest/'stl-checks.json', dict(revision=REV, physical_status='NOT TESTED',
        parts=rows, cad_report_sha256=q.sha(out/'cad-validation.json')))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    out = ap.parse_args().output.resolve()
    if not __debug__ or out.exists() or out==ROOT/'build' or not out.is_relative_to(ROOT/'build'):
        ap.error('Use a new directory below build/ with assertions enabled.')
    cli,slicer,versions = old.prev.prior.cad_build.toolchain()
    old.parent.d1.c.EXECUTABLE = str(cli)
    board = out/'board-study/mac-board-reference.glb'
    board.parent.mkdir(parents=True)
    shutil.copyfile(frozen(board.name,'reference'),board)
    rows = prints(out,native(out,board,versions))
    old.parent.slice_parts(out,rows,slicer,revision=REV,source=frozen,shifts={})
    # Reuse all D2.12 checks in the unchanged D2.12 coordinate frame.
    with patch.object(fit,'REV',REV):
        result = fit.run(out)
    q.write(out/'fit-validation.json',result)


if __name__ == '__main__':
    main()
