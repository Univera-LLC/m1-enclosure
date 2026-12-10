# D2.12 interactive atlas

The page at [Enclosure Lab](https://univera-llc.github.io/m1-enclosure/) embeds the registered D2.12 assembly and 20 views of it. The [geometry report](evidence/geometry.json) relates the displayed case facets to the four downloadable STLs and records the front and inside probes for all eight openings. The [comparison drawing](../../prototype-d212/candidate/height-comparison.svg) overlays sections from the D2.11 and D2.12 STLs. The [previous atlas](https://univera-llc.github.io/m1-enclosure/d2.11/) remains available.

To rebuild the page using the checked-in model and images, from the project root:

```sh
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d212 --output build/new-d212-page
```

To replace the scene after an engineering change, use fresh directories and a complete checked CAD build. Generating the registered scene does not render, slice or print.

```sh
uv run --locked python cad/solidcraft-m1/viewer/d212/evidence/build.py --candidate build/CANDIDATE --output build/NEW-MESH
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d212 --draft --kit build/KIT --evidence build/NEW-MESH --output build/NEW-DRAFT
node cad/solidcraft-m1/viewer/d212/evidence/capture.mjs build/NEW-DRAFT build/NEW-FRAMES build/NEW-MESH/geometry.json
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d212 --kit build/KIT --evidence build/NEW-MESH --posters build/NEW-FRAMES/posters --output build/NEW-ATLAS
```

Capture uses the shared hardware GPU launcher, one job at a time. The [image receipt](evidence/posters.json) binds the frames to the assembly, optional references and geometry report. A browser without verified hardware WebGL can use the embedded stills.
