"""Build the organization Pages artifact with the active release and its archives."""
import argparse
import base64
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import posixpath
from pathlib import Path
import re
import shutil
from string import Template
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote, urljoin, urlsplit
from zipfile import ZipFile

from verify_release import ROOT, inside, load, require, verify

PAGES = "https://univera-llc.github.io/m1-enclosure/"
RAW = "https://raw.githubusercontent.com/Univera-LLC/m1-enclosure/main/"
REDLINE_ASSETS = ("index.html", "front.webp", "rear.webp", "exploded.webp")
# These archives are not part of the verified D2.6 receipt. Match links and legacy JS redirects.
OLDER = re.compile(r"""(?P<q>["'])\.\./(?P<route>(?:downloads/d2\.5|reference/d2\.5|d1|d2(?:\.[1-4])?|h1)/)""")
ARCHIVE_ASSETS = re.compile(r"""(?P<q>["'])(?:\./)?(?P<route>(?:downloads/d2\.6|reference/d2\.6|accessories|d2\.5)/|d26-connector-section\.svg|d26-rear-assembly\.jpg|d25-vs-d26-usb-audio-comparison\.svg)""")
ARCHIVE_OLDER = re.compile(r"""(?P<q>["'])(?:\./)?(?P<route>(?:d1|d2(?:\.[1-4])?|h1)/)""")
MARKDOWN_LINK = re.compile(r"(\]\()([^()\s]+)(\))")
COMPARE_NAV = re.compile(r'(<nav\b[^>]*\bid="tabs"[^>]*>.*?)(</nav>)', re.S)
COMPARE_TAB = ('<a class="compare-tab" href="compare/index.html"><svg aria-hidden="true" viewBox="0 0 24 24">'
               '<path d="M2.5 7h19v10h-19zM7 7v4m5-4v6m5-6v4"/></svg>Порівняння</a>')
COMPARE_TAB_STYLE = """<style>
#tabs:has(>.compare-tab){grid-template-columns:repeat(9,minmax(0,1fr))}
#tabs:has(>.compare-tab) a{text-align:center;line-height:1.16}
#tabs>.compare-tab{background:#dbeade;color:#25543f}
#tabs>.compare-tab:hover{background:#f2f8ef}
@media(max-width:980px){
  #tabs:has(>.compare-tab){grid-template-columns:repeat(3,minmax(0,1fr))}
  #tabs:has(>.compare-tab) a{grid-column:span 1}
}
</style>"""


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.downloads = set(), set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("property") in {"og:image", "og:url"}:
            self.urls.add(a["content"])
        for key in ("href", "src", "poster"):
            if a.get(key) and not a[key].startswith(("data:", "#")):
                self.urls.add(a[key])
        if tag == "a" and "download" in a:
            self.downloads.add(a["href"])


def repo_links(text):
    """Keep text intact but resolve source-relative Markdown links for readers on Pages."""
    def mapped(match):
        ref = match[2]
        url = urlsplit(ref)
        if url.scheme or url.netloc or not url.path:
            return match[0]
        require(inside(ROOT, unquote(url.path)).is_file(), f"missing source document: {ref}")
        return match[1] + urljoin(RAW, quote(unquote(url.path), safe="/")) + (
            "#" + url.fragment if url.fragment else "") + match[3]
    return MARKDOWN_LINK.sub(mapped, text)


def check_html(dest, page):
    links = Links()
    links.feed((dest / page).read_text(encoding="utf-8"))
    org = urlsplit(PAGES)
    for url in links.urls:
        resolved = urlsplit(urljoin(PAGES + page, url))
        if resolved.netloc != org.netloc:
            continue
        require(resolved.path.startswith(org.path), f"{page} leaves organization site root: {url}")
        rel = unquote(resolved.path[len(org.path):])
        if not rel or rel.endswith("/"):
            rel += "index.html"
        require(inside(dest, rel).is_file(), f"{page}: missing static route {url}")
    return links


def uk_number(value, places=2):
    return f"{value:.{places}f}".rstrip("0").rstrip(".").replace(".", ",")


