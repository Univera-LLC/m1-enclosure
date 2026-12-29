# D2.13 · Rear panel channels

Local trial for unpowered fitting. Use 03 base and 04 lid from this trial with the unchanged D2.12 saddle 01 and rear panel 02. Owners of D2.12 can reuse 01 and 02. Keep the supplied bed orientations and print at 100%. No preliminary sample is needed.

1. Disconnect all power and cables. With the board and power assembly out, slide 02 down both side guides of 03. Align the long lower edge with the flared channel. Stop if the edge binds or bows. Check for first-layer flare, debris and local gaps before applying any force.
2. Check the empty shell first. Lower 04 vertically so both walls straddle 02. It should reach the rim without screw pressure. Compare movement at the center near HDMI with the lid open and closed. Check both directions, record the actual panel thickness, channel widths and any contact. Gaps near Ethernet, audio, the positioning pads and antenna are intentional.
3. Remove 04. Lower the board slightly forward, move it 2.10 mm rearward and seat it on A/B. Use short M2.5 inserts (2.5 mm long, 3.5 mm OD) and check the original screw lengths against the 3.70 mm blind bore and actual stack. Stop if the board rocks, a screw bottoms or a connector carries load. Check the antenna tab, coax and power lead. Fit the loaded saddle and lid without forcing the stops.
4. Check all plug shoulders, both orientations of USB-C with Ethernet connected, release of the Ethernet latch and clearance at the audio jack. Remove the board and carrier before lifting 02 out. Record any rubbing or flex. No powered, thermal or radio acceptance.

SOURCE D2.12 registration in mm, +Y rear, +Z up. ASSUMED face clearance 0.18 per side in straight channel sections. Lower width 2.76 for the 2.40 edge, upper width 2.96 for the 2.60 field. The topmost 0.35 of the panel steps back to 2.40. Actual printed fit and stiffness remain unmeasured.

Rebuild with the Windows tools in docs/CAD-BUILD.md from the repository root. Choose a fresh directory each time.

    uv run --locked python cad/solidcraft-m1/prototype-d213/build_d213.py --output build/d213-trial
    uv run --locked python cad/solidcraft-m1/prototype-d213/finish.py build/d213-trial
