import re, json, numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as R,Slerp
import os
p=Path(os.environ['R3_HANDOFF']).resolve()/'integration'
a=np.load(p.parent/'scene/rig_and_tracks.npz')
pa=a['parents'];bind=a['bind'];v=a['vertices'];vi=a['vertex_indices'];bi=a['bone_indices'];w=a['weights']
def fk(m):
 g=np.empty_like(m)
 for i,j in enumerate(pa):g[:,i]=m[:,i] if j<0 else g[:,j]@m[:,i]
 return g
bw=fk(bind[None])[0];lp=np.einsum('wij,wj->wi',bw[bi,:3,:3].transpose(0,2,1),v[vi]-bw[bi,:3,3])
def skin(g):
 out=np.zeros((len(g),len(v),3))
 for i,(vx,b,wt) in enumerate(zip(vi,bi,w)):out[:,vx]+=wt*(g[:,b,:3,:3]@lp[i]+g[:,b,:3,3])
 return out
d=np.array([float(x) for x in re.findall(r'([-+0-9.eE]+)f',(p/'TurnR3Data.hpp').read_text().split('static constexpr float pose')[1])]).reshape(7,57,20,3)
rates=np.array([-145.,-75.,-30.,0.,30.,75.,145.]);joints=np.array([1,2,3,4,5,6,8,9,10,15,16,17,26,27,28,30,31,32]);ts=np.arange(449)/8.
m=a['r3'];base=np.tile(np.eye(4),(len(ts),34,1,1))
for j in range(34):
 base[:,j,:3,:3]=Slerp(np.arange(57),R.from_matrix(m[:,j,:3,:3]))(ts).as_matrix()
 for k in range(3):base[:,j,k,3]=np.interp(ts,np.arange(57),m[:,j,k,3])
base[:,0,2,3]=0
rows=[]
for rate in [-145,-110,-75,-50,-30,-15,0,15,30,50,75,110,145]:
 lo=np.clip(np.searchsorted(rates,rate,side='right')-1,0,5);wgt=(rate-rates[lo])/(rates[lo+1]-rates[lo]);dd=d[lo]*(1-wgt)+d[lo+1]*wgt
 sm=np.empty((len(ts),20,3))
 for j in range(20):
  for k in range(3):sm[:,j,k]=np.interp(ts,np.arange(57),dd[:,j,k])
 pose=base.copy();pose[:,1,:3,3]+=sm[:,0]
 rot=R.from_rotvec(sm[:,2:].reshape(-1,3)).as_matrix().reshape(len(ts),18,3,3)
 pose[:,joints,:3,:3]=rot@pose[:,joints,:3,:3]
 g=fk(pose);verts=skin(g)
 if rate:
  o=np.deg2rad(rate);th=ts/100*o;Y=R.from_rotvec(np.c_[np.zeros(len(ts)),th,np.zeros(len(ts))]).as_matrix();speed=25/3.6*100
  path=np.c_[speed/o*(1-np.cos(th)),np.zeros(len(ts)),speed/o*np.sin(th)];world=np.einsum('tij,tvj->tvi',Y,verts)+path[:,None]
 else:world=verts+np.c_[np.zeros(len(ts)),np.zeros(len(ts)),ts*25/3.6][:,None]
 slip=[]
 for s,j in enumerate([28,32]):
  z=world[s*224:s*224+113,np.unique(vi[(bi==j)&(w>.99)])]
  idx=(z[1:,:,1]+z[:-1,:,1]).argmin(1);df=np.diff(z,axis=0)[np.arange(112),idx][:,::2];slip.append(float(np.linalg.norm(df.cumsum(0),axis=1).max()*10))
 rows.append(dict(rate=rate,min_floor_mm=float(verts[:,:,1].min()*10),slip_mm=slip,delta_max_cm=float(np.linalg.norm(sm[:,0],axis=1).max())))
print(json.dumps(rows,indent=2))
