"""Verify the D2.9 trial from exported solids and printable STL. No rendering.

Run: uv run --locked python cad/solidcraft-m1/prototype-d29/check_trial.py build/NEW-CANDIDATE
The reports refer to the fixed D2.8 board frame (+Y to the ports, mm). Feet are unspecified.
"""
import argparse
from itertools import combinations, product
from pathlib import Path
import sys

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
D28 = HERE.parent / 'prototype-d28'
ROOT = HERE.parents[2]
sys.path.insert(0, str(D28))
from verify_d28 import bounds, box, clear, module, near, overlap, read, sections, sha, shape, triangles, write

if not __debug__:
    raise RuntimeError('Geometry checks require Python without -O')

POWER = ('saddle', 'boards', 'population', 'socket', 'socket_insert')
TRAVEL = [[0, -2.10, 38], [0, -2.10, .27], [0, 0, .27], [0, 0, 0]]
def xy(p): return [round(float(x), 4) for x in p]

def objects(scene_path, names):
    scene = tm.load_scene(scene_path, process=False)
    assert set(scene.graph.nodes_geometry) == set(names), scene_path
    return {n: shape(triangles(scene,n)) for n in names}

def path_checks(label, steps, moving, fixed):
    axial = module('axial', HERE.parent/'prototype-d23/check_board_insertion.py').axial_cover
    count, slabs, peak = 0, 0, 0.
    for a,b in zip(steps,steps[1:]):
        for (i,u),(j,v) in product(moving.items(),fixed.items()):
            try: proof = axial(u,v,a,b)
            except AssertionError as e: raise AssertionError((label,i,j,a,b,*e.args)) from e
            count += 1; slabs += proof['slabs']; peak = max(peak, proof['overlap_bound_mm3'])
    return dict(steps_xyz_mm=steps, rigid_pairs_and_moves=count, slabs=slabs, max_overlap_bound_mm3=peak)

def lift_panel(panel,base):
    # A sloping cam in exact seated contact makes a rectangular slab cover
    # graze the mating ramp. Sweep each leading triangle as its actual prism
    # instead. The moving solid plus these prisms covers its whole translation.
    rise=np.array([0.,0.,45.])
    mesh=panel.to_mesh64();tri=np.asarray(mesh.vert_properties)[np.asarray(mesh.tri_verts),:3]
    leading=tri[np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]>1.e-10]
    clipped=0.; hits=0
    for t in leading:
        prism=md.Manifold.hull_points(np.vstack([t,t+rise]))
        v=overlap(prism,base);clipped+=v
        if v>1.e-10:hits+=1
    # The sum double-counts any overlap covered by more than one prism.
    assert clipped<.00045,('panel lift',clipped,hits)
    return dict(steps_xyz_mm=[[0,0,0],rise.tolist()],leading_face_prisms=len(leading),
                max_overlap_bound_mm3=clipped)

def whole_moving_gap(post, solid, a, b, cap=12.):
    """Minimum clearance throughout a translation, not just at its endpoints.

    In the carrier frame the (smaller) stationary pillar moves in reverse.
    Its initial solid and a triangular prism for each leading face cover the
    entire swept solid; interiors of the prisms may overlap without changing
    the minimum distance to the test part.
    """
    a,b=np.asarray(a,float),np.asarray(b,float)
    start=post.translate(-a); travel=a-b
    m=start.to_mesh64();tri=np.asarray(m.vert_properties)[np.asarray(m.tri_verts),:3]
    faces=tri[np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])@travel>1.e-10]
    best=start.min_gap(solid,cap); s0,s1=bounds(solid)
    for f in faces:
        pts=np.vstack([f,f+travel]); p0,p1=pts.min(axis=0),pts.max(axis=0)
        if np.linalg.norm(np.maximum(np.maximum(p0-s1,s0-p1),0))>=best: continue
        best=min(best,md.Manifold.hull_points(pts).min_gap(solid,cap))
    return best

def closed_loop_gap(a,b):
    def one_way(points,poly):
        edges=np.roll(poly,-1,axis=0)-poly
        offsets=points[:,None,:]-poly
        t=np.clip((offsets*edges).sum(axis=2)/np.maximum((edges*edges).sum(axis=1),1.e-16),0,1)
        return np.linalg.norm(offsets-t[:,:,None]*edges,axis=2).min()
    return min(one_way(a,b),one_way(b,a))

