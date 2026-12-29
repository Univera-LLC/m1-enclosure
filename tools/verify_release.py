"""Verify the published kit without Git, network, CAD applications or a private checkout."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inside(base, name):
    p = PurePosixPath(name)
    require(name == p.as_posix() and p.parts and not p.is_absolute()
            and not any(x in {".", "..", ".git"} for x in p.parts)
            and ":" not in name and "\\" not in name, f"invalid release path: {name}")
    resolved = (base / name).resolve()
    require(resolved.is_relative_to(base), f"path outside release root: {name}")
    return resolved


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def atlas_slot(page, name, kind):
    pattern = rb'<script id="' + name + rb'" type="' + kind + rb'">([^<]*)</script>'
    matches = re.findall(pattern, page)
    require(len(matches) == 1, f"missing or duplicate atlas element: {name.decode()}")
    return matches[0]


def verify_mount_trial(paths, geometry, engineering_scene, assembly):
    """Bind the downloadable trial, its three slices and the visible chassis to each other."""
    prefix = "downloads/d2.8/m25-trial/"
    report = load(paths[prefix + "checks.json"])
    stls = {"00-M25-insert-gauge.stl", "06-board-M25-trial.stl", "03-base-M25-trial.stl"}
    cad = {"base-M25-trial.step", "base-M25-trial.sc"}
    require(report["source_STL_sha256"] == hashlib.sha256(paths["downloads/d2.8/print/03-monolithic-base.stl"].read_bytes()).hexdigest()
            and report["source_STEP_sha256"] == hashlib.sha256(paths["downloads/d2.8/d28-printable.step"].read_bytes()).hexdigest(),
            "trial based on a different engineering release")
    require(report["physical_status"] == "NOT TESTED" and report["native"]["closed_STEP_and_SC_read_back"]
            and set(report["sha256"]) == stls | cad and set(report["slices"]) == stls, "wrong trial evidence")
    for name, digest in report["sha256"].items():
        require(hashlib.sha256(paths[prefix + name].read_bytes()).hexdigest() == digest, f"trial CAD differs: {name}")
        if name in stls:
            require(report["slices"][name]["input_sha256"] == digest and not report["slices"][name]["warnings"],
                    f"wrong trial slice: {name}")
    require(report["axes"] == [[-52, -34.35], [47.95, -34.35]] and report["pilot_diameter_trial_mm"] == 3.2
            and report["outer_diameter_mm"] == 7 and report["blind_depth_mm"] == 5.13, "wrong board mount trial")
    require(geometry["mount_trial"]["checks_sha256"] == hashlib.sha256(paths[prefix + "checks.json"].read_bytes()).hexdigest() and
            geometry["baseline_assembly_sha256"] == engineering_scene["model_sha256"] and
            geometry["base_sha256"] == report["sha256"]["03-base-M25-trial.stl"], "trial atlas references different parts")
    members = stls | {"axes.svg", "mount-section.svg", "FIT-FIRST.md", "CREDITS.txt", "LICENSE", "THIRD_PARTY.md", "checks.json"}
    with ZipFile(paths[prefix + "board-M25-trial.zip"]) as archive:
        require(sorted(archive.namelist()) == sorted(members), "trial ZIP has missing or extra files")
        for name in members:
            require(archive.read(name) == paths[prefix + name].read_bytes(), f"trial ZIP member differs: {name}")

    # Check every vertex used by the actual assembly against part 03 as printed.
    # The packed mesh keeps STL facet order; the flat glTF stores metres and +Y up.
    json_length = struct.unpack_from("<I", assembly, 12)[0]
    doc = json.loads(assembly[20:20+json_length])
    binary = memoryview(assembly)[28+json_length:]
    nodes = doc["nodes"]
    names = [n["name"] for n in nodes]
    require(len(names) == len(set(names)) == 96 and all("__pcbscrews__" not in n for n in names),
            "trial atlas contains an unexpected part or old board screws")
    chassis = names.index("d2__chassis__shell__D2_MONO_BASE")
    require(chassis in doc["scenes"][doc["scene"]]["nodes"] and nodes[chassis].keys() == {"name", "mesh"},
            "unexpected chassis transform")
    prim, = doc["meshes"][nodes[chassis]["mesh"]]["primitives"]
    def array(index, kind, size, fmt):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        require(accessor["componentType"] == kind and view["buffer"] == 0 and view.get("byteStride", size) == size,
                "unexpected trial geometry encoding")
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return list(struct.iter_unpack(fmt, binary[start:start+accessor["count"]*size]))
    points = array(prim["attributes"]["POSITION"], 5126, 12, "<3f")
    indices = array(prim["indices"], 5125, 4, "<I")
    mesh = paths[prefix + "03-base-M25-trial.stl"].read_bytes()
    facets = struct.unpack_from("<I", mesh, 80)[0]
    require(len(indices) == 3*facets and len(mesh) == 84+50*facets, "visible chassis differs from trial STL topology")
    for i, tri in enumerate(struct.iter_unpack("<12x9f2x", mesh[84:])):
        for j in range(3):
            x, y, z = points[indices[3*i+j][0]]
            bed = (1000*x+92.5, -1000*z+53.5, 1000*y-6)
            require(all(abs(a-b) < .0001 for a,b in zip(bed, tri[3*j:3*j+3])), "visible chassis differs from trial STL")


def verify_atlas(root, manifest, paths, scene, assembly):
    # Publishing the richer interface must not silently replace a CAD file, report or kit.
    baseline = load(inside(root, manifest["engineering_manifest"]))
    def hardware(receipt):
        return {k: v for k, v in receipt["files"].items() if k != "index.html"}

    require(baseline["revision"] == manifest["revision"] and hardware(baseline) == hardware(manifest),
            "atlas engineering files differ from the frozen release")
    trial = manifest.get("atlas_variant") == "M2.5"
    prefix = "reference/d2.8/m25/" if trial else "reference/d2.8/atlas/"
    geometry, posters = (load(paths[prefix + name]) for name in ("geometry.json", "posters.json"))
    page = paths["index.html"].read_bytes()
    refs = gzip.decompress(base64.b64decode(atlas_slot(page, b"atlas-reference-bytes", b"application/octet-stream"), validate=True))
    require(all(r["revision"] == manifest["revision"] and r["assembly_sha256"] == hashlib.sha256(assembly).hexdigest()
                and r["reference_sha256"] == hashlib.sha256(refs).hexdigest() for r in (geometry, posters)),
            "atlas evidence references different geometry")
    embedded = json.loads(atlas_slot(page, b"posters", b"application/json"))
    require(embedded.keys() == posters["posters"].keys(), "atlas screenshot set differs")
    for key, uri in embedded.items():
        media, _, payload = uri.partition(",")
        require(media == "data:image/webp;base64" and
                hashlib.sha256(base64.b64decode(payload, validate=True)).hexdigest() == posters["posters"][key],
                f"atlas screenshot differs: {key}")
    preview = "d28-m25-overview.webp" if trial else "d28-overview.webp"
    require(manifest["companion_files"][preview]["sha256"] == posters["posters"]["overview"],
            "shared preview differs from the atlas overview")
    if trial:
        previous = load(inside(root, manifest["previous_atlas_manifest"]))
        require(manifest["companion_files"]["d2.8-original.html"] == previous["files"]["index.html"] and
                previous["companion_files"].items() <= manifest["companion_files"].items(),
                "original D2.8 atlas routes changed")
        verify_mount_trial(paths, geometry, scene, assembly)


def verify(root, manifest_path=None):
    project = load(root / "project.json")
    manifest = load(inside(root, manifest_path or project["published_manifest"]))
    rev = manifest["revision"]
    prefix = f"downloads/{rev.lower()}/"
    receipts, companions = manifest["files"], manifest.get("companion_files", {})
    require(receipts.keys().isdisjoint(companions), "duplicate release and companion route")
    records = {**receipts, **companions}
    paths = {}
    for route, entry in records.items():
        inside(root, route)  # Paths for the optional static-site export.
        path = paths[route] = inside(root, entry["source"])
        data = path.read_bytes()
        require(len(data) == entry["bytes"] and hashlib.sha256(data).hexdigest() == entry["sha256"],
                f"published bytes differ: {entry['source']} ({route})")

    if rev in {"D2.12","D2.13","D2.15"}:
        from verify_d212 import KITS, verify_profile
        prior = "d2.13" if rev == "D2.15" else "d2.12" if rev == "D2.13" else "d2.11"
        if project["revision"] == rev:
            require(inside(root, project["first_fit"]) == paths[prefix + KITS[rev]], "active kit differs from " + rev)
        previous = load(inside(root, f"release/{prior}-manifest.json"))
        entry = previous["files"][f"reference/{prior}/geometry.json"]
        old_scene = inside(root, entry["source"]).read_bytes()
        require(hashlib.sha256(old_scene).hexdigest() == entry["sha256"], prior + " atlas baseline differs")
        # The rear panel fit suite retains the D2.11 reference for port and travel comparisons.
        fit_ref = load(inside(root, "release/d2.11-manifest.json")) if rev in {"D2.13","D2.15"} else previous
        cad_ref = load(inside(root, "release/d2.12-manifest.json")) if rev == "D2.15" else previous
        verify_profile(manifest, paths, previous, json.loads(old_scene), fit_ref, cad_ref)
        return manifest, paths

    if rev in {"D2.10","D2.11"}:
        from verify_d210 import verify_lower
        if project["revision"] == rev:
            require(inside(root, project["first_fit"]) == paths[prefix + ("d211-pd-cold-fit.zip" if rev=="D2.11" else "d210-lower-cold-fit.zip")],
                    "active first_fit differs from the current kit")
        verify_lower(manifest, paths, load(inside(root,"release/d2.9-manifest.json")),
                     load(inside(root,"release/d2.8-m25-atlas-manifest.json")),
                     load(inside(root,"release/d2.10-manifest.json")) if rev=="D2.11" else None)
        return manifest, paths

    if rev == "D2.9":
        from verify_d29 import verify_compact
        if project["revision"] == rev:
            require(inside(root, project["first_fit"]) == paths[prefix + "d29-compact-cold-fit.zip"],
                    "active first_fit differs from the D2.9 cold-fit kit")
        previous = load(inside(root, "release/d2.8-m25-atlas-manifest.json"))
        verify_compact(manifest, paths, previous)
        return manifest, paths

    first_fit = f"{prefix}{rev.lower()}-first-fit.zip"
    if project["revision"] == rev:
        require(inside(root, project["first_fit"]) == paths[first_fit],
                "active first_fit does not match this release")
        if manifest.get("atlas_variant") == "M2.5":
            require(inside(root, project["mount_trial_kit"]) == paths[prefix + "m25-trial/board-M25-trial.zip"],
                    "active mount trial kit does not match the publication")

    def report(name):
        return load(paths[prefix + name])

    cad, fit = report("cad-validation.json"), report("fit-validation.json")
    stls, slices = report("print/stl-checks.json"), report("print/slice-checks.json")
    require(all(r["revision"] == rev for r in (cad, fit, stls, slices)), "mixed report revisions")
    require(fit["status"] == "passed" and fit["failures"] == [], "failed digital fit")
    require(fit["physical_status"] == manifest["physical_status"], "physical status differs from release")
    for r in (fit, stls, slices):
        require(r["cad_report_sha256"] == records[prefix + "cad-validation.json"]["sha256"],
                "CAD report has changed since validation")
    for r in (stls, slices):
        require(r["fit_report_sha256"] == records[prefix + "fit-validation.json"]["sha256"],
                "fit report has changed since validation")
    printed = {route.rsplit("/", 1)[1] for route in receipts if route.startswith(prefix) and route.endswith(".stl")}
    first_ids = {"01", "02", "06", "07", "08"}
    full_ids = {"01", "02", "03", "04"} if rev == "D2.8" else {"01", "02", "03", "04", "05"}
    expected_ids = first_ids | full_ids
    require(len(printed) == len(expected_ids) and {p[:2] for p in printed} == expected_ids
            and printed == stls["parts"].keys() == slices["parts"].keys(),
            "STL set differs between release and reports")
    for part in printed:
        sha = records[prefix + "print/" + part]["sha256"]
        sliced = slices["parts"][part]
        require(stls["parts"][part]["sha256"] == sha == sliced["input_sha256"] and sliced["warnings"] == [],
                f"slice and STL records differ: {part}")
    for route in receipts:
        if route.startswith(prefix) and route.endswith((".step", ".sc")):
            name = route[len(prefix):]
            require(cad["files_sha256"][name] == records[route]["sha256"] and cad["readback"][name],
                    f"CAD readback differs: {name}")
    board = records[f"reference/{rev.lower()}/mac-board-reference.glb"]["sha256"]
    require(board == cad["owner_board_sha256"] == fit["owner_board_sha256"], "board reference differs")
    if rev == "D2.8":
        scene = report("geometry-check.json")
        service = report("service-checks.json")
        require(service["revision"] == rev and service["cad_report_sha256"] == fit["cad_report_sha256"] and
                len(service["air_paths"]) == 21 and len(service["lid_fixings"]) == 4, "service checks differ")
        require(scene["revision"] == rev and scene["cad_sha256"] == fit["cad_report_sha256"] and
                scene["registered_board_d28_sha256"] == board, "viewer references different CAD or board")
        require(scene["size_xyz_mm"] == cad["assembled_size_xyz_mm"] == fit["assembled_size_xyz_mm"]
                == [170, 111.91, 39], "compact assembly dimensions differ")
        packed = re.search(rb'<script id="model-bytes" type="application/octet-stream">([A-Za-z0-9+/=]+)</script>',
                           paths["index.html"].read_bytes())
        require(packed, "missing D2.8 assembly")
        assembly = gzip.decompress(base64.b64decode(packed[1], validate=True))
        if manifest.get("atlas_variant") != "M2.5":
            require(hashlib.sha256(assembly).hexdigest() == scene["model_sha256"],
                    "viewer embeds a different assembly from the geometry check")
        if "engineering_manifest" in manifest:
            verify_atlas(root, manifest, paths, scene, assembly)
    for kind, ids in (("first-fit", first_ids), ("cold-fit-kit", full_ids)):
        name = f"{rev.lower()}-{kind}.zip"
        members = {part: prefix + "print/" + part for part in printed if part[:2] in ids}
        require({part[:2] for part in members} == ids and len(members) == len(ids), f"wrong part IDs: {name}")
        members.update({p: prefix + p for p in ("CREDITS.txt", "FIT-FIRST.md")})
        members.update({p: prefix + "print/" + p for p in ("slice-checks.json", "stl-checks.json")})
        for name_notice in manifest.get("kit_notices", []):
            require(name_notice in ("LICENSE", "THIRD_PARTY.md"), "unexpected kit notice")
            members[name_notice] = prefix + "notices/" + name_notice
        with ZipFile(paths[prefix + name]) as kit:
            require(sorted(kit.namelist()) == sorted(members), f"wrong or duplicate ZIP entries: {name}")
            for member, route in members.items():
                require(kit.read(member) == paths[route].read_bytes(), f"kit content differs: {name}/{member}")
    return manifest, paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="source checkout (default: this script's checkout)")
    parser.add_argument("--manifest", help="verify a specific receipt path relative to the checkout")
    parser.add_argument("--site-dir", type=Path, help="copy the verified release routes into a NEW directory")
    args = parser.parse_args()
    try:
        manifest, paths = verify(args.root.resolve(), args.manifest)
        if args.site_dir:
            dest = args.site_dir.resolve()
            dest.mkdir(parents=True, exist_ok=False)
            for route, path in paths.items():
                target = inside(dest, route)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        receipt = "Pages " + manifest["pages_commit"][:12] if "pages_commit" in manifest else "pinned release receipt"
        trial = " plus the three M2.5 trial STLs, visible base and trial kit" if manifest.get("atlas_variant") == "M2.5" else ""
        inventory = ("four matched case STLs, gauge and lowered mount sample, atlas and screenshot gallery"
                     if manifest["revision"] in {"D2.10","D2.11","D2.12","D2.13","D2.15"} else "four sliced STLs, compact cold-fit kit, atlas and screenshot gallery"
                     if manifest["revision"] == "D2.9" else
                     f"{sum(route.endswith('.stl') for route in manifest['files'])} original sliced STLs and both kits{trial}")
        print(f"Verified {manifest['revision']}: {len(manifest['files'])} release files, "
              f"{len(manifest.get('companion_files', {}))} companion assets, {inventory}; "
              f"{receipt}; physical fit: {manifest['physical_status']}.")
    except (OSError, ValueError, KeyError, IndexError, struct.error, BadZipFile) as err:
        print(f"Release verification failed: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
