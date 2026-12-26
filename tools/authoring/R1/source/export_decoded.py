"""Lossless decoded local samples plus BVH and glTF (joint/line visualization).
No original animation samples are changed. Unit: cm, Y up, Z forward.
"""
from pathlib import Path
from rig import *
import struct,json,hashlib,warnings
root=Path(__file__).resolve().parents[1]
src=root/'native'; out=root/'decoded'; out.mkdir(exist_ok=True)
names,parents,bind,_,_,_,cs=load_mdh(src/'G2NR_SPRINT.MDH')
files={
 '01_sprint_normal':'G2NR_SPRINT-S_RUNL.MAN',
 '02_sprint_magic':'G2NR_SPRINT-S_MAGRUNL.MAN',
 '03_accel_normal':'G2NR_SPRINT-T_RUN_2_RUNL.MAN',
 '04_accel_magic':'G2NR_SPRINT-T_MAGRUN_2_MAGRUNL.MAN',
 '05_brake_left_normal':'G2NR_SPRINT-T_RUNL_2_RUN.MAN',
 '06_brake_right_normal':'G2NR_SPRINT-T_RUNR_2_RUN.MAN',
 '07_brake_left_magic':'G2NR_SPRINT-T_MAGRUNL_2_MAGRUN.MAN',
 '08_brake_right_magic':'G2NR_SPRINT-T_MAGRUNR_2_MAGRUN.MAN',
 '09_ref_jump_normal':'G2NR_SPRINT_LAND-T_JUMP_2_RUNL.MAN',
 '10_ref_jump_magic':'G2NR_SPRINT_LAND-T_JUMP_2_MAGRUNL.MAN',
 '11_ref_fall_normal_V6':'G2NR_SPRINT_FALL-T_FALLDN_2_RUNL.MAN',
 '12_ref_fall_magic_V6':'G2NR_SPRINT_MFALL-T_FALLDN_2_RUNL.MAN'
}
clips={}; report=[]
children={i:[j for j,q in enumerate(parents) if q==i] for i in range(len(names))}
order=[]
lines=['HIERARCHY']
def add(i,depth):
 tab='  '*depth; order.append(i); t=bind[i,:3,3]
 lines.extend([tab+('ROOT ' if depth==0 else 'JOINT ')+names[i].replace(' ','_'),tab+'{',tab+'  OFFSET '+' '.join(f'{x:.9f}' for x in t),tab+'  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation'])
 for j in children[i]:add(j,depth+1)
 if not children[i]:lines.extend([tab+'  End Site',tab+'  {',tab+'    OFFSET 0.000 0.000 1.000',tab+'  }'])
 lines.append(tab+'}')
add(0,0)
for label,fn in files.items():
 a=load_man(src/fn); assert a['cs']==cs
 # Match production landing.py's native quaternion convention.
 loc=np.tile(bind,(a['frames'],1,1,1)); d=a['local'].copy(); d[:,:,:3,:3]=d[:,:,:3,:3].transpose(0,1,3,2);loc[:,a['nodes']]=d
 glob=global_mats(loc,parents); times=np.arange(len(loc))/a['fps']; clips[label]=(loc,times)
 np.savez_compressed(out/(label+'.npz'),fps=a['fps'],time_s=times,bone_names=np.array(names),parents=np.array(parents),local_matrices=loc,world_matrices=glob,bind_matrices=bind)
 # BVH local translation channel is additive to OFFSET, rotation Z-X-Y.
 with warnings.catch_warnings():
  warnings.simplefilter('ignore'); angles=R.from_matrix(loc[:,:,:3,:3].reshape(-1,3,3)).as_euler('ZXY',degrees=True).reshape(len(loc),len(names),3)
 t=loc[:,:,:3,3]-bind[None,:,:3,3]; channels=np.concatenate([t,angles],axis=-1)[:,order,:].reshape(len(loc),-1)
 rec=R.from_euler('ZXY',angles.reshape(-1,3),degrees=True).as_matrix().reshape(len(loc),len(names),3,3)
 err=float(np.max(np.abs(rec-loc[:,:,:3,:3]))); assert err<1e-8
 with (out/(label+'.bvh')).open('w',encoding='utf-8',newline='\n') as f:
  f.write('\n'.join(lines)+f'\nMOTION\nFrames: {len(loc)}\nFrame Time: {1/a["fps"]:.9f}\n')
  np.savetxt(f,channels,fmt='%.9f')
 report.append({'name':label,'native_file':fn,'sha256':hashlib.sha256((src/fn).read_bytes()).hexdigest(),'frames':len(loc),'fps':a['fps'],'duration_s':float(times[-1]),'root_travel_cm':(loc[-1,0,:3,3]-loc[0,0,:3,3]).tolist(),'next':a['next'],'max_bvh_rotation_error':err})
