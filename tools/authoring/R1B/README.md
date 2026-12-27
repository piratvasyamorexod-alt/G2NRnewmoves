# R1B integration (0.4.25)

Inputs: the owner's R1B(1).zip (SHA256 recorded in verification.json), extracted as data only, and the previous 0.4.24 assets with commit 0d38a79696fbcd846739b9bed5e40794b345484e. No uploaded script is executed. R1B native/ eight MAN are accepted unchanged. All MSB/MDH remain previous bytes. The other seven R1 transition exits are aligned with the new locomotion gait by preserving original movement and retargeting the final step, maintaining rolling support, clearance, and the last two leg rotations. R3 assets and runtime turn table are unaffected.

Reproduce with Python 3 + NumPy/SciPy:
```bash
export R1B_HANDOFF=/path/to/extracted/R1B
export R1B_BASE=/path/to/0.4.24/assets/animations
export R1B_OUT=/path/to/output/assets
OPENBLAS_NUM_THREADS=1 python tools/authoring/R1B/source/adapt.py
python tools/authoring/R1B/source/generate.py --tracks "$R1B_HANDOFF/scene/rig_and_tracks.npz" --old /path/to/0.4.24/src/TurnT2Data.hpp --out /path/to/TurnT2Data.hpp --report /path/to/generation.json
python tools/authoring/R1B/source/audit.py --tracks "$R1B_HANDOFF/scene/rig_and_tracks.npz" --table /path/to/TurnT2Data.hpp --out /path/to/turn-report.json
```

All measurements on decoded in-game MAN / serialized additive table, not a game simulation. In-game blends, terrain, collision, visual acceptance must be tested separately.
