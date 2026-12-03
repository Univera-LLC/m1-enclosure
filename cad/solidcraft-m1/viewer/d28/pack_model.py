"""Pack native D2.8 assembly features and unchanged registered board surfaces; never reconstruct a case from boxes."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
D27 = ROOT / "cad/solidcraft-m1/prototype-d27"
TO_DESK = np.array([[1000., 0., 0., 0.], [0., 0., -1000., 0.], [0., 1000., 0., 0.], [0., 0., 0., 1.]])
NATIVE = {"base": ("chassis", "shell"), "lid": ("lid", "shell"), "panel": ("panel", "faceplate"),
          "feet": ("feet", "rubber"), "lid_screws": ("lidscrews", "screw"),
          "pcb_screws": ("pcbscrews", "screw"), "saddle": ("saddle", "jade"),
          "socket": ("socket", "macmetal"), "socket_insert": ("socket", "macinsulator")}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def geometries(data):
    scene = tm.load_scene(io.BytesIO(data), file_type="glb", process=False)
    for node in sorted(scene.graph.nodes_geometry):
        transform, key = scene.graph[node]
        m = scene.geometry[key].copy()
        m.apply_transform(transform)
        yield node, m


def bounds(m):
    return tm.transform_points(m.bounding_box.vertices, TO_DESK).min(axis=0), tm.transform_points(m.bounding_box.vertices, TO_DESK).max(axis=0)


def pack(cad, out):
    raw = (cad / "cad-validation.json").read_bytes()
    record = json.loads(raw)
    if record["revision"] != "D2.8":
        raise ValueError("The D2.8 viewer requires a D2.8 native export")
    current, native = tm.Scene(), {}
    src27 = read(D27 / "cad-validation.json")
    release = read(ROOT / "release/d2.7-manifest.json")["files"]
    def add(key, m):
        if key in current.geometry: raise ValueError("Duplicate mesh " + key)
        m.visual = tm.visual.ColorVisuals(mesh=m)
        current.add_geometry(m, node_name=key, geom_name=key)
    groups = {g: names for g, names in record["groups"].items() if names}
    if set(groups) != set(NATIVE) | {"boards", "population"}:
        raise ValueError(f"Unexpected groups: {sorted(groups)}")
    for g, names in groups.items():
        meshes = dict(geometries((cad / "geometry" / (g + ".glb")).read_bytes()))
        assert set(meshes) == set(names)
        for n, m in meshes.items():
            if "blank" in n.lower(): raise ValueError("Obsolete blank part")
            box = record["bodies"][n]["bbox"]
            delta = np.max(np.abs(bounds(m) - np.asarray([box["min"], box["max"]])))
            assert delta < .012, (n, delta)
            native[n] = {"group": g, "bbox_mm": [box["min"], box["max"]], "max_bbox_delta_mm": round(float(delta), 6)}
            if g in ("boards", "population"):
                part = "trigger" if "CMTPD" in n else "buck"
                finish = "pdfr4" if part == "trigger" else "buckfr4"
            else:
                part, finish = NATIVE[g]
            layer = "gauge" if g == "population" else "d2"
            add("__".join((layer, part, finish, n)), m)
    assert set(native) == set(record["bodies"])
    # The actual connectors, RF contacts, fins and planar photo markings share the
    # board datum of D2.7. Drop *both* illustrative loom nodes; the new route is unknown.
    old_board = (D27 / "board-study/mac-board-reference.glb").read_bytes()
    board = (cad / "board-study/mac-board-reference.glb").read_bytes()
    assert sha(old_board) == release["reference/d2.7/mac-board-reference.glb"]["sha256"]
    assert sha(board) == record["owner_board_sha256"]
    old_board_meshes = dict(geometries(old_board))
    new_board_meshes = dict(geometries(board))
    omitted = sorted(set(old_board_meshes) - set(new_board_meshes))
    assert len(omitted) == 2 and all("__loom__" in key for key in omitted)
    assert {key.split("__")[1] for key in new_board_meshes} == {"logic", "sink", "ports", "coax", "studmarks"}
    for key, m in new_board_meshes.items():
        old = old_board_meshes[key]
        assert np.array_equal(m.faces, old.faces) and np.allclose(m.vertices, old.vertices, rtol=0, atol=1e-8), key
        add(key, m)
    # Locate the registered front socket cheek corners and its nearest wall
    # along -Y using the exported D2.8 base triangles, for the annotated open view.
    connector = new_board_meshes["d2__logic__macinsulator__SOURCE_20_logic_macinsulator_d2"]
    cv = tm.transform_points(connector.vertices, TO_DESK)
    lip = cv[:, 1].min()
    corners = cv[np.isclose(cv[:, 1], lip, atol=.0001, rtol=0)]
    assert np.unique(corners.round(3), axis=0).shape == (8, 3)
    cx, _, cz = (corners.min(axis=0) + corners.max(axis=0)) / 2
    root_mesh = current.geometry["d2__chassis__shell__" + groups["base"][0]]
    a, b, c = tm.transform_points(root_mesh.vertices, TO_DESK)[root_mesh.faces].transpose(1, 0, 2)
    b, c = b-a, c-a
    det = b[:, 0]*c[:, 2]-b[:, 2]*c[:, 0]
    valid = np.abs(det) > 1e-8
    a,b,c,det = a[valid],b[valid],c[valid],det[valid]
    u = ((cx-a[:,0])*c[:,2]-(cz-a[:,2])*c[:,0])/det
    v = (b[:,0]*(cz-a[:,2])-b[:,2]*(cx-a[:,0]))/det
    mask = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1+1e-7)
    ys = (a[:,1]+u*b[:,1]+v*c[:,1])[mask]
    wall = np.max(ys[ys < lip-.001])
    clearance = float(lip-wall)
    assert np.isclose(clearance,7.95,atol=.005)
    # Only appearance-only module details from the old atlas. The CAD boards and
    # shells above, NOT the old shells, own the dimensions and their positions.
    oldpage = (D27 / "review/index.html").read_bytes()
    assert sha(oldpage) == release["index.html"]["sha256"]
    oldscene = gzip.decompress(base64.b64decode(re.search(rb'<script id="model-bytes"[^>]*>([^<]+)</script>', oldpage)[1], validate=True))
    for g in ("boards", "socket"):
        for n in groups[g]:
            assert np.allclose([native[n]["bbox_mm"][i] for i in (0, 1)], [src27["bodies"][n]["bbox"][k] for k in ("min", "max")], atol=.001)
    looks = 0
    for key, m in geometries(oldscene):
        layer, part = key.split("__", 2)[:2]
        if layer == "look" and part in ("trigger", "buck"):
            add(key, m)
            looks += 1
    assert looks > 0
    lo = np.min([o["bbox_mm"][0] for o in native.values()], axis=0)
    hi = np.max([o["bbox_mm"][1] for o in native.values()], axis=0)
    assert np.allclose(hi - lo, [170, 111.91, 39], atol=.012), (lo, hi)
    packed = tm.exchange.gltf.export_glb(current, include_normals=True)
    seen = set(dict(geometries(packed)))
    assert seen == set(current.geometry) and not any("__loom__" in n or "__blank__" in n for n in seen)
    out.mkdir(parents=True, exist_ok=False)
    (out / "assembly.glb").write_bytes(packed)
    report = {"revision": "D2.8", "units": "glTF metres, +Y up; CAD coordinates desk mm, old D2.7 table datum",
              "size_xyz_mm": np.round(hi - lo, 3).tolist(), "table_z_mm": round(float(lo[2]), 3),
              "native": native, "meshes": len(seen), "cad_sha256": sha(raw), "model_sha256": sha(packed),
              "connector_to_wall_mm": {"distance": round(clearance,3), "stations": np.round([cx,lip,wall,cz],3).tolist()},
              "registered_board_d27_sha256": sha(old_board), "registered_board_d28_sha256": sha(board), "omitted_illustrative_loom": omitted,
              "source": "Quinn Nelson / SnazzyLabs, Printables #139893, CC BY-NC (version unspecified); see CREDITS.txt."}
    (out / "geometry-check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(native)} native D2.8 features; {len(seen)} packed meshes; {report['size_xyz_mm']} mm.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cad-dir", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    pack(args.cad_dir.resolve(), args.output.resolve())
