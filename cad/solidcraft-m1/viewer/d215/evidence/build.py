"""Register D2.15 print meshes in the unchanged D2.12 board and port frame."""
import argparse
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('profile212', HERE.parents[1]/'d212/evidence/build.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)
compact = profile.compact
revision = 'D2.15'
board_drop_mm = profile.board_drop_mm
power_meshes, lower_ports = profile.power_meshes, profile.lower_ports
mount_readback, check_panel = profile.mount_readback, profile.check_panel


def viewer_fit(fit, cad, candidate):
    previous = compact.CAD/'prototype-d212/candidate/cad-validation.json'
    assert compact.digest(previous.read_bytes()) == cad['baseline_cad_report_sha256']
    source = compact.read(previous)
    assert cad['owner_board_sha256'] == source['owner_board_sha256']
    for name,body in cad['bodies'].items():
        for side in ('min','max'):
            assert all(abs(x-y)<1e-9 for x,y in zip(body['bbox'][side],source['bodies'][name]['bbox'][side],strict=True))
    # The shared motion checks still use the D2.11 -> D2.12 datum change.
    return profile.viewer_fit(fit,source,candidate)


def describe(report,fit,base,new):
    profile.describe(report,fit,base,new)
    previous = compact.read(HERE.parents[1]/'d213/evidence/geometry.json')
    assert previous['port_fit']['ports'] == report['port_fit']['ports']
    report.update(revision=revision,edition='external rear lips')
    report['service']['scope'] = report['service']['scope'].replace('D2.12',revision)
    report['trial_fit']['rear_lips'] = fit['rear_lips']
    report['sources'].update(prior_atlas_sha256=previous['assembly_sha256'],
        note='D2.12 registration. External lips and round audio relief added to 03 and 04. Saddle 01 and panel 02 unchanged.')


if __name__ == '__main__':
    if not __debug__: raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    compact.build(args.candidate,args.output,sys.modules[__name__])
