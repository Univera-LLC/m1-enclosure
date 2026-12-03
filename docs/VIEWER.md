# Inspect and verify the enclosure

[Open D2.8](https://univera-llc.github.io/m1-enclosure/) to rotate the assembly and inspect the open case, underside and rear. The page embeds its model and four rendered fallback views. The [size comparison](https://univera-llc.github.io/m1-enclosure/compare/) uses the actual D2.8 geometry and Apple's published dimensions. The [D2.7 atlas](https://univera-llc.github.io/m1-enclosure/d2.7/) retains its own comparison, part layers, downloads and earlier archives.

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

The [CAD build guide](CAD-BUILD.md) explains how to generate a fresh engineering preview. The native render, browser probes and slices check digital geometry; they do not establish physical fit, cooling, RF or the suitability of a new power lead.
