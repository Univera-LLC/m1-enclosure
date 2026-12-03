# D2.9 compact cold-fit trial

This trial brings the sidewall beside the USB-C PD / Mini-560 assembly closer to the carrier, advances the wall beside the Mac's internal power connection, and lowers the roof. The shield openings, logic board, power modules and M2.5 board-mount seats stay in the D2.8 coordinate system (mm; +Y toward rear I/O, +Z upward). The bottom of the shell is Z=6 in that frame. Adhesive feet are selected separately and are excluded from all D2.9 dimensions; placement on a table is not verified.

Open the [D2.9 interactive atlas](https://univera-llc.github.io/m1-enclosure/) to inspect the assembly, screenshots and size comparison. The [D2.8 atlas](https://univera-llc.github.io/m1-enclosure/d2.8/) retains the previous design and downloads. Use the matching **D2.9 rear panel, base and lid** from the [cold-fit kit](published/d29-compact-cold-fit.zip). The power carrier is unchanged. The 00/06 samples in the kit are the previous M2.5 gauge and two-post strip, included to test the same mount interface. See [FIT-FIRST](FIT-FIRST.md) before printing. Neither a digital clearance nor a slicer pass proves physical fit or cooling.

The final trial is **167 × 109.91 × 35.4 mm without feet**, compared with 170 × 111.91 × 36 mm on the same basis. The sidewall moved 3 mm, the wall by the internal power socket moved 2 mm and the roof dropped 0.6 mm. The new left lid post has a 0.70 mm recess below the screw: the seated PD component envelope clears it by 1.25 mm, but still passes within 0.55 mm of its full-width top during insertion. The remaining gap above all 23 heatsink fins is 2.10 mm. Neither the actual power lead nor the owner's feet are modeled.

The [published files](published/) include the native SolidCraft assembly, both STEP files, the print kit and the digital checks for this revision. To reproduce the candidate from the project root, install the [pinned CAD and viewer dependencies](../../../docs/CAD-BUILD.md). D2.9 reads the committed D2.8 geometry and mount trial. Supply a **fresh** candidate directory under `build`:

```powershell
$trial = 'build/d29-compact-rebuild'
$review = "${trial}-review"
uv run --locked python cad/solidcraft-m1/prototype-d29/build_d29.py --output $trial
uv run --locked python cad/solidcraft-m1/prototype-d29/check_trial.py $trial
python cad/solidcraft-m1/prototype-d29/pack_fit.py $trial
uv run --locked python cad/solidcraft-m1/prototype-d29/review.py --cad $trial --output $review
node cad/solidcraft-m1/prototype-d29/build_review.mjs $trial $review
```

Open `index.html` in the review directory for the measured plan and section, print files, STEP and native SolidCraft. Its optional 3D view loads the native candidate geometry, checks the actual hardware WebGL renderer before drawing and has no software-rendering mode. The geometry and slice checks do not render images. Dimensions and remaining fit checks are recorded in `fit-validation.json`; `print/slice-checks.json` binds the toolpaths to the STLs by SHA-256.

[Credits](CREDITS.txt) · [Project license](../../../LICENSE) · [Independent terms](../../../THIRD_PARTY.md)
