# R1H integration, 0.4.27
R1H was agreed by two reviewers for Gothic's rear gameplay camera: retain the
in-game reviewed F lower body (no extra late-knee straightening), with the
G upper arm/forearm polish. Both share the same root/pelvis, contact timeline,
metadata and skeleton. Only eight run/acceleration/braking MANs and seven
external R1 exit MANs change relative to 0.4.26; all other 54 resources,
including R3, climbing pull, wading, prototypes, and graph files, are preserved.

Rebuild the hybrid from the two reviewed native packs:
```bash
python tools/authoring/R1H/hybrid.py --f /path/to/R1F/native --g /path/to/R1G/native --out /path/to/R1H/native
python tools/authoring/R1H/generate_turn.py --tracks /path/to/R1H/scene/rig_and_tracks.npz --old /path/to/0.4.24/TurnT2Data.hpp --out /path/to/TurnT2Data.hpp
python tools/authoring/R1H/audit_turn.py --tracks /path/to/R1H/scene/rig_and_tracks.npz --table /path/to/TurnT2Data.hpp --out /path/to/turn-report.json
```

The input native MANs are data, and the hybrid combines exact rotation
samples. The authoritative pose array is the decompressed hybrid MAN, not a
procedural preview. The R1 source and numerical audits are retained alongside
the pinned binary hashes. U2 remains diagnostic only, never forces a turn.
Offline pose calculations and Windows/Linux CI are not substitutes for
an in-game test of the full VDF.
