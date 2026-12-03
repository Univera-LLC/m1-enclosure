"""D2.10 cold-fit checks on exported solids in the registered +Y port, +Z up frame (mm).

From the root: uv run --locked python cad/solidcraft-m1/prototype-d210/check_fit.py build/NEW
No rendering. The registered D2.10 Mac reference already includes its -1.50 mm relocation.
"""
import argparse
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
CAD, ROOT = HERE.parent, HERE.parents[2]
sys.path.insert(0, str(CAD/'prototype-d29'))
import check_trial as q

BASE, PANEL, LID = '03-monolithic-base.stl', '02-flat-rear-panel.stl', '04-vented-lid.stl'
AXES = [(-52., -34.35), (47.95, -34.35)]
DROP = 1.50
RECEIPT = ROOT/'release/d2.9-manifest.json'
POWER_MOVES = [[0, -2.10, 49], *q.TRAVEL[1:]]


def rounded(values):
    return np.asarray(values).round(4).tolist()


def old_file(url):
    row = q.read(RECEIPT)['files'][url]
    p = ROOT/row['source']
    assert q.sha(p) == row['sha256'], url
    return p


def printed(file, record):
    assert q.sha(file) == record['sha256'] and record['closed_shells'] == 1, file
    mesh = tm.load_mesh(file, process=True)
    assert mesh.is_volume and mesh.body_count == 1, file
    q.near(mesh.extents, record['size_xyz_mm'], .015)
    q.near(mesh.bounds[0], [0, 0, 0], .01)
    rx, ry, rz = record['rotation_xyz_deg']
    assert ry == rz == 0
    return q.shape(mesh.triangles).translate(-np.asarray(record['registered_to_bed_translation_mm'])).rotate([-rx, 0, 0])


def ray(body, a, b, idx):
    return np.asarray([hit.position[idx] for hit in body.ray_cast(a, b)])


def vertical(body, x, y, bottom=5.8, top=43.):
    return ray(body, [x, y, bottom], [x, y, top], 2)


def pocket_sections(body, precision):
    """Read bearing faces, bore diameter, blind bottom and uninterrupted floor on actual polygons."""
    rows = []
    for x, y in AXES:
        bottom, pocket_end = vertical(body, x, y, top=13.0)
        q.near([bottom, pocket_end], [6., 8.4])
        land = [vertical(body, x+dx, y+dy, top=13.0)[-1] for dx, dy in
                [(2.65, 0), (-2.65, 0), (0, 2.65), (0, -2.65)]]
        q.near(land, 12.5)
        outer, pilot = [], []
        for z, direction in product((9.0, 10.2, 12.2), (0, 1)):
            a = np.array([x, y, z]); b = a.copy()
            a[direction] -= 5.; b[direction] += 5.
            edges = ray(body, a, b, direction)
            assert len(edges) == 4, (x, y, z, edges)
            q.near((edges+edges[::-1])/2, (x, y)[direction], .05)
            outer.append(edges[3]-edges[0]); pilot.append(edges[2]-edges[1])
        q.near(outer, 7., .08); q.near(pilot, 3.2, precision)
        floor = q.box([x-1.75, y-1.75, 6.0], [x+1.75, y+1.75, 8.4])
        missing = max(0., (floor-body).volume())
        assert missing < .001, (x, y, missing)
        rows.append(dict(axis_xy_mm=[x,y], bearing_z_mm=rounded(np.mean(land)),
                         pocket_bottom_z_mm=rounded(pocket_end), pocket_depth_mm=rounded(np.mean(land)-pocket_end),
                         plastic_under_mm=rounded(pocket_end-bottom), section_bore_range_mm=rounded([min(pilot),max(pilot)]),
                         section_boss_range_mm=rounded([min(outer),max(outer)]), missing_floor_under_insert_footprint_mm3=rounded(missing)))
    return rows


def mac_board(file, old):
    scene = tm.load_scene(file, process=False); before = tm.load_scene(old, process=False)
    names = set(scene.graph.nodes_geometry)
    assert names == set(before.graph.nodes_geometry) and not any('__loom__' in n for n in names)
    parts = {}
    for n in sorted(names):
        after = q.triangles(scene, n); original = q.triangles(before, n)
        # Inspect the vertices themselves, including their registration, instead of relying on a bounding box.
        q.near(after, original+[0,0,-DROP], .002)
        if '__SOURCE_20_' in n or n.endswith('owner-23-crest-field') or '__D26_' in n:
            parts[n] = after
    return q.shape(np.concatenate(list(parts.values()))), parts


