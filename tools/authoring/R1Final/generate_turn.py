"""Rebase T2 additive local-pose table onto exact R1H MAN-decoded motion.
All inputs are data, no user-provided executable sources used.
"""
from pathlib import Path
import argparse,re,json
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp

HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--tracks',type=Path,default=HERE.parent/'R1H-review/scene/rig_and_tracks.npz')
ap.add_argument('--old',type=Path,default=HERE.parent/'tapfix/src/TurnT2Data.hpp')
ap.add_argument('--out',type=Path,default=HERE/'TurnT2Data.hpp')
ap.add_argument('--report',type=Path,default=HERE/'report.json')
A=ap.parse_args()
a=np.load(A.tracks,allow_pickle=False)
PAR=a['parents']; BIND=a['bind']; V=a['vertices']; VI=a['vertex_indices']; BI=a['bone_indices']; W=a['weights']
LEGS=[(26,27,28),(30,31,32)]
J=[1,2,3,4,5,6,8,9,10,15,16,17,26,27,28,30,31,32]
rates=np.array([-145.,-75.,-30.,0.,30.,75.,145.])
oldtext=A.old.read_text()
old=np.array([float(x) for x in re.findall(r'([-+0-9.eE]+)f',oldtext.split('static constexpr float pose')[1])]).reshape(7,33,20,3)
def fk(m):
 g=np.empty_like(m)
 for i,p in enumerate(PAR):g[...,i,:,:]=m[...,i,:,:] if p<0 else g[...,p,:,:]@m[...,i,:,:]
 return g
BW=fk(BIND);LP=np.einsum('wij,wj->wi',BW[BI,:3,:3].transpose(0,2,1),V[VI]-BW[BI,:3,3])
IDS=[];SHOES=[]
for _,_,foot in LEGS:
 ix=np.unique(VI[(BI==foot)&(W>.99)]);IDS.append(ix);SHOES.append((V[ix]-BW[foot,:3,3])@BW[foot,:3,:3])
def skin(g):
 out=np.zeros(g.shape[:-3]+(len(V),3))
 for i,(vi,b,w) in enumerate(zip(VI,BI,W)):out[...,vi,:]+=w*(g[...,b,:3,:3]@LP[i]+g[...,b,:3,3])
 return out
def local_sample(m,t):
 out=np.tile(np.eye(4),(len(t),34,1,1));ks=np.arange(len(m))
 for j in range(34):
  out[:,j,:3,:3]=Slerp(ks,R.from_matrix(m[:,j,:3,:3]))(np.clip(t,0,len(m)-1)).as_matrix()
  for c in range(3):out[:,j,c,3]=np.interp(t,ks,m[:,j,c,3])
 return out
def unit(v):return v/max(1e-10,np.linalg.norm(v))
def align(u,v):
 u,v=unit(u),unit(v);cr=np.cross(u,v);n=np.linalg.norm(cr); dot=np.clip(u@v,-1,1)
 if n<1e-9:return np.eye(3) if dot>0 else R.from_rotvec(np.pi*unit(np.cross(u,[0,1,0] if abs(u[1])<.9 else [1,0,0]))).as_matrix()
 return R.from_rotvec(cr/n*np.arctan2(n,dot)).as_matrix()
def set_global(m,b,r):
 g=fk(m);m[b,:3,:3]=g[PAR[b],:3,:3].T@r
def leg_ik(m,side,goal,rotation):
 h,k,j=LEGS[side];g=fk(m);hip,knee,ank=g[[h,k,j],:3,3]; l1=np.linalg.norm(m[k,:3,3]);l2=np.linalg.norm(m[j,:3,3])
 d=goal-hip;ln=np.linalg.norm(d);u=unit(d);l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
 bend=knee-hip-u*((knee-hip)@u);bend=unit(bend);a1=(l1*l1-l2*l2+l*l)/(2*l);a2=np.sqrt(max(0,l1*l1-a1*a1))
 nk=hip+u*a1+bend*a2
 set_global(m,h,align(knee-hip,nk-hip)@g[h,:3,:3]);g=fk(m)
 set_global(m,k,align(g[j,:3,3]-g[k,:3,3],hip+u*l-g[k,:3,3])@g[k,:3,:3]);set_global(m,j,rotation)
 return np.linalg.norm(goal-fk(m)[j,:3,3])
def smooth(u):return u*u*(3-2*u)
m=a['r1'];m0=m.copy();m0[:,0,2,3]=0;g0=fk(m0)
SPEED=(m[-1,0,2,3]-m[0,0,2,3])/.64
def trajectory(rate,t):
 theta=np.deg2rad(rate)*t/50
 yy=R.from_rotvec(np.c_[np.zeros(len(t)),theta,np.zeros(len(t))]).as_matrix()
 if not rate:return yy,np.c_[np.zeros(len(t)),np.zeros(len(t)),t*SPEED/50]
 o=np.deg2rad(rate)
 return yy,np.c_[SPEED/o*(1-np.cos(theta)),np.zeros(len(t)),SPEED/o*np.sin(theta)]
