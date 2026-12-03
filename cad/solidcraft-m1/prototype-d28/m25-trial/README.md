# D2.8 · M2.5 board-mount trial

This variant replaces the two stepped feet under the Mac board mounting rings with straight Ø7 mm bosses. The foot previously measured Ø8.6 mm; the Ø7 mm bearing surface stays at Z=14.00 in the registered assembly. Each boss has a **trial** Ø3.2 mm, 5.13 mm deep blind bore. The original M2.5 screw length, bearing surface and fit remain unmeasured. The two anti-tip rests close to the rear ports and the lid fastenings are unchanged.

Start with the [gauge and fitting sequence (Українська)](FIT-FIRST.md). The [axis diagram](axes.svg) distinguishes the two board mountings from the four heatsink clamp positions. The [section](mount-section.svg) shows the revised foot, the two insert envelopes and the gauge markings. No physical test is claimed.

The [print kit](board-M25-trial.zip) contains the six-hole gauge, the two-boss test strip, the full trial base, both drawings, instructions, credits, license notices and the [digital checks](checks.json). The STEP and native SolidCraft files contain the revised base only. The complete original D2.8 CAD, board, original kits and reports remain in the parent directory. The enclosure dimensions, lid, board seating height and port locations are unchanged.

To verify the distributed kit using Python alone, run `python cad/solidcraft-m1/prototype-d28/m25-trial/pack_trial.py --verify` from the repository root. The verifier rebuilds it in memory and compares the exact bytes with the shipped archive.

To reproduce the geometry, install the pinned [CAD toolchain](../../../../docs/CAD-BUILD.md) at the repository root, then run:

```powershell
uv run --locked python cad/solidcraft-m1/prototype-d28/m25-trial/build_trial.py --output build/m25-trial-new
```

Use a new directory under `build/`. The default reproduces the registered Ø3.2 version and slices its three STLs. After measuring a real printed gauge, `--pilot 3.1` or `--pilot 3.3` can generate a separate local variant. Those two alternatives do not package the Ø3.2 publication guide as their own. The STEP datum and the SC use assembly coordinates in millimetres; the STL meshes use the supplied bed orientation. The native rebuild reopens both CAD files and checks the outside of both edited stations against the released base.