def board_checks(board, base, board_parts, lid):
    bearing = []
    for i,(x,y) in enumerate([*AXES, (-55.,28.85), (22.,28.85)]):
        px, py = (x+2.65, y) if i<2 else (x+.60,y+2.82)
        floor = vertical(base,x,y+4.10)[1]
        land = vertical(base,px,py,top=15.2)[-1]
        ring = vertical(board,px,py,top=24.)
        q.near([floor,land,ring[0],ring[1]], [8.4,12.50,12.50,15.90] if i<2 else [8.4,14.60,14.90,15.90])
        bearing.append(dict(role='M2.5 bearing' if i<2 else 'unthreaded anti-tip',axis_xy_mm=[x,y],
                            probe_xy_mm=rounded([px,py]),bearing_z_mm=rounded(land),height_above_floor_mm=rounded(land-floor),
                            board_under_and_upper_z_mm=rounded(ring[:2]),gap_mm=rounded(ring[0]-land)))
    low = q.bounds(board)[0,2]
    pad = board.trim_by_plane([0,0,-1],-(low+.002))
    x,y = q.bounds(pad).mean(axis=0)[:2]
    q.near(vertical(board,x,y)[0], low)
    floor = vertical(base,x,y,top=low-.003)[-1]; q.near([low,floor],[11.50,8.40])
    crest = next(t.reshape(-1,3) for n,t in board_parts.items() if n.endswith('owner-23-crest-field'))
    top = crest[:,2].max()
    xs = np.unique(crest[np.isclose(crest[:,2],top,atol=.00001,rtol=0),0].round(5))
    assert len(xs) == 46
    roof = [ray(lid,[x,4.6,top],[x,4.6,43],2) for x in xs.reshape(23,2).mean(axis=1)]
    q.near(roof, np.tile([37.5,39.9], (23,1))); q.near(top,35.4)
    return (dict(stations=bearing, lowest_component_xyz_mm=rounded([x,y,low]),
                 actual_floor_z_under_lowest_component_mm=rounded(floor),lowest_component_to_floor_mm=rounded(low-floor),
                 modeled_mounting_ring_stack_mm=rounded(bearing[0]['board_under_and_upper_z_mm'][1]-bearing[0]['bearing_z_mm']),
                 guide='Short M2.5 insert: catalog OD 3.5, length 2.5. Trial pilot 3.2; assumed recess 0.25 leaves 1.35 below the brass, not the screw. A 7.50 mm under-head stack has zero nominal bottom clearance. Test the stock screw and actual stack on the sample.'),
            rounded([min(z[0]-top for z in roof),max(z[0]-top for z in roof)]))


