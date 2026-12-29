"""Verify D2.11 from its printable files and registered assembly solids, +Z up, +Y out, mm.

Run from project root: uv run --locked python cad/solidcraft-m1/prototype-d211/check_fit.py build/NEW
Numerical readback only; physical fit and power remain untested.
"""
import argparse
import importlib.util
from itertools import combinations, pairwise
from pathlib import Path
import sys

import numpy as np
import trimesh as tm

HERE=Path(__file__).resolve().parent
CAD, ROOT=HERE.parent,HERE.parents[2]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec); spec.loader.exec_module(obj); return obj
old=module('fit210',CAD/'prototype-d210/check_fit.py')
q=old.q; md=q.md
BASE,PANEL,LID=old.BASE,old.PANEL,old.LID
SADDLE='01-power-saddle.stl'
printed,rounded,ray,vertical=old.printed,old.rounded,old.ray,old.vertical
PD_DROP=1.06
G=module('cable_gauges',CAD/'prototype-d26/check_gauges.py')


def frozen(name,rev='2.10',kind='downloads'):
    row=q.read(ROOT/'release'/('d'+rev+'-manifest.json'))['files'][f'{kind}/d{rev}/{name}']
    p=ROOT/row['source']
    assert q.sha(p)==row['sha256'] and p.stat().st_size==row['bytes'],p
    return p


def old_print(name,rev='2.10'):
    return printed(frozen(name,rev),q.read(frozen('stl-checks.json',rev))['parts'][name])


def shape_error(a,b):
    return max(0.,(a-b).volume())+max(0.,(b-a).volume())


def face_rows(panel):
    ports=q.read(CAD/'prototype-d27/ports-fit.json')['ports']
    loops=[np.asarray(poly)*[1,-1] for poly in panel.rotate([90,0,0]).slice(57.325).to_polygons()]
    assert len(loops)==9
    outer=max(range(9),key=lambda i:np.ptp(loops[i][:,0])); loops.pop(outer)
    chosen={}
    for n,p in ports.items():
        where=np.asarray(p['axis_xz_mm'])
        idx=min(range(len(loops)),key=lambda i:np.max(np.abs((loops[i].min(axis=0)+loops[i].max(axis=0))/2-where)))
        chosen[n]=loops.pop(idx)
    return chosen


def registered_axes(cad,old_frame_drop):
    # Re-opened CAD bounds of the tongue AND complete metal shell agree on the physical PD connector axis.
    zs=[]
    for n in ('D2_USB_C_SHELL_GAUGE','D24_PD_DIELECTRIC_TONGUE'):
        bb=cad['bodies'][n]['bbox'];zs.append((bb['max'][2]+bb['min'][2])/2)
    q.near(zs[0],zs[1],.002)
    # Ethernet axis uses the project connector reference, not the average of its asymmetric bezel.
    rj=q.read(CAD/'prototype-d27/ports-fit.json')['ports']['RJ']['axis_xz_mm'][1]-old_frame_drop
    return zs[0],rj


def alignment(panel,cad,previous,pastcad,prior,priorcad):
    data={}
    for rev,plate,ledger,board_drop in [('D2.9',prior,priorcad,0.),('D2.10',previous,pastcad,1.5),('D2.11',panel,cad,1.5)]:
        holes=face_rows(plate)
        pd=holes['PD'][:,1]; pd=np.array([pd.min(),pd.max()])
        # ±5 mm lies on the straight lower edges of the 13.2 mm main opening,
        # outside the 7.25 mm lower latch passage. Directly measure both sides.
        sides=[vertical(plate,-64.65+x,57.325)[1:3] for x in (-5.,5.)]
        rj=sides[0];q.near(rj,sides[1])
        row_centers=[]
        for n in ('A1','A2','TB1','TB2'):
            zs=holes[n][:,1];row_centers.append((zs.max()+zs.min())/2)
        q.near(row_centers,np.mean(row_centers),.003)
        pd_axis,rj_axis=registered_axes(ledger,board_drop)
        data[rev]=dict(pd_mouth_z_range_mm=rounded(pd),ethernet_main_z_range_mm=rounded(rj),
                       pd_mouth_center_z_mm=rounded(np.mean(pd)),ethernet_main_center_z_mm=rounded(np.mean(rj)),
                       pd_minus_ethernet_center_mm=rounded(np.mean(pd-rj)),pd_minus_ethernet_edges_mm=rounded(pd-rj),
                       pd_socket_axis_z_mm=rounded(pd_axis),ethernet_socket_axis_z_mm=rounded(rj_axis),
                       mac_usb_tb_row_center_z_mm=rounded(np.mean(row_centers)))
    q.near([x['pd_minus_ethernet_center_mm'] for x in data.values()],[-.44,1.06,0.],.003)
    q.near(data['D2.11']['pd_minus_ethernet_edges_mm'],[.145,-.145],.003)
    q.near([x['pd_socket_axis_z_mm'] for x in data.values()],[22.20,22.20,21.14])
    return dict(target='Visible centers of PD opening and wide Ethernet body opening; separate lower latch excluded.',
                shift_from_d210_mm=-PD_DROP,face_section_y_mm=57.325,revisions=data)


