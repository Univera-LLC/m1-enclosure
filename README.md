# Enclosure Lab

**D2.11 · compact enclosure for Mac mini (M1, 2020) · Univera LLC**

[Explore D2.11 in 3D](https://univera-llc.github.io/m1-enclosure/) · [PD alignment and carrier changes](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [Look under the lid](https://univera-llc.github.io/m1-enclosure/?view=inside#stage) · [Screenshots](https://univera-llc.github.io/m1-enclosure/#gallery) · [Compare with Apple’s case](https://univera-llc.github.io/m1-enclosure/compare/) · [D2.10 archive](https://univera-llc.github.io/m1-enclosure/d2.10/)

D2.11 lowers the vertical USB-C power input by **1.06 mm** so its visible opening is centered beside the main Ethernet opening. In D2.9 the PD center sat 0.44 mm below that line; in D2.10 it was 1.06 mm above. The PD and step-down boards, socket, saddle seats and lid retainers now match the revised rear panel. The Mac ports and floor stay in their D2.10 positions. The bare case remains **167 × 109.91 × 33.90 mm**; choose adhesive feet separately.

The two M2.5 mounting seats stand 4.10 mm above the inner floor; the two unthreaded supports stand 6.20 mm high. The modeled board clears the floor by 3.10 mm at its lowest component. All 23 heatsink crests retain 2.10 mm of clearance under the lid.

| What you need | Where to get it |
| --- | --- |
| Print for an unpowered fit | [D2.11 cold-fit kit: four case parts plus the M2.5 gauge and sample](cad/solidcraft-m1/prototype-d211/published/d211-pd-cold-fit.zip) · [Fit instructions](cad/solidcraft-m1/prototype-d211/FIT-FIRST.md) |
| Check the mounts | [M2.5 post drawings and close-ups](https://univera-llc.github.io/m1-enclosure/#mount-trial) · [20 mm calibration cube](cad/solidcraft-m1/calibration/calibration-cube-20mm.stl) |
| Inspect or edit the assembly | [SolidCraft workbench](cad/solidcraft-m1/prototype-d211/published/d211-workbench.sc) · [Assembly STEP](cad/solidcraft-m1/prototype-d211/published/d211-assembly.step) · [Printable STEP](cad/solidcraft-m1/prototype-d211/published/d211-printable.step) |
| Check what was verified | [Fit measurements from CAD](cad/solidcraft-m1/prototype-d211/published/fit-validation.json) · [Slicer results](cad/solidcraft-m1/prototype-d211/published/slice-checks.json) · [Published file hashes](release/d2.11-manifest.json) |

Use the matching D2.11 power saddle, rear panel and lid with the D2.10/D2.11 base. Check your PD plug in both orientations with Ethernet connected. Try the gauge and two-post sample with the actual brass inserts and original screws before printing the complete case. Check the loaded carrier, the new wire route throughout insertion, and the Ethernet latch with the selected feet fitted. Physical fit, closed-case cooling, powered operation and wireless performance have not been tested for this trial.

Run `python tools/verify_release.py` to check the release offline. See [CAD tools](docs/CAD-BUILD.md), [viewer and browser checks](docs/VIEWER.md) and [contributing](CONTRIBUTING.md). Previous releases: [D2.10 lower enclosure](release/d2.10-manifest.json), [D2.9 compact trial](release/d2.9-manifest.json), [D2.8 M2.5](release/d2.8-m25-atlas-manifest.json), [original D2.8](release/d2.8-manifest.json), [D2.7](release/d2.7-manifest.json) and [D2.6](release/d2.6-manifest.json).

## Use and attribution

You can print your own case, adapt the design and share it free of charge under the [noncommercial project license](LICENSE). **Selling kits or cases, paid printing (even at cost) and other commercial uses require separate prior written permission from Univera LLC.** The logic-board and other third-party references retain their own [attribution and license terms](THIRD_PARTY.md).

Mac and Mac mini are trademarks of Apple Inc. Their use here identifies the intended hardware. Enclosure Lab is an independent project and is not affiliated with, sponsored by or endorsed by Apple.
