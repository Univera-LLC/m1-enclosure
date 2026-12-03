# Enclosure Lab

**D2.8 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.8 in 3D](https://univera-llc.github.io/m1-enclosure/) · [Look under the lid](https://univera-llc.github.io/m1-enclosure/?view=inside#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple's enclosure](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.7 archive](https://univera-llc.github.io/m1-enclosure/d2.7/)

The main atlas shows the [M2.5 trial base](https://univera-llc.github.io/m1-enclosure/#mount-trial). The two board posts by the internal power socket have 7 mm feet, down from 8.6 mm, and retain their original seating height. They now have 3.2 mm blind pilot holes for trials with the original screws and brass inserts. Start with the [three-part trial kit and instructions](https://univera-llc.github.io/m1-enclosure/downloads/d2.8/m25-trial/board-M25-trial.zip): try the three hole sizes on the gauge, then the two-post strip before printing the full base. Screw fit and insert retention have not been tested on hardware. The four heatsink clamp positions and lid fastenings are unchanged. The [original D2.8 atlas](https://univera-llc.github.io/m1-enclosure/d2.8-original.html?view=base) and its original kits remain available.

D2.8 measures **170 × 111.91 × 39 mm** with its 3 mm feet. Compared with D2.7, the wall facing the board's internal power connection is 8 mm closer and the roof is 4 mm lower relative to the board. The resulting case is 7 mm lower overall, still 3 mm taller than Apple's 36 mm Mac mini. The front has low air intakes and no button opening, blank or fasteners. The original board and heatsink are retained.

The compact layout calls for a **rerouted internal power lead**. The old straight harness is absent from the model; its replacement has not been measured or fitted. D2.8 is a digital prototype for unpowered assembly checks. The nominal 2.7 mm clearance above the heatsink is a CAD result; closed-case cooling, powered operation, physical fit and wireless performance remain untested.

| What you need | Where to get it |
| --- | --- |
| Check the scale | [20 mm calibration cube](cad/solidcraft-m1/calibration/calibration-cube-20mm.stl) |
| Try the new board mounts | [M2.5 fit guide](cad/solidcraft-m1/prototype-d28/m25-trial/FIT-FIRST.md) · [Trial base STEP](cad/solidcraft-m1/prototype-d28/m25-trial/base-M25-trial.step) |
| Try the original D2.8 interfaces | [Five-piece first-fit kit](cad/solidcraft-m1/prototype-d28/d2.8-first-fit.zip) · [Fit instructions (Українська)](cad/solidcraft-m1/prototype-d28/FIT-FIRST.md) |
| Print the original case for a cold fit | [Four-part kit: carrier, rear panel, base and lid](cad/solidcraft-m1/prototype-d28/d2.8-cold-fit-kit.zip) · [Individual downloads on Pages](https://univera-llc.github.io/m1-enclosure/#downloads) |
| Inspect or modify the original assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d28/d28-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d28/d28-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d28/d28-printable.step) |
| See what was checked | [Trial report](cad/solidcraft-m1/prototype-d28/m25-trial/checks.json) · [Current atlas and download hashes](release/d2.8-m25-atlas-manifest.json) · [Original D2.8 engineering receipt](release/d2.8-manifest.json) |

Start with the cube and small fit kit. Keep the board unpowered. Check the rear panel on the bare board, including the metal shield between the Thunderbolt sockets. In the complete enclosure, try removing Ethernet with USB-C PD inserted and the case resting on its feet. Check the new wire route through the whole installation and removal motion before fitting the lid.

`python tools/verify_release.py` checks the files and kits in the current release. For local builds see [CAD tools](docs/CAD-BUILD.md), [viewer and browser checks](docs/VIEWER.md) and the [contributor guide](CONTRIBUTING.md). Earlier releases: [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
