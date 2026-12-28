"""Offline water surface-to-bed transition; exact native swim, exact authored wade."""
from swim_native import decode_native
import base as b
from bridge import w,r,sample
from scipy.spatial.transform import Rotation as R
import numpy as np
from pathlib import Path
sw,sfps,_,_=decode_native('HUMANS-S_SWIMF.MAN')
def cycle_sample(a,frames):
 n=len(a)
 f=np.asarray(frames)%n
 # last to first pose, endpoint interpolated continuous
 m=sample(np.concatenate([a,a[:1]],axis=0),f/n)
 return m
def rotmix(a,c,q):
 p=a.copy()
 p[:,:,:3,3]=(1-q[:,None,None])*a[:,:,:3,3]+q[:,None,None]*c[:,:,:3,3]
 d=R.from_matrix((c[:,:,:3,:3]@a[:,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(len(p),34,3)
 p[:,:,:3,:3]=R.from_rotvec((d*q[:,None,None]).reshape(-1,3)).as_matrix().reshape(len(p),34,3,3)@a[:,:,:3,:3]
 return p
def leg_pole(m,side,goal,rotation,previous):
 h,k,j=b.LEGS[side]
 g=b.fk(m);hip,knee,ank=g[[h,k,j],:3,3];l1=np.linalg.norm(knee-hip);l2=np.linalg.norm(ank-knee)
 d=goal-hip;ln=np.linalg.norm(d);u=b.unit(d);l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
 base=knee-hip-u*((knee-hip)@u)
 # Anatomical knee bending direction: forward while standing, downward while prone.
 # Transport the last bend-plane vector to avoid a 180 degree pole flip.
 if previous is not None:
  prev=previous-u*(previous@u)
  if np.linalg.norm(prev)>.1:
   if np.dot(prev,base)<0: base=-base
   pole=b.unit(.7*b.unit(prev)+.3*b.unit(base))
  else:pole=b.unit(base)
 else:pole=b.unit(base)
 if np.linalg.norm(pole)<.5:pole=b.unit(np.cross(u,[1,0,0]))
 a=(l1*l1-l2*l2+l*l)/(2*l)
 nk=hip+u*a+pole*np.sqrt(max(0,l1*l1-a*a))
 b.set_world(m,h,b.align(knee-hip,nk-hip)@g[h,:3,:3])
 g=b.fk(m)
 b.set_world(m,k,b.align(g[j,:3,3]-g[k,:3,3],hip+u*l-g[k,:3,3])@g[k,:3,:3])
 b.set_world(m,j,rotation)
 return pole
def create(exit=True):
 n=45
 t=np.linspace(0,1,n+1);q=b.quint((t-.05)/.9)
 # Unchanged native forward swim is clocked at 35 Hz by Y (25 Hz x 1.4).
 # Start the exit during one downward kick, finish the other arm stroke.
 # Entry from wade takes a forward step, then continues the swim stroke.
 sframes=4+35*(n/50)*t # for exit
 if not exit:sframes=4+35*(n/50)*(t-1)
 a=cycle_sample(sw,sframes)
 a[:,0,1,3]+=65 # preview water plane relative to bed; engine anchor separately validated.
 # target wade phase: one step's progression to left contact
 if exit:wp=.5+.5*t
 else:wp=.5*t
 c=sample(w,wp)
 if exit:
  m=rotmix(a,c,q)
  v0=35*(sw[5,0,2,3]-sw[4,0,2,3]);v1=50*(w[1,0,2,3]-w[0,0,2,3])
 else:
  m=rotmix(c,a,q)
  v0=50*(w[1,0,2,3]-w[0,0,2,3]);v1=35*(sw[5,0,2,3]-sw[4,0,2,3])
 # smooth root progress in ground coordinates (preview, not physics!)
 m[:,0,2,3]=n/50*(v0*t+(v1-v0)*(2.5*t**4-3*t**5+t**6))
 g=b.fk(m);mesh=b.skin(m)
 # Author distinct support and recovery paths in world space while preserving
 # native stroke and exact V24 endpoints. Contact target rolls with shoe.
 for side,(_,_,bone) in enumerate(b.LEGS):
  ids=b.IDS[side];points=mesh[:,ids]-g[:,bone,None,:3,3]
  rot=g[:,bone,:3,:3]
  ankle=g[:,bone,:3,3].copy()
  sole=mesh[:,ids,1].min(1)
  prev=None
  if exit and side==1:
   # Right leg reaches under pelvis and carries weight until the left foot lands.
   touch=28
   section=points[touch:]
   ix=(section[:-1,:,1]+section[1:,:,1]).argmin(1)
   drift=np.diff(section,axis=0)[np.arange(len(ix)),ix]
   pos=np.vstack([np.zeros(3),np.cumsum(-drift,axis=0)])
   contact=ankle[-1]+pos-pos[-1]
   for k in range(1,n):
    if k>=touch:
     weight=1.;goal=contact[k-touch].copy()
    else:
     weight=b.quint((k-6)/(touch-6));goal=(1-weight)*ankle[k]+weight*contact[0]
    # The foot rotates naturally. Keep a little clearance before touchdown.
    if k>=touch: clearance=.18+(sole[-1]-.18)*b.quint((k-touch)/(n-touch))
    else: clearance=max(.18,sole[k])*(1-weight)+5*np.sin(np.pi*weight)
    goal[1]=clearance-points[k,:,1].min()
    prev=leg_pole(m[k],side,goal,rot[k],prev)
  elif exit and side==0:
   for k in range(1,n):
    # Late recovering left foot stays airborne and lands into the exact wade key.
    support=b.quint((k-31)/(n-31))
    goal=(1-support)*ankle[k]+support*ankle[-1]
    floor=max(sole[k],8*np.sin(np.pi*np.clip((k-15)/(n-15),0,1))**2,.12)
    goal[1]=floor-points[k,:,1].min()
    prev=leg_pole(m[k],side,goal,rot[k],prev)
  elif not exit and side==0:
   # Start on left support and make one real push before flotation.
   release=15;section=points[:release+1]
   ix=(section[:-1,:,1]+section[1:,:,1]).argmin(1)
   drift=np.diff(section,axis=0)[np.arange(len(ix)),ix]
   lock=ankle[0]+np.vstack([np.zeros(3),np.cumsum(-drift,axis=0)])
   for k in range(1,n):
    if k<=release:goal=lock[k].copy();clearance=.12
    else:
     qrel=b.quint((k-release)/8);goal=(1-qrel)*lock[-1]+qrel*ankle[k]
     clearance=max(.12,sole[k],5*np.sin(np.pi*qrel))
    goal[1]=clearance-points[k,:,1].min()
    prev=leg_pole(m[k],side,goal,rot[k],prev)
  else:
   # Trailing right foot follows momentum into the swimming kick without
   # inventing a second planted step on the disappearing bed.
   for k in range(1,n):
    goal=ankle[k].copy();floor=max(.12,sole[k],5*np.sin(np.pi*k/n)**2)
    goal[1]=floor-points[k,:,1].min();prev=leg_pole(m[k],side,goal,rot[k],prev)
 return m
if __name__=='__main__':
 for name,ex in [('swim_wade',True),('wade_swim',False)]:
  m=create(ex);np.save('water-work/'+name+'.npy',m);v=b.skin(m);g=b.fk(m)
  print(name,'floor',v[:,:,1].min(),'travel',m[-1,0,2,3])
  for i in range(0,len(m),5):
   print(i,'root',m[i,0,:3,3].round(1),'feet relative',[(g[i,j,:3,3]-m[i,0,:3,3]).round(1) for j in [28,32]],'sole',[round(v[i,k,1].min(),1) for k in b.IDS])
