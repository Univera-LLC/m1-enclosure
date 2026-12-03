# D2.11 · aligned USB-C power input

The vertical USB-C PD opening is lowered **1.06 mm** relative to D2.10. Its visible center is now Z21.04 mm, even with the main Ethernet opening immediately beside it (the latch recess is excluded). In D2.9 the PD center was 0.44 mm below that line; in D2.10 it was 1.06 mm above. The physical PD axis is at Z21.14 mm. Coordinates use the original board frame, +Y toward the rear and +Z upward, in mm.

Both power boards, the socket and their seating and retention features move together; the floor, carrier locating pegs and Mac assembly stay in place. The bare envelope remains **167 × 109.91 × 33.90 mm**. Use the D2.11 power saddle, rear panel and lid together on the D2.10/D2.11 base.

[Interactive atlas](https://univera-llc.github.io/m1-enclosure/) · [Fit instructions](FIT-FIRST.md) · [Published kit and CAD](published/) · [Build guide](../../../docs/CAD-BUILD.md) · [Credits](CREDITS.txt) · [License](../../../LICENSE) · [Separate source terms](THIRD_PARTY.md)

Use a new directory: `./project.ps1 build -OutputPath build/d211-first`. The power boards, socket, cable and finger clearance require an unpowered trial with actual hardware. No thermal, power, RF or physical fit approval is implied.