def check_panel(panel, base, lid, board, orig):
    ports = q.read(CAD/'prototype-d27/ports-fit.json')['ports']
    assert len(ports) == 8 and 'PD' in ports
    # The outer face section captures complete mouths, including the projecting Ethernet latch.
    loops = [p*[1,-1] for p in panel.rotate([90,0,0]).slice(57.325).to_polygons()]
    assert len(loops) == 9
    rows = {}
    for n,p in ports.items():
        dz = 0 if n=='PD' else -DROP
        outline = np.asarray(p['aperture_outline_xz_mm'])+[0,dz]
        expected = np.vstack([outline.min(axis=0),outline.max(axis=0)])
        options = [np.vstack([a.min(axis=0), a.max(axis=0)]) for a in loops]
        observed = min(options,key=lambda o:np.max(np.abs(o-expected)))
        q.near(observed,expected,.014)
        x,z = p['masked_bezel_probe_xz_mm']; z+=dz
        skin = ray(panel,[x,59,z],[x,53,z],1)
        q.near(skin,[57.36,57.36-p['mask_skin_thickness_mm']],.007)
        x,z = p['exposed_entrance_probe_xz_mm']; z+=dz
        assert not panel.ray_cast([x,59,z],[x,53,z]), n
        # Compare material, not just centres or extents: clip each socket's
        # visible face AND the deep pocket behind it from the old and new STLs.
        # Ignore distant sill/roof/rail edits outside the socket's local envelope.
        (x0,z0),(x1,z1)=expected
        zone=q.box([x0-.4,54.76,z0-.55],[x1+.4,57.37,z1+.55])
        now=panel^zone; old=orig.translate([0,0,dz])^zone
        error=max(0.,(now-old).volume())+max(0.,(old-now).volume())
        assert now.volume()>3. and error<.025,(n,now.volume(),error)
        rows[n] = dict(datum_shift_z_mm=dz,axis_xz_mm=rounded(np.asarray(p['axis_xz_mm'])+[0,dz]),
                       face_bounds_xz_mm=rounded(observed),measured_mask_skin_mm=rounded(skin[0]-skin[1]),
                       deep_socket_window_symmetric_difference_mm3=round(error,6))
    x = rows['RJ']['axis_xz_mm'][0]
    sill = vertical(base,x,57.10)[-1]
    rear_face = vertical(panel,x,57.10)
    field = vertical(panel,x,54.77)
    q.near([sill,*rear_face[:2],field[0],field[1]], [8.70,8.70,15.25,12.36,14.35],.012)
    # Same explicitly hypothetical finger gauge as prototype-d26/check_ports.py:
    # 3.40 was its lowest Z in the old board frame, independent of foot height.
    hand_z=3.40+rows['RJ']['datum_shift_z_mm']; bottom=vertical(base,x,57.10)[0]
    control = q.overlap(board,orig); q.near(control,98.815,.02)
    q.clear(board,panel,'lowered Mac / corrected rear panel')
    guides = {}
    for x in (-54.,69.5):
        ys = lambda host,z: ray(host,[x,53.,z],[x,58.5,z],1)
        for z in (9.1,10.2,11.15):
            cam = 55.32+.36-.2*(z-8.70)
            for host in (base,panel): assert min(abs(y-cam) for y in ys(host,z)) < .005
        values = []
        for z in (33.95,34.70):
            a = min(ys(lid,z),key=lambda y:abs(y-55.49)); b = min(ys(panel,z),key=lambda y:abs(y-55.57))
            q.near([a,b],[55.49,55.57],.01); values.append(b-a)
        guides[str(x)] = rounded(values)
    return (dict(ports=rows,rear_sill_z_mm=rounded(sill),ethernet_latch_to_sill_mm=rounded(rear_face[1]-sill),
                 rib_below_ethernet_pocket_mm=rounded(field[1]-field[0]),old_panel_vs_lowered_mac_positive_control_mm3=rounded(control),
                 assumed_latch_finger_min_z_mm=rounded(hand_z),loaded_feet_for_zero_nominal_desk_gap_mm=rounded(bottom-hand_z)),
            guides)


