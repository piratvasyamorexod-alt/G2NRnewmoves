from pathlib import Path
import struct,os,numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
p=Path(os.environ["R1B_HANDOFF"]).resolve()
a=np.load(p/'scene/rig_and_tracks.npz',allow_pickle=False)
ref=np.load(p/'input/original.npz',allow_pickle=False)
pa=a['parents']; bind=a['bind']; v=a['vertices']; vi=a['vertex_indices']; bi=a['bone_indices']; w=a['weights']
def fk(m):
 g=np.empty_like(m)
 for i,j in enumerate(pa):g[...,i,:,:]=m[...,i,:,:] if j<0 else g[...,j,:,:]@m[...,i,:,:]
 return g
bw=fk(bind);lp=np.einsum('wij,wj->wi',bw[bi,:3,:3].transpose(0,2,1),v[vi]-bw[bi,:3,3])
for k in ['names','parents','bind','vertices','faces','vertex_indices','bone_indices','weights']:
 assert np.array_equal(a[k],ref[k]),k
def man(f):
 b=f.read_bytes();off=0;d={}
 while off<len(b):
  c,l=struct.unpack_from('<HI',b,off);off+=6;d[c]=b[off:off+l];off+=l
 assert off==len(b)
 h=d[0xa020];e=h.index(b'\n',2)+1
 _,n,k,fps,_,mins,scale=struct.unpack_from('<III4f',h,e)
 s=d[0xa090];inds=np.frombuffer(s[4:4+k*4],'<u4');raw=np.frombuffer(s[4+k*4:],'<u2').reshape(n,k,6).astype(float)
 xyz=(raw[:,:,:3]-32767)*2.1/65535.
 q=np.dstack([xyz,np.sqrt(np.clip(1-np.sum(xyz*xyz,axis=-1),0,1))])
 m=np.tile(bind,(n,1,1,1));m[:,inds,:3,:3]=R.from_quat(q.reshape(-1,4)).as_matrix().reshape(n,k,3,3).transpose(0,1,3,2);m[:,:,:3,3][:,inds]=raw[:,:,3:]*scale+mins
 return m,fps
def skin(g):
 out=np.zeros((len(g),len(v),3))
 for i,(vx,b,wt) in enumerate(zip(vi,bi,w)):out[:,vx]+=wt*(g[:,b,:3,:3]@lp[i]+g[:,b,:3,3])
 return out
def interp(m):
 t=np.arange((len(m)-1)*16+1)/16
 d=np.tile(np.eye(4),(len(t),34,1,1))
 for j in range(34):
  d[:,j,:3,:3]=Slerp(np.arange(len(m)),R.from_matrix(m[:,j,:3,:3]))(t).as_matrix()
  for c in range(3):d[:,j,c,3]=np.interp(t,np.arange(len(m)),m[:,j,c,3])
 return d
def audit(m):
 g=fk(interp(m));q=skin(g)
 net=[]
 for j,start in [(28,0),(32,16)]:
  f=q[start*16:(start+9)*16+1,np.unique(vi[(bi==j)&(w>.99)])]
  idx=(f[1:,:,1]+f[:-1,:,1]).argmin(1)
  diff=np.diff(f,axis=0)[np.arange(len(idx)),idx][:,::2]
  net.append(np.linalg.norm(diff.cumsum(0),axis=-1).max()*10)
 return 'floor %.3f mm, head %.2f cm, slip %s'%(q[:,:,1].min()*10,np.ptp(g[:,6,1,3]),np.round(net,3))
