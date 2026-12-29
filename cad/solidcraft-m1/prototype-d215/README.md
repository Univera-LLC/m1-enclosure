# D2.15 · Exterior rear lips

[Explore the rear panel](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [Audio relief](https://univera-llc.github.io/m1-enclosure/?view=rear&port=audio#stage) · [STL sections](candidate/rear-lips.svg) · [Unpowered fit kit](candidate/d215-rear-lips.zip) · [Fit guide](FIT-FIRST.md) · [CAD](candidate/cad-validation.json) · [Fit checks](candidate/fit-validation.json)

The base and lid retain the rear panel from the outside. Reuse the D2.12 or D2.13 saddle (01) and panel (02). Install the new base (03) and lid (04) together. All eight ports and the 167 × 109.91 × 32.90 mm bare enclosure keep their D2.12 registration.

| Part | Span, mm | Panel overlap, mm | Detail |
| --- | ---: | ---: | --- |
| 03 | 156.20 | 0.80 | Full-length bevel with 0.10 mm clearance to the example Ethernet release tab |
| 04 | 155.48 | 0.80 | One R4.80 circular relief centered on the jack axis at X41.30, Z29.60 |

SOURCE D2.12 coordinates in millimetres, +Y rear and +Z up. ASSUMED face gap 0.18 mm. The STL check displaces an isolated panel strip outward. It clears at 0.17 mm and intersects the lip at 0.20 mm. The 9.1 mm plug collar has about 0.24 mm clearance in the mesh. A wider 11.4 mm example interferes. Print tolerances, actual plugs, panel motion and deflection under load remain untested.

[Rebuild on Windows](../../../docs/CAD-BUILD.md) into a new directory. See the [credits](CREDITS.txt) and [independent notices](THIRD_PARTY.md).
