# R3 direct braking

Use the exact 0.4.34 asset directory via R3_BRAKE_BASE, the user-supplied rig_and_tracks.npz via G2NR_RIG, and a separate writable directory via R3_BRAKE_OUT. Run design.py then pack.py from this folder with NumPy/SciPy. Copy only the four brake MANs and R3 MSB from compiled after verifying the contract. Raw user game assets are not included.

The stop uses the R1 support/settle pattern retargeted to the actual R3 initial pose, with rapid deceleration and contact-aware IK, not the extra half-cycle R3→R1 bridge. Duration .50s, travel ~92.5 cm, 25 km/h before release. Both feet and magic variants.
