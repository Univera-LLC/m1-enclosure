# D2.12 · lower board, unchanged footprint

[Compare D2.11 and D2.12](candidate/height-comparison.svg) · [Print kit for an unpowered fit](candidate/d212-low-profile-cold-fit.zip) · [Fit guide](FIT-FIRST.md) · [Assembly STEP](candidate/d212-assembly.step) · [Native workbench](candidate/d212-workbench.sc)

D2.12 lowers the board, its four supports, the rear connector field including PD, and the lid by **1.00 mm**. The [current interactive atlas](https://univera-llc.github.io/m1-enclosure/) shows these same parts; the [previous atlas](https://univera-llc.github.io/m1-enclosure/d2.11/) preserves D2.11. For the first unpowered fit use the complete 01–04 set. The 01 saddle, 02 panel and 03 base belong together; the lid (04) and optional insert gauge (00) are byte-identical to D2.11. Sample 06 is optional and specific to D2.12.

| What was compared (mm) | D2.11 | D2.12 |
| --- | ---: | ---: |
| Case without feet | 167 × 109.91 × 33.90 | 167 × 109.91 × 32.90 |
| Broad underside of the bare PCB above the solid inner floor | 6.50 | 5.50 |
| Two M2.5 mounting ring seats A/B above the floor | 4.10 | 3.10 |
| Two unthreaded supports C/D above the floor | 6.20 | 5.20 |
| Air between C/D and the heatsink tabs | 0.30 | 0.30 |
| Lowest modeled board feature above the solid floor | 3.10 | 2.10 |
| Air above the 23 heatsink fins | 2.10 | 2.10 |
| Depth of the M2.5 trial pilot / material under it | 4.10 / 2.40 | 3.70 / 1.80 |
| Center of both visible PD and main Ethernet apertures (registered Z) | 21.04 | 20.04 |

**Why stop here?** The owner estimates about 4 mm between the original board and floor. Measured from the broad laminate face in this SOURCE reference, reaching 4.00 would take a **2.50 mm** drop. Carrying the same assembly down that far would leave **0.60 mm** below its lowest modeled feature and A/B only **1.60 mm** tall. With 1.80 of material left below the bore there would be only 2.20 of pocket depth for a 2.50 insert. OEM measurement point, component variation, actual screw lengths, cable grip and print tolerances are not confirmed. A lower shell is not necessarily a lower installation: the illustrative Ethernet release finger would need 1 mm more clearance under the case; the owner chooses the feet.

**What else moved?** The PD and Mini-560 seats were shortened while the carrier pads remain on the floor. A local relief and a shorter forward peg leave **0.59 mm** below the Mini-560 between its bearing surfaces. The lower antenna guides follow the board where needed. The released lid can sit one millimetre lower with its existing positive stops. The registered Mac reference and native power parts move rigidly; the springs, connectors and PCBs were not scaled.

**Evidence.** [CAD readback](candidate/cad-validation.json), [printed-geometry fit and installation checks](candidate/fit-validation.json), [slicer results](candidate/slice-checks.json) and [two-post sample](candidate/sample-checks.json). Registered dimensions are in mm, +Y rear, +Z up, outer base Z6. SOURCE: frozen D2.11 geometry and Mac reference. DOCUMENTED: catalog insert lengths. ASSUMED: 0.25 insert recess, illustrative plug/finger gauges and approximate OEM gap as a comparison input. No new MEASURED datum from an assembled D2.12. Historical antenna 13 overlaps the board reference at its mounting end in both revisions; this is not a measured interference or RF test. Fit the real antenna tabs and coax without tension.

Rebuild into a new folder: `./project.ps1 build -OutputPath build/d212-first`. See [CAD tools](../../../docs/CAD-BUILD.md), [credits](CREDITS.txt) and [separate source terms](THIRD_PARTY.md).
