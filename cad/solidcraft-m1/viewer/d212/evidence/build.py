"""Register the D2.12 atlas against its four STLs, the native CAD and the previous atlas."""
import argparse
import importlib.util
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('aligned_atlas', HERE.parents[1]/'d211/evidence/build.py')
aligned = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aligned)
lower, compact = aligned.lower, aligned.compact
revision = 'D2.12'
board_drop_mm, power_drop_mm = 2.50, 2.06  # relative to the source D2.8 atlas


def viewer_fit(fit, cad, candidate):
    """Map the checked full-assembly report to the shared atlas coordinate conventions."""
    prior=compact.CAD/'prototype-d211/published/fit-validation.json'
    assert compact.digest(prior.read_bytes())==fit['baseline_fit_report_sha256']
    before=compact.read(prior)
    assert cad['board_registration_delta_xyz_mm']==cad['power_registration_delta_xyz_mm']==[0,0,-1]
    # Horizontal travel and wall location did not change. The meshed seated
    # measurement is checked independently by the shared builder's wall ray.
    run=fit['assembly_motions']['Mac insertion']['steps_xyz_mm']
    assert run==before['continuous_motion']['Mac installation with rear panel seated']['steps_xyz_mm']
    supports=fit['board_supports']
    return dict(fit,upstream_board_sha256=cad['owner_board_sha256'],bare_shell_size_xyz_mm=fit['bare_size_mm'],
        outer_min_xyz_mm=cad['bodies'][cad['groups']['base'][0]]['bbox']['min'],
        continuous_motion={k:fit['assembly_motions'][v] for k,v in (
            ('panel vertical removal with lid, board and carrier removed','rear panel removal'),
            ('lid removal with all internals installed','lid lift'),('Mac installation with rear panel seated','Mac insertion'),
            ('loaded carrier with both boards and USB socket','loaded power carrier'))},
        front_socket_clearance_mm=before['front_socket_clearance_mm'],
        upper_guide_clearance_at_two_heights_mm=before['upper_guide_clearance_at_two_heights_mm'].keys(),
        roof_underside_z_mm=round(cad['bodies'][cad['groups']['lid'][0]]['bbox']['max'][2]-supports['roof_skin_mm'],3),
        fin_to_roof_mm=[supports['fin_to_roof_mm']]*2,fin_crests=supports['fins'],
        power_side_installation={'seated_PD_to_post_mm':fit['power']['post_seated_mm'],
                                'min_post_to_loaded_carrier_mm':fit['power']['post_during_insertion_mm']})


def power_meshes(*args):
    return aligned.power_meshes(*args,dz=-power_drop_mm)


def lower_ports(ports,contract):
    lower.lower_ports(ports,contract,mac_drop=board_drop_mm,pd_drop=power_drop_mm)


def mount_readback(mesh,baseline):
    return lower.mount_readback(mesh,baseline,seat=11.50,bottom=7.80,levels=(8.65,9.90,11.20))


def check_panel(ports,rear,panel_top,roof_hit):
    lower.check_panel(ports,rear,panel_top,roof_hit,top=34.10)


def describe(report,fit,base,new):
    before=compact.read(HERE.parents[1]/'d211/evidence/geometry.json')
    for row,old in zip(report['port_fit']['ports'],before['port_fit']['ports'],strict=True):
        assert row['id']==old['id'] and np.allclose(row['axis_xz_mm'],fit['ports']['axes_xz_mm'][row['id']])
        for key in ('axis_xz_mm','opening_center_xz_mm','bounds_xz_mm'):
            assert np.allclose(row[key],np.array(old[key])+[0,-1],atol=.006,rtol=0),(row['id'],key)
        for k,p in row['probes'].items():
            assert p['first_mesh']==old['probes'][k]['first_mesh'] and np.allclose(
                p['xz_mm'],np.array(old['probes'][k]['xz_mm'])+[0,-1],atol=.006,rtol=0)
    pd=report['port_fit']['ports'][-1]
    assert pd['id']=='PD' and pd['opening_center_xz_mm'][1]==20.04 and fit['ports']['pd_and_ethernet_opening_centers_z_mm']==[20.04]*2
    supports=fit['board_supports']
    mount=report['mount_trial']
    pocket,second=fit['insert_pockets']
    assert all(pocket[k]==second[k] for k in ('land_z_mm','pocket_depth_mm','pilot_bottom_z_mm','plastic_under_mm'))
    mount['dimensions'].update(bearing_z=pocket['land_z_mm'],pocket_bottom_z=pocket['pilot_bottom_z_mm'],
        blind_depth_mm=pocket['pocket_depth_mm'],floor_under_pocket_mm=pocket['plastic_under_mm'])
    mount['unthreaded_anti_tip']=[]
    for key in ('C','D'):
        s=supports['posts'][key]
        x,y=s['axis_xy_mm']; xy=[x+.6,round(y+2.82,4)]
        z=base.ray_cast([*xy,17],[*xy,12])[0].position[2]
        assert abs(z-supports['floor_z_mm']-s['height_above_floor_mm'])<.005
        mount['unthreaded_anti_tip'].append(dict(axis_xy_mm=[x,y],land_xy_mm=xy,land_z_mm=round(z,4)))
    mount['scope']='A/B accept short M2.5 inserts; C/D are unthreaded. Inserts and stock screws are not modelled.'
    counts=aligned.power_anchors(report,new,-power_drop_mm,retainer_z=29.19)
    report.update(revision=revision,edition='low-profile full enclosure')
    report['trial_fit'].update(board_supports=supports,power=fit['power'],ports=fit['ports'],
        registered_board_drop_from_d211_mm=1.00,optional_antennas=fit['optional_antenna_envelopes'])
    report['service']['scope']=report['service']['scope'].replace('D2.9',revision)
    report['sources'].update(prior_atlas_sha256=before['assembly_sha256'],translated_power_mesh_counts=counts,
        note='Registered current STLs and native CAD. All 59 Mac reference meshes, both power modules with their 17 illustrative details, the socket, and the eight openings are 1.00 mm below D2.11. Optional antenna references 13 and 14 also move down 1.00; antenna 11 and the historical PCB v1 retain their datum.')
    assert report['size_xyz_mm']==[167,109.91,32.9] and report['trial_fit']['roof_underside_z_mm']==36.5


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled.')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--candidate',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    compact.build(args.candidate,args.output,sys.modules[__name__])