def power_post(base, power, screw, underside):
    x,y = q.bounds(screw).mean(axis=0)[:2]
    q.near([x,y],[-85.45,27.])
    post = base^q.box([-89.60,y-3,8.405],[x+4,y+3,underside+.02])
    vertices = np.asarray(post.to_mesh64().vert_properties)[:,:3]
    def edge_z(dx,target):
        heights = vertices[(abs(vertices[:,0]-(x+dx))<.006)&(abs(vertices[:,2]-target)<.11),2]
        assert len(heights), (dx,target)
        q.near(heights,target,.008); return np.mean(heights)
    ramp,full = edge_z(1.90,30.95),edge_z(2.60,31.65)
    def edge_x(z): return ray(post,[x+4,y,z],[x+.1,y,z],0)[0]
    shoulder = [edge_x(z) for z in (ramp-.1,(ramp+full)/2,full+.1)]
    q.near(shoulder,[-83.55,-83.2,-82.85],.007)
    tip = q.bounds(screw)[0,2]; pocket = vertical(post,x,y,8.6,underside+.1)
    q.near([tip,*pocket],[31.895,29.70])
    e0,e1 = tip+.003,underside-.003
    sec = post.slice((e1+e0)/2)
    prism = sec.extrude(e1-e0).translate([0,0,e0])
    current = post^q.box([x-8,y-8,e0],[x+8,y+8,e1])
    assert (prism-current).volume()+(current-prism).volume()<.003
    bore,exterior = sorted(sec.to_polygons(),key=lambda p:np.ptp(p[:,0]))
    radius = np.linalg.norm(bore-[x,y],axis=1)
    q.near(radius.max(),1.30,.003)
    assert radius.min()>1.25 and (abs(radius-1.30)<.003).sum()>=12
    ligament = q.closed_loop_gap(np.asarray([[x,y]]),exterior)-radius.max()
    q.near(ligament,1.20,.005)
    phases=[]
    for a,b in pairwise(POWER_MOVES):
        gaps={n:rounded(q.whole_moving_gap(post,m,a,b)) for n,m in power.items()}
        phases.append(dict(start_xyz_mm=a,end_xyz_mm=b,minimum_to_each_part_mm=gaps))
    distance,stage,name=min((g,i,n) for i,p in enumerate(phases) for n,g in p['minimum_to_each_part_mm'].items())
    assert name=='D2_CMTPD_POPULATION_GAUGE' and stage==0
    q.near(distance,.55,.007)
    seated=post.min_gap(power[name],12.)
    q.near(seated,1.0607,.007)
    # Find a measured pair of points on the real surfaces at a pose of minimum approach.
    pa,pb=np.asarray(POWER_MOVES[stage]),np.asarray(POWER_MOVES[stage+1])
    poses=[pa+(pb-pa)*t for t in np.linspace(0,1,101)]
    poses=[p for p in poses if abs(post.min_gap(power[name].translate(p),12.)-distance)<.0001]
    assert poses
    pose=poses[len(poses)//2]; mobile=power[name].translate(pose)
    spans=[]
    for z in np.arange(full+.1,underside,.1):
        a,b=[x+13,y,z],[x-6,y,z]
        h=post.ray_cast(a,b); k=mobile.ray_cast(b,a)
        if h and k and abs(k[0].position[0]-h[0].position[0]-distance)<.001:
            spans.append((h[0].position,k[0].position))
    assert spans
    p1,p2=spans[len(spans)//2]
    return dict(seated_PD_to_post_mm=rounded(seated),min_post_to_loaded_carrier_mm=distance,
                phase_minimum_clearances_mm=phases,per_part_distance_report_cap_mm=12.,
                witness=dict(part=name,offset_xyz_mm=rounded(pose),post_xyz_mm=rounded(p1),moving_xyz_mm=rounded(p2)),
                relief=dict(horizontal_depth_mm=rounded(shoulder[2]-shoulder[0]),ramp_starts_z_mm=rounded(ramp),
                            full_section_from_z_mm=rounded(full),modeled_screw_tip_z_mm=rounded(tip),
                            tip_above_full_section_mm=rounded(tip-full),engaged_post_height_mm=rounded(underside-tip),
                            pocket_bottom_z_mm=rounded(pocket[0]),tip_to_pocket_bottom_mm=rounded(tip-pocket[0]),
                            display_pilot_xy_mm=rounded(np.ptp(bore,axis=0)),pilot_vertex_circle_diameter_mm=rounded(2*radius.max()),
                            min_pilot_to_outer_material_edge_mm=rounded(ligament),pilot_to_PD_side_face_mm=rounded(shoulder[2]-x-radius.max()),
                            display_facets_min_pilot_ligament_mm=rounded(q.closed_loop_gap(bore,exterior))),
                scope='Nominal geometry and rigid insertion; real screw length, insert fit, print variation and hand tilt untested.')


def run(out):
    c=q.read(out/'cad-validation.json'); old=q.read(old_file('downloads/d2.9/cad-validation.json'))
    oldfit=q.read(old_file('downloads/d2.9/fit-validation.json')); oldstl=q.read(old_file('downloads/d2.9/stl-checks.json'))
    assert c['revision']=='D2.10' and c['physical_status']=='NOT TESTED' and c['groups']==old['groups']
    for path,digest in c['files_sha256'].items(): assert q.sha(out/path)==digest,path
    groups=c['groups']; items={}
    for k,names in groups.items():
        p=out/'geometry'/(k+'.glb')
        assert q.sha(p)==c['geometry_sha256'][p.name]
        items.update(q.objects(p,names))
    assert len(items)==16 and items.keys()==c['bodies'].keys()
    for n,m in items.items():
        ledger=c['bodies'][n]; assert ledger['closed']
        q.near(q.bounds(m),[ledger['bbox'][k] for k in ('min','max')],.015)
        assert abs(m.volume()/ledger['volume_mm3']-1)<.015,n
    power={n:items[n] for k in q.POWER for n in groups[k]}
    identical_power={k:c['geometry_sha256'][k+'.glb'] for k in q.POWER}
    for k,digest in identical_power.items():
        assert digest==old['geometry_sha256'][k+'.glb'],('fixed power geometry changed',k)
    for n,m in power.items():
        v=old['bodies'][n]
        q.near(q.bounds(m),[v['bbox'][k] for k in ('min','max')],.015)
        q.near(c['bodies'][n]['volume_mm3'],v['volume_mm3'],.03)
    part=lambda k: items[groups[k][0]]
    base,lid,panel,carrier=map(part,('base','lid','panel','saddle'))
    stl=q.read(out/'print/stl-checks.json')
    assert stl['cad_report_sha256']==q.sha(out/'cad-validation.json')
    printsolids={n:printed(out/'print'/n,r) for n,r in stl['parts'].items()}
    for n,m in printsolids.items():
        q.near(q.bounds(m),q.bounds(items[stl['parts'][n]['body']]),.018)
    orig_panel=printed(old_file('downloads/d2.9/'+PANEL),oldstl['parts'][PANEL])
    old_mac=old_file('reference/d2.9/mac-board-reference.glb')
    mac=out/'board-study/mac-board-reference.glb'
    assert q.sha(mac)==c['owner_board_sha256'] and q.sha(old_mac)==c['upstream_d29_board_sha256']
    board,board_parts=mac_board(mac,old_mac)
    assembly={**items,'registered_mac':board}; planes=np.vstack([q.bounds(m) for m in assembly.values()])
    low,high=planes.min(axis=0),planes.max(axis=0)
    q.near(low,[-89.5,-51.5,6.0]); q.near(high,[77.50,58.41,39.90])
    inside_x,inside_y=-87.10,-49.10
    for y,z in product((-20,0,19,36),(18,24)):
        q.near(ray(base,[-90.5,y,z],[inside_x+.3,y,z],0),[-89.5,inside_x])
    for x,z in product(np.linspace(-25.1,-3.4,7),np.linspace(15.92,21.28,5)):
        q.near(ray(base,[x,-52.5,z],[x,inside_y+.5,z],1),[-51.5,inside_y])
    wall_gaps={n:rounded(q.bounds(m)[0,0]-inside_x) for n,m in power.items()}
    for n,v in wall_gaps.items(): q.near(v,oldfit['power_side_plane_clearance_mm'][n],.01)
    insulator=board_parts['d2__logic__macinsulator__SOURCE_20_logic_macinsulator_d2'].reshape(-1,3)
    socket_y=insulator[:,1].min()
    lips=np.unique(insulator[np.isclose(insulator[:,1],socket_y,rtol=0,atol=.0001)].round(3),axis=0)
    assert len(lips)==8; q.near(socket_y,-43.15,.025)
    at_front=dict(seated=rounded(socket_y-inside_y),insertion=rounded(socket_y-2.10-inside_y))
    pockets={'native_display':pocket_sections(base,.09),'print_03':pocket_sections(printsolids[BASE],.011)}
    supports,fins=board_checks(board,printsolids[BASE],board_parts,printsolids[LID])
    rear,guides=check_panel(printsolids[PANEL],printsolids[BASE],printsolids[LID],board,orig_panel)
    # Check the native display independently; it may tessellate a curved pilot or aperture more coarsely.
    board_checks(board,base,board_parts,lid); check_panel(panel,base,lid,board,orig_panel)
    pairs=[(n,k,q.overlap(u,v)) for (n,u),(k,v) in combinations(assembly.items(),2)]
    assert len(pairs)==136 and max(p[2] for p in pairs)<.00045,sorted(pairs,key=lambda p:-p[2])[:4]
    print('Verified registered Mac, four supports, all eight rear openings and 136 seated pairs.',flush=True)
    refs=CAD/'viewer/d28/atlas-evidence/references.glb'
    assert q.sha(refs)==oldfit['upstream_antenna_reference_sha256']
    ascene=tm.load_scene(refs,process=False)
    antennas={n:q.shape(q.triangles(ascene,n)) for n in ascene.graph.nodes_geometry if '__rf__antenna__SOURCE_' in n}
    assert len(antennas)==3
    for n,m in antennas.items():
        if n.endswith('SOURCE_13'): m=m.translate([0,0,-DROP])
        for k,v in items.items(): q.clear(m,v,(n,k))
    # The loose U on the floor follows the optional tab: compare the complete
    # above-floor guide, not merely the extent of its tallest edge.
    guide_zone=q.box([55.9,48.4,8.41],[61.4,53.4,14.6])
    old_base=printed(old_file('downloads/d2.9/'+BASE),oldstl['parts'][BASE])
    guide=printsolids[BASE]^guide_zone; prior_guide=old_base.translate([0,0,-DROP])^guide_zone
    guide_error=max(0.,(guide-prior_guide).volume())+max(0.,(prior_guide-guide).volume())
    assert guide.volume()>60 and guide_error<.003
    ant11=next(m for n,m in antennas.items() if n.endswith('SOURCE_11'))
    rf_front=q.bounds(ant11)[0,1]-inside_y; q.near(rf_front,.601,.01)
    screws=set(groups['lid_screws']); fixed={k:v for k,v in assembly.items() if k not in screws|set(groups['lid'])}
    motions={
        'Mac installation with rear panel seated':q.path_checks('Mac',q.TRAVEL,{'Mac':board},{'base':base,'panel':panel}),
        'panel vertical removal with lid, board and carrier removed':q.lift_panel(panel,base),
        'loaded carrier with both boards and USB socket':q.path_checks('carrier',POWER_MOVES,power,{k:v for k,v in fixed.items() if k not in power}),
        'lid removal with all internals installed':q.path_checks('lid',[[0,0,0],[0,0,49]],{'lid':lid},fixed)}
    retain={}
    for n,delta,host in [('up',[0,0,.30],lid),('down',[0,0,-.10],base),('to-wall',[0,-.10,0],base),
                         ('to-cables',[0,.10,0],base),('left',[-.19,0,0],base),('right',[.19,0,0],base)]:
        v=q.overlap(panel.translate(delta),host); assert v>.001,(n,v); retain[n]=rounded(v)
    keep={}
    for n in groups['boards']:
        assert q.overlap(items[n].translate([0,0,-.12]),carrier)>.4 and q.overlap(items[n].translate([0,0,.68]),lid)>.15,n
    for n,obj,delta,host,limit in [('carrier before FR4',carrier,[0,0,.36],lid,.20),('metal upper',part('socket'),[0,0,.47],lid,.001),
                                   ('metal lower',part('socket'),[0,0,-.36],carrier,.001),('metal thrust',part('socket'),[0,-.30,0],carrier,.10)]:
        v=q.overlap(obj.translate(delta),host); assert v>limit,(n,v); keep[n]=rounded(v)
    for k in ('boards','population'):
        for n in groups[k]: q.clear(items[n].translate([0,0,.32]),lid,('keeper clearance',n))
    lid_fasteners={}
    for n in sorted(screws):
        bolt=items[n]; bb=q.bounds(bolt); ctr=bb.mean(axis=0)[:2]
        q.near(bb[1,2],high[2]-.005,.008)
        v=q.overlap(lid.translate([0,0,.30]),bolt); assert v>1.,(n,v)
        driver=md.Manifold.cylinder(18.,2.,2.,48).translate([*ctr,high[2]+.02])
        for k,m in fixed.items(): q.clear(driver,m,(n,k,'driver'))
        lid_fasteners[n]=dict(axis_xy_mm=rounded(ctr),lid_lift_blocked_mm3=rounded(v))
    pd=power_post(base,power,items['D2_LID_FIXING_3'],37.5)
    print('Verified four continuous motions, retaining faces and post-to-carrier clearance.',flush=True)
    paths={}
    for n,row in oldfit['air_corridors'].items():
        points=row['path_xyz_mm']; count=0
        for a,b in pairwise(points):
            assert np.count_nonzero(np.asarray(a)!=b)==1
            probe=q.box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for k,body in assembly.items(): q.clear(probe,body,(n,k,a,b)); count+=1
        paths[n]=dict(path_xyz_mm=points,checks=count)
    assert len(paths)==21
    vent=[q.sections(body,z,(-55,22),(-51.6,39)) for body,z in [(base,7.35),(lid,38.90)]]
    assert [len(v) for v in vent]==[10,20]
    q.near([sum(v) for v in vent],oldfit['main_vent_open_areas_mm2'],.5)
    power_floor=power_free=power_roof=0.
    obstruction=carrier.slice(8.415)
    for host,z in ((base,7.20),(lid,38.90)):
        for loop in host.slice(z).to_polygons():
            lo,hi=loop.min(axis=0),loop.max(axis=0)
            if lo[0]<=inside_x-.01 or hi[0]>=-70. or lo[1]<-20. or hi[1]>=35.: continue
            if np.sum(loop[:,0]*np.roll(loop[:,1],-1)-loop[:,1]*np.roll(loop[:,0],-1))>=0: continue
            hole=md.CrossSection([loop],md.FillRule.EvenOdd)
            if host is base: power_floor+=hole.area(); power_free+=(hole-obstruction).area()
            else: power_roof+=hole.area()
    assert power_floor>100 and power_roof>100 and power_free/power_floor>.66
    return dict(revision='D2.10',status='passed',physical_status='NOT TESTED',units='mm',
        basis='Registered +Y to external ports; +Z up; bare shell bottom Z6. No feet, desk or soldered leads installed.',
        bare_shell_size_xyz_mm=rounded(high-low),outer_min_xyz_mm=rounded(low),outer_max_xyz_mm=rounded(high),
        inner_power_side_x_mm=inside_x,inner_front_y_mm=inside_y,roof_underside_z_mm=37.50,roof_thickness_mm=2.40,
        registered_board_drop_mm=DROP,fin_to_roof_mm=fins,fin_crests=23,board_supports=supports,
        front_socket_clearance_mm=at_front,power_side_plane_clearance_mm=wall_gaps,antenna_11_front_plane_gap_mm=rounded(rf_front),
        identical_d29_fixed_power_groups_sha256=identical_power,
        native_bodies=len(items),component_pair_overlap_tests=len(pairs),max_seated_overlap_mm3=max(p[2] for p in pairs),
        historical_antenna_static_checks=len(antennas)*len(items),continuous_motion=motions,
        antenna_13_guide=dict(datum_shift_z_mm=-DROP,shifted_guide_window_symmetric_difference_mm3=round(guide_error,6)),
        rear_ports=rear,port_entrance_and_mask_witnesses=list(rear['ports']),panel_stop_challenge_mm3=retain,
        upper_guide_clearance_at_two_heights_mm=guides,power_carrier_stop_challenges_mm3=keep,lid_fasteners=lid_fasteners,
        power_side_installation=pd,heat_set_post_sections=pockets,main_vent_open_areas_mm2=rounded([sum(v) for v in vent]),
        power_vent_areas_mm2=dict(floor=rounded(power_floor),unblocked_at_carrier_underside=rounded(power_free),
                                  free_fraction=rounded(power_free/power_floor),roof=rounded(power_roof)),
        air_corridors=paths,candidate_cad_report_sha256=q.sha(out/'cad-validation.json'),
        measured_print_base_sha256=q.sha(out/'print'/BASE),measured_print_panel_sha256=q.sha(out/'print'/PANEL),
        measured_print_lid_sha256=q.sha(out/'print'/LID),upstream_board_sha256=q.sha(mac),upstream_d29_board_sha256=q.sha(old_mac),
        upstream_antenna_reference_sha256=q.sha(refs),baseline_fit_report_sha256=q.sha(old_file('downloads/d2.9/fit-validation.json')),
        scope='Digital nominal geometry and continuous rigid paths. Optional historical antenna references checked against native CAD only; tab/coax/soldered leads require a cold fit. No physical measurements, actual screws/inserts, hand/desk access, print, power, strength, RF or thermal tests.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('candidate',type=Path)
    out=ap.parse_args().candidate.resolve()
    if not out.is_relative_to(ROOT/'build') or out==ROOT/'build' or (out/'fit-validation.json').exists():
        ap.error('Use a new, built candidate under build/; an existing receipt will not be replaced.')
    q.write(out/'fit-validation.json',run(out))
    print('D2.10 fit checks passed; physical status NOT TESTED.')
