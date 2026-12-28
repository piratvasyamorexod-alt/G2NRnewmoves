# G2NRSprint — Water bridges (prototype 1)

Offline prototype, not an installable VDF. The 0.4.30 release and all 81 MAN/MSB/MDH assets are unchanged.

## Tested part
R1 ↔ V24 (running ↔ fast shallow-water wading), both directions. 37 keys at 50 Hz including both inclusive endpoints, 0.72 s each. Authoring code uses the native 34-bone rig and the existing R1 and V24 clips. Root progression moves 271.8 cm, with quintic speed transition between 5.2 and 2.35 m/s. Stance correction tracks the rolling sole contact point; it does not freeze the foot angle or force a straight-legged pose. Exact incoming and outgoing registered poses (apart from progressive horizontal root displacement). This is an offline animation preview, not confirmation of physics or native graph integration.

## Limits
Phase zero is the left first-contact seam; right-foot variant and arbitrary phase handling are not yet integrated. 400 Hz interpolated audit shows worst sampled floor undershoot ~5 mm and minor residual sole sliding near the contact onset. Landing on a steep bank, actual water depth, player input changes, and native animation interruption remain live-game requirements.

## Native swimming
The actual native source and graph must be checked before processing true swimming ↔ wading. Do not replace native swim blindly or apply land animation while still floating. The design is to finish the stroke, transfer weight onto the foot as the engine detects support, convert the other limb's recovery into a step, then enter V24 or R1 without forced standing. Reverse transition preserves momentum, lowers the pelvis into the water, and starts the stroke only once flotation is active. Preserve the native physics and allow immediate response when W is released, as well as native diving, reverse, interaction, incompatible weapons, and magic fallback.

The previous private full Archolos archive exceeds the connector's file size limit. The collector reads only local Gothic VDF/MOD catalogs and copies relevant HUMANS animation files to a separate ZIP. It does not change the game or send anything over the network. The OpenAI execution environment cannot run Windows binaries, so the Windows build is cross-compiled; the same source is tested on Linux.
