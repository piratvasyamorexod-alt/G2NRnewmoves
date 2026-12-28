"""Water exit: anatomically constrained forward knee draw, then planted-foot extension."""
from swim_bridge import *
from scipy.interpolate import PchipInterpolator
# Sagittal knee angles are thigh and calf vectors from vertical down, positive forward.
def angle_yz(v):return np.arctan2(v[2],-v[1])
def angle_dir(angle,x=0):
 return np.array([x,-np.cos(angle)*np.sqrt(max(0,1-x*x)),np.sin(angle)*np.sqrt(max(0,1-x*x))])
def ik_forward(m,side,goal,rotation):
 h,k,j=b.LEGS[side];g=b.fk(m);hip,knee,ank=g[[h,k,j],:3,3]
 l1=np.linalg.norm(knee-hip);l2=np.linalg.norm(ank-knee)
 u=b.unit(goal-hip);l=np.clip(np.linalg.norm(goal-hip),abs(l1-l2)+.04,l1+l2-.08)
 # Keep knee bending forward in the sagittal plane, never solve using a flipping pole.
 pole=b.unit(np.array([0.,0.,1.])-u*u[2])
 if np.linalg.norm(pole)<.5:pole=np.array([0.,-1.,0.])
 a=(l1*l1-l2*l2+l*l)/(2*l)
 nk=hip+u*a+pole*np.sqrt(max(0,l1*l1-a*a))
 b.set_world(m,h,b.align(knee-hip,nk-hip)@g[h,:3,:3])
 g=b.fk(m)
 b.set_world(m,k,b.align(g[j,:3,3]-g[k,:3,3],hip+u*l-g[k,:3,3])@g[k,:3,:3])
 b.set_world(m,j,rotation)
 return nk
def direct_angles(m,side,theta1,theta2,lat1,lat2,rotation):
 h,k,j=b.LEGS[side];g=b.fk(m);hip,knee,ank=g[[h,k,j],:3,3]
 d1=angle_dir(theta1,lat1);d2=angle_dir(theta2,lat2)
 b.set_world(m,h,b.align(knee-hip,d1)@g[h,:3,:3])
 g=b.fk(m)
 b.set_world(m,k,b.align(g[j,:3,3]-g[k,:3,3],d2)@g[k,:3,:3])
 b.set_world(m,j,rotation)
