"""Audit D2.8 open-air corridors and positive panel/fastener stops on native exported solids.

Run after build_d28.py: uv run --locked python cad/solidcraft-m1/prototype-d28/service_checks.py build/d28-first
"""
import argparse
import itertools
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

from verify_d28 import box, near, overlap, read, sha, shape, triangles, write

HERE=Path(__file__).resolve().parent


def panel_gaps(panel,base,lid):
    def coordinates(s,x,z):
        return [hit.position[1] for hit in s.ray_cast([x,53.,z],[x,58.5,z])]
    seats={}
    for x in (-85.82,69.50):
        sites={}
        for z in (9.10,10.20,11.15):
            expected=55.32+.36-.20*(z-8.70)
            for obj in (base,panel):
                assert min(abs(hit-expected) for hit in coordinates(obj,x,z)) < .003
            sites[str(z)]={'lower_cam_y_mm':round(expected,3)}
        for z in (36.05,36.80):
            cap=min(coordinates(lid,x,z),key=lambda y:abs(y-55.49))
            wall=min(coordinates(panel,x,z),key=lambda y:abs(y-55.57))
            near([cap,wall],[55.49,55.57])
            sites[str(z)]={'upper_y_air_mm':round(wall-cap,3)}
        seats[str(x)]=sites
    for x in (-84.,71.13):
        for y in (55.03,56.65):
            hi=panel.ray_cast([x,y,39.3],[x,y,35.5])[0].position[2]
            low=lid.ray_cast([x,y,35.5],[x,y,39.3])[0].position[2]
            near([hi,low],[37.20,37.40])
    challenges={}
    for k,delta,blocker in [('outward',(0,.1,0),base),('inward',(0,-.1,0),base),
                           ('up',(0,0,.3),lid),('down',(0,0,-.1),base),
                           ('left',(-.19,0,0),base),('right',(.19,0,0),base)]:
        volume=overlap(panel.translate(delta),blocker)
        assert volume>.001,(k,volume)
        challenges[k]=round(volume,4)
    return seats,challenges


def audit(out):
    ledger=read(out/'cad-validation.json')
    items={}
    for label,names in ledger['groups'].items():
        scene=trimesh.load_scene(out/'geometry'/(label+'.glb'),process=False)
        assert set(scene.graph.nodes_geometry)==set(names)
        items.update({n:shape(triangles(scene,n)) for n in names})
    board=trimesh.load_scene(out/'board-study/mac-board-reference.glb',process=False)
    physical=[n for n in board.graph.nodes_geometry if '__SOURCE_20_' in n or n.endswith('owner-23-crest-field') or '__D26_' in n]
    board_solid=shape(np.concatenate([triangles(board,n) for n in physical]))
    base,lid,panel=[items[ledger['groups'][g][0]] for g in ('base','lid','panel')]
    seats,challenges=panel_gaps(panel,base,lid)
    routes=read(HERE.parent/'prototype-d2/photo-study/board_fins_report.json')['d2_1']['updated_gauges_desk_mm']
    assert len(routes)==21
    fixed={'registered board':board_solid,**items,'table':box([-200,-150,-5],[200,150,3])}
    rows={}
    for route,points in routes.items():
        path=[]
        for x,y,z in points:
            if route!='power' and y<-50: y+=8  # relocate front opening and the inboard rise
            if z==3.:z=4.5  # halfway between desk Z3 and underside Z6
            if z==48.:z=44.  # two mm above compact roof
            path.append([x,y,z])
        count=0
        for a,b in zip(path,path[1:]):
            assert sum(p!=q for p,q in zip(a,b))==1
            probe=box(np.minimum(a,b)-.7,np.maximum(a,b)+.7)
            for name,body in fixed.items():
                vol=overlap(probe,body)
                assert vol<.0004,(route,a,b,name,vol)
                count+=1
        rows[route]={'centerline_mm':path,'solid_segment_checks':count}
    fasteners={}
    for name in ledger['groups']['lid_screws']:
        screw=items[name]
        volume=overlap(lid.translate([0,0,.30]),screw)
        assert volume>1.,(name,volume)
        x,y= np.array(screw.bounding_box()).reshape(2,3).mean(axis=0)[:2]
        driver=md.Manifold.cylinder(18.,2.,2.,48).translate([x,y,42.02])
        for host in fixed.values():
            assert overlap(driver,host)<.0004
        fasteners[name]={'blocked_lid_lift_mm3_at_0.30_mm':round(volume,4),
                         'above_lid_driver_diameter_mm':4.}
    return {'revision':'D2.8','basis':ledger['basis'],'cad_report_sha256':sha(out/'cad-validation.json'),
            'physical_status':'NOT TESTED','panel_guide_station_checks':seats,
            'closed_panel_lift_clearance_mm':.20,'positive_panel_stop_challenge_mm3':challenges,
            'lid_fixings':fasteners,'air_path_gauge_square_section_mm':[1.4,1.4],
            'air_paths':rows,'air_comparisons':sum(r['solid_segment_checks'] for r in rows.values()),
            'scope':'Discrete guide stations and positive translational challenges; not a full tilt/force proof. '
                    '21 connected geometric corridors against case, commercial board envelopes, registered Mac and desk; '
                    'future hand-routed wires not modeled. No airflow or temperature prediction.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    out=parser.parse_args().output.resolve()
    assert out.is_relative_to(HERE.parents[2]/'build')
    result=audit(out)
    write(out/'service-checks.json',result)
    print('21 air paths;',result['air_comparisons'],'solid/segment checks; six directional positive panel stops.')
