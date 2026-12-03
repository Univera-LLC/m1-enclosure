# D2.10 interactive atlas

The atlas uses the registered four print meshes, translated Mac reference, fixed commercial power modules, and four nominal lid screws from the D2.10 candidate. Seven Mac openings and witnesses move with the Mac, while the separate PD IN and the lower carrier datums remain fixed. The preceding D2.9 and D2.8 homepages remain reproducible with their existing build switches.

From the project root, with the CAD dependencies and viewer npm packages installed, use a new destination for each step:

```text
uv run --locked python cad/solidcraft-m1/prototype-d210/pack_fit.py build/CANDIDATE --publish-to build/NEW-KIT
uv run --locked python cad/solidcraft-m1/viewer/d210/evidence/build.py --candidate build/CANDIDATE --output build/NEW-MESH
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d210 --draft --kit build/NEW-KIT --evidence build/NEW-MESH --output build/NEW-DRAFT
node cad/solidcraft-m1/viewer/d210/evidence/capture.mjs build/NEW-DRAFT build/NEW-POSTERS build/NEW-MESH/geometry.json
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d210 --kit build/NEW-KIT --evidence build/NEW-MESH --posters build/NEW-POSTERS/posters --output build/NEW-ATLAS
```

The capture reads the reviewed geometry receipt beside the capture script by default; supply `build/NEW-MESH/geometry.json` as its third argument to capture a newly produced candidate. The standalone atlas defaults to the published kit in `prototype-d210/published`; `--kit` accepts a separately staged, equivalent kit. The image receipt binds the individual WebP hashes, hardware GPU identification and geometry hashes. The launcher refuses software or unknown GPU drivers before any 3D scene is opened.
