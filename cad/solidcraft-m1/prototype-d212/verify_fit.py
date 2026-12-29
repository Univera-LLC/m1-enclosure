"""Numerical cold-fit checks on the four delivered print meshes and registered electronics. No rendering."""
import argparse
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
import trimesh as tm

from build_d212 import AXES, DROP, FILES, FLOOR, HERE, PILOT_BOTTOM, REV, ROOT, SEAT, frozen, q as io

f=io.module('d211_verification',HERE.parent/'prototype-d211/check_fit.py')
q=f.q
vertical, ray, rounded = f.vertical, f.ray, f.rounded


def pockets(base, precision):
    rows=[]
    for x,y in AXES:
        outer,bottom=vertical(base,x,y,5.85,SEAT+.16)
        land=[vertical(base,x+dx,y+dy,5.85,SEAT+.16)[-1] for dx,dy in [(2.65,0),(-2.65,0),(0,2.65),(0,-2.65)]]
        q.near([outer,bottom],[6,PILOT_BOTTOM]);q.near(land,SEAT)
        radii=[]
        for z in (PILOT_BOTTOM+.15,FLOOR+.35,SEAT-.18):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                hits=base.ray_cast([x,y,z],[x+5*dx,y+5*dy,z])
                r=np.linalg.norm(np.array(hits[0].position)[:2]-[x,y])
                q.near(r,1.60,precision);radii.append(r)
                if z>FLOOR:
                    q.near(np.linalg.norm(np.array(hits[1].position)[:2]-[x,y]),3.50,.05)
        disk=f.md.Manifold.cylinder(PILOT_BOTTOM-outer,1.75,circular_segments=80).translate([x,y,outer])
        assert (disk-base).volume()<.0001
        rows.append(dict(axis_xy_mm=[x,y],pocket_depth_mm=rounded(np.mean(land)-bottom),plastic_under_mm=rounded(bottom-outer),
            land_z_mm=rounded(np.mean(land)),pilot_bottom_z_mm=rounded(bottom),section_diameter_range_mm=rounded(2*np.array([min(radii),max(radii)]))))
    return rows


def mac_and_floor(file,base,lid):
    scene=tm.load_scene(file,process=False); prev=tm.load_scene(frozen('mac-board-reference.glb','reference'),process=False)
    assert set(prev.graph.nodes_geometry)==set(scene.graph.nodes_geometry) and len(scene.graph.nodes_geometry)==59
    triangles={}
    for n in scene.graph.nodes_geometry:
        t=q.triangles(scene,n);q.near(t,q.triangles(prev,n)+[0,0,-DROP],.000007)
        if '__SOURCE_20_' in n or n.endswith('owner-23-crest-field') or '__D26_' in n:
            triangles[n]=t
    board=q.shape(np.concatenate(list(triangles.values())))
    fr4=next(t for n,t in triangles.items() if 'SOURCE_20_logic_macfr4_d2' in n)
    # Identify the dominant underside of the laminate independently of the rings
    # and the single lowest projecting feature. Do not equate any two of them.
    down=fr4[np.cross(fr4[:,1]-fr4[:,0],fr4[:,2]-fr4[:,0])[:,2]<0]
    horizontal=down[np.ptp(down[:,:,2],axis=1)<.00001]
    heights=horizontal[:,0,2].round(4); areas=tm.triangles.area(horizontal)
    plane=max(np.unique(heights),key=lambda z:areas[heights==z].sum())
    floor_hits=[]
    for x,y in [(0,0),(30,-12),(12,-5),(-12,-5),(30,0),(-10,0)]:
        b=vertical(board,x,y,5.85,20); a=vertical(base,x,y,5.85,plane-.001)
        if len(a)>=2 and len(b) and abs(b[0]-plane)<.002:
            q.near(a[-1],FLOOR);floor_hits.append([x,y,rounded(plane-a[-1])])
    assert floor_hits and areas[heights==plane].sum()>8000
    low=q.bounds(board)[0,2]
    pad=board.trim_by_plane([0,0,-1],-(low+.002));x,y=q.bounds(pad).mean(axis=0)[:2]
    floor=vertical(base,x,y,5.85,low-.01)[-1];q.near(vertical(board,x,y)[0],low)
    q.near([plane-floor,low-floor],[5.5,2.1])
    posts={}
    for key,(x,y) in zip('ABCD',[*AXES,(-55.,28.85),(22.,28.85)],strict=True):
        px,py=(x+2.65,y) if key in 'AB' else (x+.60,y+2.82)
        land=vertical(base,px,py,5.85,15.0)[-1];under,top=vertical(board,px,py,5.85,19)[:2]
        around=vertical(base,x,y+4.10,5.85,11.)[-1];q.near(around,FLOOR)
        q.near([land-around,under-land],[3.1,0] if key in 'AB' else [5.2,.30])
        posts[key]=dict(axis_xy_mm=[x,y],height_above_floor_mm=rounded(land-around),gap_to_ring_or_tab_mm=rounded(under-land),
                        contact_stack_mm=rounded(top-under))
    crest=next(t.reshape(-1,3) for n,t in triangles.items() if n.endswith('owner-23-crest-field'))
    top=crest[:,2].max(); xs=np.unique(crest[np.isclose(crest[:,2],top,rtol=0,atol=.00001),0].round(5))
    assert len(xs)==46
    roofs=np.array([vertical(lid,x,4.6,top,41) for x in xs.reshape(23,2).mean(axis=1)])
    q.near(roofs,np.tile([36.5,38.9],(23,1)));q.near(roofs[:,0]-top,2.10)
    return board,dict(posts=posts,bare_pcb_under_z_mm=rounded(plane),floor_z_mm=rounded(floor),
        bare_pcb_to_floor_mm=rounded(plane-floor),bare_pcb_probe_xyz_gap_mm=floor_hits,
        lowest_feature_xyz_mm=rounded([*q.bounds(pad).mean(axis=0)[:2],low]),lowest_to_solid_floor_mm=rounded(low-floor),
        fins=len(roofs),fin_to_roof_mm=rounded(roofs[0,0]-top),roof_skin_mm=rounded(roofs[0,1]-roofs[0,0]))


