"""Lossless decoded local samples plus BVH and glTF (joint/line visualization).
No original animation samples are changed. Unit: cm, Y up, Z forward.
"""
from pathlib import Path
from rig import *
import struct,json,hashlib,warnings
root=Path(__file__).resolve().parents[1]
src=root/'native'; out=root/'decoded'; out.mkdir(exist_ok=True)
names,parents,bind,_,_,_,cs=load_mdh(src/'G2NR_SPRINT_LAND.MDH')
files={
 '01_medium_fall_normal_V6':'G2NR_SPRINT_FALL-T_FALLDN_2_RUNL.MAN',
 '02_medium_fall_magic_V6':'G2NR_SPRINT_MFALL-T_FALLDN_2_RUNL.MAN',
 '03_jump_normal':'G2NR_SPRINT_LAND-T_JUMP_2_RUNL.MAN',
 '04_jump_magic':'G2NR_SPRINT_LAND-T_JUMP_2_MAGRUNL.MAN',
 '05_sprint_normal_reference':'G2NR_SPRINT-S_RUNL.MAN',
 '06_sprint_magic_reference':'G2NR_SPRINT-S_MAGRUNL.MAN'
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
# Colored armature proxies are small solid shapes parented to the actual joints;
# this is NOT the original Gothic armor/mesh.
from math import *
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
# Colored octahedral joints and bone shafts; each geometry lives in its true parent node.
materials=[{'name':'Body','pbrMetallicRoughness':{'baseColorFactor':[.85,.80,.62,1],'metallicFactor':0,'roughnessFactor':.75}},{'name':'Left','pbrMetallicRoughness':{'baseColorFactor':[.38,.73,.85,1],'metallicFactor':0,'roughnessFactor':.75}},{'name':'Right','pbrMetallicRoughness':{'baseColorFactor':[.95,.49,.25,1],'metallicFactor':0,'roughnessFactor':.75}}]
meshes=[]
def octa(a,b,r):
 delta=b-a; n=np.linalg.norm(delta); u=delta/n if n>1e-8 else np.array([0,1,0.]); w=np.cross(u,np.array([1.,0.,0.]) if abs(u[0])<.9 else np.array([0.,0.,1.])); w/=np.linalg.norm(w);v=np.cross(u,w)
 mid=a+delta*.22
 return np.array([a,b,mid+r*w,mid+r*v,mid-r*w,mid-r*v],dtype=np.float32),np.array([0,2,3,0,3,4,0,4,5,0,5,2,1,3,2,1,4,3,1,5,4,1,2,5],dtype=np.uint16)
def has_geometry(n):return n.startswith('BIP') and 'FINGER' not in n
# Skeleton joints use BIP ids. Use first-parent bind offset; exact local samples
# govern the joint motion. Joint octahedra remain attached to their own bones.
for i,n in enumerate(names):
 if not has_geometry(n):continue
 mat=1 if ' L ' in n else 2 if ' R ' in n else 0
 for j in children[i]:
  if not has_geometry(names[j]):continue
  off=bind[j,:3,3]/100
  if np.linalg.norm(off)<.005:continue
  v,inds=octa(np.zeros(3),off,min(.022,max(.009,np.linalg.norm(off)*.09)))
  mesh=len(meshes);meshes.append({'name':names[j]+'_proxy','primitives':[{'attributes':{'POSITION':accessor(v,'VEC3',target=34962)},'indices':accessor(inds,'SCALAR',5123,34963),'material':mat}]})
  node=len(nodes);nodes.append({'name':'proxy_'+names[j],'mesh':mesh});nodes[i]['children'].append(node)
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
g={'asset':{'version':'2.0','generator':'G2NRSprint exact MAN decoder'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'meshes':meshes,'materials':materials,'animations':anim,'buffers':[{'byteLength':len(binbuf)}],'bufferViews':views,'accessors':acc,'extras':{'description':'Exact decoded engine joint transforms (meters, Y-up); solid segment proxies only, not the original character mesh.'}}
js=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode();js+=b' ' *((-len(js))%4);header=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binbuf));(out/'Landing_animation_rig.glb').write_bytes(header+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binbuf),b'BIN\0')+binbuf)
(out/'manifest.json').write_text(json.dumps({'source':'Medium fall V6 for G2NRSprint 0.4.2, jump and sprint unchanged','source_vdf_sha256':'3ac36a8363d67e54d9c02e652d0bec1dc11e947281cb2e5f8a51a41f6f67cf43','skeleton_crc':hex(cs),'clips':report},ensure_ascii=False,indent=2))
for r in report:print(r['name'],r['frames'],r['duration_s'],r['root_travel_cm'],r['max_bvh_rotation_error'])
print('GLB',len(nodes),'nodes',len(meshes),'proxy meshes',len(anim),'clips')
