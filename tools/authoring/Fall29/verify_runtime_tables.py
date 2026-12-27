"""Offline lower bound: actual shipped float32 rotvec interpolation applied to decoded native poses."""
from pathlib import Path
import numpy as np,re,ctypes,json,sys
from scipy.spatial.transform import Rotation as R,Slerp
from numpy.ctypeslib import ndpointer
root=Path('fall29-project');inp=Path('fall-integration-input')
g=np.load(inp/'roll/roll_publish.npz');parents=g['parents'];bind=g['bind'];V=g['vertices'];VI=g['vertex_indices'];NI=g['bone_indices'];W=g['weights'];faces=g['faces']
def fk(m):
 a=np.empty_like(m)
 for j,p in enumerate(parents):a[...,j,:,:]=m[...,j,:,:] if p<0 else a[...,p,:,:]@m[...,j,:,:]
 return a
b=fk(bind);local=np.einsum('wij,wj->wi',b[NI,:3,:3].transpose(0,2,1),V[VI]-b[NI,:3,3])
def skin(m):
 z=fk(m);p=np.einsum('twij,wj->twi',z[:,NI,:3,:3],local)+z[:,:,:3,3][:,NI]
 out=np.zeros((len(m),len(V),3))
 for i,j in enumerate(VI):out[:,j]+=p[:,i]*W[i]
 return out
def interp(m,t):
 n=len(m);x=np.repeat(np.eye(4)[None,None],len(t),axis=0).repeat(34,axis=1)
 for j in range(34):
  x[:,j,:3,:3]=Slerp(np.arange(n),R.from_matrix(m[:,j,:3,:3]))(t).as_matrix()
  for k in range(3):x[:,j,k,3]=np.interp(t,np.arange(n),m[:,j,k,3])
 return x
def lerp(t,values):
 n=len(values);yy=values.reshape(n,-1)
 return np.stack([np.interp(t,np.arange(n),yy[:,k]) for k in range(yy.shape[-1])],axis=1).reshape(len(t),*values.shape[1:])
h=(root/'src/FallPoseData.hpp').read_text();J=np.array([1,2,3,4,5,6,9,10,11,16,17,18,26,27,28,30,31,32])
def get(name,shape):
 s=h.split('float '+name+'[')[1].split('{',1)[1].split('};',1)[0]
 return np.array([float(x) for x in re.findall(r'([-+0-9.eE]+)f',s)],dtype=np.float32).reshape(shape).astype(float)
air=get('air',(2,91,18,3));land=get('land',(2,89,19,3))
A=np.load(inp/'air/faith-air3/Faith_Air3_tracks.npz');F=np.load(inp/'faith2/landing_tracks.npz')
lib=ctypes.CDLL(str(Path('/tmp/fall29_clearance.so').resolve()))
lib.check.argtypes=[ndpointer(np.float64,flags='C_CONTIGUOUS'),ctypes.c_int,ctypes.c_int,ndpointer(np.int32,flags='C_CONTIGUOUS'),ctypes.c_int,ndpointer(np.int32,flags='C_CONTIGUOUS'),ctypes.c_int,ctypes.POINTER(ctypes.c_int)]
lib.check.restype=ctypes.c_double
w=np.zeros((len(V),34));np.add.at(w,(VI,NI),W);dom=w.argmax(1)
def group(b):return np.ascontiguousarray(faces[np.isin(dom[faces],b).sum(1)>=2].astype(np.int32))
groups={'left_arm_body':(group([10,11,12]),group([1,2,3,4,5,6,26,30])),'right_arm_body':(group([17,18,19]),group([1,2,3,4,5,6,26,30])),'legs':(group([27,28,29]),group([31,32,33])),'left_foot_other':(group([28,29]),group([30,31,32,33])),'right_foot_other':(group([32,33]),group([26,27,28,29]))}
def clearance(x):
 v=np.ascontiguousarray(skin(x));r={}
 for k,(a,b) in groups.items():
  f=ctypes.c_int();r[k]=float(lib.check(v,len(v),len(V),a,len(a),b,len(b),ctypes.byref(f))*10)
 return r
def pose_error(a,b):return float(np.linalg.norm(fk(a)[:,:,:3,3]-fk(b)[:,:,:3,3],axis=-1).max()*10)
out={}
for i,mode in enumerate(['normal','magic']):
 t=np.arange(90*16+1)/16
 ref=A[mode+'_static'];a=np.tile(ref,(len(t),1,1,1));d=lerp(t,air[i]);a[:,J,:3,:3]=R.from_rotvec(d.reshape(-1,3)).as_matrix().reshape(len(t),len(J),3,3)@a[:,J,:3,:3]
 direct=interp(A[mode+'_loop'],t);r=clearance(a)
 assert min(r.values())>0;assert np.array_equal(a[:,0],np.tile(ref[0],(len(t),1,1)))
 out[mode+'_air']={'max_fk_difference_mm':pose_error(a,direct),'runtime_clearance_mm':r}
 assert out[mode+'_air']['max_fk_difference_mm']<.5
 name='G2NR_SPRINT_'+('MFALL' if i else 'FALL')+'-T_FALLDN_2_RUNL.MAN'
 t=np.arange(48*16+1)/16
 base=interp(F[name+'_original'],t);d=lerp(t*4,land[i]);a=base.copy()
 a[:,1,:3,3]+=d[:,0]
 a[:,J,:3,:3]=R.from_rotvec(d[:,1:].reshape(-1,3)).as_matrix().reshape(len(t),len(J),3,3)@a[:,J,:3,:3]
 direct=interp(F[name+'_adapted'],t)
 assert np.array_equal(a[:,0],base[:,0])
 err=pose_error(a,direct)
 # Only the authored new window; inherited later V6 geometry was deliberately unchanged.
 r=clearance(a[:22*16+1]);v=skin(a[:22*16+1])
 out[mode+'_landing']={'max_fk_difference_mm':err,'edited_window_runtime_clearance_mm':r,'edited_floor_min_mm':float(v[:,:,1].min()*10)}
 assert min(r.values())>0 and err<.5
print(json.dumps(out,indent=2));(root/'tools/authoring/Fall29/runtime-table-audit.json').write_text(json.dumps(out,indent=2)+'\n')
