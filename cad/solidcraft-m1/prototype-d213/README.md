# D2.13 · Rear panel channels

[Inspect the channels](https://univera-llc.github.io/m1-enclosure/#compact-fit) · [STL cross sections](candidate/rear-channels.svg) · [Unpowered fit kit](candidate/d213-rear-channels.zip) · [Fit instructions](FIT-FIRST.md) · [CAD readback](candidate/cad-validation.json) · [Fit report](candidate/fit-validation.json)

The D2.12 shelf supported the bottom edge vertically. The new base (03) and lid (04) flank the panel in both directions along its long edges. Tapered entrances guide it into place. Gaps preserve Ethernet latch access, audio clearance, the antenna envelope and existing stops. Reuse the D2.12 panel (02) and power saddle (01). All part envelopes and the eight port locations are unchanged.

| Section at X = 0, mm | Panel thickness | Channel width | Edge engagement |
| --- | ---: | ---: | ---: |
| Lower | 2.40 | 2.76 | 2.10 |
| Upper | 2.60 | 2.96 | 1.60 |

SOURCE D2.12 coordinates in millimetres, +Y rear and +Z up. ASSUMED clearance of 0.18 mm per face at the straight sections. An isolated 40 mm strip at each edge clears the channel at ±0.17 mm and intersects the wall at ±0.20 mm. This geometric check excludes the end stops. Printed fit and deflection under load remain unmeasured.

[Rebuild on Windows](../../../docs/CAD-BUILD.md) into a fresh directory. See the [credits](CREDITS.txt) and [independent notices](THIRD_PARTY.md).