# GLB of the same original skeletal transforms, animated nodes for all joints.
binbuf=bytearray(); views=[]; acc=[]
def accessor(arr,typ,component=5126,target=None):
 arr=np.asarray(arr,dtype='<f4' if component==5126 else '<u2' if component==5123 else '<u4')
 while len(binbuf)%4:binbuf.append(0)
 pos=len(binbuf); data=arr.tobytes();binbuf.extend(data)
 v={'buffer':0,'byteOffset':pos,'byteLength':len(data)}
 if target:v['target']=target
 vi=len(views);views.append(v)
 ac={'bufferView':vi,'componentType':component,'count':int(arr.shape[0]),'type':typ}
 vals=arr.reshape(arr.shape[0],-1);ac['min']=vals.min(0).tolist();ac['max']=vals.max(0).tolist()
 ai=len(acc);acc.append(ac);return ai
nodes=[]
for i,n in enumerate(names):
 q=R.from_matrix(bind[i,:3,:3]).as_quat()
 nodes.append({'name':n,'translation':(bind[i,:3,3]/100).tolist(),'rotation':q.tolist(),'children':children[i].copy()})

# Actual original user-supplied ARMOR_LEATHER_L.MDM mesh and weight data.
# ZenGin weight-local points converge on one bind position to within 0.001 cm.
data=dict(chunks((root/'reference/ARMOR_LEATHER_L.MDM').read_bytes()))
geom=data[0xb100];off=6;meta=off+struct.unpack_from('<I',geom,2)[0]
ns=geom[meta];vc=struct.unpack_from('<I',geom,meta+5)[0]
faces=[];matids=[]
for i in range(ns):
    triOff,triN,wOff,wN,*_=struct.unpack_from('<20I',geom,meta+17+80*i)
    wedges=np.array([struct.unpack_from('<H',geom,off+wOff+24*j+20)[0] for j in range(wN)])
    tris=np.frombuffer(geom[off+triOff:off+triOff+6*triN],dtype='<u2').reshape(-1,3)
    faces.append(wedges[tris].astype(np.uint16));matids.append(i)
wraw=data[0xb1ff];p=4;weights=[]
for idx in range(vc):
    c=struct.unpack_from('<I',wraw,p)[0];p+=4;assert 1<=c<=4
    arr=[]
    for k in range(c):
        wt,x,y,z,node=struct.unpack_from('<4fB',wraw,p);p+=17;assert 0<=node<34;arr.append((node,wt,np.array([x,y,z])))
    weights.append(arr)
worldbind=global_mats(bind,parents)
pos=np.zeros((vc,3));joints=np.zeros((vc,4),dtype=np.uint16);wgt=np.zeros((vc,4));max_disparity=0
for i,ws in enumerate(weights):
    vals=np.stack([worldbind[n,:3,:3]@pt+worldbind[n,:3,3] for n,wt,pt in ws])
    max_disparity=max(max_disparity,float(np.linalg.norm(vals-vals[0],axis=1).max()))
    norm=sum(wt for n,wt,pt in ws)
    for k,(n,wt,pt) in enumerate(ws):
        joints[i,k]=n;wgt[i,k]=wt/norm;pos[i]+=vals[k]*wt/norm
