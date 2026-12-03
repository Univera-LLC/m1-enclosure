"""Verify the published kit without Git, network, CAD applications or a private checkout."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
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


def verify_atlas(root, manifest, paths, scene):
    # Publishing the richer interface must not silently replace a CAD file, report or kit.
    baseline = load(inside(root, manifest["engineering_manifest"]))
    def hardware(receipt):
        return {k: v for k, v in receipt["files"].items() if k != "index.html"}

    require(baseline["revision"] == manifest["revision"] and hardware(baseline) == hardware(manifest),
            "atlas engineering files differ from the frozen release")
    prefix = "reference/d2.8/atlas/"
    geometry, posters = (load(paths[prefix + name]) for name in ("geometry.json", "posters.json"))
    page = paths["index.html"].read_bytes()
    def slot(name, kind):
        pattern = rb'<script id="' + name + rb'" type="' + kind + rb'">([^<]*)</script>'
        matches = re.findall(pattern, page)
        require(len(matches) == 1, f"missing or duplicate atlas element: {name.decode()}")
        return matches[0]
    refs = gzip.decompress(base64.b64decode(slot(b"atlas-reference-bytes", b"application/octet-stream"), validate=True))
    require(all(r["revision"] == manifest["revision"] and r["assembly_sha256"] == scene["model_sha256"]
                and r["reference_sha256"] == hashlib.sha256(refs).hexdigest() for r in (geometry, posters)),
            "atlas evidence references different geometry")
    embedded = json.loads(slot(b"posters", b"application/json"))
    require(embedded.keys() == posters["posters"].keys(), "atlas screenshot set differs")
    for key, uri in embedded.items():
        media, _, payload = uri.partition(",")
        require(media == "data:image/webp;base64" and
                hashlib.sha256(base64.b64decode(payload, validate=True)).hexdigest() == posters["posters"][key],
                f"atlas screenshot differs: {key}")
    require(manifest["companion_files"]["d28-overview.webp"]["sha256"] == posters["posters"]["overview"],
            "shared preview differs from the atlas overview")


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

    first_fit = f"{prefix}{rev.lower()}-first-fit.zip"
    if project["revision"] == rev:
        require(inside(root, project["first_fit"]) == paths[first_fit],
                "active first_fit does not match this release")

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
    printed = {route.rsplit("/", 1)[1] for route in paths if route.startswith(prefix) and route.endswith(".stl")}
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
    for route in paths:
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
        require(packed and hashlib.sha256(gzip.decompress(base64.b64decode(packed[1]))).hexdigest()
                == scene["model_sha256"], "viewer embeds a different assembly from the geometry check")
        if "engineering_manifest" in manifest:
            verify_atlas(root, manifest, paths, scene)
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
        print(f"Verified {manifest['revision']}: {len(manifest['files'])} release files, "
              f"{len(manifest.get('companion_files', {}))} companion assets, "
              f"{sum(route.endswith('.stl') for route in manifest['files'])} sliced STL files and both kits; "
              f"{receipt}; physical fit: {manifest['physical_status']}.")
    except (OSError, ValueError, KeyError, BadZipFile) as err:
        print(f"Release verification failed: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
