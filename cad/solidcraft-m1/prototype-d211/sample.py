"""Verify D2.11's unchanged A/B sample against the actual base and slice the exact issued STL."""
import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import numpy as np
import trimesh as tm
import check_fit as f
from check_fit import q


def make(out):
    sys.path.insert(0,str(f.ROOT/'tools'));import cad_build
    _,slicer,versions=cad_build.toolchain()
    ledger=out/'print/stl-checks.json';cad=out/'cad-validation.json';record=q.read(ledger)
    assert record['revision']==q.read(cad)['revision']=='D2.11' and record['cad_report_sha256']==q.sha(cad)
    base_file=out/'print'/f.BASE;name='06-lower-mount-sample.stl';source=f.frozen(name)
    prior=q.read(f.frozen('sample-checks.json'))
    assert q.sha(base_file)==prior['source_base_sha256']==q.sha(f.frozen(f.BASE)) and q.sha(source)==prior['sample_mesh_sha256']
    full=f.printed(base_file,record['parts'][f.BASE]);crop=prior['crop_registered_mm'];clipped=full^q.box(*crop)
    mesh=tm.load_mesh(source,process=True)
    assert mesh.is_volume and mesh.body_count==1
    translation=np.asarray(prior['registered_to_bed_translation_mm'])
    sample=q.shape(mesh.triangles).translate(-translation)
    delta=f.shape_error(sample,clipped);assert delta<.025,delta
    rows=f.old.pocket_sections(sample,.011);pitch=np.linalg.norm(np.subtract(rows[1]['axis_xy_mm'],rows[0]['axis_xy_mm']))
    q.near(pitch,99.95);q.near(mesh.extents,[110.75,18.35,6.5])
    dest=out/'samples';assert not dest.exists()
    with TemporaryDirectory(prefix='d211-sample-',dir=out) as tmp:
        ss=q.module('d211_sample_slicer',f.CAD/'prototype-d2/check_slices.py')
        ss.TMP=Path(tmp)/'slice'; config,vendor=ss.config(slicer)
        assert vendor==prior['vendor_ini_sha256']
        row=ss.slice_one(slicer,config,source)
        assert not row['warnings'] and row['layers']==32 and row['input_sha256']==q.sha(source)
        report=dict(revision='D2.11',physical_status='NOT TESTED',units='mm',sample_mesh_sha256=q.sha(source),
                    source_base_sha256=q.sha(base_file),cad_report_sha256=q.sha(cad),stl_checks_sha256=q.sha(ledger),
                    crop_registered_mm=crop,registered_to_bed_translation_mm=translation.tolist(),size_xyz_mm=f.rounded(mesh.extents),
                    closed_shells=mesh.body_count,registered_crop_symmetric_difference_mm3=round(delta,6),
                    bearing_pitch_mm=f.rounded(pitch),blind_depth_mm=rows[0]['pocket_depth_mm'],floor_under_pilot_mm=rows[0]['plastic_under_mm'],
                    pilot_nominal_diameter_mm=3.2,printed_sections=rows,slice=row,vendor_ini_sha256=vendor,slicer=versions['slicer'],
                    presets=ss.PRESETS,upstream_d210_sample_checks_sha256=q.sha(f.frozen('sample-checks.json')),
                    scope='Identical D2.10 sample, verified against both D2.11 seats and re-sliced. Trial insert and screw fit untested.')
        dest.mkdir();shutil.copyfile(source,dest/name);q.write(dest/'sample-checks.json',report)
    print('D2.11 two-post sample matches the actual base and sliced without warnings.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path)
    out=ap.parse_args().candidate.resolve()
    if not out.is_relative_to(f.ROOT/'build') or out==f.ROOT/'build':ap.error('Use a candidate below build/.')
    make(out)
