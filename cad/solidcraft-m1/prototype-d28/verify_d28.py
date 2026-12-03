"""Cold-fit checks, offline slices and print kits for the generated D2.8 assembly."""
import argparse
import base64
from collections import Counter
import gzip
import hashlib
import importlib.util
import io
from itertools import combinations, product
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

import manifold3d as md
import numpy as np
import trimesh as tm

if not __debug__:
    raise RuntimeError("Geometry checks require Python without -O")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CAD = HERE.parent
D27 = CAD / "prototype-d27"
DESK = np.array([[1000,0,0,0],[0,0,-1000,0],[0,1000,0,0],[0,0,0,1]])
IDS = {"01","02","03","04","06","07","08"}
NOTICE = ("CREDITS.txt","FIT-FIRST.md","LICENSE","THIRD_PARTY.md")


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(p):
    return json.loads(p.read_bytes())


def write(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf8")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def near(a,b,tol=.005):
    assert np.allclose(a,b,atol=tol,rtol=0), (a,b,tol)


def box(a,b):
    return md.Manifold.cube(np.subtract(b,a)).translate(a)


def bounds(body):
    return np.array(body.bounding_box()).reshape(2,3)


def overlap(a,b):
    return max(0., (a^b).volume())


def clear(a,b,why,tol=.00045):
    v = overlap(a,b)
    assert v<tol,(why,v)


def triangles(scene,node):
    transform, key = scene.graph[node]
    mesh=scene.geometry[key].copy()
    mesh.apply_transform(DESK @ transform)
    return mesh.triangles


def shape(tris):
    v,f=np.unique(np.asarray(tris).reshape(-1,3).round(5),axis=0,return_inverse=True)
    s=md.Manifold(md.Mesh64(v,f.reshape(-1,3).astype(np.uint64)))
    assert s.status()==md.Error.NoError and s.volume()>0,(s.status(),s.volume())
    return s


def sections(body,z,x_range,y_range):
    """Return fully enclosed through-openings in this XY window, omitting its perimeter."""
    holes=[]
    for poly in body.slice(z).to_polygons():
        lo,hi=poly.min(axis=0),poly.max(axis=0)
        if lo[0]>x_range[0] and hi[0]<x_range[1] and lo[1]>y_range[0] and hi[1]<y_range[1]:
            signed=.5*np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))
            if signed < 0: holes.append(-signed)
    return holes


