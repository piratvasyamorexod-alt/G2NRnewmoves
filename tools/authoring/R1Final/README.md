# R1 Final (0.4.28)
The source motion is the user-approved original Sprint-R1 of 26 Dec 2026,
not the R1H hybrid. Two R1 Final MANs from the approved preview are
normalized using the 0.4.27 root-Y tracks: transfer vertical movement into
pelvis translation while retaining the absolute skeleton pose. R1 Final
leg rotations remain exact. The eight gait clips and seven transition
exits are the only changed animation resources. R3 and all MSB/MDH are
byte-identical to 0.4.27.
The source authoring scripts are archived for reproducibility; they require
the original user-provided data and geometry/rig files, previous release
assets, and the original T2 pose data, not included here. The checked
binary contract, audit and collision reports describe the integrated data.
At 800 Hz all 15 edited clips introduce no new inter-limb collisions over
the existing 0.4.27 sample set. Inherited intersections in V6 and C5
outside the revised gait remain unchanged. The T2 table is verified across
34 normal/magic and rate-blend cases. Actual game runtime has not been tested.