def mixrot(a,c,s):return R.from_rotvec(s*R.from_matrix(c@a.T).as_rotvec()).as_matrix()@a
def exit_v2():
 # 0.96 seconds: resistance slows forward travel before contact; push to V24.
 n=52;touch=30;t=np.arange(n+1);u=t/n
 q=b.quint((t-4)/(n-7))
 a=cycle_sample(sw,4+35*t/50);a[:,0,1,3]+=65
 c=sample(w,.5+.5*u)
 m=rotmix(a,c,q)
 v0=35*(sw[5,0,2,3]-sw[4,0,2,3]);v1=50*(w[1,0,2,3]-w[0,0,2,3])
 speed=PchipInterpolator([0,5,12,24,30,37,44,52],[v0,265,138,130,148,185,223,v1])
 rootz=(speed.antiderivative()(t)-speed.antiderivative()(0))/50
 height=PchipInterpolator([0,6,14,22,30,37,45,49,52],[a[0,0,1,3],57,61,67,71,77,85,87.6,w[0,0,1,3]])(t)
 m[:,0,2,3]=rootz;m[:,0,1,3]=height
 # Match native endpoints exactly; root height uses water-plane preview reference.
 m[0]=a[0];m[0,0,2,3]=0;m[-1]=w[0];m[-1,0,2,3]=rootz[-1]
 g=b.fk(m);v=b.skin(m)
 # Right foot: arrive flat on bed as pelvis is still flexed.
 side=1;h,k,j=b.LEGS[side];ids=b.IDS[side]
 baseRot=g[:,j,:3,:3].copy();ank=g[:,j,:3,3].copy()
 plantedRot=b.fk(w[20])[j,:3,:3]
 for f in range(5,touch+1):
  baseRot[f]=mixrot(baseRot[f],plantedRot,b.quint((f-4)/(touch-14)))
 for f in range(touch+1,n):
  baseRot[f]=mixrot(plantedRot,baseRot[f],b.quint((f-touch)/(n-touch)))
 baseRot[-1]=g[-1,j,:3,:3]
 # Rigidly skinned shoe points in world, independent of ankle translation.
 local=(v[:,ids]-g[:,j,None,:3,3])@g[:,j,:3,:3]
 points=local@baseRot.transpose(0,2,1)
 section=points[touch:]
 ix=(section[:-1,:,1]+section[1:,:,1]).argmin(1)
 drift=np.diff(section,axis=0)[np.arange(len(ix)),ix]
 motion=np.vstack([np.zeros(3),np.cumsum(-drift,axis=0)])
 lock=ank[-1]+motion-motion[-1]
 lock[:,1]=.15-section[:,:,1].min(1)
 lock[:,1]+=b.quint((t[touch:]-touch)/(n-touch))*(ank[-1,1]-lock[-1,1])
 # The ankle travels on a deliberate arc, never approaches the hip closely.
 # Ground-facing shoe orientation is acquired before the knee draw.
 rel0=ank[0,2]-rootz[0]
 relend=lock[0,2]-rootz[touch]
 relz=PchipInterpolator([0,6,12,18,24,touch],[rel0,-78,-58,-20,12,relend])(t[:touch+1])
 # A few centimetres of clearance under the toes, not knee-to-chest folding.
 clear=PchipInterpolator([0,5,10,16,22,26,28,touch],[v[0,ids,1].min(),16,10,5,4.2,3.8,3.2,.15])(t[:touch+1])
 for f in range(1,touch):
  s=b.quint((f-2)/6)
  goal=ank[f].copy()
  goal[2]=(1-s)*goal[2]+s*(rootz[f]+relz[f])
  goal[0]=(1-s)*goal[0]+s*lock[0,0]
  desired=clear[f]-points[f,:,1].min()
  goal[1]=(1-s)*goal[1]+s*desired
  fl=b.quint((f-22)/(touch-24))
  goal[2]=(1-fl)*goal[2]+fl*lock[0,2]
  goal[0]=(1-fl)*goal[0]+fl*lock[0,0]
  goal[1]=max(goal[1],clear[f]-points[f,:,1].min())
  ik_forward(m[f],side,goal,baseRot[f])
 for f in range(touch,n):ik_forward(m[f],side,lock[f-touch],baseRot[f])
 # Left leg follows a delayed free step; never overshoot the final phase
 # or straighten completely before the heel arrives.
 g=b.fk(m);v=b.skin(m)
 side=0;h,k,j=b.LEGS[side];ids=b.IDS[side]
 ankle=g[:,j,:3,3].copy();rot=g[:,j,:3,:3].copy()
 zfinal=ankle[-1,2]-rootz[-1]
 zpath=PchipInterpolator([20,24,30,36,42,48,52],[ankle[20,2]-rootz[20],-66,-35,-5,18,31,zfinal])
 left_roll=points_left=v[46:,ids]-g[46:,j,None,:3,3]
 ix=(left_roll[:-1,:,1]+left_roll[1:,:,1]).argmin(1)
 delta=np.diff(left_roll,axis=0)[np.arange(len(ix)),ix]
 rel=np.vstack([np.zeros(3),np.cumsum(-delta,axis=0)])
 left_lock=ankle[-1]+rel-rel[-1]
 for f in range(1,n):
  sole=v[f,ids,1].min()
  goal=ankle[f].copy()
  if f>=20:
   s=b.quint((f-20)/5)
   goal[2]=(1-s)*goal[2]+s*(rootz[f]+zpath(f))
   goal[0]=(1-s)*goal[0]+s*(ankle[-1,0])
  if f>=46:
   p=b.quint((f-46)/4)
   goal[[0,2]]=(1-p)*goal[[0,2]]+p*left_lock[f-46,[0,2]]
  minlift= max(5.5*np.sin(np.pi*np.clip((f-12)/(n-12),0,1))**2, 3.2*b.quint((f-20)/8)*(1-b.quint((f-49)/3)))
  dy=max(0,minlift-sole,.25-sole)
  goal[1]+=dy
  # The final step stays bent during swing even if the body rises early.
  hip=g[f,h,:3,3];l1=np.linalg.norm(g[f,k,:3,3]-hip);l2=np.linalg.norm(g[f,j,:3,3]-g[f,k,:3,3])
  maxlen=np.sqrt(l1*l1+l2*l2-2*l1*l2*np.cos(np.deg2rad(155)))
  horiz=np.linalg.norm((goal-hip)[[0,2]])
  if horiz<maxlen and goal[1]<hip[1]:
   goal[1]=max(goal[1],hip[1]-np.sqrt(maxlen*maxlen-horiz*horiz))
  if dy>1e-4 or f>=20:ik_forward(m[f],side,goal,rot[f])
 # Correct axial roll in both thigh and shin: native knee hinge is close
 # to the local Y axis. Preserve world joint centres and shoe orientation,
 # only align the hinge plane; fade away at exact native endpoints.
 for f in range(1,n):
  strength=.85*b.quint(f/4)*b.quint((n-f)/4)
  for side,(h,k,j) in enumerate(b.LEGS):
   g=b.fk(m[f]);upper=b.unit(g[k,:3,3]-g[h,:3,3]);lower=b.unit(g[j,:3,3]-g[k,:3,3]);normal=b.unit(np.cross(upper,lower))
   if np.linalg.norm(normal)<.9:continue
   def aligned(bone,axis):
    current=g[bone,:3,1];current=b.unit(current-axis*(current@axis))
    ang=np.arctan2(axis@np.cross(current,normal),np.clip(current@normal,-1,1))
    return R.from_rotvec(axis*ang*strength).as_matrix()@g[bone,:3,:3]
   upperR=aligned(h,upper);lowerR=aligned(k,lower);footR=g[j,:3,:3].copy()
   b.set_world(m[f],h,upperR);b.set_world(m[f],k,lowerR);b.set_world(m[f],j,footR)
 return m
def metrics(m):
 g=b.fk(m);v=b.skin(b.interp(m)[::2])
 delta=R.from_matrix((m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(-1,34,3)
 mag=np.rad2deg(np.linalg.norm(delta,axis=-1))
 print('400hz floor',v[:,:,1].min(),'max bone rotation per frame',mag.max(),np.unravel_index(mag.argmax(),mag.shape),'leg max',mag[:,26:].max(),'travel',m[-1,0,2,3])
 for i in range(0,len(m),3):
  hip,knee,ank=g[i,[30,31,32],:3,3];v1=hip-knee;v2=ank-knee
  angle=np.rad2deg(np.arccos(np.clip(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2),-1,1)))
  rel=g[i,[30,31,32],:3,3]-m[i,0,:3,3]
  print(i, 'rootY',round(m[i,0,1,3],1), 'hip/knee/foot yz',np.round(rel[:,1:],1).tolist(),'knee deg',round(angle,1))
if __name__=='__main__':
 m=exit_v2();metrics(m);np.save('water-work/swim_wade_v2.npy',m)