def assess(out):
    c=read(out/"cad-validation.json"); groups=c["groups"]; items={}
    assert c["revision"]=="D2.8" and len(c["print_bodies"])==4
    assert not any("blank" in k.lower() for k in c["bodies"])
    assert set(c["files_sha256"])=={"d28-assembly.step","d28-printable.step","d28-workbench.sc"}
    assert c["readback"]["d28-printable.step"]==4
    for n,h in c["files_sha256"].items(): assert sha(out/n)==h,n
    checks=Counter()
    for group, names in groups.items():
        path=out/"geometry"/(group+".glb");assert sha(path)==c["geometry_sha256"][path.name]
        scene=tm.load_scene(path,process=False)
        assert set(scene.graph.nodes_geometry)==set(names)
        for n in names:
            obj=shape(triangles(scene,n)); items[n]=obj
            b=c["bodies"][n]
            near(bounds(obj),[b["bbox"][k] for k in ("min","max")],.012)
            assert abs(obj.volume()/b["volume_mm3"]-1)<.015,n
            checks["native solids vs CAD ledger"]+=1
    assert set(items)==set(c["bodies"])
    def single(group): return items[groups[group][0]]
    base,lid,plate,sled=map(single,("base","lid","panel","saddle"))
    board_path=out/"board-study/mac-board-reference.glb"
    assert sha(board_path)==c["owner_board_sha256"]
    reference=tm.load_scene(board_path,process=False)
    nodes=reference.graph.nodes_geometry
    assert not any("__loom__" in n for n in nodes), "Superseded harness still present in D2.8"
    physical=[n for n in nodes if "__SOURCE_20_" in n or n.endswith("owner-23-crest-field") or "__D26_" in n]
    fused=shape(np.concatenate([triangles(reference,n) for n in physical]))
    fin=next(n for n in physical if n.endswith("owner-23-crest-field"))
    raw=triangles(reference,fin).reshape(-1,3)
    zcrest=raw[:,2].max(); rim=np.unique(raw[np.isclose(raw[:,2],zcrest,rtol=0,atol=.00001),0].round(5))
    assert len(rim)==46
    gaps=[]
    for x in rim.reshape(23,2).mean(axis=1):
        y=4.60
        h=lid.ray_cast([x,y,zcrest],[x,y,44])[0].position[2]
        gaps.append(h-zcrest)
    near(gaps,2.7);checks["23 fin crests vs actual roof crossbar"]=len(gaps)
    extent=np.vstack([bounds(x) for x in items.values()])
    lo,hi=extent.min(axis=0),extent.max(axis=0)
    near(hi-lo,[170,111.91,39]); near((lo[1],hi[1],lo[2],hi[2]),(-53.5,58.41,3,42))
    for n in groups["feet"]: near(bounds(items[n])[:,2],[3,6])
    checks["envelope and four separate feet"]=5
    for (a,u),(b,v) in combinations(items.items(),2):
        clear(u,v,(a,b)); checks["native pairwise"]+=1
    for n,v in items.items():
        clear(fused,v,("board including existing bare socket",n)); checks["registered board static"]+=1
    # Independently keep the historical optional RF shapes at their actual registered stations.
    manifest=read(ROOT/"release/d2.7-manifest.json")["files"]["index.html"]
    archive=ROOT/manifest["source"]; assert sha(archive)==manifest["sha256"]
    data=re.search(rb'<script id="model-bytes"[^>]*>([^<]+)</script>',archive.read_bytes()).group(1)
    atlas=tm.load_scene(io.BytesIO(gzip.decompress(base64.b64decode(data))),file_type="glb",process=False)
    rf={n:shape(triangles(atlas,n)) for n in atlas.graph.nodes_geometry
        if n.startswith("d2__rf__antenna__SOURCE_") and n.rsplit("_",1)[-1] in ("11","13","14")}
    assert len(rf)==3,rf.keys()
    for (a,u),(b,v) in product(rf.items(), items.items()):
        clear(u,v,(a,b));checks["historical antenna envelopes vs installed parts"]+=1
    def yray(x,z):
        return [h.position[1] for h in base.ray_cast([x,-64,z],[x,-46,z])]
    # Former button axis plus the old fastener stations must be a continuous 2.4 mm skin.
    for x in (-84.,-81.5,-79.):
        for z in (17.5,25.2,32.9):
            near(yray(x,z),[-53.5,-51.1]);checks["former button wall"]+=1
    for x in np.linspace(-25.1,-3.4,7):
        for z in np.linspace(17.42,22.78,5):
            near(yray(x,z),[-53.5,-51.1]);checks["35 wall rays at board power socket"]+=1
    # Each low opening must actually penetrate the relocated front skin.
    intake=base.rotate([90,0,0]).slice(-52.30)
    nose_slots=[]
    for loop in intake.to_polygons():
        lo2,hi2=loop.min(axis=0),loop.max(axis=0)
        if lo2[0]>-55 and hi2[0]<22 and lo2[1]>-14 and hi2[1]<-9:
            nose_slots.append((lo2+hi2)/2)
    assert len(nose_slots)==5,nose_slots
    for x,nz in nose_slots:
        assert not base.ray_cast([x,-54,-nz],[x,-50.9,-nz])
        checks["front through-intakes"]+=1
    for x in (-52,47.95):
        for ox,oy in ((2.65,0),(-2.65,0),(0,2.65),(0,-2.65)):
            hit=base.ray_cast([x+ox,-34.35+oy,16],[x+ox,-34.35+oy,12])[0]
            near(hit.position[2],14);checks["board ring seats"]+=1
        near(base.ray_cast([x,-34.35,14.1],[x,-34.35,8.5])[0].position[2],8.87)
    # The eight nominal connector positions and front mask thicknesses are carried over as datums.
    stations=read(D27/"ports-fit.json")["ports"]
    assert len(plate.rotate([90,0,0]).slice(57.325).to_polygons())==9
    portrows={}
    for n,s in stations.items():
        x,z=s["masked_bezel_probe_xz_mm"]
        hits=plate.ray_cast([x,59,z],[x,53,z])
        near([h.position[1] for h in hits],[57.36,57.36-s["mask_skin_thickness_mm"]])
        x,z=s["exposed_entrance_probe_xz_mm"]
        assert not plate.ray_cast([x,59,z],[x,53,z]),n
        portrows[n]={"axis_xz_mm":s["axis_xz_mm"],"mask_witness_thickness_mm":round(hits[0].position[1]-hits[1].position[1],3)}
        checks["actual rear face openings and mask witnesses"]+=2
    # Positive retention in all six nominal directions at small challenge offsets.
    panel_stops={}
    for name,move,target in [("up",[0,0,.30],lid),("down",[0,0,-.10],base),("forward",[0,-.10,0],base),
                             ("rearward",[0,.10,0],base),("left",[-.19,0,0],base),("right",[.19,0,0],base)]:
        v=overlap(plate.translate(move),target);assert v>.001,(name,v)
        panel_stops[name]=round(v,4);checks["panel movement hits designed stops"]+=1
    sweep=module("d28_sweeps", CAD/"prototype-d23/check_board_insertion.py").axial_cover
    def travel(label, path, mobile, fixed):
        peak=0.
        for a,b in zip(path,path[1:]):
            for (i,u),(j,v) in product(mobile.items(),fixed.items()):
                try: result=sweep(u,v,a,b)
                except AssertionError as e: raise AssertionError((label,i,j,a,b,*e.args)) from e
                peak=max(peak,result["overlap_bound_mm3"]);checks[label]+=1
        return peak
    path=[[0,-2.1,38],[0,-2.1,.27],[0,0,.27],[0,0,0]]
    # The panel is held to its fully seated datums during the installation stroke.
    travel("continuous board installation, nominal panel",path,{"Mac":fused},{"base":base,"panel":plate})
    power={n:items[n] for g in ("saddle","boards","population","socket","socket_insert") for n in groups[g]}
    active={**items,"registered Mac":fused}
    screws=set(groups["lid_screws"])
    fixed={n:v for n,v in active.items() if n not in screws|set(groups["lid"])}
    travel("continuous lid removal",[[0,0,0],[0,0,49]],{"lid":lid},fixed)
    travel("continuous loaded carrier installation",[[0,-2.1,49],*path[1:]],power,
           {n:v for n,v in fixed.items() if n not in power})
    for n in groups["boards"]:
        assert overlap(items[n].translate([0,0,-.12]),sled)>.4,n
        assert overlap(items[n].translate([0,0,.68]),lid)>.15,n
        checks["module support and lid retention"]+=2
    metal=single("socket")
    for name,moving,delta,host,threshold in [
            ("USB shell into rear shoe",metal,[0,-.30,0],sled,.10),
            ("USB shell at lower support",metal,[0,0,-.36],sled,.001),
            ("USB shell at upper keeper",metal,[0,0,.47],lid,.001),
            ("carrier against lid before boards carry load",sled,[0,0,.36],lid,.20)]:
        v=overlap(moving.translate(delta),host);assert v>threshold,(name,v)
        checks["carrier and metal positive stops"]+=1
    for g in ("boards","population"):
        for n in groups[g]:
            clear(items[n].translate([0,0,.32]),lid,("first vertical retention",n))
            checks["FR4 and solder free at first vertical retention"]+=1
    checks["RJ release gauge above raised desk"]+=1
    near(3.4-lo[2],.4)
    fl=sections(base,7.35,(-55,22),(-55,39)); roof=sections(lid,41.0,(-55,22),(-55,39))
    assert len(fl)==10 and len(roof)==20,(fl,roof)
    baseline_area=read(D27/"base-fit.json")["vent_areas_mm2"]
    near([sum(fl),sum(roof)],[baseline_area["floor"],baseline_area["lid"]],.5)
    checks["floor and roof through-openings"]+=len(fl)+len(roof)
    return {"revision":"D2.8","status":"passed","failures":[],"physical_status":"NOT TESTED",
            "basis":"D2.7 assembly registration in mm; +Y rear, +Z up. D2.8 desktop Z=3.",
            "assembled_size_xyz_mm":(hi-lo).round(3).tolist(),"checks":checks,"comparisons":sum(checks.values()),
            "board_install_xyz_offsets_mm":path,"port_witnesses":portrows,"panel_stop_challenges_mm3":panel_stops,
            "fin_clearance_mm":[round(min(gaps),3),round(max(gaps),3)],"floor_and_roof_main_open_area_mm2":[round(sum(fl),2),round(sum(roof),2)],
            "rj45_finger_gauge_to_desk_mm":.4,"board_socket_lip_to_inner_wall_mm":7.95,
            "scope":"Nominal CAD and continuous rigid travel; not measured hardware. Shortened guides: motion/play under hand load not qualified. Actual board sleeve heights unknown. Old straight loom is superseded; owner plans to resolder and reroute power. No replacement wires, bend or electrical/thermal test modeled. Three antenna positions are optional historical envelope checks, not RF or installation proof.",
            "cad_report_sha256":sha(out/"cad-validation.json"),"owner_board_sha256":sha(board_path)}