def relief_details(post,power,screw,ctr,roof):
    x,y=ctr
    pd_name='D2_CMTPD_POPULATION_GAUGE'; pd=power[pd_name]
    def inner_face(z):
        return post.ray_cast([x+4,y,z],[x+.1,y,z])[0].position[0]
    # Independently find both ends of the 45-degree relief on the actual mesh.
    points=np.asarray(post.to_mesh64().vert_properties)[:,:3]
    def edge_z(xpos, low, high):
        z=points[(np.abs(points[:,0]-xpos)<.006)&(points[:,2]>low)&(points[:,2]<high),2]
        assert len(z);return float(z.mean())
    relief_bottom=edge_z(x+1.90,31.4,31.8); full=edge_z(x+2.60,32.1,32.5)
    near([relief_bottom,full],[31.60,32.30])
    lower=inner_face(30.); upper=inner_face(34.); mid=inner_face((relief_bottom+full)/2)
    near([lower,upper,mid],[-83.55,-82.85,-83.20],.005)
    tip=bounds(screw)[0,2]; e0=tip+.003; e1=roof-2.4-.003; midz=(e0+e1)/2
    assert tip>full+1.0
    # The full engaged range has the same cross-section, not just one sampled height.
    cut=post^box([x-8,y-8,e0],[x+8,y+8,e1])
    sec=post.slice(midz)
    prism=sec.extrude(e1-e0).translate([0,0,e0])
    assert (cut-prism).volume()+(prism-cut).volume()<.003
    bore,exterior=sorted(sec.to_polygons(),key=lambda p:np.ptp(p[:,0]))
    near(np.ptp(bore,axis=0),[2.6,2.6],.06)
    ligament=closed_loop_gap(bore,exterior)
    inner_lig=upper-bore[:,0].max()
    near([ligament,inner_lig],[1.20,1.30],.045)
    # The standard STEP display polygons are inscribed. Use the circumscribed
    # bore radius for the circular pilot's conservative native-design ligament.
    radius=np.linalg.norm(bore-np.array(ctr),axis=1)
    near(radius.max(),1.30,.003)
    assert np.count_nonzero(np.abs(radius-1.3)<.003)>=12 and radius.min()>1.25
    axis_to_edge=closed_loop_gap(np.array([ctr]),exterior)
    nominal_lig=axis_to_edge-radius.max()
    near([nominal_lig,upper-x-radius.max()],[1.20,1.30],.005)
    seq=[[0,-2.1,49],*TRAVEL[1:]]
    phases=[]
    for a,b in zip(seq,seq[1:]):
        by_part={n:whole_moving_gap(post,s,a,b) for n,s in power.items()}
        phases.append(dict(start_xyz_mm=a,end_xyz_mm=b,
                           minimum_to_each_part_mm={n:round(g,4) for n,g in by_part.items()}))
    all_gaps=[(g,i,n) for i,p in enumerate(phases) for n,g in p['minimum_to_each_part_mm'].items()]
    distance,stage,name=min(all_gaps)
    assert name==pd_name and stage==0 and distance>.50,(distance,stage,name)
    pa,pb=np.asarray(seq[stage]),np.asarray(seq[stage+1]); moving=power[name]
    # Independently exhibit an actual pose and a line joining the nearest surfaces.
    poses=[]
    for t in np.linspace(0,1,101):
        offset=pa+(pb-pa)*t
        if abs(post.min_gap(moving.translate(offset),12.)-distance)<.0001: poses.append(offset)
    assert poses
    pose=poses[len(poses)//2]; moving=moving.translate(pose)
    spans=[]
    for z in np.arange(full+.1,roof-2.4,.1):
        src=[x+13,y,z]; dst=[x-6,y,z]
        ph=post.ray_cast(src,dst); mh=moving.ray_cast(dst,src)
        if ph and mh and abs(mh[0].position[0]-ph[0].position[0]-distance)<.001:
            spans.append((ph[0].position,mh[0].position))
    assert spans; f,t=spans[len(spans)//2]
    seated=post.min_gap(pd,12.); near(seated,1.25,.01)
    return dict(seated_PD_to_post_mm=round(seated,4),min_post_to_loaded_carrier_mm=distance,
                phase_minimum_clearances_mm=phases,per_part_distance_report_cap_mm=12.,
                witness=dict(part=name,offset_xyz_mm=xy(pose),post_xyz_mm=xy(f),moving_xyz_mm=xy(t)),
                relief=dict(horizontal_depth_mm=round(upper-lower,4),ramp_starts_z_mm=round(relief_bottom,4),
                            full_section_from_z_mm=round(full,4),modeled_screw_tip_z_mm=round(tip,4),
                            tip_above_full_section_mm=round(tip-full,4), engaged_post_height_mm=round(roof-2.4-tip,4),
                            display_pilot_xy_mm=xy(np.ptp(bore,axis=0)),pilot_vertex_circle_diameter_mm=round(float(2*radius.max()),4),
                            min_pilot_to_outer_material_edge_mm=round(float(nominal_lig),4),
                            pilot_to_PD_side_face_mm=round(float(upper-x-radius.max()),4),
                            display_facets_min_pilot_ligament_mm=round(float(ligament),4)),
                scope='Exact triangle sweeps vs isolated wall pillar for the three nominal carrier moves; intentionally seated contacts elsewhere excluded. No allowance for printed warp, screw length or hand tilt.')

def inspect_pockets(solid, *, precision):
    result = []
    for x in (-52.,47.95):
        y = -34.35
        floor = [h.position[2] for h in solid.ray_cast([x,y,15.],[x,y,5.])]
        near(floor, [8.87,6.])
        rings, diam = [], []
        for z in (9.25,11.25,13.75):
            for axis in (0,1):
                p,n = np.array([x,y,z]), np.array([x,y,z])
                p[axis] -= 5.; n[axis] += 5.
                hits = [h.position[axis] for h in solid.ray_cast(p,n)]
                assert len(hits)==4,(x,y,z,hits)
                rings.append(hits[3]-hits[0]); diam.append(hits[2]-hits[1])
                near([(hits[3]+hits[0])/2.,(hits[2]+hits[1])/2.], [x if axis==0 else y]*2,.05)
        near(rings,7.,.08); near(diam,3.2,precision)
        for dx,dy in ((2.65,0),(-2.65,0),(0,2.65),(0,-2.65)):
            near(solid.ray_cast([x+dx,y+dy,15],[x+dx,y+dy,13])[0].position[2],14)
        result.append(dict(axis_xy_mm=[x,y], bearing_z_mm=14., pocket_depth_mm=5.13,
                           plastic_under_mm=2.87, section_bore_range_mm=xy([min(diam),max(diam)]),
                           section_boss_range_mm=xy([min(rings),max(rings)])))
    return result

def verify(out, dx, dy, dz):
    baseline = read(D28/'cad-validation.json'); c = read(out/'cad-validation.json')
    assert c['revision'].startswith('D2.9') and c['physical_status']=='NOT TESTED'
    groups = c['groups']
    assert set(groups)==set(baseline['groups'])-{'feet','pcb_screws'} and all(groups.values()), groups
    for p,h in c['files_sha256'].items(): assert sha(out/p)==h,p
    items={}
    for k,names in groups.items():
        path=out/'geometry'/(k+'.glb')
        assert sha(path)==c['geometry_sha256'][path.name]
        items.update(objects(path,names))
    assert set(items)==set(c['bodies'])
    for n,m in items.items():
        ledger=c['bodies'][n]
        assert ledger['closed']; near(bounds(m),[ledger['bbox'][k] for k in ('min','max')],.015)
        assert abs(m.volume()/ledger['volume_mm3']-1)<.015,n
    power={n:items[n] for g in POWER for n in groups[g]}
    for n,m in power.items():
        ref=baseline['bodies'][n]
        near(bounds(m), [ref['bbox'][k] for k in ('min','max')],.015)
        near(c['bodies'][n]['volume_mm3'],ref['volume_mm3'],.01)
    part=lambda g: items[groups[g][0]]
    base,lid,panel,sled=map(part,('base','lid','panel','saddle'))
    outside_x=-92.50+dx; inside_x=outside_x+2.40
    outside_y=-53.50+dy; inside_y=outside_y+2.40
    roof=42.-dz; underside=roof-2.40
    raw=np.vstack([bounds(m) for m in items.values()])
    low,high=raw.min(axis=0),raw.max(axis=0)
    near(low,[outside_x,outside_y,6]);near(high,[77.50,58.41,roof])
    plane_x=[]
    for y in (-20,0,19,36):
        for z in (18,24):
            hits=[h.position[0] for h in base.ray_cast([outside_x-1,y,z],[inside_x+.3,y,z])]
            near(hits,[outside_x,inside_x]);plane_x.append(hits[-1])
    gaps={n:round(float(bounds(m)[0,0]-max(plane_x)),3) for n,m in power.items()}
    assert min(gaps.values()) > .59, gaps
    # Wall sections actually present across the complete internal connector width and height.
    for x,z in product(np.linspace(-25.1,-3.4,7),np.linspace(17.42,22.78,5)):
        hits=[h.position[1] for h in base.ray_cast([x,outside_y-2,z],[x,inside_y+.5,z])]
        near(hits,[outside_y,inside_y])
    board_path=out/'board-study/mac-board-reference.glb'
    assert sha(board_path)==sha(D28/'board-study/mac-board-reference.glb')==c['owner_board_sha256']
    scene=tm.load_scene(board_path,process=False)
    assert not any('__loom__' in n for n in scene.graph.nodes_geometry)
    parts={n:triangles(scene,n) for n in scene.graph.nodes_geometry if '__SOURCE_20_' in n or n.endswith('owner-23-crest-field') or '__D26_' in n}
    board=shape(np.concatenate(list(parts.values())))
    crest=next(v for k,v in parts.items() if k.endswith('owner-23-crest-field')).reshape(-1,3)
    top=crest[:,2].max()
    xs=np.unique(crest[np.isclose(crest[:,2],top,rtol=0,atol=.00001),0].round(5))
    assert len(xs)==46
    fin_gaps=[lid.ray_cast([x,4.6,top],[x,4.6,44])[0].position[2]-top for x in xs.reshape(23,2).mean(axis=1)]
    near(fin_gaps,2.7-dz)
    insulator=parts['d2__logic__macinsulator__SOURCE_20_logic_macinsulator_d2'].reshape(-1,3)
    socket_y=insulator[:,1].min()
    lips=np.unique(insulator[np.isclose(insulator[:,1],socket_y,rtol=0,atol=.0001)].round(3),axis=0)
    assert lips.shape==(8,3),'expected two sets of four front socket cheek corners'
    near(socket_y,-43.15,.025)
    front_socket={'seated':round(float(socket_y-inside_y),3),'insertion':round(float(socket_y-2.10-inside_y),3)}
    all_active={**items,'registered_mac':board}
    for (n,u),(k,v) in combinations(all_active.items(),2): clear(u,v,(n,k))
    print('Size, wall planes, registered components and clearance pairs verified.',flush=True)
    refs=HERE.parent/'viewer/d28/atlas-evidence/references.glb'
    r=tm.load_scene(refs,process=False)
    antennas={n:shape(triangles(r,n)) for n in r.graph.nodes_geometry if '__rf__antenna__SOURCE_' in n}
    assert len(antennas)==3
    for (n,m),(k,v) in product(antennas.items(),items.items()): clear(m,v,(n,k))
    antenna=next(m for k,m in antennas.items() if k.endswith('SOURCE_11'))
    rf_front=bounds(antenna)[0,1]-inside_y
    assert rf_front>0
    screws=set(groups['lid_screws']); fixed={k:v for k,v in all_active.items() if k not in screws|set(groups['lid'])}
    sweeps={
       'Mac installation with rear panel seated':path_checks('Mac',TRAVEL,{'Mac':board},{'panel':panel,'base':base}),
       'panel vertical removal with lid, board and carrier removed':lift_panel(panel,base),
       'loaded carrier with both boards and USB socket':path_checks('carrier',[[0,-2.1,49],*TRAVEL[1:]],power,{n:v for n,v in fixed.items() if n not in power}),
       'lid removal with all internals installed':path_checks('lid',[[0,0,0],[0,0,49]],{'lid':lid},fixed)}
    print('Continuous Mac, rear panel, carrier and lid travel verified.',flush=True)
    ports=read(HERE.parent/'prototype-d27/ports-fit.json')['ports']
    for n,p in ports.items():
        x,z=p['masked_bezel_probe_xz_mm']; hits=panel.ray_cast([x,59,z],[x,53,z])
        near([h.position[1] for h in hits],[57.36,57.36-p['mask_skin_thickness_mm']])
        x,z=p['exposed_entrance_probe_xz_mm']; assert not panel.ray_cast([x,59,z],[x,53,z]),n
    stops={}
    for n,delta,host in [('up',[0,0,.30],lid),('down',[0,0,-.10],base),('to-wall',[0,-.1,0],base),
                          ('to-cables',[0,.10,0],base),('left',[-.19,0,0],base),('right',[.19,0,0],base)]:
        penetration=overlap(panel.translate(delta),host); assert penetration>.001,(n,penetration)
        stops[n]=round(penetration,4)
    guide_clearance={}
    for x in (-54.,69.5):
        def guide_ys(body,z): return [h.position[1] for h in body.ray_cast([x,53.,z],[x,58.5,z])]
        for z in (9.1,10.2,11.15):
            cam=55.32+.36-.2*(z-8.70)
            for m in (base,panel):
                assert min(abs(y-cam) for y in guide_ys(m,z))<.004,(x,z,cam)
        upper=[]
        for z in (36.05-dz,36.80-dz):
            a=min(guide_ys(lid,z),key=lambda y:abs(y-55.49))
            b=min(guide_ys(panel,z),key=lambda y:abs(y-55.57))
            near([a,b],[55.49,55.57],.01)
            upper.append(round(b-a,4))
        guide_clearance[str(x)]=upper
    keep={}
    for n in groups['boards']:
        assert overlap(items[n].translate([0,0,-.12]),sled)>.4,n
        assert overlap(items[n].translate([0,0,.68]),lid)>.15,n
    for n,obj,delta,host,limit in [('carrier before FR4',sled,[0,0,.36],lid,.20),('metal upper',part('socket'),[0,0,.47],lid,.001),
                                   ('metal lower',part('socket'),[0,0,-.36],sled,.001),('metal thrust',part('socket'),[0,-.30,0],sled,.10)]:
        v=overlap(obj.translate(delta),host);assert v>limit,(n,v)
        keep[n]=round(v,4)
    for k in ['boards','population']:
        for n in groups[k]: clear(items[n].translate([0,0,.32]),lid,(n,'FR4/solder before stop'))
    screw_checks={}
    for n in sorted(screws):
        m=items[n]; ctr=bounds(m).mean(axis=0)[:2]
        near(bounds(m)[1,2],roof-.005,.008)
        positive=overlap(lid.translate([0,0,.30]),m);assert positive>1.,(n,positive)
        driver=md.Manifold.cylinder(18.,2.,2.,48).translate([*ctr,roof+.02])
        for k,b in fixed.items():clear(driver,b,(n,k,'driver'))
        screw_checks[n]=dict(axis_xy_mm=xy(ctr),lid_lift_blocked_mm3=round(positive,4))
    ctr=screw_checks['D2_LID_FIXING_3']['axis_xy_mm']
    # Isolate this particular side-wall pillar from the load-bearing carrier supports.
    # A plane-to-board gap alone would miss the pillar, which protrudes inward.
    post=base^box([outside_x-.1,ctr[1]-3,8.405],[ctr[0]+4,ctr[1]+3,underside+.02])
    assert post.volume()>10
    nearest={n:round(post.min_gap(m,10.),4) for n,m in power.items()}
    assert min(nearest.values())>.18,('side lid post / loaded power carrier',nearest)
    relief={'power_side_installation':relief_details(post,power,items['D2_LID_FIXING_3'],ctr,roof)} if 'power_post_relief' in c else {}
    check_native=inspect_pockets(base,precision=.09)
    printfile=next((out/'print').glob('03-*.stl')); mesh=tm.load_mesh(printfile,process=True)
    assert mesh.is_volume and mesh.body_count==1
    near(mesh.bounds[0],[0,0,0]);near(mesh.extents,np.ptp(bounds(base),axis=0),.015)
    check_print=inspect_pockets(shape(mesh.triangles).translate(bounds(base)[0]),precision=.011)
    # Compare actual vent sections and the free 1.4 mm corridors. No table/feet are assumed.
    old=read(D28/'fit-validation.json')['floor_and_roof_main_open_area_mm2']
    fl=sections(base,7.35,(-55,22),(outside_y-.1,39)); up=sections(lid,roof-1,(-55,22),(outside_y-.1,39))
    assert [len(fl),len(up)]==[10,20]
    near([sum(fl),sum(up)],old,.5)
    # The old power bay acceptance checked >66% of the floor apertures clear
    # at the bottom of the installed carrier. Measure the new apertures themselves.
    power_floor=0.; power_free=0.; power_roof=0.; mask=sled.slice(8.415)
    for host,z in ((base,7.20),(lid,roof-1.)):
        for loop in host.slice(z).to_polygons():
            lo,hi=loop.min(axis=0),loop.max(axis=0)
            if lo[0]<=inside_x-.01 or hi[0]>=-70. or lo[1]<-20. or hi[1]>=35.: continue
            if .5*np.sum(loop[:,0]*np.roll(loop[:,1],-1)-loop[:,1]*np.roll(loop[:,0],-1))>=0: continue
            hole=md.CrossSection([loop],md.FillRule.EvenOdd)
            if host is base:
                power_floor+=hole.area();power_free+=(hole-mask).area()
            else:power_roof+=hole.area()
    assert power_floor>100 and power_roof>100 and power_free/power_floor>.66,(power_floor,power_free,power_roof)
    corridors={}
    for n,data in read(D28/'service-checks.json')['air_paths'].items():
        points=[]
        for x,y,z in data['centerline_mm']:
            if n=='power' and abs(x+86.75)<.01:x=-84.60
            if n!='power' and y<-40:y+=dy
            points.append([x,y,z])
        pairs=0
        for a,b in zip(points,points[1:]):
            assert np.count_nonzero(np.array(a)!=np.array(b))==1
            probe=box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for k,solid in all_active.items(): clear(probe,solid,(n,k,a,b));pairs+=1
        corridors[n]=dict(path_xyz_mm=points,checks=pairs)
    return dict(revision='D2.9 trial',status='passed',physical_status='NOT TESTED',units='mm',
        basis='Registered D2.8 board frame. +Y is external I/O. Z6 is underside of shell. Feet, desk and replacement leads are not modelled.',
        bare_shell_size_xyz_mm=xy(high-low), outer_min_xyz_mm=xy(low),outer_max_xyz_mm=xy(high),
        inner_power_side_x_mm=inside_x,inner_front_y_mm=inside_y, roof_underside_z_mm=underside,
        fin_to_roof_mm=xy([min(fin_gaps),max(fin_gaps)]),fin_crests=len(fin_gaps),
        front_socket_clearance_mm=front_socket, power_side_plane_clearance_mm=gaps,antenna_11_front_plane_gap_mm=round(float(rf_front),3),
        native_bodies=len(items),component_pair_overlap_tests=len(list(combinations(all_active,2))),historical_antenna_static_checks=len(antennas)*len(items),
        continuous_motion=sweeps,port_entrance_and_mask_witnesses=list(ports),panel_stop_challenge_mm3=stops,
        upper_guide_clearance_at_two_heights_mm=guide_clearance,
        power_carrier_stop_challenges_mm3=keep, lid_fasteners=screw_checks,
        clearance_to_relocated_side_post_mm=nearest,**relief,
        power_vent_areas_mm2={'floor':round(power_floor,2),'unblocked_at_carrier_underside':round(power_free,2),
                              'free_fraction':round(power_free/power_floor,4),'roof':round(power_roof,2)},
        heat_set_post_sections={'native_display':check_native,'print_03':check_print},main_vent_open_areas_mm2=xy([sum(fl),sum(up)]),
        air_corridors=corridors, candidate_cad_report_sha256=sha(out/'cad-validation.json'), measured_print_base_sha256=sha(printfile),
        upstream_board_sha256=sha(board_path),upstream_antenna_reference_sha256=sha(refs),
        scope='Digital nominal dimensions, assuming the board, module and optional antenna references; each motion tested through all intermediate rigid positions. No fasteners or inserts assumed for the Mac posts. Feet, hand clearance at the desk, soldered wiring, printed fits, cooling, strength and RF remain untested.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path)
    ap.add_argument('--side-inset',type=float,default=3.);ap.add_argument('--front-inset',type=float,default=2.)
    ap.add_argument('--roof-drop',type=float,default=.6);args=ap.parse_args();out=args.candidate.resolve()
    if not out.is_relative_to(ROOT/'build') or (out/'fit-validation.json').exists():
        ap.error('Supply a new candidate below build/; do not overwrite an existing check.')
    result=verify(out,args.side_inset,args.front_inset,args.roof_drop);write(out/'fit-validation.json',result)
    print('D2.9 candidate passed geometry, motion, port, mount and air-corridor checks; physical fit NOT TESTED.')
