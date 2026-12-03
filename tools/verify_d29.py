"""Check the compact trial's print kit, motion results and embedded atlas without rendering."""
import base64
import gzip
import hashlib
import json
import struct
from zipfile import ZipFile

from verify_release import atlas_slot, load, require

DOWNLOAD = "downloads/d2.9/"
REF = "reference/d2.9/"
PARTS = ("01-power-saddle.stl", "02-flat-rear-panel.stl", "03-monolithic-base.stl", "04-vented-lid.stl")
REPORTS = ("cad-validation.json", "fit-validation.json", "stl-checks.json", "slice-checks.json", "panel-paths.json")
POSTERS = set("overview inside board board-back base bottom rear rear-usb rear-audio rear-hdmi rear-tb rear-ethernet rear-pd rear-lid rear-feed rear-clear rear-open panel-back power pcb".split())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_meshes(raw, scene, paths, stls, download=DOWNLOAD):
    """Read every displayed case facet back into its STL print-bed frame."""
    require(raw[:4] == b"glTF" and struct.unpack_from("<II", raw, 4) == (2, len(raw)), "invalid atlas assembly")
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, buf = json.loads(raw[20:20+n]), memoryview(raw)[28+n:]
    nodes = doc["nodes"]
    lookup = {node["name"]: node for node in nodes}
    require(len(lookup) == len(nodes) == scene["mount_trial"]["mesh_count"] == 92
            and set(doc["scenes"][doc["scene"]]["nodes"]) == set(range(len(nodes)))
            and not any("__feet__" in name or "__pcbscrews__" in name for name in lookup), "wrong compact atlas scene nodes")

    def data(index, kind, shape, fmt):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        size = struct.calcsize(fmt)
        require(a["type"] == shape and a["componentType"] == kind and v["buffer"] == 0
                and v.get("byteStride", size) == size, "unsupported case mesh encoding")
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return list(struct.iter_unpack(fmt, buf[start:start+size*a["count"]]))

    require(set(scene["printed_meshes"]) == set(PARTS), "wrong visible print parts")
    for name, shown in scene["printed_meshes"].items():
        row = stls["parts"][name]
        node = lookup[shown["node"]]
        require(set(node) == {"name", "mesh"} and node["name"].endswith("__" + row["body"]), "wrong print part transform")
        prim, = doc["meshes"][node["mesh"]]["primitives"]
        points = data(prim["attributes"]["POSITION"], 5126, "VEC3", "<3f")
        indices = data(prim["indices"], 5125, "SCALAR", "<I")
        mesh = paths[download + name].read_bytes()
        facets = struct.unpack_from("<I", mesh, 80)[0]
        require(shown["sha256"] == row["sha256"] and shown["triangle_count"] == facets and facets*3 == len(indices)
                and len(mesh) == 84 + facets*50 and prim["mode"] == 4, f"atlas part topology differs: {name}")
        rot, ry, rz = row["rotation_xyz_deg"]
        require(ry == rz == 0 and rot in {0, -90, 180}, "unexpected print orientation")
        cos, sin = {0: (1, 0), -90: (0, -1), 180: (-1, 0)}[rot]
        dx, dy, dz = row["registered_to_bed_translation_mm"]
        for t, triangle in enumerate(struct.iter_unpack("<12x9f2x", mesh[84:])):
            for j in range(3):
                gx, gy, gz = points[indices[t*3+j][0]]
                x, y, z = 1000*gx, -1000*gz, 1000*gy
                bed = (x+dx, cos*y-sin*z+dy, sin*y+cos*z+dz)
                require(all(abs(a-b) < .0001 for a,b in zip(bed, triangle[j*3:j*3+3])),
                        f"atlas triangles differ from print file: {name}")


