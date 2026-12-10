"""Crop and slice the two D2.10 M2.5 seats from the delivered base. No printer I/O or rendering.

Run from the project root: uv run --locked python cad/solidcraft-m1/prototype-d210/sample.py build/NEW
"""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import trimesh as tm

import check_fit as fit
from check_fit import q


def make(out, *, revision='D2.10', seat=12.50, pocket_probe=None):
    sys.path.insert(0,str(fit.ROOT/'tools'))
    import cad_build
    _,slicer,versions=cad_build.toolchain()
    stl_report=out/'print/stl-checks.json'; ledger=q.read(stl_report)
    cad=out/'cad-validation.json'
    assert q.read(cad)['revision']==ledger['revision']==revision and ledger['cad_report_sha256']==q.sha(cad)
    base_file=out/'print'/fit.BASE
    base=fit.printed(base_file,ledger['parts'][fit.BASE])
    # In the enclosure's registered frame. Keep both real seats, floor and nearby vent edges.
    crop=[[-57.40,-39.75,5.95],[53.35,-21.40,seat+.50]]
    section=base^q.box(*crop)
    lo,hi=q.bounds(section)
    q.near([lo[2],hi[2]],[6.,seat])
    name='06-lower-mount-sample.stl'
    dest=out/'samples'
    if dest.exists(): raise FileExistsError(dest)
    scratch=out/'work'; scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='lower-mount-sample-',dir=scratch) as temp:
        work=Path(temp)
        file=work/name
        mesh=section.translate(-lo).to_mesh64()
        tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False).export(file)
        raw=tm.load_mesh(file,process=True)
        assert raw.is_volume and raw.body_count==1
        q.near(raw.bounds,[np.zeros(3),hi-lo],.002)
        restored=q.shape(raw.triangles).translate(lo)
        delta=max(0.,(section-restored).volume())+max(0.,(restored-section).volume())
        assert delta<.025,delta
        rows=(pocket_probe or fit.pocket_sections)(restored,.011)
        pitch=np.linalg.norm(np.subtract(rows[1]['axis_xy_mm'],rows[0]['axis_xy_mm']))
        q.near(pitch,99.95)
        ss=q.module('sample_slicer',fit.CAD/'prototype-d2/check_slices.py')
        ss.TMP=work/'slices'; config,vendor=ss.config(slicer)
        assert vendor==q.read(fit.old_file('downloads/d2.9/slice-checks.json'))['vendor_ini_sha256']
        sliced=ss.slice_one(slicer,config,file)
        assert not sliced['warnings'] and sliced['input_sha256']==q.sha(file)
        q.near(sliced['first_last_z_mm'][-1],hi[2]-lo[2],.105)
        report=dict(revision=revision,physical_status='NOT TESTED',units='mm',sample_mesh_sha256=q.sha(file),
                    source_base_sha256=q.sha(base_file),cad_report_sha256=q.sha(cad),stl_checks_sha256=q.sha(stl_report),
                    crop_registered_mm=crop,registered_to_bed_translation_mm=fit.rounded(-lo),size_xyz_mm=fit.rounded(hi-lo),
                    closed_shells=raw.body_count,registered_crop_symmetric_difference_mm3=round(delta,6),
                    bearing_pitch_mm=fit.rounded(pitch),blind_depth_mm=rows[0]['pocket_depth_mm'],
                    floor_under_pilot_mm=rows[0]['plastic_under_mm'],pilot_nominal_diameter_mm=3.2,printed_sections=rows,
                    slice=sliced,vendor_ini_sha256=vendor,slicer=versions['slicer'],presets=ss.PRESETS,
                    scope='A/B bearing samples from the verified case base, supplied in bed orientation. No threading or brass is modeled. Trial short M2.5 OD3.5 × L2.5 insert; check the insert, real original screw, shoulder, ring and bottom clearance before printing or fitting the case. Offline slicer result only; no G-code published.')
        dest.mkdir()
        file.replace(dest/name)
        q.write(dest/'sample-checks.json',report)
        print(f'{name}: {pitch:.2f} mm axis pitch, {sliced["layers"]} layers, no slicer warnings.',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('candidate',type=Path)
    path=ap.parse_args().candidate.resolve()
    if not path.is_relative_to(fit.ROOT/'build') or path==fit.ROOT/'build':
        ap.error('Use a built candidate under build/.')
    make(path)
