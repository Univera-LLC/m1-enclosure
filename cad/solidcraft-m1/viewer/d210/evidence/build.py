"""Pack the D2.10 atlas; all display witnesses use the registered candidate's triangles."""
import argparse
import importlib.util
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('compact_atlas', HERE.parents[1]/'d29/evidence/build.py')
compact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compact)


def mount_readback(mesh, baseline, seat=12.50, bottom=8.40, levels=(8.65,10.45,12.25)):
    solid = compact.atlas.solid(mesh)
    def ray(a,b): return np.array([h.position for h in solid.ray_cast(a,b)])
    rows=[]
    for x,y in baseline['axes']:
        axis = ray([x,y,13],[x,y,5.5])[:,2]
        assert np.allclose(axis,[bottom,6.00],rtol=0,atol=.005)
        lands=[ray([x+dx,y+dy,seat+.5],[x+dx,y+dy,seat-.5])[0,2] for dx,dy in [(2.8,0),(-2.8,0),(0,2.8),(0,-2.8)]]
        assert np.allclose(lands,seat,rtol=0,atol=.005)
        sections=[]
        for z in levels:
            hits=[np.linalg.norm(ray([x,y,z],[x+dx*5,y+dy*5,z])[:,:2]-[x,y],axis=1)
                  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]]
            assert all(len(v)==2 for v in hits)
            diam=np.array([hits[0]+hits[1],hits[2]+hits[3]])
            assert np.allclose(diam[:,0],3.2,rtol=0,atol=.01) and np.allclose(diam[:,1],7,rtol=0,atol=.08)
            sections.append(dict(z_mm=z,bore_xy_mm=diam[:,0].round(4).tolist(),boss_xy_mm=diam[:,1].round(4).tolist()))
        rows.append(dict(axis_xy_mm=[x,y],floor_under_pocket_mm=round(float(axis[0]-axis[1]),4),
                         pocket_depth_mm=round(float(min(lands)-axis[0]),4),sections=sections))
    return solid,rows


def lower_ports(ports,contract,mac_drop=1.50,pd_drop=None):
    """Translate only absolute X/Z coordinates; spans, radii, face depth, and PD do not move."""
    for k,row in ports['ports'].items():
        if k=='PD' and pd_drop is None:continue
        def shift(p): return [p[0],round(p[1]-(pd_drop if k=='PD' else mac_drop),6)]
        for key in ('axis_xz_mm','masked_bezel_probe_xz_mm','field_witness_xz_mm','exposed_entrance_probe_xz_mm','aperture_center_xz_mm'):
            row[key]=shift(row[key])
        row['aperture_outline_xz_mm']=[shift(p) for p in row['aperture_outline_xz_mm']]
        if k=='PD':continue
        c=contract['ports'][k]
        c['front_ray_probes_xz_mm']={id:shift(p) for id,p in c['front_ray_probes_xz_mm'].items()}
        for key in ('axis_xz_mm','outer_center_xz_mm','protruding_collar_center_xz_mm'):
            if key in c:c[key]=shift(c[key])
        for key in ('outer_loops_xz_mm','inner_loops_xz_mm'):
            c[key]=[[shift(p) for p in loop] for loop in c[key]]


def check_panel(ports,rear,panel_top,roof_hit,top=35.10):
    assert np.allclose([panel_top,roof_hit],[top,top+.20],rtol=0,atol=.005)
    # Re-measure face webs, including non-rigid pairs containing the stationary PD input.
    by_id={a:np.array(v['outline_xz_mm']) for a,v in zip(('A1','A2','audio','HDMI','TB1','TB2','RJ','PD'),rear['openings'])}
    def distance(a,b):
        v=np.roll(b,-1,axis=0)-b; w=a[:,None,:]-b
        t=np.clip((w*v).sum(axis=2)/(v*v).sum(axis=1),0,1)
        return np.linalg.norm(w-t[:,:,None]*v,axis=2).min()
    for key in ports['webs_face_mm']:
        a,b=(by_id[k] for k in key.split('/'))
        ports['webs_face_mm'][key]=round(float(min(distance(a,b),distance(b,a))),4)
    ports['minimum_web_mm']=min(ports['webs_face_mm'].values())
    assert abs(ports['minimum_web_mm']-4.08)<.01


def describe(report,fit,base,new,expected_seated_pd_gap=1.0607):
    report.update(revision='D2.10',edition='lower cold-fit')
    m=report['mount_trial']
    m['dimensions'].update(bearing_z=12.50,pocket_bottom_z=8.40,blind_depth_mm=4.10,floor_under_pocket_mm=2.40)
    tips=[]
    for x in (-55,22):
        xy=[x+.6,31.67]
        z=base.ray_cast([*xy,17],[*xy,13])[0].position[2]
        assert abs(z-14.6)<.005
        tips.append(dict(axis_xy_mm=[x,28.85],land_xy_mm=xy,land_z_mm=round(z,4)))
    m['unthreaded_anti_tip']=tips
    supports=fit['board_supports']
    assert np.allclose([s['height_above_floor_mm'] for s in supports['stations']],[4.1,4.1,6.2,6.2],atol=.005,rtol=0)
    assert np.allclose([s['gap_mm'] for s in supports['stations']],[0,0,.3,.3],atol=.005,rtol=0)
    assert abs(supports['lowest_component_to_floor_mm']-3.1)<.005
    report['trial_fit']['board_supports']=supports
    report['trial_fit']['registered_board_drop_mm']=fit['registered_board_drop_mm']
    m['scope']='Two short M2.5 trial pilots, two unthreaded anti-tip supports. Inserts, original screws and wiring not modelled.'
    report['service']['scope']=report['service']['scope'].replace('D2.9','D2.10')
    report['sources']['note']='Four printed parts use registered D2.10 STL facets. Lid screws use D2.10 CAD. All 59 Mac meshes follow the board down 1.50 mm. The PD input, carrier and 17 module illustrations retain their position. Optional antenna 13 follows the board for comparison; its tab already overlaps the source board. Antennas 11 and 14 retain their shell reference positions. See CREDITS.txt and THIRD_PARTY.md.'
    assert report['size_xyz_mm']==[167,109.91,33.9] and fit['fin_to_roof_mm']==[2.1,2.1]
    assert abs(fit['power_side_installation']['seated_PD_to_post_mm']-expected_seated_pd_gap)<.006
    assert report['trial_fit']['digital_air_corridor_count']==21


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions enabled.')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--candidate',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    compact.build(args.candidate,args.output,sys.modules[__name__])