def verify_ports(panel,previous,metal,tongue,board,base,lid,*,relieved_lip=False):
    ref=q.read(CAD/'prototype-d27/ports-fit.json')['ports']; holes=face_rows(panel)
    masks={}; noses={}; boots={}; centers={}; checks={}
    play=np.array([[-.125,-.085,-.002],[.125,.002,.204]])
    for n,p in ref.items():
        df=-PD_DROP if n=='PD' else -1.5
        at=np.asarray(p['axis_xz_mm'])+[0,df]; centers[n]=at
        (x0,z0),(x1,z1)=np.asarray(p['aperture_outline_xz_mm']).min(axis=0)+[0,df],np.asarray(p['aperture_outline_xz_mm']).max(axis=0)+[0,df]
        poly=holes[n];q.near([poly.min(axis=0),poly.max(axis=0)],[[x0,z0],[x1,z1]],.016)
        zone=q.box([x0-.4,54.76,z0-.55],[x1+.4,57.37,z1+.55])
        delta=shape_error(panel^zone,previous.translate([0,0,-PD_DROP if n=='PD' else 0.])^zone)
        assert delta<.025,(n,delta)
        x,z=p['masked_bezel_probe_xz_mm']; z+=df
        skin=ray(panel,[x,59,z],[x,53,z],1)
        q.near(skin,[57.36,57.36-p['mask_skin_thickness_mm']],.007)
        x,z=p['exposed_entrance_probe_xz_mm'];z+=df
        assert not panel.ray_cast([x,59,z],[x,53,z])
        hole=md.CrossSection([poly],md.FillRule.EvenOdd)
        gauge=G.nose(n,at); swept=G.negative_play_convex(gauge,play)
        assert (swept-hole).area()<.0001,(n,'nose vs aperture at panel-motion limits')
        gap=q.closed_loop_gap(swept.to_polygons()[0],poly)
        assert gap>(.10 if n=='PD' else .025),(n,gap)
        y=p['socket_lip_y_mm'];seat=p['plug_shoulder_seat_y_mm'];L=G.SHOULDERS[n][2]
        noses[n]=G.extrusion(gauge,y-.30,seat+L)
        # The unchanged compact roof requires the separate Ø9.1 audio collar
        # gauge. Also measure the wider D2.6 illustration explicitly below.
        boot_section=G.section(9.1,9.1,'round').translate(at) if n=='audio' else G.shoulder(n,at)
        boots[n]=G.extrusion(boot_section,seat+L,seat+L+25.)
        block=q.overlap(G.extrusion(G.shoulder(n,at),seat,57.4),panel)
        assert block>.008,(n,'shoulder must fail without standoff',block)
        masks[n]=dict(datum_shift_z_mm=df,datum_shift_from_d210_z_mm=-PD_DROP if n=='PD' else 0.,
                      axis_xz_mm=rounded(at),face_bounds_xz_mm=rounded([poly.min(axis=0),poly.max(axis=0)]),
                      measured_mask_skin_mm=rounded(skin[0]-skin[1]),deep_socket_window_symmetric_difference_mm3=round(delta,6))
        checks[n]=dict(nose_at_panel_motion_limits_xz_clearance_mm=rounded(gap),compatible_boot_setback_mm=L,
                       boot_at_zero_standoff_positive_overlap_mm3=rounded(block))
    audio=ref['audio'];at=centers['audio'];y=audio['plug_shoulder_seat_y_mm']+G.SHOULDERS['audio'][2]
    wide_audio=G.extrusion(G.shoulder('audio',at),y,y+25.)
    wide=q.overlap(wide_audio,lid);prior_wide=q.overlap(wide_audio,old_print(LID))
    if relieved_lip:
        # A continuous lip outside the circular relief catches the broad boot.
        assert wide>prior_wide
    else:
        q.near(wide,prior_wide,.003)
    assert wide>3.
    checks['audio'].update(checked_boot_diameter_mm=9.1,wide_11p4_boot_lid_overlap_mm3=rounded(wide),
                           d210_wide_11p4_boot_lid_overlap_mm3=rounded(prior_wide))
    props={'Mac':board,'PD metal':metal,'PD tongue':tongue,'panel':panel,'lid':lid,'base':base}
    for n in noses:
        for k,obj in props.items():
            q.clear(noses[n],obj,(n,k,'metal nose'));q.clear(boots[n],obj,(n,k,'boot'))
    for n,k in combinations(noses,2):
        for a in (noses[n],boots[n]):
            for b in (noses[k],boots[k]):q.clear(a,b,(n,k,'simultaneous cables'))
    # The same illustrative relieved Ethernet plug and press finger with PD still plugged in.
    y=ref['RJ']['socket_lip_y_mm']
    latch={n:m.translate([0,0,-1.5]) for n,m in G.rj_spring(-64.65,y).items()}
    latch['outside press tab']=q.box([-71.,y+1.65,10.4],[-58.,78.,13.96])
    latch['outside finger']=q.box([-71.,y+2.35,1.90],[-58.,78.,13.9])
    relieved=boots['RJ']-q.box([-68.,y+.95,13.81],[-61.3,y+9.45,18.53])
    for n,m in latch.items():
        for k,obj in {**props,**{n:v for n,v in boots.items() if n!='RJ'},'relieved RJ boot':relieved}.items():
            q.clear(m,obj,(n,k,'Ethernet release'))
    pd=centers['PD']
    # Physical axis, measured at the connector entry (shell alone; the tongue stops short of the lip).
    metal_z=ray(metal,[pd[0],56.7,12.],[pd[0],56.7,33.],2)
    assert len(metal_z)==4
    q.near((metal_z[0]+metal_z[-1])/2,pd[1],.003)
    q.near((metal_z[1]+metal_z[-2])/2,pd[1],.003)
    q.near(q.bounds(tongue).mean(axis=0)[2],pd[1],.003)
    return dict(ports=masks,connector_gauges=checks,simultaneous_cables=len(noses),
                adjacent_ethernet_pd_boot_gap_mm=rounded(boots['RJ'].min_gap(boots['PD'],12.)),
                actual_pd_shell_lip_z_hits_mm=rounded(metal_z),ethernet_latch_to_sill_mm=6.55,
                loaded_feet_for_zero_nominal_desk_gap_mm=rounded(q.bounds(base)[0,2]-q.bounds(latch['outside finger'])[0,2]),
                scope='Eight nominal noses/illustrative boots, including relieved Ethernet release gauge; real cables and desk access untested.')


