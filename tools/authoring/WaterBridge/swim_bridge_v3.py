"""Revised swim exit: compact support placement, heel-to-sole loading, native V24 stance phase."""
from swim_bridge_v2 import *
END=35; N=52; TOUCH=35

def exit_v3():
 n=N;touch=TOUCH;t=np.arange(n+1);u=t/n
 q=b.quint((t-4)/(n-7))
 a=cycle_sample(sw,4+35*t/50);a[:,0,1,3]+=65
 # End during the right stance, not its exaggerated toe-off.
 c=sample(w,.46+(END/(len(w)-1)-.46)*u)
 m=rotmix(a,c,q)
 v0=35*(sw[5,0,2,3]-sw[4,0,2,3]);v1=50*(w[END+1,0,2,3]-w[END,0,2,3])
 speed=PchipInterpolator([0,5,12,22,30,35,41,46,52],[v0,255,140,110,95,90,116,166,v1])
 rootz=(speed.antiderivative()(t)-speed.antiderivative()(0))/50
 height=PchipInterpolator([0,6,14,24,30,35,40,45,49,52],[a[0,0,1,3],57,59,61,62,64,70,80,87,w[END,0,1,3]])(t)
 m[:,0,2,3]=rootz;m[:,0,1,3]=height
 m[0]=a[0];m[0,0,2,3]=0;m[-1]=w[END];m[-1,0,2,3]=rootz[-1]
 g=b.fk(m);v=b.skin(m)
 # Keep the right shoe near horizontal before reaching ground.
 side=1;h,k,j=b.LEGS[side];ids=b.IDS[side]
 baseRot=g[:,j,:3,:3].copy();ank=g[:,j,:3,3].copy()
 flat=b.fk(w[27])[j,:3,:3];heel=b.fk(w[20])[j,:3,:3]
 for f in range(1,n):
  if f<=touch:
   desired=mixrot(heel,flat,b.quint((f-touch+5)/5))
   baseRot[f]=baseRot[f] if f<=3 else mixrot(baseRot[3],desired,b.quint((f-3)/16))
  else:
   baseRot[f]=mixrot(flat,baseRot[-1],b.quint((f-touch)/(n-touch)))
 local=(v[:,ids]-g[:,j,None,:3,3])@g[:,j,:3,:3]
 points=local@baseRot.transpose(0,2,1)
 section=points[touch:]
 ix=(section[:-1,:,1]+section[1:,:,1]).argmin(1)
 drift=np.diff(section,axis=0)[np.arange(len(ix)),ix]
 motion=np.vstack([np.zeros(3),np.cumsum(-drift,axis=0)])
 lock=ank[-1]+motion-motion[-1]
 lock[:,1]=.35-section[:,:,1].min(1)
 lock[:,1]+=b.quint((t[touch:]-touch)/(n-touch))*(ank[-1,1]-lock[-1,1])
 rel0=ank[0,2]-rootz[0];relend=lock[0,2]-rootz[touch]
 relz=PchipInterpolator([0,6,12,18,24,29,touch],[rel0,-77,-57,-34,-13,relend-3,relend])(t[:touch+1])
 clear=PchipInterpolator([0,5,10,16,22,28,32,touch],[v[0,ids,1].min(),17,12,9,7,5,2,.35])(t[:touch+1])
 for f in range(1,touch):
  s=b.quint((f-2)/8)
  goal=ank[f].copy()
  goal[2]=(1-s)*goal[2]+s*(rootz[f]+relz[f])
  goal[0]=(1-s)*goal[0]+s*lock[0,0]
  desired=clear[f]-points[f,:,1].min()
  goal[1]=(1-s)*goal[1]+s*desired
  fl=b.quint((f-29)/(touch-29))
  goal[2]=(1-fl)*goal[2]+fl*lock[0,2]
  goal[0]=(1-fl)*goal[0]+fl*lock[0,0]
  goal[1]=max(goal[1],clear[f]-points[f,:,1].min())
  ik_forward(m[f],side,goal,baseRot[f])
 for f in range(touch,n):ik_forward(m[f],side,lock[f-touch],baseRot[f])
 # Left follows in the water; no toe-first secondary step while loading weight.
 g=b.fk(m);v=b.skin(m)
 side=0;h,k,j=b.LEGS[side];ids=b.IDS[side];ank=g[:,j,:3,3].copy()
 zfinal=ank[-1,2]-rootz[-1]
 zpath=PchipInterpolator([18,24,30,35,40,46,52],[ank[18,2]-rootz[18],-70,-50,-32,-12,10,zfinal])
 ypath=PchipInterpolator([18,24,30,35,40,46,52],[v[18,ids,1].min(),25,17,13,12,10,v[-1,ids,1].min()])
 for f in range(1,n):
  s=b.quint((f-18)/8); r=g[f,j,:3,:3] if f<=15 else mixrot(g[15,j,:3,:3],g[-1,j,:3,:3],b.quint((f-15)/13))
  pt=(v[f,ids]-g[f,j,:3,3])@g[f,j,:3,:3]@r.T
  goal=ank[f].copy()
  if f>=18:
   goal[2]=(1-s)*goal[2]+s*(rootz[f]+zpath(f))
   goal[0]=(1-s)*goal[0]+s*ank[-1,0]
   goal[1]=(1-s)*goal[1]+s*(ypath(f)-pt[:,1].min())
  goal[1]=max(goal[1],.35-pt[:,1].min())
  hip=g[f,h,:3,3]
  l1=np.linalg.norm(g[f,k,:3,3]-hip);l2=np.linalg.norm(g[f,j,:3,3]-g[f,k,:3,3])
  maxlen=np.sqrt(l1*l1+l2*l2-2*l1*l2*np.cos(np.deg2rad(155)))
  horiz=np.linalg.norm((goal-hip)[[0,2]])
  if horiz<maxlen and goal[1]<hip[1]:goal[1]=max(goal[1],hip[1]-np.sqrt(maxlen*maxlen-horiz*horiz))
  if f>=16 or goal[1]>ank[f,1]+.01:ik_forward(m[f],side,goal,r)
 # Align anatomical hinge plane, preserving world joint locations.
 for f in range(1,n):
  strength=.85*b.quint(f/10)*b.quint((n-f)/7)
  for side,(h,k,j) in enumerate(b.LEGS):
   if side==0 and f<16:continue
   g=b.fk(m[f]);upper=b.unit(g[k,:3,3]-g[h,:3,3]);lower=b.unit(g[j,:3,3]-g[k,:3,3]);normal=b.unit(np.cross(upper,lower))
   if np.linalg.norm(normal)<.9:continue
   def aligned(bone,axis):
    current=g[bone,:3,1];current=b.unit(current-axis*(current@axis))
    ang=np.arctan2(axis@np.cross(current,normal),np.clip(current@normal,-1,1))
    return R.from_rotvec(axis*ang*strength*(b.quint((f-16)/8) if side==0 else 1)).as_matrix()@g[bone,:3,:3]
   upperR=aligned(h,upper);lowerR=aligned(k,lower);footR=g[j,:3,:3].copy()
   b.set_world(m[f],h,upperR);b.set_world(m[f],k,lowerR);b.set_world(m[f],j,footR)
 return m

def continuation():
 # Rephase the authored wade cycle at the exact exit endpoint.
 tail=w[1:END+1].copy();tail[:,0,2,3]+=w[-1,0,2,3]-w[0,0,2,3]
 return np.concatenate([w[END:],tail],axis=0)

if __name__=='__main__':
 m=exit_v3();metrics(m);np.save('swim_wade_v3.npy',m)
 g=b.fk(m);v=b.skin(m)
 for s,(_,_,j) in enumerate(b.LEGS):
  print('side',s)
  for f in range(0,len(m),3):
   vv=v[f,b.IDS[s]];heel=vv[vv[:,2]<np.quantile(vv[:,2],.25),1].min();toe=vv[vv[:,2]>np.quantile(vv[:,2],.75),1].min()
   print(f,round(g[f,j,2,3]-m[f,0,2,3],1),round(vv[:,1].min(),1),round(heel-toe,1))
