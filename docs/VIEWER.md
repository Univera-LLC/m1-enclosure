# Inspect and verify the enclosure

[Open D2.15](https://univera-llc.github.io/m1-enclosure/) for the eight-view interactive atlas. [Compact fit](https://univera-llc.github.io/m1-enclosure/#compact-fit) compares the D2.13 and D2.15 rear panel sections and links to the lower lip and round audio relief, and the [board mount study](https://univera-llc.github.io/m1-enclosure/#mount-trial) opens each M2.5 post up close. The [same-scale comparison](https://univera-llc.github.io/m1-enclosure/compare/) uses the 167 × 109.91 × 32.90 mm bare shell. [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) work offline from a saved atlas or when hardware WebGL is unavailable. Adhesive feet, unmeasured board screws and the replacement power lead are not modeled.

The [D2.13 rear channel atlas](https://univera-llc.github.io/m1-enclosure/d2.13/), [D2.12 low-profile enclosure](https://univera-llc.github.io/m1-enclosure/d2.12/), [D2.11 aligned PD enclosure](https://univera-llc.github.io/m1-enclosure/d2.11/), [D2.10 lower enclosure](https://univera-llc.github.io/m1-enclosure/d2.10/), [D2.9 compact atlas](https://univera-llc.github.io/m1-enclosure/d2.9/), [D2.8 M2.5 atlas](https://univera-llc.github.io/m1-enclosure/d2.8/), [original D2.8](https://univera-llc.github.io/m1-enclosure/d2.8-original.html?view=base) and [D2.7](https://univera-llc.github.io/m1-enclosure/d2.7/) retain their own geometry and downloads.

## Check or serve locally

```powershell
python tools/verify_release.py
npm ci --prefix cad/solidcraft-m1/viewer
./project.ps1 check
./project.ps1 viewer
```

The preview runs at http://127.0.0.1:8000/. The browser checks use Edge on Windows when installed; otherwise run `npx playwright install chromium` in `cad/solidcraft-m1/viewer` (use `--with-deps` on a minimal Linux runner). The [release verifier](../tools/verify_release.py) checks the manifest, native readback records, the four case meshes, lower mount sample, slice reports, kit contents and hashes of the displayed model and screenshots without CAD. Use `--manifest release/d2.7-manifest.json` or `--manifest release/d2.6-manifest.json` to verify an older release.

Automated 3D checks and screenshot captures require hardware-accelerated WebGL. Before opening a model, the launcher checks Chromium’s active renderer; listing an installed graphics card is insufficient. If it cannot verify a hardware renderer, it closes the test browser. Do not enable SwiftShader or another software renderer to make a check pass. On a machine without a suitable GPU, use `python tools/verify_release.py` for file and geometry verification or inspect the existing [static views](https://univera-llc.github.io/m1-enclosure/?render=static#stage). Neither counts as a 3D browser test.

## Check the Pages route

```sh
python tools/prepare_pages.py --output build/pages-artifact/m1-enclosure
python -m http.server 8000 --bind 127.0.0.1 --directory build/pages-artifact
```

In a second terminal run `node cad/solidcraft-m1/viewer/d28/site.mjs check http://127.0.0.1:8000/m1-enclosure/`. Use a new output directory for each build. The [deployment workflow](../.github/workflows/check.yml) checks the staged site before deploying the organization's main branch. The D2.6, D2.5, Redline and previously published download URLs remain available.

Before publishing, run `node tools/pages_gpu_check.mjs record build/pages-artifact/m1-enclosure release/d2.15-gpu-check.json` on a hardware GPU. The command starts a temporary local server at the Pages path, checks D2.15 and the archives, and records the active renderer, test suite hash and a digest of every route. The default CI runner rebuilds the artifact and **verifies that exact hardware-tested result**; it does not render 3D. A change to any staged byte or browser test invalidates the receipt. If an existing hardware GPU runner is configured via `ENCLOSURE_HOSTED_GPU_RUNNER`, CI repeats the browser tests there as well.

Pages rebuilds the [atlas page](../cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs) from its tracked model references and screenshots, and compares it with the published page before serving. The [CAD build guide](CAD-BUILD.md) describes how to regenerate the native models and engineering reports. The native render, browser probes and slices check digital geometry; they do not establish physical fit, cooling, RF or the suitability of a new power lead.