d=np.zeros((7,33,20,3))
for ir,rate in enumerate(rates):
 if not rate:continue
 p=m0.copy()
 # Keep original tested inward lean and looking/shoulder channels.
 p[:,1,:3,3]+=old[ir,:,0,:]*np.array([.85,.45,.65])
 for ix,j in enumerate(J[:12]):
  p[:,j,:3,:3]=R.from_rotvec(old[ir,:,ix+2]).as_matrix()@p[:,j,:3,:3]
 yy,path=trajectory(rate,np.arange(33))
 # Calculate the fixed heading and rolling contact point for each support.
 for side,(_,_,j) in enumerate(LEGS):
  start=side*16;end=start+9;g=fk(p)
  worldq=yy[start]@g0[start:end+1,j,:3,:3]
  sh=SHOES[side];vv=np.einsum('tij,vj->tvi',worldq,sh)
  vertex=np.argmin(vv[1:,:,1]+vv[:-1,:,1],axis=1)
  rolls=-np.einsum('tij,tj->ti',np.diff(worldq,axis=0),sh[vertex])
  anchor=yy[start]@g[start,j,:3,3]+path[start]
  ankle=np.vstack([np.zeros((1,3)),rolls.cumsum(0)])+anchor
  ankle[:,1]=.055-vv[:,:,1].min(1)
  for k in range(start,end+1):
   idx=k-start;q=yy[k].T@worldq[idx];target=yy[k].T@(ankle[idx]-path[k]);gg=fk(p[k]);h,kn,_=LEGS[side]
   reach=np.linalg.norm(p[k,kn,:3,3])+np.linalg.norm(p[k,j,:3,3])-.12
   dist=np.linalg.norm(target-gg[h,:3,3])
   if dist>reach:
    correction=unit(target-gg[h,:3,3])*(dist-reach)
    p[k,1,:3,3]+=p[k,0,:3,:3].T@correction
   assert leg_ik(p[k],side,target,q)<.02
  # Compatible with the new swing; fade through bare R1H instead of imposing old swing.
  for bone in LEGS[side]:
   D=R.from_matrix(p[[start,end],bone,:3,:3]@m0[[start,end],bone,:3,:3].transpose(0,2,1)).as_rotvec()
   for phase in range(10,32):
    k=(start+phase)%32
    u0=max(0.,1-(phase-9)/8);u1=max(0.,1-(32-phase)/8)
    dd=D[1]*smooth(u0)+D[0]*smooth(u1)
    p[k,bone,:3,:3]=R.from_rotvec(dd).as_matrix()@m0[k,bone,:3,:3]
 # Extra swing clearance at high curvature protects the crossing leg.
 for side,(_,_,j) in enumerate(LEGS):
  for phase in range(18,27):
   k=(side*16+phase)%32;g=fk(p[k]);goal=g[j,:3,3].copy()
   goal[0]+=(-1 if side==0 else 1)*2.5*(abs(rate)/145)**1.5*np.sin(np.pi*(phase-17)/10)**2
   assert leg_ik(p[k],side,goal,g[j,:3,:3])<.02
 # Preserve seam; make all intermediate samples clear the nominal plane.
 p[-1]=p[0]
 for k in range(32):
  ymin=skin(fk(p[k]))[:,1].min()
  if ymin<.04:p[k,1,:3,3]+=p[k,0,:3,:3].T@np.array([0,.04-ymin,0])
 p[-1]=p[0]
 d[ir,:,0,:]=p[:,1,:3,3]-m0[:,1,:3,3]
 d[ir,:,1,:]=old[ir,:,1]
 # 3.6 mm local pelvis allowance compensates curvature of the exact
 # quaternion/rotation-vector interpolation between 50-Hz contact keys.
 # No change at zero turn rate and no change to the root/camera/position.
 d[ir,:,0,1]+=.36
 for ix,j in enumerate(J):d[ir,:,ix+2,:]=R.from_matrix(p[:,j,:3,:3]@m0[:,j,:3,:3].transpose(0,2,1)).as_rotvec()
 d[ir,-1]=d[ir,0]
assert np.max(np.linalg.norm(d[:,:,2:],axis=-1))<1.6
assert np.max(np.linalg.norm(d[:,:,0],axis=-1))<15
flat=d.flatten()
head=oldtext.split('static constexpr float pose')[0].replace('// Independently serialized from user-provided verified T2 pose data.','// T2 turning pose data retargeted to R1 Final; preserve runtime layout.')
o=head+f'static constexpr float pose[{len(flat)}] = {{\n'
for i in range(0,len(flat),6):o+=', '.join(f'{v:.9e}f' for v in flat[i:i+6])+',\n'
o+='};\n}}\n'
A.out.write_text(o)