def run(out, *, sill_y=56.80, relieved_lip=False):
    cad=q.read(out/'cad-validation.json');stl=q.read(out/'print/stl-checks.json');oldfit=q.read(frozen('fit-validation.json'))
    assert cad['revision']==stl['revision']==REV and q.sha(out/'cad-validation.json')==stl['cad_report_sha256']
    for name,h in cad['files_sha256'].items(): assert q.sha(out/name)==h,name
    items={}
    for k,ns in FILES.items():
        src=out/'geometry'/(k+'.glb');assert q.sha(src)==cad['geometry_sha256'][src.name]
        items.update(q.objects(src,ns))
    assert len(items)==16
    parts={n:f.printed(out/'print'/n,r) for n,r in stl['parts'].items()}
    for n,r in stl['parts'].items():
        actual=items[r['body']];q.near(q.bounds(actual),q.bounds(parts[n]),.005)
        assert f.shape_error(actual,parts[n]) < (9 if n==f.BASE else .09),n
        items[r['body']]=parts[n]  # assembly and travel proofs are for the actual print set
    base,panel,lid,carrier=[parts[n] for n in (f.BASE,f.PANEL,f.LID,f.SADDLE)]
    mac=out/'board-study/mac-board-reference.glb';assert q.sha(mac)==cad['owner_board_sha256']
    board,supports=mac_and_floor(mac,base,lid); recess=pockets(base,.015)
    print('Checked PCB/ring/lowest datums, all four posts, both blind bores and 23 fin crests.',flush=True)
    assembly={**items,'Mac':board}; bb=np.vstack([q.bounds(m) for m in assembly.values()])
    q.near(np.ptp(bb,axis=0),[167,109.91,32.9])
    overlaps={a+'/'+b:q.overlap(m,n) for (a,m),(b,n) in combinations(assembly.items(),2)}
    assert len(overlaps)==136 and max(overlaps.values())<.00045,sorted(overlaps.items(),key=lambda p:-p[1])[:5]
    # Run the known cable gauges in their original D2.11 frame. All tested solids,
    # including this candidate's floor, are translated together. Report native Z below.
    lift=lambda m:m.translate([0,0,DROP])
    metal=items[FILES['socket'][0]];tongue=items[FILES['socket_insert'][0]]
    rear=f.verify_ports(lift(panel),f.old_print(f.PANEL),lift(metal),lift(tongue),lift(board),lift(base),lift(lid),relieved_lip=relieved_lip)
    assert rear['simultaneous_cables']==8
    actual=f.face_rows(panel);before=f.face_rows(f.old_print(f.PANEL,'2.11'))
    centers=q.read(out/'print/panel-paths.json')['registered_centers_xz_mm']
    assert set(centers)==set(actual)==set(before)
    for k,poly in actual.items():
        q.near(np.array([poly.min(axis=0),poly.max(axis=0)]),np.array([before[k].min(axis=0),before[k].max(axis=0)])-[0,DROP],.005)
        q.near(centers[k],np.array(rear['ports'][k]['axis_xz_mm'])-[0,DROP],.005)
    rj=vertical(panel,-64.65+5,57.325)[1:3];pd=actual['PD'][:,1]
    zpd=(pd.max()+pd.min())/2; zrj=rj.mean()
    q.near([zpd,zrj,centers['PD'][1]],[20.04,20.04,20.14])
    # Field entry/rib behind the outer face: do not count the wide solid
    # perimeter at the very bottom as material below the deep Ethernet pocket.
    field=vertical(panel,-64.65,54.79,6,37);rib=field[1]-field[0]
    q.near(rib,1.99,.015)
    # D2.14 measures the outside sill beyond the recessed channel.
    sill=vertical(base,-64.65,sill_y,5.85,16.)[-1]; latch_min=actual['RJ'][:,1].min()
    q.near(latch_min-sill,5.55,.008)
    power={n:items[n] for k in q.POWER for n in FILES[k]}
    fixed={k:v for k,v in assembly.items() if k not in set(FILES['lid_screws']+FILES['lid'])}
    moves={'Mac insertion':q.path_checks('Mac',q.TRAVEL,{'Mac':board},{'base':base,'panel':panel}),
        'rear panel removal':q.lift_panel(panel,base),
        'loaded power carrier':q.path_checks('power',f.old.POWER_MOVES,power,{k:v for k,v in fixed.items() if k not in power}),
        'lid lift':q.path_checks('lid',[[0,0,0],[0,0,49]],{'lid':lid},fixed)}
    stops={}
    for label,shift,body in [('up',[0,0,.3],lid),('down',[0,0,-.10],base),('forward',[0,-.10,0],base),
            ('back',[0,.10,0],base),('left',[-.19,0,0],base),('right',[.19,0,0],base)]:
        v=q.overlap(panel.translate(shift),body);assert v>.001,(label,v);stops[label]=rounded(v)
    post=base^q.box([-89.60,24.,FLOOR+.005],[-81.45,30.,36.52])
    during=min(q.whole_moving_gap(post,m,a,b) for a,b in pairwise(f.old.POWER_MOVES) for m in power.values())
    seated=post.min_gap(power['D2_CMTPD_POPULATION_GAUGE'],12.)
    q.near([seated,during],[1.25,.55],.007)
    screw_tip=q.bounds(items['D2_LID_FIXING_3'])[0,2]; bore=vertical(post,-85.45,27.,8.65,36.6)[0]
    q.near([screw_tip-bore,36.5-screw_tip],[2.195,5.605])
    module_stops={}
    for n in FILES['boards']:
        m=power[n]
        down=q.overlap(m.translate([0,0,-.12]),carrier);up=q.overlap(m.translate([0,0,.68]),lid)
        assert down>.4 and up>.15,(n,down,up)
        module_stops[n]=dict(down_into_seat_mm3=rounded(down),up_into_keeper_mm3=rounded(up))
    for part,xyz,host,t in [(carrier,[0,0,.36],lid,.20),(metal,[0,0,.47],lid,.001),(metal,[0,0,-.36],carrier,.001),
                             (metal,[0,-.30,0],carrier,.10),(carrier,[0,0,-.1],base,1.)]:
        assert q.overlap(part.translate(xyz),host)>t
    mini=power['D2_MINI560_FR4_GAUGE']
    central=[]
    for y in (-19.,-4.,4.5):
        a=vertical(carrier,-78.,y,6.,12.)[-1];b=vertical(mini,-78.,y,6.,15.)[0]
        central.append(b-a)
    q.near(central,.59,.005)
    peg_gap=vertical(mini,-78.,-9.29,6.,15.)[0]-vertical(base,-78.,-9.29,6.,15.)[-1]
    q.near(peg_gap,.59,.005)
    peg=base^q.box([-82,-13,FLOOR+.002],[-76,-6,11.60])
    for dx,dy in [(.50,0),(-.50,0),(0,.50),(0,-.50)]:
        assert q.overlap(peg,carrier.translate([dx,dy,0]))>.06,(dx,dy,'forward peg must still locate')
    # If we had moved only the electronic assemblies they would collide with the old saddle/panel.
    prevcarrier=f.old_print(f.SADDLE,'2.11'); old_panel=f.old_print(f.PANEL,'2.11')
    wrong_panel=q.overlap(board,old_panel); wrong_mount=q.overlap(mini,prevcarrier)
    assert wrong_panel>1 and wrong_mount>.1,(wrong_panel,wrong_mount)
    print('Checked 136 pairs, four service motions, eight plugs and positive retention controls.',flush=True)
    air={}
    for n,row in oldfit['air_corridors'].items():
        # Inlet slots and under-floor path unchanged; move upper waypoints with
        # the heatsink/power modules and outlet. Check every segment of this path.
        pts=[[x,y,z-DROP if z>20 else z] for x,y,z in row['path_xyz_mm']]
        for a,b in pairwise(pts):
            probe=q.box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for k,m in assembly.items(): q.clear(probe,m,(n,k,'1.4 mm air path'))
        air[n]=pts
    assert len(air)==21
    refs=HERE.parent/'viewer/d28/atlas-evidence/references.glb';assert q.sha(refs)==oldfit['upstream_antenna_reference_sha256']
    scene=tm.load_scene(refs,process=False);ant=0;antenna_notes={}
    old_board=board.translate([0,0,DROP])
    for n in scene.graph.nodes_geometry:
        if '__rf__antenna__SOURCE_' not in n:continue
        m=q.shape(q.triangles(scene,n))
        if n.endswith('SOURCE_13'):m=m.translate([0,0,-1.50])
        before=q.overlap(m,old_board);unmoved_lid=q.overlap(m,lid)
        if n.endswith(('SOURCE_13','SOURCE_14')):m=m.translate([0,0,-DROP])
        now=q.overlap(m,board)
        assert now<=before+.00045,(n,before,now)
        if n.endswith('SOURCE_14'):assert unmoved_lid>1.0
        antenna_notes[n]=dict(previous_board_reference_overlap_mm3=rounded(before),board_reference_overlap_mm3=rounded(now),
                              lid_overlap_without_relocation_mm3=rounded(unmoved_lid))
        for k,v in items.items():q.clear(m,v,(n,k,'antenna envelope'));ant+=1
    assert ant==48
    return dict(revision=REV,status='passed',physical_status='NOT TESTED',units='mm',bare_size_mm=rounded(np.ptp(bb,axis=0)),
        board_supports=supports,insert_pockets=recess,maximum_seated_overlap_mm3=max(overlaps.values()),seated_pairs=len(overlaps),
        assembly_motions=moves,air_corridors=air,historical_antenna_static_checks=ant,optional_antenna_envelopes=antenna_notes,panel_stops_mm3=stops,
        ports=dict(simultaneous=8,axes_xz_mm=centers,
            **({'audio_gauge':rear['connector_gauges']['audio']} if relieved_lip else {}),pd_and_ethernet_opening_centers_z_mm=rounded([zpd,zrj]),
            ethernet_lower_pocket_rib_mm=rounded(rib),ethernet_latch_to_sill_mm=rounded(latch_min-sill),
            example_plug_boot_gap_mm=rear['adjacent_ethernet_pd_boot_gap_mm'],example_latch_finger_break_even_feet_mm=rear['loaded_feet_for_zero_nominal_desk_gap_mm']),
        power=dict(post_seated_mm=rounded(seated),post_during_insertion_mm=rounded(during),mini_center_slot_clearance_mm=rounded(min(central)),
            mini_peg_clearance_mm=rounded(peg_gap),
            module_stop_challenges=module_stops,old_panel_interference_mm3=rounded(wrong_panel),old_carrier_interference_mm3=rounded(wrong_mount)),
        baseline_fit_report_sha256=q.sha(frozen('fit-validation.json')),candidate_cad_report_sha256=q.sha(out/'cad-validation.json'),
        measured_print_base_sha256=q.sha(out/'print'/f.BASE),measured_print_panel_sha256=q.sha(out/'print'/f.PANEL),
        measured_print_saddle_sha256=q.sha(out/'print'/f.SADDLE),measured_print_lid_sha256=q.sha(out/'print'/f.LID),
        scope='Source meshes and nominal parts, fixed frame and trial inserts; original 4 mm is approximate and its datum unconfirmed. No measured screws, printer tolerance, wiring, real plug/feet, load, cooling or RF test.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path)
    out=ap.parse_args().candidate.resolve()
    if not out.is_relative_to(ROOT/'build') or (out/'fit-validation.json').exists(): ap.error('Use a new built candidate.')
    q.write(out/'fit-validation.json',run(out))
    print('D2.12 digital fit passed; real hardware untested.')
