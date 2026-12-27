# Fall29: staged native-compatible visual layer
Approved prototypes: Air3 and Faith2 (V6 variant); render inputs from the approved
user-visible source archives. generate.py produces float32 additive local
rotation vectors and Faith2 pelvis translation, with relative curves sampled
at 200 Hz for the edited landing window. No root data or animation IDs are
changed. The 69 original 0.4.28 assets are byte-identical.
verify_runtime_tables.py reproduces the exact table interpolation on the
decoded source, checks 800 Hz geometry and differences against authoring
poses. It needs the local source archives and legally acquired mesh/rig
used in the previews. fall_pose.cpp is a dependency-free C++17 test of
loop seam, exact untouched keys, magic arm, weight ramp, floor signal,
observational velocity and per-episode random choice.
Live hooks are player-only and compatibility-gated; the native S_FALLDN
source and original selected moving V6 remain authoritative. The layer
fades with native per-node animation weight. The log records actual fall
episodes and native impact choices. No model/controller/physics writes
except the temporary visual local node transforms.
Hard Landing, Hard Low Start, Roll and Stumble are approved or reviewed
separate visual prototypes with distinct trajectories/durations. They
are not inserted into V6's 49-frame native slot. Need actual engine impact
state and tested collision-safe replacement/transition scheme before
activating them. All R3, weapon, water, acrobatics and incompatible graphs
keep their previous behavior.
