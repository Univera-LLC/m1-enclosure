# D2.11 interactive atlas

The four registered print meshes, the two commercial PCBs, component and solder envelopes, USB-C shell and dielectric tongue all come from the checked D2.11 candidate. Its 17 illustrative surface details follow their respective PCBs down 1.06 mm. Labels use the new surfaces. The Mac and optional alternative PCB v1 keep their D2.10 datums. The measured center of the PD aperture is Z21.04; the axis of the USB-C hardware is Z21.14. The reference for visual alignment is the wide Ethernet opening, excluding its narrow latch notch.

Use the project-root CAD environment and viewer npm dependencies. For a new candidate and separately staged kit, use fresh directories at every step:

```text
uv run --locked python cad/solidcraft-m1/prototype-d211/pack_fit.py build/CANDIDATE --publish-to build/KIT
uv run --locked python cad/solidcraft-m1/viewer/d211/evidence/build.py --candidate build/CANDIDATE --output build/NEW-MESH
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d211 --draft --kit build/KIT --evidence build/NEW-MESH --output build/NEW-DRAFT
node cad/solidcraft-m1/viewer/d211/evidence/capture.mjs build/NEW-DRAFT build/NEW-POSTERS build/NEW-MESH/geometry.json
node cad/solidcraft-m1/viewer/d28/atlas-page/build.mjs --d211 --kit build/KIT --evidence build/NEW-MESH --posters build/NEW-POSTERS/posters --output build/NEW-ATLAS
```

Captures run sequentially in the shared hardware-checked browser. Its receipt records the active GPU and binds each of the 20 WebP images to the displayed assembly, sections, and report. With no hardware acceleration the live D2.11 atlas offers still images. The archived D2.10, D2.9 and D2.8 editions keep their own geometry, text and frames.
