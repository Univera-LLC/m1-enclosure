# Enclosure Lab

**D2.12 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.12 in 3D](https://univera-llc.github.io/m1-enclosure/) · [Four board supports](https://univera-llc.github.io/m1-enclosure/?view=base#stage) · [Rear ports](https://univera-llc.github.io/m1-enclosure/?view=rear#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple’s case](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.11 archive](https://univera-llc.github.io/m1-enclosure/d2.11/)

The bare case is **167 × 109.91 × 32.90 mm**, 1.00 mm lower than D2.11 with the same footprint. The Mac, all four supports, both power boards and the lid move down together. All eight rear ports follow, keeping the visible PD opening centered beside the wide Ethernet opening. Choose adhesive feet separately.

A/B stand 3.10 mm above the inner floor and take short M2.5 inserts. C/D stand 5.20 mm high, with 0.30 mm below the heatsink tabs. The broad bare PCB is 5.50 mm above the floor; its lowest modeled feature clears the floor by 2.10 mm. The gap above all 23 heatsink fins stays 2.10 mm. See the [D2.11/D2.12 overlay](cad/solidcraft-m1/prototype-d212/candidate/height-comparison.svg) and [why this revision stops here](cad/solidcraft-m1/prototype-d212/README.md).

| What you need | Where to get it |
| --- | --- |
| Fit the complete enclosure | [D2.12 kit: matched parts 01–04](cad/solidcraft-m1/prototype-d212/candidate/d212-low-profile-cold-fit.zip) · [Assembly and fit guide](cad/solidcraft-m1/prototype-d212/FIT-FIRST.md) |
| Inspect or edit the assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d212/candidate/d212-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d212/candidate/d212-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d212/candidate/d212-printable.step) |
| Check the CAD or displayed parts | [Geometry and clearances](cad/solidcraft-m1/prototype-d212/candidate/fit-validation.json) · [Atlas evidence](cad/solidcraft-m1/viewer/d212/evidence/geometry.json) · [Release file hashes](release/d2.12-manifest.json) |

Use the D2.12 saddle (01), panel (02) and base (03) together. The lid (04) is identical to D2.11. The first unpowered fit is on the finished enclosure; 00 and 06 are optional. Actual clearances, screw engagement, wiring, cooling and wireless performance remain unmeasured.

Run `python tools/verify_release.py` to check the release offline. See [CAD tools](docs/CAD-BUILD.md), [viewer checks](docs/VIEWER.md) and [contributing](CONTRIBUTING.md). Previous releases: [D2.11](release/d2.11-manifest.json), [D2.10](release/d2.10-manifest.json), [D2.9](release/d2.9-manifest.json), [D2.8 M2.5](release/d2.8-m25-atlas-manifest.json), [original D2.8](release/d2.8-manifest.json), [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
