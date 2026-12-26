from pathlib import Path
import numpy as np,bpy
sc=bpy.context.scene
rig,=[o for o in sc.objects if o.type=='ARMATURE']
ref=np.load(Path(__file__).resolve().parents[1]/'scene/reference.npz')
assert len(rig.pose.bones)==34 and (sc.frame_start,sc.frame_end,sc.render.fps)==(0,39,50)
assert rig.animation_data.action.name.startswith('01_')
for label in ref.files:
    if label=='names':continue
    rig.animation_data.action=next(a for a in bpy.data.actions if a.name.startswith(label))
    err=0
    for t,frame in enumerate(ref[label]):
        sc.frame_set(t)
        bpy.context.view_layer.update()
        actual=np.array([list(rig.matrix_world@rig.pose.bones[str(n)].head) for n in ref['names']])
        err=max(err,np.linalg.norm(actual-frame[:,[0,2,1]]*[1,-1,1],axis=1).max())
    print('Verified',label,len(ref[label]),err,'m')
    assert err<1e-5
assert any(o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in sc.objects)
s=next(o for o in sc.objects if o.name.startswith('Water level'))
assert max(abs((s.matrix_world@v.co).z-1.02) for v in s.data.vertices)<1.e-5
