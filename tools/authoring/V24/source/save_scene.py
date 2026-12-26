import bpy, math, sys, pathlib, numpy as np
from mathutils import Vector
base=pathlib.Path(__file__).resolve().parents[1]/'scene'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.fps=50;scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(base/'G2NR-wading-V24.glb'))
rigs=[x for x in scene.objects if x.type=='ARMATURE'];print('armatures',[(r.name,len(r.data.bones),r.animation_data.action.name if r.animation_data and r.animation_data.action else None) for r in rigs])
rig=rigs[0]
for tr in list(rig.animation_data.nla_tracks):
    rig.animation_data.nla_tracks.remove(tr)
for act in bpy.data.actions:
    act.use_fake_user=True
    act.name=act.name.split('_Gothic')[0].split('_Original')[0]
    print('ACTION',act.name,tuple(act.frame_range))
rig.animation_data.action=next(act for act in bpy.data.actions if act.name.startswith('01_'))
start=0
end=40
scene.frame_start=start;scene.frame_end=end-1;scene.frame_set(start)
rig.name='G2NR - animatable 34-joint rig';rig.show_in_front=False;rig.data.display_type='STICK'
# Add an orthographic three-quarter camera following the root travel.
def point_at(obj,target):
 obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(3.1,-.8,1.9))
cam=bpy.context.object;cam.name='Preview camera (3/4)';cam.data.type='ORTHO';cam.data.ortho_scale=2.85
for idx,z in ((start,0),(end,-1.88)):
 cam.location=(3.1,z-1.6,1.75);point_at(cam,(0,z,.91));cam.keyframe_insert(data_path='location',frame=idx);cam.keyframe_insert(data_path='rotation_euler',frame=idx)
if cam.animation_data:
 for fc in cam.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
scene.camera=cam
# Static wide view for the combined pass or the two individual transition actions.
bpy.ops.object.camera_add(location=(4.8,-1.5,1.3))
wide=bpy.context.object
wide.name='Full crossing - fixed profile'
wide.data.type='ORTHO'
wide.data.ortho_scale=5.1
point_at(wide,(0,-1.5,.87))
scene.camera=cam
for frame,label in [(0,"L contact"),(2,"R lift"),(6,"R catch"),(15,"R drive"),(20,"R contact"),(22,"L lift"),(26,"L catch"),(35,"L drive"),(40,"Loop +1.88 m")]:scene.timeline_markers.new(label,frame=frame)
for name,loc,power,size in [('Key',(3,-3,4),460,4),('Fill',(-3,1,3),240,3)]:
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.name=name;l.data.energy=power;l.data.shape='DISK';l.data.size=size;point_at(l,(0,-.6,.9))
scene.world.color=(.12,.12,.12)
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=960;scene.render.resolution_y=720;scene.render.resolution_percentage=100
for obj in scene.objects:
 if obj.type=='MESH':
  for mat in obj.data.materials:
   if mat and mat.use_nodes:
    p=mat.node_tree.nodes.get('Principled BSDF')
    if p:mat.diffuse_color=p.inputs['Base Color'].default_value
  if 'Water level' in obj.name:
   obj.display_type='WIRE'
   obj.hide_select=True
# Make the animation easy to inspect immediately on opening.
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);bpy.context.view_layer.objects.active=rig
scene.frame_set(start)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_perspective='CAMERA'
   area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
   area.spaces.active.overlay.show_overlays=False;area.spaces.active.overlay.show_floor=False;area.spaces.active.overlay.show_axis_x=False;area.spaces.active.overlay.show_axis_y=False
scene['Description']='V24 urgent waist-deep wading. 41 sampled poses at 50 fps. 1.88 m root motion over 0.80 s. Head is a simple proxy, coat is the rigged preview mesh. Water plane is a visual reference, not a fluid simulation.'
bpy.ops.wm.save_as_mainfile(filepath=str(base/'G2NR-wading-V24.blend'))
