"""Read back the released D2.8 viewer mesh; pack only the optional atlas layers."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import io
import json
import re
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
D28 = HERE.parents[2] / "prototype-d28"
D27 = HERE.parents[2] / "prototype-d27"
ROOT = HERE.parents[4]
spec = importlib.util.spec_from_file_location("atlas_mesh", HERE.parents[1] / "d26/pack_model.py")
atlas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlas)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def source(cad, record):
    page = (cad / "review/index.html").read_bytes()
    if cad == D27:
        assert sha(page) == read(ROOT / "release/d2.7-manifest.json")["files"]["index.html"]["sha256"]
    raw = gzip.decompress(base64.b64decode(re.search(rb'<script id="model-bytes"[^>]*>([^<]+)</script>', page)[1], validate=True))
    assert sha(raw) == record
    return dict(atlas.read_glb(io.BytesIO(raw)))


def box(lo, hi):
    return md.Manifold.cube(np.subtract(hi, lo)).translate(lo)


def panel_sweep(panel, base, path):
    # Enclose the panel's full travel in two slabs (perimeter / inner
    # field). Only the two lower cam stations enter those slabs; sweep
    # their actual clipped solids backwards through each translation.
    envelope = box([-89.10, 54.96-.14, 8.70], [74.10, 57.36, 37.20+36])
    envelope += box([-89.10+3.40, 54.76-.14, 12.36], [74.10-3.40, 57.36, 38.9+36])
    cams = [box([x-w/2-.09, 54.34, 8.70], [x+w/2+.09, 55.82, 11.79])
            for x, w in [(-85.82, 3.14), (69.50, 4.20)]]
    # The GLB coordinates are 32-bit floats in metres. Snap to CAD microns
    # upstream; these are conservative volume witnesses, not print tolerances.
    outside = max(0., (panel-envelope).volume())
    slabs = max(0., (envelope ^ (base - (cams[0]+cams[1]))).volume())
    assert outside < .00002 and slabs < .00006, (outside, slabs)
    bounds = []
    for cam in cams:
        for a, b in zip(path, path[1:]):
            seed = md.Manifold.cube([.000002]*3, True)
            reverse = md.Manifold.batch_hull([seed.translate((-np.array(v)).tolist()) for v in (a,b)])
            overlap = max(0., (panel ^ ((base ^ cam).minkowski_sum(reverse))).volume())
            assert overlap < .00007, overlap
            bounds.append(round(overlap, 8))
    return {"panel_outside_envelope_mm3": round(outside, 8), "fixed_slab_overlap_mm3": round(slabs, 8),
            "cam_sweep_overlap_bounds_mm3": bounds}


def build(dest):
    cad = read(D28 / "cad-validation.json")
    fit = read(D28 / "fit-validation.json")
    checks = read(D28 / "service-checks.json")
    primary = read(HERE.parent / "geometry-check.json")
    previous = read(HERE.parents[1] / "d27/geometry-check.json")
    assert primary["cad_sha256"] == fit["cad_report_sha256"] == checks["cad_report_sha256"] == sha((D28/"cad-validation.json").read_bytes())
    assert fit["revision"] == cad["revision"] == "D2.8" and fit["status"] == "passed"
    old, new = source(D27, previous["sha256"]), source(D28, primary["model_sha256"])
    assert len(new) == 98 and not any("__loom__" in n or "__blank__" in n for n in new)
    retained = {n: m for n,m in old.items() if n.startswith(("v1__", "d2__rf__"))}
    assert len(retained) == 34 and sum(n.startswith("v1__") for n in retained) == 31
    supplements = dict(retained)
    sections = {}
    for key, part, lo, hi in [
        ("chassis", "floorDetail", [-88.7,-30,5.95], [-72,58.41,16]),
        ("lid", "lidDetail", [-89,-30,8], [-72.5,58.41,42.05]),
    ]:
        name, = [n for n in new if n.startswith("d2__"+key+"__")]
        crop = atlas.solid(new[name]) ^ box(lo, hi)
        assert crop.volume() > 20
        mesh = crop.to_mesh64()
        node = "cutaway__"+part+"__carrier__section_of_"+name.split("__")[-1]
        supplements[node] = tm.Trimesh(mesh.vert_properties[:,:3], mesh.tri_verts, process=False)
        sections[node] = {"source_mesh":name,"box_xyz_mm":[lo,hi],"volume_mm3":round(crop.volume(),4)}
    scene = tm.Scene()
    assert not (set(supplements) & set(new))
    for name, mesh in sorted(supplements.items()):
        m = mesh.copy()
        m.visual = tm.visual.ColorVisuals(mesh=m)
        m.apply_transform(atlas.TO_GL)
        scene.add_geometry(m,node_name=name,geom_name=name)
    extra = tm.exchange.gltf.export_glb(scene,include_normals=True)
    result = dict(atlas.read_glb(io.BytesIO(extra)))
    assert set(result) == set(supplements) and len(result) == 36
    for name,m in result.items():
        expected = supplements[name]
        assert np.array_equal(m.faces, expected.faces) and np.allclose(m.vertices,expected.vertices,rtol=0,atol=.00001),name
    # The nominal socket and released plate share the old x/z sample stations.
    # Re-do the panel projections and +Y first-surface triangle probes on D2.8.
    ports, contract = read(D27/"ports-fit.json"), read(D27/"board-study/port-contract.json")
    for k, station in fit["port_witnesses"].items():
        assert station["axis_xz_mm"] == ports["ports"][k]["axis_xz_mm"]
        assert station["mask_witness_thickness_mm"] == ports["ports"][k]["mask_skin_thickness_mm"]
    panel_path = [[0,0,0],[0,-.14,.8],[0,-.14,36]]
    dz = checks["closed_panel_lift_clearance_mm"]
    mount = {"drop_mm":36, "waypoints_xyz_mm":list(reversed(panel_path)),
             "locked_translation_bounds_xyz_mm":[[0,0,0],[0,0,dz]]}
    rear = atlas.rear_panel(new,mount,ports)
    del rear["mount"]["locked_translation_bounds_xyz_mm"]  # D2.8 guide-play bounds were not qualified.
    rear["mount"]["closed_panel_lift_clearance_mm"] = dz
    rear["mount"]["panel_sweep"] = panel_sweep(atlas.solid(next(m for n,m in new.items() if n.startswith("d2__panel__"))),
        atlas.solid(next(m for n,m in new.items() if n.startswith("d2__chassis__"))), panel_path)
    panel_name, = cad["groups"]["panel"]
    measured_ports = atlas.face_rows(ports,contract,rear,cad["bodies"][panel_name]["bbox"]["max"][1],new,cad)
    board_path = fit["board_install_xyz_offsets_mm"]
    power_path = list(reversed([[0,-2.1,49],*board_path[1:]]))
    # UI annotations use the established PD board/shell datums. They are
    # unchanged from D2.7; confirm on the emitted D2.8 solids.
    for key in ("trigger","buck","socket","saddle"):
        group = [n for n in new if n.startswith("d2__"+key+"__")]
        assert group and all(np.allclose(new[n].bounds,old[n].bounds,atol=.0001,rtol=0) for n in group)
    service = {"lid_remove_xyz_mm":[[0,0,0],[0,0,49]],"panel_remove_xyz_mm":panel_path,
        "board_install_xyz_mm":board_path,"pd_remove_xyz_mm":power_path,
        "board_remove_stops_pct":[54,60,65,74],"panel_remove_stops_pct":[round(74+26*p[2]/36,5) for p in panel_path],
        "pd_detail_stops_pct":[40,60,76,100],"power_datum_offsets_xyz_mm":previous["service"]["power_datum_offsets_xyz_mm"],
        "scope":"Nominal rigid D2.8 CAD only. Unplug and remove lid, loaded carrier and Mac before moving the panel. Physical fit, motion under guide play and the replacement power wiring have not been tested."}
    data = {"revision":"D2.8","assembly_sha256":primary["model_sha256"],"reference_sha256":sha(extra),
        "units":primary["units"],"size_xyz_mm":primary["size_xyz_mm"],"table_z_mm":primary["table_z_mm"],
        "connector_to_wall_mm":primary["connector_to_wall_mm"],"rear_panel":rear,"port_fit":measured_ports,"service":service,
        "power_view_sections":sections,"optional_meshes":{"historical_antenna":3,"historical_alternative_pcb":31,"current_cutaways":2},
        "sources":{"historical_reference_assembly_sha256":previous["sha256"],"cad_report_sha256":primary["cad_sha256"],
            "fit_report_sha256":sha((D28/"fit-validation.json").read_bytes()),"service_report_sha256":sha((D28/"service-checks.json").read_bytes()),
            "note":"Optional SnazzyLabs antenna shapes and Yulii's historical alternative PCB are from the released D2.7 atlas. Cutaways, panel projection and front ray hits are from the released D2.8 assembly. All dimensions are digital; see CREDITS.txt and THIRD_PARTY.md."}}
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"references.glb").write_bytes(extra)
    (dest/"geometry.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(f"D2.8: 98 primary meshes, {len(result)} supplemental, {len(measured_ports['ports'])} rear ports; references SHA-256 {sha(extra)}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    build(cli.parse_args().output)