def manufacture(out):
    ledger=out/"print/stl-checks.json"
    rec=read(ledger)
    assert rec["revision"]=="D2.8"; keys=set(rec["parts"])
    assert keys=={p.name for p in (out/"print").glob("*.stl")} and {n[:2] for n in keys}==IDS and len(keys)==7
    provenance=dict(cad_report_sha256=sha(out/"cad-validation.json"),fit_report_sha256=sha(out/"fit-validation.json"))
    sys.path.insert(0,str(ROOT/"tools"))
    import cad_build
    pf=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))
    portable=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Programs/PrusaSlicer-2.9.7/prusa-slicer-console.exe"
    exe=cad_build.binary("PRUSA_SLICER",["prusa-slicer-console","prusa-slicer"],pf/"Prusa3D/PrusaSlicer/prusa-slicer-console.exe",portable)
    version=subprocess.check_output([str(exe),"--help"],text=True,encoding="utf8",errors="replace").splitlines()[0]
    assert version.startswith("PrusaSlicer-2.9.7 "),version
    cad_build.check_hash(exe.parent/"resources/profiles/Creality.ini",read(D27/"print/slice-checks.json")["vendor_ini_sha256"])
    slicer=module("d28_slicing",CAD/"prototype-d2/check_slices.py")
    slicer.TMP=out/".slice";slicer.TMP.mkdir(exist_ok=True)
    cfg,vendor=slicer.config(exe)
    fine=cfg.with_name("d28-panel.ini"); content=cfg.read_text(encoding="utf8")
    for key in ("first_layer_height","layer_height"):
        content,count=re.subn(r"(?m)^"+key+r"\s*=.*$",key+" = 0.10",content);assert count==1
    fine.write_text(content,encoding="utf8")
    sliced={};cad=read(out/"cad-validation.json"); originals={}
    ids={n:g for g,names in cad["groups"].items() for n in names}
    for n in sorted(keys):
        path=out/"print"/n; row=rec["parts"][n];assert sha(path)==row["sha256"]
        mesh=tm.load_mesh(path,process=True)
        assert mesh.is_volume and mesh.body_count==1,n
        near(mesh.bounds,[np.zeros(3),row["size_xyz_mm"]],.005)
        body=row["body"]
        if body not in originals:
            path_glb=out/"geometry"/(ids[body]+".glb")
            originals[body]=shape(triangles(tm.load_scene(path_glb,process=False),body))
        model=originals[body]
        if crop:=row["crop_desk_mm"]: model=model^box(*crop)
        model=model.rotate(row["rotation_xyz_deg"])
        model=model.translate(-bounds(model)[0])
        printed=shape(mesh.triangles)
        delta=(printed-model).volume()+(model-printed).volume()
        assert delta<.07,(n,delta,"STL differs from placed/cropped export")
        row["native_to_stl_symmetric_difference_mm3"]=round(delta,6)
        sig=slicer.slice_one(exe,fine if n.startswith("02-") else cfg,path)
        assert not sig["warnings"] and sig["input_sha256"]==row["sha256"],(n,sig)
        sliced[n]=sig
        print("slice",n,sig["layers"],"layers",flush=True)
    panel=sliced["02-flat-rear-panel.stl"]
    assert panel["layers"]==26 and panel["bridge_regions"]==0,panel
    paths=module("d28_panel_paths",CAD/"prototype-d22/panel_toolpaths.py")
    by_z=paths.deposited((slicer.TMP/"02-flat-rear-panel.gcode").read_text(encoding="utf8"))
    near(list(by_z),np.arange(.10,2.61,.10),.00001)
    bb=cad["bodies"][cad["groups"]["panel"][0]]["bbox"]
    middle=(np.array(bb["min"])+bb["max"])[[0,2]]/2
    stations=read(D27/"ports-fit.json")["ports"]
    centers={n:np.array(v["axis_xz_mm"]) for n,v in stations.items()}
    rings=by_z[.1]["rings"]; boundary=max((r[0] for r in rings),key=lambda r:np.ptp(r[:,0]))
    origin=(boundary.min(axis=0)+boundary.max(axis=0))/2-middle
    segment_count=0
    for z,layer in by_z.items():
        segments=np.asarray(layer["segments"])
        segment_count+=len(segments)
        if z<=.401:
            rings=[r[0] for r in layer["rings"]]
            outside=max(range(len(rings)),key=lambda i:np.ptp(rings[i][:,0]))
            located=[[i for i,r in enumerate(rings) if i!=outside and paths.inside(*(origin+at),r)]
                     for at in centers.values()]
            assert all(len(ids)==1 for ids in located) and len({v[0] for v in located})==8,(z,located)
        for name,at in centers.items():
            assert paths.rect_clearance(segments,origin+at,[.6,.6])>0,(z,name)
    write(ledger,{**rec,**provenance})
    write(out/"print/slice-checks.json",{"revision":"D2.8","physical_status":"NOT TESTED",**provenance,"slicer":version,
          "presets":slicer.PRESETS,"vendor_ini_sha256":vendor,"panel_layer_height_mm":.10,"panel_first_layer_height_mm":.10,
          "parts":sliced,"panel_deposited_path_checks":{"positive_extrusion_segments":segment_count,
          "distinct_connector_perimeters_first_four_layers":8,"all_eight_centres_clear_through_all_layers":26},
          "scope":"All seven D2.8 STLs sliced offline in supplied orientation. No supports. No actual printing or tests of strength or fit."})
    for n in NOTICE:
        shutil.copyfile((ROOT if n in ("LICENSE","THIRD_PARTY.md") else HERE)/n,out/n)
    for name,picks in (("first-fit",{"01","02","06","07","08"}),("cold-fit-kit",{"01","02","03","04"})):
        members=[out/"print"/n for n in sorted(keys) if n[:2] in picks]+[out/n for n in NOTICE]+[out/"print"/n for n in ("stl-checks.json","slice-checks.json")]
        target=out/f"d2.8-{name}.zip"
        with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as z:
            for p in members:
                e=zipfile.ZipInfo(p.name,(2026,12,3,0,0,0));e.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(e,p.read_bytes())
        with zipfile.ZipFile(target) as z:
            assert z.testzip() is None and set(z.namelist())=={p.name for p in members}
            assert all(z.read(p.name)==p.read_bytes() for p in members)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("candidate",type=Path,help="New build directory from build_d28.py under build/")
    args=ap.parse_args();out=args.candidate.resolve()
    if not out.is_relative_to(ROOT/"build") or out==ROOT/"build": ap.error("Pass a generated D2.8 candidate under build/")
    assert read(out/"cad-validation.json")["revision"]=="D2.8"
    assert not any((out/f).exists() for f in ("d2.8-first-fit.zip","d2.8-cold-fit-kit.zip")), "Use a fresh candidate; do not replace a verified kit"
    report=assess(out);write(out/"fit-validation.json",report)
    print("Digital geometry:",report["comparisons"],"checks",flush=True)
    manufacture(out)
    print("D2.8 cold-fit kits complete; physical fit NOT TESTED.")


if __name__=="__main__":main()
