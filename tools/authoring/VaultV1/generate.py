from pathlib import Path
import numpy as np,sys
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R,Slerp
BASE=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(BASE/'tools/authoring/V6/source'));import rig
D=BASE/'assets/animations'
names,P,bind,*_=rig.load_mdh(D/'G2NR_SPRINT.MDH')
run=rig.load_man(D/'G2NR_SPRINT-S_RUNL.MAN')['local'];run[:,:,:3,:3]=np.swapaxes(run[:,:,:3,:3],-1,-2)
climb=rig.load_man(D/"G2NR_SPRINT_CLIMB-T_HANG_2_STAND.MAN")["local"];climb[:,:,:3,:3]=np.swapaxes(climb[:,:,:3,:3],-1,-2);handrot=rig.global_mats(climb,P)[15,18,:3,:3]
# 50 Hz; 0..53 includes approach, vault, running recovery
t=np.arange(54.); n=len(t)
def interp(keys,vals):return PchipInterpolator(keys,np.asarray(vals),axis=0)(t)
def ease(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def seg(i,a,b):return ease((i-a)/(b-a))
def unit(v):return v/max(1e-8,np.linalg.norm(v))
def align(a,b):
 a,b=unit(a),unit(b);v=np.cross(a,b);nn=np.linalg.norm(v)
 return R.from_rotvec(v/max(nn,1e-12)*np.arctan2(nn,a@b)).as_matrix()
def fk(m):return rig.global_mats(m,P)
def setworld(m,j,r):
 g=fk(m);m[j,:3,:3]=g[P[j],:3,:3].T@r
def ik(m,joints,goal,orient,pole,blend=1):
 h,k,j=joints;g=fk(m);hp,kn,an=g[[h,k,j],:3,3];l1=np.linalg.norm(kn-hp);l2=np.linalg.norm(an-kn)
 d=goal-hp;ln=np.linalg.norm(d);u=unit(d);l=np.clip(ln,abs(l1-l2)+.3,l1+l2-.8)
 pp=pole-u*(pole@u);pp=unit(pp);old=unit(kn-hp-u*((kn-hp)@u));pp=unit(old*(1-blend)+pp*blend)
 a=(l1*l1-l2*l2+l*l)/(2*l);nk=hp+u*a+pp*np.sqrt(max(0,l1*l1-a*a))
 setworld(m,h,align(kn-hp,nk-hp)@g[h,:3,:3]);g=fk(m);setworld(m,k,align(g[j,:3,3]-g[k,:3,3],hp+u*l-g[k,:3,3])@g[k,:3,:3]);setworld(m,j,orient)
 return np.linalg.norm(fk(m)[j,:3,3]-goal)
# Run enters at phase 4; exits at phase 0, with exact authored gait at both ends.
def gait(ph):
 ph=ph%32;i=int(ph);w=ph-i
 m=run[i].copy()
 for j in range(len(P)):
  m[j,:3,:3]=Slerp([0,1],R.from_matrix(run[i:i+2,j,:3,:3]))([w]).as_matrix()[0]
  m[j,:3,3]=run[i,j,:3,3]*(1-w)+run[i+1,j,:3,3]*w
 m[0,2,3]=0
 return m
rootz=interp([0,8,12,16,20,24,28,32,36,40,44,53],[-165,-89,-57,-26,5,39,73,109,145,185,225,319])
rooty=interp([0,6,9,13,17,21,25,30,35,39,44,53],[96.38,96.38,94,109,121,128,129,120,100,95,96.38,96.38])
rootx=interp([0,9,14,20,26,34,44,53],[0,0,-2,-9,-10,-2,0,0])
# Pitch and lean produce one-handed load transfer; no major twist on exit.
pitch=interp([0,7,10,14,17,21,25,29,34,40,53],[0,0,8,33,57,65,58,32,8,0,0])
roll=interp([0,10,14,18,22,26,30,36,53],[0,0,-10,-27,-32,-22,-8,0,0])
yaw=interp([0,10,15,20,25,29,35,53],[0,0,0,-6,-10,-6,0,0])
# Ankle choreography (height includes boot clearance). One lead knee folds, trailing leg follows.
# Obstacle spans z 0..32, top y80. Hand anchor x=32,z=12,y=87.
lpts=interp([0,7,10,13,16,19,22,25,28,31,34,37,42,53],[
[-10,14,-130],[-10,16,-120],[-11,25,-118],[-14,50,-89],[-24,88,-57],[-30,110,-18],[-33,112,23],[-30,101,64],[-26,83,98],[-21,52,136],[-14,20,168],[-12,16,169],[-10,15,188],[-10,14,350]])
rpts=interp([0,7,10,13,16,19,22,25,28,31,34,37,42,53],[
[10,73,-222],[10,25,-94],[9,14,-69],[9,30,-69],[10,76,-61],[12,102,-35],[6,108,5],[-5,111,41],[-7,96,74],[5,68,106],[13,40,140],[13,22,166],[10,53,165],[10,73,262]])
rhpts=interp([0,9,13,15,16,20,22,25,27,31,36,42,53],[
[28,128,-108],[32,110,-55],[36,102,-7],[36,88,20],[36,86.2,20],[36,86.2,20],[36,101,32],[35,119,63],[28,118,78],[30,122,87],[33,105,143],[31,116,209],[30,130,372]])
lhpts=interp([0,9,13,17,21,25,29,33,38,53],[
[-32,97,-180],[-30,100,-108],[-38,125,-47],[-46,138,-9],[-52,146,34],[-44,139,82],[-34,125,124],[-28,110,156],[-32,110,195],[-34,99,305]])
poses=[];errors=[]
for i in range(n):
 phase=interp([0,8,36,44,53],[4,12,15,23,32])[i]
 m=gait(phase);m[0,:3,3]=[rootx[i],rooty[i],rootz[i]]
 # Remove gait pelvis bob through center: keep start & end pose, use original rig translations.
 w=seg(i,5,11)*(1-seg(i,35,43))
 m[1,:3,3]=m[1,:3,3]*(1-w)+run[0,1,:3,3]*w
 g=fk(m);bb=R.from_euler('zxy',[roll[i],pitch[i]*.32,yaw[i]],degrees=True).as_matrix()
 setworld(m,1,bb@g[1,:3,:3])
 # torso flex mostly through lower spine, head follows more gently
 for j,amount in [(2,.32),(3,.24),(4,.12)]:
  g=fk(m);setworld(m,j,R.from_euler('x',pitch[i]*amount,degrees=True).as_matrix()@g[j,:3,:3])
 # ankle orientation from running pose, turned toes forward/up during flight
 g=fk(m)
 er=[]
 for joint,goal,sgn in [((26,27,28),lpts[i],-1),((30,31,32),rpts[i],1)]:
  k=joint[-1];w=seg(i,4,10)*(1-seg(i,38,45))
  goal=g[k,:3,3]*(1-w)+goal*w
  # Local foot axes: X downward, Y lateral, Z forward.
  flat=np.array([[0,1,0],[-1,0,0],[0,0,1]],float)
  # foot orientation close to flat during flight, slight toe upswing
  ang=interp([0,10,17,23,29,35,42,53],[0,-5,-22,-9,10,10,0,0])[i]
  target=R.from_euler('x',ang,degrees=True).as_matrix()@flat
  rr=Slerp([0,1],R.from_matrix(np.stack([g[k,:3,:3],target])))([w]).as_matrix()[0]
  er.append(ik(m,joint,goal,rr,np.array([.22*sgn,0,1.]),w))
 g=fk(m)
 # Right palm orientation approximates vertical arm with fingers forward.
 # use hand local basis from native climb frame; set explicit arm target in world.
 for joint,goal,sgn in [((9,10,11),lhpts[i],-1),((16,17,18),rhpts[i],1)]:
  k=joint[-1];w=seg(i,6,13)*(1-seg(i,34,42))
  goal=g[k,:3,3]*(1-w)+goal*w
  # Original hand orientation is kept if not planting. Right fingertips point forward.
  rr=g[k,:3,:3]
  if k==18:
   contact=seg(i,11,15)*(1-seg(i,20,25))
   # Native high climb hand orientation already points fingertips across the top surface.
   rr=Slerp([0,1],R.from_matrix(np.stack([rr,handrot])))([contact]).as_matrix()[0]
  er.append(ik(m,joint,goal,rr,np.array([sgn*.6,-.15,-1.]),w))
 poses.append(m);errors.append(er)
np.save(Path(__file__).with_name('poses.npy'),poses);print('max IK error',np.max(errors,axis=0))
