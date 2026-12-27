"""Generate compact additive pose tables from the user-approved Air3 and Faith2 source matrices.
No root, socket or animation-graph changes. All rotations are local, rad, all translations cm.
"""
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as R,Slerp
import hashlib,json,argparse
p=argparse.ArgumentParser()
p.add_argument('--air',type=Path,required=True);p.add_argument('--faith2',type=Path,required=True)
p.add_argument('--out',type=Path,required=True);p.add_argument('--audit',type=Path,required=True)
a=p.parse_args()
A=np.load(a.air,allow_pickle=False);F=np.load(a.faith2,allow_pickle=False)
JOINTS=[1,2,3,4,5,6,9,10,11,16,17,18,26,27,28,30,31,32]
arrays=[];audit={}
for mode in ['normal','magic']:
 source=A[mode+'_static'];track=A[mode+'_loop']
 assert track.shape==(91,34,4,4) and np.array_equal(track[0],track[-1])
 assert np.array_equal(track[:,0],np.broadcast_to(source[0],track[:,0].shape))
 assert np.array_equal(track[:,:,:3,3],np.broadcast_to(source[:,:3,3],track[:,:,:3,3].shape))
 # Local additive rotation with the native fall-hold as reference.
 delta=R.from_matrix((track[:,JOINTS,:3,:3]@source[JOINTS,:3,:3].transpose(0,2,1)).reshape(-1,3,3)).as_rotvec().reshape(91,len(JOINTS),3)
 # The only eligible bones are those already authored; R socket etc unchanged.
 assert max(np.linalg.norm(delta,axis=-1).flatten())<1.6
 arrays.append(delta)
 audit[mode+'_max_air_delta_deg']=float(np.rad2deg(np.linalg.norm(delta,axis=-1).max()))
 if mode=='magic':
  for j in [16,17,18]:assert np.max(np.abs(delta[:,JOINTS.index(j)]))<1e-10
for mode,name in [('normal','G2NR_SPRINT_FALL-T_FALLDN_2_RUNL.MAN'),('magic','G2NR_SPRINT_MFALL-T_FALLDN_2_RUNL.MAN')]:
 old=F[name+'_original'];new=F[name+'_adapted']
 assert old.shape==new.shape==(49,34,4,4)
 assert np.array_equal(old[:,0],new[:,0])
 assert np.array_equal(old[:2],new[:2]) and np.array_equal(old[22:],new[22:])
 assert np.array_equal(old[:,2:,:3,3],new[:,2:,:3,3])
 # Dense relative samples reproduce the relative of two slerped authored
 # motions, not a coarse interpolation of 50-Hz rotation-vector deltas.
 # Keys 22..48 are exact native; only the 0..22 region needs a table.
 t=np.arange(89)/4.
 oldr=np.stack([Slerp(np.arange(49),R.from_matrix(old[:,j,:3,:3]))(t).as_matrix() for j in JOINTS],axis=1)
 newr=np.stack([Slerp(np.arange(49),R.from_matrix(new[:,j,:3,:3]))(t).as_matrix() for j in JOINTS],axis=1)
 delta=R.from_matrix((newr@oldr.transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(89,len(JOINTS),3)
 pos=np.stack([np.interp(t,np.arange(49),new[:,1,k,3]-old[:,1,k,3]) for k in range(3)],axis=1)
 result=np.concatenate([pos[:,None],delta],axis=1)
 arrays.append(result)
 audit[mode+'_max_landing_delta_deg']=float(np.rad2deg(np.linalg.norm(delta,axis=-1).max()))
 audit[mode+'_max_pelvis_delta_cm']=float(np.linalg.norm(pos,axis=-1).max())
 if mode=='magic':
  for j in [16,17,18]:assert np.max(np.abs(delta[:,JOINTS.index(j)]))<1e-10
def emit(name,data):
 data=np.asarray(data,dtype=np.float32);assert np.isfinite(data).all()
 x=data.ravel()
 return f'inline constexpr float {name}[{len(x)}] = {{\n'+''.join(', '.join(f'{v:.8e}f' for v in x[i:i+9])+',\n' for i in range(0,len(x),9))+'};\n'
o='#pragma once\n// Generated from approved Air3 / Faith2. Local rotation vectors; no root data.\nnamespace G2NRSprint::fall_data {\n'
o+='inline constexpr int joints[18] = {'+','.join(map(str,JOINTS))+'};\n'
o+='inline constexpr int air_frames=91, land_frames=89, land_substeps=4;\n'
o+=emit('air',arrays[:2]);o+=emit('land',arrays[2:]);o+='}\n';a.out.write_text(o)
audit['source_sha256']={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in [a.air,a.faith2]}
audit['header_sha256']=hashlib.sha256(a.out.read_bytes()).hexdigest()
a.audit.write_text(json.dumps(audit,indent=2)+'\n')
print(audit)