def stage_comparison(dest, viewer, revision, routes, add_tab=True):
    """Add a comparison using the released shell, without editing the frozen atlas."""
    source = viewer.parent / "compare"
    catalog = load(source / "catalog.json")
    photo = (source / "assets/zelensky-a4.jpg").read_bytes()
    next(item for item in catalog["objects"] if item["id"] == "portrait")["photo"] = (
        "data:image/jpeg;base64," + base64.b64encode(photo).decode("ascii"))
    report = f"downloads/{revision.lower()}/fit-validation.json"
    compact = revision in {"D2.9", "D2.10", "D2.11", "D2.12","D2.13","D2.15"}
    case_size = load(routes[report])["bare_size_mm" if revision in {"D2.12", "D2.13","D2.15"} else
                                    "bare_shell_size_xyz_mm" if compact else "assembled_size_xyz_mm"]
    label = revision
    if not compact and "reference/d2.8/m25/geometry.json" in routes:
        label = revision + " · пробне дно M2,5"
        report = "reference/d2.8/m25/geometry.json"
        require(load(routes[report])["size_xyz_mm"] == case_size, "trial dimensions differ from comparison")
    catalog["enclosure"] = {"id": "enclosure", "name": label, "size": case_size,
                            "basis": ("Габарит корпусу за CAD, без накладних ніжок" if compact else
                                      "Габарит складання за CAD, з ніжками"), "url": "../" + report}
    mac_size = catalog["mac"]["size"]
    case_area, mac_area = case_size[0] * case_size[1], mac_size[0] * mac_size[1]

    rows = []
    for axis, a, b in zip(("Ширина", "Глибина", "Висота"), case_size, mac_size):
        delta = ("−" if a < b else "+" if a > b else "") + uk_number(abs(a - b))
        rows.append(f'<tr><th scope="row">{axis}</th><td>{uk_number(a)}</td><td>{uk_number(b)}</td><td>{delta}</td></tr>')
    choices = ''.join(
        f'<button type="button" data-item="{escape(item["id"])}" aria-pressed="false">{escape(item["name"])}</button>'
        for item in catalog["objects"])
    sources = []
    for item in (catalog["enclosure"], catalog["mac"], *catalog["objects"]):
        title = escape(item["name"])
        name = f'<a href="{escape(item["url"])}">{title}</a>' if "url" in item else title
        size = ("≈ " if item.get("approx") else "") + ' × '.join(map(uk_number, item["size"]))
        sources.append(f'<li>{name} · {size} мм. {escape(item["basis"])}.</li>')
    bundle = json.loads(subprocess.check_output(["node", str(source / "build.mjs"), str(routes["index.html"]), revision],
                                                cwd=ROOT, encoding="utf-8"))
    page = Template((source / "page.html").read_text(encoding="utf-8")).substitute(
        revision=label, canonical=PAGES + "compare/", rows=''.join(rows), choices=choices,
        sources=''.join(sources), case_area=uk_number(case_area / 100), mac_area=uk_number(mac_area / 100),
        depth_delta=uk_number(mac_size[1] - case_size[1]), height_delta=uk_number(abs(case_size[2] - mac_size[2])),
        height_direction="нижчий" if case_size[2] < mac_size[2] else "вищий",
        height_basis=f" Габарит {revision} вказано без накладних ніжок." if compact else "",
        area_delta=uk_number(100 * (1 - case_area / mac_area), places=1),
        shared_css=(viewer.parent / "d1/style.css").read_text(encoding="utf-8"),
        css=(source / "style.css").read_text(encoding="utf-8"),
        three_license=(ROOT / "LICENSES/three-js.txt").read_text(encoding="utf-8"),
        script=bundle["script"],
        data=json.dumps(catalog, ensure_ascii=False).replace("<", "\\u003c"))
    page = page.replace("__MODEL__", json.dumps(bundle["models"], separators=(",", ":")), 1)
    (dest / "compare").mkdir()
    (dest / "compare/index.html").write_text(page, encoding="utf-8", newline="\n")

    if not add_tab:
        return
    home_path = dest / "index.html"
    home = home_path.read_text(encoding="utf-8")
    home, slots = COMPARE_NAV.subn(lambda match: match[1] + COMPARE_TAB + match[2], home)
    require(slots == 1 and home.count("</head>") == 1, "missing comparison navigation slot")
    home_path.write_text(home.replace("</head>", COMPARE_TAB_STYLE + "</head>", 1),
                         encoding="utf-8", newline="\n")