def verify_compact(manifest, paths, previous):
    records = manifest["files"]
    sha = lambda route: records[route]["sha256"]
    cad, fit, stls, sliced, panel = (load(paths[DOWNLOAD + name]) for name in REPORTS)
    review = load(paths[REF + "review-geometry.json"])
    scene, capture = (load(paths[REF + name]) for name in ("geometry.json", "posters.json"))
    require(manifest["atlas_variant"] == "compact-trial-02" and fit["revision"] == "D2.9 trial"
            and all(r["revision"] == "D2.9" for r in (cad, stls, sliced, panel, scene, capture, review)),
            "wrong compact trial revision")
    require(fit["status"] == "passed" and all(r["physical_status"] == "NOT TESTED"
            for r in (manifest, cad, fit, stls, sliced, panel, scene, review)), "wrong cold-fit evidence")
    cad_sha, fit_sha = (sha(DOWNLOAD + n) for n in REPORTS[:2])
    require(cad_sha == stls["cad_report_sha256"] == sliced["cad_report_sha256"] == fit["candidate_cad_report_sha256"]
            == review["inputs_sha256"]["CAD ledger"] == scene["sources"]["cad_report_sha256"], "CAD reports differ")
    require(fit_sha == review["inputs_sha256"]["Independent fit report"] == scene["sources"]["fit_report_sha256"]
            and scene["sources"]["stl_checks_sha256"] == sha(DOWNLOAD + "stl-checks.json"), "viewer input reports differ")
    prior = {**previous["files"], **previous["companion_files"]}
    trial = "downloads/d2.8/m25-trial/"
    require(sha(REF + "mac-board-reference.glb") == scene["sources"]["board_sha256"] == fit["upstream_board_sha256"]
            == cad["owner_board_sha256"] == prior["reference/d2.8/mac-board-reference.glb"]["sha256"]
            and prior[trial + "checks.json"]["sha256"] == cad["mount_trial_checks_sha256"]
            and prior["downloads/d2.8/cad-validation.json"]["sha256"] == cad["baseline_cad_report_sha256"]
            and prior["downloads/d2.8/print/" + PARTS[0]]["sha256"] == sha(DOWNLOAD + PARTS[0]), "wrong baseline inputs")
    require(cad["assembled_size_xyz_mm"] == fit["bare_shell_size_xyz_mm"] == scene["size_xyz_mm"] == [167, 109.91, 35.4]
            and review["new_bounds"] == [fit["outer_min_xyz_mm"], fit["outer_max_xyz_mm"]], "bare shell dimensions differ")
    motion = fit["power_side_installation"]
    require(review["pd_to_relocated_post_mm"] == motion["seated_PD_to_post_mm"] == 1.25
            and review["post_min_during_install_mm"] == motion["min_post_to_loaded_carrier_mm"] == .55
            and review["fin_gap"] == 2.1 and fit["fin_to_roof_mm"] == [2.1, 2.1] and fit["fin_crests"] == 23
            and fit["front_socket_clearance_mm"] == {"seated": 5.95, "insertion": 3.85}, "compact clearances differ")
    require(cad["readback"] == {"d29-printable.step": 4, "d29-assembly.step": 16, "d29-workbench.sc": 75}
            and cad["files_sha256"] == {n:sha(DOWNLOAD + n) for n in cad["readback"]}, "native readbacks differ")
    require(set(PARTS) == set(stls["parts"]) == set(sliced["parts"])
            == {name[len(DOWNLOAD):] for name in records if name.startswith(DOWNLOAD) and name.endswith(".stl")}, "wrong print set")
    require(sha(DOWNLOAD + PARTS[2]) == scene["base_sha256"] == fit["measured_print_base_sha256"], "wrong printable base")
    for part in PARTS:
        s = sliced["parts"][part]
        require(sha(DOWNLOAD + part) == stls["parts"][part]["sha256"] == s["input_sha256"] and not s["warnings"]
                and s["layers"] > 0 and not any("support" in kind.lower() for kind in s["types"]), f"incorrect slice: {part}")
    require(panel["input_stl_sha256"] == sha(DOWNLOAD + PARTS[1]) and panel["distinct_connector_openings_first_four_layers"] == 8
            and panel["gcode_sha256"] == sliced["parts"][PARTS[1]]["toolpath_sha256"]
            and panel["layers_with_all_eight_centres_open"] == sliced["parts"][PARTS[1]]["layers"] == 26, "panel toolpaths differ")

    # The checked kit intentionally has only the four matched case parts plus historical 00/06 gauge samples.
    expected = {n: sha(DOWNLOAD + n) for n in (*PARTS, "LICENSE", "THIRD_PARTY.md", "CREDITS.txt", "FIT-FIRST.md")}
    for n in REPORTS:
        expected["checks/" + ("" if n in REPORTS[:2] else "print/") + n] = sha(DOWNLOAD + n)
    for n in ("00-M25-insert-gauge.stl", "06-board-M25-trial.stl", "axes.svg", "mount-section.svg", "checks.json", "FIT-FIRST.md", "CREDITS.txt"):
        expected["M25-samples/" + n] = prior[trial + n]["sha256"]
    with ZipFile(paths[DOWNLOAD + "d29-compact-cold-fit.zip"]) as kit:
        require(sorted(kit.namelist()) == sorted(expected), "D2.9 kit entries differ")
        for n, signature in expected.items():
            require(digest(kit.read(n)) == signature, f"D2.9 kit member differs: {n}")

    check_compact_atlas(scene, capture, paths, stls, sha, DOWNLOAD, REF, "d29-overview.webp", "compact cold-fit")


def check_compact_atlas(scene, capture, paths, stls, sha, download, ref, cover, edition):
    page = paths["index.html"].read_bytes()
    def embedded(name):
        return gzip.decompress(base64.b64decode(atlas_slot(page, name, b"application/octet-stream"), validate=True))
    assembly = embedded(b"model-bytes")
    require(scene["assembly_sha256"] == capture["assembly_sha256"] == digest(assembly)
            and scene["reference_sha256"] == capture["reference_sha256"] == digest(embedded(b"atlas-reference-bytes"))
            and capture["geometry_sha256"] == sha(ref + "geometry.json") and capture["base_sha256"] == scene["base_sha256"]
            and capture["edition"] == scene["edition"] == edition, "atlas evidence refers to different geometry")
    check_meshes(assembly, scene, paths, stls, download)
    images = json.loads(atlas_slot(page, b"posters", b"application/json"))
    require(set(images) == set(capture["posters"]) == POSTERS and len(set(capture["posters"].values())) == len(POSTERS)
            and bool(capture["gpu_renderer"]) and sha(cover) == capture["posters"]["overview"], "wrong atlas poster set")
    for key, image in images.items():
        mimetype, _, data = image.partition(",")
        require(mimetype == "data:image/webp;base64" and digest(base64.b64decode(data, validate=True)) == capture["posters"][key],
                f"wrong atlas screenshot: {key}")
