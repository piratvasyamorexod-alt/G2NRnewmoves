"""Numerical audit of actual serialized float32 table, engine's bilinear sampler at 800 Hz."""
from pathlib import Path
import numpy as np,re,json,argparse
from scipy.spatial.transform import Rotation as R,Slerp
p=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--tracks',type=Path,default=p.parent/'R1B-review/scene/rig_and_tracks.npz')
parser.add_argument('--table',type=Path,default=p/'TurnT2Data.hpp')
parser.add_argument('--out',type=Path,default=p/'report.json')
A=parser.parse_args()
a=np.load(A.tracks,allow_pickle=False)
pa=a['parents'];bind=a['bind'];v=a['vertices'];vi=a['vertex_indices'];bi=a['bone_indices'];w=a['weights']
def fk(m):
 g=np.empty_like(m)
 for i,j in enumerate(pa):g[...,i,:,:]=m[...,i,:,:] if j<0 else g[...,j,:,:]@m[...,i,:,:]
 return g
bw=fk(bind);lp=np.einsum('wij,wj->wi',bw[bi,:3,:3].transpose(0,2,1),v[vi]-bw[bi,:3,3])
def skin(g):
 out=np.zeros((len(g),len(v),3))
 for i,(vx,b,wt) in enumerate(zip(vi,bi,w)):out[:,vx]+=wt*(g[:,b,:3,:3]@lp[i]+g[:,b,:3,3])
 return out
d=np.array([float(x) for x in re.findall(r'([-+0-9.eE]+)f',A.table.read_text().split('static constexpr float pose')[1])],dtype=np.float32).reshape(7,33,20,3).astype(float)
rates=np.array([-145.,-75.,-30.,0.,30.,75.,145.]);joints=np.array([1,2,3,4,5,6,8,9,10,15,16,17,26,27,28,30,31,32]);ts=np.arange(513)/16.
assert np.array_equal(d[:,0],d[:,-1]) and not d[3].any()
speed=(a['r1'][-1,0,2,3]-a['r1'][0,0,2,3])/.64
poses={}
rows=[]
for tag in ['r1','magic_r1']:
 m=a[tag];base=np.tile(np.eye(4),(len(ts),34,1,1))
 for j in range(34):
  base[:,j,:3,:3]=Slerp(np.arange(33),R.from_matrix(m[:,j,:3,:3]))(ts).as_matrix()
  for k in range(3):base[:,j,k,3]=np.interp(ts,np.arange(33),m[:,j,k,3])
 base[:,0,2,3]=0
 for rate in [-145,-125,-110,-90,-75,-60,-50,-40,-30,-20,-15,0,15,20,30,40,50,60,75,90,110,125,145]:
  lo=np.clip(np.searchsorted(rates,rate,side='right')-1,0,5);wgt=(rate-rates[lo])/(rates[lo+1]-rates[lo]);dd=d[lo]*(1-wgt)+d[lo+1]*wgt
  sm=np.empty((len(ts),20,3))
  for j in range(20):
   for k in range(3):sm[:,j,k]=np.interp(ts,np.arange(33),dd[:,j,k])
  pose=base.copy();pose[:,1,:3,3]+=sm[:,0]
  rot=R.from_rotvec(sm[:,2:].reshape(-1,3)).as_matrix().reshape(len(ts),18,3,3)
  pose[:,joints,:3,:3]=rot@pose[:,joints,:3,:3]
  if tag=='magic_r1':pose[:,15:20]=base[:,15:20] # actual game preserves rune arm
  assert np.array_equal(pose[:,0],base[:,0])
  g=fk(pose);verts=skin(g)
  if tag=='r1':poses[rate]=pose[:,26:].copy()
  else:assert np.max(abs(poses[rate]-pose[:,26:]))<1e-10
  if rate:
   o=np.deg2rad(rate);th=ts/50*o;Y=R.from_rotvec(np.c_[np.zeros(len(ts)),th,np.zeros(len(ts))]).as_matrix()
   path=np.c_[speed/o*(1-np.cos(th)),np.zeros(len(ts)),speed/o*np.sin(th)];world=np.einsum('tij,tvj->tvi',Y,verts)+path[:,None]
  else:world=verts+np.c_[np.zeros(len(ts)),np.zeros(len(ts)),ts*speed/50][:,None]
  slip=[]
  for s,j in enumerate([28,32]):
   z=world[s*256:s*256+145,np.unique(vi[(bi==j)&(w>.99)])]
   idx=(z[1:,:,1]+z[:-1,:,1]).argmin(1);df=np.diff(z,axis=0)[np.arange(144),idx][:,::2];slip.append(float(np.linalg.norm(df.cumsum(0),axis=1).max()*10))
  seam=abs(pose[0]-pose[-1]).max()
  steps=R.from_matrix((pose[16:,:,:3,:3]@pose[:-16,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).magnitude().reshape(-1,34)
  rows.append(dict(tag=tag,rate=rate,min_floor_mm=float(verts[:,:,1].min()*10),slip_mm=slip,seam_max=float(seam),max_rot_step_deg=float(np.rad2deg(steps.max())),delta_max_cm=float(np.linalg.norm(sm[:,0],axis=1).max())))
for r in rows:
 if r['tag']=='r1':print(r)
print('Worst floor',min(r['min_floor_mm'] for r in rows),'worst slip',max(max(r['slip_mm']) for r in rows))
A.out.write_text(json.dumps(rows,indent=2))
