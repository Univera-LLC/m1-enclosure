# Enclosure Lab

**D2.13 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.13 in 3D](https://univera-llc.github.io/m1-enclosure/) · [Rear channel sections](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [Four board supports](https://univera-llc.github.io/m1-enclosure/?view=base#stage) · [Rear ports](https://univera-llc.github.io/m1-enclosure/?view=rear#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple’s case](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.12 archive](https://univera-llc.github.io/m1-enclosure/d2.12/)

D2.13 adds channels along the long edges of the rear panel to limit movement in both directions. The bare case remains **167 × 109.91 × 32.90 mm**. All eight ports stay in place. See the [D2.12 and D2.13 sections](cad/solidcraft-m1/prototype-d213/candidate/rear-channels.svg) and [fit checks](cad/solidcraft-m1/prototype-d213/README.md).

A/B stand 3.10 mm above the inner floor and take short M2.5 inserts. C/D stand 5.20 mm high, with 0.30 mm below the heatsink tabs. The broad bare PCB is 5.50 mm above the floor; its lowest modeled feature clears the floor by 2.10 mm. The gap above all 23 heatsink fins stays 2.10 mm.

| What you need | Where to get it |
| --- | --- |
| Fit the complete enclosure | [D2.13 kit: matched parts 01–04](cad/solidcraft-m1/prototype-d213/candidate/d213-rear-channels.zip) · [Assembly and fit guide](cad/solidcraft-m1/prototype-d213/FIT-FIRST.md) |
| Inspect or edit the assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d213/candidate/d213-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d213/candidate/d213-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d213/candidate/d213-printable.step) |
| Check the CAD or displayed parts | [Geometry and clearances](cad/solidcraft-m1/prototype-d213/candidate/fit-validation.json) · [Atlas evidence](cad/solidcraft-m1/viewer/d213/evidence/geometry.json) · [Release file hashes](release/d2.13-manifest.json) |

Reuse the D2.12 saddle (01) and panel (02) with the D2.13 base (03) and lid (04). Check the movement of the panel with power disconnected before and after seating the lid. Printed fit, flex, cooling and wireless performance remain unmeasured.

Run `python tools/verify_release.py` to check the release offline. See [CAD tools](docs/CAD-BUILD.md), [viewer checks](docs/VIEWER.md) and [contributing](CONTRIBUTING.md). Archives include [D2.12](release/d2.12-manifest.json), [D2.11](release/d2.11-manifest.json), [D2.10](release/d2.10-manifest.json), [D2.9](release/d2.9-manifest.json), [D2.8 M2.5](release/d2.8-m25-atlas-manifest.json), [original D2.8](release/d2.8-manifest.json), [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
