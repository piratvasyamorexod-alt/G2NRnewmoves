# Vault V1 (0.4.38, diagnostic build)

Approved preview: 54 poses, 50 Hz, 1.06 s, right-hand support over
a nominal static obstacle 80 cm high and 32 cm deep. Root travel
484 cm. Candidate MAN is encoded and audited in tools/authoring/VaultV1;
not installed in the VDF. The exact R1 phase-4 and phase-0 rotation
seams are retained. The leather mesh triangle minimum clearance
after encoding is 1.76 mm (800 Hz); palm drift 3.26 mm. This narrow
clearance must not be extrapolated to arbitrary obstacles or armor.

Current build adds read-only candidate detection in R1 with Y and W,
empty hands, stable dry static floor and running pose. It measures the
wall front, top, approximate rear edge, landing floor, headroom and
lateral coverage, rejecting dynamic vobs, water, tall/wide ledges,
missing floor and blocked headroom. Rays are bounded and throttled.
The native world trace result is restored after probing. Native movement,
collision, climb, jump, save graph and all 81 installed assets are unchanged.
The static ray corridor is NOT a swept character collision proof.
No automatic movement or animation activation is implemented yet.

In-game check: install 0.4.38, Y, run straight with W toward low,
narrow walls/fences (roughly waist high); also test broad ledges,
tall walls, boxes and a drop beyond an obstacle. Do not intentionally
jump into hazards. Send G2NRSprint.log and indicate which obstacles
were narrow and traversable. Look for "Vault V1 probe (read-only)".
The next step requires real measured start distances, run phases,
native capsule displacement and a verified native continuation.
