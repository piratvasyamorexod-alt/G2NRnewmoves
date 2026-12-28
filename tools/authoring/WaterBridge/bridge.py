"""Offline R1/V24 experiment. Native MAN data stay unchanged."""
import base as b
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from pathlib import Path
import json, os
A=Path(os.environ.get('G2NR_ANIMATIONS','newmoves/assets/animations'))
r=b.decode((A/'G2NR_SPRINT-S_RUNL.MAN').read_bytes())
w=b.decode((A/'G2NR_SPRINT_WADE-S_WALKWL.MAN').read_bytes())
def sample(a,p):
 n=len(a)-1; p=np.asarray(p)*n
 out=np.tile(np.eye(4),(len(p),34,1,1))
 for j in range(34):
  out[:,j,:3,:3]=Slerp(np.arange(n+1),R.from_matrix(a[:,j,:3,:3]))(p).as_matrix()
  for k in range(3):out[:,j,k,3]=np.interp(p,np.arange(n+1),a[:,j,k,3])
 out[:,0,2,3]=0
 return out
def bridge(a,c):
 n=36;t=np.linspace(0,1,n+1); q=b.quint(t)
 duration=n/50
 f0=50/(len(a)-1);f1=50/(len(c)-1)
 # integrate frequency in continuous phase; zero correction at both boundaries
 phase=duration*(f0*t+(f1-f0)*(2.5*t**4-3*t**5+t**6))
 phase+=(1-phase[-1])*b.quint(t)
 aa,cc=sample(a,phase),sample(c,phase)
 m=aa.copy()
 m[:,:,:3,3]=(1-q[:,None,None])*aa[:,:,:3,3]+q[:,None,None]*cc[:,:,:3,3]
 d=R.from_matrix((cc[:,:,:3,:3]@aa[:,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(n+1,34,3)
 m[:,:,:3,:3]=R.from_rotvec((d*q[:,None,None]).reshape(-1,3)).as_matrix().reshape(n+1,34,3,3)@aa[:,:,:3,:3]
 speed0=(a[-1,0,2,3]-a[0,0,2,3])*f0
 speed1=(c[-1,0,2,3]-c[0,0,2,3])*f1
 zz=duration*(speed0*t+(speed1-speed0)*(2.5*t**4-3*t**5+t**6))
 m[:,0,2,3]=zz
 baseline=m.copy()
 g=b.fk(m);v=b.skin(m)
 # Stance: hold actual rolling points of sole, and fade blend residual around
 # touchdown and lift-off. Use the original relative foot orientation.
 for side,(_,_,bone) in enumerate(b.LEGS):
  ids=b.IDS[side]
  sole=v[:,ids,1].min(1)
  active=sole<1.6
  starts=np.where(active & ~np.r_[False,active[:-1]])[0]
  for i in starts:
   j=i
   while j+1<len(active) and active[j+1]:j+=1
   if j-i<2:continue
   targets=g[i:j+1,bone,:3,3].copy()
   # Distribute any contact correction around anchor. Anchor remains close
   # to unchanged endpoint when this stance touches a seam.
   points=v[i:j+1,ids]-g[i:j+1,bone,None,:3,3]
   idx=((points[:-1,:,1]+points[1:,:,1])*.5).argmin(1)
   drift=np.diff(points,axis=0)[np.arange(j-i),idx]
   motion=np.vstack([np.zeros(3),np.cumsum(-drift,axis=0)])
   anchor=0 if i==0 else len(targets)-1 if j==n else len(targets)//2
   lock=targets[anchor]+motion-motion[anchor]
   delta=lock-targets
   delta[:,1]=0
   for k in range(max(1,i-4),min(n,j+5)):
    if k<i: corr=delta[0]*b.quint((k-i+4)/4)
    elif k>j: corr=delta[-1]*b.quint((j+4-k)/4)
    else:corr=delta[k-i]
    goal=g[k,bone,:3,3].copy()+corr
    goal[1]+=max(0,.1-sole[k])
    b.leg_ik(m[k],side,goal,g[k,bone,:3,:3])
 # exact authored endpoints, with normalized horizontal root
 m[0]=a[0];m[-1]=c[0]
 m[0,0,2,3]=0;m[-1,0,2,3]=zz[-1]
 return m,baseline,zz
def metrics(m):
 v=b.skin(m)
 rot=R.from_matrix((m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(len(m)-1,34,3)
 d={'floor_min_cm':float(v[:,:,1].min()),'leg_max_deg_per_key':float(np.rad2deg(np.linalg.norm(rot[:,26:],axis=-1)).max()),'travel_cm':float(m[-1,0,2,3]-m[0,0,2,3]),'contacts':[]}
 for side,ids in enumerate(b.IDS):
  vv=v[:,ids];floor=vv[:,:,1].min(1);active=floor<1.6
  for i in np.where(active & ~np.r_[False,active[:-1]])[0]:
   j=i
   while j+1<len(active) and active[j+1]:j+=1
   if j-i<2:continue
   x=vv[i:j+1];ix=(x[:-1,:,1]+x[1:,:,1]).argmin(1)
   vel=np.diff(x,axis=0)[np.arange(j-i),ix][:,[0,2]]
   d['contacts'].append([side,int(i),int(j),round(float(np.linalg.norm(np.cumsum(vel,0),axis=-1).max()),3)])
 return d
if __name__=='__main__':
 out=Path(os.environ.get('G2NR_WATER_OUT','water-work'));out.mkdir(parents=True,exist_ok=True)
 result={}
 for name,a,c in [('run_wade',r,w),('wade_run',w,r)]:
  m,base,z=bridge(a,c)
  result[name]={'before':metrics(base),'after':metrics(m)}
  result[name]['after_400hz']=metrics(b.interp(m)[::2])
  np.save(out/(name+'.npy'),m)
 print(json.dumps(result,indent=2))
 (out/'metrics.json').write_text(json.dumps(result,indent=2))
