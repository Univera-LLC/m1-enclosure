# Enclosure Lab

**D2.10 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.10 in 3D](https://univera-llc.github.io/m1-enclosure/) · [What changed since D2.9](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [Look under the lid](https://univera-llc.github.io/m1-enclosure/?view=inside#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple’s case](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.9 archive](https://univera-llc.github.io/m1-enclosure/d2.9/)

D2.10 measures **167 × 109.91 × 33.90 mm without feet**, 1.50 mm lower than D2.9 on the same footprint. The Mac board, its four supports, seven rear port openings and the lid move down together. The separate USB-C PD input and its carrier stay at their previous height. The front has no button opening; choose adhesive feet separately.

The two M2.5 mounting seats stand 4.10 mm above the inner floor; the two unthreaded supports stand 6.20 mm high. The modeled board clears the floor by 3.10 mm at its lowest component. All 23 heatsink crests retain 2.10 mm of clearance under the lid.

| What you need | Where to get it |
| --- | --- |
| Print for an unpowered fit | [D2.10 cold-fit kit: four case parts plus the M2.5 gauge and sample](cad/solidcraft-m1/prototype-d210/published/d210-lower-cold-fit.zip) · [Fit instructions](cad/solidcraft-m1/prototype-d210/FIT-FIRST.md) |
| Check the mounts | [M2.5 post drawings and close-ups](https://univera-llc.github.io/m1-enclosure/#mount-trial) · [20 mm calibration cube](cad/solidcraft-m1/calibration/calibration-cube-20mm.stl) |
| Inspect or edit the assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d210/published/d210-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d210/published/d210-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d210/published/d210-printable.step) |
| Check what was verified | [Fit measurements from CAD](cad/solidcraft-m1/prototype-d210/published/fit-validation.json) · [Slicer results](cad/solidcraft-m1/prototype-d210/published/slice-checks.json) · [Published file hashes](release/d2.10-manifest.json) |

Use the matching D2.10 base, rear panel and lid. Try the gauge and two-post sample with the actual brass inserts and original screws before printing the complete case. Check the loaded carrier, the new wire route throughout insertion, and the Ethernet latch with the selected feet fitted. Physical fit, closed-case cooling, powered operation and wireless performance have not been tested for this trial.

Run `python tools/verify_release.py` to check the release offline. See [CAD tools](docs/CAD-BUILD.md), [viewer and browser checks](docs/VIEWER.md) and [contributing](CONTRIBUTING.md). Previous releases: [D2.9 compact trial](release/d2.9-manifest.json), [D2.8 M2.5](release/d2.8-m25-atlas-manifest.json), [original D2.8](release/d2.8-manifest.json), [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
