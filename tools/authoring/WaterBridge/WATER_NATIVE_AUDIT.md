# Water prototype, native sources and exit V2

Input: user's own local game archive, title TheChroniclesOfMyrtana.zip (4352493241 bytes); range-extracted only Anims.vdf CRC 69e510f4, Anims_Addon.vdf CRC e0460299, KM_Anims.mod CRC 4e98513e. No actual source game assets included in repository.

- Stock and KM S_SWIMF are 30 frames/25 Hz, 25 animated nodes, skeleton 0xc63488c2. Decoded maximum pose difference ~0.44 degrees and 8.75 mm at mesh points. S_WALKWL and T_WALK_2_WALKWL byte-identical.
- Native forward swim/wade and run/wade transitions in the 3 MSB graphs are type 0xf540 (blend) rather than standalone MAN. This must be observed in the real engine before replacing or extending the graph.
- Stock exit T_WALKWL_2_WALK differs substantially from KM (11 frames at 25 vs 24 Hz, not just file metadata). Do not relax the existing V24 gate.
- V1's exit had excessive folded knee (inside angle near 40 degrees and up to 29 degrees/key joint step), no distinct ground transfer. User rejected it. V2 plans a forward knee draw, neutral foot before contact, decelerates through buoyancy/contact, and extends the grounded leg after the foot meets the bed. Corrected knee axial roll while preserving joint centres. Exact incoming native selected phase and V24 endpoint.
- V2 duration 1.04s, foot support begins at ~0.60s and is not a proposed input lock. 400Hz interpolation audit: no floor undershoot on preview bed, min right knee inside angle ~66 degrees; right and left planted rolling point slip under 0.05cm; max leg step ~20.3 degrees at 50 Hz. The actual engine's water surface to floor anchor, phase selection, terrain slope, input interrupt/turn and same-rig variant compatibility are not validated.
- Only a preview, not an installed MAN/VDF. Preserve 0.4.30, including its rare roll/U2 disabled state, until real game validation.
