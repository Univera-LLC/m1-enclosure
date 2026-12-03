# Enclosure Lab

**D2.9 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.9 in 3D](https://univera-llc.github.io/m1-enclosure/) · [What changed since D2.8](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [Look under the lid](https://univera-llc.github.io/m1-enclosure/?view=inside#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple’s case](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.8 archive](https://univera-llc.github.io/m1-enclosure/d2.8/)

D2.9 trial 02 measures **167 × 109.91 × 35.4 mm without feet**. Against the bare D2.8 shell (170 × 111.91 × 36 mm), the wall by the USB-C power modules moves in 3 mm, the wall by the internal power connector moves in 2 mm and the roof drops 0.6 mm. Choose adhesive feet separately. The front has no button opening. The board, heatsink, port positions and M2.5 mounting seats stay in their D2.8 positions.

The carrier clears the flat sidewall by 1.45 mm in CAD. A local recess gives the seated PD components 1.25 mm at the lid post, but only 0.55 mm during insertion. The roof clears all 23 heatsink fins by 2.10 mm. The gap at the bare internal power socket is 5.95 mm seated and 3.85 mm during insertion; the replacement lead and solder joints have not been measured.

| What you need | Where to get it |
| --- | --- |
| Print for an unpowered fit | [D2.9 cold-fit kit: four case parts plus the M2.5 gauge and sample](cad/solidcraft-m1/prototype-d29/published/d29-compact-cold-fit.zip) · [Fit instructions](cad/solidcraft-m1/prototype-d29/FIT-FIRST.md) |
| Check the mounts | [M2.5 post drawings and close-ups](https://univera-llc.github.io/m1-enclosure/#mount-trial) · [20 mm calibration cube](cad/solidcraft-m1/calibration/calibration-cube-20mm.stl) |
| Inspect or edit the assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d29/published/d29-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d29/published/d29-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d29/published/d29-printable.step) |
| Check what was verified | [Fit measurements from CAD](cad/solidcraft-m1/prototype-d29/published/fit-validation.json) · [Slicer results](cad/solidcraft-m1/prototype-d29/published/slice-checks.json) · [Published file hashes](release/d2.9-manifest.json) |

Use the matching D2.9 base, rear panel and lid. Try the gauge and two-post sample with the actual brass inserts and original screws before printing the complete case. Check the loaded carrier, the new wire route throughout insertion, and the Ethernet latch with the selected feet fitted. Physical fit, closed-case cooling, powered operation and wireless performance have not been tested for this trial.

Run `python tools/verify_release.py` to check the release offline. See [CAD tools](docs/CAD-BUILD.md), [viewer and browser checks](docs/VIEWER.md) and [contributing](CONTRIBUTING.md). Previous releases: [D2.8 M2.5](release/d2.8-m25-atlas-manifest.json), [original D2.8](release/d2.8-manifest.json), [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
