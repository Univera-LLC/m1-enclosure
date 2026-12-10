"""Build the D2.11 atlas from all four registered STLs and the actual commercial power models."""
import argparse
import importlib.util
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lower_atlas', HERE.parents[1]/'d210/evidence/build.py')
lower=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lower)
compact=lower.compact
revision='D2.11'
DZ=-1.06
mount_readback=lower.mount_readback


def power_meshes(old,native,by_body,replacements,cad,fit,dz=DZ):
    """Use the current source for every PCB, population, shell and tongue.

    Re-register only the 17 stylized surface details; the historical alternative
    PCB and the floor spine are not part of this rigid transformation.
    """
    names=[name for group in ('boards','population','socket','socket_insert') for name in cad['groups'][group]]
    assert len(names)==8
    if dz==DZ:assert abs(fit['pd_alignment']['shift_from_d210_mm']-DZ)<.0001
    for name in names:
        key=by_body[name]
        assert np.allclose(native[name].bounds,old[key].bounds+[0,0,dz],atol=.012,rtol=0),key
        replacements[key]=native[name]
    offsets={}
    for key,m in old.items():
        if key.startswith(('look__trigger__','look__buck__')):
            offsets[key]=[0,0,dz]
            detail=m.copy()
            detail.apply_translation(offsets[key])
            replacements[key]=detail
    assert len(offsets)==17
    return offsets


def lower_ports(ports,contract):
    lower.lower_ports(ports,contract)
    row=ports['ports']['PD']
    shift=lambda p:[p[0],round(float(p[1]+DZ),6)]
    for k in ('axis_xz_mm','masked_bezel_probe_xz_mm','exposed_entrance_probe_xz_mm','field_witness_xz_mm','aperture_center_xz_mm'):
        row[k]=shift(row[k])
    row['aperture_outline_xz_mm']=[shift(p) for p in row['aperture_outline_xz_mm']]


def check_panel(ports,rear,panel_top,roof_hit):
    lower.check_panel(ports,rear,panel_top,roof_hit)
    row=next(p for p in rear['openings'] if p['id']=='pd-in')
    assert np.allclose(np.asarray(row['bounds_xz_mm'])[:,1],[16.605,25.475],atol=.005,rtol=0)


def describe(report,fit,base,new):
    lower.describe(report,fit,base,new,expected_seated_pd_gap=fit['power_side_installation']['seated_PD_to_post_mm'])
    prior=compact.read(HERE.parents[1]/'d210/evidence/geometry.json')
    port=report['port_fit']['ports'][-1]; assert port['id']=='PD'
    assert np.allclose(port['axis_xz_mm'],[-79.925,21.14],rtol=0,atol=.001)
    assert np.allclose(port['opening_center_xz_mm'],[-79.925,21.04],rtol=0,atol=.001)
    for before,after in zip(prior['port_fit']['ports'],report['port_fit']['ports']):
        assert before['id']==after['id']
        d=DZ if after['id']=='PD' else 0
        for key in ('axis_xz_mm','opening_center_xz_mm','bounds_xz_mm'):
            assert np.allclose(after[key],np.array(before[key])+[0,d],rtol=0,atol=.006),(after['id'],key)
        for k,v in after['probes'].items():
            prev=before['probes'][k]
            assert v['first_mesh']==prev['first_mesh']
            assert np.allclose(v['xz_mm'],np.array(prev['xz_mm'])+[0,d],rtol=0,atol=.006)
    check=fit['pd_alignment']['revisions'][revision]
    assert abs(check['pd_mouth_center_z_mm']-port['opening_center_xz_mm'][1])<.005
    assert abs(check['ethernet_main_center_z_mm']-check['pd_mouth_center_z_mm'])<.005
    assert np.allclose(check['pd_minus_ethernet_edges_mm'],[.145,-.145],rtol=0,atol=.006)
    counts=power_anchors(report,new,DZ)
    report.update(revision=revision,edition='aligned PD cold-fit')
    report['service']['scope']=report['service']['scope'].replace('D2.10',revision)
    report['trial_fit']['pd_alignment']=fit['pd_alignment']
    report['trial_fit']['power_mount']=fit['power_mount']
    report['sources'].update(prior_atlas_sha256=prior['assembly_sha256'],translated_power_mesh_counts=counts,
        note='Current registered D2.11 STL facets and CAD form the base, panel, rebuilt carrier, lid, lid screws, commercial board gauges and USB-C shell/tongue. Both PCBs and their 17 illustrative component surfaces are 1.06 mm below D2.10. The mounting spine and base pegs retain their datum. The 59 Mac reference meshes retain the D2.10 registration. Optional antennas and alternative PCB v1 are separate historical studies.')


def power_anchors(report,new,dz,retainer_z=30.19):
    counts={}
    for part in ['trigger','buck','socket']:
        delta=report['service']['power_datum_offsets_xyz_mm'][part]
        delta[2]=round(delta[2]+dz,6)
        counts[part]=sum(n.split('__')[1]==part for n in new)
    # The old pins for the saddle, boards and cutaways cannot all be translated:
    # only the board seats/retainers move. Snap each proposed label to a current
    # triangle; store registered CAD coordinates and the runtime's local datum.
    sections=report['power_view_sections']
    def anchor(part,target):
        if part in ('floorDetail','lidDetail'):
            details,= (s for n,s in sections.items() if n.startswith('cutaway__'+part+'__'))
            a,b=details['box_xyz_mm']
            tris=new[details['source_mesh']].triangles
            tris=tris[((tris>=a)&(tris<=b)).all(axis=(1,2))]
        else:
            tris=np.concatenate([m.triangles for n,m in new.items() if n.split('__')[1]==part and not n.startswith('gauge__')])
        nearest=compact.tm.triangles.closest_point(tris,np.tile(target,(len(tris),1)))
        index=np.linalg.norm(nearest-target,axis=1).argmin()
        q=nearest[index]
        assert np.linalg.norm(q-target)<4,(part,target,q)
        datum=report['service']['power_datum_offsets_xyz_mm'].get(part,[0,0,0])
        return dict(part=part,xyz_mm=np.round(q,5).tolist(),local_xyz_mm=np.round(q-datum,5).tolist())
    report['service']['power_label_anchors']={
        'inside_pd':anchor('trigger',[-78,31.71,29+dz]),'pd':anchor('trigger',[-79,30.71,21+dz]),
        'buck':anchor('buck',[-81,-7.29,25+dz]),'saddle':anchor('saddle',[-79.3,11.71,11.15]),
        'retainer':anchor('lidDetail',[-77.5,21.5,retainer_z]),
        'saddle_side':anchor('saddle',[-85.55,46.21,22+dz]),'floor':anchor('floorDetail',[-79.1,-9,8.4])}
    return counts


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled.')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--candidate',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    compact.build(args.candidate,args.output,sys.modules[__name__])