def package_legacy(dest, manifest_path=None):
    require(not dest.exists(), f"destination already exists; choose a new directory: {dest}")
    manifest, routes = verify(ROOT, manifest_path)
    rev = manifest["revision"]
    require(rev in {"D2.6", "D2.7"}, "No viewer for the selected release")
    newer = rev == "D2.7"
    older, archived = verify(ROOT, "release/d2.6-manifest.json") if newer else (manifest, routes)
    viewer = ROOT / "cad/solidcraft-m1/viewer/d26"
    expected = download_routes(routes, rev)
    with TemporaryDirectory(prefix="enclosure-viewer-") as temp:
        built = Path(temp) / "viewer"
        subprocess.run(["node", str(viewer / "build.mjs"), "--output", str(built),
                        *(["--archive-d27"] if manifest_path else [])], cwd=ROOT, check=True)
        if newer:
            require((built / "index.html").read_bytes() == routes["index.html"].read_bytes(),
                    "D2.7 viewer differs from the frozen release page")
        for route in expected:
            require(hashlib.sha256((built / route).read_bytes()).hexdigest() == manifest["files"][route]["sha256"],
                    f"rebuilt download differs from release: {route}")
        dest.mkdir(parents=True, exist_ok=False)
        for route, source in {**archived, **routes}.items():
            target = inside(dest, route)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(built / "index.html" if route == "index.html" else source, target)

    archive = dest / "d2.5/index.html"
    previous = older["target"].rstrip("/") + "/"
    archive.write_text(OLDER.sub(lambda m: m["q"] + previous + m["route"],
                                 archive.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    # The legacy README used site-relative links to the same older revision directories.
    readme = dest / "README.md"
    readme.write_text(re.sub(r"(\]\()((?:d1|d2(?:\.[1-4])?|h1)/)", lambda m: m[1] + previous + m[2],
                             readme.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    if newer:
        old_home = archived["index.html"].read_text(encoding="utf-8")
        old_home = ARCHIVE_ASSETS.sub(lambda m: m["q"] + "../" + m["route"], old_home)
        old_home = ARCHIVE_OLDER.sub(lambda m: m["q"] + previous + m["route"], old_home)
        old_home = old_home.replace('<body>', '<body><p class="wrap"><a href="../">Поточна ревізія D2.7 ↗</a></p>', 1)
        (dest / "d2.6").mkdir()
        (dest / "d2.6/index.html").write_text(old_home, encoding="utf-8", newline="\n")
        shutil.copyfile(readme, dest / "d2.6/README.md")
        readme.write_text(repo_links((ROOT / "README.md").read_text(encoding="utf-8")),
                          encoding="utf-8", newline="\n")

    shutil.copyfile(ROOT / "docs/assets/d26-enclosure.jpg", dest / "enclosure-lab.jpg")
    (dest / "llms.txt").write_text(repo_links((ROOT / "llms.txt").read_text(encoding="utf-8")),
                                  encoding="utf-8", newline="\n")
    notices = repo_links((ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8"))
    download_dirs = (dest / "downloads/d2.6", dest / "downloads/d2.7") if newer else (dest / "downloads/d2.6",)
    for directory in (dest, *download_dirs):
        shutil.copyfile(ROOT / "LICENSE", directory / "LICENSE.txt")
        (directory / "THIRD_PARTY.md").write_text(notices, encoding="utf-8", newline="\n")
        (directory / "LICENSES").mkdir()
        shutil.copyfile(ROOT / "LICENSES/three-js.txt", directory / "LICENSES/three-js.txt")

    redline = dest / "redline"
    redline.mkdir()
    for name in REDLINE_ASSETS:
        shutil.copyfile(ROOT / "release/redline-r2-site" / name, redline / name)
    if not newer:
        home_path = dest / "index.html"
        home_source = home_path.read_text(encoding="utf-8")
        marker = "<!-- PAGES_EXPERIMENT -->"
        require(home_source.count(marker) == 1, "missing Redline navigation slot")
        home_path.write_text(home_source.replace(marker, '<p><a href="redline/">Експеримент Redline R2 ↗</a></p>'),
                             encoding="utf-8", newline="\n")
    else:
        stage_comparison(dest, viewer, rev, routes)
        check_html(dest, "compare/index.html")

    home = check_html(dest, "index.html")
    for route in ("d2.5/index.html", "accessories/index.html", "redline/index.html"):
        check_html(dest, route)
    require(len(expected) == 14 and home.downloads == expected, "organization viewer download set differs")
    for route in expected:
        actual = hashlib.sha256((dest / route).read_bytes()).hexdigest()
        require(actual == manifest["files"][route]["sha256"], f"download differs from release: {route}")
    if newer:
        archive_links = check_html(dest, "d2.6/index.html")
        expected_old = download_routes(archived, "D2.6")
        require(archive_links.downloads == {"../" + path for path in expected_old}, "D2.6 archive download set differs")
        for route in expected_old:
            require(hashlib.sha256((dest / route).read_bytes()).hexdigest() == older["files"][route]["sha256"],
                    f"archived D2.6 download differs: {route}")
    print(f"Organization Pages ready: {dest}; {rev} downloads, preserved D2.6/D2.5 and Redline routes checked.")


def download_routes(routes, revision):
    tag = revision.lower()
    return {r for r in routes if r.startswith(f"downloads/{tag}/") and
            Path(r).suffix in {".stl", ".step", ".sc", ".zip"}} | {f"reference/{tag}/mac-board-reference.glb"}


def package_d28(dest, manifest_path=None):
    manifest, routes = verify(ROOT, manifest_path)
    require(manifest["revision"] == "D2.8", "D2.8 publication receipt is required")
    require(not dest.exists(), f"destination already exists; choose a new directory: {dest}")
    if "engineering_manifest" in manifest:
        with TemporaryDirectory(prefix="enclosure-atlas-") as temp:
            rebuilt = Path(temp) / "site"
            builder = ROOT / "cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs"
            options = ["--m25"] if manifest.get("atlas_variant") == "M2.5" else []
            subprocess.run(["node", str(builder), *options, "--output", str(rebuilt)], cwd=ROOT, check=True)
            require((rebuilt / "index.html").read_bytes() == routes["index.html"].read_bytes(),
                    "D2.8 atlas sources do not reproduce the published page")
    dest.mkdir(parents=True)
    archive = dest / "d2.7"
    package_legacy(archive, "release/d2.7-manifest.json")
    # Preserve the full historical atlas at its own base URL and all previously published deep links.
    for child in archive.iterdir():
        if child.name in {"index.html", "compare"}:
            continue
        if child.is_dir():
            shutil.copytree(child, dest / child.name)
        else:
            shutil.copyfile(child, dest / child.name)
    old = archive / "index.html"
    old.write_text(old.read_text(encoding="utf-8").replace(
        "<body>", '<body><aside class="wrap"><a href="../">← Поточна ревізія D2.8</a> · Архів D2.7</aside>', 1),
        encoding="utf-8", newline="\n")
    for route, source in routes.items():
        target = inside(dest, route)
        require(not target.exists(), f"new release collides with an archived route: {route}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    stage_comparison(dest, ROOT / "cad/solidcraft-m1/viewer/d28", "D2.8", routes, add_tab=False)
    # Shareable permanent revision URL; keep query parameters and view anchors.
    alias = dest / "d2.8"
    alias.mkdir()
    (alias / "index.html").write_text(
        '<!doctype html><html lang="uk"><meta charset="utf-8"><title>D2.8 · Enclosure Lab</title>'
        '<script>location.replace("../"+location.search+location.hash)</script>'
        '<meta http-equiv="refresh" content="0; url=../"><a href="../">D2.8 · Перегляд корпусу</a></html>',
        encoding="utf-8")
    # A published D2.6 archive link to its then-current D2.7 now resolves to the correct archive.
    a26 = dest / "d2.6/index.html"
    a26.write_text(a26.read_text(encoding="utf-8").replace('href="../">Поточна ревізія D2.7',
                                                            'href="../d2.7/">Архів D2.7'), encoding="utf-8", newline="\n")
    homepage = check_html(dest, "index.html")
    require(download_routes(routes, "D2.8") <= homepage.downloads, "missing active downloads on D2.8 homepage")
    if manifest.get("atlas_variant") == "M2.5":
        original = check_html(dest, "d2.8-original.html")
        require(download_routes(manifest["files"], "D2.8") == original.downloads, "original D2.8 downloads differ")
    for page in ("compare/index.html", "d2.8/index.html", "d2.7/index.html", "d2.6/index.html"):
        check_html(dest, page)
    print(f"Organization Pages ready: {dest}; active D2.8 and D2.7 archive verified.")


def package_d29(dest, manifest_path=None):
    require(not dest.exists(), f"destination already exists; choose a new directory: {dest}")
    manifest, routes = verify(ROOT, manifest_path)
    viewer = ROOT / "cad/solidcraft-m1/viewer/d28"
    with TemporaryDirectory(prefix="compact-atlas-") as tmp:
        rebuilt = Path(tmp) / "atlas"
        subprocess.run(["node", str(viewer / "atlas-page/build.mjs"), "--d29", "--output", str(rebuilt)],
                       cwd=ROOT, check=True)
        require((rebuilt / "index.html").read_bytes() == routes["index.html"].read_bytes(),
                "D2.9 atlas sources do not reproduce the published page")
    archive = dest / "d2.8"
    package_d28(archive, "release/d2.8-m25-atlas-manifest.json")
    # Relative links inside the immutable D2.8 page resolve at its archive base.
    # Preserve historic root URLs as well (including the original D2.8 page).
    for child in archive.iterdir():
        if child.name in {"index.html", "compare", "d2.8"}:
            continue
        if child.is_dir():
            shutil.copytree(child, dest / child.name)
        else:
            shutil.copyfile(child, dest / child.name)
    for route, source in routes.items():
        target = inside(dest, route)
        require(not target.exists(), f"D2.9 collides with an existing route: {route}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    stage_comparison(dest, viewer, manifest["revision"], routes, add_tab=False)
    alias = dest / "d2.9/index.html"
    alias.parent.mkdir()
    alias.write_text('<!doctype html><html lang="uk"><meta charset="utf-8"><title>D2.9 · Enclosure Lab</title>'
                     '<script>location.replace("../"+location.search+location.hash)</script>'
                     '<meta http-equiv="refresh" content="0; url=../"><a href="../">D2.9 ↗</a></html>',
                     encoding="utf-8", newline="\n")
    home = check_html(dest, "index.html")
    require(download_routes(routes, "D2.9") <= home.downloads, "missing D2.9 downloads")
    for page in ("compare/index.html", "d2.9/index.html", "d2.8/index.html", "d2.8-original.html",
                 "d2.8/compare/index.html", "d2.7/index.html", "d2.6/index.html"):
        check_html(dest, page)
    print(f"Organization Pages ready: {dest}; D2.9 compact trial, comparison and archives verified.")


def redirect(page, target, title):
    """A revision or archive link must retain a shared pose and section."""
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(f'<!doctype html><html lang="uk"><meta charset="utf-8"><title>{escape(title)}</title>'
                    f'<script>location.replace({json.dumps(target)}+location.search+location.hash)</script>'
                    f'<meta http-equiv="refresh" content="0; url={escape(target)}"><a href="{escape(target)}">'
                    f'{escape(title)} ↗</a></html>', encoding="utf-8", newline="\n")


def archive_compact(dest, revision):
    """Keep the exact historical HTML and comparison with their relative links."""
    tag = revision.lower()
    archive = dest / tag
    shutil.copyfile(dest / "index.html", archive / "index.html")
    (dest / "compare").rename(archive / "compare")
    _, pinned = verify(ROOT, f"release/{tag}-manifest.json")
    local = {p for p in pinned if p != "index.html"}
    for page in ("index.html", "compare/index.html"):
        links = Links()
        links.feed((archive / page).read_text(encoding="utf-8"))
        for link in links.urls:
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            rel = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(url.path)))
            if rel == "." or rel in {"index.html","compare/index.html"}:
                continue
            if url.path.endswith("/") or rel.endswith("/index.html"):
                if url.path.endswith("/"):
                    rel += "/index.html"
                require(inside(dest, rel).is_file(), f"unknown archived page: {rel}")
                target = posixpath.relpath(rel, posixpath.dirname(tag+"/"+rel))
                redirect(inside(archive, rel), target, "Архів Enclosure Lab")
            else:
                local.add(rel)
    for rel in local:
        source, target = inside(dest, rel), inside(archive, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    redirect(archive / tag / "index.html", "../", revision)


def stage_air(dest):
    """Serve the tested offline study and its exact sample from the pinned kit."""
    folder = dest / "air"
    with ZipFile(folder / "D215-Air-01.zip") as kit:
        page = kit.read("Air.html").decode("utf-8")
        checks = json.loads(kit.read("air-checks.json"))
        parts = json.loads(kit.read("stl-checks.json"))["parts"]
        sample = "Air-front-sample.stl"
        require(checks["revision"] == "D2.15 Air 01" and checks["physical_status"] == "NOT TESTED",
                "unexpected Air study")
        for name, row in {**parts, **checks["sample"]}.items():
            require(hashlib.sha256(kit.read(name)).hexdigest() == row["sha256"], "Air STL mismatch")
        for name in ("LICENSE", "CREDITS.txt", "THIRD_PARTY.md", sample, "air-checks.json",
                     "views/Air.png", "views/D215.png", "views/front.png", "views/top.png",
                     "views/rear.png", "views/open.png", "views/graphite.png"):
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(kit.read(name))
    require(page.count("<!--AIR_HOME-->") == page.count("<!--AIR_FILES-->") == 1, "missing Air navigation")
    page = page.replace("<!--AIR_HOME-->", '<a id="back" href="../">← Атлас D2.15</a>').replace(
        "<!--AIR_FILES-->", '<div id="files"><a download href="D215-Air-01.zip">Завантажити Air 01 · ZIP, 5,5 МБ</a>'
        '<a download href="Air-front-sample.stl">Пробний фасад · STL</a>'
        '<a href="views/graphite.png">Графіт · PNG</a><a href="air-checks.json">Перевірки геометрії</a></div>')
    (folder / "index.html").write_text(page, encoding="utf-8", newline="\n")
    require(check_html(dest, "air/index.html").downloads == {"D215-Air-01.zip", sample}, "Air downloads differ")


def install_compact(dest, revision, previous):
    tag = revision.lower()
    manifest, routes = verify(ROOT, f"release/{tag}-manifest.json")
    require(manifest['revision'] == revision, "active receipt differs from project revision")
    viewer = ROOT / "cad/solidcraft-m1/viewer/d28"
    with TemporaryDirectory(prefix="lower-atlas-") as tmp:
        rebuilt = Path(tmp) / "atlas"
        subprocess.run(["node", str(viewer / "atlas-page/build.mjs"), "--"+tag.replace(".",""), "--output", str(rebuilt)],
                       cwd=ROOT, check=True)
        require((rebuilt / "index.html").read_bytes() == routes["index.html"].read_bytes(),
                f"{revision} atlas sources differ from release")
    archive_compact(dest, previous)
    for route, source in routes.items():
        target = inside(dest, route)
        require(route == "index.html" or not target.exists(), f"{revision} archive collision: {route}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    if "air/D215-Air-01.zip" in routes:
        stage_air(dest)
    stage_comparison(dest, viewer, revision, routes, add_tab=False)
    redirect(dest / tag / "index.html", "../", revision+" · Enclosure Lab")
    home = check_html(dest, "index.html")
    require(download_routes(routes, revision) <= home.downloads, f"missing {revision} downloads")
    for page in ("compare/index.html", tag+"/index.html", previous.lower()+"/index.html", previous.lower()+"/compare/index.html"):
        check_html(dest, page)
    print(f"Organization Pages ready: {dest}; {revision}, same-scale comparison and {previous} archive verified.")


def package(dest):
    revision = load(ROOT / "project.json")["revision"]
    if revision == "D2.8":
        return package_d28(dest)
    if revision == "D2.9":
        return package_d29(dest)
    if revision not in {"D2.10","D2.11","D2.12","D2.13","D2.15"}:
        return package_legacy(dest)
    package_d29(dest, "release/d2.9-manifest.json")
    install_compact(dest, "D2.10", "D2.9")
    if revision in {"D2.11","D2.12","D2.13","D2.15"}:
        install_compact(dest, "D2.11", "D2.10")
    if revision in {"D2.12", "D2.13","D2.15"}:
        install_compact(dest, "D2.12", "D2.11")
    if revision in {"D2.13","D2.15"}:
        install_compact(dest, "D2.13", "D2.12")
    if revision == "D2.15":
        install_compact(dest, "D2.15", "D2.13")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True, help="new directory for the static Pages site")
    try:
        package(cli.parse_args().output.resolve())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        sys.exit(f"Pages packaging failed: {err}")
