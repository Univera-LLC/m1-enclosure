# D2.13 interactive atlas

The page at [Enclosure Lab](https://univera-llc.github.io/m1-enclosure/) embeds the registered D2.13 assembly and 20 views of it. The [geometry report](evidence/geometry.json) relates the displayed case facets to the four downloadable STLs and records the front and inside probes for all eight openings. The [comparison drawing](../../prototype-d213/candidate/rear-channels.svg) compares the rear channels to the D2.12 shelf. The [previous atlas](https://univera-llc.github.io/m1-enclosure/d2.12/) remains available.

To rebuild the page using the checked-in model and images, from the project root:

```sh
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d213 --output build/new-d213-page
```

To replace the scene after an engineering change, use fresh directories and a complete checked CAD build. Generating the registered scene does not render, slice or print.

```sh
uv run --locked python cad/solidcraft-m1/viewer/d213/evidence/build.py --candidate build/CANDIDATE --output build/NEW-MESH
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d213 --draft --kit build/KIT --evidence build/NEW-MESH --output build/NEW-DRAFT
node cad/solidcraft-m1/viewer/d213/evidence/capture.mjs build/NEW-DRAFT build/NEW-FRAMES build/NEW-MESH/geometry.json
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d213 --kit build/KIT --evidence build/NEW-MESH --posters build/NEW-FRAMES/posters --output build/NEW-ATLAS
```

Capture uses the shared hardware GPU launcher, one job at a time. The [image receipt](evidence/posters.json) binds the frames to the assembly, optional references and geometry report. A browser without verified hardware WebGL can use the embedded stills.