def post_and_carrier(base,lid,carrier,power,screw,oldfit,oldlid,oldcarrier):
    x,y=-85.45,27.
    pillar=base^q.box([-89.60,24.,8.405],[x+4.,30.,37.52])
    stages=[]
    for a,b in pairwise(old.POWER_MOVES):
        gs={n:rounded(q.whole_moving_gap(pillar,m,a,b)) for n,m in power.items()}
        stages.append(dict(start_xyz_mm=a,end_xyz_mm=b,minimum_to_each_part_mm=gs))
    gap,idx,name=min((g,i,n) for i,st in enumerate(stages) for n,g in st['minimum_to_each_part_mm'].items())
    assert name=='D2_CMTPD_POPULATION_GAUGE' and idx==0 and gap>=.54,(gap,idx,name)
    seated=pillar.min_gap(power[name],12.);assert seated>1.,seated
    a,b=map(np.asarray,old.POWER_MOVES[:2])
    offsets=[a+(b-a)*t for t in np.linspace(0,1,101)]
    offsets=[o for o in offsets if abs(pillar.min_gap(power[name].translate(o),12.)-gap)<.0001]
    o=offsets[len(offsets)//2]; mobile=power[name].translate(o)
    pairs=[]
    for z in np.arange(31.75,37.5,.1):
        s,t=[x+13,y,z],[x-6,y,z]; a1=pillar.ray_cast(s,t); b1=mobile.ray_cast(t,s)
        if a1 and b1 and abs(b1[0].position[0]-a1[0].position[0]-gap)<.001:
            pairs.append([a1[0].position,b1[0].position])
    pa,pb=pairs[len(pairs)//2]
    upstream=oldfit['power_side_installation']['relief']
    q.near(q.bounds(screw)[0,2],upstream['modeled_screw_tip_z_mm'])
    q.near(vertical(pillar,x,y,8.6,37.6),[upstream['pocket_bottom_z_mm']])
    result=dict(seated_PD_to_post_mm=rounded(seated),min_post_to_loaded_carrier_mm=gap,
                phase_minimum_clearances_mm=stages,per_part_distance_report_cap_mm=12.,relief=upstream,
                witness=dict(part=name,offset_xyz_mm=rounded(o),post_xyz_mm=rounded(pa),moving_xyz_mm=rounded(pb)))
    floor=base.trim_by_plane([0,0,-1],-8.401)
    floor_rows={n:rounded(m.min_gap(floor,20.)) for n,m in power.items() if m is not carrier}
    assert min(floor_rows.values())>3.,floor_rows
    fixed=q.box([-91.,-36.,6.],[-72.,57.,11.15])
    lower=carrier^fixed; unchanged=shape_error(lower,oldcarrier^fixed)
    assert lower.volume()>500 and unchanged<.02,(lower.volume(),unchanged)
    q.near(q.bounds(carrier)[0,2],8.4)
    floor_challenge=q.overlap(carrier.translate([0,0,-.10]),base)
    assert floor_challenge>1.
    keep={}; captured={}
    for n,m in power.items():
        if 'FR4_GAUGE' in n:
            down=q.overlap(m.translate([0,0,-.12]),carrier)
            up=q.overlap(m.translate([0,0,.68]),lid)
            without=q.overlap(m.translate([0,0,.68]),oldlid)
            bad=q.overlap(m,oldcarrier)
            assert down>.4 and up>.15 and without<.00045 and bad>.001,(n,down,up,without,bad)
            captured[n]=dict(down_0p12_into_saddle_mm3=rounded(down),up_0p68_into_new_lid_mm3=rounded(up),
                             up_0p68_into_unmodified_lid_mm3=rounded(without),seated_vs_unmodified_carrier_mm3=rounded(bad))
        if 'FR4' in n or 'POPULATION' in n or 'SOLDER' in n:q.clear(m.translate([0,0,.32]),lid,(n,'stops before solder or FR4'))
    metal=power['D2_USB_C_SHELL_GAUGE']
    for n,m,delta,host,threshold in [('carrier before FR4',carrier,[0,0,.36],lid,.20),('metal upper',metal,[0,0,.47],lid,.001),
                                     ('metal lower',metal,[0,0,-.36],carrier,.001),('metal thrust',metal,[0,-.30,0],carrier,.10)]:
        v=q.overlap(m.translate(delta),host);assert v>threshold,(n,v);keep[n]=rounded(v)
    return result,keep,dict(lower_saddle_compare_through_z_mm=11.15,lowest_saddle_z_mm=rounded(q.bounds(carrier)[0,2]),
        unchanged_floor_pad_and_spine_volume_mm3=rounded(lower.volume()),lower_saddle_symmetric_difference_mm3=round(unchanged,6),
        down_0p10_floor_contact_positive_mm3=rounded(floor_challenge),floor_clearance_mm=floor_rows,
        module_retention_challenges=captured,pd_and_mini_names=sorted(captured))


def run(out):
    c=q.read(out/'cad-validation.json'); hist=q.read(frozen('cad-validation.json')); orig=q.read(frozen('cad-validation.json','2.9'))
    baseline_fit=frozen('fit-validation.json'); origfit=q.read(baseline_fit)
    assert c['revision']=='D2.11' and c['physical_status']=='NOT TESTED' and c['groups']==hist['groups']
    q.near(c['board_registration_delta_xyz_mm'],[0,0,0]);q.near(c['power_registration_delta_xyz_mm'],[0,0,-PD_DROP])
    for name,h in c['files_sha256'].items():assert q.sha(out/name)==h,name
    groups=c['groups'];items={}
    for k,names in groups.items():
        p=out/'geometry'/(k+'.glb');assert q.sha(p)==c['geometry_sha256'][p.name]
        items.update(q.objects(p,names))
    assert len(items)==16 and items.keys()==c['bodies'].keys()
    for n,m in items.items():
        row=c['bodies'][n];assert row['closed'];q.near(q.bounds(m),[row['bbox'][k] for k in ('min','max')],.015)
        assert abs(m.volume()/row['volume_mm3']-1)<.015,n
    stl=q.read(out/'print/stl-checks.json');assert stl['cad_report_sha256']==q.sha(out/'cad-validation.json')
    prints={n:printed(out/'print'/n,row) for n,row in stl['parts'].items()}
    assert len(prints)==4
    for n,m in prints.items():q.near(q.bounds(m),q.bounds(items[stl['parts'][n]['body']]),.015)
    assert q.sha(out/'print'/BASE)==q.sha(frozen(BASE))==origfit['measured_print_base_sha256']
    assert c['geometry_sha256']['base.glb']==hist['geometry_sha256']['base.glb']
    assert c['geometry_sha256']['lid_screws.glb']==hist['geometry_sha256']['lid_screws.glb']
    part=lambda k: items[groups[k][0]]
    base,lid,panel,carrier=map(part,('base','lid','panel','saddle'))
    power={n:items[n] for k in q.POWER for n in groups[k]}
    for n,m in power.items():
        if m is carrier:continue
        row=hist['bodies'][n];q.near(q.bounds(m),np.asarray([row['bbox'][k] for k in ('min','max')])+[0,0,-PD_DROP],.015)
        q.near(c['bodies'][n]['volume_mm3'],row['volume_mm3'],.01)
    mac=out/'board-study/mac-board-reference.glb'
    assert q.sha(mac)==c['owner_board_sha256']==q.sha(frozen(mac.name,kind='reference'))
    board,parts=old.mac_board(mac,old.old_file('reference/d2.9/mac-board-reference.glb'))
    supports,fins=old.board_checks(board,prints[BASE],parts,prints[LID]);old.board_checks(board,base,parts,lid)
    pockets=dict(native_display=old.pocket_sections(base,.09),print_03=old.pocket_sections(prints[BASE],.011))
    assembly={**items,'registered_mac':board}; planes=np.vstack([q.bounds(m) for m in assembly.values()])
    lo,hi=planes.min(axis=0),planes.max(axis=0)
    q.near(lo,origfit['outer_min_xyz_mm']);q.near(hi,origfit['outer_max_xyz_mm'])
    pairs=[q.overlap(u,v) for u,v in combinations(assembly.values(),2)]
    assert len(pairs)==136 and max(pairs)<.00045,sorted(pairs)[-4:]
    prior,past=old_print(PANEL,'2.9'),old_print(PANEL)
    align=alignment(prints[PANEL],c,past,hist,prior,orig)
    assert alignment(panel,c,past,hist,prior,orig)['revisions']['D2.11']==align['revisions']['D2.11']
    rear=verify_ports(prints[PANEL],past,part('socket'),part('socket_insert'),board,prints[BASE],prints[LID])
    guides={}
    for x in (-54.,69.5):
        measured=[]
        for z in (33.95,34.70):
            a=min(ray(prints[LID],[x,53,z],[x,58.5,z],1),key=lambda y:abs(y-55.49))
            b=min(ray(prints[PANEL],[x,53,z],[x,58.5,z],1),key=lambda y:abs(y-55.57))
            q.near([a,b],[55.49,55.57],.01);measured.append(b-a)
        guides[str(x)]=rounded(measured)
    print('Verified three generations of aperture sections, eight cable gauges, floor and Mac mounting geometry.',flush=True)
    screws=set(groups['lid_screws']); fixed={k:v for k,v in assembly.items() if k not in screws|set(groups['lid'])}
    motions={
        'Mac installation with rear panel seated':q.path_checks('Mac',q.TRAVEL,{'Mac':board},{'base':base,'panel':panel}),
        'panel vertical removal with lid, board and carrier removed':q.lift_panel(panel,base),
        'loaded carrier with both boards and USB socket':q.path_checks('carrier',old.POWER_MOVES,power,{k:v for k,v in fixed.items() if k not in power}),
        'lid removal with all internals installed':q.path_checks('lid',[[0,0,0],[0,0,49]],{'lid':lid},fixed)}
    retain={}
    for n,delta,host in [('up',[0,0,.30],lid),('down',[0,0,-.10],base),('to-wall',[0,-.10,0],base),
                         ('to-cables',[0,.10,0],base),('left',[-.19,0,0],base),('right',[.19,0,0],base)]:
        v=q.overlap(panel.translate(delta),host);assert v>.001,(n,v);retain[n]=rounded(v)
    pd,keeps,lower=post_and_carrier(prints[BASE],prints[LID],prints[SADDLE],
        {n:(prints[SADDLE] if m is carrier else m) for n,m in power.items()},items['D2_LID_FIXING_3'],origfit,old_print(LID),old_print(SADDLE))
    paths={}
    for n,row in origfit['air_corridors'].items():
        count=0
        for a,b in pairwise(row['path_xyz_mm']):
            probe=q.box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for k,m in assembly.items():q.clear(probe,m,(n,k,'1.4 mm corridor'));count+=1
        paths[n]=dict(path_xyz_mm=row['path_xyz_mm'],checks=count)
    assert len(paths)==21
    refs=CAD/'viewer/d28/atlas-evidence/references.glb';assert q.sha(refs)==origfit['upstream_antenna_reference_sha256']
    asc=tm.load_scene(refs,process=False)
    antennas={n:q.shape(q.triangles(asc,n)) for n in asc.graph.nodes_geometry if '__rf__antenna__SOURCE_' in n}
    for n,m in antennas.items():
        if n.endswith('SOURCE_13'):m=m.translate([0,0,-1.50])
        for k,v in items.items():q.clear(m,v,(n,k,'optional antenna'))
    # Reuse immutable floor/guide registration and the reference socket coordinates only after the byte checks above.
    gaps={n:rounded(q.bounds(m)[0,0]-origfit['inner_power_side_x_mm']) for n,m in power.items()}
    print('Verified physical component poses, 136 seated pairs, four rigid motions, positive retention controls and air corridors.',flush=True)
    return dict(revision='D2.11',status='passed',physical_status='NOT TESTED',units='mm',basis=origfit['basis'],
        bare_shell_size_xyz_mm=rounded(hi-lo),outer_min_xyz_mm=rounded(lo),outer_max_xyz_mm=rounded(hi),pd_alignment=align,
        inner_power_side_x_mm=origfit['inner_power_side_x_mm'],inner_front_y_mm=origfit['inner_front_y_mm'],
        roof_underside_z_mm=37.50,roof_thickness_mm=2.40,registered_board_drop_mm=0.,board_drop_from_d29_mm=1.50,
        fin_to_roof_mm=fins,fin_crests=23,board_supports=supports,front_socket_clearance_mm=origfit['front_socket_clearance_mm'],
        power_side_plane_clearance_mm=gaps,antenna_11_front_plane_gap_mm=origfit['antenna_11_front_plane_gap_mm'],
        native_bodies=len(items),component_pair_overlap_tests=len(pairs),max_seated_overlap_mm3=max(pairs),
        historical_antenna_static_checks=len(antennas)*len(items),continuous_motion=motions,rear_ports=rear,
        port_entrance_and_mask_witnesses=list(rear['ports']),panel_stop_challenge_mm3=retain,
        upper_guide_clearance_at_two_heights_mm=guides,power_carrier_stop_challenges_mm3=keeps,
        power_side_installation=pd,power_mount=lower,heat_set_post_sections=pockets,air_corridors=paths,
        candidate_cad_report_sha256=q.sha(out/'cad-validation.json'),measured_print_base_sha256=q.sha(out/'print'/BASE),
        measured_print_panel_sha256=q.sha(out/'print'/PANEL),measured_print_lid_sha256=q.sha(out/'print'/LID),
        measured_print_saddle_sha256=q.sha(out/'print'/SADDLE),upstream_board_sha256=q.sha(mac),
        baseline_fit_report_sha256=q.sha(baseline_fit),baseline_cad_report_sha256=q.sha(frozen('cad-validation.json')),
        upstream_antenna_reference_sha256=q.sha(refs),
        scope='Nominal closed meshes, simulated cable and motion gauges. No wiring, actual fingers, feet, inserts, original screws or PCB tolerances measured. No physical, powered, strength, RF or thermal qualification.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('candidate',type=Path)
    out=ap.parse_args().candidate.resolve()
    if not out.is_relative_to(ROOT/'build') or out==ROOT/'build' or (out/'fit-validation.json').exists():
        ap.error('Use a new candidate under build/; do not replace an existing fit receipt.')
    q.write(out/'fit-validation.json',run(out))
    print('D2.11 digital fit check passed; physical status NOT TESTED.')
