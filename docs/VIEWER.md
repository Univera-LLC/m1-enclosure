# Inspect and verify the enclosure

[Open the D2.8 atlas](https://univera-llc.github.io/m1-enclosure/) to rotate the case, isolate a part or step through rear-panel removal. [Under the lid](https://univera-llc.github.io/m1-enclosure/?view=inside#stage) shows the clearance for the rerouted power lead. The [rear view](https://univera-llc.github.io/m1-enclosure/?view=rear#stage) lets you zoom in on individual ports. The [screenshot gallery](https://univera-llc.github.io/m1-enclosure/#gallery) and static views work without WebGL. The optional antenna references and separate PCB v1 study are not installed in the D2.8 model.

The [board mount study](https://univera-llc.github.io/m1-enclosure/#mount-trial) opens either trial post up close. The displayed base comes from the updated part 03; the two unmeasured board screws are omitted. The [size comparison](https://univera-llc.github.io/m1-enclosure/compare/) uses that same base and the previous D2.8 outer dimensions. To inspect the previous posts, use the [original D2.8 atlas](https://univera-llc.github.io/m1-enclosure/d2.8-original.html?view=base). The [D2.7 atlas](https://univera-llc.github.io/m1-enclosure/d2.7/) also retains its model and downloads.

## Check or serve locally

```powershell
python tools/verify_release.py
npm ci --prefix cad/solidcraft-m1/viewer
./project.ps1 check
./project.ps1 viewer
```

The preview runs at http://127.0.0.1:8000/. The browser checks use Edge on Windows when installed; otherwise run `npx playwright install chromium` in `cad/solidcraft-m1/viewer` (use `--with-deps` on a minimal Linux runner). The [release verifier](../tools/verify_release.py) checks the manifest, native readback records, the seven print files, slice reports and both kits without CAD. Use `--manifest release/d2.7-manifest.json` or `--manifest release/d2.6-manifest.json` to verify an older release.

## Check the Pages route

```sh
python tools/prepare_pages.py --output build/pages-artifact/m1-enclosure
python -m http.server 8000 --bind 127.0.0.1 --directory build/pages-artifact
```

In a second terminal run `node cad/solidcraft-m1/viewer/d28/site.mjs check http://127.0.0.1:8000/m1-enclosure/`. Use a new output directory for each build. The [deployment workflow](../.github/workflows/check.yml) checks the staged site before deploying the organization's main branch. The D2.6, D2.5, Redline and previously published download URLs remain available.

Pages rebuilds the [atlas page](../cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs) from its tracked model references and screenshots, and compares it with the published page before serving. The [CAD build guide](CAD-BUILD.md) describes the separate four-view engineering preview generated from a new CAD build. The native render, browser probes and slices check digital geometry; they do not establish physical fit, cooling, RF or the suitability of a new power lead.