assert max_disparity<.001
pos=pos/100
# Test standard four-weight glTF skin deformation against exact ZenGin inputs.
worst=0
for label,(loc,times) in clips.items():
    gg=global_mats(loc,parents)
    for frame in (0,len(loc)//2,len(loc)-1):
        m=gg[frame].copy();m[:,:3,3]/=100
        bm=worldbind.copy();bm[:,:3,3]/=100
        transforms=m@np.linalg.inv(bm)
        blend=np.zeros((vc,3));native_skin=np.zeros((vc,3))
        for i,ws in enumerate(weights):
            norm=sum(wt for n,wt,pt in ws)
            for k,(n,wt,pt) in enumerate(ws):
                blend[i]+=(transforms[n,:3,:3]@pos[i]+transforms[n,:3,3])*wt/norm
                native_skin[i]+=(m[n,:3,:3]@(pt/100)+m[n,:3,3])*wt/norm
        worst=max(worst,float(np.linalg.norm(blend-native_skin,axis=1).max()))
assert worst<.00002
bm=worldbind.copy();bm[:,:3,3]/=100
ibm=np.linalg.inv(bm).transpose(0,2,1).reshape(len(names),16)
pi=accessor(pos,'VEC3',target=34962);ji=accessor(joints,'VEC4',5123,34962);wi=accessor(wgt,'VEC4',target=34962)
ia=accessor(ibm,'MAT4')
# original materials not included as image textures; use neutral material swatches.
colors=[[.40,.29,.17],[.31,.24,.14],[.52,.46,.32],[.27,.28,.26],[.44,.32,.20],[.34,.27,.15],[.40,.31,.20],[.32,.27,.19],[.48,.43,.33]]
materials=[{'name':'original_submesh_%02d'%i,'pbrMetallicRoughness':{'baseColorFactor':colors[i%len(colors)]+[1.],'metallicFactor':0,'roughnessFactor':.8},'doubleSided':True} for i in range(ns)]
pr=[]
for i,inds in enumerate(faces):
    # glTF indices must be one scalar per index.
    pr.append({'attributes':{'POSITION':pi,'JOINTS_0':ji,'WEIGHTS_0':wi},'indices':accessor(inds.reshape(-1),'SCALAR',5123,34963),'material':i})
meshes=[{'name':'ARMOR_LEATHER_L original geometry (untextured)','primitives':pr}]
skin={'name':'Gothic BIP01 skeleton','joints':list(range(len(names))),'skeleton':0,'inverseBindMatrices':ia}
mesh_node=len(nodes);nodes.append({'name':'Original Gothic Leather Armor','mesh':0,'skin':0})
anim=[]
for label,(loc,times) in clips.items():
 samplers=[];channels=[];time=accessor(times,'SCALAR')
 for i in range(len(names)):
  quats=R.from_matrix(loc[:,i,:3,:3]).as_quat()
  for f in range(1,len(quats)):
   if np.dot(quats[f],quats[f-1])<0:quats[f]*=-1
  for dest,val,typ in [('translation',loc[:,i,:3,3]/100,'VEC3'),('rotation',quats,'VEC4')]:
   k=len(samplers);samplers.append({'input':time,'output':accessor(val,typ),'interpolation':'LINEAR'});channels.append({'sampler':k,'target':{'node':i,'path':dest}})
 anim.append({'name':label,'samplers':samplers,'channels':channels})
while len(binbuf)%4:binbuf.append(0)
g={'asset':{'version':'2.0','generator':'G2NRSprint exact MAN decoder'},'scene':0,'scenes':[{'nodes':[0,mesh_node]}],'nodes':nodes,'meshes':meshes,'skins':[skin],'materials':materials,'animations':anim,'buffers':[{'byteLength':len(binbuf)}],'bufferViews':views,'accessors':acc,'extras':{'description':'Exact decoded engine joint transforms (meters, Y-up) with original user-provided untextured leather armor skin; original head mesh not included.'}}
js=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode();js+=b' ' *((-len(js))%4);header=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binbuf));(out/'Sprint_animation_rig.glb').write_bytes(header+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binbuf),b'BIN\0')+binbuf)
(out/'manifest.json').write_text(json.dumps({'source':'Sprint R1 based on 0.4.3 (01-04 revised, 05-12 unchanged)','baseline_vdf_sha256':'524417c9ebb0188d171444d3dff167482681355d93e813cfb83e4b5619627191','skeleton_crc':hex(cs),'clips':report},ensure_ascii=False,indent=2))
for r in report:print(r['name'],r['frames'],r['duration_s'],r['root_travel_cm'],r['max_bvh_rotation_error'])
print('GLB',len(nodes),'nodes',len(meshes),'original skinned meshes',len(anim),'clips; max skin error meters',worst)
