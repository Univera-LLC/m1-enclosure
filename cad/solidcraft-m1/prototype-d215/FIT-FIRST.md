# D2.15 · External panel lips

Local trial for unpowered fitting. Use 03 base and 04 lid from this trial with the unchanged D2.12 saddle 01 and rear panel 02. Owners of D2.12 or D2.13 can reuse 01 and 02. Keep the supplied bed orientations and print at 100%. No preliminary sample is needed.

1. Disconnect all power and cables. With the board and power assembly out, slide 02 down both side guides of 03. Seat the panel behind the straight exterior lip. Stop if the edge binds or bows. Check for debris and first-layer flare.
2. Lower 04 vertically. The upper exterior lip should sit outside the panel without screw pressure. Check for rocking, then compare outward movement near HDMI with and without the lid. Do not load the connectors to hold the panel.
3. Remove 04. Lower the board slightly forward, move it 2.10 mm rearward and seat it on A/B. Use short M2.5 inserts (2.5 mm long, 3.5 mm OD) and check the original screw lengths against the 3.70 mm blind bore and actual stack. Stop if the board rocks, a screw bottoms or a connector carries load. Check the antenna tab, coax and power lead. Fit the loaded saddle and lid without forcing the stops.
4. Check all plug shoulders, both orientations of USB-C with Ethernet connected, release of the Ethernet latch and clearance at the audio jack. Remove the board and carrier before lifting 02 out. Record any rubbing or flex. No powered, thermal or radio acceptance.

SOURCE D2.12 registration in mm, +Y rear, +Z up. Both external lips overlap the panel by 0.80. ASSUMED face gap 0.18. The lower lip is beveled along its full length to clear the example Ethernet release tab by 0.10. Check release with a real cable. The upper lip has a single R4.80 relief concentric with the jack axis. At the modeled seating depth a 9.1 mm collar has nominal radial clearance of 0.25. An 11.4 mm collar interferes. Do not force a plug. No physical validation.

Rebuild with the Windows tools in docs/CAD-BUILD.md from the repository root. Choose a fresh directory each time.

    uv run --locked python cad/solidcraft-m1/prototype-d215/build_d215.py --output build/d215-trial
    uv run --locked python cad/solidcraft-m1/prototype-d215/finish.py build/d215-trial

After packing, produce the offline review from the verified STLs and the locked viewer dependencies.

    node cad/solidcraft-m1/viewer/d214/preview.mjs build/d215-trial/kit
