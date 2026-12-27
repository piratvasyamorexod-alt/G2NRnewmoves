"""Rebase T2 to R3: curve in actor coordinates, rolling support and retargeted body layer."""
import re
import sys
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from build import *
p=ROOT/'src/TurnT2Data.hpp'
orig=p.read_text()
old=np.array([float(x) for x in re.findall(r'([-+0-9.eE]+)f',orig.split('static constexpr float pose')[1])]).reshape(7,33,20,3)
rates=np.array([-145.,-75.,-30.,0.,30.,75.,145.])
joints=[1,2,3,4,5,6,8,9,10,15,16,17,26,27,28,30,31,32]
m=a['r3'];base=fk(m);P0=m.copy();P0[:,0,2,3]=0
d=np.zeros((7,57,20,3));reports=[]
for ir,rate in enumerate(rates):
 if rate==0:continue
 # Torso, pelvis and arms retain the T2 turning timing, normalized to R3.
 x=np.linspace(0,32,57);o=np.empty((57,20,3))
 for j in range(20):
  for k in range(3):o[:,j,k]=np.interp(x,np.arange(33),old[ir,:,j,k])
 m0=P0.copy()
 # Keep upper-body yaw compensation; avoid importing any R1 leg rotations.
 m0[:,1,:3,3]+=o[:,0,:]*np.array([.85,.45,.65])
 for ix,j in enumerate(joints[:12]):
  axis=o[:,ix+2]*np.array([1.,1.,1.])
  m0[:,j,:3,:3]=Rot.from_rotvec(axis).as_matrix()@m0[:,j,:3,:3]
 # Adjust support in curved world coordinates. Native root and actor rotation untouched.
 theta=np.deg2rad(rate)*np.arange(57)/100
 yy=Rot.from_rotvec(np.stack([np.zeros_like(theta),theta,np.zeros_like(theta)],axis=1)).as_matrix()
 vel=25/3.6*100;omega=np.deg2rad(rate)
 path=np.stack((vel/omega*(1-np.cos(theta)),np.zeros(57),vel/omega*np.sin(theta)),axis=1)
 for side,(_,_,j) in enumerate(LEGS):
  start=side*28;end=start+14; g0=fk(m0)
  # Set world-space sole orientation relative to heading at touchdown.
  worldq=yy[start]@base[start:end+1,j,:3,:3]
  sh=SHOES[side];vv=np.einsum('tij,vj->tvi',worldq,sh)
  vertex=np.argmin(vv[1:,:,1]+vv[:-1,:,1],axis=1)
  rolls=-np.einsum('tij,tj->ti',np.diff(worldq,axis=0),sh[vertex])
  anchor=yy[start]@g0[start,j,:3,3]+path[start]
  ankle=np.vstack([np.zeros((1,3)),rolls.cumsum(0)])+anchor
  ankle[:,1]=.055-vv[:,:,1].min(1)
  # gently shift weight toward a reachable stance instead of forcing knee length
  for k in range(start,end+1):
   idx=k-start; q=yy[k].T@worldq[idx];target=yy[k].T@(ankle[idx]-path[k]);gg=fk(m0[k]);h,kn,_=LEGS[side]
   reach=np.linalg.norm(m0[k,kn,:3,3])+np.linalg.norm(m0[k,j,:3,3])-.12
   dist=np.linalg.norm(target-gg[h,:3,3])
   if dist>reach:
    correction=unit(target-gg[h,:3,3])*(dist-reach)
    m0[k,1,:3,3]+=m0[k,0,:3,:3].T@correction
   leg_ik(m0[k],side,target,q)
  # Blend each leg correction from take-off to next touchdown across swing.
  # Start and end delta are relative to the revised upper body; use rotation-only
  # offsets, plus the same pelvis correction where needed.
  for bone in LEGS[side]:
   D=Rot.from_matrix(m0[[start,end],bone,:3,:3]@P0[[start,end],bone,:3,:3].transpose(0,2,1)).as_rotvec()
   for phase in range(15,28+28):
    k=(start+phase)%56
    blend=smooth((phase-14)/42)
    # decay the release correction over 12 frames, re-introduce touchdown over 12 frames
    u0=max(0.,1-(phase-14)/12); u1=max(0.,1-(56-phase)/12)
    dd=D[1]*smooth(u0)+D[0]*smooth(u1)
    m0[k,bone,:3,:3]=Rot.from_rotvec(dd).as_matrix()@P0[k,bone,:3,:3]
 # Adjust pelvis only as much as needed for clearance, including ground interpolation.
 m0[-1]=m0[0]
 for k in range(56):
  ymin=skin(fk(m0[k]))[:,1].min()
  if ymin<.04:m0[k,1,:3,3]+=m0[k,0,:3,:3].T@np.array([0,.04-ymin,0])
 m0[-1]=m0[0]
 # Quantify stance movement in actual circular world trajectory, not root in local space.
 g=fk(m0);verts=skin(g);world=np.einsum('tij,tvj->tvi',yy,verts)+path[:,None,:]
 slips=[]
 for side in range(2):
  start=side*28;w=world[start:start+15,IDS[side]]
  idx=(w[:-1,:,1]+w[1:,:,1]).argmin(1)
  v=np.diff(w,axis=0)[np.arange(14),idx][:,::2]
  slips.append(float(np.linalg.norm(v.cumsum(0),axis=1).max()*10))
 reports.append(dict(rate=rate,slip_mm=slips,minimum_floor_mm=float(verts[:,:,1].min()*10),max_pelvis_delta_cm=float(np.linalg.norm(m0[:,1,:3,3]-P0[:,1,:3,3],axis=1).max())))
 d[ir,:,0,:]=m0[:,1,:3,3]-P0[:,1,:3,3];d[ir,:,1,:]=o[:,1]
 for ix,j in enumerate(joints):d[ir,:,ix+2,:]=Rot.from_matrix(m0[:,j,:3,:3]@P0[:,j,:3,:3].transpose(0,2,1)).as_rotvec()
 d[ir,:,0,1]+=.20 # conservative 2 mm subkey-clearance allowance
 d[ir,-1]=d[ir,0]
print(json.dumps(reports,indent=2))
# generate only if rotation data bounded (contact correction is deliberately conservative).
assert np.max(np.linalg.norm(d[:,:,2:],axis=-1))<1.6
assert np.max(np.linalg.norm(d[:,:,0],axis=-1))<15
flat=d.flatten()
head=orig.split('static constexpr float pose')[0]
o=head+f'static constexpr float pose[{len(flat)}] = {{\n'
for i in range(0,len(flat),6):o+=', '.join(f'{v:.9e}f' for v in flat[i:i+6])+',\n'
o+='};\n}}\n'
(P/'integration/TurnR3Data.hpp').write_text(o)
(P/'integration/turn_verification.json').write_text(json.dumps(reports,indent=2))
