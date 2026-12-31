# C6 high climb (0.4.37, experimental)

User-approved rear/side preview: right boot braces against the wall, hip rises, then the foot releases. Only frames 1–26 right thigh/calf/foot rotations changed in both normal and R3 high pull MANs. All translations, toe rotations, arms, root, entry/exit poses, 62-key/50 Hz timing, native IDs, continuation and ground exit are preserved. Other 79 assets unchanged. No runtime logic changes.

Offline model validation: original leather armor skin and its weights, 800 Hz interpolated encoded poses, assumed authored wall Z=62 cm, ledge top Y=272.9 cm. Minimum right-leg clearance in edited interval 0.341 cm, maximum ankle drift during support keys 9–16 0.164 cm, pelvis rises 26.83 cm. These are authored geometry checks, not a guarantee of contact against arbitrary game surfaces. Existing runtime ledge/collision remains responsible.

Source packer accepts approved draft and original user-provided leather MDM. Game check needed: high ledge from behind with and without potion, W held/released; no changes to low/mid climb or fall assets.
