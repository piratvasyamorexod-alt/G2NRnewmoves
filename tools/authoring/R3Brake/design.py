import os,sys,struct
from pathlib import Path
assert os.environ.get('G2NR_RIG'), 'Set G2NR_RIG to user-supplied rig bundle'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import base as b, numpy as np
from scipy.spatial.transform import Rotation as R
a=Path(os.environ['R3_BRAKE_BASE'])
out=Path(os.environ['R3_BRAKE_OUT']);out.mkdir(parents=True,exist_ok=True); names=[f'T_{mode}{foot}_2_{mode}' for mode in ('RUN','MAGRUN') for foot in 'LR']
def corrective_ik(m,side,goal,rotation):
 h,k,j=b.LEGS[side];g=b.fk(m);hip,knee,ank=g[[h,k,j],:3,3]
 l1=np.linalg.norm(knee-hip);l2=np.linalg.norm(ank-knee)
 d=goal-hip;ln=np.linalg.norm(d);u=b.unit(d);l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
 old_u=b.unit(ank-hip);bend=b.unit(knee-hip-old_u*((knee-hip)@old_u));bend=b.align(old_u,u)@bend
 a=(l1*l1-l2*l2+l*l)/(2*l);nk=hip+u*a+bend*np.sqrt(max(0,l1*l1-a*a))
 b.set_world(m,h,b.align(knee-hip,nk-hip)@g[h,:3,:3]);g=b.fk(m)
 b.set_world(m,k,b.align(g[j,:3,3]-g[k,:3,3],hip+u*l-g[k,:3,3])@g[k,:3,:3])
 b.set_world(m,j,rotation)
 return np.linalg.norm(goal-b.fk(m)[j,:3,3])
def design(name):
 old=b.decode((a/f'G2NR_SPRINT_R3-{name}.MAN').read_bytes()); ref=b.decode((a/f'G2NR_SPRINT-{name}.MAN').read_bytes())
 # preserve original 26 sample R1 timebase, but direct R3 contact pose.
 n=len(ref);assert n==26
 c=ref.copy(); rg=b.fk(ref); og=b.fk(old)
 refV=b.skin(ref)
 qdiff=R.from_matrix(old[0,:,:3,:3]@ref[0,:,:3,:3].transpose(0,2,1)).as_rotvec()
 posdiff=old[0,:,:3,3]-ref[0,:,:3,3]
 # Exact initial and terminal poses, decelerate from 25 km/h without full-speed extra step.
 z=ref[:,0,2,3]-ref[0,0,2,3]; scale=(old[1,0,2,3]-old[0,0,2,3])/(z[1]-z[0])
 # old R3 first step velocity 6.92 m/s; target ~0.88m stop.
 newz=z*scale;deltaEnd=newz[-1]-z[-1]
 print(name,'scale',scale,'distance cm',newz[-1])
 side0=0 if 'L_2_' in name else 1
 footgoals=np.zeros((n,2,3)); footrot=np.zeros((n,2,3,3))
 shoeloc=[]
 for side,(_,_,j) in enumerate(b.LEGS):
  ids=b.IDS[side];shoeloc.append((b.V[ids]-b.bind[j,:3,3])@b.bind[j,:3,:3])
  off=og[0,j,:3,3]-rg[0,j,:3,3]
  # Retain rolling contact of leading foot until weight transfer;
  # move second foot location to new final center before its contact.
  releaseStart=10 if side==side0 else 0; releaseEnd=20 if side==side0 else 11
  # Foot rotation starts exact R3 and converges to original R1 by f8.
  dr=R.from_matrix(og[0,j,:3,:3]@rg[0,j,:3,:3].T).as_rotvec()
  for i in range(n):
   w=1-float(b.quint(i/8))
   footrot[i,side]=R.from_rotvec(dr*w).as_matrix()@rg[i,j,:3,:3]
   k=float(b.quint((i-releaseStart)/(releaseEnd-releaseStart)))
   shift=off*(1-k)+np.array([0,0,deltaEnd])*k
   footgoals[i,side]=rg[i,j,:3,3]+shift
   # shoe sole remains at the same measured height as original (plus exact initial difference).
   baseMin=refV[i,ids,1].min(); initialMin=b.skin(old[:1])[0,ids,1].min()
   minY=baseMin+(initialMin-refV[0,ids,1].min())*w
   offY=(shoeloc[-1]@footrot[i,side].T)[:,1].min()
   footgoals[i,side,1]=minY-offY
 for i in range(n):
  w=1-float(b.quint(i/9));c[i,:,:3,:3]=R.from_rotvec(qdiff*w).as_matrix()@ref[i,:,:3,:3]
  c[i,:,:3,3]=ref[i,:,:3,3]+posdiff*w;c[i,0,2,3]=old[0,0,2,3]+newz[i]
  # minimal root lowering on support, avoid unreachable ankle targets and preserve existing root motion envelope.
  if i==0: c[i]=old[0];continue
  if i==n-1:
   c[i]=old[-1];c[i,0,2,3]=old[0,0,2,3]+newz[i];continue
  gg=b.fk(c[i]);lower=0
  for side,(h,k,j) in enumerate(b.LEGS):
   hip=gg[h,:3,3];t=footgoals[i,side];l=np.linalg.norm(gg[k,:3,3]-hip)+np.linalg.norm(gg[j,:3,3]-gg[k,:3,3])-.2
   hd=np.linalg.norm((hip-t)[[0,2]]);maxY=np.sqrt(max(0,l*l-hd*hd))
   lower=max(lower,hip[1]-t[1]-maxY)
  c[i,0,1,3]-=max(0,lower)
  for side in range(2):
   err=corrective_ik(c[i],side,footgoals[i,side],footrot[i,side])
   if err>.2: print('reach error',i,side,err)
 # Intermediate ground clearance, preserve entry/exit. Small root correction, same as previous.
 for _ in range(3):
  cc=b.interp(c);v=b.skin(cc);y=v[:,:,1].min(1);lift=np.zeros(n)
  for j,yy in enumerate(y):
   if yy>=-.3 or j==0 or j==len(y)-1:continue
   f=j/16;k=int(f);u=f-k
   free=(1-u if k>0 else 0)+(u if k+1<n-1 else 0)
   if free<=1e-8:continue
   amt=(-.3-yy)/free
   if k>0:lift[k]=max(lift[k],amt)
   if k+1<n-1:lift[k+1]=max(lift[k+1],amt)
  c[:,0,1,3]+=lift
 v=b.skin(b.interp(c));gg=b.fk(c)
 for side in range(2):
  ids=b.IDS[side];print('foot',side,'reach max',np.linalg.norm(gg[:,b.LEGS[side][2],:3,3][1:-1]-footgoals[1:-1,side],axis=1).max(),'floor min',v[:,ids,1].min())
 print('mesh floor',v[:,:,1].min(),'min root y',c[:,0,1,3].min(),'base min',ref[:,0,1,3].min())
 for j in [1,26,27,28,30,31,32]:
  q=R.from_matrix(c[:,j,:3,:3]);print(j,round(np.max((q[:-1].inv()*q[1:]).magnitude()*180/np.pi),2))
 np.savez_compressed(out/(name+'.npz'),old=old,ref=ref,new=c)
for name in names:design(name)
